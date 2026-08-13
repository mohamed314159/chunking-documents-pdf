"""Segmentation en phrases avec spaCy (fr_core_news_sm)."""

import threading
from typing import List

import spacy

from .. import config

_nlp = None
_lock = threading.Lock()

_BLOCK_SIZE = 80_000  # on decoupe le texte en blocs pour limiter la memoire


def get_nlp():
    global _nlp
    with _lock:
        if _nlp is None:
            nlp = spacy.load(config.SPACY_MODEL, exclude=["ner", "lemmatizer", "attribute_ruler"])
            nlp.max_length = 3_000_000
            _nlp = nlp
        return _nlp


def _blocks(text: str) -> List[str]:
    """Coupe le texte en blocs de ~80k caracteres, sur un saut de ligne."""
    if len(text) <= _BLOCK_SIZE:
        return [text] if text.strip() else []

    parts, start = [], 0
    while start < len(text):
        end = min(start + _BLOCK_SIZE, len(text))
        if end < len(text):
            cut = text.rfind("\n", start, end)
            if cut > start:
                end = cut
        block = text[start:end]
        if block.strip():
            parts.append(block)
        start = end
    return parts


def split_sentences(text: str) -> List[str]:
    """Retourne la liste des phrases du texte."""
    if not text or not text.strip():
        return []

    nlp = get_nlp()
    sentences: List[str] = []
    for doc in nlp.pipe(_blocks(text), batch_size=1):
        for sent in doc.sents:
            cleaned = " ".join(sent.text.split())
            if cleaned:
                sentences.append(cleaned)
    return sentences