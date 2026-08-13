"""Configuration centrale de l'application, lue depuis le fichier .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# --- Weaviate ---
WEAVIATE_HOST = os.getenv("WEAVIATE_HOST", "localhost")
WEAVIATE_PORT = int(os.getenv("WEAVIATE_PORT", "8080"))
WEAVIATE_GRPC_PORT = int(os.getenv("WEAVIATE_GRPC_PORT", "50051"))

# --- Modele d'embedding ---
EMBEDDING_MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"
EMBEDDING_MODEL_URL = "https://huggingface.co/Qwen/Qwen3-Embedding-0.6B"
EMBEDDING_MAX_SEQ_LENGTH = 512
EMBEDDING_BATCH_SIZE = 16

# --- Segmenteur de phrases ---
SPACY_MODEL = "fr_core_news_sm"

# --- Groq ---
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

# --- Parametres de chunking ---
TARGET_CHUNK_SIZE = 500   # taille moyenne visee (caracteres)
MAX_CHUNK_SIZE = 600      # au-dela : decoupage (passe 1)
MIN_CHUNK_SIZE = 300      # en-dessous : fusion (passe 2)
MERGE_MAX_SIZE = 600      # plafond d'une fusion
OVERLAP_RATIO = 0.10      # overlap lors du decoupage

# --- Stockage des PDF originaux ---
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# --- CORS ---
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

# --- Statuts ---
STATUS_PENDING = "en attente"
STATUS_EXTRACTION = "extraction"
STATUS_SENTENCE_EMBEDDING = "embedding des phrases"
STATUS_CHUNKING = "chunking"
STATUS_TITLING = "titres Groq"
STATUS_INDEXING = "indexation Weaviate"
STATUS_DONE = "termine"
STATUS_ERROR = "erreur"
STATUS_RUNNING = "en cours"