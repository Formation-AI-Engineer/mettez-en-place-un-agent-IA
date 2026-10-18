# Image de base épinglée pour la reproductibilité
FROM python:3.12-slim

# uv : gestionnaire de dépendances (binaire copié depuis son image officielle)
COPY --from=ghcr.io/astral-sh/uv:0.9.24 /uv /usr/local/bin/uv

# Stockfish (moteur d'échecs) + curl (healthcheck Docker)
RUN apt-get update \
    && apt-get install -y --no-install-recommends stockfish curl \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STOCKFISH_PATH=/usr/games/stockfish \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    # Le venv créé par uv est mis en tête du PATH : "uvicorn", "pytest" sont directement disponibles
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Les dépendances d'abord : la couche est mise en cache tant que pyproject.toml / uv.lock ne changent pas.
# --frozen : utilise uv.lock tel quel (échoue s'il est désynchronisé) ; --no-install-project : pas encore de code.
# Le groupe "dev" (pytest, ruff) est inclus : image de développement, les tests tournent dans le conteneur.
# Pour une image de production, ajouter --no-dev.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
