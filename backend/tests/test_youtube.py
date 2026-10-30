"""Tests du service YouTube avec un client httpx factice : aucun réseau, aucune clé réelle."""

import httpx
import pytest

from app.core.config import get_settings
from app.services import youtube
from app.services.youtube import (
    YouTubeError,
    YouTubeQuotaExceeded,
    YouTubeUnauthorized,
    get_videos,
    parse_duration,
)


def _item(video_id: str, title: str) -> dict:
    return {
        "id": {"kind": "youtube#video", "videoId": video_id},
        "snippet": {
            "title": title,
            "channelTitle": "Chaîne test",
            "publishedAt": "2025-01-01T00:00:00Z",
            "thumbnails": {"medium": {"url": f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg"}},
        },
    }


def _detail(video_id: str, duration: str, views: int) -> dict:
    return {"id": video_id, "contentDetails": {"duration": duration}, "statistics": {"viewCount": str(views)}}


# Extraits réels du format de réponse de search.list puis videos.list
SEARCH_RESPONSE = {
    "items": [
        _item("short1", "Italian Game in 60 seconds #shorts"),
        _item("good1", "Italian Game: complete guide"),
        _item("rare1", "My first Italian Game"),
        _item("long1", "Italian Game 4 hour masterclass"),
        _item("good2", "Learn the Italian Game"),
        _item("good3", "Italian Game traps"),
        _item("good4", "Italian Game for beginners"),
    ]
}
VIDEOS_RESPONSE = {
    "items": [
        _detail("short1", "PT58S", 900_000),
        _detail("good1", "PT12M30S", 250_000),
        _detail("rare1", "PT10M", 12),
        _detail("long1", "PT4H2M", 50_000),
        _detail("good2", "PT8M", 40_000),
        _detail("good3", "PT1H", 9_000),
        _detail("good4", "PT20M", 5_000),
    ]
}


def fake_client(
    search_status: int = 200,
    search_body: dict | None = None,
    videos_body: dict | None = None,
    captured: list | None = None,
) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if captured is not None:
            captured.append(request)
        if request.url.path.endswith("/search"):
            return httpx.Response(search_status, json=search_body if search_body is not None else {})
        return httpx.Response(200, json=videos_body if videos_body is not None else {})

    return httpx.Client(transport=httpx.MockTransport(handler))


@pytest.fixture(autouse=True)
def cle_de_test(monkeypatch):
    monkeypatch.setattr(get_settings(), "youtube_api_key", "cle-de-test")


@pytest.mark.parametrize(
    ("iso", "seconds"),
    [
        ("PT58S", 58),
        ("PT12M30S", 750),
        ("PT1H", 3600),
        ("PT4H2M", 14520),
        ("P1DT2H", 93600),
        ("", 0),
        ("n'importe", 0),
    ],
)
def test_parse_duration(iso, seconds):
    assert parse_duration(iso) == seconds


def test_videos_filtrees_et_limitees():
    captured: list[httpx.Request] = []
    result = get_videos(
        "Italian Game", use_cache=False, client=fake_client(200, SEARCH_RESPONSE, VIDEOS_RESPONSE, captured)
    )

    assert result.query == "Italian Game chess opening" and not result.from_cache
    # short1 (58 s), rare1 (12 vues), long1 (4 h) exclus ; 3 vidéos max, ordre de pertinence conservé
    assert [v.video_id for v in result.videos] == ["good1", "good2", "good3"]
    v = result.videos[0]
    assert v.title == "Italian Game: complete guide" and v.channel == "Chaîne test"
    assert v.url == "https://www.youtube.com/watch?v=good1"
    assert v.embed_url == "https://www.youtube.com/embed/good1"
    assert v.thumbnail.endswith("good1/mqdefault.jpg")
    assert v.duration_seconds == 750 and v.views == 250_000

    search, details = captured
    assert search.url.path.endswith("/search")
    assert search.url.params["q"] == "Italian Game chess opening"
    assert search.url.params["type"] == "video" and search.url.params["key"] == "cle-de-test"
    assert details.url.path.endswith("/videos")
    assert details.url.params["id"].split(",") == [it["id"]["videoId"] for it in SEARCH_RESPONSE["items"]]


def test_titre_et_chaine_decodes():
    item = _item("good1", "Ideas &amp; variations")
    item["snippet"]["channelTitle"] = "Tom &#39;s Chess"
    result = get_videos(
        "Italian Game",
        use_cache=False,
        client=fake_client(200, {"items": [item]}, {"items": [_detail("good1", "PT12M", 5_000)]}),
    )

    assert result.videos[0].title == "Ideas & variations"
    assert result.videos[0].channel == "Tom 's Chess"


def test_aucune_video_n_est_pas_une_erreur():
    captured: list[httpx.Request] = []
    result = get_videos(
        "Ouverture inconnue", use_cache=False, client=fake_client(200, {"items": []}, captured=captured)
    )
    assert result.videos == []
    assert len(captured) == 1  # pas d'appel videos.list sans candidates


def test_espaces_normalises():
    result = get_videos("  Italian   Game ", use_cache=False, client=fake_client(200, {"items": []}))
    assert result.opening == "Italian Game" and result.query == "Italian Game chess opening"


def test_cle_absente_sans_appel_reseau(monkeypatch):
    monkeypatch.setattr(get_settings(), "youtube_api_key", "")
    captured: list[httpx.Request] = []
    with pytest.raises(YouTubeUnauthorized):
        get_videos(
            "Italian Game", use_cache=False, client=fake_client(200, SEARCH_RESPONSE, captured=captured)
        )
    assert captured == []


def _google_error(status: int, reason: str) -> dict:
    return {"error": {"code": status, "message": reason, "errors": [{"reason": reason}]}}


@pytest.mark.parametrize(
    ("status", "body", "exc"),
    [
        (403, _google_error(403, "quotaExceeded"), YouTubeQuotaExceeded),
        (400, _google_error(400, "keyInvalid"), YouTubeUnauthorized),
        (403, _google_error(403, "accessNotConfigured"), YouTubeUnauthorized),
        (500, {}, YouTubeError),
    ],
)
def test_codes_http_en_erreur(status, body, exc):
    with pytest.raises(exc):
        get_videos("Italian Game", use_cache=False, client=fake_client(status, body))


def test_reseau_en_panne():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("délai dépassé")

    with pytest.raises(YouTubeError):
        get_videos(
            "Italian Game", use_cache=False, client=httpx.Client(transport=httpx.MockTransport(handler))
        )


def test_cache_evite_le_second_appel(monkeypatch):
    memoire: dict[str, object] = {}
    monkeypatch.setattr(youtube, "get_cached", lambda col, key: memoire.get(key))
    monkeypatch.setattr(youtube, "set_cached", lambda col, key, value: memoire.__setitem__(key, value))
    captured: list[httpx.Request] = []
    client = fake_client(200, SEARCH_RESPONSE, VIDEOS_RESPONSE, captured)

    premier = get_videos("Italian Game", client=client)
    second = get_videos("italian game", client=client)  # même clé, casse différente

    assert not premier.from_cache and second.from_cache
    assert [v.video_id for v in second.videos] == [v.video_id for v in premier.videos]
    assert len(captured) == 2  # search + videos une seule fois
    assert "italian game chess opening" in memoire


def test_seuils_appliques_a_la_lecture_du_cache(monkeypatch):
    """Les candidates brutes sont en cache : changer un seuil ne coûte pas un appel."""
    monkeypatch.setattr(youtube, "get_cached", lambda col, key: None)
    monkeypatch.setattr(youtube, "set_cached", lambda col, key, value: None)
    monkeypatch.setattr(get_settings(), "youtube_min_views", 1)
    monkeypatch.setattr(get_settings(), "youtube_max_results", 10)
    result = get_videos("Italian Game", client=fake_client(200, SEARCH_RESPONSE, VIDEOS_RESPONSE))
    assert [v.video_id for v in result.videos] == ["good1", "rare1", "good2", "good3", "good4"]


@pytest.mark.skipif(not get_settings().youtube_api_key, reason="YOUTUBE_API_KEY absente : test réel ignoré")
def test_youtube_reel(monkeypatch):
    monkeypatch.undo()  # retire la clé de test posée par la fixture : on veut la vraie
    result = get_videos("Italian Game")
    assert result.videos, "YouTube devrait proposer au moins une vidéo pour l'Italienne"
    for v in result.videos:
        print(f"\n{v.title} — {v.channel}, {v.duration_seconds // 60} min, {v.views} vues : {v.url}")
