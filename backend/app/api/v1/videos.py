from fastapi import APIRouter, Path
from pydantic import BaseModel

from app.services import youtube

router = APIRouter()


class VideoOut(BaseModel):
    video_id: str
    title: str
    channel: str
    url: str
    embed_url: str
    thumbnail: str
    duration_seconds: int
    views: int
    published_at: str


class VideosResponse(BaseModel):
    opening: str
    query: str
    count: int
    from_cache: bool
    videos: list[VideoOut]


@router.get("/videos/{opening}", response_model=VideosResponse, summary="Vidéos YouTube pour une ouverture")
def videos(
    opening: str = Path(
        min_length=2,
        max_length=100,
        description="Nom de l'ouverture (tel que renvoyé par Lichess)",
        examples=["Italian Game"],
    ),
) -> VideosResponse:
    """Vidéos YouTube recommandées pour cette ouverture, filtrées (3 à 60 min, 1 000 vues minimum).

    La requête envoyée est « <ouverture> chess opening ». Réponses mises en cache 24 h dans MongoDB
    (quota YouTube : 10 000 unités par jour, 101 par ouverture). Une liste vide n'est pas une erreur.
    Erreurs : 503 YouTube indisponible, clé refusée ou quota épuisé.
    """
    result = youtube.get_videos(opening)
    return VideosResponse(
        opening=result.opening,
        query=result.query,
        count=len(result.videos),
        from_cache=result.from_cache,
        videos=[VideoOut(**v.__dict__) for v in result.videos],
    )
