"""Semantic chunking.

1. Calibration du seuil de similarite par recherche dichotomique, pour
   obtenir une taille moyenne de chunk proche de TARGET_CHUNK_SIZE.
2. Regroupement : une phrase rejoint le chunk courant si sa similarite
   cosinus avec la phrase precedente depasse le seuil.
3. Passe 1 : decoupage des chunks > MAX_CHUNK_SIZE (caracteres bruts, overlap 10%).
4. Passe 2 : fusion iterative des chunks < MIN_CHUNK_SIZE (plafond MERGE_MAX_SIZE).
"""

import math
from typing import List

import numpy as np

from .. import config

JOIN = " "


# ---------------------------------------------------------------- similarites

def consecutive_similarities(vectors: np.ndarray) -> np.ndarray:
    """sims[i] = cos(phrase_i, phrase_i-1), pour i de 1 a n-1."""
    if vectors.shape[0] < 2:
        return np.zeros(0, dtype=np.float32)
    # Les vecteurs sont deja L2-normalises : le cosinus est un produit scalaire.
    return np.sum(vectors[1:] * vectors[:-1], axis=1).astype(np.float32)


# ------------------------------------------------------------------ groupement

def group_sentences(sentences: List[str], sims: np.ndarray, threshold: float) -> List[List[int]]:
    """Retourne la liste des chunks, chaque chunk etant une liste d'indices de phrases."""
    if not sentences:
        return []

    groups: List[List[int]] = [[0]]
    for i in range(1, len(sentences)):
        if sims[i - 1] > threshold:
            groups[-1].append(i)
        else:
            groups.append([i])
    return groups


def _group_sizes(sentences: List[str], groups: List[List[int]]) -> List[int]:
    return [len(JOIN.join(sentences[i] for i in group)) for group in groups]


def _mean_size(sentences: List[str], sims: np.ndarray, threshold: float) -> float:
    groups = group_sentences(sentences, sims, threshold)
    if not groups:
        return 0.0
    sizes = _group_sizes(sentences, groups)
    return sum(sizes) / len(sizes)


# ----------------------------------------------------------------- calibration

def calibrate_threshold(sentences: List[str], sims: np.ndarray, iterations: int = 40) -> float:
    """Recherche dichotomique du seuil donnant une taille moyenne ~ TARGET_CHUNK_SIZE.

    La taille moyenne est decroissante en fonction du seuil : plus le seuil est
    haut, plus il y a de ruptures, donc plus les chunks sont petits.
    """
    target = config.TARGET_CHUNK_SIZE
    if sims.size == 0:
        return 0.0

    low, high = float(sims.min()), float(sims.max())
    if math.isclose(low, high):
        return low

    best_threshold, best_gap = low, float("inf")

    for _ in range(iterations):
        mid = (low + high) / 2.0
        mean = _mean_size(sentences, sims, mid)

        gap = abs(mean - target)
        if gap < best_gap:
            best_gap, best_threshold = gap, mid

        if mean > target:
            low = mid       # chunks trop gros -> il faut plus de ruptures -> seuil plus haut
        else:
            high = mid      # chunks trop petits -> seuil plus bas

    return best_threshold


# ------------------------------------------------------- passe 1 : trop grands

def split_large_chunk(text: str) -> List[str]:
    """Decoupe un chunk > MAX_CHUNK_SIZE en x morceaux, sur les caracteres bruts.

    x = ceil(taille / TARGET_CHUNK_SIZE), avec un overlap de OVERLAP_RATIO.
    La longueur d'un morceau verifie : L = x*plen - (x-1)*overlap, avec
    overlap = OVERLAP_RATIO * plen, d'ou plen = L / ((1 - r) * x + r).
    """
    length = len(text)
    if length <= config.MAX_CHUNK_SIZE:
        return [text]

    x = math.ceil(length / config.TARGET_CHUNK_SIZE)
    if x < 2:
        return [text]

    ratio = config.OVERLAP_RATIO
    part_len = math.ceil(length / ((1.0 - ratio) * x + ratio))
    overlap = max(1, int(round(part_len * ratio)))
    step = max(1, part_len - overlap)

    parts: List[str] = []
    for i in range(x):
        start = i * step
        if start >= length:
            break
        end = length if i == x - 1 else min(start + part_len, length)
        piece = text[start:end].strip()
        if piece:
            parts.append(piece)

    return parts or [text]


def split_large_chunks(chunks: List[str]) -> List[str]:
    result: List[str] = []
    for chunk in chunks:
        result.extend(split_large_chunk(chunk))
    return result


# ------------------------------------------------------- passe 2 : trop petits

def merge_small_chunks(chunks: List[str], join: str = JOIN) -> List[str]:
    """Fusionne iterativement les chunks < MIN_CHUNK_SIZE.

    Priorite au chunk precedent, puis au suivant, sans jamais depasser
    MERGE_MAX_SIZE. On repete tant qu'une fusion reste possible.

    `join` permet de reutiliser la regle sur les chunks de tableaux, qui sont
    assembles avec un saut de ligne et non une espace.
    """
    current = [c for c in chunks if c.strip()]

    while True:
        merged_something = False
        i = 0
        while i < len(current):
            if len(current[i]) >= config.MIN_CHUNK_SIZE:
                i += 1
                continue

            # 1) avec le precedent
            if i > 0 and len(current[i - 1]) + len(join) + len(current[i]) <= config.MERGE_MAX_SIZE:
                current[i - 1] = current[i - 1] + join + current[i]
                del current[i]
                merged_something = True
                continue

            # 2) avec le suivant
            if i < len(current) - 1 and len(current[i]) + len(join) + len(current[i + 1]) <= config.MERGE_MAX_SIZE:
                current[i] = current[i] + join + current[i + 1]
                del current[i + 1]
                merged_something = True
                continue

            # 3) on le laisse tel quel
            i += 1

        if not merged_something:
            return current


# ------------------------------------------------------------------ pipeline

def build_chunks(sentences: List[str], vectors: np.ndarray) -> tuple:
    """Retourne (chunks, seuil_utilise)."""
    if not sentences:
        return [], 0.0

    sims = consecutive_similarities(vectors)
    threshold = calibrate_threshold(sentences, sims)
    groups = group_sentences(sentences, sims, threshold)

    raw_chunks = [JOIN.join(sentences[i] for i in group).strip() for group in groups]
    raw_chunks = [c for c in raw_chunks if c]

    chunks = split_large_chunks(raw_chunks)
    chunks = merge_small_chunks(chunks)

    return chunks, threshold