import asyncio
import json
import logging
import math
import random
from datetime import datetime, timedelta

from sqlalchemy import desc
from sqlmodel import Session, select

from app.arxiv import ArxivClient
from app.core.cache import cache
from app.core.database import engine
from app.core.llm import translate_text
from app.model.author import Author
from app.model.category import Category
from app.model.link import PaperAuthorLink, PaperCategoryLink
from app.model.paper import Paper
from app.model.task import Task, TaskStatus
from app.model.task_execution import TaskExecution
from app.worker.celery import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="fetch_arxiv_papers", bind=True, acks_late=True, max_retries=None)
def fetch_arxiv_papers(self, *args, **kwargs):
    result = asyncio.run(fetch_arxiv_papers_async(self, *args, **kwargs))

    # Disable task if completed successfully
    db_task_id = self.request.headers.get("__db_task_id")
    if db_task_id and isinstance(result, dict) and result.get("status") == "completed":
        try:
            with Session(engine) as session:
                task = session.get(Task, db_task_id)
                if task:
                    task.enabled = False
                    session.add(task)

                    session.commit()
                    logger.info(f"Task {db_task_id} disabled after completion.")
        except Exception as e:
            logger.error(f"Error disabling task {db_task_id}: {e}")

    return result


@celery_app.task(name="fetch_daily_arxiv_papers", bind=True, acks_late=True)
def fetch_daily_arxiv_papers(self):
    """
    Daily task to fetch papers from the previous day.
    """
    yesterday = datetime.now() - timedelta(days=1)
    date_str = yesterday.strftime("%Y%m%d")
    logger.info(f"Starting daily fetch for {date_str}")

    try:
        result = asyncio.run(
            fetch_arxiv_papers_async(self, begin_date=date_str, end_date=date_str)
        )
        return result
    except Exception as e:
        logger.error(f"Error fetching daily papers: {e}")
        raise e


