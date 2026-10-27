# Glossaire

Termes et abréviations rencontrés dans le projet, classés par domaine. À compléter au fil des étapes.

---

## Échecs

**Position** — La situation des pièces sur l'échiquier à un instant donné. C'est l'entrée de l'agent.

**Coup** — Le déplacement d'une pièce. Un « coup complet » = un coup des Blancs + un coup des Noirs ;
un « demi-coup » (*ply*) = le coup d'un seul camp.

**Ouverture** — Les premiers coups d'une partie (10 à 15 coups). Les ouvertures connues ont un nom
(Italienne, Espagnole, Sicilienne…) et un code **ECO** (*Encyclopaedia of Chess Openings*, ex. `C50`).

**Coup théorique** — Coup déjà étudié et joué par les maîtres dans cette position. « Sortir de la théorie » =
atteindre une position que la base d'ouvertures ne connaît plus ; l'agent bascule alors sur Stockfish.

**Trait** — Le camp qui doit jouer (« trait aux Blancs »).

**Case** — Nommée par une colonne `a`–`h` et une rangée `1`–`8` (`e4`). Les Blancs partent des rangées 1–2.

**Pièces** — Roi (K), Dame (Q), Tour (R), Fou (B), Cavalier (N, pour *knight*), Pion (sans lettre).
En FEN : majuscule = Blancs, minuscule = Noirs.

**Roque** — Coup spécial roi + tour. Petit roque `O-O`, grand roque `O-O-O`.

**Prise en passant** — Règle spéciale de capture entre pions. Apparaît comme 4ᵉ champ de la FEN.

**Échec / Mat / Pat** — Échec : le roi est attaqué. Mat : échec sans parade, partie perdue.
Pat : aucun coup légal sans être en échec, partie nulle.

**FEN** (*Forsyth-Edwards Notation*) — Une position en une ligne de texte, 6 champs séparés par des espaces :
pièces rangée par rangée (séparées par `/`), trait, roques possibles, case en passant, compteur de demi-coups,
numéro du coup. Position initiale : `rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1`.
Contient des `/` et des espaces, d'où l'encodage nécessaire dans les URL.

**SAN** (*Standard Algebraic Notation*) — Un coup tel qu'on l'écrit dans les livres : lettre de la pièce +
case d'arrivée. `e4`, `Nf3`, `Bxc6` (prise), `Qh5+` (échec), `Qxf7#` (mat).

**PGN** (*Portable Game Notation*) — Une partie entière : suite de coups SAN numérotés, `1. e4 e5 2. Nf3 Nc6`.
C'est ce que fournit `ngx-chess-board` dans `move.pgn`.

**UCI** (*Universal Chess Interface*) — Deux sens : (1) la notation d'un coup pour les machines, case de départ +
case d'arrivée (`g1f3` = `Nf3`) ; (2) le protocole texte pour dialoguer avec un moteur (`position fen …`,
`go depth 15`, `bestmove …`). Stockfish et l'API Lichess parlent UCI, le LLM et l'affichage parlent SAN.

**Moteur d'échecs** — Programme qui calcule le meilleur coup et évalue une position. **Stockfish** est le plus fort,
gratuit et open source. Sans interface ni explication : il calcule.

**Profondeur** (*depth*) — Nombre de demi-coups que le moteur explore en avant. `STOCKFISH_DEPTH=15` :
rapide (< 1 s) et largement suffisant pour un usage pédagogique.

**Centipion** (*centipawn*, cp) — Unité d'évaluation : 100 cp = l'avantage d'un pion. `+35` = léger avantage
aux Blancs, négatif = avantage aux Noirs. `M3` ou `mate 3` = mat en 3 coups.

**Variante principale** (*PV*, *principal variation*) — La suite de coups que le moteur juge la meilleure
pour les deux camps.

**Mat du berger** — Mat en 4 coups, classique des débutants. Utilisé dans les tests comme position terminée.

**Lichess** — Site d'échecs gratuit et open source. Son **opening explorer** répond, pour une FEN, les coups joués
dans les parties de maîtres (`masters`) ou d'amateurs, avec statistiques et nom de l'ouverture.

**Wikichess** — Encyclopédie collaborative des ouvertures, source des articles du RAG (étape 3).

---

## IA et agents

**LLM** (*Large Language Model*) — Modèle de langage (Qwen, GPT, Gemini, Llama…). Dans ce projet il ne fait que
rédiger l'explication finale à partir des faits collectés par le code.

