"""OpenAI-compatible clients for Qwen Cloud and Nosana."""
from __future__ import annotations

from openai import OpenAI

from . import config

TIMEOUT_S = 60.0
MAX_RETRIES = 2


def qwen_client() -> OpenAI:
    return OpenAI(api_key=config.need("QWEN_API_KEY"), base_url=config.QWEN_BASE_URL,
                  timeout=TIMEOUT_S, max_retries=MAX_RETRIES)


def nosana_client() -> OpenAI:
    return OpenAI(api_key=config.need("NOSANA_API_KEY"), base_url=config.NOSANA_BASE_URL,
                  timeout=TIMEOUT_S, max_retries=MAX_RETRIES)


def nosana_model(client: OpenAI) -> str:
    """Use NOSANA_MODEL, else the first model Nosana is currently serving."""
    configured = config.get("NOSANA_MODEL")
    if configured:
        return configured
    models = [m.id for m in client.models.list().data
              if not any(tag in m.id.lower() for tag in ("embed", "rerank"))]
    if not models:
        raise RuntimeError("Nosana is serving no models right now; set NOSANA_MODEL in .env.")
    return models[0]


def chat(client: OpenAI, model: str, prompt: str,
         system: str = "You are a helpful assistant. Be brief.") -> str:
    assert prompt.strip(), "prompt must be non-empty"
    reply = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
    )
    content = reply.choices[0].message.content
    return (content or "").strip()
