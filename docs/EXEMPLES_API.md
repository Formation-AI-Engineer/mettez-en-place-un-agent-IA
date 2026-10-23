# Exemples pour tester l'API

Trois façons de tester : **Swagger** (le plus simple), **curl** (terminal), ou le fichier
`backend/requests.http` (client HTTP intégré de PyCharm : ouvrir le fichier, cliquer sur ▶ à côté d'une requête).

Base : `http://localhost:8000` (API directe) ou `http://localhost:4200` (via nginx, même chemins).

## Swagger

Ouvrir http://localhost:8000/docs, déplier une route, cliquer **Try it out**, coller une FEN, **Execute**.
Dans Swagger, la FEN se colle telle quelle, avec ses espaces : l'encodage est fait pour toi.

## Positions de test

| # | Position | FEN | Ce qu'on attend |
|---|---|---|---|
| 1 | Départ | `rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1` | en théorie, e4 puis d4 en tête, pas de nom d'ouverture |
| 2 | Après 1. e4 | `rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1` | King's Pawn Game (B00), c5 / e5 / e6 |
| 3 | Sicilienne 1. e4 c5 | `rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2` | Sicilian Defense (B20), Nf3 très majoritaire |
| 4 | Italienne 1. e4 e5 2. Nf3 Nc6 3. Bc4 | `r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3` | Italian Game (C50), Bc5 et Nf6 |
| 5 | Hors théorie 1. h4 a5 2. h5 | `rnbqkbnr/1ppppppp/8/p6P/8/8/PPPPPPP1/RNBQKBNR b KQkq - 0 2` | `in_theory: false`, l'agent passe par Stockfish (≈ +0,4 pour les Noirs, e5) |
| 6 | Mat en 1 | `6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1` | `mate_in: 1`, `best_move: "Ra8#"` |
| 7 | Mat du berger (partie finie) | `r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4` | `game_over: true`, `mate_in: 0`, aucun coup |
| 8 | FEN invalide | `pas/une/fen` | **422** « FEN invalide » |
| 9 | Position illégale (deux fous blancs de trop) | `r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK1NR b KQkq - 3 3` | **422** « position illégale » |
| 10 | Gambit dame 1. d4 d5 2. c4 | `rnbqkbnr/ppp1pppp/8/3p4/2PP4/8/PP2PPPP/RNBQKBNR b KQkq c3 0 2` | Queen's Gambit (D06), c6 / e6 / dxc4 ; agent : `contexte_mode: "fen"` (article Wikichess 16 par position exacte) |
| 11 | Petrov 1. e4 e5 2. Nf3 Nf6 | `rnbqkb1r/pppp1ppp/5n2/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3` | Petrov's Defense (C42), Nxe5 ; agent : `contexte_mode: "vectoriel"` (aucun article sur cette position, recherche par similarité) |
| 12 | Piège : gambit Blackburne-Kostić 1. e4 e5 2. Nf3 Nc6 3. Bc4 Nd4 | `r1bqkbnr/pppp1ppp/8/4p3/2BnP3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4` | ouverture nommée par Lichess mais `in_theory: false` (moins de 10 parties de maîtres par coup) : Stockfish ≈ +1,2 pour les Blancs, 3 vidéos quand même |

Pour visualiser une FEN : https://lichess.org/editor puis coller la FEN dans le champ en bas.

## Dans l'URL : espaces → `_` (ou `%20`)

Une FEN contient des espaces. Dans l'URL, remplace-les par des `_` (plus simple) ou par `%20` :

```
/api/v1/moves/rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR_b_KQkq_e3_0_1
```

## curl

```bash
# Santé
curl -s localhost:8000/api/v1/healthcheck

# Coups théoriques après 1. e4 (position 2)
curl -s localhost:8000/api/v1/moves/rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR_b_KQkq_e3_0_1

# Hors théorie (position 5) : in_theory false, liste vide
curl -s localhost:8000/api/v1/moves/rnbqkbnr/1ppppppp/8/p6P/8/8/PPPPPPP1/RNBQKBNR_b_KQkq_-_0_2

# Évaluation Stockfish, profondeur 12 (position 2)
curl -s "localhost:8000/api/v1/evaluate/rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR_b_KQkq_e3_0_1?depth=12"

# Mat en 1 (position 6)
curl -s localhost:8000/api/v1/evaluate/6k1/5ppp/8/8/8/8/5PPP/R5K1_w_-_-_0_1

# Agent complet (position 4, Italienne : chemin "en théorie")
curl -s -X POST localhost:8000/api/v1/agent/analyze \
  -H "Content-Type: application/json" \
  -d '{"fen": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3"}'

# Agent complet (position 5 : chemin "hors théorie" → Stockfish)
curl -s -X POST localhost:8000/api/v1/agent/analyze \
  -H "Content-Type: application/json" \
  -d '{"fen": "rnbqkbnr/1ppppppp/8/p6P/8/8/PPPPPPP1/RNBQKBNR b KQkq - 0 2"}'

# Erreur 422
curl -s -i localhost:8000/api/v1/moves/pas/une/fen | head -1
```

Astuce : ajouter `| python3 -m json.tool` pour une sortie indentée.

## Exemple de réponse de l'agent (position 4)

Depuis l'étape 3, la réponse contient aussi `contexte` (passages Wikichess transmis au LLM : article, ouverture,
ECO, ligne, URL source, texte, score) et `contexte_mode` (`fen`, `eco`, `vectoriel` ou `aucun`), et une
décision `contexte_rag : ...` de plus dans `decisions`. Hors théorie, ces champs sont vides : pas de RAG.

