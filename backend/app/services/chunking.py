"""Découpage d'un texte en chunks pour l'indexation vectorielle.

Un chunk = quelques paragraphes consécutifs, jusqu'à `max_words` mots, avec un recouvrement
de `overlap_words` mots entre chunks successifs pour ne pas couper une idée en deux.
On ne coupe jamais au milieu d'un paragraphe sauf s'il dépasse à lui seul `max_words`.

Pourquoi ~200 mots : le modèle d'embedding (e5-small) accepte 512 tokens ; 200 mots ≈ 300 tokens
en français/anglais, marge comprise. Un chunk trop long dilue le sens, trop court perd le contexte.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    index: int
    text: str
    words: int


def _split_long_paragraph(words: list[str], max_words: int, overlap: int) -> list[list[str]]:
    """Fenêtres de `max_words` mots avec recouvrement ; la dernière s'arrête à la fin, sans résidu."""
    step = max(1, max_words - overlap)
    pieces, i = [], 0
    while True:
        pieces.append(words[i : i + max_words])
        if i + max_words >= len(words):
            return pieces
        i += step


def chunk_text(text: str, max_words: int = 200, overlap_words: int = 30) -> list[Chunk]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[list[str]] = []
    current: list[str] = []  # mots accumulés du chunk en cours

    def flush() -> None:
        if current:
            chunks.append(list(current))

    for p in paragraphs:
        words = p.split()
        if len(words) > max_words:  # paragraphe géant : découpé seul, avec recouvrement interne
            flush()
            current = []
            chunks.extend(_split_long_paragraph(words, max_words, overlap_words))
        elif current and len(current) + len(words) > max_words:
            flush()
            current = (current[-overlap_words:] if overlap_words else []) + words
        else:
            current = current + words
    flush()

    return [Chunk(index=i, text=" ".join(c), words=len(c)) for i, c in enumerate(chunks)]
