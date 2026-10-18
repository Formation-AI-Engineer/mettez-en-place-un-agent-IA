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
