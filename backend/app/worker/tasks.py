import logging
import random
import time
from datetime import datetime, timedelta
from typing import Optional, List

import redis
from sqlalchemy import func
from sqlmodel import Session, select

from app.arxiv import ArxivClient, ArxivDomain
from app.core.config import settings
from app.core.database import engine
from app.model.paper import Paper
from app.model.author import Author
from app.model.link import PaperAuthorLink
from app.model.crawl_task import CrawlTask, CrawlTaskStatus
from app.worker.celery import celery_app

logger = logging.getLogger(__name__)

# Initialize Redis client for locking
redis_client = redis.from_url(str(settings.REDIS_URI))


@celery_app.task(name="demo_task", acks_late=True)
def demo_task():
    """
    A demo task.
    """
    import time

    # Simulate a long-running task
    time.sleep(10)
    logger.info("Demo task executed")

    return "Task completed"


@celery_app.task(name="demo_dynamic_task", bind=True, acks_late=True)
def demo_dynamic_task(self, *args, **kwargs):  # noqa: ARG001
    """
    A demo dynamic task that accepts arguments.
    """

    logger.info(
        f"Dynamic task {self.request.id} executed with args: {args}, kwargs: {kwargs}"
    )

    return (
        f"Dynamic task {self.request.id} completed with args: {args}, kwargs: {kwargs}"
    )


