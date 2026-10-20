"""Test de charge du modèle d'embedding : RAM, temps de chargement, vitesse, dimension, cohérence."""

import sys
import time

import torch


def rss_mb() -> float:
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS"):
                return int(line.split()[1]) / 1024
    return 0.0


model_name = sys.argv[1]
dtype = {"fp32": torch.float32, "bf16": torch.bfloat16}[sys.argv[2] if len(sys.argv) > 2 else "fp32"]
print(f"modèle : {model_name}  dtype : {dtype}  threads torch : {torch.get_num_threads()}")
print(f"RAM avant : {rss_mb():.0f} Mo")

from sentence_transformers import SentenceTransformer  # noqa: E402

t = time.time()
model = SentenceTransformer(model_name, device="cpu", model_kwargs={"torch_dtype": dtype})
print(f"chargement : {time.time() - t:.1f} s   RAM après chargement : {rss_mb():.0f} Mo")
print(f"dimension : {model.get_sentence_embedding_dimension()}   longueur max : {model.max_seq_length}")

phrases = [
    "La partie italienne commence par 1. e4 e5 2. Cf3 Cc6 3. Fc4, le fou vise le point f7.",
    "L'ouverture italienne : les Blancs développent le fou en c4 pour attaquer f7.",
    "La défense sicilienne 1. e4 c5 est l'ouverture la plus jouée contre 1. e4.",
    "Pour préparer une tarte aux pommes, il faut une pâte brisée et des pommes.",
]
t = time.time()
emb = model.encode(phrases, normalize_embeddings=True)
dt = time.time() - t
print(f"encodage de {len(phrases)} phrases : {dt:.2f} s ({dt / len(phrases) * 1000:.0f} ms/phrase)")
print(f"RAM après encodage : {rss_mb():.0f} Mo")

sim = emb @ emb.T
print("similarités (cosinus) par rapport à la phrase 1 :")
for i, p in enumerate(phrases):
    print(f"  {sim[0][i]:.3f}  {p[:60]}")

# Un chunk de taille réaliste (≈ 300 mots)
chunk = " ".join(["Le gambit du roi est une ouverture ancienne et agressive."] * 40)
t = time.time()
model.encode([chunk] * 8, batch_size=8)
print(f"8 chunks de ~{len(chunk.split())} mots : {time.time() - t:.2f} s")
print(f"RAM finale : {rss_mb():.0f} Mo")
