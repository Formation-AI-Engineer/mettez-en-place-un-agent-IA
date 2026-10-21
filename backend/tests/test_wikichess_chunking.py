import pytest

from app.services.chunking import chunk_text
from app.services.wikichess import Line, parse_article, reconstruct_lines

# Squelette HTML reproduisant la structure d'une page ficgs.com/wikichess_N.html (texte inventé)
FIXTURE = """<html><head><title>FICGS -  Wikichess - Article 1</title></head><body>
<a href="wikichess_3.html" title="c5 : 20404 games played at FICGS, 1-0 : 35.6%, 0-1 : 34.6%, 1/2-1/2 : 29.8%">c5</a>
<a href="wikichess_5.html" title="e5 : 23674 games played at FICGS, 1-0 : 43.4%, 0-1 : 35.5%, 1/2-1/2 : 21.1%">e5</a>
<a href="wikichess_56376.html" title="a5 : 16 games played at FICGS, 1-0 : 93.8%, 0-1 : 0%, 1/2-1/2 : 6.3%">a5 ?</a>
<font size="1">(<a href="wikichess_0.html">back</a>)</font>
<table><tr><td>Position after : <b>e4</b> , &nbsp; last edited by &nbsp; Someone &nbsp; (2528)</td></tr></table>
<div align="justify">First paragraph about the &quot;King's Pawn Game&quot;. <br> <br>Second paragraph,
with a line break<br>inside it. <br> <br>============ <br> <br>Contributors : Alice, Bob<br><br>
[ECO "B00"] [Opening "King's pawn Opening"] <br><br>
<b>e5</b> : 23674 games, White ELO av : 1715, Black ELO av : 1704<br> 1-0 : 43.4% , 1/2-1/2 : 21.1% , 0-1 : 35.5%
</div></body></html>"""


def test_parse_article_complet():
    art = parse_article(FIXTURE, source_url="https://ficgs.com/wikichess_1.html")
    assert art.article_id == 1
    assert art.position_after == "e4"
    assert art.eco == "B00" and art.opening == "King's pawn Opening"
    assert art.title == "King's pawn Opening"
    assert art.contributors == ["Alice", "Bob"]
    assert art.text == (
        'First paragraph about the "King\'s Pawn Game".\n\nSecond paragraph,\nwith a line break\ninside it.'
    )
    assert "Contributors" not in art.text and "ECO" not in art.text


def test_parse_article_coups_suivants():
    art = parse_article(FIXTURE)
    assert [(m.san, m.article_id, m.games) for m in art.next_moves] == [
        ("c5", 3, 20404),
        ("e5", 5, 23674),
        ("a5", 56376, 16),  # le "?" (coup douteux) est retiré du SAN
    ]
    c5 = art.next_moves[0]
    assert (c5.white_pct, c5.draw_pct, c5.black_pct) == (35.6, 29.8, 34.6)


def test_parse_article_sans_texte():
    art = parse_article("<html><title>FICGS - Wikichess - Article 42</title><body>rien</body></html>")
    assert art.article_id == 42 and art.text == "" and art.next_moves == [] and art.eco is None
    assert art.title == "Position après "


def test_url_source_deduite_du_titre_et_liens_absolus():
    # Page réenregistrée par un navigateur : pas d'URL fournie, liens réécrits en absolu
    html = FIXTURE.replace('href="wikichess_', 'href="https://ficgs.com/wikichess_')
    art = parse_article(html)
    assert art.source_url == "https://ficgs.com/wikichess_1.html"
    assert [m.article_id for m in art.next_moves] == [m.article_id for m in parse_article(FIXTURE).next_moves]


def test_identifiant_depuis_url_si_titre_absent():
    art = parse_article("<html><body></body></html>", source_url="https://ficgs.com/wikichess_77.html")
    assert art.article_id == 77


# --- chunking ----------------------------------------------------------------


def test_chunk_regroupe_les_paragraphes_courts():
    text = "\n\n".join(f"Paragraphe {i} " + "mot " * 40 for i in range(4))  # 4 × 42 mots
    chunks = chunk_text(text, max_words=100, overlap_words=10)
    assert [c.words for c in chunks] == [
        84,
        94,
    ]  # 2 paragraphes, puis 10 mots de recouvrement + 2 paragraphes
    assert chunks[1].text.split()[:10] == chunks[0].text.split()[-10:]  # recouvrement effectif
    assert [c.index for c in chunks] == [0, 1]


def test_chunk_coupe_un_paragraphe_trop_long():
    text = " ".join(f"m{i}" for i in range(250))
    chunks = chunk_text(text, max_words=100, overlap_words=20)
    assert [c.words for c in chunks] == [100, 100, 90]
    assert chunks[1].text.split()[0] == "m80"  # pas = 100 - 20


@pytest.mark.parametrize("text", ["", "   ", "\n\n"])
def test_chunk_texte_vide(text):
    assert chunk_text(text) == []


def test_chunk_texte_court_un_seul_chunk():
    [c] = chunk_text("Une seule phrase courte.")
    assert c.words == 4 and c.index == 0


def _art(article_id, position_after, next_moves):
    from app.services.wikichess import NextMove, WikichessArticle

    return WikichessArticle(
        article_id=article_id,
        position_after=position_after,
        eco=None,
        opening=None,
        text="x",
        next_moves=[
            NextMove(san=s, article_id=i, games=1, white_pct=0, draw_pct=0, black_pct=0)
            for s, i in next_moves
        ],
    )


def test_reconstruct_lines_suit_les_liens_jusqu_a_la_racine():
    arts = [
        _art(1, "e4", [("e5", 5), ("c5", 3)]),
        _art(5, "e5", [("Nf3", 8)]),
        _art(8, "Nf3", [("Nc6", 11)]),
        _art(11, "Nc6", [("Bc4", 45)]),
        _art(45, "Bc4", []),
        _art(512, "Bb5", []),  # chaîne coupée : son parent n'est pas enregistré
    ]
    lines = reconstruct_lines(arts)
    assert lines[1] == Line(san="1. e4", fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1")
    assert lines[45].san == "1. e4 e5 2. Nf3 Nc6 3. Bc4"
    assert lines[45].fen.startswith("r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b")
    assert 512 not in lines
    assert 3 not in lines  # article 3 non fourni : pas de ligne à calculer pour lui


def test_reconstruct_lines_ignore_un_coup_illegal():
    lines = reconstruct_lines([_art(1, "e4", [("e9", 99)]), _art(99, "e9", [])])
    assert 1 in lines and 99 not in lines
