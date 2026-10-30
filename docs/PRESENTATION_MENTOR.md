# Guide de présentation au mentor

Objectif de la séance : montrer **comment le projet a été construit**, brique par brique, puis **dérouler
un cas concret** dans le code (le `main`, une route, le service appelé, le résultat) et le **tester dans
Swagger**, et enfin expliquer **comment les bases ont été remplies**. Ce parcours se passe entre PyCharm, Swagger
et les outils de données ; pour montrer l'interface, suivre le scénario de démo du README. La session de bilan a
son propre support : `docs/BILAN_MENTOR.md`.

Chaque section donne ce qu'on montre, ce qu'on dit, et où cliquer. Durée visée : 40 à 45 minutes.
Les numéros de ligne datent du 22 octobre 2026 ; les noms de fonctions sont stables, `Ctrl+Maj+Alt+N`
dans PyCharm saute dessus.

Les trois idées à faire passer, quoi qu'il arrive :

1. **Construit couche par couche, chaque couche testée avant la suivante** : conteneurs, puis services, puis graphe, puis routes.
2. **Le code décide, le LLM rédige** : il ne choisit pas d'outil, ne recopie pas la FEN, ne cite que des coups fournis.
3. **Aucune panne externe ne bloque** : chaque service a sa dégradation, la seule erreur bloquante est une FEN invalide.

---

## 0. Avant la séance

```bash
cd ~/dev/formation-ai-engineer/Projet13
docker compose --profile tools up -d        # pile complète + Attu + Mongo Express
docker compose ps                           # tout "healthy" (Milvus met ~1 min)
curl -s localhost:8000/api/v1/healthcheck   # "status": "ok"
```

Onglets navigateur, dans cet ordre :

| Onglet | URL | Sert à |
|---|---|---|
| Swagger | http://localhost:8000/docs | tester chaque route en direct |
| Mongo Express | http://localhost:8011 | voir le cache et les articles bruts |
| Attu | http://localhost:8010 | voir la collection Milvus |

PyCharm : garder l'arborescence du projet visible à gauche, c'est elle qui raconte la structure. Fichiers à
ouvrir d'avance, dans l'ordre où ils seront montrés :

```
docker-compose.yml
backend/app/core/config.py
backend/app/main.py
backend/app/api/v1/router.py
backend/app/api/v1/moves.py
backend/app/services/lichess.py
backend/app/services/cache.py
backend/app/api/errors.py
backend/app/api/v1/agent.py
backend/app/agent/graph.py
backend/app/agent/nodes.py
backend/app/agent/prompts.py
backend/scripts/ingest_wikichess.py
backend/tests/test_agent_graph.py
docs/TACHES.md
docs/POINT_MENTOR.md
```

**Ne jamais afficher `.env`** : il contient les vraies clés. Pour parler de configuration, montrer
`.env.example` ou `config.py`. Terminal avec police agrandie, ouvert dans `Projet13`.

---

## 1. Comment le projet a été construit (10 min)

**Montrer** d'abord l'arborescence dans PyCharm, puis dans le terminal :

```bash
git log --reverse --oneline | cut -c1-110
```

**Dire** : huit étapes, du 18 au 30 octobre ; les quatre premières sont détaillées ici. Chaque étape ajoute une brique et sa
documentation, et la brique est testée avant de passer à la suivante. `docs/TACHES.md` est la liste des
cases cochées, étape par étape.

### Étape 1 (18 octobre) : un squelette qui tourne avant d'écrire une ligne de métier

**Montrer** : `docker-compose.yml`, `backend/Dockerfile`, `backend/pyproject.toml`, `app/core/config.py`,
`app/api/v1/healthcheck.py`.

**Dire** :
- Six conteneurs dès le premier jour : backend FastAPI, frontend nginx, MongoDB, Milvus avec ses deux
  dépendances etcd et MinIO. Ports et mots de passe dans `.env`, versions épinglées.
- Toute la configuration passe par `config.py` (pydantic-settings) : une variable d'environnement = un
  attribut typé avec sa valeur par défaut. Rien n'est écrit en dur dans le code.
- La première route est `/healthcheck` : elle vérifie Mongo, Milvus et Stockfish. Tant qu'elle ne répondait
  pas `ok` dans le conteneur, rien d'autre n'a été commencé.
- Premier test pytest sur cette route, lancé dans le conteneur : la commande de test n'a jamais changé depuis.

### Étape 2 (19 et 20 octobre) : les services, puis le graphe, puis les routes

**Montrer** : le dossier `app/services/` puis `app/agent/`, puis `app/api/v1/`.

