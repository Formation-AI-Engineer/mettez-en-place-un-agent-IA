# Analyse vidéo des positions d'échecs : bénéfices, limites et étude de faisabilité

Chess Opening Agent · POC pour la Fédération Française des Échecs · Livrable 2 · Octobre 2026

## 1. Résumé

Le POC livré propose aujourd'hui trois vidéos YouTube trouvées par le nom de l'ouverture. Alan a pointé la limite de cette approche : l'élève qui cherche l'explication du coup en cours reçoit une vidéo de 45 minutes sur la Sicilienne. Le système étudié ici retrouve **la position exacte** de l'échiquier dans un catalogue de vidéos et renvoie le lien **au bon horodatage**. Pour cela, chaque vidéo est découpée en images, l'échiquier y est détecté puis converti en notation FEN, et un index « position → (vidéo, instant) » est interrogé par l'agent à travers un serveur MCP.

Les conclusions de l'étude :

- **C'est faisable, à condition de commencer par les échiquiers numériques (2D).** La plupart des vidéos pédagogiques montrent un échiquier d'interface (Lichess, Chess.com), que l'on sait reconnaître de façon fiable. Les échiquiers physiques filmés (3D) restent un problème de recherche : le modèle open source de référence, fenify-3D, tombe de 95 % à 85 % de précision par case sur de vraies vidéos, ce qui donne très rarement une FEN entièrement juste.
- **Le principal obstacle n'est pas technique mais juridique.** Les règles de l'API YouTube interdisent de télécharger ou de stocker les vidéos sans accord écrit. Le système doit donc porter sur un **catalogue sous licence** : vidéos de la FFE et de créateurs partenaires qui fournissent leurs fichiers.
- **Le coût est surtout humain.** Le développement est estimé à **70 jours-homme, soit environ 46 k€** tout compris avec une marge de 20 %, ou **25 k€** pour un MVP limité aux échiquiers 2D. Le fonctionnement coûte moins de **100 € par mois** en infrastructure, plus environ deux jours de maintenance et de revue par mois.
- **Une alternative immédiate existe** : exploiter les chapitres horodatés que les créateurs placent déjà dans leurs descriptions. Elle donne un gain réel en une semaine, sans vision par ordinateur, et sert de référence pour mesurer l'apport du système complet.

La recommandation est de lancer le cadrage juridique et l'alternative « chapitres » en parallèle, puis un MVP 2D soumis à deux points de décision chiffrés (section 9).

## 2. Contexte et besoin

### 2.1 Le POC actuel

Le POC (figure 1) envoie la position de l'échiquier Angular, en FEN, à un agent LangGraph servi par FastAPI. En théorie, l'agent montre les coups des maîtres (Lichess) et un extrait Wikichess trouvé dans Milvus ; hors théorie, il fait évaluer la position par Stockfish. En parallèle, il cherche des vidéos YouTube sur le nom de l'ouverture, puis un LLM (Groq) rédige l'explication. Le tout tourne avec docker compose, MongoDB servant de cache.

### 2.2 La limite exprimée par Alan

La recherche vidéo actuelle repose sur une requête textuelle : « Italian Game chess opening », filtrée sur la durée (3 à 60 minutes) et le nombre de vues. Elle trouve des vidéos **sur l'ouverture**, pas **sur la position**. Trois conséquences pour l'élève :

- il doit chercher lui-même, dans une vidéo longue, le passage qui le concerne ;
- dès que la position s'éloigne de la ligne principale, la vidéo n'en parle souvent pas du tout ;
- hors théorie, sans nom d'ouverture, aucune vidéo n'est proposée.

### 2.3 Le système demandé

Le message d'Alan fixe quatre fonctions : **stocker** les vidéos pertinentes, **extraire** leurs images, **détecter** l'échiquier sur chaque image et **convertir** la position en FEN avec un modèle de type board-to-FEN. Le but : « rechercher une position exacte dans notre catalogue de vidéos et renvoyer le lien avec le timestamp précis », via un serveur MCP. Le système est à concevoir, pas à développer.

