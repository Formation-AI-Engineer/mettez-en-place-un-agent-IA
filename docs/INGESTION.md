# Ingestion Wikichess → Milvus (étape 3)

## Pourquoi des pages enregistrées à la main

Wikichess est hébergé sur ficgs.com, dont le `robots.txt` interdit tout accès automatisé (`Disallow: /`).
Pour respecter cette règle tout en suivant l'énoncé (5 à 10 articles), les pages sont **enregistrées
depuis le navigateur** dans `data/raw/wikichess/` (dossier ignoré par Git), puis lues en local par le script
d'ingestion. Aucun robot ne touche au site.

## Structure d'un article Wikichess

Une page `https://ficgs.com/wikichess_N.html` = une **position** de l'arbre des ouvertures :

- un texte explicatif en anglais (souvent repris de Wikipédia) ;
- les contributeurs, le code ECO et le nom de l'ouverture : `[ECO "B00"] [Opening "King's pawn Opening"]` ;
- la liste des coups suivants, chacun avec un lien vers l'article de la position résultante et les
  statistiques des parties FICGS (nombre de parties, % 1-0, nulles, 0-1).

On navigue dans l'arbre en cliquant sur les coups. L'identifiant `N` est un numéro, pas un nom.

## Pages à enregistrer

Dans le navigateur : ouvrir l'URL, puis **Ctrl+S** → « Page web, HTML uniquement » → enregistrer dans
`data/raw/wikichess/` en gardant le nom proposé (`wikichess_N.html`).

| # | Ouverture | Coups | URL ou navigation |
|---|---|---|---|
| 1 | King's Pawn Game | 1. e4 | https://ficgs.com/wikichess_1.html |
| 2 | Défense sicilienne | 1. e4 c5 | https://ficgs.com/wikichess_3.html |
| 3 | Open Game (1. e4 e5) | 1. e4 e5 | https://ficgs.com/wikichess_5.html |
| 4 | Défense française | 1. e4 e6 | https://ficgs.com/wikichess_21.html |
| 5 | Caro-Kann | 1. e4 c6 | https://ficgs.com/wikichess_22.html |
| 6 | Scandinave | 1. e4 d5 | https://ficgs.com/wikichess_502.html |
| 7 | Queen's Pawn Game | 1. d4 | https://ficgs.com/wikichess_2.html |
| 8 | Partie italienne | 1. e4 e5 2. Nf3 Nc6 3. Bc4 | depuis la page 3 : cliquer **Nf3**, puis **Nc6**, puis **Bc4** |
| 9 | Partie espagnole (Ruy Lopez) | 1. e4 e5 2. Nf3 Nc6 3. Bb5 | même chemin, puis **Bb5** au lieu de Bc4 |
| 10 | Gambit dame | 1. d4 d5 2. c4 | depuis la page 7 : cliquer **d5**, puis **c4** |

Optionnel : enregistrer aussi les positions intermédiaires (2. Nf3, 2...Nc6) : chaque page en plus enrichit
l'index. Le script accepte n'importe quel nombre de fichiers `wikichess_*.html`.

## Lancer l'ingestion

```bash
docker compose exec backend python scripts/ingest_wikichess.py            # lit data/raw/wikichess/*.html
docker compose exec backend python scripts/ingest_wikichess.py --reset    # vide la collection avant
```

Le script : analyse chaque page (`services/wikichess.py`), stocke l'article brut dans MongoDB
(collection `wikichess_articles`), découpe le texte en chunks de ~200 mots (`services/chunking.py`),
calcule les embeddings (`services/embeddings.py`) et insère les vecteurs dans Milvus
(collection `MILVUS_COLLECTION`).
