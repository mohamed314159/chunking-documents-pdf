"""Generation d'un titre / contexte de 10 mots maximum via l'API Groq."""

import logging
import time
from typing import Optional

from .. import config

logger = logging.getLogger(__name__)

_client = None

SYSTEM_PROMPT = (
    "Tu es un assistant qui resume des extraits de documents en francais. "
    "Tu reponds uniquement par un titre court, sans guillemets, sans ponctuation finale, "
    "sans phrase d'introduction."
)

USER_PROMPT = (
    "Donne un titre ou un contexte de 10 mots maximum, en francais, "
    "qui resume l'extrait suivant.\n\nExtrait :\n{chunk}"
)


def get_client():
    global _client
    if not config.GROQ_API_KEY:
        return None
    if _client is None:
        from groq import Groq

        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


def _normalize(raw: str) -> str:
    title = " ".join(raw.strip().split())
    title = title.strip('"\'`').strip()
    if title.lower().startswith("titre :"):
        title = title[7:].strip()
    words = title.split()
    return " ".join(words[:10])


def generate_title(chunk: str, retries: int = 3) -> str:
    """Retourne le titre, ou une chaine vide si Groq est indisponible."""
    client = get_client()
    if client is None:
        return ""

    excerpt = chunk[:1500]
    for attempt in range(retries):
        try:
            response = client.chat.completions.create(
                model=config.GROQ_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": USER_PROMPT.format(chunk=excerpt)},
                ],
                temperature=0.2,
                max_tokens=40,
            )
            return _normalize(response.choices[0].message.content or "")
        except Exception as exc:  # rate limit, reseau, quota...
            wait = 2 ** attempt
            logger.warning("Groq : echec (tentative %s/%s) : %s", attempt + 1, retries, exc)
            if attempt < retries - 1:
                time.sleep(wait)

    return ""