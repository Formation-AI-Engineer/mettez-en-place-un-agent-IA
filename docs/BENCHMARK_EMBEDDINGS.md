# Test de charge des modèles d'embedding (étape 3)

**Machine** : WSL2, Intel i7-1165G7 (4 cœurs / 8 threads, AVX-512 sans bf16), 7,6 Go de RAM, pas de GPU,
pile Docker (Milvus, Mongo, API) déjà en route ≈ 1 Go. PyTorch 2.14 CPU, sentence-transformers 6.1.

**Protocole** (script exécuté dans le conteneur backend) : chargement du modèle, RAM du processus (VmRSS),
encodage de 4 phrases courtes en français, similarité cosinus, puis 8 chunks de ~400 mots.

| Modèle | Params | Dim. | Contexte | RAM après chargement | 4 phrases | 8 chunks ×400 mots |
|---|---|---|---|---|---|---|
| `Qwen/Qwen3-Embedding-0.6B` fp32 | 600 M | 1024 | 32 768 | **2,7 Go** | 35 s (8,7 s/phrase) | **182 s** |
| `Qwen/Qwen3-Embedding-0.6B` fp32, 8 threads | | | | | 14,5 s (3,6 s/phrase) | — |
| `Qwen/Qwen3-Embedding-0.6B` bf16 | 600 M | 1024 | 32 768 | 0,6 → 2,3 Go | 4,5 s (1,1 s/phrase) | 129 s |
| `intfloat/multilingual-e5-small` | 118 M | 384 | 512 | **1,0 Go** | **0,30 s (76 ms/phrase)** | **2,7 s** |
| `paraphrase-multilingual-MiniLM-L12-v2` | 118 M | 384 | **128** | 1,2 Go | 0,09 s (23 ms/phrase) | 1,4 s |

Pendant les mesures Qwen3, la machine utilisait 1,3 Go de swap (pression mémoire visible dans
`/proc/pressure/memory`) : la lenteur vient à la fois du calcul (600 M de paramètres sur CPU) et du swap.
Le bf16 n'est pas accéléré par ce CPU (pas d'instructions AVX-512 bf16).

## Qualité sur l'exemple

Similarité cosinus avec « La partie italienne commence par 1. e4 e5 2. Cf3 Cc6 3. Fc4, le fou vise f7 » :

| Phrase comparée | Qwen3 | e5-small (préfixes) | MiniLM-L12 |
|---|---|---|---|
| « L'ouverture italienne : le fou en c4 attaque f7 » (paraphrase) | 0,77 | 0,90 | 0,64 |
| « La défense sicilienne 1. e4 c5… » (même domaine, autre sujet) | 0,57 | 0,87 | 0,72 |
| « Tarte aux pommes… » (hors sujet) | 0,25 | 0,83 | 0,14 |

- **Qwen3** discrimine le mieux (écarts nets).
- **e5-small** a une plage de scores resserrée (propriété connue de la famille e5) mais **l'ordre est correct**,
  y compris pour une vraie question (« quelle est l'idée du fou en c4 dans l'italienne ? » classe la
  paraphrase en premier). Pour une recherche de top-k, c'est l'ordre qui compte. Les préfixes `query: ` /
  `passage: ` recommandés par les auteurs sont indispensables.
- **MiniLM-L12** classe la Sicilienne devant la paraphrase et tronque à 128 tokens : écarté.

## Décision

`EMBEDDING_MODEL=intfloat/multilingual-e5-small` par défaut : 1 Go de RAM, indexation de 100 chunks en
moins d'une minute, requête en < 0,1 s, multilingue (Wikichess est en français), 512 tokens de contexte
adaptés à des chunks de 200 à 300 mots.

`Qwen/Qwen3-Embedding-0.6B` (cité par l'énoncé) reste utilisable en changeant `EMBEDDING_MODEL` et en
vidant les préfixes, au prix de 2,7 Go de RAM et de plusieurs secondes par requête sur cette machine.
Sur un serveur avec GPU, ce serait le choix naturel.

## Reproduire

```bash
docker compose exec -T backend python scripts/bench_embedding.py intfloat/multilingual-e5-small fp32
```
