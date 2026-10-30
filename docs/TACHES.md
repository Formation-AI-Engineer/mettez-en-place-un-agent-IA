# Suivi des tâches – POC Agent IA ouvertures d'échecs

Référence : énoncé OpenClassrooms (`docs/enonce/`) et fiche d'auto-évaluation.
Branche de travail : `dev`. Fusion vers `main` à chaque étape validée.

Légende : `[x]` fait · `[ ]` à faire · `[~]` en cours

---

## Étape 1 – Environnement de développement ✅

- [x] Dépôt Git initialisé, README initial, `.gitignore`
- [x] Structure `backend/` (FastAPI) et `frontend/` (Angular 21)
- [x] `docker-compose.yml` : backend, frontend (nginx), MongoDB 8, Milvus 2.6 (etcd, MinIO), Ollama optionnel
- [x] Route `/api/v1/healthcheck` qui vérifie MongoDB, Milvus et Stockfish
- [x] Variables d'environnement dès le départ (`.env.example`, pydantic-settings)
- [x] Versions épinglées dans les Dockerfiles (python:3.12-slim, node:22-alpine, nginx:1.27-alpine)
- [x] Dépendances Python gérées avec `pyproject.toml` + `uv.lock` (groupe `dev` séparé, config pytest/ruff intégrée)
- [x] Ports configurables pour éviter les conflits
- [x] Volumes Docker nommés persistants
- [x] Librairie `ngx-chess-board` embarquée (sources OpenClassrooms) et compilée par ng-packagr
- [x] Clés Groq et YouTube validées, chargées par le backend
- [x] Tests pytest du healthcheck
- [x] Vérification de bout en bout : 6 services healthy, healthcheck via :8000 et via nginx :4200, pytest et ruff OK dans le conteneur
- [x] Documentation : `README.md`, `docs/TACHES.md`, `docs/POINT_MENTOR.md` (choix à discuter)

---

## Étape 2 – Agent LangGraph (Lichess + Stockfish) ✅

### Services
- [x] `services/chess_utils.py` : validation FEN et légalité des coups avec python-chess
- [x] `services/lichess.py` : client opening explorer (masters), jeton obligatoire, timeouts, gestion 401/429, cache MongoDB (TTL 24 h)
- [x] `services/stockfish.py` : évaluation UCI via python-chess, profondeur configurable, meilleur coup + centipawns/mate
- [x] `services/llm.py` : fabrique de modèle selon `LLM_PROVIDER` (groq / google_genai / ollama), dépendances LangGraph + LangChain ajoutées

### Graphe LangGraph
- [x] État du graphe : FEN, coups théoriques, évaluation, contexte RAG, vidéos, réponse finale, erreurs cumulées
- [x] Nœud `analyse_position` : parse la FEN, détecte le trait, partie terminée
- [x] Nœud `coups_theoriques` : appel Lichess
- [x] Arête conditionnelle : coups théoriques trouvés → explication, sinon → Stockfish (+ partie terminée → rédaction)
- [x] Nœud `evaluation_stockfish`
- [x] Nœud `redaction` : le LLM rédige la recommandation pédagogique (sans jamais recopier la FEN), texte de secours sans LLM
- [x] Journalisation des décisions du graphe : `logger.info` par nœud + champ `decisions` renvoyé par l'API

### API
- [x] `GET /api/v1/moves/{fen}` : coups théoriques Lichess
- [x] `GET /api/v1/evaluate/{fen}` : évaluation Stockfish (paramètre `depth` optionnel)
- [x] `POST /api/v1/agent/analyze` : exécution complète du graphe
- [x] FEN passée en path param `{fen:path}` : `/` capturés, espaces en `%20` ou `_`
- [x] Erreurs propres : FEN invalide → 422, API externe en panne → 503 avec message (Retry-After si 429)