```json
{
  "fen": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
  "trait": "black",
  "numero_coup": 3,
  "partie_terminee": false,
  "ouverture": {"eco": "C50", "name": "Italian Game"},
  "coups_theoriques": [{"san": "Bc5", "uci": "f8c5", "games": 25481, "white_rate": 0.3, ...}, ...],
  "en_theorie": true,
  "evaluation": null,
  "explication": "Dans cette position de la Partie Italienne, tu dois décider de ton troisième coup... Le coup le plus fréquent est Bc5, joué dans 25 481 parties...",
  "explication_source": "llm",
  "erreurs": []
}
```

Champs utiles pour comprendre ce qui s'est passé :
- `en_theorie` : chemin Lichess (`true`) ou Stockfish (`false`, alors `evaluation` est rempli) ;
- `explication_source` : `llm` ou `modele` (texte de secours si le LLM n'a pas répondu) ;
- `erreurs` : pannes rencontrées (`lichess: …`, `stockfish: …`, `llm: …`).

## Recherche vectorielle (Wikichess dans Milvus)

Nécessite d'avoir ingéré les pages (`docs/INGESTION.md`). Les textes sont en anglais : une question en
anglais, ou le nom anglais de l'ouverture, donne de meilleurs résultats qu'une question en français.

```bash
# Passages les plus proches d'une question (score = similarité cosinus, 1 = identique)
curl -s "localhost:8000/api/v1/vector-search?q=Italian%20Game&limit=3"

# Filtre sur le nom d'ouverture (sous-chaîne, insensible à la casse) : ici les trois Siciliennes
curl -s "localhost:8000/api/v1/vector-search?q=plan%20des%20Noirs&opening=sicilian"

# Question trop courte (moins de 2 caractères) ou limit hors de 1..20 → 422
curl -s -o /dev/null -w "%{http_code}\n" "localhost:8000/api/v1/vector-search?q=a"
```

Chaque résultat contient le texte du chunk (précédé de son en-tête « ouverture (ECO) after coups »),
l'ouverture, le code ECO, la ligne complète, la FEN de la position, l'article et l'URL source ficgs.com.
Exemple de réponse (abrégée) :

```json
{
  "query": "Italian Game",
  "opening": null,
  "count": 3,
  "results": [
    {
      "score": 0.8277,
      "text": "King's pawn game (ECO C50) after 1. e4 e5 2. Nf3 Nc6 3. Bc4.\nThe Italian Game is a chess opening...",
      "opening": "King's pawn game",
      "eco": "C50",
      "line": "1. e4 e5 2. Nf3 Nc6 3. Bc4",
      "fen": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
      "article_id": 45,
      "chunk_index": 0,
      "source_url": "https://ficgs.com/wikichess_45.html"
    }
  ]
}
```

## Vidéos YouTube

Nécessite `YOUTUBE_API_KEY`. Le nom d'ouverture est celui renvoyé par Lichess (champ `opening.name` de
`/moves`), la requête envoyée à YouTube est « <nom> chess opening ».

```bash
curl -s "localhost:8000/api/v1/videos/Italian%20Game"
curl -s "localhost:8000/api/v1/videos/Italian%20Game%3A%20Giuoco%20Piano"
```

Exemple de réponse (abrégée) : 3 vidéos au plus, de 3 à 60 minutes, 1 000 vues minimum, dans l'ordre de
pertinence de YouTube. `embed_url` sert à l'iframe du front, `from_cache` indique une réponse servie par
MongoDB (cache 24 h : le quota gratuit est de 10 000 unités par jour, une recherche en coûte 101).

```json
{
  "opening": "Italian Game",
  "query": "Italian Game chess opening",
  "count": 3,
  "from_cache": false,
  "videos": [
    {
      "video_id": "qUews8fEGkc",
      "title": "Italian Game Chess Opening Explained in 20 Minutes [Crash Course]",
      "channel": "Remote Chess Academy",
      "url": "https://www.youtube.com/watch?v=qUews8fEGkc",
      "embed_url": "https://www.youtube.com/embed/qUews8fEGkc",
      "thumbnail": "https://i.ytimg.com/vi/qUews8fEGkc/mqdefault.jpg",
      "duration_seconds": 1380,
      "views": 1106038,
      "published_at": "2023-05-12T14:00:11Z"
    }
  ]
}
```

Dans la réponse de `/agent/analyze`, le même tableau apparaît sous `videos`, et la décision
`videos : 3 vidéo(s) pour « Italian Game » (source : cache)` dans `decisions`. Sans nom d'ouverture
(position inconnue de Lichess), le nœud ne fait aucun appel.

## Simuler des pannes

```bash
docker compose stop mongo        # le cache disparaît, l'API continue (avertissement dans les logs)
docker compose start mongo

docker compose stop milvus       # /vector-search → 503 "Milvus indisponible"
docker compose start milvus      # (le conteneur met ~1 min à redevenir sain)

# Clé YouTube vide ou invalide : YOUTUBE_API_KEY= dans .env, puis `docker compose up -d backend`
#   /videos → 503 "YouTube indisponible : clé YouTube absente", /agent/analyze → 200 avec erreurs ["youtube: ..."]

# Jeton Lichess invalide : mettre LICHESS_API_TOKEN=xxx dans .env, puis
docker compose up -d backend     # /moves → 503, /agent/analyze → 200 avec erreurs ["lichess: ..."] et Stockfish
```
