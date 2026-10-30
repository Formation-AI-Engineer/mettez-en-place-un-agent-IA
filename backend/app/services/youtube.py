"""Vidéos YouTube pour une ouverture (YouTube Data API v3, clé d'API simple).

Deux appels REST par ouverture :
- `search.list` (100 unités de quota) : les vidéos les plus pertinentes pour « <ouverture> chess opening » ;
- `videos.list` (1 unité) : durée et nombre de vues des candidates, pour filtrer la qualité.

Le quota gratuit est de 10 000 unités par jour, soit une centaine d'ouvertures : d'où le cache MongoDB
par nom d'ouverture (voir services.cache). Les candidates brutes sont mises en cache, le filtrage
(durée, vues) se fait à la lecture : changer un seuil ne coûte pas un appel.

Appel direct en httpx plutôt que google-api-python-client : même patron que Lichess (client injectable,
tests sans réseau avec MockTransport) et aucune dépendance supplémentaire.
"""

import html
import logging
import re
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.cache import get_cached, set_cached

logger = logging.getLogger(__name__)
CACHE_COLLECTION = "youtube_cache"
_DURATION = re.compile(r"^P(?:(?P<d>\d+)D)?(?:T(?:(?P<h>\d+)H)?(?:(?P<m>\d+)M)?(?:(?P<s>\d+)S)?)?$")


class YouTubeError(RuntimeError):
    """YouTube injoignable, en erreur ou réponse inattendue."""


class YouTubeQuotaExceeded(YouTubeError):
    """403 quotaExceeded : les 10 000 unités du jour sont consommées (remise à zéro à minuit, Pacifique)."""


class YouTubeUnauthorized(YouTubeError):
    """Clé absente, invalide ou API non activée dans le projet Google Cloud (YOUTUBE_API_KEY)."""


@dataclass(frozen=True)
class Video:
    video_id: str
    title: str
    channel: str
    url: str  # page YouTube
    embed_url: str  # pour une iframe côté front
    thumbnail: str
    duration_seconds: int
    views: int
    published_at: str  # ISO 8601, tel que renvoyé par YouTube


@dataclass(frozen=True)
class VideoSearch:
    opening: str
    query: str
    videos: list[Video] = field(default_factory=list)
    from_cache: bool = False


def build_query(opening: str) -> str:
    return f"{opening.strip()} {get_settings().youtube_query_suffix}".strip()


def parse_duration(iso: str) -> int:
    """Durée ISO 8601 de YouTube (`PT1H2M3S`, `PT45S`, `P1DT2H`) en secondes ; 0 si illisible."""
    m = _DURATION.match(iso or "")
    if not m:
        return 0
    g = {k: int(v or 0) for k, v in m.groupdict().items()}
    return g["d"] * 86400 + g["h"] * 3600 + g["m"] * 60 + g["s"]


def _raise_for_status(response: httpx.Response) -> None:
    if response.status_code == 200:
        return
    reason = ""
    try:
        errors = response.json().get("error", {}).get("errors", [])
        reason = errors[0].get("reason", "") if errors else ""
    except ValueError:
        pass
    if reason == "quotaExceeded":
        raise YouTubeQuotaExceeded("quota YouTube du jour épuisé (10 000 unités)")
    if response.status_code in (400, 401, 403):
        raise YouTubeUnauthorized(f"clé YouTube refusée ({reason or response.status_code})")
    raise YouTubeError(f"YouTube a répondu {response.status_code}")


def _get(client: httpx.Client, path: str, params: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    try:
        response = client.get(
            f"{settings.youtube_api_url}/{path}", params={**params, "key": settings.youtube_api_key}
        )
    except httpx.HTTPError as exc:  # timeout, DNS, connexion refusée...
        raise YouTubeError(f"YouTube injoignable : {type(exc).__name__}") from exc
    _raise_for_status(response)
    try:
        return response.json()
    except ValueError as exc:
        raise YouTubeError("réponse YouTube illisible") from exc


def fetch_candidates(query: str, client: httpx.Client | None = None) -> list[dict[str, Any]]:
    """Appels HTTP bruts : search.list puis videos.list. Candidates fusionnées, ordre de pertinence."""
    settings = get_settings()
    if not settings.youtube_api_key:
        raise YouTubeUnauthorized("clé YouTube absente (YOUTUBE_API_KEY)")
    own_client = client is None
    client = client or httpx.Client(timeout=settings.youtube_timeout)
    try:
        params: dict[str, Any] = {
            "part": "snippet",
            "type": "video",
            "q": query,
            "maxResults": settings.youtube_search_results,
            "safeSearch": "strict",
            "videoEmbeddable": "true",
        }
        if settings.youtube_relevance_language:
            params["relevanceLanguage"] = settings.youtube_relevance_language
        found = _get(client, "search", params)
        ids = [it["id"]["videoId"] for it in found.get("items", []) if it.get("id", {}).get("videoId")]
        if not ids:
            return []
        details = _get(client, "videos", {"part": "contentDetails,statistics", "id": ",".join(ids)})
    finally:
        if own_client:
            client.close()

    by_id = {v["id"]: v for v in details.get("items", [])}
    candidates = []
    for it in found["items"]:
        vid = it["id"]["videoId"]
        snippet, detail = it.get("snippet", {}), by_id.get(vid, {})
        thumbs = snippet.get("thumbnails", {})
        candidates.append(
            {
                "video_id": vid,
                "title": snippet.get("title", ""),
                "channel": snippet.get("channelTitle", ""),
                "thumbnail": (thumbs.get("medium") or thumbs.get("default") or {}).get("url", ""),
                "published_at": snippet.get("publishedAt", ""),
                "duration_seconds": parse_duration(detail.get("contentDetails", {}).get("duration", "")),
                "views": int(detail.get("statistics", {}).get("viewCount", 0)),
            }
        )
    return candidates


def _select(candidates: list[dict[str, Any]]) -> list[Video]:
    """Filtre qualité : ni Shorts ni cours de 3 h, un minimum de vues ; l'ordre de pertinence est conservé."""
    s = get_settings()
    kept = [
        c
        for c in candidates
        if s.youtube_min_duration <= c["duration_seconds"] <= s.youtube_max_duration
        and c["views"] >= s.youtube_min_views
    ]
    return [
        Video(
            url=f"https://www.youtube.com/watch?v={c['video_id']}",
            embed_url=f"https://www.youtube.com/embed/{c['video_id']}",
            # YouTube échappe le HTML (« &amp; ») ; le cache garde les valeurs brutes, on décode à la lecture
            **{**c, "title": html.unescape(c["title"]), "channel": html.unescape(c["channel"])},
        )
        for c in kept[: s.youtube_max_results]
    ]


def get_videos(opening: str, *, use_cache: bool = True, client: httpx.Client | None = None) -> VideoSearch:
    """Vidéos recommandées pour une ouverture, via le cache MongoDB puis YouTube.

    Lève une YouTubeError (réseau, clé, quota). Une liste vide n'est pas une erreur.
    """
    opening = " ".join(opening.split())
    query = build_query(opening)
    key = query.lower()
    if use_cache:
        cached = get_cached(CACHE_COLLECTION, key)
        if cached is not None:
            return VideoSearch(opening=opening, query=query, videos=_select(cached), from_cache=True)
    candidates = fetch_candidates(query, client=client)
    if use_cache:
        set_cached(CACHE_COLLECTION, key, candidates)
    return VideoSearch(opening=opening, query=query, videos=_select(candidates), from_cache=False)