![Figure 1 – Architecture du POC livré](figures/fig1_poc.png)

## 3. Bénéfices attendus

### 3.1 Pour les jeunes joueurs

- **La bonne explication, au bon moment.** Un clic ouvre la vidéo à la seconde où le commentateur montre la position de l'élève. Dix secondes de contexte remplacent un visionnage de 45 minutes.
- **Plusieurs points de vue sur la même position.** L'index peut renvoyer trois commentateurs différents sur la même position, ce qui aide à comprendre une idée par plusieurs angles.
- **Des vidéos aussi hors des sentiers battus.** La recherche par position ne dépend pas du nom de l'ouverture : un piège rare ou une sortie de théorie peut être couvert par une vidéo d'analyse de partie.
- **Une continuité avec l'agent.** L'explication du LLM et l'extrait vidéo portent sur la même position.

### 3.2 Pour la FFE

- **Valoriser son propre catalogue.** Les captations de championnats, les cours et les webinaires d'entraîneurs deviennent consultables position par position.
- **Un actif de données réutilisable.** L'index « position → moments vidéo » sert aussi à préparer des cours ou à mesurer quelles ouvertures sont enseignées.
- **Une brique ouverte grâce au MCP.** Exposé en serveur MCP, l'index n'est pas enfermé dans l'application : tout client compatible, comme un assistant d'entraîneur ou un outil interne, peut l'interroger sans développement spécifique.
- **Une mesure de l'efficacité pédagogique.** Le taux de clic sur un « moment vidéo » et la durée de visionnage indiquent l'utilité réelle des contenus.

## 4. État de l'art : reconnaître une position sur une image

### 4.1 Deux problèmes très différents

On parle de « board-to-FEN » pour deux situations qui n'ont pas la même difficulté :

| | Échiquier numérique (2D) | Échiquier physique filmé (3D) |
|---|---|---|
| Exemples | Interface Lichess ou Chess.com, logiciel d'analyse, incrustation | Captation de tournoi, cours filmé sur un vrai échiquier |
| Géométrie | Grille régulière vue de dessus, cases carrées | Perspective, angle variable, échiquier partiellement caché |
| Pièces | Dessins plats, une dizaine de thèmes graphiques | Pièces en volume, se masquent entre elles, reflets, mains du joueur |
| Méthode | Détection du plateau, découpe en 64 cases, classification de chaque case | Modèle de bout en bout sur l'image entière, ou redressement de la perspective puis classification |
| Fiabilité attendue | Très élevée | Faible sur photos et vidéos réelles (15 % de positions complètes au mieux), correcte seulement en conditions contrôlées |

Dans les vidéos pédagogiques d'ouvertures, le cas 2D domine : le commentateur montre presque toujours un échiquier d'interface. C'est ce qui rend le projet réaliste à court terme.

### 4.2 Les approches existantes

- **Échiquiers 2D.** Des projets ouverts comme tensorflow_chessbot ou chessimg2pos découpent le plateau en 64 cases et classent chaque case avec un petit réseau convolutif. Le problème est presque résolu dans des conditions contrôlées, mais ces projets ne publient pas de mesure sur un jeu de test indépendant : il faudra construire le nôtre (section 9).
- **Pipeline classique pour le 3D.** Chesscog (Wölflein et Arandjelović, 2021) localise l'échiquier par détection de lignes et RANSAC, redresse la perspective puis classe chaque case. Il annonce **0,23 % d'erreur par case** sur son jeu de test, et s'adapte à un nouveau jeu de pièces avec deux photos seulement. Ces chiffres portent sur des images fixes, dans des conditions proches de l'entraînement.
- **Modèle de bout en bout.** fenify-3D (licence MIT), cité par l'énoncé, prédit les 64 cases d'un coup à partir de l'image entière, avec un EfficientNetV2-S. Entraîné sur 30 000 images de synthèse et 9 505 photos réelles, il atteint **95 % de précision par case en validation** mais **85,2 % sur des vidéos de vraies parties**. L'auteur qualifie lui-même ce résultat de « plutôt faible » : le modèle confond cavaliers, fous et pions, et oublie souvent les pions noirs.
- **Données réelles.** Le jeu ChessReD (2023) rassemble 10 800 photos réelles annotées. Le meilleur modèle publié par ses auteurs reconnaît la position complète sur **15,26 % des images de test**, ce qu'ils présentent comme sept fois mieux que l'état de l'art précédent.

