# Points à discuter avec le mentor

Choix techniques pris pendant le projet, avec leur justification, l'alternative écartée
et la question ouverte. À compléter à chaque étape.

Légende : ✅ validé par le mentor · ❓ à discuter · ⚠️ point de vigilance

---

## Étape 1 – Environnement et structure

### 1. LLM : Groq (gratuit) + modèle `qwen/qwen3.8-27b` ❓

- **Décision** : provider Groq (API gratuite, sans carte bancaire), modèle Qwen 3.8 27B. Provider et modèle
  sont deux variables séparées (`LLM_PROVIDER`, `LLM_MODEL`) : changer de LLM = changer le `.env`.
- **Pourquoi** : contrainte « aucun coût ». L'énoncé cite Qwen. Test d'appel d'outils : `gpt-oss-120b`
  déformait le FEN passé en argument, `qwen3.8-27b` et `gpt-oss-20b` le recopiaient correctement.
- **Alternatives** : Gemini 2.5 Flash (palier gratuit Google, quota faible) ; Ollama local (profil compose
  `local-llm`, trop lent sans GPU, RAM limitée à 7,6 Go).
- **Règle de conception qui en découle** : l'agent ne doit jamais faire recopier le FEN par le LLM.
  Le FEN transite par l'état du graphe LangGraph, pas par les arguments d'outils.
- **Questions** : le choix d'un provider cloud gratuit est-il acceptable pour la démo ? Faut-il prévoir
  une bascule automatique si le quota Groq est atteint ?

### 2. Embeddings : `intfloat/multilingual-e5-small` par défaut, Qwen3 en option ❓

- **Mesuré** (`docs/BENCHMARK_EMBEDDINGS.md`, CPU i7-1165G7, 7,6 Go) : Qwen3-Embedding-0.6B = 2,7 Go de RAM
  en fp32, 3 à 9 s par phrase, 16 à 23 s par chunk ; la machine part en swap. e5-small = 1 Go, 80 ms par
  phrase, 0,3 s par chunk, multilingue (les articles Wikichess sont en français), 512 tokens de contexte.
