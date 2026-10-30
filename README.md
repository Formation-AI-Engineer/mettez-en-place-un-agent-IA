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
│  Angular 21  │ ───────────────▶ │   FastAPI    │ ─────▶ │  MongoDB   │  cache API, articles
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
| `mongo`    | Cache des appels Lichess/YouTube, articles Wikichess   | 27017     |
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
docker compose up --build -d  # attend que MongoDB et Milvus soient « healthy » avant de lancer l'API
docker compose ps             # tous les services « Up », backend « healthy »
```

- Interface : http://localhost:4200
- Documentation de l'API (Swagger) : http://localhost:8000/docs
- Vérification de santé : http://localhost:8000/api/v1/healthcheck

Puis, une seule fois, indexer les articles Wikichess dans Milvus (voir [docs/INGESTION.md](docs/INGESTION.md)
pour enregistrer les pages dans `data/raw/wikichess/`, le site interdisant les robots) :

```bash
docker compose exec backend python scripts/ingest_wikichess.py
```

Sans cette étape, tout fonctionne mais l'agent n'a pas de contexte encyclopédique (`contexte: []`,
`contexte_mode: "aucun"`).

Durées mesurées (WSL2, 4 cœurs, images déjà téléchargées) : pile saine en **90 s** (Milvus est le plus long),
ingestion de 15 pages en **4 min** (le modèle d'embedding est déjà dans `./models/` ; compter 1 min de plus et
470 Mo au tout premier lancement), première analyse par l'agent en **3 à 10 s**, puis **1 s** sur une position
déjà vue (caches MongoDB).

### Clés d'API nécessaires (toutes gratuites)

| Variable | Où l'obtenir | Sans elle |
|---|---|---|
| `GROQ_API_KEY` | https://console.groq.com/keys | l'agent répond avec un texte de secours sans LLM |
| `LICHESS_API_TOKEN` | https://lichess.org/account/oauth/token (aucun scope) | `/moves` répond 503, l'agent bascule sur Stockfish |
| `YOUTUBE_API_KEY` | https://console.cloud.google.com/apis | pas de vidéos (`/videos` → 503, agent → `erreurs`) |

Le premier démarrage télécharge les images (Milvus ≈ 1 Go) et prend quelques minutes.
Milvus annonce son état « healthy » après environ 90 secondes ; l'API attend ce signal avant de démarrer.

### Choix du LLM (gratuit)

| `LLM_PROVIDER` | `LLM_MODEL`               | Clé à renseigner  | Remarque                                  |
|----------------|---------------------------|-------------------|-------------------------------------------|
| `groq`         | `qwen/qwen3.8-27b`        | `GROQ_API_KEY`    | Par défaut. Gratuit, rapide, sans CB. Alternatives : `openai/gpt-oss-120b`, `openai/gpt-oss-20b`. |
| `google_genai` | `gemini-2.5-flash`        | `GOOGLE_API_KEY`  | Palier gratuit Google AI Studio.          |
| `ollama`       | `qwen2.5:3b`              | aucune            | 100 % local, lent sans GPU.               |

Pour le mode local : `docker compose --profile local-llm up --build`, puis `docker exec chess-ollama ollama pull qwen2.5:3b`.

## API

| Route | Rôle |
|---|---|
| `GET /api/v1/healthcheck` | état de l'API et de ses dépendances (MongoDB, Milvus, Stockfish) |
| `GET /api/v1/moves/{fen}` | coups théoriques joués par les maîtres (Lichess), nom et code ECO de l'ouverture |
| `GET /api/v1/evaluate/{fen}?depth=15` | évaluation Stockfish : centipions ou mat en N, meilleur coup, variante |
| `GET /api/v1/vector-search?q=...&opening=&limit=5` | passages Wikichess les plus proches d'une question (Milvus), avec ligne, FEN et URL source |
| `GET /api/v1/videos/{opening}` | vidéos YouTube pour une ouverture (3 à 60 min, 1 000 vues min.), cache 24 h |
| `POST /api/v1/agent/analyze` `{"fen": "..."}` | analyse complète par l'agent LangGraph, avec explication rédigée par le LLM |

La FEN se passe dans l'URL avec les espaces remplacés par `_` (ou `%20`). FEN invalide → 422 ;
service externe indisponible → 503. Exemples prêts à l'emploi : [docs/EXEMPLES_API.md](docs/EXEMPLES_API.md)
et `backend/requests.http` (client HTTP de PyCharm).

### Agent

```
analyse_position → coups_theoriques (Lichess) ─┬─ en théorie ──→ contexte_rag (Wikichess/Milvus) → redaction (LLM)
                                               └─ hors théorie → evaluation_stockfish → redaction
