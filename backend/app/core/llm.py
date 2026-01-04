import logging

import httpx
from sqlmodel import Session, select

from app.core.database import engine
from app.model.llm_provider import LLMProvider

logger = logging.getLogger(__name__)


def get_active_llm_provider(session: Session) -> LLMProvider | None:
    # First try to get the default active provider
    statement = select(LLMProvider).where(
        LLMProvider.is_active == True, LLMProvider.is_default == True
    )
    provider = session.exec(statement).first()

    if not provider:
        # If no default, get any active provider
        statement = select(LLMProvider).where(LLMProvider.is_active == True)
        provider = session.exec(statement).first()

    return provider


def translate_text(text: str, target_lang: str = "Chinese") -> str | None:
    if not text:
        return None

    with Session(engine) as session:
        provider = get_active_llm_provider(session)

        if not provider:
            logger.warning("No active LLM provider found.")
            return None

        try:
            if provider.provider == "ollama":
                return _translate_with_ollama(provider, text, target_lang)
            elif provider.provider == "openai":
                return _translate_with_openai(provider, text, target_lang)
            else:
                logger.warning(f"Unsupported provider type: {provider.provider}")
                return None
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            return None


def _translate_with_ollama(
    provider: LLMProvider, text: str, target_lang: str
) -> str | None:
    # In Docker environment, use host.docker.internal to access host services
    base_url = provider.base_url or "http://host.docker.internal:11434"

    # Ensure base_url doesn't end with slash
    base_url = base_url.rstrip("/")

    model = provider.model or "deepseek-r1:1.5b"

    url = f"{base_url}/api/generate"

    prompt = f"Translate the following text to {target_lang}. Only return the translated text, no explanation.\n\n{text}"

    payload = {"model": model, "prompt": prompt, "stream": False}

    headers = {}
    if provider.api_key:
        headers["Authorization"] = f"Bearer {provider.api_key}"

    # Use a reasonable timeout
    response = httpx.post(url, json=payload, headers=headers, timeout=60.0)
    response.raise_for_status()

    result = response.json()
    response_text = result.get("response", "").strip()

    # Clean up DeepSeek thinking tags if present
    import re

    response_text = re.sub(
        r"<think>.*?</think>", "", response_text, flags=re.DOTALL
    ).strip()

    return response_text


def _translate_with_openai(
    provider: LLMProvider, text: str, target_lang: str
) -> str | None:
    api_key = provider.api_key
    if not api_key:
        logger.error("OpenAI provider requires an API key.")
        return None

    base_url = provider.base_url or "https://api.openai.com/v1"
    base_url = base_url.rstrip("/")

    url = f"{base_url}/chat/completions"

    model = provider.model or "gpt-4o-mini"

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    system_prompt = f"You are a professional translator. Translate the following text to {target_lang}. Only return the translated text, no explanation."

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
        "temperature": 0.3,
    }

    try:
        # Use a reasonable timeout
        response = httpx.post(url, json=payload, headers=headers, timeout=60.0)
        response.raise_for_status()

        result = response.json()
        translated_text = result["choices"][0]["message"]["content"].strip()
        return translated_text
    except Exception as e:
        logger.error(f"OpenAI translation error: {e}")
        return None
