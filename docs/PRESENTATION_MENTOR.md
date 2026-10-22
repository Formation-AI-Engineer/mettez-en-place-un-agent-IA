# Guide de présentation au mentor

Fil conducteur pour partager l'écran en passant du code aux outils, sans se perdre. Chaque séquence
donne **ce qu'on montre**, **ce qu'on dit** (deux ou trois phrases) et **où cliquer**. Durée visée :
35 à 40 minutes, questions comprises. Les numéros de ligne sont ceux du 22 octobre 2026 ; les noms de
fonctions ne bougent pas, utilise `Ctrl+Maj+Alt+N` (PyCharm) pour sauter dessus.

Les trois phrases à garder en tête, si tout le reste s'oublie :

1. **Le code décide, le LLM rédige.** Il ne choisit pas d'outil, ne recopie pas la FEN, ne cite que des coups fournis.
2. **Aucune panne externe ne bloque.** Chaque service a sa dégradation ; la seule erreur bloquante est une FEN invalide.
3. **Tout est testable sans réseau.** Les routes et les nœuds appellent les services par attribut de module, remplacés par des doublures dans les tests.

---

## 0. Dix minutes avant la séance

```bash
cd ~/dev/formation-ai-engineer/Projet13
docker compose --profile tools up -d          # pile complète + Attu + Mongo Express
docker compose ps                             # tout doit être "healthy" (Milvus met ~1 min)
curl -s localhost:8000/api/v1/healthcheck     # "status": "ok"
curl -s "localhost:8000/api/v1/vector-search?q=Italian%20Game&limit=1"   # count 1 → l'ingestion est en place
```

Si `vector-search` renvoie `count: 0` : `docker compose exec backend python scripts/ingest_wikichess.py`.

Onglets navigateur à ouvrir, dans cet ordre (un seul écran, on passe de l'un à l'autre avec `Ctrl+Tab`) :

| Onglet | URL | Sert à |
|---|---|---|
| Swagger | http://localhost:8000/docs | montrer les 6 routes et leur doc |
| Mongo Express | http://localhost:8011 | cache Lichess / YouTube, articles bruts |
| Attu | http://localhost:8010 | collection Milvus, chunks, schéma |
| Éditeur Lichess | https://lichess.org/editor | visualiser une FEN si le mentor le demande |

