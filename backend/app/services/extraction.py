"""Extraction du texte et des tableaux d'un PDF avec pdfplumber."""

import re
from pathlib import Path
from typing import Dict, List, Tuple

import pdfplumber

_HYPHEN_BREAK = re.compile(r"(\w)-\n(\w)")
_MULTI_SPACE = re.compile(r"[ \t\u00a0]+")
_MULTI_NEWLINE = re.compile(r"\n{3,}")


def clean_text(raw: str) -> str:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = _HYPHEN_BREAK.sub(r"\1\2", text)      # recolle les mots coupes en fin de ligne
    text = _MULTI_SPACE.sub(" ", text)
    text = _MULTI_NEWLINE.sub("\n\n", text)
    return text.strip()


def _outside_tables(bboxes: List[Tuple[float, float, float, float]]):
    """Predicat pdfplumber : ne garde que les objets hors des zones de tableau.

    Un objet est considere dans un tableau si son centre tombe dans la boite.
    """
    def keep(obj) -> bool:
        h_mid = (obj["x0"] + obj["x1"]) / 2
        v_mid = (obj["top"] + obj["bottom"]) / 2
        for x0, top, x1, bottom in bboxes:
            if x0 <= h_mid < x1 and top <= v_mid < bottom:
                return False
        return True

    return keep


def extract_pdf(path: Path) -> Tuple[str, List[Dict]]:
    """Retourne (texte_hors_tableaux, tableaux).

    Le texte exclut les zones occupees par les tableaux : ceux-ci sont traites
    a part sous forme cle : valeur. Sans cette exclusion, le contenu des
    tableaux apparaissait deux fois, en chunks `texte` et en chunks `tableau`.
    """
    pages_text: List[str] = []
    tables: List[Dict] = []

    with pdfplumber.open(str(path)) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            try:
                found = page.find_tables() or []
            except Exception:
                found = []

            bboxes = []
            for table in found:
                try:
                    rows = table.extract()
                except Exception:
                    continue
                if rows and len(rows) >= 2:
                    tables.append({"page": page_number, "rows": rows})
                    bboxes.append(table.bbox)

            try:
                source = page.filter(_outside_tables(bboxes)) if bboxes else page
                page_text = source.extract_text() or ""
            except Exception:
                page_text = ""
            if page_text.strip():
                pages_text.append(page_text)

    return clean_text("\n".join(pages_text)), tables