@celery_app.task(name="fetch_arxiv_papers", bind=True, acks_late=True, max_retries=None)
def fetch_arxiv_papers(
    self,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    domain: Optional[str] = None,
    keywords: Optional[str] = None,
    max_results: int = 100,
    time_range: Optional[str] = None,
):
    """
    Fetch papers from arXiv based on time range, domain, and optional keywords.
    Avoids duplicate fetching by checking existing data range.
    Fetches day by day and saves incrementally.
    Enforces singleton execution and rate limiting.
    
    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        domain: Domain (e.g., "cs", "math")
        keywords: Optional keywords to search for
        max_results: Maximum number of results to fetch per page (default 100)
        time_range: Optional time range string (e.g. "2023-01-01,2023-01-31" or "last_24h")
    """
    # Resolve arguments
    if time_range:
        if "," in time_range:
            try:
                start_date, end_date = time_range.split(",")
            except ValueError:
                return "Error: Invalid time_range format. Use 'YYYY-MM-DD,YYYY-MM-DD'"
        elif time_range == "last_24h":
            end_dt = datetime.now()
            start_dt = end_dt - timedelta(days=1)
            start_date = start_dt.strftime("%Y-%m-%d")
            end_date = end_dt.strftime("%Y-%m-%d")
    
    if not domain:
        return "Error: domain is required"
        
    if not start_date or not end_date:
        return "Error: start_date and end_date are required (or valid time_range)"

    logger.info(f"Starting fetch_arxiv_papers task for domain={domain}, range={start_date} to {end_date}")

    crawl_task_id = None
    if self.request.headers:
        crawl_task_id = self.request.headers.get("__crawl_task_id")

    # Singleton Lock
    lock_id = f"lock:fetch_arxiv_papers:{domain}" # Lock per domain or global? User said "task singleton", usually implies global for this task type.
    # But if we want to allow parallel fetching for different domains, we could key by domain.
    # However, "avoid pressure on target server" implies global lock for arXiv API.
    lock_id = "lock:fetch_arxiv_papers_global"
    
    have_lock = False
    try:
        # Try to acquire lock for 24 hours (or until task finishes)
        have_lock = redis_client.set(lock_id, "true", nx=True, ex=60 * 60 * 24)
        if not have_lock:
            logger.info(f"Task is locked by another instance (lock_id={lock_id}). Retrying in 60s...")
            raise self.retry(countdown=60)
        
        logger.info(f"Acquired lock {lock_id}")

        client = ArxivClient()
        
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        except ValueError as e:
            logger.error(f"Invalid date format: {e}")
            return f"Error: Invalid date format. Use YYYY-MM-DD."

        if start_dt > end_dt:
            return "Error: start_date must be before or equal to end_date"

        # 1. Check existing data range for the domain
        existing_min_date = None
        existing_max_date = None
        
        with Session(engine) as session:
            # We filter by primary_category starting with the domain (e.g. "cs" matches "cs.AI")
            statement = select(
                func.min(Paper.published), 
                func.max(Paper.published)
            ).where(Paper.primary_category.startswith(domain))
            
            result = session.exec(statement).first()
            if result:
                existing_min_date, existing_max_date = result
                # Ensure they are datetime objects (sqlite might return strings)
                if isinstance(existing_min_date, str):
                    existing_min_date = datetime.fromisoformat(existing_min_date)
                if isinstance(existing_max_date, str):
                    existing_max_date = datetime.fromisoformat(existing_max_date)

        logger.info(f"Existing data range for {domain}: {existing_min_date} to {existing_max_date}")

        # 2. Iterate day by day
        current_date = start_dt
        total_new = 0
        total_updated = 0
        
        while current_date <= end_dt:
            # Check if current_date is within existing range
            # is_in_existing_range = False
            # if existing_min_date and existing_max_date:
            #     # Normalize to date only for comparison
            #     curr_date_date = current_date.date()
            #     min_date_date = existing_min_date.date()
            #     max_date_date = existing_max_date.date()
            #     
            #     if min_date_date <= curr_date_date <= max_date_date:
            #         is_in_existing_range = True
            # 
            # if is_in_existing_range:
            #     logger.info(f"Skipping {current_date.date()} as it is within existing range.")
            #     current_date += timedelta(days=1)
            #     continue
                
            # Fetch for this day
            day_str = current_date.strftime("%Y%m%d")
            # Query for the specific day: 0000 to 2359
            query_start = f"{day_str}0000"
            query_end = f"{day_str}2359"
            
            query_parts = [f"cat:{domain}", f"submittedDate:[{query_start} TO {query_end}]"]
            if keywords:
                query_parts.append(f"all:{keywords}")
            
            query = " AND ".join(query_parts)
            logger.info(f"Fetching for {current_date.date()} with query: {query}")
            
            # Pagination loop for the day
            start_index = 0
            while True:
                # Rate limiting: sleep before request
                sleep_time = random.uniform(10, 20) # 15s +/- 5s
                logger.info(f"Sleeping for {sleep_time:.2f}s before request...")
                time.sleep(sleep_time)

                try:
                    response = client.search(query=query, start=start_index, max_results=max_results)
                    
                    if not response.papers:
                        break
                    
                    with Session(engine) as session:
                        page_new = 0
                        page_updated = 0
                        for paper_data in response.papers:
                            existing_paper = session.exec(select(Paper).where(Paper.arxiv_id == paper_data.id)).first()
                            
                            if existing_paper:
                                existing_paper.updated = paper_data.updated
                                existing_paper.title = paper_data.title
                                existing_paper.summary = paper_data.summary
                                session.add(existing_paper)
                                page_updated += 1
                            else:
                                authors_json = [author.model_dump() for author in paper_data.authors]
                                db_paper = Paper(
                                    arxiv_id=paper_data.id,
                                    title=paper_data.title,
                                    summary=paper_data.summary,
                                    published=paper_data.published,
                                    updated=paper_data.updated,
                                    authors=authors_json,
                                    pdf_url=paper_data.pdf_url,
                                    html_url=paper_data.html_url,
                                    categories=paper_data.categories,
                                    primary_category=paper_data.primary_category,
                                    comment=paper_data.comment,
                                    journal_ref=paper_data.journal_ref,
                                    doi=paper_data.doi
                                )
                                session.add(db_paper)
                                session.flush()

                                for author_data in paper_data.authors:
                                    db_author = session.exec(select(Author).where(Author.name == author_data.name)).first()
                                    if not db_author:
                                        db_author = Author(name=author_data.name, affiliation=author_data.affiliation)
                                        session.add(db_author)
                                        session.flush()
                                    
                                    link = PaperAuthorLink(paper_id=db_paper.id, author_id=db_author.id)
                                    session.add(link)

                                page_new += 1
                        
                        session.commit()
                        total_new += page_new
                        total_updated += page_updated
                        logger.info(f"Saved page starting at {start_index} for {current_date.date()}. New: {page_new}, Updated: {page_updated}")

                    if len(response.papers) < max_results:
                        break
                    
                    start_index += max_results
                    
                except Exception as e:
                    logger.error(f"Error fetching page starting at {start_index} for {current_date.date()}: {e}")
                    break
            
            current_date += timedelta(days=1)

        # Update task status if triggered by a scheduled task
        if crawl_task_id:
            try:
                with Session(engine) as session:
                    task = session.get(CrawlTask, crawl_task_id)
                    if task:
                        task.status = CrawlTaskStatus.SUCCESS
                        # If it was a fixed time range task, disable it to stop future runs
                        if time_range and "," in time_range:
                            task.is_enabled = False
                            logger.info(f"Disabled fixed-range task {crawl_task_id} after completion.")
                        session.add(task)
                        session.commit()
            except Exception as e:
                logger.error(f"Failed to update task status for {crawl_task_id}: {e}")

        return f"Completed. Total New: {total_new}, Total Updated: {total_updated}"
    
    finally:
        # Release lock
        if have_lock:
            redis_client.delete(lock_id)
            logger.info(f"Released lock {lock_id}")