### 4.3 Pourquoi la précision par case est trompeuse

La recherche d'une position exacte exige que les 64 cases soient justes. Si chaque case est juste avec une probabilité *p*, indépendamment des autres, la FEN entière est juste avec une probabilité *p* puissance 64 :

| Précision par case | FEN entièrement juste |
|---|---|
| 99,9 % | 93,8 % |
| 99,5 % | 72,6 % |
| 99 % | 52,6 % |
| 95 % (fenify-3D en validation) | 3,7 % |
| 85 % (fenify-3D sur vidéo réelle) | moins de 0,01 % |

Conséquence directe pour la conception : **une image isolée ne suffit pas**, surtout en 3D. Il faut exploiter ce que l'on sait des échecs pour corriger les erreurs (section 5.3).

## 5. Architecture technique proposée

### 5.1 Vue d'ensemble

Le système se compose de deux chaînes qui partagent un index (figure 2). La **chaîne d'indexation** tourne hors ligne, une fois par vidéo, et transforme une vidéo en liste de positions horodatées. La **chaîne de requête** est appelée par l'agent à chaque position et répond en quelques millisecondes, puisqu'il ne s'agit que d'une lecture d'index.

![Figure 2 – Architecture cible : serveur MCP, index des positions, chaîne d'indexation](figures/fig2_cible_mcp.png)

Les choix de conception :

- **Un service séparé du backend actuel.** Le traitement vidéo a besoin de GPU, de stockage volumineux et de tâches longues ; l'agent a besoin de réponses rapides. Les séparer permet de faire évoluer et de dimensionner chacun indépendamment.
- **MongoDB pour l'index, pas Milvus.** La recherche porte sur une égalité exacte de FEN, que MongoDB sert avec un simple index. Milvus reste réservé à la recherche par similarité de sens, comme aujourd'hui pour Wikichess.
- **GPU à la demande.** Le GPU ne sert qu'à l'indexation d'une nouvelle vidéo. Une instance louée à l'heure, éteinte le reste du temps, suffit.

### 5.2 La chaîne d'indexation

La figure 3 donne les ordres de grandeur pour une heure de vidéo.

![Figure 3 – Entonnoir de traitement d'une vidéo d'une heure](figures/fig3_pipeline.png)

1. **Dépôt.** Le fichier vidéo est déposé par la FFE ou un partenaire dans un stockage objet, avec la référence de son accord de licence. L'outil MCP index_video place la vidéo dans une file de tâches.
2. **Échantillonnage.** ffmpeg extrait deux images par seconde. Un coup d'échecs reste affiché plusieurs secondes, cette fréquence ne perd donc aucune position.
3. **Dédoublonnage.** Un hachage perceptuel compare chaque image à la précédente : tant que l'échiquier ne change pas, inutile de l'analyser. On passe d'environ 7 200 à 1 000 images.
4. **Détection de l'échiquier.** Un détecteur d'objets léger, de type YOLO, entraîné sur quelques centaines d'images annotées, localise le plateau et indique s'il est 2D ou 3D. Les images sans échiquier, comme le visage du commentateur, sont écartées.
5. **Board-to-FEN.** En 2D : découpe en 64 cases et classification de chaque case. En 3D : modèle de type fenify-3D affiné sur nos vidéos. Chaque FEN reçoit un score de confiance.
6. **Validation et lissage** (section 5.3), puis écriture dans l'index.

### 5.3 Corriger les erreurs grâce aux règles des échecs

Une vidéo n'est pas une suite d'images indépendantes : c'est une suite de positions reliées par des coups légaux. La bibliothèque python-chess, déjà utilisée dans le POC, permet trois corrections :

- **Rejet des positions impossibles.** Deux rois blancs, un pion sur la première rangée ou un roi en échec côté trait sont écartés d'office.
- **Rattachement au coup légal le plus proche.** Si la position lue diffère de la précédente de plus d'un coup, on cherche parmi les coups légaux la position qui diffère le moins de la lecture. Une pièce mal reconnue est ainsi corrigée par le contexte.
- **Arbre plutôt que ligne.** Un commentateur montre des variantes puis revient à la partie principale. Les positions sont donc rattachées à un arbre de coups, comme dans un logiciel d'analyse, et non à une seule ligne.

Deux autres réglages : détecter l'**orientation** du plateau, quand les Noirs sont en bas, grâce aux coordonnées affichées ou à la position des rois en début de partie, et **fusionner les plages de temps**, une position restant affichée de t1 à t2. La FEN est normalisée sur ses quatre premiers champs (pièces, trait, roques, prise en passant), comme le fait déjà le POC pour retrouver un article Wikichess par position exacte.

### 5.4 Le serveur MCP

Le Model Context Protocol standardise la façon dont une application d'IA découvre et appelle des outils externes, avec des messages JSON-RPC. Le serveur proposé, écrit avec FastMCP, expose :

| Primitive MCP | Nom | Rôle |
|---|---|---|
| Outil | find_video_moments(fen, limit, max_seconds) | Renvoie les moments où la position apparaît : vidéo, titre, lien horodaté, durée du passage, confiance, type d'échiquier |
| Outil | get_moment(moment_id) | Détail d'un moment, avec les positions juste avant et juste après |
| Outil (tâche longue) | index_video(source_uri, licence_id) | Lance l'indexation d'une vidéo ; réservé aux administrateurs |
| Ressource | video://{video_id}/positions | Chronologie complète des positions d'une vidéo |

Le transport est **Streamable HTTP**, ce qui permet de déployer le serveur dans son propre conteneur, avec une authentification **OAuth** qui distingue la lecture, ouverte à l'agent, de l'indexation, réservée à la FFE. L'indexation d'une vidéo prend plusieurs minutes : l'extension *Tasks* du protocole, prévue pour les opérations longues, permet au client de suivre l'avancement sans bloquer.

**Intégration dans l'agent.** Le nœud videos du graphe LangGraph devient un client MCP grâce à la bibliothèque langchain-mcp-adapters. Il appelle d'abord find_video_moments avec la FEN courante. S'il trouve un moment, il renvoie un lien horodaté ; sinon, il se replie sur la recherche YouTube actuelle par nom d'ouverture. Côté front, le lecteur intégré reçoit simplement un paramètre de départ en secondes. Le reste du graphe ne change pas.

**Pourquoi MCP plutôt qu'une route REST de plus.** Pour notre seul agent, dont le graphe est déterministe, une route REST suffirait. Le MCP se justifie par la réutilisation : le même index devient accessible à d'autres agents et assistants sans contrat d'API spécifique, et un agent autonome peut découvrir l'outil et décider seul de l'appeler. En contrepartie, c'est un saut réseau de plus et un protocole encore jeune, dont la spécification évolue plusieurs fois par an.

## 6. Hypothèses de dimensionnement

| Hypothèse | Valeur retenue | Justification |
|---|---|---|
| Catalogue initial | 300 vidéos, 100 heures | Chaîne FFE et trois à cinq créateurs partenaires |
| Catalogue à un an | 2 000 vidéos, 600 heures | Croissance de 40 heures par mois |
| Débit des sources (720p) | 1,6 Go par heure | Environ 3,5 Mbit/s |
| Échantillonnage | 2 images par seconde | Un coup reste affiché plusieurs secondes |
| Images conservées après dédoublonnage | 15 % | L'échiquier est immobile la plupart du temps |
| Temps GPU | 0,1 heure de GPU par heure de vidéo | Marge large : l'inférence elle-même prend quelques minutes |
| Positions distinctes | environ 100 par heure de vidéo | Vidéo d'ouvertures, variantes comprises |
| Prix GPU | 0,75 € par heure | Instance Scaleway L4, à la demande |
| Prix du stockage objet | 0,0146 € par Go et par mois | Scaleway Standard multi-zones |
| Taux journalier | 500 € | Développeur IA confirmé, coût complet |

Les prix ont été relevés en octobre 2026 sur les pages publiques des fournisseurs et doivent être confirmés au moment de la commande. Un hébergement européen est retenu pour simplifier la conformité au RGPD.

## 7. Estimation des coûts

### 7.1 Coût de mise en place (build)

| Phase | Contenu | Jours |
|---|---|---|
| 0. Cadrage | Inventaire du catalogue FFE, convention type avec les créateurs, avis juridique, analyse RGPD | 4 |
| 1. Chapitres YouTube | Lecture des chapitres horodatés des descriptions, correspondance avec les noms d'ouvertures Lichess, affichage dans le front | 5 |
| 2. MVP 2D | Stockage et file de tâches (4), échantillonnage et dédoublonnage (3), détecteur d'échiquier (5), board-to-FEN 2D et jeu de test annoté (6), validation et lissage (5), index et serveur MCP (4), intégration à l'agent et au front (3) | 30 |
| 3. Échiquiers 3D | Annotation de 600 images de nos vidéos (4), affinage d'un modèle de type fenify-3D (6), gestion des mains et des occultations (4), évaluation (4) | 18 |
| 4. Industrialisation | Interface de revue humaine (5), supervision et reprise sur erreur (3), sécurité du serveur MCP (3), tests de charge et documentation (2) | 13 |
| **Total** | | **70** |

| Poste | Montant |
|---|---|
| Développement : 70 jours à 500 € | 35 000 € |
| Marge pour imprévus (20 %) | 7 000 € |
| Avis juridique externe (droits d'auteur, droit à l'image) | 2 000 € |
| Annotation sous-traitée et GPU d'entraînement | 1 600 € |
| **Total du build complet** | **environ 45 600 €** |
| **Variante MVP 2D seul (phases 0 à 2, 39 jours)** | **environ 25 400 €** |

La marge de 20 % couvre surtout les phases 2 et 3, dont la difficulté dépend de la qualité réelle des vidéos partenaires, inconnue à ce stade.

### 7.2 Coût de fonctionnement (opex)

| Poste mensuel, catalogue de 600 heures | Montant |
|---|---|
| Stockage objet, environ 1 To de vidéos et d'images clés | 15 € |
| GPU à la demande pour 40 heures de nouvelles vidéos (4 heures de GPU) | 3 € |
| Machine virtuelle du serveur MCP et des workers CPU (4 vCPU, 8 Go) | 40 € |
| MongoDB : index de moins de 1 Go, sur l'instance existante | 0 à 30 € |
| Sauvegardes | 5 € |
| API YouTube (quota gratuit de 10 000 unités par jour) | 0 € |
| **Infrastructure** | **63 à 93 €** |
| Maintenance, revue des moments à faible confiance, accueil de nouveaux partenaires : 2 jours | 1 000 € |
| **Total mensuel** | **environ 1 100 €, soit 13 000 € par an** |

L'indexation initiale des 600 heures coûte environ 60 heures de GPU, soit 45 €. Le streaming des vidéos aux élèves ne coûte rien à la FFE : le lecteur intégré lit la vidéo publiée sur YouTube, pas notre copie de travail.

**À retenir : le calcul est presque gratuit, le coût réel est humain.** Une erreur d'un facteur cinq sur le temps GPU change la facture de quelques dizaines d'euros par mois. Une erreur sur la qualité des vidéos partenaires peut doubler la phase 3.

## 8. Limites et risques

### 8.1 Limites techniques

- **Échiquiers 3D peu fiables.** C'est la limite majeure. Avec 85 % de précision par case, une image isolée ne donne jamais la bonne FEN. Le lissage par coups légaux améliore fortement le résultat, mais le taux final reste à mesurer sur nos vidéos.
- **Positions montrées sans être expliquées.** Une position peut être affichée pendant que le commentateur parle d'autre chose, ou défiler rapidement pendant une variante. La présence d'une position à l'écran ne garantit pas qu'elle soit commentée.
- **Couverture inégale.** Les dix premiers coups des ouvertures populaires seront couverts par plusieurs vidéos. Une position rare ne le sera par aucune, et la recherche exacte ne renvoie alors rien. Le repli sur la recherche par nom d'ouverture reste nécessaire.
- **Mises en page variées.** Échiquier en incrustation, deux échiquiers côte à côte, thèmes de pièces exotiques, flèches et surlignages : chaque format nouveau peut demander des annotations supplémentaires.
- **Temps de mise à jour.** Une nouvelle vidéo n'est disponible qu'après son indexation, quelques minutes pour une vidéo 2D, davantage si une revue humaine est nécessaire.

### 8.2 Risques business et juridiques

| Risque | Gravité | Mesure proposée |
|---|---|---|
| Les règles de l'API YouTube interdisent de télécharger, stocker ou mettre en cache des vidéos sans accord écrit de YouTube, et d'en séparer l'image ou le son | Bloquant | N'indexer que des fichiers fournis par leurs ayants droit, sous convention écrite ; ne jamais télécharger depuis YouTube |
| Droit d'auteur des créateurs : l'exception française de fouille de textes et de données est encadrée et les auteurs peuvent s'y opposer | Élevée | Convention de partenariat explicite, avis juridique en phase 0 |
| Droit à l'image, notamment de joueurs mineurs filmés en compétition | Élevée | Analyse RGPD ; ne conserver que les images de l'échiquier, pas des visages |
| Refus des créateurs de céder leurs fichiers | Moyenne | Contrepartie : visibilité dans l'outil fédéral, trafic renvoyé vers leurs chaînes |
| Catalogue trop petit pour une couverture utile | Moyenne | Mesurer la couverture dès la phase 2 ; c'est un critère de décision |
| Maintenance du serveur MCP face aux évolutions du protocole | Faible | Dépendance à FastMCP, tests d'intégration, version du protocole figée par déploiement |

Le premier risque change la nature du projet : sans partenaires, il n'y a pas de catalogue. Le cadrage juridique et la recherche de partenaires sont donc la première étape, avant toute ligne de code.

## 9. Alternatives et feuille de route

### 9.1 Alternatives étudiées

| Alternative | Principe | Précision | Coût | Limite |
|---|---|---|---|---|
| **A. Chapitres YouTube** | Lire dans la description les chapitres horodatés, comme « 3:12 Variante Najdorf », par l'API (1 unité de quota) et les associer aux noms d'ouvertures Lichess | Niveau ouverture ou variante, pas position | 5 jours | Dépend de la discipline des créateurs ; données à rafraîchir tous les 30 jours selon les règles de l'API |
| **B. Parole et coups annoncés** | Transcrire l'audio des vidéos partenaires, repérer les coups annoncés (« cavalier f3 »), les rejouer avec python-chess pour obtenir les FEN horodatées | Position exacte quand le commentateur annonce les coups | Proche du MVP 2D | Nécessite aussi les fichiers ; l'API YouTube ne livre les sous-titres qu'au propriétaire de la vidéo |
| **C. PGN fournis par les partenaires** | Le créateur fournit, avec sa vidéo, le PGN de la partie commentée et les horodatages des coups | Exacte | Faible pour nous, effort pour le créateur | Ne s'applique qu'aux nouvelles vidéos |

L'alternative A ne répond pas au besoin de position exacte, mais elle améliore tout de suite le POC et fournit la **référence** à battre. Les alternatives B et C complètent la vision par ordinateur : quand le PGN ou la parole sont disponibles, ils valent mieux qu'une lecture d'image, et ils peuvent servir à **annoter automatiquement** les images pour entraîner le modèle.

### 9.2 Feuille de route

![Figure 4 – Feuille de route sur 17 semaines, avec deux points de décision](figures/fig4_roadmap.png)

- **Semaines 1 à 3 : cadrage et gain rapide.** Avis juridique, convention type, premiers partenaires. En parallèle, l'alternative A dans le POC.
- **Point de décision 1, fin de semaine 3.** On continue si au moins 100 heures de vidéos sont couvertes par un accord écrit.
- **Semaines 4 à 10 : MVP 2D et serveur MCP.** Jeu de test de 1 000 images annotées, construit en partie automatiquement grâce aux PGN des partenaires.
- **Point de décision 2, fin de semaine 10.** On continue si l'on mesure au moins 95 % de FEN exactes après lissage sur le jeu de test 2D, et au moins un moment vidéo pour 60 % des positions des huit premiers coups des vingt ouvertures les plus jouées.
- **Semaines 11 à 14 : échiquiers 3D**, seulement si le catalogue partenaire en contient une part significative.
- **Semaines 15 à 17 : industrialisation**, avec revue humaine des moments à faible confiance et supervision.

## 10. Conclusion

Le système d'analyse vidéo répond à une vraie limite du POC : il remplace « une vidéo sur l'ouverture » par « le passage qui explique ta position ». Sa faisabilité technique est bonne pour les échiquiers numériques, qui dominent les contenus pédagogiques, et encore incertaine pour les échiquiers filmés. Le coût d'infrastructure est négligeable ; le coût réel tient au développement, environ 25 k€ pour un MVP 2D, et à la maintenance.

Le facteur décisif est juridique : les vidéos doivent être fournies par leurs ayants droit. La démarche proposée limite donc l'engagement : cadrage et gain rapide d'abord, puis un MVP soumis à des critères chiffrés, avant tout investissement dans les échiquiers 3D. Le serveur MCP, enfin, fait de cet index un actif réutilisable par la FFE au-delà de ce seul agent.

## Sources

Consultées en octobre 2026.

- Message Slack d'Alan et énoncé de la mission, OpenClassrooms, parcours AI Engineer, projet 13.
- fenify-3D, dépôt et résultats publiés : https://github.com/notnil/fenify-3D
- G. Wölflein et O. Arandjelović, *Determining Chess Game State from an Image*, Journal of Imaging, 2021 : https://arxiv.org/abs/2104.14963
- A. Masouris et J. van Gemert, *End-to-End Chess Recognition*, 2023, jeu de données ChessReD : https://arxiv.org/abs/2310.04086
- tensorflow_chessbot : https://github.com/Elucidation/tensorflow_chessbot
- Spécification du Model Context Protocol, version 2026-07-28 : https://modelcontextprotocol.io/specification/latest
- FastMCP : https://gofastmcp.com
- langchain-mcp-adapters : https://github.com/langchain-ai/langchain-mcp-adapters
- YouTube API Services, règles pour les développeurs, sections III.E et III.I : https://developers.google.com/youtube/terms/developer-policies
- YouTube Data API, méthode captions.download : https://developers.google.com/youtube/v3/docs/captions/download
- Tarifs Scaleway, instances GPU L4 et stockage objet : https://www.scaleway.com/en/gpu-instances/ et https://www.scaleway.com/en/pricing/storage/
- Code de la propriété intellectuelle, article L. 122-5-3, exception de fouille de textes et de données, transposant l'article 4 de la directive (UE) 2019/790.