### Qualité
- [x] Tests unitaires services (MockTransport httpx, doublures), graphe, routes ; tests réels Stockfish/Lichess/LLM ignorés sans clés
- [x] Logique métier séparée de la logique API (routes fines, services testables, gestionnaires d'exceptions centralisés)
- [x] Documentation Swagger des endpoints (résumés, docstrings, exemples)

---

## Étape 3 – RAG Wikichess dans Milvus

- [x] Source : ficgs.com interdit les robots (`robots.txt`) → pages enregistrées à la main dans `data/raw/wikichess/` (liste et mode d'emploi : `docs/INGESTION.md`)
- [x] `services/wikichess.py` : analyse d'une page (texte, ECO, ouverture, contributeurs, coups suivants + stats)
- [x] Stockage des documents bruts dans MongoDB (`wikichess_articles` : source, URL, date, texte, coups)
- [x] `services/chunking.py` : chunks de ~200 mots par paragraphes, recouvrement 30 mots
- [x] Test de charge des modèles d'embedding (RAM, vitesse, qualité) → `intfloat/multilingual-e5-small` par défaut, Qwen3 en option (`docs/BENCHMARK_EMBEDDINGS.md`)
- [x] Service `services/embeddings.py` : chargement paresseux du modèle, préfixes query/passage, vecteurs normalisés
- [x] Script `scripts/ingest_wikichess.py` : HTML → Mongo → chunks → embeddings → Milvus (idempotent, `--reset`)
- [x] `services/vector_store.py` : schéma, index AUTOINDEX/IP, insertion, recherche, filtre par ouverture
- [x] Ingestion réelle : 15 pages → 15 chunks dans Milvus, lignes complètes + FEN reconstituées (14/15), en-tête de chunk (`docs/INGESTION.md`)
- [x] `GET /api/v1/vector-search?q=&opening=&limit=` : service `retrieval.py`, 503 si Milvus absent, tests avec doubles + test réel
- [x] Nœud `contexte_rag` (en théorie seulement) : FEN exacte → code ECO → vectoriel (score + volume ECO), passages dans le prompt, `contexte_mode` dans la réponse
- [x] Évaluation manuelle de la pertinence sur 7 requêtes (3 en tête, 1 absente ; mieux en anglais) → le nœud RAG cherchera par FEN puis par ouverture avant le vectoriel (`docs/INGESTION.md`)
- [x] Connexion FastAPI ↔ Milvus dans le réseau Docker vérifiée (`http://milvus:19530` depuis le conteneur backend, route et script d'ingestion)

---

## Étape 4 – API YouTube ✅

- [x] `services/youtube.py` : YouTube Data API v3 en httpx (même patron que Lichess, pas de google-api-python-client), requête « <ouverture> chess opening », `search.list` puis `videos.list`
- [x] Filtrage qualité : durée 3 à 60 min (ni Shorts ni cours de 4 h), 1 000 vues minimum, 3 vidéos max ; langue en option (`YOUTUBE_RELEVANCE_LANGUAGE`) ; pas de liste de chaînes (voir `POINT_MENTOR.md`)
- [x] Gestion quota (10 000 unités/jour, 101 par ouverture) : cache MongoDB `youtube_cache` par requête, TTL 24 h, candidates brutes en cache (changer un seuil ne coûte pas d'appel) ; 403 quotaExceeded → erreur dédiée
- [x] Cas « aucune vidéo trouvée » : liste vide, 200, pas de second appel
- [x] `GET /api/v1/videos/{opening}` : titre, chaîne, durée, vues, miniature, URL et URL d'intégration (`embed_url`) ; 503 si clé refusée, quota ou réseau
- [x] Nœud `videos` branché en parallèle (fan-out) de `contexte_rag` / `evaluation_stockfish`, `redaction` attend les deux ; sans nom d'ouverture, pas d'appel
- [x] Tests : service (MockTransport, filtres, codes d'erreur, cache), route, graphe ; tests réels ignorés sans clé
- [x] Lecture embarquée (iframe YouTube) côté front (étape 5, `video-list`)
- [x] Titres et chaînes décodés (YouTube échappe le HTML : le front affichait `&amp;`), à la lecture pour couvrir le cache

---

## Étape 5 – Interface Angular ✅

- [x] Échiquier interactif `ngx-chess-board` intégré, FEN synchronisée
- [x] `core/services/chess-agent.ts` : client HTTP typé (`core/models/analysis.ts` reflète `AnalyzeResponse`)
- [x] `core/services/analysis-store.ts` : état de l'analyse en signaux (`status`, `result`, `error`), anti-rebond 500 ms + `switchMap` (une seule analyse en vol, toujours la dernière position)
- [x] Panneau de recommandations (`features/analysis/`) : explication (avec avertissement si texte de secours), coups des maîtres avec barres de résultats, évaluation Stockfish en langage courant, extraits Wikichess avec palier et source, trace des décisions dépliable
- [x] Panneau vidéos : miniatures, lien YouTube, un seul lecteur intégré à la fois (`DomSanitizer`)
- [x] Indicateurs de chargement et messages d'erreur (422, 503, backend arrêté), barre d'état de l'API en pied de page
- [x] Déclenchement de l'analyse à chaque coup (souris ou code), via l'événement `moveChange` de l'échiquier
- [x] Clic sur un coup des maîtres ou sur le meilleur coup Stockfish : le coup est joué sur l'échiquier, ce qui relance l'analyse
- [x] Positions de démonstration (menu déroulant), nouvelle partie, annuler le coup, retourner l'échiquier
- [x] Mise en page en grille (bandeau entraîneur, échiquier + coups, Wikichess + vidéos, trace), une colonne sous 960 px, échiquier redimensionné, locale `fr-FR`, labels ARIA
- [x] Bonnes pratiques Angular 21 : composants standalone, `OnPush`, signaux et `input()` / `output()` / `viewChild()`, `inject()`, nouveau control flow, nommage du guide de style (pas de suffixe `Component`), composants de présentation sans HTTP
- [x] Tests vitest (21) : client HTTP (`HttpTestingController`), store (anti-rebond, erreurs), composants, pipes ; `npx ng test --watch=false`

---

## Étape 6 – Packaging et démonstration

- [x] `docker-compose.yml` complet, test depuis une installation fraîche (23 octobre 2026 :
      `docker compose --profile tools down -v && docker compose up --build -d`, pile saine en 86 s)
- [x] Persistance vérifiée : 4 volumes nommés, `docker compose down && up -d` → 15 articles Mongo, 15 chunks
      Milvus et caches toujours là
- [x] Ingestion Wikichess en une ligne : `docker compose exec backend python scripts/ingest_wikichess.py`
      (258 s pour 15 pages)
- [x] README détaillé : démarrage, ingestion, durées mesurées, scénario de démo, accès externe, dépannage
- [~] Application accessible depuis l'extérieur de la machine : ports sur `0.0.0.0` et chemin API relatif via
      nginx, OK depuis Windows en `localhost`, mais refusé sur l'IP Wi-Fi (test du 30 octobre 2026, NAT de WSL2).
      Reste à appliquer le correctif de `docs/BILAN_MENTOR.md` (PowerShell administrateur) et à tester depuis un
      autre appareil
- [x] Test de bout en bout par le proxy nginx du front : Italienne → Lichess + Milvus (FEN exacte) + YouTube +
      LLM en 3 s, puis 1 s (caches Mongo) ; Blackburne-Kostić → Stockfish
- [x] Jeu de positions de démo : 10 positions dans le front (départ, 1. e4, Sicilienne, Italienne, Espagnole,
      Gambit dame, Petrov, piège Blackburne-Kostić, hors théorie, mat du berger), tableau dans EXEMPLES_API
- [x] Positions de démo données en PGN et rejouées coup par coup : « Annuler » remonte l'ouverture, et
      l'historique de la partie précédente est effacé (auparavant, une FEN chargée laissait l'ancien historique
      et « Annuler » faisait réapparaître l'ancienne partie). L'orientation est conservée après un chargement
      ou une nouvelle partie (la librairie remettait les Blancs en bas sans prévenir)
- [x] Lint et tests : `ruff check` propre, 130 tests backend, prettier propre, 38 tests front
- [x] Décision : les 15 pages Wikichess (`data/raw/`) ne sont pas versionnées. Le site porte une mention de
      copyright et interdit les robots, et deux pages enregistrées contiennent du code injecté par une extension
      McAfee. La démo tourne sur la machine qui a les pages ; un clone frais suit `docs/INGESTION.md`

---

## Étape 7 – Étude de faisabilité du système d'analyse vidéo (MCP)

Note de 8 à 10 pages, à concevoir sans implémenter. Livrée : `docs/note_faisabilite/` (source `NOTE.md`,
PDF de 10 pages, 4 schémas, scripts de génération).

- [x] Rappel du besoin (message Slack d'Alan, image extraite du PDF de l'énoncé) et bénéfices pour les joueurs et la FFE
- [x] Pipeline cible : dépôt → échantillonnage 2 img/s → dédoublonnage → détection d'échiquier → board-to-FEN →
      validation et lissage par coups légaux → index MongoDB `fen → (vidéo, t)`
- [x] État de l'art : 2D (tensorflow_chessbot) vs 3D (chesscog 0,23 % d'erreur par case ; fenify-3D 95 % → 85,2 %
      sur vidéo réelle ; ChessReD 15,26 % de positions complètes) ; calcul p⁶⁴ de la FEN exacte
- [x] Schéma d'architecture MCP (FastMCP, Streamable HTTP, OAuth, 3 outils + 1 ressource, extension Tasks),
      intégration LangGraph via langchain-mcp-adapters avec repli sur la recherche YouTube actuelle
- [x] Coûts : build 70 j (≈ 45,6 k€ tout compris ; MVP 2D ≈ 25,4 k€), opex 63 à 93 €/mois d'infrastructure +
      2 j/mois de maintenance ; hypothèses et prix Scaleway relevés en octobre 2026
- [x] Risques : règles de l'API YouTube (stockage interdit sans accord écrit) → catalogue sous licence ; droit
      d'auteur (fouille de textes et de données, opt-out) ; droit à l'image des mineurs ; couverture
- [x] Alternatives : chapitres YouTube (gain rapide), parole et coups annoncés, PGN fournis par les partenaires
- [x] Feuille de route en 5 phases sur 17 semaines, deux points de décision chiffrés
- [x] Schéma d'architecture du POC actuel (figure 1)

---

## Étape 8 – Auto-évaluation et bilan mentor

- [~] Fiche d'auto-évaluation (`docs/auto_evaluation/`) : colonne « Notes » renseignée, 26 cases sur 30 cochées après
      vérification sur la pile (131 tests backend, 38 front, ruff propre). Restent l'accès extérieur et 3 cases
      d'avis personnel : pertinence des réponses, expérience utilisateur, capacité à présenter
- [x] Livrables nommés selon la convention, archive zip dans `livrables/` (ignoré par Git) :
      `python docs/auto_evaluation/preparer_livrables.py`
- [~] Préparation de la session de bilan (`docs/BILAN_MENTOR.md`) : fiche, difficultés, points forts, actions ;
      ressenti personnel à ajouter
- [ ] Avant le dépôt : vérifier que le mentor a accès au dépôt privé

## Idées gardées pour après la formation

- **Chat avec le RAG** : route `POST /api/v1/chat` (question + historique + FEN facultative) qui
  réutilise `search_passages` (Milvus) et `get_chat_model` (Groq) pour répondre à partir des
  extraits Wikichess en citant les sources ; carte « Poser une question au coach » dans le front
  avec un `ChatStore` à signaux. Version simple d'abord (une recherche puis un appel LLM), à
  intégrer dans le graphe LangGraph ensuite. Historique côté front, sans base supplémentaire.
