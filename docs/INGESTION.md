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

Dans le navigateur : ouvrir l'URL, puis **Ctrl+S** → enregistrer dans `data/raw/wikichess/`. Les deux
modes du navigateur conviennent (« HTML uniquement » ou « Page complète » : le dossier `..._files` est
inutile, on peut le supprimer). Le nom du fichier n'a pas d'importance : le script lit l'identifiant
dans le `<title>` de la page (« FICGS - Wikichess - Article N »), et accepte l'UTF-8 que le navigateur
produit en réenregistrant une page servie en ISO-8859-1.

Attention : les numéros d'articles (`wikichess_N`) ne suivent aucune logique. Pour les positions
accessibles seulement par navigation, partir de l'**URL indiquée** puis cliquer sur les coups listés en
haut de la page (ligne « Moves : »).

| Ouverture | Coups | Article | Comment y aller | État |
|---|---|---|---|---|
| King's Pawn Game | 1. e4 | 1 | https://ficgs.com/wikichess_1.html | ✅ ingéré |
| Queen's Pawn Game | 1. d4 | 2 | https://ficgs.com/wikichess_2.html | ✅ ingéré |
| Open Game | 1. e4 e5 | 5 | https://ficgs.com/wikichess_5.html | ✅ ingéré |
| Défense française | 1. e4 e6 | 21 | https://ficgs.com/wikichess_21.html | ✅ ingéré |
| Sicilienne fermée | 1. e4 c5 2. Nc3 | 7 | https://ficgs.com/wikichess_7.html | ✅ ingéré (bonus) |
| Sicilienne Rossolimo | 1. e4 c5 2. Nf3 Nc6 3. Bb5 | 512 | https://ficgs.com/wikichess_512.html | ✅ ingéré (bonus) |
| Défense sicilienne | 1. e4 c5 | 3 | https://ficgs.com/wikichess_3.html | ⬜ à enregistrer |
| Caro-Kann | 1. e4 c6 | 22 | https://ficgs.com/wikichess_22.html | ⬜ à enregistrer |
| Scandinave | 1. e4 d5 | 502 | https://ficgs.com/wikichess_502.html | ⬜ à enregistrer |
| 1. d4 d5 | 1. d4 d5 | 15 | https://ficgs.com/wikichess_15.html | ⬜ à enregistrer |
| Gambit dame | 1. d4 d5 2. c4 | ? | ouvrir l'article 15 ci-dessus, cliquer **c4** dans « Moves : » | ⬜ à enregistrer |
| 2. Nf3 | 1. e4 e5 2. Nf3 | 8 | https://ficgs.com/wikichess_8.html | ⬜ à enregistrer |
| 2...Nc6 | 1. e4 e5 2. Nf3 Nc6 | ? | ouvrir l'article 8, cliquer **Nc6** | ⬜ à enregistrer |
| Partie italienne | 1. e4 e5 2. Nf3 Nc6 3. Bc4 | ? | depuis la page 2...Nc6, cliquer **Bc4** | ⬜ à enregistrer |
| Partie espagnole (Ruy Lopez) | 1. e4 e5 2. Nf3 Nc6 3. Bb5 | ? | depuis la page 2...Nc6, cliquer **Bb5** | ⬜ à enregistrer |

Les articles 7 et 512 ont été enregistrés par erreur (confusion entre numéro de ligne du tableau et
numéro d'article) mais sont de vrais articles Wikichess sur la Sicilienne : ils restent dans l'index.
Les identifiants 15 et 8 viennent des liens « Moves : » des articles 2 et 5 déjà enregistrés.

Chaque page en plus enrichit l'index : le script accepte n'importe quel nombre de fichiers `.html`.
Les textes Wikichess sont courts (40 à 180 mots par article) : avec 6 pages, l'index contient 6 chunks.

## Lancer l'ingestion

```bash
docker compose exec backend python scripts/ingest_wikichess.py            # lit data/raw/wikichess/*.html
docker compose exec backend python scripts/ingest_wikichess.py --reset    # vide la collection avant
```

Relancer le script après avoir ajouté des pages : un article déjà présent est remplacé, pas dupliqué.
Résultat de la première ingestion réelle (6 pages) : 6 articles dans MongoDB, 6 chunks dans Milvus,
modèle chargé en 11 s, puis 5 à 12 s d'embedding par page (machine chargée par la pile Docker).

Le script : analyse chaque page (`services/wikichess.py`), stocke l'article brut dans MongoDB
(collection `wikichess_articles`), découpe le texte en chunks de ~200 mots (`services/chunking.py`),
calcule les embeddings (`services/embeddings.py`) et insère les vecteurs dans Milvus
(collection `MILVUS_COLLECTION`).