```

L'orchestration est déterministe : le code choisit la source, le LLM ne fait que rédiger à partir de faits
structurés et ne manipule jamais la FEN. Le contexte Wikichess est cherché par position exacte (FEN), puis
par code ECO, puis par similarité vectorielle ; le champ `contexte_mode` de la réponse dit quel palier a servi. Toute panne externe est consignée dans `erreurs` et l'agent répond
quand même (texte de secours si le LLM est indisponible). Le champ `decisions` de la réponse trace le chemin
suivi. Détails : [docs/AGENT.md](docs/AGENT.md).

## Démonstration

Scénario de 5 minutes sur http://localhost:4200, avec le menu « Position de démo » :

1. **Italienne** (1. e4 e5 Cf3 Cc6 Fc4) : chemin « en théorie ». Coups des maîtres avec leurs statistiques,
   explication rédigée par le LLM, extrait Wikichess trouvé par position exacte (badge « FEN »), 3 vidéos.
   Cliquer un coup de la table : l'échiquier le joue et l'analyse repart (anti-rebond de 500 ms).
   « Annuler » remonte l'ouverture coup par coup : chaque position de démo est rejouée depuis le départ.
2. **Gambit dame** : même chemin, autre article Wikichess. **Petrov** : pas d'article pour cette position,
   l'encyclopédie passe en recherche vectorielle (badge « vectoriel »).
3. **Piège Blackburne-Kostić** (3...Cd4) : Lichess nomme l'ouverture mais les maîtres ne la jouent pas,
   l'agent bascule sur Stockfish (≈ +1,2) tout en proposant des vidéos.
4. **Hors théorie** (1. h4 a5 2. h5) : ni nom ni vidéos, évaluation et meilleur coup Stockfish ; cliquer le
   meilleur coup le joue.
5. **Mat du berger** : partie terminée, l'agent s'arrête proprement.
6. Déplier « Chemin suivi par l'agent » pour montrer les décisions du graphe ; le pied de page montre l'état
   de MongoDB, Milvus et Stockfish.

Les mêmes positions sont listées avec leurs FEN et les réponses attendues dans
[docs/EXEMPLES_API.md](docs/EXEMPLES_API.md), pour Swagger ou curl. Guide complet pour la soutenance :
[docs/PRESENTATION_MENTOR.md](docs/PRESENTATION_MENTOR.md).

### Pannes simulées

Clé YouTube vide → l'agent répond sans vidéos et le signale dans `erreurs` ; jeton Lichess invalide → chemin
Stockfish ; Milvus arrêté (`docker compose stop milvus`) → `contexte_mode: "aucun"` et healthcheck
`milvus: "down"`. Détail des commandes : section « Simuler des pannes » de `docs/EXEMPLES_API.md`.

## Accès depuis une autre machine

Les ports sont publiés sur toutes les interfaces (`0.0.0.0`) : depuis un autre poste du réseau, ouvrir
`http://<adresse-IP-de-la-machine>:4200` (interface) ou `:8000/docs` (Swagger). Le front appelle l'API par
un chemin relatif (`/api/v1`) relayé par nginx : il n'y a rien à changer dans la configuration, et `CORS_ORIGINS`
ne sert qu'au front lancé hors Docker avec `ng serve`. Les ports hôte se changent dans `.env` (`FRONTEND_PORT`,
`BACKEND_PORT`, `MONGO_PORT`, `MILVUS_PORT`).

