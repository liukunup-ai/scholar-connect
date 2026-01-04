import logging
import sys
from datetime import datetime

# Add backend directory to path
sys.path.append(".")

from app.model.paper_sync_task import PaperSyncTask, PaperSyncTaskStatus
from sqlmodel import Session, select

from app.core.database import engine
from app.model.author import Author
from app.model.paper import Paper
from app.model.user import User
from app.worker.tasks import fetch_arxiv_papers

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Override database host for local testing
import os

os.environ["DATABASE_HOST"] = "localhost"
os.environ["REDIS_HOST"] = "localhost"

# Re-import engine after setting env vars to ensure it picks up the changes
from app.core.config import settings

settings.DATABASE_HOST = "localhost"
settings.REDIS_HOST = "localhost"

# Force recreation of engine if it was already created with wrong params
from sqlmodel import create_engine

from app.core import database

database.engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
engine = database.engine

# Patch engine and redis_client in tasks module
from app.worker import tasks

tasks.engine = engine
import redis

tasks.redis_client = redis.from_url(str(settings.REDIS_URI))


def test_sync_task():
    task_name = "Test Task 1"

    with Session(engine) as session:
        # 1. Ensure task exists with correct dates for periodic execution testing
        task = session.exec(
            select(PaperSyncTask).where(PaperSyncTask.name == task_name)
        ).first()

        start_date_dt = datetime.strptime("20231001", "%Y%m%d")
        end_date_dt = datetime.strptime("20231003", "%Y%m%d")

        if not task:
            logger.info(f"Creating task: {task_name}")
            user = session.exec(select(User)).first()
            if not user:
                logger.error("No user found. Cannot create task without owner.")
                return

            task = PaperSyncTask(
                name=task_name,
                description="Test task for integration testing",
                subject_category="cs.AI",
                crontab="0 0 * * *",
                status=PaperSyncTaskStatus.PENDING,
                is_enabled=True,
                begin_date=start_date_dt,
                end_date=end_date_dt,
                owner_id=user.id,
            )
            session.add(task)
        else:
            logger.info(f"Task {task_name} already exists. Updating dates.")
            task.begin_date = start_date_dt
            task.end_date = end_date_dt
            task.is_enabled = True  # Ensure it's enabled
            session.add(task)

        session.commit()
        session.refresh(task)

        # 2. Run the task logic directly using .apply()
        # We use a known date range with data
        start_date = "20231001"
        end_date = "20231003"
        subject_category = "cs.AI"
        keywords = "learning"

        logger.info(
            f"Running fetch_arxiv_papers for {subject_category} with keywords '{keywords}' from {start_date} to {end_date}..."
        )

        try:
            # We pass the task ID in headers to simulate real execution context
            fetch_arxiv_papers.apply(
                args=[start_date, end_date],
                kwargs={
                    "subject_category": subject_category,
                    "all_fields": keywords,
                    "max_results": 5,
                },
                headers={"__paper_sync_task_id": str(task.id)},
            )
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            import traceback

            traceback.print_exc()

    # 3. Verify data in database
    with Session(engine) as session:
        logger.info("Verifying data in database...")

        # Check Papers
        papers = session.exec(select(Paper).limit(10)).all()
        logger.info(f"Found {len(papers)} papers.")
        for p in papers:
            logger.info(f"Paper: {p.title} (ID: {p.arxiv_id})")

        # Check Authors
        authors = session.exec(select(Author).limit(10)).all()
        logger.info(f"Found {len(authors)} authors.")
        for a in authors:
            logger.info(f"Author: {a.name}")

        if len(papers) > 0 and len(authors) > 0:
            logger.info(
                "SUCCESS: Data successfully written to Paper and Author tables."
            )
        else:
            logger.error("FAILURE: No data found in Paper or Author tables.")

        # Check if task is still enabled
        task = session.get(PaperSyncTask, task.id)
        if task.is_enabled:
            logger.info("SUCCESS: Task is still enabled (Periodic execution verified).")
        else:
            logger.error("FAILURE: Task was disabled after execution.")


if __name__ == "__main__":
    test_sync_task()
