import logging
import math
import random
import time
from datetime import datetime, timedelta

from sqlalchemy import desc
from sqlmodel import Session, select

from app.arxiv import ArxivClient
from app.core.cache import cache
from app.core.database import engine
from app.model.author import Author
from app.model.category import Category
from app.model.link import PaperAuthorLink, PaperCategoryLink
from app.model.paper import Paper
from app.model.paper_sync_task import PaperSyncTask, PaperSyncTaskStatus
from app.model.paper_sync_task_execution import PaperSyncTaskExecution
from app.worker.celery import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="fetch_arxiv_papers", bind=True, acks_late=True, max_retries=None)
def fetch_arxiv_papers(
    self,
    begin_date: str,
    end_date: str,
    title: str | None = None,
    author: str | None = None,
    abstract: str | None = None,
    subject_category: str | None = None,
    comment: str | None = None,
    journal_reference: str | None = None,
    report_number: str | None = None,
    all: str | None = None,
    max_results: int = 100,
):
    """
    Fetch papers from arXiv.
    Supports resuming from previous execution via paper_sync_task_id.
    Fetches in 7-day chunks.
    """
    # 1. Parse arguments
    try:
        begin = datetime.strptime(str(begin_date), "%Y%m%d")
        end = datetime.strptime(str(end_date), "%Y%m%d")
    except ValueError:
        return "Error: Invalid date format. Use YYYYMMDD."

    if begin > end:
        return "Error: begin_date must be before or equal to end_date"

    logger.info(f"Starting fetch_arxiv_papers from {begin.date()} to {end.date()}")

    # 2. Locking
    lock_key = "lock:fetch_arxiv_papers:singleton"

    have_lock = False
    try:
        have_lock = cache.redis.set(lock_key, "1", nx=True, ex=60 * 60 * 24)
        if not have_lock:
            logger.info("Task locked. Retrying in 60s...")
            raise self.retry(countdown=60)

        # 3. Resume Logic
        paper_sync_task_id = None
        if self.request.headers:
            paper_sync_task_id = self.request.headers.get("__paper_sync_task_id")

        try:
            current_chunk_begin = begin
            start_page = 0

            current_execution = None

            celery_task_id = self.request.id

            with Session(engine) as session:
                if celery_task_id:
                    current_execution = session.exec(
                        select(PaperSyncTaskExecution).where(
                            PaperSyncTaskExecution.celery_task_id == celery_task_id
                        )
                    ).first()

                if paper_sync_task_id:
                    query = select(PaperSyncTaskExecution).where(
                        PaperSyncTaskExecution.paper_sync_task_id == paper_sync_task_id
                    )
                    if current_execution:
                        query = query.where(
                            PaperSyncTaskExecution.id != current_execution.id
                        )

                    query = query.order_by(desc(PaperSyncTaskExecution.created_at))
                    last_execution = session.exec(query).first()

                    if last_execution:
                        logger.info(
                            f"Found previous execution: {last_execution.id} status={last_execution.status}"
                        )
                        if last_execution.status == PaperSyncTaskStatus.SUCCESS:
                            if last_execution.current_end:
                                next_start = last_execution.current_end + timedelta(days=1)
                                if next_start <= end:
                                    logger.info(
                                        f"Resuming from next chunk: {next_start.date()}"
                                    )
                                    current_chunk_begin = next_start
                                    start_page = 0
                                else:
                                    logger.info(
                                        "Previous execution completed the requested range."
                                    )
                        else:
                            if last_execution.current_begin:
                                logger.info(
                                    f"Resuming from interrupted chunk: {last_execution.current_begin.date()} page {last_execution.current_page}"
                                )
                                current_chunk_begin = last_execution.current_begin
                                start_page = last_execution.current_page or 0
                                if start_page > 0:
                                    start_page -= 1

            # 4. Processing Loop
            client = ArxivClient()
            total_new = 0
            total_updated = 0

            first_chunk = True

            while current_chunk_begin <= end:
                current_chunk_end = min(current_chunk_begin + timedelta(days=6), end)

                logger.info(
                    f"Processing chunk: {current_chunk_begin.date()} to {current_chunk_end.date()}"
                )

                query_start = current_chunk_begin.strftime("%Y%m%d") + "0000"
                query_end = current_chunk_end.strftime("%Y%m%d") + "2359"

                query_parts = [
                    f"submittedDate:[{query_start} TO {query_end}]",
                ]
                if title:
                    query_parts.append(f"ti:{title}")
                if author:
                    query_parts.append(f"au:{author}")
                if abstract:
                    query_parts.append(f"abs:{abstract}")
                if subject_category:
                    query_parts.append(f"cat:{subject_category}")
                if comment:
                    query_parts.append(f"co:{comment}")
                if journal_reference:
                    query_parts.append(f"jr:{journal_reference}")
                if report_number:
                    query_parts.append(f"rn:{report_number}")
                if all:
                    query_parts.append(f"all:{all}")

                query = " AND ".join(query_parts)

                if first_chunk:
                    current_start_index = start_page * max_results
                    first_chunk = False
                else:
                    current_start_index = 0
                    start_page = 0

                current_chunk_page = start_page + 1

                while True:
                    logger.info(
                        f"Fetching page {current_chunk_page} (start={current_start_index})..."
                    )
                    time.sleep(random.uniform(10, 20))

                    try:
                        response = client.search(
                            query=query, start=current_start_index, max_results=max_results
                        )

                        if not response.papers:
                            logger.info("No more papers found.")
                            break

                        with Session(engine) as session:
                            page_new = 0
                            page_updated = 0
                            for paper_data in response.papers:
                                existing_paper = session.exec(
                                    select(Paper).where(Paper.arxiv_id == paper_data.id)
                                ).first()
                                if existing_paper:
                                    existing_paper.updated = paper_data.updated
                                    existing_paper.title = paper_data.title
                                    existing_paper.summary = paper_data.summary
                                    session.add(existing_paper)
                                    page_updated += 1
                                else:
                                    db_paper = Paper(
                                        arxiv_id=paper_data.id,
                                        title=paper_data.title,
                                        summary=paper_data.summary,
                                        published=paper_data.published,
                                        updated=paper_data.updated,
                                        pdf_url=paper_data.pdf_url,
                                        html_url=paper_data.html_url,
                                        primary_category=paper_data.primary_category,
                                        comment=paper_data.comment,
                                        journal_ref=paper_data.journal_ref,
                                        doi_url=paper_data.doi_url,
                                    )
                                    session.add(db_paper)
                                    session.flush()

                                    for author_data in paper_data.authors:
                                        db_author = session.exec(
                                            select(Author).where(
                                                Author.name == author_data.name
                                            )
                                        ).first()
                                        if not db_author:
                                            db_author = Author(name=author_data.name)
                                            session.add(db_author)
                                            session.flush()
                                        session.add(
                                            PaperAuthorLink(
                                                paper_id=db_paper.id, author_id=db_author.id
                                            )
                                        )

                                    for category_name in paper_data.categories:
                                        db_category = session.exec(
                                            select(Category).where(
                                                Category.code == category_name
                                            )
                                        ).first()
                                        if not db_category:
                                            db_category = Category(
                                                name=category_name, code=category_name
                                            )
                                            session.add(db_category)
                                            session.flush()
                                        session.add(
                                            PaperCategoryLink(
                                                paper_id=db_paper.id,
                                                category_id=db_category.id,
                                            )
                                        )

                                    page_new += 1

                            if current_execution:
                                curr_exec = session.get(
                                    PaperSyncTaskExecution, current_execution.id
                                )
                                if curr_exec:
                                    curr_exec.current_begin = current_chunk_begin
                                    curr_exec.current_end = current_chunk_end
                                    curr_exec.current_page = current_chunk_page
                                    curr_exec.total_pages = math.ceil(
                                        response.total_results / max_results
                                    )
                                    curr_exec.total_records = response.total_results
                                    session.add(curr_exec)

                            session.commit()
                            total_new += page_new
                            total_updated += page_updated

                        if len(response.papers) < max_results:
                            break

                        current_start_index += max_results
                        current_chunk_page += 1

                    except Exception as e:
                        logger.error(f"Error fetching: {e}")
                        raise e

                current_chunk_begin = current_chunk_end + timedelta(days=1)

            if paper_sync_task_id:
                with Session(engine) as session:
                    task = session.get(PaperSyncTask, paper_sync_task_id)
                    if task:
                        task.status = PaperSyncTaskStatus.SUCCESS
                        session.add(task)
                        session.commit()

            return f"Completed. New: {total_new}, Updated: {total_updated}"

        except Exception as e:
            logger.error(f"Task failed: {e}")
            if paper_sync_task_id:
                with Session(engine) as session:
                    task = session.get(PaperSyncTask, paper_sync_task_id)
                    if task:
                        task.status = PaperSyncTaskStatus.FAILED
                        session.add(task)
                        session.commit()
            raise e

    finally:
        if have_lock:
            cache.redis.delete(lock_key)
