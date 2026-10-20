import pytest
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.config import get_settings
from app.services.llm import LLMConfigError, build_chat_model


@pytest.fixture
def settings_vides(monkeypatch):
    """Configuration sans aucune clé, pour tester les erreurs sans dépendre du .env."""
    monkeypatch.setattr(get_settings(), "groq_api_key", "")
    monkeypatch.setattr(get_settings(), "google_api_key", "")


def test_fournisseur_inconnu():
    with pytest.raises(LLMConfigError, match="inconnu"):
        build_chat_model(provider="openai", model="gpt-4o")


def test_groq_sans_cle(settings_vides):
    with pytest.raises(LLMConfigError, match="GROQ_API_KEY"):
        build_chat_model(provider="groq", model="qwen/qwen3.8-27b")


def test_google_sans_cle(settings_vides):
    with pytest.raises(LLMConfigError, match="GOOGLE_API_KEY"):
        build_chat_model(provider="google_genai", model="gemini-2.5-flash")


def test_groq_avec_cle_construit_le_bon_connecteur(monkeypatch):
    monkeypatch.setattr(get_settings(), "groq_api_key", "cle-de-test")
    llm = build_chat_model(provider="groq", model="qwen/qwen3.8-27b", temperature=0.1)
    assert type(llm).__name__ == "ChatGroq"
    assert llm.model_name == "qwen/qwen3.8-27b" and llm.temperature == 0.1


def test_ollama_sans_cle():
    llm = build_chat_model(provider="ollama", model="qwen2.5:3b")
    assert type(llm).__name__ == "ChatOllama" and llm.model == "qwen2.5:3b"


def test_provider_insensible_a_la_casse(monkeypatch):
    monkeypatch.setattr(get_settings(), "groq_api_key", "cle-de-test")
    assert type(build_chat_model(provider="GROQ", model="x")).__name__ == "ChatGroq"


@pytest.mark.skipif(not get_settings().groq_api_key, reason="GROQ_API_KEY absente")
def test_appel_reel_groq():
    """Un vrai appel, court, pour vérifier la clé et le modèle configurés (ignoré sans clé)."""
    llm = build_chat_model(temperature=0)
    reply = llm.invoke(
        [SystemMessage(content="Réponds par un seul mot, sans ponctuation."), HumanMessage(content="Dis OK")]
    )
    assert "ok" in reply.content.lower()