**Dire** l'ordre, c'est l'argument principal :
1. `chess_utils` : valider une FEN avec python-chess. Tout le reste en dépend.
2. `stockfish` : parler au moteur en UCI, récupérer score et meilleur coup. Testé seul.
3. `lichess` + `cache` : l'explorer des parties de maîtres, le jeton, les erreurs 401 et 429, et le cache
   Mongo avec index TTL parce que Lichess limite le débit.
4. `llm` : une fabrique qui construit le modèle selon `LLM_PROVIDER`. Groq gratuit par défaut.
5. Le graphe LangGraph seulement une fois les quatre services testés : état, nœuds, arêtes conditionnelles.
6. Les routes en dernier, fines : elles appellent un service ou le graphe, c'est tout. Les erreurs sont
   traduites en 422 ou 503 dans un seul fichier, `errors.py`.
7. Puis la trace `decisions` : chaque nœud note ce qu'il a fait et pourquoi. C'est l'outil de débogage et
   ce que le front affichera.

### Étape 3 (20 et 21 octobre) : le RAG Wikichess dans Milvus

**Montrer** : `docs/BENCHMARK_EMBEDDINGS.md`, puis `services/embeddings.py`, `wikichess.py`,
`chunking.py`, `vector_store.py`, `scripts/ingest_wikichess.py`, `retrieval.py`.

**Dire** :
- D'abord une mesure : quel modèle d'embedding tient sur cette machine. Qwen3 cité par l'énoncé prend
  2,7 Go et 3 à 9 secondes par phrase, `multilingual-e5-small` 1 Go et 80 ms. Choix mesuré, Qwen3 reste
  sélectionnable par variable d'environnement.
- Ensuite le pipeline, chaque maillon testé seul : lire une page Wikichess, découper en chunks, vectoriser,
  insérer dans Milvus. Le script d'ingestion enchaîne les quatre.
- Les pages sont enregistrées à la main parce que le site interdit les robots (section 4).
- Ingestion réelle en deux fois, 6 pages puis 15, avec une évaluation de pertinence sur 7 questions. Cette
  évaluation a changé la conception : la recherche se fait par FEN exacte, puis par code ECO, et le vecteur
  en dernier (point 21 du point mentor).
- Puis la route `/vector-search` et le nœud `contexte_rag` dans le graphe. Les outils Attu et Mongo
  Express ont été ajoutés à ce moment pour voir ce qui était en base.

### Étape 4 (21 octobre) : YouTube

**Montrer** : `services/youtube.py`, `api/v1/videos.py`, et dans `nodes.py` la fonction `apres_theorie`.

**Dire** : même patron que Lichess (httpx, client injectable, cache Mongo), un filtre de qualité sur la
durée et les vues, et un nœud `videos` qui tourne en parallèle du RAG ou de Stockfish. Une recherche coûte
101 unités sur les 10 000 du quota quotidien, d'où le cache.

---

## 2. Cas concret n° 1 : une route simple, du `main` à Swagger (10 min)

On suit `GET /api/v1/moves/{fen}`, la route la plus simple avec un service derrière. Même mouvement pour
toutes les autres.

### Dans le code

| Étape | Fichier, fonction | Dire |
|---|---|---|
| 1 | `app/main.py` | L'application : CORS pour Angular, le routeur monté sous `/api/v1`, les gestionnaires d'erreurs enregistrés une fois. Trente lignes. |
| 2 | `app/api/v1/router.py` | Un fichier par route, regroupées ici avec leur tag Swagger. |
| 3 | `app/api/v1/moves.py`, `moves` (l. 28) | La route : décode la FEN, appelle `lichess.get_theoretical_moves`, construit la réponse typée `MovesResponse`. Pas de logique métier ici. |
| 4 | `app/api/v1/fen.py`, `fen_from_path` | Une FEN contient des `/` et des espaces : paramètre `{fen:path}`, et les `_` acceptés à la place des espaces. |
| 5 | `app/services/lichess.py`, `get_theoretical_moves` (l. 111) | Normalise la FEN, regarde le cache, sinon `fetch_masters` appelle l'explorer avec le jeton. `_parse` écarte les coups sous 10 parties : c'est la définition de « théorique ». |
| 6 | `app/services/cache.py` | Cache générique : une collection Mongo par source, `_id` = clé, index TTL 24 h créé côté Mongo. Mongo absent : avertissement, on continue sans cache. |
| 7 | `app/api/errors.py` | Les exceptions du service (`LichessError`, `LichessRateLimited`) deviennent des 503 avec message, et `Retry-After: 60` pour un 429. FEN invalide → 422. |

