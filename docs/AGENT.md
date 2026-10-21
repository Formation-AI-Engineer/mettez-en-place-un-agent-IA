# Agent LangGraph – architecture

Orchestration **déterministe** : le code décide quels outils appeler (Lichess, Milvus, Stockfish), le LLM
n'intervient qu'à la fin pour rédiger l'explication à partir de faits structurés. Le LLM ne recopie jamais la FEN et ne
choisit jamais un outil (voir `POINT_MENTOR.md`, point 1).

## Graphe

```mermaid
graph TD;
    __start__([START]):::first
    analyse_position(analyse_position<br/>valide la FEN, trait, n° de coup)
    coups_theoriques(coups_theoriques<br/>Lichess masters + cache Mongo)
    contexte_rag(contexte_rag<br/>Wikichess dans Milvus : FEN, ECO, vecteur)
    evaluation_stockfish(evaluation_stockfish<br/>score, meilleur coup, variante)
    videos(videos<br/>YouTube Data API + cache Mongo)
    redaction(redaction<br/>LLM, texte de secours si panne)
    __end__([END]):::last
    __start__ --> analyse_position;
    analyse_position -. partie terminée .-> redaction;
    analyse_position -. sinon .-> coups_theoriques;
    coups_theoriques -. en théorie .-> contexte_rag;
    coups_theoriques -. hors théorie .-> evaluation_stockfish;
    coups_theoriques -. toujours, en parallèle .-> videos;
    contexte_rag --> redaction;
    evaluation_stockfish --> redaction;
    videos --> redaction;
    redaction --> __end__;
    classDef default fill:#f2f0ff,line-height:1.2
    classDef first fill-opacity:0
    classDef last fill:#bfb6fc
```

Diagramme généré par `get_graph().get_graph().draw_mermaid()` (les libellés des arêtes ont été ajoutés).

`apres_theorie` renvoie une **liste** de deux nœuds : `contexte_rag` (ou `evaluation_stockfish`) et `videos`.
LangGraph les exécute dans le même pas, en parallèle (fan-out), et `redaction`, qui reçoit une arête de
chacun, ne démarre qu'une fois les deux terminés (fan-in). Les listes `erreurs` et `decisions` ont un
reducer `operator.add`, donc les deux nœuds peuvent y écrire sans s'écraser ; l'ordre de leurs décisions
dans la trace suit l'ordre des nœuds dans le graphe, pas leur temps d'exécution.

## État (`app/agent/state.py`)

| Champ | Rempli par | Contenu |
|---|---|---|
| `fen` | entrée | position, normalisée par python-chess |
| `trait`, `numero_coup`, `partie_terminee` | `analyse_position` | |
| `ouverture`, `coups_theoriques`, `en_theorie` | `coups_theoriques` | nom/ECO, coups ≥ `LICHESS_MIN_GAMES` parties |
| `evaluation` | `evaluation_stockfish` | `score_cp`, `mate_in`, `best_move`, `pv` |
| `contexte`, `contexte_mode` | `contexte_rag` | passages Wikichess (texte, ouverture, ECO, ligne, URL, score) ; palier : `fen`, `eco`, `vectoriel`, `aucun` |
| `videos` | `videos` | vidéos YouTube pour l'ouverture nommée par Lichess (titre, chaîne, durée, vues, miniature, `url`, `embed_url`) ; `[]` sans nom d'ouverture |
| `explication`, `explication_source` | `redaction` | texte ; `llm` ou `modele` (secours) |
| `erreurs` | tous | liste cumulative (reducer `operator.add`) |

## Dégradation

Aucune panne externe n'interrompt le graphe :

