"""Tests du graphe avec des doublures : aucun réseau, aucun moteur, aucun LLM réel."""

import shutil

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.agent.graph import run_agent
from app.core.config import get_settings
from app.services import lichess, retrieval, stockfish, youtube
from app.services.chess_utils import InvalidFenError
from app.services.vector_store import SearchHit, VectorStoreUnavailableError

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
HORS_THEORIE = "rnbqkbnr/1ppppppp/8/p7/7P/8/PPPPPPP1/RNBQKBNR w KQkq - 0 2"
MAT_DU_BERGER = "r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4"

COUP_E4 = lichess.TheoreticalMove(
    san="e4", uci="e2e4", games=1000, white_rate=0.4, draw_rate=0.4, black_rate=0.2
)


def faux_lichess(en_theorie: bool):
    def _get(fen, **kwargs):
        return lichess.OpeningMoves(
            fen=fen,
            opening={"eco": "B00", "name": "King's Pawn Game"} if en_theorie else None,
            total_games=1000 if en_theorie else 0,
            moves=[COUP_E4] if en_theorie else [],
            in_theory=en_theorie,
        )

    return _get


def faux_stockfish(fen, depth=None, engine_path=None):
    return stockfish.Evaluation(
        fen=fen,
        depth=15,
        score_cp=120,
        mate_in=None,
        best_move="Nf3",
        best_move_uci="g1f3",
        pv=["Nf3", "Nc6"],
    )


@pytest.fixture
def llm_factice(monkeypatch):
    llm = FakeListChatModel(responses=["Explication générée par le faux LLM."])
    monkeypatch.setattr("app.agent.nodes.get_chat_model", lambda: llm)
    return llm


PASSAGE = SearchHit(
    score=1.0,
    text="King's pawn Opening (ECO B00) after 1. e4.\nKing's Pawn Game refers to any chess opening where White opens with 1.e4.",
    opening="King's pawn Opening",
    eco="B00",
    article_id=1,
    chunk_index=0,
    position_after="e4",
    source_url="https://ficgs.com/wikichess_1.html",
    line="1. e4",
    fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
)


VIDEO = youtube.Video(
    video_id="abc123",
    title="King's Pawn Game explained",
    channel="Chaîne test",
    url="https://www.youtube.com/watch?v=abc123",
    embed_url="https://www.youtube.com/embed/abc123",
    thumbnail="https://i.ytimg.com/vi/abc123/mqdefault.jpg",
    duration_seconds=600,
    views=10_000,
    published_at="2025-01-01T00:00:00Z",
)


def faux_youtube(videos):
    def _get(opening, **kwargs):
        return youtube.VideoSearch(opening=opening, query=f"{opening} chess opening", videos=videos)

    return _get


def faux_rag(hits, mode):
    def _ctx(fen, opening, *, max_passages, min_score):
        return hits[:max_passages], mode

    return _ctx


@pytest.fixture
def services_factices(monkeypatch):
    monkeypatch.setattr(lichess, "get_theoretical_moves", faux_lichess(en_theorie=True))
    monkeypatch.setattr(stockfish, "evaluate", faux_stockfish)
    monkeypatch.setattr(retrieval, "context_for_position", faux_rag([], "aucun"))
    monkeypatch.setattr(youtube, "get_videos", faux_youtube([VIDEO]))


def test_chemin_en_theorie_ne_lance_pas_stockfish(monkeypatch, llm_factice, services_factices):
    appels = []
    monkeypatch.setattr(stockfish, "evaluate", lambda *a, **k: appels.append(1))

    state = run_agent(START_FEN)

    assert state["trait"] == "white" and state["numero_coup"] == 1
    assert state["en_theorie"] and state["ouverture"]["name"] == "King's Pawn Game"
    assert state["coups_theoriques"][0]["san"] == "e4"
    assert "evaluation" not in state and appels == []
    assert state["explication"] == "Explication générée par le faux LLM."
    assert state["explication_source"] == "llm" and state["erreurs"] == []
    assert len(state["decisions"]) == 5  # analyse, coups théoriques, contexte RAG, vidéos, rédaction
    assert "en théorie" in state["decisions"][1] and "King's Pawn Game" in state["decisions"][1]
    assert state["contexte"] == [] and state["contexte_mode"] == "aucun"
    assert any("aucun passage" in d for d in state["decisions"])
    assert state["videos"][0]["embed_url"] == "https://www.youtube.com/embed/abc123"
    assert any("1 vidéo(s) pour « King's Pawn Game »" in d for d in state["decisions"])


