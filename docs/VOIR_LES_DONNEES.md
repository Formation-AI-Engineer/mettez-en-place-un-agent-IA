# Voir les données (MongoDB, Milvus)

Deux façons : les interfaces web (profil `tools` du compose) ou la ligne de commande dans les conteneurs.
Depuis l'hôte (WSL ou Windows), les services s'appellent `localhost` ; les noms `mongo` et `milvus`
n'existent que dans le réseau Docker.

## Interfaces web (optionnelles)

```bash
docker compose --profile tools up -d       # démarre Attu et Mongo Express en plus de la pile
docker compose --profile tools down        # les arrête avec le reste
```

| Outil | URL | Pour quoi |
|---|---|---|
| Attu (Milvus) | http://localhost:8010 | collections, schéma, lignes, recherche vectorielle à la main |
| Mongo Express | http://localhost:8011 | bases, collections, documents JSON, requêtes |

Attu : menu **Collections** → `wikichess_openings` → onglet **Data** pour parcourir les chunks
(`article_id`, `opening`, `eco`, `line`, `fen`, `text`), onglet **Schema** pour les champs et l'index.
L'onglet **Vector Search** permet une recherche, mais il faut lui donner un vecteur : passer plutôt par
l'API `/api/v1/vector-search` qui vectorise la question.

Mongo Express : base `chess_agent` → `wikichess_articles` (articles bruts), `lichess_cache` (réponses
Lichess mises en cache, expirées automatiquement par l'index TTL).

Ces deux conteneurs ne sont pas sécurisés (pas de mot de passe) : usage local uniquement.

## En ligne de commande

### MongoDB (`mongosh` est inclus dans l'image)

```bash
docker compose exec mongo mongosh "mongodb://chess:chess@localhost:27017/chess_agent?authSource=admin"
```

Puis, dans le shell :

```javascript
show collections
db.wikichess_articles.countDocuments()
db.wikichess_articles.find({}, {opening: 1, eco: 1, line: 1})          // vue d'ensemble
db.wikichess_articles.findOne({_id: 45})                               // l'article de l'Italienne
db.wikichess_articles.findOne({fen: /^r1bqkbnr\/pppp1ppp\/2n5/})       // par début de FEN
db.lichess_cache.find({}, {_id: 1, created_at: 1})
```

Le mot de passe est celui de `.env` (`MONGO_INITDB_ROOT_USERNAME` / `MONGO_INITDB_ROOT_PASSWORD`).
En une ligne, sans ouvrir le shell : ajouter `--eval 'db.wikichess_articles.countDocuments()'`.

### Milvus (via Python dans le conteneur backend)

```bash
docker compose exec backend python
```

```python
from pymilvus import MilvusClient
c = MilvusClient("http://milvus:19530")
c.list_collections()
c.describe_collection("wikichess_openings")                    # schéma et index
c.query("wikichess_openings", filter="id >= 0", output_fields=["count(*)"])
c.query("wikichess_openings", filter='eco == "C50"', output_fields=["article_id", "line", "text"])
c.query("wikichess_openings", filter='opening_lc like "%sicilian%"', output_fields=["article_id", "opening"])
```

Ou directement avec nos services, qui ajoutent la vectorisation de la question :

```python
from app.services.embeddings import get_embedder
from app.services.vector_store import get_vector_store
hits = get_vector_store().search(get_embedder().embed_queries(["Italian Game"])[0], limit=3)
for h in hits: print(h.score, h.article_id, h.opening, h.line)
```

### Depuis PyCharm ou un client Windows

Les ports sont publiés sur l'hôte : MongoDB sur `localhost:27017` (utilisateur `chess`, base
d'authentification `admin`), Milvus sur `localhost:19530`. MongoDB Compass ou l'onglet *Database* de
PyCharm Professional s'y connectent avec ces paramètres.
