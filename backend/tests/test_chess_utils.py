import chess
import pytest

from app.services.chess_utils import InvalidFenError, line_to_san, parse_fen, position_info, uci_to_san

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
AFTER_E4_FEN = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"


def test_parse_fen_position_initiale():
    board = parse_fen(START_FEN)
    info = position_info(board)
    assert info.trait == "white"
    assert info.numero_coup == 1
    assert info.demi_coups == 0
    assert info.coups_legaux == 20
    assert not info.echec and not info.partie_terminee


def test_parse_fen_tolere_les_espaces_autour():
    assert parse_fen(f"  {START_FEN}  ").fen() == START_FEN


def test_parse_fen_trait_aux_noirs():
    assert position_info(parse_fen(AFTER_E4_FEN)).trait == "black"


@pytest.mark.parametrize(
    "fen",
    [
        "",
        "pas une fen",
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR x KQkq - 0 1",  # trait invalide
    ],
)
def test_parse_fen_rejette_les_fen_mal_formees(fen):
    with pytest.raises(InvalidFenError):
        parse_fen(fen)


def test_parse_fen_complete_une_fen_reduite_au_placement():
    """python-chess complète les champs manquants (trait aux Blancs, aucun roque) : tolérance documentée."""
    fen = parse_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR").fen()
    assert fen == "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w - - 0 1"


def test_parse_fen_rejette_une_position_illegale():
    sans_roi_noir = "rnbq1bnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQ - 0 1"
    with pytest.raises(InvalidFenError, match="illégale"):
        parse_fen(sans_roi_noir)


def test_position_terminee_mat():
    mat_du_berger = "r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4"
    info = position_info(parse_fen(mat_du_berger))
    assert info.echec and info.partie_terminee
    assert info.coups_legaux == 0


def test_uci_to_san():
    board = parse_fen(START_FEN)
    assert uci_to_san(board, "g1f3") == "Nf3"
    assert uci_to_san(board, "e2e4") == "e4"


def test_uci_to_san_rejette_un_coup_illegal():
    board = parse_fen(START_FEN)
    with pytest.raises(ValueError, match="illégal"):
        uci_to_san(board, "e2e5")
    with pytest.raises(ValueError, match="invalide"):
        uci_to_san(board, "zz")


def test_line_to_san_ne_modifie_pas_l_echiquier():
    board = parse_fen(START_FEN)
    line = [chess.Move.from_uci(u) for u in ("e2e4", "e7e5", "g1f3")]
    assert line_to_san(board, line) == ["e4", "e5", "Nf3"]
    assert board.fen() == START_FEN
    assert line_to_san(board, []) == []
