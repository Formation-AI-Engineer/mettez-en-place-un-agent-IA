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
| Défense sicilienne | 1. e4 c5 | 3 | https://ficgs.com/wikichess_3.html | ✅ ingéré |
| Caro-Kann | 1. e4 c6 | 22 | https://ficgs.com/wikichess_22.html | ✅ ingéré |
| Scandinave | 1. e4 d5 | 502 | https://ficgs.com/wikichess_502.html | ✅ ingéré |
| 1. d4 d5 | 1. d4 d5 | 15 | https://ficgs.com/wikichess_15.html | ✅ ingéré |
| Gambit dame | 1. d4 d5 2. c4 | 16 | https://ficgs.com/wikichess_16.html | ✅ ingéré |
| 2. Nf3 | 1. e4 e5 2. Nf3 | 8 | https://ficgs.com/wikichess_8.html | ✅ ingéré |
| 2...Nc6 | 1. e4 e5 2. Nf3 Nc6 | 11 | https://ficgs.com/wikichess_11.html | ✅ ingéré |
| Partie italienne | 1. e4 e5 2. Nf3 Nc6 3. Bc4 | 45 | https://ficgs.com/wikichess_45.html | ✅ ingéré |
| Partie espagnole (Ruy Lopez) | 1. e4 e5 2. Nf3 Nc6 3. Bb5 | 12 | https://ficgs.com/wikichess_12.html | ✅ ingéré |

Les articles 7 et 512 ont été enregistrés par erreur (confusion entre numéro de ligne du tableau et
numéro d'article) mais sont de vrais articles Wikichess sur la Sicilienne : ils restent dans l'index.
Les 15 pages ont été enregistrées (octobre 2026). Chaque page en plus enrichit l'index : le script
accepte n'importe quel nombre de fichiers `.html`. Les textes Wikichess sont courts (37 à 182 mots par
article) : un article = un chunk, l'index contient 15 chunks.

## Ce que le script ajoute au texte brut

- **Ligne complète et FEN.** Une page ne donne que son dernier coup (« Position after : Bc4 »). Le script
  relie les pages entre elles (un article listé dans les « coups suivants » d'un autre est son enfant) et
  remonte jusqu'à 1. e4 ou 1. d4 : il obtient la ligne complète (`1. e4 e5 2. Nf3 Nc6 3. Bc4`) et calcule
  la FEN avec python-chess. Si une page intermédiaire manque, la ligne reste inconnue (cas de l'article
  512 : la page 1. e4 c5 2. Nf3 n'est pas enregistrée).
- **En-tête de chunk.** Chaque chunk commence par « *Ouverture (ECO Xnn) after 1. e4 ...* ». Le texte
  Wikichess ne nomme pas toujours l'ouverture (l'article de l'Italienne est étiqueté « King's pawn game »)
  et ne répète jamais les coups : l'en-tête donne ces informations à l'embedding et au LLM.
- Les champs `line` et `fen` sont stockés dans Milvus et MongoDB : le graphe pourra retrouver l'article
  d'une position **exacte** par sa FEN avant de recourir à la recherche vectorielle.

## Lancer l'ingestion

```bash
docker compose exec backend python scripts/ingest_wikichess.py            # lit data/raw/wikichess/*.html
docker compose exec backend python scripts/ingest_wikichess.py --reset    # vide la collection avant
```

Relancer le script après avoir ajouté des pages : un article déjà présent est remplacé, pas dupliqué.
Le schéma Milvus ayant changé (champs `line`, `fen`), un `--reset` est nécessaire une fois après mise à jour.
Résultat (15 pages) : 15 articles dans MongoDB, 15 chunks dans Milvus, modèle chargé en 11 s, puis 9 à 12 s
d'embedding par page (le CPU est partagé avec Milvus, MongoDB et le reste de la pile).

## Évaluation de la pertinence (7 questions, top 3)

Rang de l'article attendu, après ajout de l'en-tête de chunk :

| Question (français) | Article attendu | Rang |
|---|---|---|
| Pourquoi la défense française est-elle solide ? | 21 Française | 1 |
| Quelle est l'idée du Gambit dame ? | 16 Gambit dame | 1 |
| Caro-Kann, avantages et inconvénients | 22 Caro-Kann | 1 |
| Partie espagnole : quel est le plan des Blancs ? | 12 Espagnole | 2 |
| Comment jouer contre la Sicilienne ? | 3 Sicilienne | 3 (les deux autres Siciliennes devant) |
| Que faire après 1. d4 d5 ? | 15 | 3 (absent du top 3 sans l'en-tête) |
| Partie italienne, pourquoi le fou en c4 ? | 45 Italienne | absent |

Les mêmes questions en anglais marchent mieux : « Italian Game » seul donne l'article 45 en tête, « Spanish
Opening (Ruy Lopez): White's plan » obtient 0,88. Les scores restent serrés (0,77 à 0,88) : avec e5-small,
15 passages courts tous sur le même sujet, et des questions en français sur des textes en anglais, la
recherche vectorielle seule est fragile. L'article de la Scandinave (texte long et général) remonte souvent.

Conséquences pour le graphe (nœud `contexte_rag`) : chercher d'abord l'article de la position **exacte**
(filtre `fen ==`), sinon filtrer par **nom d'ouverture en anglais** fourni par Lichess, et seulement en
dernier recours faire une recherche vectorielle libre. Le texte retrouvé est ensuite résumé en français
par le LLM.

Le script : analyse chaque page (`services/wikichess.py`), stocke l'article brut dans MongoDB
(collection `wikichess_articles`), découpe le texte en chunks de ~200 mots (`services/chunking.py`),
calcule les embeddings (`services/embeddings.py`) et insère les vecteurs dans Milvus
(collection `MILVUS_COLLECTION`).