def test_contexte_rag_transmet_les_passages_au_llm(monkeypatch, services_factices):
    monkeypatch.setattr(retrieval, "context_for_position", faux_rag([PASSAGE], "fen"))
    recu = {}

    class LLMEspion:
        def invoke(self, messages):
            recu["user"] = messages[1].content
            return type("R", (), {"content": "ok"})()

    monkeypatch.setattr("app.agent.nodes.get_chat_model", lambda: LLMEspion())

    state = run_agent(START_FEN)

    assert state["contexte_mode"] == "fen"
    assert state["contexte"][0]["article_id"] == 1 and state["contexte"][0]["mode"] == "fen"
    assert state["contexte"][0]["source_url"].endswith("wikichess_1.html")
    assert any("trouvé(s) par fen" in d and "article 1" in d for d in state["decisions"])
    assert "Extrait d'encyclopédie n° 1" in recu["user"] and "après 1. e4" in recu["user"]
    assert "King's Pawn Game refers to any chess opening" in recu["user"]


def test_contexte_rag_en_panne_ne_bloque_pas(monkeypatch, services_factices, llm_factice):
    def milvus_en_panne(fen, opening, *, max_passages, min_score):
        raise VectorStoreUnavailableError("connexion refusée")

    monkeypatch.setattr(retrieval, "context_for_position", milvus_en_panne)

    state = run_agent(START_FEN)

    assert state["contexte"] == [] and state["contexte_mode"] == "aucun"
    assert state["erreurs"] == ["rag: VectorStoreUnavailableError"]
    assert state["explication_source"] == "llm"


def test_videos_youtube_en_panne_ne_bloque_pas(monkeypatch, services_factices, llm_factice):
    def quota(opening, **kwargs):
        raise youtube.YouTubeQuotaExceeded("quota YouTube du jour épuisé")

    monkeypatch.setattr(youtube, "get_videos", quota)

    state = run_agent(START_FEN)

    assert state["videos"] == []
    assert state["erreurs"] == ["youtube: quota YouTube du jour épuisé"]
    assert any("YouTube indisponible" in d for d in state["decisions"])
    assert state["explication_source"] == "llm"


def test_pas_de_recherche_youtube_sans_nom_d_ouverture(monkeypatch, llm_factice):
    monkeypatch.setattr(lichess, "get_theoretical_moves", faux_lichess(en_theorie=False))
    monkeypatch.setattr(stockfish, "evaluate", faux_stockfish)
    appels = []
    monkeypatch.setattr(youtube, "get_videos", lambda *a, **k: appels.append(1))

    state = run_agent(HORS_THEORIE)

    assert appels == [] and state["videos"] == []
    assert any("pas d'ouverture nommée" in d for d in state["decisions"])


def test_hors_theorie_avec_ouverture_nommee_cherche_quand_meme_les_videos(monkeypatch, llm_factice):
    """Lichess peut nommer l'ouverture même si plus aucun coup n'atteint le seuil : les vidéos restent utiles."""

    def lichess_nom_sans_coups(fen, **kwargs):
        return lichess.OpeningMoves(
            fen=fen, opening={"eco": "C50", "name": "Italian Game"}, total_games=5, moves=[], in_theory=False
        )

    monkeypatch.setattr(lichess, "get_theoretical_moves", lichess_nom_sans_coups)
    monkeypatch.setattr(stockfish, "evaluate", faux_stockfish)
    monkeypatch.setattr(youtube, "get_videos", faux_youtube([VIDEO]))

    state = run_agent(HORS_THEORIE)

    assert not state["en_theorie"] and state["evaluation"]["best_move"] == "Nf3"
    assert len(state["videos"]) == 1