PyCharm : ouvrir d'avance ces fichiers, dans cet ordre d'onglets (c'est l'ordre de la chaîne d'appel) :

```
backend/requests.http
backend/app/main.py
backend/app/api/v1/router.py
backend/app/api/v1/agent.py
backend/app/agent/graph.py
backend/app/agent/nodes.py
backend/app/services/lichess.py
backend/app/services/retrieval.py
backend/app/services/youtube.py
backend/app/agent/prompts.py
backend/app/api/errors.py
backend/tests/test_agent_graph.py
docs/POINT_MENTOR.md
```

**Ne jamais ouvrir `.env` à l'écran** : il contient les vraies clés. Si on parle de configuration, montrer
`.env.example` ou `backend/app/core/config.py`.

Préparer un terminal dans `Projet13` avec une police lisible (zoom 150 %).

---

## 1. Le besoin et l'architecture (3 min)

**Montrer** : `README.md`, le schéma ASCII en haut et le tableau des services.

**Dire** : la FFE veut un assistant qui aide un jeune joueur à apprendre les ouvertures. Il reçoit une
position, dit ce que jouent les maîtres, explique les idées, et propose des vidéos. Quand la position sort
de la théorie, le moteur Stockfish prend le relais. Tout tourne dans un `docker compose` : FastAPI et
l'agent, MongoDB, Milvus, le front Angular. Les API externes sont Lichess, YouTube et un LLM gratuit (Groq).

**Pointer** : dans `docker-compose.yml`, les services `backend`, `mongo`, `milvus`, et le profil `tools`.
Dire que Milvus a besoin d'`etcd` et `minio`, ce qui explique les 6 conteneurs.

---

## 2. La démo d'abord (4 min)

Le mentor doit voir le résultat avant le code.

**Montrer** : `backend/requests.http`, requête « Agent complet, chemin en théorie » (l'Italienne après
3. Bc4). Cliquer sur ▶.

**Lire la réponse de bas en haut** :

- `decisions` : cinq lignes qui racontent le chemin : analyse, Lichess « en théorie », passage Wikichess
  trouvé par `fen`, 3 vidéos, rédaction par Groq. Dire : « c'est le journal de bord de l'agent, c'est lui
  que j'utilise pour déboguer et que le front affichera ».
- `explication` : en français, 4 à 6 phrases, qui cite Fc5 et Cf6. Dire : « ces deux coups viennent de
  Lichess, le LLM n'a pas le droit d'en citer d'autres ».
- `coups_theoriques` : les statistiques derrière.
- `contexte` et `contexte_mode` : le passage Wikichess avec son URL source, et le palier qui l'a trouvé.
- `videos` : titre, chaîne, durée, vues, `embed_url` pour le front.
- `erreurs` : vide.

**Enchaîner** avec la requête « hors théorie » (1. h4 a5 2. h5) : `decisions` montre Lichess « hors
théorie » puis Stockfish, pas de RAG, `evaluation` avec le meilleur coup. Dire : « même entrée, autre chemin,
même format de sortie ».

Si le mentor veut voir la position : coller la FEN dans l'éditeur Lichess.

---

## 3. La chaîne complète d'un appel API (12 min)

C'est le cœur de la présentation : suivre la requête de la démo dans le code, fichier par fichier, dans
l'ordre des onglets PyCharm. Une phrase par étape, sans lire le code à voix haute.

| Étape | Fichier, fonction | Dire |
|---|---|---|
| 1 | `app/main.py` | L'application FastAPI : CORS pour Angular, le routeur `/api/v1`, les gestionnaires d'erreurs enregistrés une fois. |
| 2 | `app/api/v1/router.py` | Un fichier par route, regroupées ici avec leurs tags Swagger. |
| 3 | `app/api/v1/agent.py`, `analyze` (l. 34) | La route fait une chose : valider le JSON et appeler `run_agent`. La logique n'est jamais dans la route. `AnalyzeResponse` fixe le contrat avec le front. |
| 4 | `app/agent/graph.py`, `run_agent` (l. 55) puis `build_graph` (l. 23) | Le graphe LangGraph : cinq nœuds, deux arêtes conditionnelles. Montrer le schéma ASCII en haut du fichier. Le graphe est compilé une fois (`lru_cache`). |
| 5 | `app/agent/state.py` | L'état partagé : chaque nœud ne renvoie que ce qu'il modifie, LangGraph fusionne. `erreurs` et `decisions` s'additionnent (`operator.add`). |
| 6 | `app/agent/nodes.py`, `analyse_position` (l. 22) | python-chess valide la FEN et donne trait, numéro de coup, partie terminée. Seule exception qui remonte : FEN invalide → 422. |
| 7 | `nodes.py`, `coups_theoriques` (l. 38) | Appelle le service Lichess. En cas de panne, consigne l'erreur et traite la position comme hors théorie : le graphe continue. |
| 8 | `app/services/lichess.py`, `get_theoretical_moves` (l. 111) | Normalise la FEN, regarde le cache Mongo, sinon appelle l'explorer avec le jeton. Les coups sous 10 parties sont écartés : c'est la définition de « théorique ». |
| 9 | `app/services/cache.py` | Cache générique : une collection par source, index TTL de 24 h côté Mongo. Mongo absent : avertissement, on continue sans cache. |
| 10 | `nodes.py`, `apres_theorie` (l. 174) | L'arête conditionnelle renvoie une **liste** : RAG ou Stockfish, **et** vidéos. Les deux tournent en parallèle, la rédaction attend les deux. |
| 11 | `nodes.py`, `contexte_rag` (l. 84) | Appelle `retrieval.context_for_position`. Toute exception (Milvus, modèle) → contexte vide, erreur consignée. |
| 12 | `app/services/retrieval.py`, `context_for_position` (l. 42) | Trois paliers : FEN exacte, code ECO, vectoriel avec score minimal et même volume ECO. Expliquer pourquoi (point 21). |
| 13 | `app/services/vector_store.py`, `find_by_fen` (l. 132), `search` (l. 114) | La couche Milvus : schéma, filtres, conversion des pannes en `VectorStoreUnavailableError`. Connexion ouverte au premier usage. |
| 14 | `nodes.py`, `videos` (l. 124) | Vidéos pour le nom d'ouverture donné par Lichess ; sans nom, aucun appel. |
| 15 | `app/services/youtube.py`, `get_videos` (l. 173), `_select` (l. 154) | Deux appels REST, cache Mongo par requête (quota 10 000 unités/jour, 101 par ouverture), filtre 3 à 60 min et 1 000 vues. |
| 16 | `nodes.py`, `redaction` (l. 145) | Construit les deux messages, appelle le LLM. Réponse vide ou exception → texte de secours, `explication_source = "modele"`. |
| 17 | `app/agent/prompts.py`, `SYSTEM_PROMPT` (l. 5), `build_user_prompt` (l. 19) | Le prompt système interdit d'inventer un coup. Le prompt utilisateur, ce sont les faits : coups avec statistiques, extraits Wikichess, évaluation traduite en langage courant. Montrer aussi `fallback_explanation` (l. 80). |
| 18 | `app/services/llm.py`, `build_chat_model` (l. 21) | Fabrique selon `LLM_PROVIDER` : Groq, Gemini ou Ollama local. Température 0,3. Changer de LLM = changer le `.env`. |
| 19 | retour à `agent.py` | L'état complet devient `AnalyzeResponse`. Toujours 200 si la FEN est valide. |
| 20 | `app/api/errors.py` | Pour les routes « outil seul » (`/moves`, `/evaluate`, `/vector-search`, `/videos`), les exceptions des services deviennent 503 avec un message, et `Retry-After` quand Lichess limite le débit. |

**Transition** : « la même logique vaut pour chaque route simple : `moves.py` appelle `lichess`,
`evaluate.py` appelle `stockfish`, `videos.py` appelle `youtube`. Trois lignes par route. »

Si le temps manque : sauter les étapes 9, 13 et 18.

---

## 4. Les données (3 min)

**Mongo Express** (onglet 2) : base `chess_agent`.

- `lichess_cache` : ouvrir un document, montrer `_id` = FEN, `value` = réponse brute, `created_at` pour le TTL.
- `youtube_cache` : `_id` = requête en minuscules, `value` = candidates brutes (le filtre se fait à la lecture).
- `wikichess_articles` : un article, avec `line`, `fen`, `source_url`, `next_moves`.

**Attu** (onglet 3) : Collections → `wikichess_openings` → Data. Montrer les colonnes `article_id`,
`opening`, `eco`, `line`, `fen`, `text` et le vecteur de 384 dimensions. Onglet Schema : index AUTOINDEX,
métrique IP (cosinus, vecteurs normalisés).

**Dire** : les pages Wikichess sont enregistrées à la main car `robots.txt` interdit les robots
(`docs/INGESTION.md`). Le script `scripts/ingest_wikichess.py` lit les HTML, stocke le brut dans Mongo,
découpe, vectorise avec `multilingual-e5-small` sur CPU, insère dans Milvus. La ligne de coups et la FEN de
chaque page sont reconstituées en suivant les liens entre pages avec python-chess : c'est ce qui permet la
recherche par FEN exacte.

---

## 5. La robustesse en direct (3 min)

Un seul scénario, choisi d'avance, pour ne pas y passer la séance. Le plus parlant : couper Milvus.

```bash
docker compose stop milvus
```

Relancer la requête « Agent complet, chemin en théorie » dans `requests.http` : **200**, `contexte: []`,
`contexte_mode: "aucun"`, `erreurs: ["rag: VectorStoreUnavailableError"]`, et l'explication est quand même
rédigée. Puis la requête `vector-search` : **503** « Milvus indisponible ».

```bash
docker compose start milvus          # ~1 min avant d'être sain, continuer la présentation pendant ce temps
```

Variante sans rien couper : la requête « FEN invalide » → 422, seule erreur bloquante.

**Dire** : le tableau des dégradations est dans `docs/AGENT.md`, section « Dégradation ».

---

## 6. Les tests (3 min)

```bash
docker compose exec backend pytest -q        # ~2 min, 130 tests ; lancer puis parler pendant que ça tourne
docker compose exec backend ruff check app tests
```

**Montrer** : `tests/test_agent_graph.py`, la fixture `services_factices` et le test
`test_contexte_rag_en_panne_ne_bloque_pas`.

**Dire** : les nœuds appellent `lichess.get_theoretical_moves`, pas une fonction importée directement ;
`monkeypatch` remplace donc l'attribut du module et aucun test ne touche au réseau. Les tests réels
(Lichess, YouTube, LLM, Stockfish, Milvus) existent mais se sautent d'eux-mêmes sans clés ou sans service.
Pour une panne, le test remplace le service par une fonction qui lève l'exception et vérifie que le graphe
va au bout.

---

## 7. Les choix à discuter (6 min)

**Montrer** : `docs/POINT_MENTOR.md`. Ne pas tout parcourir : 22 points, en choisir cinq et laisser le
mentor piocher dans les autres.

| Point | Question posée au mentor |
|---|---|
| 1. LLM Groq gratuit, règle « le LLM ne recopie pas la FEN » | Un provider cloud gratuit suffit-il pour la démo ? |
| 19. Fidélité du LLM : faits structurés, température 0,3 | Faut-il vérifier a posteriori que les coups cités sont dans la liste ? |
| 21. RAG : FEN puis ECO avant le vectoriel, garde-fou de volume ECO | Est-ce encore le RAG attendu par l'énoncé, ou garder le vectoriel en premier pour la démo ? |
| 22. YouTube en httpx, filtre simple, nœud en parallèle | Vidéos en français en priorité, quitte à en trouver moins ? |
| 6 et 13. Conteneur root, clés en clair dans `.env` | Jusqu'où aller en sécurité pour un POC ? |

Pour le point 21, avoir sous la main le résultat mesuré : sans le garde-fou, la Scandinave sortait pour la
Ruy Lopez à 0,81 contre 0,82 pour le bon article.

---

## 8. La suite (2 min)

**Montrer** : `docs/TACHES.md`, étapes 5 à 8.

**Dire** : il reste le front Angular (service HTTP, panneau de recommandations, passages avec liens,
vidéos en iframe, trace des décisions), le packaging depuis une installation vierge, la note de
faisabilité du système d'analyse vidéo, et l'auto-évaluation. Le backend est stable : l'étape 5 ne touche
que l'affichage.

---

## Questions probables

| Question | Réponse courte |
|---|---|
| Pourquoi le LLM ne choisit-il pas lui-même les outils ? | Testé : certains modèles déformaient la FEN passée en argument. L'orchestration par le code est déterministe, testable et moins coûteuse en appels. Le LLM apporte ce qu'il sait faire : rédiger. |
| Qu'est-ce qui empêche le LLM d'inventer un coup ? | Le prompt système l'interdit, le prompt utilisateur ne contient que des coups vérifiés, température 0,3. Ce n'est pas une garantie absolue : la vérification a posteriori est au point 19. |
| Pourquoi trois paliers dans le RAG ? | 15 passages courts sur le même sujet, modèle léger : les scores entre ouvertures sont serrés (0,80 à 0,83). La FEN et l'ECO sont des clés exactes, plus fiables qu'une similarité. |
| Pourquoi `multilingual-e5-small` et pas Qwen3 ? | Mesuré dans `docs/BENCHMARK_EMBEDDINGS.md` : Qwen3-0.6B = 2,7 Go et 3 à 9 s par phrase sur cette machine, e5-small = 1 Go et 80 ms. Qwen3 reste sélectionnable par variable d'environnement. |
| Pourquoi LangGraph pour un graphe aussi simple ? | État typé, arêtes conditionnelles, fan-out natif, diagramme généré, et c'est la stack imposée. Le graphe se lit en un écran. |
| Que se passe-t-il si Lichess tombe ? | Erreur consignée, position traitée comme hors théorie, Stockfish prend le relais, réponse 200. |
| Pourquoi un cache Mongo et pas Redis ? | Mongo est déjà là ; l'index TTL fait l'expiration côté serveur. Un cache est un confort : Mongo absent, on continue. |
| Comment la FEN passe-t-elle dans l'URL ? | Paramètre `{fen:path}` pour accepter les `/`, espaces en `_` ou `%20` (`app/api/v1/fen.py`). |
| Les vidéos influencent-elles l'explication ? | Non : elles ne vont pas dans le prompt. Le LLM n'a rien de vérifiable à en dire ; le front les affiche. |
| Combien coûte une analyse ? | Zéro : Groq gratuit, Lichess gratuit avec jeton, YouTube 101 unités sur 10 000 par jour, le reste tourne en local. |
| Pourquoi des pages HTML enregistrées à la main ? | `robots.txt` de ficgs.com interdit les robots. Le script lit les fichiers locaux ; la démarche est dans `docs/INGESTION.md`. |

---

## Si quelque chose casse pendant la séance

- **Groq ne répond pas** (quota, réseau) : la réponse arrive quand même avec `explication_source: "modele"`.
  Le dire : c'est la dégradation prévue, et montrer `fallback_explanation`.
- **Lichess 429** : attendre 60 s ; entre-temps les positions déjà vues sont en cache (Italienne, 1. e4).
- **Milvus pas encore sain** après le redémarrage : montrer les données dans Mongo Express en attendant.
- **Un conteneur est tombé** : `docker compose up -d` relance ce qui manque sans toucher aux données.
- **PyCharm perdu dans les onglets** : `Ctrl+Maj+Alt+N`, taper le nom de la fonction du tableau de la section 3.
- **Plus de temps** : sauter les sections 4 et 6, garder 3, 5 et 7.
