"""Gestion des lots de PDF : upload, listing, detail, telechargement, suppression."""

import io
import zipfile
from datetime import datetime, timezone
from typing import Any, List

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from weaviate.classes.query import Filter

from app import config, db, storage
from app.services import pipeline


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


def _to_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value)

router = APIRouter(prefix="/api/lots", tags=["lots"])


def _next_order_index() -> int:
    result = db.lots().query.fetch_objects(limit=10000, return_properties=["orderIndex"])
    if not result.objects:
        return 1
    return max(_to_int(o.properties.get("orderIndex")) for o in result.objects) + 1


def _documents_of(lot_id: str) -> List:
    result = db.documents().query.fetch_objects(
        filters=Filter.by_property("lotId").equal(lot_id),
        limit=1000,
    )
    return sorted(result.objects, key=lambda o: _to_int(o.properties.get("orderIndex")))


def _serialize_document(obj) -> dict:
    props = obj.properties
    return {
        "id": str(obj.uuid),
        "filename": props.get("filename", ""),
        "status": props.get("status", ""),
        "chunk_count": _to_int(props.get("chunkCount")),
        "sentence_count": _to_int(props.get("sentenceCount")),
        "threshold": props.get("threshold"),
        "error": props.get("error") or "",
        "order_index": _to_int(props.get("orderIndex")),
    }


def _serialize_lot(obj, documents) -> dict:
    props = obj.properties
    filenames = [d.properties.get("filename", "") for d in documents]
    return {
        "id": str(obj.uuid),
        "name": props.get("name", ""),
        "created_at": props.get("createdAt", ""),
        "status": props.get("status", ""),
        "pdf_count": int(props.get("pdfCount") or len(documents)),
        "chunk_count": sum(int(d.properties.get("chunkCount") or 0) for d in documents),
        "filenames": filenames,
        "first_filename": filenames[0] if filenames else "",
    }


# ------------------------------------------------------------------- upload

@router.post("")
async def create_lot(files: List[UploadFile] = File(...)):
    pdfs = [f for f in files if f.filename and f.filename.lower().endswith(".pdf")]
    if not pdfs:
        raise HTTPException(status_code=400, detail="Aucun fichier PDF fourni.")

    order_index = _next_order_index()
    lot_id = str(
        db.lots().data.insert(
            properties={
                "name": f"lot de pdf {order_index}",
                "orderIndex": order_index,
                "createdAt": datetime.now(timezone.utc).isoformat(),
                "status": config.STATUS_PENDING,
                "pdfCount": len(pdfs),
                "chunkCount": 0,
            }
        )
    )

    for index, upload in enumerate(pdfs, start=1):
        data = await upload.read()
        stored_name = storage.save_pdf(lot_id, index, _to_str(upload.filename), data)
        db.documents().data.insert(
            properties={
                "filename": upload.filename,
                "storedName": stored_name,
                "lotId": lot_id,
                "orderIndex": index,
                "status": config.STATUS_PENDING,
                "chunkCount": 0,
                "threshold": 0.0,
                "sentenceCount": 0,
                "error": "",
            }
        )

    pipeline.submit_lot(lot_id)
    return {"id": lot_id, "name": f"lot de pdf {order_index}", "pdf_count": len(pdfs)}


# ------------------------------------------------------------------ listing

@router.get("")
def list_lots():
    result = db.lots().query.fetch_objects(limit=10000)
    lots = sorted(result.objects, key=lambda o: _to_int(o.properties.get("orderIndex")))
    return [_serialize_lot(lot, _documents_of(str(lot.uuid))) for lot in lots]


@router.get("/{lot_id}")
def get_lot(lot_id: str):
    lot = db.lots().query.fetch_object_by_id(lot_id)
    if lot is None:
        raise HTTPException(status_code=404, detail="Lot introuvable.")
    documents = _documents_of(lot_id)
    payload = _serialize_lot(lot, documents)
    payload["documents"] = [_serialize_document(d) for d in documents]
    return payload


# ----------------------------------------------------------- telechargement

@router.get("/{lot_id}/download")
def download_lot(lot_id: str):
    lot = db.lots().query.fetch_object_by_id(lot_id)
    if lot is None:
        raise HTTPException(status_code=404, detail="Lot introuvable.")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for doc in _documents_of(lot_id):
            path = storage.pdf_path(lot_id, doc.properties["storedName"])
            if path.exists():
                archive.write(path, arcname=doc.properties.get("filename", path.name))
    buffer.seek(0)

    name = _to_str(lot.properties.get("name"), "lot").replace(" ", "_")
    return StreamingResponse(
        buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name}.zip"'},
    )


@router.get("/{lot_id}/documents/{document_id}/download")
def download_document(lot_id: str, document_id: str):
    doc = db.documents().query.fetch_object_by_id(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    path = storage.pdf_path(lot_id, _to_str(doc.properties.get("storedName")))
    if not path.exists():
        raise HTTPException(status_code=404, detail="Fichier absent du stockage.")
    filename = _to_str(doc.properties.get("filename")) or None
    return FileResponse(path, media_type="application/pdf", filename=filename)


# ------------------------------------------------------------------ chunks

@router.get("/{lot_id}/documents/{document_id}/chunks")
def list_chunks(lot_id: str, document_id: str):
    doc = db.documents().query.fetch_object_by_id(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document introuvable.")

    # 10000 est le plafond par defaut de Weaviate (QUERY_MAXIMUM_RESULTS) :
    # au-dela, la requete gRPC est rejetee.
    result = db.chunks().query.fetch_objects(
        filters=Filter.by_property("documentId").equal(document_id),
        limit=10000,
    )
    items = sorted(result.objects, key=lambda o: _to_int(o.properties.get("orderIndex")))

    return {
        "document": _serialize_document(doc),
        "chunks": [
            {
                "id": str(o.uuid),
                "title": o.properties.get("title", ""),
                "content": o.properties.get("content", ""),
                "text": o.properties.get("text", ""),
                "size": _to_int(o.properties.get("size")),
                "kind": o.properties.get("kind", "texte"),
                "page": _to_int(o.properties.get("page")),
                "order_index": _to_int(o.properties.get("orderIndex")),
            }
            for o in items
        ],
    }


# -------------------------------------------------------------- suppression

@router.delete("/{lot_id}")
def delete_lot(lot_id: str):
    lot = db.lots().query.fetch_object_by_id(lot_id)
    if lot is None:
        raise HTTPException(status_code=404, detail="Lot introuvable.")

    db.chunks().data.delete_many(where=Filter.by_property("lotId").equal(lot_id))
    db.documents().data.delete_many(where=Filter.by_property("lotId").equal(lot_id))
    db.lots().data.delete_by_id(lot_id)
    storage.delete_lot_files(lot_id)

    return {"deleted": lot_id}