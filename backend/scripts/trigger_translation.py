import logging
import sys
from pathlib import Path

# Add backend directory to path so we can import app modules
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.worker.tasks import translate_categories

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def trigger_translation():
    logger.info("Manually triggering translation task...")
    try:
        result = translate_categories()
        logger.info(f"Task result: {result}")
    except Exception as e:
        logger.error(f"Task failed: {e}")


if __name__ == "__main__":
    trigger_translation()
