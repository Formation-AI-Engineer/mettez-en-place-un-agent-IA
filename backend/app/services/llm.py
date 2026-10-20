"""Fabrique du modèle de langage selon la configuration (LLM_PROVIDER / LLM_MODEL).

Le reste du code ne connaît que l'interface commune LangChain `BaseChatModel` :
changer de fournisseur = changer deux variables d'environnement, pas une ligne de code.
Les connecteurs sont importés à la demande pour ne charger que celui qui sert.
"""

from functools import lru_cache

from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import get_settings

PROVIDERS = ("groq", "google_genai", "ollama")


class LLMConfigError(ValueError):
    """Fournisseur inconnu ou clé d'API manquante."""


def build_chat_model(
    provider: str | None = None, model: str | None = None, temperature: float = 0.3
) -> BaseChatModel:
    """Construit le modèle de chat. Température basse : l'agent explique des faits, il n'improvise pas."""
    settings = get_settings()
    provider = (provider or settings.llm_provider).lower()
    model = model or settings.llm_model

    if provider == "groq":
        if not settings.groq_api_key:
            raise LLMConfigError("GROQ_API_KEY manquante")
        from langchain_groq import ChatGroq

        return ChatGroq(model=model, api_key=settings.groq_api_key, temperature=temperature)

    if provider == "google_genai":
        if not settings.google_api_key:
            raise LLMConfigError("GOOGLE_API_KEY manquante")
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model, google_api_key=settings.google_api_key, temperature=temperature
        )

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=model, base_url=settings.ollama_base_url, temperature=temperature)

    raise LLMConfigError(f"LLM_PROVIDER inconnu : {provider!r} (attendu : {', '.join(PROVIDERS)})")


@lru_cache
def get_chat_model() -> BaseChatModel:
    """Instance partagée pour l'application (la configuration ne change pas en cours d'exécution)."""
    return build_chat_model()
