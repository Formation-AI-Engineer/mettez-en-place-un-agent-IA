import shutil

import pytest

from app.core.config import get_settings
from app.services.chess_utils import InvalidFenError
from app.services.stockfish import StockfishUnavailableError, evaluate

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
MAT_EN_1_BLANCS = "6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1"  # Ra8#
MAT_EN_1_NOIRS = "r5k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1"  # Ra1#
MAT_DU_BERGER = "r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4"
DAME_EN_MOINS = "rnb1kbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"  # les Noirs sans dame

moteur_present = pytest.mark.skipif(
    shutil.which(get_settings().stockfish_path) is None, reason="Stockfish absent (lancer dans le conteneur)"
)


@moteur_present
def test_position_initiale_equilibree():
    ev = evaluate(START_FEN, depth=8)
    assert ev.mate_in is None
    assert -100 < ev.score_cp < 100
    assert ev.best_move is not None and ev.pv[0] == ev.best_move
    assert ev.best_move_uci is not None and len(ev.best_move_uci) == 4
    assert ev.depth >= 8 and not ev.game_over


@moteur_present
def test_mat_en_un_pour_les_blancs():
    ev = evaluate(MAT_EN_1_BLANCS, depth=5)
    assert ev.mate_in == 1
    assert ev.score_cp is None
    assert ev.best_move == "Ra8#"


@moteur_present
def test_mat_en_un_pour_les_noirs_est_negatif():
    """Le score est toujours du point de vue des Blancs : un mat des Noirs est négatif."""
    ev = evaluate(MAT_EN_1_NOIRS, depth=5)
    assert ev.mate_in == -1
    assert ev.best_move == "Ra1#"


@moteur_present
def test_avantage_materiel_donne_un_score_positif():
    ev = evaluate(DAME_EN_MOINS, depth=6)
    assert ev.score_cp is not None and ev.score_cp > 300


def test_position_deja_matee_sans_lancer_le_moteur():
    ev = evaluate(MAT_DU_BERGER, engine_path="/chemin/inexistant")
    assert ev.game_over and ev.mate_in == 0
    assert ev.best_move is None and ev.pv == []


def test_fen_invalide():
    with pytest.raises(InvalidFenError):
        evaluate("n'importe quoi")


def test_moteur_introuvable():
    with pytest.raises(StockfishUnavailableError):
        evaluate(START_FEN, engine_path="/chemin/inexistant")