**Provider / modèle** — Le *provider* héberge et sert le modèle via une API (Groq, Google, Ollama) ;
le *modèle* est le réseau de neurones lui-même (`qwen/qwen3.8-27b`). Un même modèle peut être servi par
plusieurs providers.

**Groq** — Hébergeur d'inférence très rapide, avec un palier gratuit. À ne pas confondre avec Grok (xAI).

**Ollama** — Logiciel pour exécuter un LLM en local sur sa machine. Lent sans GPU.

**Agent** — Programme qui enchaîne des outils (API, moteur, base) pour accomplir une tâche, avec ou sans LLM
pour décider. Ici l'orchestration est déterministe (le code décide), le LLM rédige.

**LangGraph** — Bibliothèque pour décrire un agent comme un **graphe** : un **état** partagé, des **nœuds**
(fonctions qui lisent et complètent l'état) et des **arêtes** (ordre d'exécution, éventuellement
**conditionnelles**).

**Fan-out / fan-in** — Dans LangGraph, une arête conditionnelle qui renvoie une *liste* de nœuds les lance
dans le même pas (fan-out, en parallèle) ; le nœud suivant attend qu'ils aient tous fini (fan-in). Ici
`videos` tourne en même temps que `contexte_rag` ou `evaluation_stockfish`, et `redaction` attend les deux.

**LangChain** — Bibliothèque sœur de LangGraph ; fournit les connecteurs vers les LLM (`langchain-groq`…).

**Appel d'outil** (*tool calling*) — Capacité d'un LLM à demander l'exécution d'une fonction avec des arguments.
Testé à l'étape 1 : certains modèles déforment la FEN, d'où la règle « le LLM ne recopie jamais la FEN ».

**Prompt système** — Instruction de cadrage donnée au LLM avant la conversation (« tu es un entraîneur… »).

**Embedding** — Représentation d'un texte par un vecteur de nombres (384 à 1024 dimensions) tel que deux textes
proches de sens ont des vecteurs proches. Produit par un **modèle d'embedding** (`Qwen3-Embedding-0.6B`).

**Recherche vectorielle** — Trouver les textes dont l'embedding est le plus proche de celui de la question.

**Similarité cosinus** — Mesure de proximité entre deux vecteurs (1 = même direction, 0 = sans rapport).
Avec des vecteurs **normalisés** (norme 1), elle se réduit à un produit scalaire (*inner product*, « IP »
dans Milvus), plus rapide à calculer.

**Préfixes `query:` / `passage:`** — Marqueurs attendus par les modèles de la famille e5 pour distinguer
une question d'un document ; sans eux la qualité chute. D'autres modèles (Qwen3) n'en utilisent pas.

**fp32 / bf16** — Précision des nombres du modèle : 32 bits (standard) ou 16 bits « brain float »
(moitié de RAM, mais pas accéléré par tous les CPU).

**Chargement paresseux** (*lazy loading*) — Ne charger une ressource lourde (modèle) qu'au premier usage,
pour que l'API démarre vite et n'occupe la RAM que si nécessaire.

**RAG** (*Retrieval-Augmented Generation*) — Chercher des passages pertinents (recherche vectorielle) puis les
donner au LLM pour qu'il réponde à partir de sources, au lieu de sa seule mémoire.

**Chunking** — Découpage des articles en morceaux (*chunks*) de quelques centaines de mots avant vectorisation.

**Milvus** — Base de données vectorielle : stocke les embeddings et répond aux recherches de similarité.

**Attu** — Interface web officielle pour explorer Milvus (collections, schémas, données). Profil `tools` du compose.
Fonctionne avec **etcd** (métadonnées) et **MinIO** (stockage des fichiers). Le port 19530 parle gRPC,
le 9091 est le port HTTP (healthcheck).

**FAISS** — Bibliothèque Python de recherche vectorielle en mémoire (pas un serveur). Milvus est la version
« base de données » : persistance, API réseau, filtrage.

**sentence-transformers** — Bibliothèque Python pour calculer des embeddings avec des modèles Hugging Face.

**MCP** (*Model Context Protocol*) — Standard pour exposer des outils à un agent IA via un serveur.
Objet de l'étude de faisabilité (livrable 2), non implémenté.

**Board-to-FEN** — Reconnaître une position d'échecs sur une image/vidéo et produire sa FEN. Sujet du livrable 2.

---

## Backend et API

**API REST** — Interface HTTP : une URL (*endpoint*), une méthode (GET, POST), des réponses JSON.

**FastAPI** — Framework Python pour écrire des API, avec validation des données et documentation automatique.

**Swagger / OpenAPI** — Documentation interactive générée par FastAPI sur `/docs` ; permet de tester les routes.