### Dans Swagger

Onglet Swagger, section **chess**, déplier `GET /api/v1/moves/{fen}` :

1. Montrer la doc générée : résumé, description, exemple de FEN. Dire qu'elle vient des docstrings et des
   modèles Pydantic, rien n'est écrit deux fois.
2. **Try it out**, coller la FEN de l'Italienne telle quelle, avec ses espaces :
   `r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3`, **Execute**.
3. Lire la réponse : `opening` Italian Game C50, `moves` avec Bc5 et Nf6 en tête et leurs taux de
   victoire, `in_theory: true`, `from_cache: false`.
4. **Execute** une seconde fois : `from_cache: true`. Dire : « la réponse vient de Mongo, Lichess n'a pas
   été rappelé ».
5. Onglet Mongo Express, base `chess_agent`, collection `lichess_cache` : le document vient d'apparaître,
   `_id` = la FEN, `value` = la réponse brute, `created_at` pour l'expiration.
6. Retour Swagger, coller `pas une fen`, **Execute** : **422** « FEN invalide ». Puis la position hors
   théorie `rnbqkbnr/1ppppppp/8/p6P/8/8/PPPPPPP1/RNBQKBNR b KQkq - 0 2` : `in_theory: false`, liste vide.

Si le mentor demande une autre route : `GET /evaluate/{fen}` avec `6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1`
donne `mate_in: 1`, `best_move: "Ra8#"`. Même chaîne : `evaluate.py` → `services/stockfish.py`.

---

## 3. Cas concret n° 2 : l'agent complet (12 min)

Même mouvement, avec le graphe entre la route et les services.

### Dans le code

| Étape | Fichier, fonction | Dire |
|---|---|---|
| 1 | `app/api/v1/agent.py`, `analyze` (l. 34) | La route valide le JSON et appelle `run_agent`. `AnalyzeResponse` est le contrat avec le front : tout l'état du graphe. |
| 2 | `app/agent/graph.py`, `run_agent` (l. 55), `build_graph` (l. 23) | Le schéma ASCII en haut du fichier. Six nœuds, deux arêtes conditionnelles, graphe compilé une fois. |
| 3 | `app/agent/state.py` | L'état partagé : chaque nœud renvoie ce qu'il modifie, LangGraph fusionne. `erreurs` et `decisions` s'additionnent. |
| 4 | `app/agent/nodes.py`, `analyse_position` (l. 22) | python-chess : trait, numéro de coup, partie terminée. Seule exception qui remonte. |
| 5 | `nodes.py`, `coups_theoriques` (l. 38) | Le même service Lichess que la route `/moves`. Panne → erreur consignée, position traitée comme hors théorie. |
| 6 | `nodes.py`, `apres_theorie` (l. 174) | L'arête renvoie une liste : RAG ou Stockfish, et vidéos. Les deux tournent en parallèle, la rédaction attend les deux. |
| 7 | `nodes.py`, `contexte_rag` (l. 84) → `services/retrieval.py`, `context_for_position` (l. 42) | Trois paliers : FEN exacte, code ECO, vecteur avec score minimal et même volume ECO. Toute exception → contexte vide. |
| 8 | `nodes.py`, `videos` (l. 124) → `services/youtube.py`, `get_videos` (l. 175) | Vidéos pour le nom d'ouverture donné par Lichess ; sans nom, aucun appel. |
| 9 | `nodes.py`, `evaluation_stockfish` (l. 68) | L'autre branche, hors théorie. |
| 10 | `nodes.py`, `redaction` (l. 145) → `agent/prompts.py` | `SYSTEM_PROMPT` (l. 5) interdit d'inventer un coup ; `build_user_prompt` (l. 19) donne les faits. Panne du LLM → `fallback_explanation` (l. 80), `explication_source = "modele"`. |

### Dans Swagger

Section **agent**, `POST /api/v1/agent/analyze`, **Try it out**, corps :

```json
{"fen": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3"}
```

**Execute**, puis lire la réponse en commençant par la fin :

- `decisions` : cinq lignes, le chemin suivi. Analyse, Lichess « en théorie, source cache », un passage
  Wikichess « trouvé par fen, article 45 », 3 vidéos, rédaction par Groq.
- `explication` : en français, cite Fc5 et Cf6, les deux coups de tête de Lichess. Dire : « le LLM n'a pas
  le droit d'en citer d'autres ».
- `contexte` : le texte Wikichess avec l'URL source, `contexte_mode: "fen"`.
- `videos` : titre, chaîne, durée, vues, `embed_url` pour l'iframe du front.
- `erreurs` : vide.

Second corps, la position hors théorie :

