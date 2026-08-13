"""Orchestration asynchrone du traitement d'un lot.

Un unique worker traite les lots l'un apres l'autre : le modele Qwen et
spaCy ne sont charges qu'une fois, et deux PDF ne se disputent jamais le CPU.
Les statuts sont persistes dans Weaviate.
"""

import logging
import traceback
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List

from weaviate.classes.query import Filter

from .. import config, db, storage
from . import chunking, embedding, extraction, sentences, tables, titling

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pipeline")


def submit_lot(lot_id: str) -> None:
    _executor.submit(_safe_process_lot, lot_id)


def shutdown() -> None:
    _executor.shutdown(wait=False, cancel_futures=True)


# ------------------------------------------------------------------- helpers

def _update_document(doc_id: str, **props) -> None:
    db.documents().data.update(uuid=doc_id, properties=props)


def _update_lot(lot_id: str, **props) -> None:
    db.lots().data.update(uuid=lot_id, properties=props)


def _lot_documents(lot_id: str) -> List:
    result = db.documents().query.fetch_objects(
        filters=Filter.by_property("lotId").equal(lot_id),
        limit=1000,
    )
    return sorted(result.objects, key=lambda o: o.properties.get("orderIndex", 0))


# -------------------------------------------------------------------- worker

def _safe_process_lot(lot_id: str) -> None:
    try:
        _process_lot(lot_id)
    except Exception:
        logger.error("Echec du traitement du lot %s :\n%s", lot_id, traceback.format_exc())
        try:
            _update_lot(lot_id, status=config.STATUS_ERROR)
        except Exception:
            pass


def _process_lot(lot_id: str) -> None:
    _update_lot(lot_id, status=config.STATUS_RUNNING)

    documents = _lot_documents(lot_id)
    total_chunks = 0
    has_error = False

    for doc in documents:
        try:
            total_chunks += _process_document(lot_id, str(doc.uuid), doc.properties)
        except Exception:
            has_error = True
            logger.error("Echec du document %s :\n%s", doc.uuid, traceback.format_exc())
            _update_document(
                str(doc.uuid),
                status=config.STATUS_ERROR,
                error=traceback.format_exc(limit=3)[:900],
            )

    _update_lot(
        lot_id,
        status=config.STATUS_ERROR if has_error else config.STATUS_DONE,
        chunkCount=total_chunks,
    )


def _process_document(lot_id: str, doc_id: str, props: Dict) -> int:
    path = storage.pdf_path(lot_id, props["storedName"])

    # --- A. extraction -------------------------------------------------
    _update_document(doc_id, status=config.STATUS_EXTRACTION, error="")
    text, raw_tables = extraction.extract_pdf(path)

    # --- B + C. phrases et embeddings de phrases -----------------------
    _update_document(doc_id, status=config.STATUS_SENTENCE_EMBEDDING)
    sentence_list = sentences.split_sentences(text)
    sentence_vectors = embedding.embed(sentence_list)

    # --- D + E + F + passes 1 et 2 -------------------------------------
    _update_document(doc_id, status=config.STATUS_CHUNKING)
    text_chunks, threshold = chunking.build_chunks(sentence_list, sentence_vectors)
    table_chunks = tables.tables_to_chunks(raw_tables)

    records: List[Dict] = []
    for content in text_chunks:
        records.append({"content": content, "kind": "texte", "page": 0})
    for item in table_chunks:
        records.append({"content": item["text"], "kind": "tableau", "page": item["page"]})

    if not records:
        _update_document(
            doc_id,
            status=config.STATUS_DONE,
            chunkCount=0,
            threshold=float(threshold),
            sentenceCount=len(sentence_list),
        )
        return 0

    # --- Titre / contexte via Groq -------------------------------------
    _update_document(doc_id, status=config.STATUS_TITLING)
    for record in records:
        record["title"] = titling.generate_title(record["content"])
        record["text"] = (
            f"{record['title']}\n{record['content']}" if record["title"] else record["content"]
        )

    # --- Embedding final + indexation Weaviate -------------------------
    _update_document(doc_id, status=config.STATUS_INDEXING)
    vectors = embedding.embed([r["text"] for r in records])

    collection = db.chunks()
    with collection.batch.dynamic() as batch:
        for index, record in enumerate(records):
            batch.add_object(
                properties={
                    "title": record["title"],
                    "content": record["content"],
                    "text": record["text"],
                    "size": len(record["content"]),
                    "orderIndex": index,
                    "kind": record["kind"],
                    "page": int(record["page"]),
                    "documentId": doc_id,
                    "lotId": lot_id,
                },
                vector=vectors[index].tolist(),
            )

    _update_document(
        doc_id,
        status=config.STATUS_DONE,
        chunkCount=len(records),
        threshold=float(threshold),
        sentenceCount=len(sentence_list),
    )
    return len(records)