**Pydantic** — Bibliothèque de validation de données par modèles typés. **pydantic-settings** lit la configuration
depuis les variables d'environnement et `.env`.

**Uvicorn** — Serveur qui exécute l'application FastAPI. `--reload` relance à chaque modification de code.

**Route synchrone / asynchrone** — `def` : FastAPI l'exécute dans un thread, adapté aux clients bloquants
(pymongo, pymilvus). `async def` : réservé au code non bloquant (httpx async), sinon toute l'API gèle.

**CORS** — Mécanisme du navigateur qui bloque les appels entre origines différentes (`localhost:4200` →
`localhost:8000`) sauf autorisation explicite de l'API. Inutile derrière le proxy nginx.

**Codes HTTP** — 200 OK ; 422 données d'entrée invalides (FEN) ; 503 service externe injoignable.

**Healthcheck** — Route qui dit si l'application et ses dépendances sont opérationnelles.

**Timeout** — Délai maximal d'attente d'une réponse avant d'abandonner.

**429 / limite de requêtes** (*rate limit*) — Réponse d'une API quand on l'appelle trop souvent (Lichess
demande d'attendre 60 s). D'où le cache MongoDB.

**Cache** — Conserver une réponse pour ne pas la redemander (ex. : réponse Lichess par FEN, 24 h).

**Quota d'API** — Budget quotidien d'appels. YouTube Data API : 10 000 « unités » par jour, une recherche
(`search.list`) en coûte 100, un détail de vidéos (`videos.list`) 1. D'où le cache par ouverture.

**Durée ISO 8601** — Format de durée renvoyé par YouTube : `PT12M30S` = 12 min 30 s, `PT1H` = 1 h.

**MongoDB** — Base de données de documents JSON. Rôle ici : sessions, cache, documents bruts, catalogue vidéos.

**Mongo Express** — Interface web légère pour parcourir MongoDB. Profil `tools` du compose.

**mongosh** — Shell en ligne de commande de MongoDB, inclus dans l'image Docker `mongo`.

**python-chess** — Bibliothèque Python pour manipuler positions, coups, FEN/SAN et piloter Stockfish.

**httpx** — Client HTTP Python, synchrone ou asynchrone.

**pytest** — Outil de tests Python. **ruff** — Linter et formateur Python.

**uv** — Gestionnaire de dépendances et d'environnements Python. `pyproject.toml` déclare les dépendances,
`uv.lock` fige toutes les versions (transitives comprises).

**Twelve-factor / variables d'environnement** — Principe : la configuration (ports, clés, URL) vit hors du code,
dans l'environnement (`.env`), jamais dans Git.

---

## Frontend

**Angular** — Framework web TypeScript de Google. Version 21 ici (la 22 exige un Node plus récent).

**Composant standalone** — Composant Angular moderne qui déclare lui-même ses imports, sans `NgModule`.

**Signal** — Conteneur de valeur réactif d'Angular : la vue se met à jour quand `signal.set()` est appelé.
`computed()` dérive un signal d'autres signaux ; `input()`, `output()`, `viewChild()` sont les versions signal
des anciens décorateurs `@Input`, `@Output`, `@ViewChild`.

**OnPush** — Stratégie de détection de changements : le composant n'est re-rendu que si une entrée ou un
signal change. Plus rapide et plus prévisible que la stratégie par défaut.

**Store** — Service qui détient l'état partagé (ici l'analyse courante) et l'expose en signaux en lecture
seule. Les composants n'appellent pas HTTP eux-mêmes.

**Composant de présentation** — Composant qui reçoit des entrées et émet des événements, sans connaître ni
HTTP ni le store (`coach-card`, `theoretical-moves`, `video-list`…). Facile à tester et à réutiliser.

**Anti-rebond** (*debounce*) — Attendre que l'utilisateur ait fini d'agir avant de lancer un traitement :
500 ms après le dernier coup, une seule analyse part. `switchMap` annule l'appel précédent s'il est en vol.

**DomSanitizer** — Service Angular qui autorise explicitement une URL ou un HTML jugé sûr. Nécessaire pour
mettre l'URL d'intégration YouTube dans une `iframe`.

**vitest** — Lanceur de tests JavaScript utilisé par `ng test` depuis Angular 20 (à la place de Karma).

**ngx-chess-board** — Composant Angular d'échiquier imposé par l'énoncé. Le paquet npm étant cassé, ses sources
sont embarquées dans `frontend/projects/` (comme dans le dépôt OpenClassrooms `material-chessboard`).

**ng-packagr** — Outil qui compile une librairie Angular.