```json
{"fen": "rnbqkbnr/1ppppppp/8/p6P/8/8/PPPPPPP1/RNBQKBNR b KQkq - 0 2"}
```

`decisions` montre Lichess « hors théorie », pas de RAG, Stockfish avec son meilleur coup, pas de vidéo
faute de nom d'ouverture. Dire : « même entrée, autre chemin, même format de sortie ».

### Une panne, en direct (facultatif, 2 min)

```bash
docker compose stop milvus
```

Relancer le premier corps : **200**, `contexte: []`, `erreurs: ["rag: VectorStoreUnavailableError"]`,
l'explication est quand même rédigée. Dans Swagger, `GET /vector-search` → **503** « Milvus indisponible ».
Puis `docker compose start milvus` (une minute avant d'être sain, continuer pendant ce temps). Le tableau
des dégradations est dans `docs/AGENT.md`.

---

## 4. Comment les bases ont été remplies (8 min)

### MongoDB : deux façons

**Montrer** : Mongo Express, base `chess_agent`, les trois collections.

- `lichess_cache` et `youtube_cache` se remplissent **toutes seules**, à chaque appel qui n'est pas en
  cache (vu en section 2). Onglet **Indexes** de la collection : l'index sur `created_at` avec
  `expireAfterSeconds: 86400`, c'est Mongo qui supprime les documents expirés.
- `wikichess_articles` est remplie par le **script d'ingestion** : un document par page, avec le texte brut,
  l'ECO, l'ouverture, la ligne de coups et la FEN reconstituées, l'URL source.

### Milvus : le pipeline d'ingestion

**Montrer** : le dossier `data/raw/wikichess/` dans PyCharm (15 fichiers `wikichess_N.html`, ignorés par git).

**Dire** : ficgs.com interdit les robots dans son `robots.txt`. Les pages ont été enregistrées à la main
depuis le navigateur ; `docs/INGESTION.md` liste lesquelles et pourquoi (les premières positions des
ouvertures principales : 1. e4, 1. d4, Sicilienne, Italienne, Espagnole, Française, Caro-Kann, Gambit Dame).

**Montrer** : `scripts/ingest_wikichess.py`, la fonction `main`, et suivre les appels :

1. `read_html` : lit le fichier, UTF-8 ou Latin-1 selon ce que le navigateur a produit.
2. `parse_article` (`services/wikichess.py`) : titre, numéro d'article, texte, ECO, liens vers les coups suivants.
3. `reconstruct_lines` : suit les liens entre pages depuis 1. e4 ou 1. d4 et rejoue les coups avec
   python-chess pour obtenir la ligne complète et la FEN de chaque page. C'est ce qui permet la recherche par
   FEN exacte dans l'agent.
4. `chunk_text` (`services/chunking.py`) : paragraphes de 200 mots, recouvrement 30 mots, avec un en-tête
   « ouverture (ECO) after coups » en tête de chaque chunk.
5. `embed_passages` (`services/embeddings.py`) : vecteurs de 384 dimensions, normalisés, préfixe `passage:`.
   Le modèle est téléchargé une fois dans `./models`, monté dans le conteneur.
6. `store.insert` (`services/vector_store.py`) : insertion dans la collection, après suppression des chunks
   de l'article s'il existait déjà. Le script est rejouable.

**Lancer** dans le terminal (quelques secondes, le modèle est déjà en cache) :

```bash
docker compose exec backend python scripts/ingest_wikichess.py
```

Lire les logs : « 15 page(s) à ingérer », une ligne par article avec sa ligne de coups, « total en base :
15 chunks ».

**Montrer** : Attu, Collections → `wikichess_openings` → **Data** : colonnes `article_id`, `opening`,
`eco`, `line`, `fen`, `text`, `vector`. Onglet **Schema** : les champs, l'index AUTOINDEX, la métrique IP
(cosinus, vecteurs normalisés).

**Fermer la boucle dans Swagger** : section **rag**, `GET /vector-search`, `q` = `Italian Game`,
`limit` = 3. L'article 45 (C50) en tête avec un score de 0,83, sa ligne `1. e4 e5 2. Nf3 Nc6 3. Bc4` et sa
FEN. Dire : « c'est cette FEN que le nœud `contexte_rag` compare en premier ».

---

## 5. Tests et qualité (3 min)

```bash
docker compose exec backend pytest -q          # ~2 min, 131 tests : lancer, puis parler pendant que ça tourne
docker compose exec backend ruff check app tests
```

**Montrer** : `tests/test_agent_graph.py`, la fixture `services_factices` et
`test_contexte_rag_en_panne_ne_bloque_pas`.

**Dire** : les nœuds appellent `lichess.get_theoretical_moves` par le module, pas par un import direct ;
`monkeypatch` remplace donc la fonction et aucun test ne touche au réseau. Les tests réels (Lichess,
YouTube, LLM, Stockfish, Milvus) existent mais se sautent sans clé ou sans service. Pour une panne, le
test remplace le service par une fonction qui lève l'exception et vérifie que le graphe va au bout.

---

## 6. Les choix à discuter (5 min)

**Montrer** : `docs/POINT_MENTOR.md`, 26 points. En proposer cinq, laisser le mentor piocher.

| Point | Question posée |
|---|---|
| 1. LLM Groq gratuit, règle « le LLM ne recopie pas la FEN » | Un provider cloud gratuit suffit-il pour la démo ? |
| 19. Fidélité du LLM : faits structurés, température 0,3 | Faut-il vérifier a posteriori que les coups cités sont dans la liste ? |
| 21. RAG : FEN puis ECO avant le vectoriel | Est-ce encore le RAG attendu par l'énoncé ? |
| 22. YouTube en httpx, filtre simple, nœud en parallèle | Vidéos en français en priorité, quitte à en trouver moins ? |
| 6 et 13. Conteneur root, clés en clair dans `.env` | Jusqu'où aller en sécurité pour un POC ? |

Pour le point 21, le chiffre à avoir sous la main : sans le garde-fou de volume ECO, la Scandinave sortait
pour la Ruy Lopez à 0,81 contre 0,82 pour le bon article.

---

## 7. La suite (2 min)

**Montrer** : `docs/TACHES.md`, étapes 5 à 8, puis l'interface sur http://localhost:4200 et la note de faisabilité
(`docs/note_faisabilite/`). Ce qui reste est listé dans `docs/BILAN_MENTOR.md`.

---

## Questions probables

| Question | Réponse courte |
|---|---|
| Pourquoi le LLM ne choisit-il pas lui-même les outils ? | Testé en étape 1 : certains modèles déformaient la FEN passée en argument. L'orchestration par le code est déterministe et testable ; le LLM fait ce qu'il sait faire, rédiger. |
| Qu'est-ce qui empêche le LLM d'inventer un coup ? | Prompt système qui l'interdit, prompt utilisateur limité aux coups vérifiés, température 0,3. Pas une garantie absolue : la vérification a posteriori est au point 19. |
| Pourquoi trois paliers dans le RAG ? | 15 passages courts sur le même sujet, modèle léger : scores serrés entre ouvertures. FEN et ECO sont des clés exactes, plus fiables qu'une similarité. |
| Pourquoi `e5-small` et pas Qwen3 ? | Mesuré : 2,7 Go et 3 à 9 s par phrase contre 1 Go et 80 ms. Qwen3 reste sélectionnable. |
| Pourquoi LangGraph pour un graphe si simple ? | État typé, arêtes conditionnelles, fan-out natif, diagramme généré, et c'est la stack imposée. |
| Que se passe-t-il si Lichess tombe ? | Erreur consignée, position traitée comme hors théorie, Stockfish prend le relais, réponse 200. |
| Pourquoi un cache Mongo et pas Redis ? | Mongo est déjà là, l'index TTL expire côté serveur. Mongo absent, on continue sans cache. |
| Comment la FEN passe-t-elle dans l'URL ? | `{fen:path}` pour les `/`, espaces en `%20` ou `_`. |
| Les vidéos influencent-elles l'explication ? | Non, elles ne vont pas dans le prompt : le LLM n'a rien de vérifiable à en dire. |
| Combien coûte une analyse ? | Zéro : Groq gratuit, Lichess gratuit avec jeton, YouTube 101 unités sur 10 000 par jour, le reste en local. |
| Pourquoi des pages enregistrées à la main ? | `robots.txt` de ficgs.com interdit les robots. Le script lit les fichiers locaux. |

---

## Si quelque chose casse pendant la séance

- **Groq ne répond pas** : la réponse arrive avec `explication_source: "modele"`. Le dire, montrer `fallback_explanation`.
- **Lichess 429** : attendre 60 s ; les positions déjà vues sont en cache.
- **Milvus pas encore sain** : montrer Mongo Express en attendant.
- **Un conteneur est tombé** : `docker compose up -d` relance ce qui manque sans toucher aux données.
- **Perdu dans PyCharm** : `Ctrl+Maj+Alt+N`, taper le nom de la fonction du tableau.
- **Plus de temps** : garder les sections 1, 2 et 4, résumer la 3 avec la trace `decisions`.
