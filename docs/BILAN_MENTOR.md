# Préparation de la session de bilan

Support de la dernière session de mentorat, selon les 4 étapes de l'énoncé. La démonstration et le parcours du
code sont dans [PRESENTATION_MENTOR.md](PRESENTATION_MENTOR.md) et le scénario de démo dans le
[README](../README.md#démonstration).

Ce document est un brouillon établi à partir du dépôt : les difficultés et les points forts sont ceux que
l'historique montre. Le ressenti personnel reste à ajouter là où c'est indiqué.

---

## Avant de déposer

- [ ] **Vérifier que le mentor a accès au dépôt** : il est privé (une requête anonyme répond 404).
- [ ] **Vérifier l'orthographe du nom** dans `docs/auto_evaluation/preparer_livrables.py` (`NOM`, déduit de
      l'identifiant du compte).
- [ ] **Trancher les 3 cases d'avis personnel** de la fiche : pertinence des réponses, expérience utilisateur,
      capacité à présenter. Retirer le nom de la case de `NON_COCHEES` dans `remplir_fiche.py`, ou la cocher
      directement dans le PDF.
- [ ] **Rendre l'application accessible depuis un autre poste** (ci-dessous), puis cocher la case.
- [ ] Relire les notes de la fiche, puis reconstruire l'archive :

```bash
uv run --with pypdf --with reportlab python docs/auto_evaluation/remplir_fiche.py
python docs/auto_evaluation/preparer_livrables.py    # écrit livrables/*.zip, à déposer
```

### Accès depuis un autre poste

Test du 30 octobre 2026 : `http://localhost:4200` répond depuis Windows, mais l'adresse Wi-Fi du PC
(`192.168.1.230:4200`) refuse la connexion. Docker tourne dans WSL2, dont le réseau est derrière un NAT.

Dans un PowerShell Windows **administrateur** :

```powershell
$ip = (wsl hostname -I).Trim().Split(' ')[0]
netsh interface portproxy add v4tov4 listenport=4200 listenaddress=0.0.0.0 connectport=4200 connectaddress=$ip
New-NetFirewallRule -DisplayName "Chess Agent demo" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 4200
```

Vérifier depuis un téléphone sur le même Wi-Fi : `http://192.168.1.230:4200`. Seul le port du front est ouvert :
il sert aussi l'API via nginx, et Mongo, Milvus et Swagger restent hors de portée. L'adresse de WSL change au
redémarrage : relancer alors la commande `netsh`. L'application n'a pas d'authentification, donc retirer ces
règles après la démo :

```powershell
netsh interface portproxy delete v4tov4 listenport=4200 listenaddress=0.0.0.0
Remove-NetFirewallRule -DisplayName "Chess Agent demo"
```

---

## 1. La fiche d'auto-évaluation

Fichier : `docs/auto_evaluation/Fiche_auto_evaluation.pdf`, 26 cases cochées sur 30, chacune vérifiée sur la pile
le 30 octobre 2026 (131 tests backend, 38 front, analyse complète par le proxy nginx sur 3 positions).

| Case | État | À dire |
|---|---|---|
| Accessible depuis l'extérieur | Non cochée | Bloqué par le NAT de WSL2, correctif ci-dessus |
| Pertinence des réponses, expérience utilisateur, capacité à présenter | À trancher | Avis personnel, pas une mesure |
| « Mon agent choisit des outils pertinents » | Cochée, réserve | C'est le code qui choisit, pas le LLM. Choix assumé, mais à confronter à l'attendu |
| « Recherche vectorielle pertinente » | Cochée, réserve | 3 questions sur 7 en tête ; `French Defense` donne la Scandinave avant la Française. Les paliers FEN et ECO compensent dans l'agent |
| « Stockfish évalue les positions théoriques » | Cochée, réserve | La route `/evaluate` le fait, l'agent ne l'appelle que hors théorie, comme le demande la mission |

Les questions les plus utiles pour le mentor sont dans [POINT_MENTOR.md](POINT_MENTOR.md), points 1, 19, 21 et 26.

## 2. Les difficultés

| Difficulté | Ce qui s'est passé | Ce que j'en retiens |
|---|---|---|
| Qualité du RAG | Articles de 37 à 182 mots sur le même sujet, scores serrés (0,77 à 0,88) ; la Scandinave ressortait pour la Ruy Lopez. Il a fallu revoir la conception : FEN, puis ECO, puis vecteur | Évaluer tôt sur des questions réelles avant de brancher le RAG |
| Fidélité du LLM | Un modèle déformait la FEN passée en argument, un autre a conseillé aux Noirs un coup des Blancs | Le code décide et le LLM rédige à partir de faits déjà vérifiés |
| Ressources de la machine | Qwen3 prend 2,7 Go et 3 à 9 s par phrase sur 7,6 Go de RAM | Mesurer avant de choisir un modèle |
| Dépendances externes mouvantes | Lichess exige un jeton depuis mars 2026 ; un modèle Groq retiré du catalogue ; `robots.txt` de Wikichess, d'où des pages enregistrées à la main | Rendre tout configurable et prévoir la panne |
| `ngx-chess-board` | Paquet npm inutilisable, sources à embarquer ; bugs d'alignement, de redessin en `OnPush`, d'orientation et d'historique après chargement | Une librairie ancienne dans un Angular récent coûte cher, à anticiper dans le planning |
| Note de faisabilité | Peu de mesures publiques en conditions réelles ; droit d'auteur et droit à l'image hors de ma compétence | Séparer ce qui est mesuré de ce qui est supposé, et prévoir un avis juridique |

*À compléter : ce qui a été le plus difficile pour toi, et pourquoi.*

## 3. Les points forts

- **Construction par couches** : conteneurs, services, graphe, routes, chaque couche testée avant la suivante.
- **Robustesse** : aucune panne externe ne bloque l'agent ; le graphe répond avec ce qu'il a et le signale dans
  `erreurs`. Démontrable en direct en arrêtant Milvus.
- **Décisions appuyées sur des mesures** : benchmark d'embeddings, évaluation du RAG, installation fraîche
  chronométrée. Le benchmark a écarté le modèle cité par l'énoncé, et le choix reste réversible.
- **Honnêteté de la note** : elle dit où le projet n'est pas réaliste (3D) et où REST suffirait à la place de MCP.

*À compléter : ce que tu as préféré faire, et pourquoi cela t'a paru plus facile.*

## 4. Les actions à mener

| Sujet | Action | Pourquoi |
|---|---|---|
| Agents | Écrire une variante où le LLM choisit ses outils (`bind_tools`, `ToolNode`), et la comparer au graphe déterministe | Le POC ne pratique pas cette forme d'agent |
| RAG | Mesurer avec un jeu de questions et un rappel à k ; essayer un reranker et plus de pages | L'évaluation actuelle est manuelle, sur 7 questions |
| Fidélité | Vérifier automatiquement que chaque coup cité par le LLM figure dans les faits (python-chess) | Le prompt seul n'est pas une garantie (point 19) |
| MCP | Monter un petit serveur FastMCP réel | La note le conçoit sans l'avoir pratiqué |
| Production | Image non-root, `SecretStr` pour les clés (prévu en étape 6, non fait), compose de production sans `--reload` | Écarts assumés pour un POC (points 6, 7 et 13) |
| Vigilance | Tests Stockfish sensibles à la charge machine (un dépassement de délai observé) | À garder en tête pour une CI |

*À compléter : les cours à revoir, avec le mentor.*
