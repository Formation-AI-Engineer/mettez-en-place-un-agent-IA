"""Analyse des articles Wikichess (ficgs.com/wikichess_N.html).

Un article = une position de l'arbre des ouvertures : un texte explicatif (souvent issu de Wikipédia),
les contributeurs, le code ECO et le nom de l'ouverture, puis les coups suivants avec les statistiques
des parties FICGS. Les pages sont en anglais, encodées en ISO-8859-1.

Ce module ne fait aucun accès réseau : il reçoit du HTML (fichier enregistré ou téléchargé par ailleurs).
"""

import html
import re
from dataclasses import dataclass, field

import chess
from bs4 import BeautifulSoup

SEPARATOR = "============"
_ARTICLE_ID = re.compile(r"wikichess_(\d+)\.html")
_TAG = re.compile(r'\[(ECO|Opening) "([^"]*)"\]')
# L'ordre des pourcentages varie selon l'endroit de la page : on les lit séparément.
_GAMES = re.compile(r"(\d+) games")
_PCT = {k: re.compile(rf"{re.escape(k)} : ([\d.]+)%") for k in ("1-0", "1/2-1/2", "0-1")}


def _stats(s: str) -> dict[str, float] | None:
    g = _GAMES.search(s)
    pcts = {k: r.search(s) for k, r in _PCT.items()}
    if not g or not all(pcts.values()):
        return None
    return {"games": int(g.group(1)), **{k: float(m.group(1)) for k, m in pcts.items()}}


@dataclass(frozen=True)
class NextMove:
    san: str
    article_id: int | None
    games: int
    white_pct: float
    draw_pct: float
    black_pct: float


@dataclass(frozen=True)
class WikichessArticle:
    article_id: int
    position_after: str  # ex. "e4" (dernier coup ou ligne affichée par la page)
    eco: str | None
    opening: str | None
    text: str  # texte explicatif, paragraphes séparés par une ligne vide
    contributors: list[str] = field(default_factory=list)
    next_moves: list[NextMove] = field(default_factory=list)
    source_url: str = ""

    @property
    def title(self) -> str:
        return self.opening or f"Position après {self.position_after}"


@dataclass(frozen=True)
class Line:
    """Séquence de coups depuis la position initiale jusqu'à l'article, et FEN résultante."""

    san: str  # "1. e4 e5 2. Nf3 Nc6 3. Bc4"
    fen: str


# Une page ne donne que son dernier coup. Les racines de l'arbre (après 1. e4 / 1. d4) sont connues ;
# la position initiale (article 0) n'est pas un article qu'on enregistre.
ROOT_ARTICLES: dict[int, str] = {1: "e4", 2: "d4"}


def reconstruct_lines(articles: list[WikichessArticle]) -> dict[int, Line]:
    """Reconstitue la ligne complète de chaque article à partir des liens « coups suivants ».

    Un article B listé comme coup suivant de A a pour parent A. On remonte jusqu'à une racine connue ;
    si la chaîne est coupée (page intermédiaire non enregistrée), l'article n'a pas de ligne.
    """
    parent: dict[int, tuple[int, str]] = {}
    for a in articles:
        for m in a.next_moves:
            if m.article_id is not None and m.article_id not in parent:
                parent[m.article_id] = (a.article_id, m.san)

    lines: dict[int, Line] = {}
    for a in articles:
        moves, cur, seen = [], a.article_id, set()
        while cur in parent and cur not in seen:
            seen.add(cur)
            cur, san = parent[cur]
            moves.append(san)
        if cur not in ROOT_ARTICLES:
            continue
        moves.append(ROOT_ARTICLES[cur])
        moves.reverse()
        board = chess.Board()
        try:
            for san in moves:
                board.push_san(san)
        except ValueError:
            continue  # coup illisible : ligne inconnue plutôt que fausse
        lines[a.article_id] = Line(san=chess.Board().variation_san(board.move_stack), fen=board.fen())
    return lines


def article_id_from(text: str) -> int | None:
    m = _ARTICLE_ID.search(text)
    return int(m.group(1)) if m else None


def _clean(s: str) -> str:
    return re.sub(r"[ \t\xa0]+", " ", html.unescape(s)).strip()


def parse_article(raw_html: str, source_url: str = "") -> WikichessArticle:
    soup = BeautifulSoup(raw_html, "html.parser")

    # Identifiant : <title>FICGS - Wikichess - Article 1</title>, sinon l'URL
    title = soup.title.get_text() if soup.title else ""
    m = re.search(r"Article (\d+)", title)
    article_id = int(m.group(1)) if m else (article_id_from(source_url) or 0)
    if not source_url and article_id:
        source_url = f"https://ficgs.com/wikichess_{article_id}.html"

    # "Position after : <b>e4</b> , last edited by ..."
    position_after = ""
    marker = soup.find(string=re.compile(r"Position after"))
    if marker:
        b = marker.find_next("b")
        position_after = _clean(b.get_text()) if b else ""

    # Texte explicatif : <div align="justify"> ... ============ ... Contributors : ...
    text, contributors = "", []
    div = soup.find("div", attrs={"align": "justify"})
    if div:
        for br in div.find_all("br"):
            br.replace_with("\n")
        full = _clean_block(div.get_text())
        body, _, tail = full.partition(SEPARATOR)
        text = body.strip()
        cm = re.search(r"Contributors\s*:\s*(.+)", tail)
        if cm:
            contributors = [c.strip() for c in cm.group(1).split(",") if c.strip()]

    # [ECO "B00"] [Opening "King's pawn Opening"]
    tags = dict(_TAG.findall(soup.get_text()))
    eco, opening = tags.get("ECO") or None, (_clean(tags["Opening"]) if tags.get("Opening") else None)

    # Coups suivants : liens <a href="wikichess_3.html" title="c5 : 20404 games..., 1-0 : 35.6%, ...">c5</a>
    next_moves = []
    for a in soup.find_all("a", href=_ARTICLE_ID, title=True):
        stats = _stats(a["title"])
        if not stats:
            continue  # lien "back", ou position sans statistiques
        next_moves.append(
            NextMove(
                san=_clean(a.get_text()).rstrip(" ?!"),
                article_id=article_id_from(a["href"]),
                games=int(stats["games"]),
                white_pct=stats["1-0"],
                draw_pct=stats["1/2-1/2"],
                black_pct=stats["0-1"],
            )
        )

    return WikichessArticle(
        article_id=article_id,
        position_after=position_after,
        eco=eco,
        opening=opening,
        text=text,
        contributors=contributors,
        next_moves=next_moves,
        source_url=source_url,
    )


def _clean_block(s: str) -> str:
    """Normalise un bloc : espaces compactés, paragraphes séparés par une ligne vide."""
    lines = [re.sub(r"[ \t\xa0]+", " ", html.unescape(line)).strip() for line in s.splitlines()]
    out, blank = [], False
    for line in lines:
        if line:
            out.append(line)
            blank = False
        elif not blank and out:
            out.append("")
            blank = True
    return "\n".join(out).strip()
