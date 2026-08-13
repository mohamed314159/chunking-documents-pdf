"""Informations sur le modele d'embedding utilise."""

from fastapi import APIRouter

from app import config

router = APIRouter(prefix="/api", tags=["model"])


@router.get("/model")
def get_model_info():
    return {
        "name": config.EMBEDDING_MODEL_NAME,
        "source": "Hugging Face",
        "url": config.EMBEDDING_MODEL_URL,
        "llm_provider": "Groq",
        "llm_model": config.GROQ_MODEL,
        "llm_configured": bool(config.GROQ_API_KEY),
    }