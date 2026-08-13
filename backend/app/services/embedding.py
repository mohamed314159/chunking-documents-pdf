"""Encodeur Qwen/Qwen3-Embedding-0.6B (chargement paresseux, singleton)."""

import threading
from typing import List, Optional

import numpy as np

from .. import config

_model = None
_lock = threading.Lock()


def get_model():
    global _model
    with _lock:
        if _model is None:
            from sentence_transformers import SentenceTransformer

            # Le config.json de Qwen3-Embedding declare torch_dtype=bfloat16.
            # Sur CPU, le bfloat16 est emule (donc lent) et degrade la precision
            # des vecteurs : on force le float32.
            model = SentenceTransformer(
                config.EMBEDDING_MODEL_NAME,
                model_kwargs={"torch_dtype": "float32"},
            )
            model.max_seq_length = config.EMBEDDING_MAX_SEQ_LENGTH
            # Qwen3-Embedding utilise un pooling sur le dernier token :
            # le padding doit imperativement etre a gauche.
            try:
                model.tokenizer.padding_side = "left"
            except AttributeError:
                pass
            _model = model
        return _model


def embed(texts: List[str], batch_size: Optional[int] = None) -> np.ndarray:
    """Retourne une matrice (n, dim) de vecteurs L2-normalises."""
    if not texts:
        return np.zeros((0, dimension()), dtype=np.float32)
    model = get_model()
    vectors = model.encode(
        texts,
        batch_size=batch_size or config.EMBEDDING_BATCH_SIZE,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return np.asarray(vectors, dtype=np.float32)


def dimension() -> int:
    try:
        dim = get_model().get_sentence_embedding_dimension()
        return int(dim) if dim is not None else 1024
    except Exception:
        return 1024