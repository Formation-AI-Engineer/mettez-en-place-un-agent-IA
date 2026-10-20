"""Tests des routes moves / evaluate / agent avec des services factices (aucun réseau, aucun LLM)."""

import shutil

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app
from app.services import lichess, stockfish

client = TestClient(app)

AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"
AFTER_E4_URL = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR%20b%20KQkq%20e3%200%201"
AFTER_E4_UNDERSCORES = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR_b_KQkq_e3_0_1"
MAT_EN_1 = "6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1"


def faux_lichess(fen, **kwargs):
    return lichess.OpeningMoves(
        fen=fen,
        opening={"eco": "B00", "name": "King's Pawn Game"},
        total_games=1000,
        moves=[lichess.TheoreticalMove("c5", "c7c5", 600, 0.3, 0.4, 0.3)],
        in_theory=True,
        from_cache=True,
    )


def faux_stockfish(fen, depth=None, engine_path=None):
    return stockfish.Evaluation(fen, depth or 15, 35, None, "e5", "e7e5", ["e5", "Nf3"])


# --- /moves ------------------------------------------------------------------


def test_moves_ok(monkeypatch):
    monkeypatch.setattr(lichess, "get_theoretical_moves", faux_lichess)
    r = client.get(f"/api/v1/moves/{AFTER_E4_URL}")
    assert r.status_code == 200
    body = r.json()
    assert body["fen"] == AFTER_E4 and body["in_theory"] and body["from_cache"]
    assert body["opening"]["name"] == "King's Pawn Game"
    assert body["moves"] == [
        {"san": "c5", "uci": "c7c5", "games": 600, "white_rate": 0.3, "draw_rate": 0.4, "black_rate": 0.3}
    ]


def test_moves_accepte_les_underscores(monkeypatch):
    recu = {}

    def espion(fen, **kwargs):
        recu["fen"] = fen
        return faux_lichess(fen)

    monkeypatch.setattr(lichess, "get_theoretical_moves", espion)
    assert client.get(f"/api/v1/moves/{AFTER_E4_UNDERSCORES}").status_code == 200
    assert recu["fen"] == AFTER_E4


def test_moves_fen_invalide_422():
    r = client.get("/api/v1/moves/pas/une/fen")
    assert r.status_code == 422
    assert "FEN invalide" in r.json()["detail"]


def test_moves_lichess_429_donne_503_avec_retry_after(monkeypatch):
    def en_panne(fen, **kwargs):
        raise lichess.LichessRateLimited("limite atteinte")

    monkeypatch.setattr(lichess, "get_theoretical_moves", en_panne)
    r = client.get(f"/api/v1/moves/{AFTER_E4_URL}")
    assert r.status_code == 503 and r.headers["Retry-After"] == "60"
    assert "Lichess indisponible" in r.json()["detail"]


def test_moves_lichess_401_donne_503_sans_retry_after(monkeypatch):
    def en_panne(fen, **kwargs):
        raise lichess.LichessUnauthorized("jeton absent")

    monkeypatch.setattr(lichess, "get_theoretical_moves", en_panne)
    r = client.get(f"/api/v1/moves/{AFTER_E4_URL}")
    assert r.status_code == 503 and "Retry-After" not in r.headers


# --- /evaluate ---------------------------------------------------------------


def test_evaluate_ok(monkeypatch):
    monkeypatch.setattr(stockfish, "evaluate", faux_stockfish)
    r = client.get(f"/api/v1/evaluate/{AFTER_E4_URL}")
    assert r.status_code == 200
    body = r.json()
    assert body["score_cp"] == 35 and body["mate_in"] is None
    assert body["best_move"] == "e5" and body["pv"] == ["e5", "Nf3"] and not body["game_over"]


def test_evaluate_depth_transmise(monkeypatch):
    recu = {}

    def espion(fen, depth=None, engine_path=None):
        recu["depth"] = depth
        return faux_stockfish(fen, depth)

    monkeypatch.setattr(stockfish, "evaluate", espion)
    assert client.get(f"/api/v1/evaluate/{AFTER_E4_URL}?depth=8").status_code == 200
    assert recu["depth"] == 8


def test_evaluate_depth_hors_bornes_422():
    assert client.get(f"/api/v1/evaluate/{AFTER_E4_URL}?depth=99").status_code == 422


def test_evaluate_stockfish_absent_503(monkeypatch):
    def en_panne(fen, depth=None, engine_path=None):
        raise stockfish.StockfishUnavailableError("binaire introuvable")

    monkeypatch.setattr(stockfish, "evaluate", en_panne)
    r = client.get(f"/api/v1/evaluate/{AFTER_E4_URL}")
    assert r.status_code == 503 and "Stockfish indisponible" in r.json()["detail"]


@pytest.mark.skipif(shutil.which(get_settings().stockfish_path) is None, reason="Stockfish absent")
def test_evaluate_reel_mat_en_1():
    r = client.get(f"/api/v1/evaluate/{MAT_EN_1.replace(' ', '%20')}?depth=5")
    assert r.status_code == 200
    assert r.json()["mate_in"] == 1 and r.json()["best_move"] == "Ra8#"


# --- /agent/analyze ----------------------------------------------------------


def test_agent_analyze_ok(monkeypatch):
    def faux_agent(fen):
        return {
            "fen": fen,
            "trait": "black",
            "numero_coup": 1,
            "partie_terminee": False,
            "ouverture": {"eco": "B00", "name": "King's Pawn Game"},
            "coups_theoriques": [{"san": "c5"}],
            "en_theorie": True,
            "explication": "Joue c5, c'est la Sicilienne.",
            "explication_source": "llm",
            "erreurs": [],
        }

    monkeypatch.setattr("app.api.v1.agent.run_agent", faux_agent)
    r = client.post("/api/v1/agent/analyze", json={"fen": AFTER_E4})
    assert r.status_code == 200
    body = r.json()
    assert body["explication"].startswith("Joue c5") and body["evaluation"] is None and body["videos"] == []


def test_agent_analyze_fen_invalide_422():
    r = client.post("/api/v1/agent/analyze", json={"fen": "n'importe quoi"})
    assert r.status_code == 422


def test_agent_analyze_corps_manquant_422():
    assert client.post("/api/v1/agent/analyze", json={}).status_code == 422
