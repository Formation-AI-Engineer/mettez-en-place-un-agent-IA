# Chess Opening Agent – POC pour la Fédération Française des Échecs

Agent IA conversationnel qui accompagne les jeunes joueurs dans l'apprentissage des ouvertures.
À partir de la position courante de l'échiquier (notation FEN), l'agent :

- propose les **coups théoriques** (base d'ouvertures et parties de référence Lichess) ;
- explique le **contexte de l'ouverture** grâce à une recherche vectorielle (RAG) sur des articles Wikichess indexés dans Milvus ;
- recommande des **vidéos YouTube** pertinentes ;
- **évalue la position avec Stockfish** lorsque la partie sort de la théorie.

Projet réalisé dans le cadre du parcours *AI Engineer* d'OpenClassrooms (projet 13).

## Architecture

```
┌──────────────┐   HTTP /api/v1   ┌──────────────┐        ┌────────────┐
│  Angular 21  │ ───────────────▶ │   FastAPI    │ ─────▶ │  MongoDB   │  sessions, cache API
│ ngx-chess-   │  (proxy nginx)   │  LangGraph   │        └────────────┘
│   board      │ ◀─────────────── │   agent      │ ─────▶ ┌────────────┐
└──────────────┘                  │              │        │   Milvus   │  embeddings Wikichess
                                  │  Stockfish   │        └────────────┘
                                  └──────┬───────┘
                                         │  APIs externes
                              ┌──────────┼──────────────┐
                              ▼          ▼              ▼
                           Lichess    YouTube      LLM (Groq / Gemini / Ollama)
```

| Service    | Rôle                                                   | Port hôte |
|------------|--------------------------------------------------------|-----------|
| `frontend` | Interface Angular + échiquier, servie par nginx        | 4200      |
| `backend`  | API FastAPI, agent LangGraph, Stockfish embarqué       | 8000      |
| `mongo`    | Historique des sessions, cache des appels externes     | 27017     |
| `milvus`   | Base vectorielle (avec `etcd` et `minio`)              | 19530     |
| `ollama`   | LLM local optionnel (profil `local-llm`)               | 11434     |

## Prérequis

- Docker ≥ 24 et Docker Compose v2
- Environ 4 Go de RAM libres pour la pile Milvus + MongoDB + API
- Une clé d'API LLM gratuite (voir ci-dessous) et une clé YouTube Data API v3

## Démarrage rapide

```bash
git clone <url-du-depot> && cd Projet13
cp .env.example .env          # puis renseigner les clés d'API
docker compose up --build
```

- Interface : http://localhost:4200
- Documentation de l'API (Swagger) : http://localhost:8000/docs
- Vérification de santé : http://localhost:8000/api/v1/healthcheck

Le premier démarrage télécharge les images (Milvus ≈ 1 Go) et prend quelques minutes.
Milvus annonce son état « healthy » après environ 90 secondes ; l'API attend ce signal avant de démarrer.

### Choix du LLM (gratuit)

| `LLM_PROVIDER` | `LLM_MODEL`               | Clé à renseigner  | Remarque                                  |
|----------------|---------------------------|-------------------|-------------------------------------------|
| `groq`         | `qwen/qwen3.8-27b`        | `GROQ_API_KEY`    | Par défaut. Gratuit, rapide, sans CB. Alternatives : `openai/gpt-oss-120b`, `openai/gpt-oss-20b`. |
| `google_genai` | `gemini-2.5-flash`        | `GOOGLE_API_KEY`  | Palier gratuit Google AI Studio.          |
| `ollama`       | `qwen2.5:3b`              | aucune            | 100 % local, lent sans GPU.               |

Pour le mode local : `docker compose --profile local-llm up --build`, puis `docker exec chess-ollama ollama pull qwen2.5:3b`.

## Développement

Le code du backend est monté en volume avec rechargement à chaud (`--reload`).

```bash
# Tests backend (dans le conteneur)
docker compose exec backend pytest

# Backend hors Docker (autocomplétion IDE, tests rapides) : uv crée le venv et installe tout
cd backend && uv sync && uv run pytest

# Front en mode développement (hors Docker, avec rechargement à chaud, proxy /api -> localhost:8000)
cd frontend && npm install --legacy-peer-deps && npm start
```

### Dépendances Python

Elles sont déclarées dans `backend/pyproject.toml` et figées dans `backend/uv.lock` (toutes versions,
transitives comprises). Pour ajouter un paquet : `cd backend && uv add <paquet>`, puis reconstruire l'image.

### Librairie d'échiquier

Le paquet npm `ngx-chess-board` n'est plus publié sous forme compilée. Comme dans le dépôt
[material-chessboard](https://github.com/OpenClassrooms-Student-Center/material-chessboard) d'OpenClassrooms,
ses sources sont embarquées dans `frontend/projects/ngx-chess-board` et compilées avec ng-packagr
(`npm run build-board`, lancé automatiquement par `npm run build` et `npm start`).

### Structure du dépôt

```
backend/
  app/
    api/v1/       # routes FastAPI (healthcheck, moves, evaluate, vector-search, videos…)
    agent/        # graphe LangGraph (nœuds, outils, état)
    services/     # logique métier : Lichess, Stockfish, Milvus, YouTube, Mongo
    core/         # configuration, connexions, santé
  scripts/        # ingestion Wikichess -> Milvus
  tests/
frontend/
  src/app/        # application Angular 21
  projects/       # librairie ngx-chess-board (sources embarquées)
docs/
  enonce/         # énoncé OpenClassrooms (PDF)
docker-compose.yml
.env.example
```

## Persistance des données

Les données vivent dans des volumes Docker nommés (`mongo_data`, `milvus_data`, `etcd_data`, `minio_data`).

```bash
docker volume ls | grep chess-opening-agent
docker compose down        # conserve les données
docker compose down -v     # supprime tout
```

## Feuille de route

- [x] Étape 1 – Environnement, structure, docker compose, healthcheck
- [ ] Étape 2 – Agent LangGraph : `/moves/{fen}` (Lichess) et `/evaluate/{fen}` (Stockfish)
- [ ] Étape 3 – RAG Wikichess dans Milvus : `/vector-search`
- [ ] Étape 4 – Vidéos YouTube : `/videos/{opening}`
- [ ] Étape 5 – Interface Angular avec échiquier et panneau de recommandations
- [ ] Étape 6 – Packaging final et démonstration
- [ ] Étape 7 – Étude de faisabilité du système d'analyse vidéo (MCP)