| Panne | Comportement |
|---|---|
| FEN invalide | `InvalidFenError` → l'API répond 422 (seule erreur bloquante) |
| Lichess (401, 429, timeout) | `en_theorie = False`, erreur consignée, bascule sur Stockfish |
| Stockfish absent | `evaluation = None`, erreur consignée, rédaction avec ce qu'on a |
| Milvus ou modèle d'embedding absent | `contexte = []`, erreur `rag: ...` consignée, rédaction sans extrait |
| YouTube (clé, quota, réseau) | `videos = []`, erreur `youtube: ...` consignée, l'explication ne dépend pas des vidéos |
| LLM (quota, clé, réseau) | texte de secours construit par `fallback_explanation`, `explication_source = "modele"` |

## Nœud `contexte_rag` : trois paliers

Le nœud ne tourne que si la position est **en théorie** (Lichess a nommé l'ouverture) : hors théorie, il n'y a
pas d'article à chercher et Stockfish prend le relais. Il cherche dans Milvus (`services/retrieval.py`) :

| Palier | Comment | Quand ça marche |
|---|---|---|
| `fen` | l'article décrit exactement la position (comparaison des 4 premiers champs de la FEN) | la position est une des pages ingérées (ex. Italienne après 3. Bc4) |
| `eco` | articles portant le code ECO fourni par Lichess | même famille : Giuoco Piano (C50) → article de l'Italienne (C50) |
| `vectoriel` | similarité entre le nom anglais de l'ouverture (Lichess) et les passages, score ≥ `RAG_MIN_SCORE` **et** même volume ECO (même lettre) | Ruy Lopez: Morphy Defense (C70) → article Ruy Lopez (C60) |
| `aucun` | rien d'assez proche | Indian Defense (A45) : aucune page sur 1. d4 Nf6 |

Pourquoi FEN et ECO avant le vecteur : avec 15 passages courts tous sur le même sujet et un modèle
d'embedding léger, les scores entre ouvertures différentes sont serrés (0,80 à 0,83) ; l'article de la
Scandinave remontait pour la Ruy Lopez ou l'Indienne. Le filtre par volume ECO élimine ces faux amis.
Au plus `RAG_MAX_PASSAGES` passages (défaut 2), un seul chunk par article.

## Nœud `videos` : YouTube en parallèle

Le nœud cherche des vidéos pour le **nom d'ouverture renvoyé par Lichess** (`services/youtube.py`), et
uniquement s'il y en a un : Lichess peut nommer l'ouverture même quand plus aucun coup n'atteint le seuil
(position en sortie de théorie), les vidéos restent alors utiles. Sans nom, aucun appel.

- Requête « <nom> chess opening », `search.list` (10 candidates) puis `videos.list` (durée, vues).
- Filtre qualité : 3 à 60 minutes (ni Shorts ni cours de plusieurs heures), 1 000 vues minimum,
  `YOUTUBE_MAX_RESULTS` vidéos (défaut 3), ordre de pertinence YouTube conservé.
- Cache MongoDB `youtube_cache` par requête (24 h) : le quota gratuit est de 10 000 unités par jour et une
  recherche en coûte 101. Les candidates brutes sont en cache, le filtre s'applique à la lecture.
- Les vidéos ne sont **pas** transmises au LLM : elles n'apportent rien à l'explication et le prompt reste
  limité aux faits vérifiables. Le front les affichera (`embed_url` pour une iframe).

## Prompt (`app/agent/prompts.py`)

- **Système** : entraîneur bienveillant, français, 4 à 6 phrases, « ne cite jamais un coup qui n'est pas dans la liste ».
- **Utilisateur** : FEN, trait, ouverture, coups théoriques avec statistiques (5 max), extraits Wikichess
  (en anglais, avec le nom de l'ouverture et la ligne de coups, à expliquer en français sans recopier),
  évaluation Stockfish traduite en langage courant (« avantage aux Blancs de 0,4 pion », « mat en 2 »),
  consigne finale. Le vocabulaire français des pièces est rappelé (fou, pas « évêque »).

## Exécution

```python
from app.agent.graph import run_agent
state = run_agent("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")
state["explication"]
```

Les nœuds sont synchrones (Stockfish = sous-processus, pymongo, httpx.Client) ; depuis une route FastAPI
`def`, l'exécution se fait dans le threadpool.
