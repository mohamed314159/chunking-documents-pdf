"""Gestion des PDF originaux sur disque (necessaire pour le telechargement)."""

import re
import shutil
from pathlib import Path

from .config import STORAGE_DIR

_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_name(name: str) -> str:
    cleaned = _SAFE.sub("_", name).strip("._-")
    return cleaned or "document.pdf"


def lot_dir(lot_id: str) -> Path:
    path = STORAGE_DIR / lot_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_pdf(lot_id: str, index: int, original_name: str, data: bytes) -> str:
    stored = f"{index:03d}_{safe_name(original_name)}"
    if not stored.lower().endswith(".pdf"):
        stored += ".pdf"
    (lot_dir(lot_id) / stored).write_bytes(data)
    return stored


def pdf_path(lot_id: str, stored_name: str) -> Path:
    return STORAGE_DIR / lot_id / stored_name


def delete_lot_files(lot_id: str) -> None:
    shutil.rmtree(STORAGE_DIR / lot_id, ignore_errors=True)