- **Décision** : e5-small par défaut avec ses préfixes `query:` / `passage:` ; Qwen3 reste sélectionnable
  par `EMBEDDING_MODEL` (l'énoncé le cite « par exemple », en demandant un modèle « léger »).
- **Écarté** : `all-MiniLM-L6-v2` (anglais seulement) ; `paraphrase-multilingual-MiniLM-L12-v2` (128 tokens
  max, chunks tronqués, classement moins bon sur l'exemple).
- **Question** : ce choix justifié par la mesure convient-il, ou faut-il garder Qwen3 malgré la lenteur ?

### 3. Rôle de MongoDB ❓

- **Décision** (l'énoncé impose MongoDB sans préciser son usage) : historique des sessions et analyses,
  cache des réponses Lichess / Stockfish / YouTube (quotas API), documents Wikichess bruts avant
  vectorisation, catalogue des vidéos.
- **Question** : cette répartition Mongo (documents) / Milvus (vecteurs) correspond-elle à l'attendu ?

### 4. Stockfish embarqué dans l'image backend ❓

- **Décision** : paquet Debian `stockfish` (17.1) installé dans l'image, piloté par python-chess (UCI).
- **Pourquoi** : exécutable sans état, lancé à la demande ; un conteneur séparé aurait demandé un serveur
  réseau autour. Pas de binaire téléchargé depuis GitHub (URL à maintenir, pas de vérification).
- **Prix** : version non optimisée pour le CPU hôte. Négligeable à `depth 15`.
- **Question** : `depth 15` est-il une profondeur raisonnable pour un usage pédagogique ?

### 5. Dépendances Python : `pyproject.toml` + `uv.lock` ✅ (choix utilisateur)

- **Décision** : uv plutôt que `requirements.txt` ; versions figées (transitives comprises) dans le lock.
- **Dans l'image** : `uv sync --frozen --no-install-project`, groupe `dev` inclus (pytest, ruff) car les
  tests tournent dans le conteneur. Une image de production ajouterait `--no-dev`.

### 6. Dockerfile backend : image unique, root ⚠️

- **Décision** : `python:3.12-slim`, pas de build multi-étapes (wheels précompilés, gain minime),
  pas d'utilisateur non-root (complique le montage de volume sous WSL).
- **Question** : ces simplifications sont-elles acceptables pour un POC, à condition d'être
  listées comme améliorations dans la note finale ?

### 7. `docker-compose.yml` ❓

- **Volumes nommés** (`mongo_data`, `milvus_data`…) plutôt que des dossiers `./volumes/` comme dans le
  compose officiel Milvus : pas de problème de droits, rien à ignorer dans Git.
- **`depends_on` avec `condition: service_healthy`** : le backend attend que Mongo et Milvus répondent,
  pas seulement qu'ils existent. Milvus a un `start_period` de 90 s.
- **Code backend monté en volume + `--reload`** : image de développement. À retirer pour la prod.
- **`security_opt: seccomp:unconfined`** sur Milvus : repris du compose officiel, requis par leur moteur.
  Acceptable en local, à réévaluer en production.
- **Ollama sous profil `local-llm`** : non démarré par défaut (RAM).
- **Question** : faut-il livrer un second compose « production » (sans reload, `--no-dev`, non-root)
  ou documenter les différences suffit-il ?

### 8. Healthcheck : toujours HTTP 200, statut `ok` / `degraded` ❓

- **Décision** : `/api/v1/healthcheck` vérifie Mongo (ping, timeout 2 s), Milvus (`list_collections`,
  timeout 2 s) et Stockfish (présence du binaire). Ne lève jamais d'exception : renvoie 200 avec le détail
  service par service.
- **Alternative** : renvoyer 503 si un service est down (convention de certains orchestrateurs).
- **Question** : préférence pour 200 + détail (lisible dans Swagger / le front) ou 503 ?

### 9. Routes synchrones (`def`) pour les clients bloquants ✅

- **Décision** : `def` et non `async def` quand la route utilise pymongo / pymilvus (bloquants) ; FastAPI
  les exécute dans un threadpool. `async def` réservé aux appels httpx async (Lichess, YouTube).
- **À venir** : connexions partagées ouvertes au démarrage (`lifespan`) plutôt qu'à chaque appel.

### 10. Librairie d'échiquier `ngx-chess-board` embarquée dans le dépôt ⚠️

- **Problème** : le paquet npm 3.0.0 contient des sources TypeScript non compilées, inutilisables.
- **Décision** : comme le dépôt OpenClassrooms `material-chessboard`, sources 2.2.3 copiées dans
  `frontend/projects/ngx-chess-board`, compilées comme projet de librairie (ng-packagr) avec un
  `tsconfig` non strict ; l'application reste en mode strict et importe le résultat compilé.
- **Conséquences** : `npm install --legacy-peer-deps` (la lib déclare Angular 12), dépendances `lodash`
  et `@angular/cdk` ajoutées, build de la lib avant chaque `npm start` / `npm run build`.
- **Question** : cette approche (code tiers vendorisé) est-elle acceptable ? Une alternative serait de
  réécrire un composant d'échiquier avec `chess.js` seul.

### 11. Angular 21 et non 22 ✅

- Angular CLI 22 exige Node ≥ 22.22.3 ; machine en 22.21.1. Angular 21 est LTS, aucune différence
  fonctionnelle pour le projet.

### 12. Frontend servi par nginx en Docker, `ng serve` en développement ✅

- URLs d'API relatives (`/api/v1/...`) ; proxy `nginx.conf` (Docker) ou `proxy.conf.json` (dev) vers
  le backend. Une seule origine vue du navigateur, CORS gardé uniquement pour le mode dev.
- Image multi-étapes : Node pour compiler, nginx pour servir (~50 Mo).

### 13. Sécurité : clés en clair dans `.env` ⚠️

- `.env` gitignoré, `.env.example` sans valeurs. Pas de `SecretStr` ni de gestionnaire de secrets.
- **Question** : attendu pour un POC ? `SecretStr` pydantic était prévu à l'étape 6 et n'a pas été fait.

---

## Étape 2 – Agent LangGraph

### 14. Lichess : jeton obligatoire, base « masters » seule, seuil de 10 parties ⚠️

- **Constat** : depuis mars 2026 l'opening explorer répond 401 sans jeton personnel (gratuit, sans scope,
  https://lichess.org/account/oauth/token). Variable `LICHESS_API_TOKEN`, à documenter pour le mentor.
- **Décision** : base des parties de maîtres uniquement (la « théorie »), pas la base amateurs en secours.
  Un coup est « théorique » s'il a été joué dans ≥ 10 parties (`LICHESS_MIN_GAMES`).
- **Question** : faut-il un secours sur la base amateurs quand les maîtres n'ont rien ?

### 15. Cache MongoDB des appels externes, TTL 24 h ❓

- **Décision** : collection par source (`lichess_cache`…), clé = FEN normalisée, index TTL géré par Mongo.
  Le cache est un confort : si Mongo tombe, on consigne un avertissement et on appelle l'API.
- **Question** : 24 h est-il raisonnable ? (la théorie bouge peu, le quota Lichess est serré)

### 16. Services synchrones, routes `def` ✅ (cohérence)

- Stockfish (sous-processus), pymongo (cache) et le graphe LangGraph sont synchrones : le client Lichess
  l'est aussi (`httpx.Client`). FastAPI exécute les routes `def` dans un threadpool, l'API ne gèle pas.
- **Alternative** écartée : tout async (httpx.AsyncClient + pymongo async) — plus de complexité sans gain
  mesurable sur un POC.

### 17. FEN dans l'URL : `{fen:path}` + underscores acceptés ❓

- **Problème** : une FEN contient des `/` (coupent le chemin) et des espaces (à encoder).
- **Décision** : paramètre de chemin `{fen:path}` pour capturer les `/`, espaces en `%20` ou `_`
  (convention Lichess). L'énoncé écrit `/moves/{fen}`, on le respecte à la lettre.
- **Alternative** : paramètre de requête `?fen=` (plus simple à encoder) ou POST avec corps JSON
  (retenu pour `/agent/analyze`, dont l'entrée va grandir).

### 18. `/agent/analyze` répond toujours 200 si la FEN est valide ❓

- **Décision** : les pannes externes (Lichess, Stockfish, LLM) ne font pas échouer la requête ; elles sont
  consignées dans `erreurs`, `explication_source` vaut `modele` quand le LLM a été remplacé par un texte
  de secours, et `decisions` trace le chemin suivi. Les routes unitaires `/moves` et `/evaluate`, elles,
  répondent 503 pour rendre la panne visible.
- **Pourquoi** : pendant la démo, un quota Groq atteint ou un 429 Lichess ne doit pas afficher une erreur ;
  l'agent répond avec ce qu'il a.
- **Question** : ce contrat (200 + `erreurs`) convient-il, ou préférer 206 / 503 partiels ?

### 19. Fidélité du LLM : faits structurés, température 0,3, camps nommés ⚠️

- **Décision** : le LLM reçoit les coups théoriques avec leurs statistiques et l'évaluation Stockfish déjà
  traduite (« avantage aux Blancs de 0,4 pion »), avec la consigne de ne citer aucun autre coup.
- **Constat en test réel** : la variante Stockfish alterne les camps ; le modèle a un jour conseillé aux Noirs
  un coup des Blancs. Corrigé en nommant le camp de chaque coup dans le prompt.
- **Question** : faut-il une vérification automatique a posteriori (chaque coup SAN cité par le LLM doit
  figurer dans les faits) ? Simple à faire avec python-chess, non implémenté.

### 20. Journalisation des décisions ✅

- Chaque nœud écrit une ligne lisible (`logger.info`) et l'ajoute à `decisions` dans l'état, renvoyé au
  client. `LOG_LEVEL` pilote le niveau ; les bibliothèques bavardes (httpx, pymongo) sont limitées à WARNING.


- Schéma du graphe à proposer avant implémentation : `analyse_position` → `coups_theoriques` (Lichess)
  → arête conditionnelle « en théorie / hors théorie » → `evaluation_stockfish` → `redaction` (LLM).
- Encodage du FEN dans l'URL (`/api/v1/moves/{fen}`, espaces et `/`) : `encodeURIComponent` côté front,
  `path` parameter avec `:path` côté FastAPI, ou passer le FEN en query/body ?

### 21. RAG Wikichess : en-tête de chunk, lignes reconstituées, recherche par FEN avant le vectoriel ⚠️

Les 15 articles Wikichess sont courts (37 à 182 mots) et ne nomment ni les coups ni toujours l'ouverture.
Choix faits (`docs/INGESTION.md`) :

- Reconstitution de la ligne complète et de la FEN de chaque page à partir des liens entre pages
  (parent → enfant) et de python-chess, stockées dans Milvus et MongoDB.
- Chaque chunk commence par un en-tête « ouverture (ECO) after coups ». Gain mesuré mais modeste
  (une question passe de « absent » à rang 3).
- L'évaluation sur 7 questions en français donne 3 bons résultats en tête et 1 échec (Italienne) ; les
  mêmes questions en anglais marchent mieux. Avec e5-small et des passages tous sur le même sujet, les
  scores sont serrés (0,77 à 0,88).

Conséquence, implémentée dans le nœud `contexte_rag` : l'article de la position exacte par FEN, puis les
articles du même code ECO (fourni par Lichess), et seulement en dernier recours la similarité vectorielle sur
le nom anglais de l'ouverture, avec deux garde-fous : score ≥ 0,80 et même volume ECO (même lettre). Sans le
second, la Scandinave (B01) était transmise au LLM pour la Ruy Lopez (C70) ou l'Indienne (A45), à 0,81 contre
0,82 pour le bon article. Testé en direct : Italienne → `fen`, Giuoco Piano → `eco`, Ruy Lopez Morphy → `vectoriel`,
Indienne → `aucun`.

À discuter : est-ce encore du « RAG » au sens attendu par l'énoncé, ou faut-il garder la recherche vectorielle
en premier pour la démonstration, quitte à être moins fiable ? La route `/vector-search` reste purement
vectorielle, elle montre le RAG « classique ». Autres pistes : un modèle d'embedding plus gros (Qwen3-0.6B testé,
3 à 9 s par requête sur cette machine), un reranker, ou plus de pages ingérées.

## Étape 4 – YouTube

### 22. Vidéos YouTube : httpx plutôt que google-api-python-client, filtre simple, nœud en parallèle ❓

- **Décision** : appel direct de l'API REST YouTube Data v3 avec httpx (`search.list` + `videos.list`, clé
  en paramètre), comme pour Lichess. Même patron de tests (MockTransport, client injectable), aucune
  dépendance ajoutée. `google-api-python-client` (cité dans ma liste de tâches initiale) tire google-auth,
  httplib2 et un client généré, pour deux appels GET.
- **Filtre qualité** : durée 3 à 60 min, 1 000 vues minimum, 3 vidéos, ordre de pertinence YouTube. Pas de
  liste de chaînes « connues » : subjectif, à maintenir, et les résultats réels sont déjà bons (Remote Chess
  Academy, Naroditsky, Chessfactor sur l'Italienne). `relevanceLanguage=fr` est disponible mais désactivé :
  les noms d'ouverture viennent de Lichess en anglais, et les vidéos en français sont rares sur ces requêtes.
- **Quota** : 10 000 unités/jour, 101 par ouverture → une centaine d'ouvertures par jour sans cache. Cache
  MongoDB 24 h par requête, candidates brutes (le filtre se fait à la lecture). Un `403 quotaExceeded` donne
  une erreur dédiée, 503 sur la route, vidéos vides dans l'agent.
- **Graphe** : `videos` tourne en **parallèle** de `contexte_rag` ou de `evaluation_stockfish` (l'arête
  conditionnelle renvoie une liste de nœuds), `redaction` attend les deux. Gain : pas de latence ajoutée
  (YouTube ≈ 0,5 s, Stockfish 1 à 2 s). Les vidéos ne vont pas dans le prompt : le LLM n'a rien à en dire.
- **Questions** : les vidéos doivent-elles être proposées en français en priorité (quitte à en trouver
  moins) ? Faut-il un cache plus long que 24 h pour YouTube (les bonnes vidéos changent peu) ?

## Étape 5 – Front Angular

### 23. Front : signaux, store, composants de présentation, contrat API en snake_case ❓

- **Architecture** : `core/` (modèles, client HTTP, store), `features/` (échiquier, analyse), `shared/`
  (pipes). Un seul service parle à HTTP (`ChessAgent`), un seul détient l'état (`AnalysisStore`, signaux en
  lecture seule). Les composants d'analyse sont de pure présentation : entrées `input()`, sorties `output()`,
  `OnPush` ; `app.ts` les dispose dans une grille CSS (bandeau de l'entraîneur, échiquier et coups côte à
  côte, encyclopédie et vidéos côte à côte, trace en bas ; une colonne sous 960 px). Nommage du guide de style Angular 20+ (`chess-board.ts`, classe `ChessBoard`), c'est ce que
  génère le CLI du projet.
- **Anti-rebond** : `debounceTime(500)` puis `switchMap` dans le store. Un joueur qui enchaîne trois coups
  ne déclenche qu'une analyse, celle de la dernière position, et l'appel précédent est annulé s'il est
  encore en vol. Test dédié.
- **Jouer le coup recommandé** : le clic appelle `ChessBoard.playMove(uci)` ; la librairie émet
  `moveChange` comme pour un coup à la souris, donc le même chemin relance l'analyse. Promotion UCI
  (`e7e8q`) traduite en indice de la librairie.
- **Vidéos** : un seul lecteur intégré à la fois, ouvert au clic sur la miniature ; l'URL d'intégration passe
  par `DomSanitizer.bypassSecurityTrustResourceUrl`. Trois iframes chargées d'office auraient pesé sur la page.
- **Contrat API** : les interfaces TypeScript reprennent les noms snake_case du JSON (`coups_theoriques`,
  `explication_source`). Pas de couche de conversion camelCase : moins de code, et ce que Swagger affiche est
  ce que le front reçoit. À discuter : un mapper serait plus « Angular », au prix d'un fichier de plus.
- **Latence** : une analyse complète prend 5 à 10 s (LLM, YouTube, Stockfish). Le panneau affiche
  « Analyse en cours… » et garde le résultat précédent visible. Premier appel après un redémarrage du backend :
  jusqu'à 60 s, le temps de charger le modèle d'embedding (chargement paresseux).
- **Questions** : faut-il un mapper camelCase ? Faut-il mémoriser les analyses côté front (navigation
  annuler/rejouer) ou laisser le cache Mongo faire ?

## Étape 6 – Packaging et démonstration

### 24. Compose en mode développement, données hors Git, mesures d'une installation fraîche ❓

- **Un seul compose, orienté développement** : le code du backend est monté en volume avec `--reload`, les
  tests et ruff sont dans l'image (`uv sync` sans `--no-dev`). Pour un POC évalué sur une machine, c'est ce
  qui permet de modifier, tester et montrer sans reconstruire. Une image de production retirerait les
  montages, le `--reload` et le groupe dev (deux lignes dans le Dockerfile et le compose). À discuter : faut-il
  un `docker-compose.prod.yml` dès maintenant ?
- **Ordre de démarrage** : `depends_on` avec `condition: service_healthy` sur MongoDB et Milvus, et un
  healthcheck sur l'API. Mesuré après `down -v` : pile saine en 86 s, Milvus étant le plus lent. Sans ces
  conditions, l'API démarre avant Milvus et le premier healthcheck est faux.
- **Persistance** : quatre volumes nommés (Mongo, Milvus, etcd, MinIO). `down` les garde, `down -v` les
  supprime ; vérifié par un arrêt/redémarrage : 15 articles, 15 chunks, caches intacts. Le modèle d'embedding
  (470 Mo) est un bind mount `./models` : téléchargé une fois, partagé entre reconstructions d'image.
- **Les pages Wikichess ne sont pas dans Git** : ficgs.com interdit les robots, les 15 pages sont enregistrées
  à la main et `data/raw/` est ignoré. Conséquence : un clone frais ne peut pas ingérer sans refaire ces
  enregistrements. Les versionner (456 Ko) rendrait l'installation reproductible en une commande, mais le site
  porte une mention de copyright et deux pages enregistrées contiennent du code injecté par une extension McAfee.
  **Décision du 30 octobre : on ne les versionne pas.** La démo tourne sur la machine qui a les pages.
- **Accès externe** : ports publiés sur `0.0.0.0`, front qui appelle `/api/v1` en relatif derrière nginx,
  donc aucune configuration CORS à adapter selon l'adresse. Sous WSL2, testé le 30 octobre : `localhost` répond
  depuis Windows, l'adresse Wi-Fi refuse la connexion. Correctif (portproxy et pare-feu) dans `docs/BILAN_MENTOR.md`,
  à appliquer et à tester depuis un autre appareil.
- **Mesures pour la soutenance** : ingestion 258 s pour 15 pages (CPU partagé avec Milvus), première analyse
  3 s après ingestion, 1 s en cache. Un test Stockfish a expiré une fois pendant que le front se reconstruisait
  en parallèle (7/7 au second passage) : les tests Stockfish dépendent de la charge machine, à garder en tête
  si la CI tourne sur une petite machine.
- **Questions** : un compose de production ? Faut-il lancer l'ingestion
  automatiquement au démarrage (service `ingest` à usage unique) plutôt qu'à la main ?

### 25. Positions de démo en PGN plutôt qu'en FEN ✅

- **Problème constaté** : le menu chargeait une FEN, c'est-à-dire une photo de la position sans les coups
  qui y mènent. « Annuler » ne pouvait pas remonter l'ouverture, et la librairie ne vidait pas son historique :
  après une partie jouée à la main, « Annuler » faisait réapparaître l'ancienne partie.
- **Choix** : chaque position de démo est une ligne PGN (`1. e4 e5 2. Nf3 Nc6 3. Bc4`), rejouée par
  `setPGN` de la librairie. Celle-ci réinitialise l'échiquier puis joue chaque coup par le même chemin qu'un
  coup à la souris : l'historique est reconstruit, l'ancien effacé. Pédagogiquement, l'élève voit comment on
  arrive dans l'ouverture et peut la remonter.
- **Effet de bord corrigé** : `reset()` et `setPGN()` remettent les Blancs en bas sans rien émettre.
  L'orientation est désormais un signal de `ChessBoard`, qui la rétablit après chaque chargement ; la barre
  d'outils lit ce signal au lieu de tenir sa propre copie, qui pouvait diverger.
- **Tests** : les dix positions de démo sont rejouées dans un vrai composant et comparées à leurs FEN de
  référence ; l'annulation coup par coup, l'effacement de l'ancien historique et la conservation de
  l'orientation ont chacun leur test.
- **Limite** : l'analyseur PGN de la librairie est simple (pas de commentaires imbriqués, désambiguïsation
  partielle comme `Nbd2`). Suffisant pour des lignes d'ouverture écrites à la main, pas pour importer des
  parties quelconques.

## Étape 7 – Étude de faisabilité de l'analyse vidéo

### 26. Note de faisabilité : partis pris à valider ❓

- **Format** : une source Markdown (`docs/note_faisabilite/NOTE.md`, lisible sur GitHub) et un PDF de 10 pages
  généré par script (reportlab, schémas matplotlib). Le PDF est le fichier à déposer, renommé selon la
  convention OpenClassrooms.
- **2D d'abord** : les vidéos pédagogiques montrent surtout des échiquiers d'interface, bien plus simples à
  lire que des échiquiers filmés. Le calcul p⁶⁴ montre pourquoi 95 % de précision par case (fenify-3D)
  donne moins de 4 % de FEN exactes : d'où le lissage par coups légaux avec python-chess.
- **Juridique avant technique** : les règles de l'API YouTube interdisent de télécharger ou stocker les vidéos
  sans accord écrit. Le système ne porte donc que sur des fichiers fournis par la FFE et des partenaires.
  Les points de droit (exception de fouille de textes et de données, droit à l'image) sont signalés, pas
  tranchés : la note prévoit un avis juridique.
- **MCP justifié par la réutilisation**, pas par notre seul agent : pour un graphe déterministe, une route REST
  suffirait. La note le dit explicitement.
- **Chiffrage** : TJM de 500 € et prix Scaleway d'octobre 2026 ; le calcul GPU est négligeable, le coût est
  humain. Questions : le TJM est-il réaliste ? Faut-il chiffrer l'option d'un prestataire d'annotation ?