def test_chemin_hors_theorie_passe_par_stockfish(monkeypatch, llm_factice):
    monkeypatch.setattr(lichess, "get_theoretical_moves", faux_lichess(en_theorie=False))
    monkeypatch.setattr(stockfish, "evaluate", faux_stockfish)
    monkeypatch.setattr(youtube, "get_videos", faux_youtube([]))
    appels = []
    monkeypatch.setattr(retrieval, "context_for_position", lambda *a, **k: appels.append(1))

    state = run_agent(HORS_THEORIE)

    assert not state["en_theorie"] and state["coups_theoriques"] == []
    assert appels == [] and "contexte" not in state  # pas de RAG hors théorie
    assert state["evaluation"]["best_move"] == "Nf3" and state["evaluation"]["score_cp"] == 120
    assert state["explication_source"] == "llm"


def test_panne_lichess_bascule_sur_stockfish(monkeypatch, llm_factice):
    def lichess_en_panne(fen, **kwargs):
        raise lichess.LichessRateLimited("429")

    monkeypatch.setattr(lichess, "get_theoretical_moves", lichess_en_panne)
    monkeypatch.setattr(stockfish, "evaluate", faux_stockfish)
    monkeypatch.setattr(retrieval, "context_for_position", faux_rag([], "aucun"))
    monkeypatch.setattr(youtube, "get_videos", faux_youtube([]))

    state = run_agent(START_FEN)

    assert state["evaluation"]["best_move"] == "Nf3"
    assert state["erreurs"] == ["lichess: 429"]
    assert any("Lichess indisponible" in d for d in state["decisions"])
    assert any("evaluation_stockfish" in d for d in state["decisions"])
    assert state["explication"]  # on répond quand même


def test_panne_llm_donne_un_texte_de_secours(monkeypatch, services_factices):
    class LLMEnPanne:
        def invoke(self, messages):
            raise RuntimeError("quota dépassé")

    monkeypatch.setattr("app.agent.nodes.get_chat_model", lambda: LLMEnPanne())

    state = run_agent(START_FEN)

    assert state["explication_source"] == "modele"
    assert "King's Pawn Game" in state["explication"] and "e4" in state["explication"]
    assert state["erreurs"] == ["llm: RuntimeError"]


def test_partie_terminee_va_directement_a_la_redaction(monkeypatch, llm_factice):
    appels = []
    monkeypatch.setattr(lichess, "get_theoretical_moves", lambda *a, **k: appels.append("lichess"))
    monkeypatch.setattr(stockfish, "evaluate", lambda *a, **k: appels.append("stockfish"))
    monkeypatch.setattr(retrieval, "context_for_position", lambda *a, **k: appels.append("rag"))
    monkeypatch.setattr(youtube, "get_videos", lambda *a, **k: appels.append("youtube"))

    state = run_agent(MAT_DU_BERGER)

    assert state["partie_terminee"] and appels == []
    assert "en_theorie" not in state and "evaluation" not in state and "videos" not in state
    assert state["explication_source"] == "llm"


def test_fen_invalide_interrompt_le_graphe(llm_factice):
    with pytest.raises(InvalidFenError):
        run_agent("pas une fen")


def test_le_prompt_contient_les_faits(monkeypatch, services_factices):
    recu = {}

    class LLMEspion:
        def invoke(self, messages):
            recu["system"], recu["user"] = messages[0].content, messages[1].content
            return type("R", (), {"content": "ok"})()

    monkeypatch.setattr("app.agent.nodes.get_chat_model", lambda: LLMEspion())
    run_agent(START_FEN)

    assert "ne cite jamais un coup qui n'est pas dans la liste" in recu["system"]
    assert "King's Pawn Game" in recu["user"] and "- e4 : 1000 parties" in recu["user"]
    assert START_FEN in recu["user"]


@pytest.mark.skipif(
    not (get_settings().groq_api_key and get_settings().lichess_api_token)
    or shutil.which(get_settings().stockfish_path) is None,
    reason="clés ou Stockfish absents : test de bout en bout ignoré",
)
def test_bout_en_bout_reel():
    """Lichess + Stockfish + LLM réels, sur une position hors théorie (1.h4 a5 2.h5)."""
    state = run_agent("rnbqkbnr/1ppppppp/8/p6P/8/8/PPPPPPP1/RNBQKBNR b KQkq - 0 2")
    assert not state["en_theorie"]
    assert state["evaluation"]["best_move"]
    assert state["explication_source"] == "llm" and len(state["explication"]) > 50
    print("\n--- Explication de l'agent ---\n", state["explication"])
