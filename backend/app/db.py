"""Client Weaviate et definition du schema (Lot / Document / Chunk).

Weaviate est l'unique couche de persistance : aucune base annexe.
Les trois collections sont en `vectorizer: none` — c'est FastAPI qui
calcule et fournit les vecteurs.
"""

import threading
from typing import Optional

import weaviate
from weaviate.classes.config import Configure, DataType, Property

from . import config

_client: Optional[weaviate.WeaviateClient] = None
_lock = threading.Lock()

LOT = "Lot"
DOCUMENT = "Document"
CHUNK = "Chunk"


def get_client() -> weaviate.WeaviateClient:
    """Retourne le client Weaviate partage (connexion paresseuse)."""
    global _client
    with _lock:
        if _client is None or not _client.is_connected():
            _client = weaviate.connect_to_local(
                host=config.WEAVIATE_HOST,
                port=config.WEAVIATE_PORT,
                grpc_port=config.WEAVIATE_GRPC_PORT,
                skip_init_checks=True,
            )
        return _client


def close_client() -> None:
    global _client
    with _lock:
        if _client is not None:
            try:
                _client.close()
            finally:
                _client = None


def ensure_schema() -> None:
    """Cree les collections si elles n'existent pas deja."""
    client = get_client()
    existing = set(client.collections.list_all().keys())

    if LOT not in existing:
        client.collections.create(
            name=LOT,
            vectorizer_config=Configure.Vectorizer.none(),
            properties=[
                Property(name="name", data_type=DataType.TEXT),
                Property(name="orderIndex", data_type=DataType.INT),
                Property(name="createdAt", data_type=DataType.TEXT),
                Property(name="status", data_type=DataType.TEXT),
                Property(name="pdfCount", data_type=DataType.INT),
                Property(name="chunkCount", data_type=DataType.INT),
            ],
        )

    if DOCUMENT not in existing:
        client.collections.create(
            name=DOCUMENT,
            vectorizer_config=Configure.Vectorizer.none(),
            properties=[
                Property(name="filename", data_type=DataType.TEXT),
                Property(name="storedName", data_type=DataType.TEXT),
                Property(name="lotId", data_type=DataType.TEXT),
                Property(name="orderIndex", data_type=DataType.INT),
                Property(name="status", data_type=DataType.TEXT),
                Property(name="chunkCount", data_type=DataType.INT),
                Property(name="threshold", data_type=DataType.NUMBER),
                Property(name="sentenceCount", data_type=DataType.INT),
                Property(name="error", data_type=DataType.TEXT),
            ],
        )

    if CHUNK not in existing:
        client.collections.create(
            name=CHUNK,
            vectorizer_config=Configure.Vectorizer.none(),
            properties=[
                Property(name="title", data_type=DataType.TEXT),
                Property(name="content", data_type=DataType.TEXT),
                Property(name="text", data_type=DataType.TEXT),
                Property(name="size", data_type=DataType.INT),
                Property(name="orderIndex", data_type=DataType.INT),
                Property(name="kind", data_type=DataType.TEXT),
                Property(name="page", data_type=DataType.INT),
                Property(name="documentId", data_type=DataType.TEXT),
                Property(name="lotId", data_type=DataType.TEXT),
            ],
        )


def lots():
    return get_client().collections.get(LOT)


def documents():
    return get_client().collections.get(DOCUMENT)


def chunks():
    return get_client().collections.get(CHUNK)


def extract_vector(obj) -> list:
    """Normalise le champ `vector` renvoye par le client v4 (dict ou liste)."""
    vec = getattr(obj, "vector", None)
    if vec is None:
        return []
    if isinstance(vec, dict):
        if "default" in vec:
            return list(vec["default"])
        for value in vec.values():
            return list(value)
        return []
    return list(vec)