async def fetch_arxiv_papers_async(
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

    current_execution = None
    paper_sync_task_id = None

    # 2. Locking
    lock_key = "lock:fetch_arxiv_papers:singleton"

    have_lock = False
    try:
        have_lock = cache.redis.set(lock_key, "1", nx=True, ex=60 * 60 * 24)
        if not have_lock:
            logger.info("Task locked. Retrying in 60s...")
            raise self.retry(countdown=60)

        # 3. Resume Logic & Execution Creation
        current_chunk_begin = begin
        start_page = 0
        celery_task_id = self.request.id
        current_execution_id = None

        with Session(engine) as session:
            # Check if execution record already exists for this celery task
            if celery_task_id:
                current_execution = session.exec(
                    select(TaskExecution).where(
                        TaskExecution.celery_task_id == celery_task_id
                    )
                ).first()
                if current_execution:
                    current_execution_id = current_execution.id

            # If we have a current execution, try to find previous one to resume
            if current_execution:
                task_id = current_execution.task_id
                # Find last execution for this task
                last_execution = session.exec(
                    select(TaskExecution)
                    .where(TaskExecution.task_id == task_id)
                    .where(TaskExecution.id != current_execution.id)
                    .order_by(desc(TaskExecution.created_at))
                ).first()

                if last_execution and last_execution.result:
                    try:
                        last_result = json.loads(last_execution.result)
                        # Check if it has state
                        if isinstance(last_result, dict):
                            last_status = last_execution.status
                            last_end = last_result.get("current_end")
                            last_begin = last_result.get("current_begin")
                            last_page = last_result.get("current_page", 0)

                            if last_status == TaskStatus.SUCCESS:
                                if last_end:
                                    last_end_date = datetime.strptime(
                                        last_end, "%Y-%m-%d"
                                    )
                                    next_start = last_end_date + timedelta(days=1)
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
                                # Interrupted / Failed
                                if last_begin:
                                    last_begin_date = datetime.strptime(
                                        last_begin, "%Y-%m-%d"
                                    )
                                    logger.info(
                                        f"Resuming from interrupted chunk: {last_begin_date.date()} page {last_page}"
                                    )
                                    current_chunk_begin = last_begin_date
                                    start_page = last_page or 0
                                    if start_page > 0:
                                        start_page -= (
                                            1  # Retry the last page just in case
                                        )
                    except Exception as e:
                        logger.warning(f"Failed to parse last execution result: {e}")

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
                await asyncio.sleep(
                    random.uniform(30, 90)
                )  # Random delay between 30-90s

                try:
                    response = await client.search_async(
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
                                db_paper = existing_paper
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
                                page_new += 1

                            # Handle Authors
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

                                # Check link
                                link = session.exec(
                                    select(PaperAuthorLink).where(
                                        PaperAuthorLink.paper_id == db_paper.id,
                                        PaperAuthorLink.author_id == db_author.id,
                                    )
                                ).first()
                                if not link:
                                    session.add(
                                        PaperAuthorLink(
                                            paper_id=db_paper.id, author_id=db_author.id
                                        )
                                    )

                            # Handle Categories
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

                                # Check link
                                link = session.exec(
                                    select(PaperCategoryLink).where(
                                        PaperCategoryLink.paper_id == db_paper.id,
                                        PaperCategoryLink.category_id == db_category.id,
                                    )
                                ).first()
                                if not link:
                                    session.add(
                                        PaperCategoryLink(
                                            paper_id=db_paper.id,
                                            category_id=db_category.id,
                                        )
                                    )

                        # Update Execution Record
                        if current_execution_id:
                            curr_exec = session.get(TaskExecution, current_execution_id)
                            if curr_exec:
                                result_data = {
                                    "current_begin": current_chunk_begin.strftime(
                                        "%Y-%m-%d"
                                    ),
                                    "current_end": current_chunk_end.strftime(
                                        "%Y-%m-%d"
                                    ),
                                    "current_page": current_chunk_page,
                                    "total_pages": math.ceil(
                                        response.total_results / max_results
                                    ),
                                    "total_records": response.total_results,
                                    "total_new": total_new,
                                    "total_updated": total_updated,
                                }
                                curr_exec.result = json.dumps(result_data)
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

        return {
            "status": "completed",
            "total_new": total_new,
            "total_updated": total_updated,
            "current_end": end.strftime("%Y-%m-%d"),
        }

    except Exception as e:
        logger.error(f"Task failed: {e}")
        raise e
    finally:
        if have_lock:
            cache.redis.delete(lock_key)


def _run_translation_loop(model_class, source_field, target_field, lock_key, limit=10):
    """
    Generic translation loop.
    """
    # Acquire lock with 1-hour timeout
    have_lock = cache.redis.set(lock_key, "1", nx=True, ex=60 * 60)
    if not have_lock:
        logger.info(f"Task {lock_key} already running. Skipping.")
        return "Skipped (Locked)"

    logger.info(f"Starting translation task: {lock_key} for {model_class.__name__}")
    total_translated = 0
    try:
        while True:
            with Session(engine) as session:
                # Dynamic query construction
                # We want: where(target_field == None, source_field != None)
                source_attr = getattr(model_class, source_field)
                target_attr = getattr(model_class, target_field)

                statement = (
                    select(model_class)
                    .where(target_attr == None, source_attr != None)
                    .limit(limit)
                )

                items = session.exec(statement).all()

                if not items:
                    logger.info(f"No more items to translate for {lock_key}")
                    break

                logger.info(f"Fetched {len(items)} items to translate for {lock_key}")

                for item in items:
                    try:
                        text_to_translate = getattr(item, source_field)
                        if text_to_translate:
                            logger.info(
                                f"Translating {model_class.__name__} {item.id}..."
                            )
                            translated_text = translate_text(text_to_translate)
                            setattr(item, target_field, translated_text)
                            session.add(item)
                            total_translated += 1
                    except Exception as e:
                        logger.error(
                            f"Error translating {model_class.__name__} {item.id}: {e}"
                        )

                session.commit()
                logger.info(
                    f"Batch committed. Total translated so far: {total_translated}"
                )

    except Exception as e:
        logger.error(f"Translation task {lock_key} failed: {e}")
    finally:
        cache.redis.delete(lock_key)
        logger.info(f"Finished translation task: {lock_key}. Total: {total_translated}")

    return f"Translated {total_translated} items"


@celery_app.task(name="translate_paper_title", bind=True, acks_late=True)
def translate_paper_title(self):
    return _run_translation_loop(
        Paper, "title", "title_zh_cn", "lock:translate_paper_title"
    )


@celery_app.task(name="translate_paper_summary", bind=True, acks_late=True)
def translate_paper_summary(self):
    return _run_translation_loop(
        Paper, "summary", "summary_zh_cn", "lock:translate_paper_summary"
    )


@celery_app.task(name="translate_category_name", bind=True, acks_late=True)
def translate_category_name(self):
    return _run_translation_loop(
        Category, "name", "name_translated", "lock:translate_category_name"
    )


@celery_app.task(name="translate_category_description", bind=True, acks_late=True)
def translate_category_description(self):
    return _run_translation_loop(
        Category,
        "description",
        "description_translated",
        "lock:translate_category_description",
    )