**SPA** (*Single Page Application*) — Application en une seule page HTML, la navigation se fait côté navigateur.
D'où le `try_files … /index.html` de nginx.

**nginx** — Serveur web qui sert les fichiers Angular compilés et fait **proxy** vers l'API (`/api/` → backend).

**Proxy** — Intermédiaire qui relaie les requêtes : `proxy.conf.json` en dev (`ng serve`), `nginx.conf` en Docker.

**npm ci** — Installation exacte depuis `package-lock.json` (équivalent de `uv sync --frozen`).

---

## Docker et infrastructure

**Image / conteneur** — L'image est le modèle (système + dépendances + code), le conteneur est une instance
en cours d'exécution. Un conteneur est jetable.

**Dockerfile** — Recette de construction d'une image, lue de haut en bas. Chaque instruction crée une **couche**
mise en cache : on copie les fichiers de dépendances avant le code pour ne pas réinstaller à chaque changement.

**Build multi-étapes** — Dockerfile en plusieurs `FROM` : une étape pour compiler, une étape finale allégée
(frontend : Node pour compiler, nginx pour servir).

**Docker Compose** — Décrit et lance plusieurs conteneurs ensemble (`docker-compose.yml`).

**Service** — Un conteneur déclaré dans le compose (`backend`, `mongo`, `milvus`…).

**Réseau Compose / DNS interne** — Les services se joignent par leur nom (`http://milvus:19530` depuis le backend).
Ces noms n'existent pas hors de Docker : depuis la machine, on passe par `localhost` et les ports publiés.

**Port publié** — `"8000:8000"` : port sur la machine à gauche, port dans le conteneur à droite.

**Volume** — Espace de stockage qui survit à la destruction du conteneur. **Volume nommé** (géré par Docker,
`mongo_data`) ou **bind mount** (dossier du projet monté dans le conteneur, `./backend/app:/app/app`).

**Healthcheck Docker** — Commande exécutée périodiquement pour déclarer un conteneur *healthy*.
`depends_on: condition: service_healthy` fait attendre qu'un service soit prêt, pas seulement démarré.

**Profil Compose** — Service optionnel, démarré seulement avec `--profile <nom>` (`local-llm` pour Ollama).

**Alpine / slim** — Variantes d'images allégées. `slim` (Debian) pour Python, `alpine` pour Node et nginx.

**gRPC** — Protocole binaire pour appels entre services (Milvus, port 19530). Pas lisible par un navigateur.

**WSL2** — Sous-système Linux de Windows dans lequel tournent Docker et le projet.

**POC** (*Proof of Concept*) — Prototype destiné à démontrer la faisabilité, pas un produit fini.

**Rechargement à chaud** (*hot reload*) — Le serveur relit le code dès qu'un fichier change (`uvicorn --reload`,
`ng serve`). Possible en Docker grâce au bind mount `./backend/app:/app/app`. Réservé au développement.

**Installation fraîche** — Démarrage sans aucune donnée existante : `docker compose down -v` supprime conteneurs
et volumes, `up --build` reconstruit tout. C'est le test qui prouve qu'un clone du dépôt suffit à faire tourner
le projet (à l'ingestion Wikichess près).

**`depends_on` + `condition: service_healthy`** — Compose n'attend par défaut que le *démarrage* d'un service ;
avec la condition, il attend que son healthcheck soit vert. C'est ce qui fait patienter l'API pendant les 30 à
90 s de démarrage de Milvus.

## Analyse vidéo (étape 7)

**Board-to-FEN** — Reconnaissance d'une position d'échecs sur une image, convertie en notation FEN.
**2D** quand l'échiquier est une interface vue de dessus, **3D** quand c'est un vrai échiquier filmé.

**Précision par case / FEN exacte** — Part des 64 cases bien reconnues, contre part des images dont toute la
position est juste. Avec 95 % par case, à peine 4 % des FEN sont exactes (0,95 puissance 64).

**Hachage perceptuel** — Empreinte courte d'une image, proche pour deux images visuellement proches. Sert à
ne pas analyser deux fois le même échiquier immobile.

**Streamable HTTP** — Transport du protocole MCP au-dessus de HTTP, qui permet de déployer un serveur MCP dans
son propre conteneur, à distance du client. L'autre transport standard, **stdio**, lance le serveur en local.

**Build / opex** — Coût de mise en place (développement, une fois) et coût de fonctionnement (infrastructure et
maintenance, chaque mois).

**TJM** (*taux journalier moyen*) — Prix d'une journée de travail d'un développeur, base du chiffrage en
jours-homme.
