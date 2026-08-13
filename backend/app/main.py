"""Point d'entree FastAPI."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config, db
from routers import chunks, lots, model
from app.services import pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.ensure_schema()
    logger.info("Schema Weaviate pret (Lot / Document / Chunk).")
    if not config.GROQ_API_KEY:
        logger.warning("GROQ_API_KEY absente : les chunks seront crees sans titre.")
    yield
    pipeline.shutdown()
    db.close_client()


app = FastAPI(title="Chunking de documents PDF", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(model.router)
app.include_router(lots.router)
app.include_router(chunks.router)


@app.get("/api/health")
def health():
    client = db.get_client()
    return {"status": "ok", "weaviate_ready": client.is_ready()}