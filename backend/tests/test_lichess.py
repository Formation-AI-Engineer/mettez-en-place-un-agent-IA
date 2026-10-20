import json
import uuid

import httpx
import pytest

from app.core.mongo import get_mongo_client
from app.services import cache
from app.services.chess_utils import InvalidFenError
from app.services.lichess import (
    LichessError,
    LichessRateLimited,
    LichessUnauthorized,
    get_theoretical_moves,
)

AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"

# Extrait réel du format de réponse de /masters
MASTERS_RESPONSE = {
    "white": 1_000_000,
    "draws": 800_000,
    "black": 600_000,
    "opening": {"eco": "B00", "name": "King's Pawn Game"},
    "moves": [
        {
            "uci": "c7c5",
            "san": "c5",
            "white": 500_000,
            "draws": 400_000,
            "black": 300_000,
            "averageRating": 2400,
        },
        {
            "uci": "e7e5",
            "san": "e5",
            "white": 400_000,
            "draws": 350_000,
            "black": 250_000,
            "averageRating": 2400,
        },
        {
            "uci": "a7a5",
            "san": "a5",
            "white": 3,
            "draws": 1,
            "black": 1,
            "averageRating": 2200,
        },  # anecdotique
    ],
    "topGames": [],
}


def fake_client(status: int = 200, body: dict | None = None, captured: list | None = None) -> httpx.Client:
    """Client httpx qui ne touche pas au réseau : il renvoie la réponse fournie."""

    def handler(request: httpx.Request) -> httpx.Response:
        if captured is not None:
            captured.append(request)
        return httpx.Response(status, json=body if body is not None else {})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_coups_theoriques_filtres_et_statistiques():
    captured: list[httpx.Request] = []
    result = get_theoretical_moves(
        AFTER_E4, use_cache=False, client=fake_client(200, MASTERS_RESPONSE, captured)
    )

    assert result.in_theory and not result.from_cache
    assert result.opening == {"eco": "B00", "name": "King's Pawn Game"}
    assert result.total_games == 2_400_000
    assert [m.san for m in result.moves] == ["c5", "e5"]  # a5 (5 parties) est sous le seuil
    c5 = result.moves[0]
    assert c5.uci == "c7c5" and c5.games == 1_200_000
    assert (c5.white_rate, c5.draw_rate, c5.black_rate) == (0.417, 0.333, 0.25)

    request = captured[0]
    assert request.url.path == "/masters"
    assert request.url.params["fen"] == AFTER_E4
    assert request.headers["User-Agent"].startswith("Chess Opening Agent")


def test_position_hors_theorie():
    body = {"white": 0, "draws": 0, "black": 0, "opening": None, "moves": [], "topGames": []}
    result = get_theoretical_moves(AFTER_E4, use_cache=False, client=fake_client(200, body))
    assert not result.in_theory and result.moves == [] and result.opening is None


def test_seuil_min_games_parametrable():
    result = get_theoretical_moves(
        AFTER_E4, min_games=1, use_cache=False, client=fake_client(200, MASTERS_RESPONSE)
    )
    assert [m.san for m in result.moves] == ["c5", "e5", "a5"]


def test_fen_invalide_sans_appel_reseau():
    with pytest.raises(InvalidFenError):
        get_theoretical_moves("pas une fen", use_cache=False, client=fake_client(200, MASTERS_RESPONSE))


@pytest.mark.parametrize(
    ("status", "exc"),
    [(401, LichessUnauthorized), (429, LichessRateLimited), (500, LichessError)],
)
def test_codes_http_en_erreur(status, exc):
    with pytest.raises(exc):
        get_theoretical_moves(AFTER_E4, use_cache=False, client=fake_client(status))


def test_timeout_devient_lichess_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("trop long", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(LichessError, match="injoignable"):
        get_theoretical_moves(AFTER_E4, use_cache=False, client=client)


def test_reponse_non_json():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>oops</html>")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(LichessError, match="illisible"):
        get_theoretical_moves(AFTER_E4, use_cache=False, client=client)


def _mongo_disponible() -> bool:
    try:
        get_mongo_client().admin.command("ping")
        return True
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _mongo_disponible(), reason="MongoDB absent (lancer dans le conteneur)")
def test_cache_mongodb(monkeypatch):
    """Premier appel : réseau + écriture du cache. Deuxième : lu depuis le cache, sans réseau."""
    collection = f"test_cache_{uuid.uuid4().hex}"
    monkeypatch.setattr("app.services.lichess.CACHE_COLLECTION", collection)
    captured: list[httpx.Request] = []
    try:
        first = get_theoretical_moves(AFTER_E4, client=fake_client(200, MASTERS_RESPONSE, captured))
        second = get_theoretical_moves(AFTER_E4, client=fake_client(500, captured=captured))
        assert not first.from_cache and second.from_cache
        assert len(captured) == 1  # le second appel n'a pas touché au réseau
        assert json.dumps(second.moves[0].__dict__) == json.dumps(first.moves[0].__dict__)
    finally:
        cache.get_database().drop_collection(collection)
