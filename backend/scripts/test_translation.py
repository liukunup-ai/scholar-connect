import logging
import sys
from pathlib import Path

# Add backend directory to path so we can import app modules
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from sqlmodel import Session, select

from app.core.database import engine
from app.core.llm import translate_text
from app.model.llm_provider import LLMProvider

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_translation():
    logger.info("Starting translation test...")

    with Session(engine) as session:
        # 1. Check current configuration
        logger.info("Checking LLM Provider configuration...")
        statement = select(LLMProvider).where(LLMProvider.is_active == True)
        providers = session.exec(statement).all()

        if not providers:
            logger.error("No active LLM providers found in database!")
            return

        for p in providers:
            logger.info(
                f"Found provider: Name={p.name}, Type={p.provider_type}, Model={p.model_name}, BaseURL={p.base_url}, Default={p.is_default}"
            )

        # 2. Test translation
        test_text = "Computer Vision is a field of artificial intelligence."
        logger.info(f"\nTesting translation for: '{test_text}'")

        try:
            result = translate_text(test_text)
            if result:
                logger.info(f"Translation success!\nResult: {result}")
            else:
                logger.error("Translation returned None.")
        except Exception as e:
            logger.error(f"Translation failed with error: {e}")


if __name__ == "__main__":
    test_translation()
