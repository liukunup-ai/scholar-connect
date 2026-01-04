import logging
import sys
from pathlib import Path

# Add backend directory to path so we can import app modules
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from sqlmodel import Session, select

from app.core.database import engine
from app.model.llm_provider import LLMProvider
from app.model.task import PeriodicScheduleType, Task, TaskStatus, TaskType

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def add_translation_task():
    with Session(engine) as session:
        # Check if LLM provider exists
        statement = select(LLMProvider).where(LLMProvider.provider_type == "ollama")
        existing_provider = session.exec(statement).first()

        if not existing_provider:
            logger.info("Adding default Ollama provider...")
            provider = LLMProvider(
                name="Local Ollama",
                provider_type="ollama",
                base_url="http://localhost:11434",
                model_name="deepseek-r1:1.5b",
                is_active=True,
                is_default=True,
            )
            session.add(provider)
            session.commit()
            logger.info("Default Ollama provider added.")

        # Check if task exists
        statement = select(Task).where(Task.celery_task_name == "translate_categories")
        existing_task = session.exec(statement).first()

        if existing_task:
            logger.info("Translation task already exists.")
            return

        logger.info("Adding translation task...")
        task = Task(
            name="Translate Categories",
            description="Automatically translate category names and descriptions using LLM.",
            task_type=TaskType.PERIODIC,
            celery_task_name="translate_categories",
            periodic_schedule_type=PeriodicScheduleType.INTERVAL,
            interval_minutes=60,  # Run every hour
            enabled=True,
            status=TaskStatus.PENDING,
        )

        session.add(task)
        session.commit()
        logger.info("Translation task added successfully.")


if __name__ == "__main__":
    add_translation_task()
