"""Transformation des tableaux en documents cle : valeur, puis en chunks ~500."""

import math
from typing import Dict, List

from .. import config
from .chunking import merge_small_chunks, split_large_chunk

BLOCK_SEPARATOR = "\n"
PAIR_SEPARATOR = " | "


def _clean(cell) -> str:
    return " ".join(str(cell or "").split())


def table_to_blocks(table: Dict) -> List[str]:
    """Une ligne du tableau -> un bloc `en-tete : valeur | en-tete : valeur`."""
    rows = table.get("rows") or []
    if len(rows) < 2:
        return []

    header = [_clean(c) for c in rows[0]]
    blocks: List[str] = []

    for row in rows[1:]:
        pairs = []
        for index, cell in enumerate(row):
            value = _clean(cell)
            if not value:
                continue
            key = header[index] if index < len(header) and header[index] else f"colonne {index + 1}"
            pairs.append(f"{key} : {value}")
        if pairs:
            blocks.append(PAIR_SEPARATOR.join(pairs))

    return blocks


def blocks_to_chunks(blocks: List[str]) -> List[str]:
    """Regroupe les blocs pour rester proche de TARGET_CHUNK_SIZE caracteres.

    Le remplissage vise `total / n` plutot que TARGET_CHUNK_SIZE directement,
    avec n = ceil(total / TARGET_CHUNK_SIZE). Un remplissage glouton a 500
    laissait un reliquat minuscule en fin de tableau (chunks de ~120
    caracteres) que la passe de fusion ne pouvait pas absorber sans depasser
    MERGE_MAX_SIZE. Repartir equitablement supprime le probleme a la source.
    """
    if not blocks:
        return []

    total = sum(len(b) for b in blocks) + len(BLOCK_SEPARATOR) * (len(blocks) - 1)
    count = max(1, math.ceil(total / config.TARGET_CHUNK_SIZE))
    target = total / count

    chunks: List[str] = []
    buffer = ""

    for block in blocks:
        if not buffer:
            buffer = block
            continue

        candidate = buffer + BLOCK_SEPARATOR + block
        # On ferme au plus proche de la cible : fermer des le premier
        # depassement desequilibrait les chunks (251/360/486 au lieu de tiers
        # egaux). On ne ferme que s'il reste des chunks a remplir.
        reste_des_chunks = len(chunks) < count - 1
        if reste_des_chunks and abs(len(candidate) - target) > abs(len(buffer) - target):
            chunks.append(buffer)
            buffer = block
        else:
            buffer = candidate

    if buffer:
        chunks.append(buffer)

    result: List[str] = []
    for chunk in chunks:
        result.extend(split_large_chunk(chunk) if len(chunk) > config.MAX_CHUNK_SIZE else [chunk])

    # Meme passe de fusion que pour le texte : sans elle, la derniere tranche
    # d'un tableau pouvait rester minuscule (on observait des chunks de 124
    # caracteres). La fusion reste interne au tableau courant.
    return merge_small_chunks(result, join=BLOCK_SEPARATOR)


def tables_to_chunks(tables: List[Dict]) -> List[Dict]:
    """Retourne [{'text': ..., 'page': ...}] pour l'ensemble des tableaux."""
    output: List[Dict] = []
    for table in tables:
        blocks = table_to_blocks(table)
        for chunk in blocks_to_chunks(blocks):
            output.append({"text": chunk, "page": table.get("page", 0)})
    return output