# Agent LangGraph – architecture

Orchestration **déterministe** : le code décide quels outils appeler (Lichess, Stockfish), le LLM n'intervient
qu'à la fin pour rédiger l'explication à partir de faits structurés. Le LLM ne recopie jamais la FEN et ne
choisit jamais un outil (voir `POINT_MENTOR.md`, point 1).

## Graphe

```mermaid
graph TD;
    __start__([START]):::first
    analyse_position(analyse_position<br/>valide la FEN, trait, n° de coup)
    coups_theoriques(coups_theoriques<br/>Lichess masters + cache Mongo)
    evaluation_stockfish(evaluation_stockfish<br/>score, meilleur coup, variante)
    redaction(redaction<br/>LLM, texte de secours si panne)
    __end__([END]):::last
    __start__ --> analyse_position;
    analyse_position -. partie terminée .-> redaction;
    analyse_position -. sinon .-> coups_theoriques;
    coups_theoriques -. en théorie .-> redaction;
    coups_theoriques -. hors théorie .-> evaluation_stockfish;
    evaluation_stockfish --> redaction;
    redaction --> __end__;
    classDef default fill:#f2f0ff,line-height:1.2
    classDef first fill-opacity:0
    classDef last fill:#bfb6fc
```

Diagramme généré par `get_graph().get_graph().draw_mermaid()` (les libellés des arêtes ont été ajoutés).

## État (`app/agent/state.py`)

| Champ | Rempli par | Contenu |
|---|---|---|
| `fen` | entrée | position, normalisée par python-chess |
| `trait`, `numero_coup`, `partie_terminee` | `analyse_position` | |
| `ouverture`, `coups_theoriques`, `en_theorie` | `coups_theoriques` | nom/ECO, coups ≥ `LICHESS_MIN_GAMES` parties |
| `evaluation` | `evaluation_stockfish` | `score_cp`, `mate_in`, `best_move`, `pv` |
| `contexte`, `videos` | étapes 3 et 4 | |
| `explication`, `explication_source` | `redaction` | texte ; `llm` ou `modele` (secours) |
| `erreurs` | tous | liste cumulative (reducer `operator.add`) |

## Dégradation

Aucune panne externe n'interrompt le graphe :

| Panne | Comportement |
|---|---|
| FEN invalide | `InvalidFenError` → l'API répond 422 (seule erreur bloquante) |
| Lichess (401, 429, timeout) | `en_theorie = False`, erreur consignée, bascule sur Stockfish |
| Stockfish absent | `evaluation = None`, erreur consignée, rédaction avec ce qu'on a |
| LLM (quota, clé, réseau) | texte de secours construit par `fallback_explanation`, `explication_source = "modele"` |

## Prompt (`app/agent/prompts.py`)

- **Système** : entraîneur bienveillant, français, 4 à 6 phrases, « ne cite jamais un coup qui n'est pas dans la liste ».
- **Utilisateur** : FEN, trait, ouverture, coups théoriques avec statistiques (5 max), évaluation Stockfish
  traduite en langage courant (« avantage aux Blancs de 0,4 pion », « mat en 2 »), consigne finale.

## Exécution

```python
from app.agent.graph import run_agent
state = run_agent("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")
state["explication"]
```

Les nœuds sont synchrones (Stockfish = sous-processus, pymongo, httpx.Client) ; depuis une route FastAPI
`def`, l'exécution se fait dans le threadpool.
