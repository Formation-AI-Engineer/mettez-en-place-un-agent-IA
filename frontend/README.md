# Frontend – Angular 21

Interface du Chess Opening Agent : échiquier interactif (`ngx-chess-board`) et panneau de recommandations.

```bash
npm install --legacy-peer-deps
npm start            # compile la librairie échiquier puis lance ng serve sur http://localhost:4200
npm run build        # build de production dans dist/frontend/browser
```

En développement, `proxy.conf.json` redirige `/api` vers le backend FastAPI (`http://localhost:8000`).
En Docker, c'est nginx qui joue ce rôle (voir `nginx.conf`).

La librairie `ngx-chess-board` est embarquée dans `projects/ngx-chess-board` (voir le README racine).

## Structure (guide de style Angular 20+ : pas de suffixe `Component` / `Service`)

```
src/app/
  app.ts                      # coquille : barre d'outils, grille (entraîneur, échiquier, coups, Wikichess, vidéos, trace)
  app.config.ts               # HttpClient, locale fr-FR
  core/
    models/analysis.ts        # contrat de l'API (AnalyzeResponse…), mêmes noms de champs que le JSON
    services/chess-agent.ts   # client HTTP, une méthode par route
    services/analysis-store.ts# état de l'analyse en signaux, anti-rebond + switchMap
    demo-positions.ts         # positions de démo, données par leur suite de coups (PGN)
  features/
    board/chess-board/        # enveloppe de ngx-chess-board : playMove(uci), loadPgn, reset, undo, reverse ; mémorise l'orientation
    analysis/                 # composants de présentation : coach-card (explication), theoretical-moves,
                              # evaluation-card, context-passages, video-list, decisions-trace
  shared/pipes/duration.ts
```

Flux : un coup (souris, bouton « jouer », position de démo) → `ChessBoard` émet `fenChange` → `App` appelle
`AnalysisStore.analyze(fen)` → après 500 ms sans nouveau coup, `POST /api/v1/agent/analyze` → les signaux
`status`, `result`, `error` alimentent les cartes de la grille.

```bash
npx ng test --watch=false   # tests unitaires (vitest)
npx prettier --write "src/**/*.{ts,html,scss}"
```
