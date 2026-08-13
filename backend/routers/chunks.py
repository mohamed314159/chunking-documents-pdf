"""Consultation de l'embedding d'un chunk."""

import math
from typing import Any

from fastapi import APIRouter, HTTPException

from app import db


def _to_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default

router = APIRouter(prefix="/api/chunks", tags=["chunks"])


@router.get("/{chunk_id}/embedding")
def get_chunk_embedding(chunk_id: str):
    obj = db.chunks().query.fetch_object_by_id(chunk_id, include_vector=True)
    if obj is None:
        raise HTTPException(status_code=404, detail="Chunk introuvable.")

    vector = db.extract_vector(obj)
    norm = math.sqrt(sum(v * v for v in vector)) if vector else 0.0

    return {
        "id": str(obj.uuid),
        "title": obj.properties.get("title", ""),
        "content": obj.properties.get("content", ""),
        "text": obj.properties.get("text", ""),
        "kind": obj.properties.get("kind", "texte"),
        "size": _to_int(obj.properties.get("size")),
        "order_index": _to_int(obj.properties.get("orderIndex")),
        "document_id": obj.properties.get("documentId", ""),
        "lot_id": obj.properties.get("lotId", ""),
        "dimension": len(vector),
        "norm": norm,
        "vector": vector,
    }