Sous WSL2, les ports sont vus depuis Windows en `localhost`, mais l'adresse du PC sur le réseau refuse la connexion
(testé le 30 octobre 2026). Pour un autre poste, il faut un `netsh interface portproxy` et une règle de pare-feu
Windows : commandes dans [docs/BILAN_MENTOR.md](docs/BILAN_MENTOR.md#accès-depuis-un-autre-poste).

## Dépannage

| Symptôme | Cause probable | Remède |
|---|---|---|
| `backend` reste « starting » | Milvus pas encore prêt (jusqu'à 90 s au premier lancement) | `docker compose logs -f milvus backend` |
| Première analyse très longue (jusqu'à 60 s) | chargement paresseux du modèle d'embedding après un redémarrage de l'API | attendre, les suivantes prennent quelques secondes |
| `explication_source: "fallback"` | `GROQ_API_KEY` absente ou quota atteint | vérifier `.env`, puis `docker compose up -d backend` |
| `/moves` → 503 | `LICHESS_API_TOKEN` absent (obligatoire depuis 2026) | créer un jeton, aucun scope |
| 502 depuis le front juste après un `up --build` | nginx démarré avant l'API | réessayer après quelques secondes |
| `contexte: []` partout | ingestion non faite ou volumes supprimés (`down -v`) | relancer `scripts/ingest_wikichess.py` |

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
    api/v1/       # routes FastAPI : healthcheck, moves, evaluate, vector-search, videos, agent
    agent/        # graphe LangGraph : state, nodes, prompts, graph
    services/     # logique métier : chess_utils, lichess, stockfish, youtube, llm, cache, wikichess,
                  # chunking, embeddings, vector_store (Milvus), retrieval
    core/         # configuration, connexion Mongo, journalisation, santé
  scripts/        # ingestion Wikichess -> Milvus
  tests/
frontend/
  src/app/        # application Angular 21 : core (modèles, client API, store), features (échiquier, analyse), shared
  projects/       # librairie ngx-chess-board (sources embarquées)
docs/
  enonce/         # énoncé OpenClassrooms (PDF)
  AGENT.md        # architecture du graphe LangGraph
  EXEMPLES_API.md # positions et requêtes de test
  GLOSSAIRE.md    # termes échecs / IA / infra
  INGESTION.md    # pages Wikichess → MongoDB → Milvus
  VOIR_LES_DONNEES.md # explorer MongoDB et Milvus (Attu, Mongo Express, CLI)
  POINT_MENTOR.md # choix techniques à discuter
  BILAN_MENTOR.md # préparation de la session de bilan
  TACHES.md       # suivi des tâches par étape
  note_faisabilite/ # livrable 2 : note sur l'analyse vidéo (NOTE.md, PDF, schémas)
  auto_evaluation/  # fiche d'auto-évaluation remplie, archive des livrables
docker-compose.yml
.env.example
```

## Persistance des données

Les données vivent dans des volumes Docker nommés (`mongo_data`, `milvus_data`, `etcd_data`, `minio_data`).
Le modèle d'embedding (`EMBEDDING_MODEL`, par défaut `intfloat/multilingual-e5-small`, ≈ 470 Mo) est
téléchargé au premier usage dans `./models/` (ignoré par Git), monté dans le conteneur backend.
Choix mesuré : [docs/BENCHMARK_EMBEDDINGS.md](docs/BENCHMARK_EMBEDDINGS.md).

```bash
docker volume ls | grep chess-opening-agent
docker compose down        # conserve les données
docker compose down -v     # supprime tout
```

Pour explorer le contenu : `docker compose --profile tools up -d` lance Attu (Milvus, http://localhost:8010)
et Mongo Express (http://localhost:8011). Détails et commandes : [docs/VOIR_LES_DONNEES.md](docs/VOIR_LES_DONNEES.md).

Pour présenter le projet (démo, chaîne d'un appel API, points à discuter) : [docs/PRESENTATION_MENTOR.md](docs/PRESENTATION_MENTOR.md).

## Feuille de route

- [x] Étape 1 – Environnement, structure, docker compose, healthcheck
- [x] Étape 2 – Agent LangGraph : `/moves/{fen}` (Lichess), `/evaluate/{fen}` (Stockfish), `/agent/analyze`
- [x] Étape 3 – RAG Wikichess dans Milvus : `/vector-search`
- [x] Étape 4 – Vidéos YouTube : `/videos/{opening}`
- [x] Étape 5 – Interface Angular avec échiquier et panneau de recommandations
- [x] Étape 6 – Packaging final et démonstration
- [x] Étape 7 – Étude de faisabilité du système d'analyse vidéo (MCP) : [note PDF](docs/note_faisabilite/Note_faisabilite_analyse_video.pdf)
- [ ] Étape 8 – Auto-évaluation et bilan mentor : [fiche](docs/auto_evaluation/Fiche_auto_evaluation.pdf), [préparation](docs/BILAN_MENTOR.md)
