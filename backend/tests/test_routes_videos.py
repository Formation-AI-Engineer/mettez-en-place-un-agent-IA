"""Tests de la route /videos avec un service factice (aucun réseau)."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app
from app.services import youtube

client = TestClient(app)

VIDEO = youtube.Video(
    video_id="abc123",
    title="Italian Game: complete guide",
    channel="Chaîne test",
    url="https://www.youtube.com/watch?v=abc123",
    embed_url="https://www.youtube.com/embed/abc123",
    thumbnail="https://i.ytimg.com/vi/abc123/mqdefault.jpg",
    duration_seconds=750,
    views=250_000,
    published_at="2025-01-01T00:00:00Z",
)


def faux_youtube(opening, **kwargs):
    return youtube.VideoSearch(
        opening=opening, query=f"{opening} chess opening", videos=[VIDEO], from_cache=True
    )


def test_videos_ok(monkeypatch):
    monkeypatch.setattr(youtube, "get_videos", faux_youtube)
    r = client.get("/api/v1/videos/Italian%20Game")
    assert r.status_code == 200
    body = r.json()
    assert body["opening"] == "Italian Game" and body["query"] == "Italian Game chess opening"
    assert body["count"] == 1 and body["from_cache"]
    assert body["videos"][0]["embed_url"] == "https://www.youtube.com/embed/abc123"
    assert body["videos"][0]["duration_seconds"] == 750


def test_nom_avec_deux_points(monkeypatch):
    recu = {}

    def espion(opening, **kwargs):
        recu["opening"] = opening
        return youtube.VideoSearch(opening=opening, query="", videos=[])

    monkeypatch.setattr(youtube, "get_videos", espion)
    r = client.get("/api/v1/videos/Italian%20Game%3A%20Giuoco%20Piano")
    assert r.status_code == 200 and r.json()["count"] == 0
    assert recu["opening"] == "Italian Game: Giuoco Piano"


def test_nom_trop_court():
    assert client.get("/api/v1/videos/a").status_code == 422


@pytest.mark.parametrize(
    ("exc", "fragment"),
    [
        (youtube.YouTubeQuotaExceeded("quota YouTube du jour épuisé"), "quota"),
        (youtube.YouTubeUnauthorized("clé YouTube absente"), "clé"),
        (youtube.YouTubeError("YouTube injoignable : ConnectTimeout"), "injoignable"),
    ],
)
def test_youtube_indisponible_503(monkeypatch, exc, fragment):
    def en_panne(opening, **kwargs):
        raise exc

    monkeypatch.setattr(youtube, "get_videos", en_panne)
    r = client.get("/api/v1/videos/Italian%20Game")
    assert r.status_code == 503
    assert r.json()["detail"].startswith("YouTube indisponible") and fragment in r.json()["detail"]


@pytest.mark.skipif(not get_settings().youtube_api_key, reason="YOUTUBE_API_KEY absente : test réel ignoré")
def test_videos_reel():
    r = client.get("/api/v1/videos/Sicilian%20Defense")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] >= 1
    assert all(180 <= v["duration_seconds"] <= 3600 for v in body["videos"])
