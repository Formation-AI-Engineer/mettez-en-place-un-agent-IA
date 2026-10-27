"""Schémas de la note de faisabilité (PNG dans figures/).

Usage : uv run --with matplotlib python docs/note_faisabilite/figures.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).parent / "figures"
OUT.mkdir(exist_ok=True)

# Palette sobre, lisible imprimée en niveaux de gris
INK = "#1f2933"
MUTED = "#52606d"
FRONT = "#e3f1e8"  # vert pâle : interface
API = "#e6eefb"  # bleu pâle : API / agent
DATA = "#fdf1dc"  # sable : stockage
EXT = "#f3e8f8"  # mauve pâle : services externes
NEW = "#fde4e1"  # rose pâle : briques nouvelles du système vidéo
EDGE = "#3e4c59"


def canvas(w: float, h: float):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100 * h / w)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title, body="", color=API, size=7.5, dashed=False):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.4,rounding_size=1.2",
        linewidth=0.9,
        edgecolor=EDGE,
        facecolor=color,
        linestyle="--" if dashed else "-",
    )
    ax.add_patch(patch)
    if body:
        ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=size, weight="bold", color=INK)
        ax.text(x + w / 2, y + h - 1.6 - size * 0.42, body, ha="center", va="top", fontsize=size - 1.3,
                color=MUTED, linespacing=1.25)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=size, weight="bold", color=INK)


def zone(ax, x, y, w, h, label):
    patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.5", linewidth=0.8,
                           edgecolor="#9aa5b1", facecolor="none", linestyle=(0, (4, 3)))
    ax.add_patch(patch)
    ax.text(x + 1, y + h - 0.6, label, ha="left", va="top", fontsize=7, style="italic", color=MUTED)


def arrow(ax, p1, p2, label="", both=False, curve=0.0, size=6.2, dashed=False):
    a = FancyArrowPatch(p1, p2, arrowstyle="<|-|>" if both else "-|>", mutation_scale=8, linewidth=0.9,
                        color=EDGE, connectionstyle=f"arc3,rad={curve}", linestyle="--" if dashed else "-")
    ax.add_patch(a)
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(mx, my + 0.9, label, ha="center", va="bottom", fontsize=size, color=MUTED,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.6))


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)
    print("écrit", OUT / name)


# ---------------------------------------------------------------- Figure 1 : POC actuel
def fig_poc():
    fig, ax = canvas(10, 5.6)
    ax.set_ylim(-8, 56)  # marge basse : les boîtes MongoDB / Milvus et leurs légendes sont sous y = 0
    box(ax, 1, 33, 17, 15, "Navigateur", "Angular 21\nngx-chess-board\nstore à signaux", FRONT)
    box(ax, 23, 36, 11, 9, "nginx", "fichiers statiques\nproxy /api", FRONT, size=7)
    zone(ax, 38, 8, 37, 47, "conteneur backend")
    box(ax, 40, 43, 33, 9, "FastAPI  /api/v1", "/moves  /evaluate  /vector-search\n/videos  /agent/analyze", API)
    box(ax, 40, 10, 33, 30, "", "", API)
    ax.text(56.5, 38.6, "Agent LangGraph", ha="center", va="top", fontsize=7.5, weight="bold", color=INK)
    nodes = [("analyse_position", 50.5, 33.5), ("coups_theoriques", 50.5, 28.0)]
    for n, x, y in nodes:
        ax.text(x + 6, y, n, ha="center", va="center", fontsize=6.3, color=INK,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=EDGE, linewidth=0.6))
    ax.text(47, 21.5, "contexte_rag", ha="center", va="center", fontsize=6.3,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=EDGE, linewidth=0.6))
    ax.text(57, 17.8, "evaluation_stockfish", ha="center", va="center", fontsize=6.3,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=EDGE, linewidth=0.6))
    ax.text(67.5, 21.5, "videos", ha="center", va="center", fontsize=6.3,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=EDGE, linewidth=0.6))
    ax.text(56.5, 12.6, "redaction (LLM)", ha="center", va="center", fontsize=6.3,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=EDGE, linewidth=0.6))
    for p1, p2 in [((56.5, 32.2), (56.5, 29.3)), ((54, 26.8), (48.5, 22.8)), ((57, 26.8), (57, 19.1)),
                   ((60, 26.8), (66.5, 22.8)), ((48, 20.2), (54, 13.9)), ((57, 16.5), (56.5, 13.9)),
                   ((66.5, 20.2), (59.5, 13.9))]:
        arrow(ax, p1, p2)
    ax.text(41, 25.2, "en théorie", fontsize=5.6, color=MUTED, style="italic")
    ax.text(57.6, 23.0, "hors\nthéorie", fontsize=5.6, color=MUTED, style="italic")
    ax.text(64.5, 25.6, "en parallèle", fontsize=5.6, color=MUTED, style="italic")

    box(ax, 80, 46, 19, 8, "Lichess", "explorer /masters", EXT, size=7)
    box(ax, 80, 36, 19, 8, "YouTube Data API", "search + videos", EXT, size=7)
    box(ax, 80, 26, 19, 8, "Groq (LLM)", "qwen3.8-27b", EXT, size=7)
    box(ax, 80, 16, 19, 8, "Stockfish", "moteur local", API, size=7)
    box(ax, 40, 0, 15, 6.5, "MongoDB", "", DATA, size=7)
    box(ax, 58, 0, 15, 6.5, "Milvus", "", DATA, size=7)
    ax.text(47.5, -2.3, "cache Lichess / YouTube,\narticles Wikichess", ha="center", va="top", fontsize=5.6,
            color=MUTED)
    ax.text(65.5, -2.3, "15 extraits Wikichess\nvectorisés (e5-small)", ha="center", va="top", fontsize=5.6,
            color=MUTED)

    arrow(ax, (18, 40.5), (23, 40.5), both=True)
    arrow(ax, (34, 40.5), (40, 46), "JSON")
    arrow(ax, (56.5, 43), (56.5, 40))
    for y in (50, 40, 30, 20):
        arrow(ax, (73, min(max(y - 2, 14), 38)), (80, y))
    arrow(ax, (47.5, 10), (47.5, 6.5), both=True)
    arrow(ax, (65.5, 10), (65.5, 6.5), both=True)
    ax.text(1, 27, "docker compose : 6 conteneurs\n(backend, frontend, mongo,\nmilvus, etcd, minio)",
            fontsize=6.3, color=MUTED, va="top")
    save(fig, "fig1_poc.png")


# ---------------------------------------------------------------- Figure 2 : architecture cible MCP
def fig_cible():
    fig, ax = canvas(10, 7.4)
    # Chaîne en ligne (haut)
    zone(ax, 0.5, 44, 99, 29, "1. Requête en ligne : « quelle vidéo explique cette position ? »")
    box(ax, 2, 50, 15, 17, "Front Angular", "échiquier\nlecteur YouTube\nintégré (start=t)", FRONT)
    box(ax, 22, 50, 22, 17, "Backend FastAPI", "agent LangGraph\nnœud videos =\nclient MCP\n(langchain-mcp-adapters)", API)
    box(ax, 51, 49, 25, 19, "Serveur MCP « chess-video »", "FastMCP, Streamable HTTP\noutils :\nfind_video_moments(fen)\nget_moment(id)\nindex_video(uri)  [tâche]", NEW)
    box(ax, 81, 59, 17, 9, "YouTube Data API", "repli : recherche\npar nom d'ouverture", EXT, size=7)
    box(ax, 81, 47, 17, 9, "Autres clients MCP", "Claude, IDE,\noutils FFE", EXT, size=7, dashed=True)
    arrow(ax, (17, 58.5), (22, 58.5), "FEN", both=True)
    arrow(ax, (44, 58.5), (51, 58.5), "JSON-RPC\nOAuth 2.1", both=True)
    arrow(ax, (76, 63), (81, 63))
    arrow(ax, (81, 51.5), (76, 54), dashed=True)

    # Données partagées (milieu)
    box(ax, 2, 31, 18, 9, "Stockage objet", "vidéos sous licence\n+ images clés", DATA, size=7)
    box(ax, 60, 31, 24, 9, "MongoDB  video_positions", "fen · video_id · t_début · t_fin\nconfiance · source (2D/3D)", DATA, size=7)
    arrow(ax, (70, 49), (72, 40), "lecture index")

    # Chaîne d'indexation (bas)
    zone(ax, 0.5, 0.5, 99, 27, "2. Chaîne d'indexation hors ligne (une fois par vidéo, GPU à la demande)")
    box(ax, 2, 6, 14, 15, "Sources sous licence", "FFE, créateurs\npartenaires\n(accord écrit)", NEW, size=7)
    box(ax, 19.5, 6, 14, 15, "File de tâches", "Redis + workers\nreprise sur erreur", API, size=7)
    box(ax, 37, 6, 14, 15, "Worker CPU", "ffmpeg 2 img/s\ndédoublonnage\n(hachage perceptuel)", API, size=7)
    box(ax, 54.5, 6, 14, 15, "Worker GPU", "détection échiquier\n2D / 3D\nboard-to-FEN", NEW, size=7)
    box(ax, 72, 6, 12.5, 15, "Validation", "python-chess\nlissage par\ncoups légaux", API, size=7)
    box(ax, 87, 6, 11.5, 15, "Revue humaine", "faible\nconfiance\n(< seuil)", FRONT, size=7, dashed=True)
    for x1, x2 in [(16, 19.5), (33.5, 37), (51, 54.5), (68.5, 72), (84.5, 87)]:
        arrow(ax, (x1, 13.5), (x2, 13.5))
    arrow(ax, (9, 21), (9, 31), "dépôt")
    arrow(ax, (78, 21), (75, 31), "écriture index")
    arrow(ax, (55, 49), (28, 21), dashed=True)
    ax.text(33, 30.5, "index_video :\nmise en file\n(tâche longue)", fontsize=5.8, color=MUTED, ha="center")
    save(fig, "fig2_cible_mcp.png")


# ---------------------------------------------------------------- Figure 3 : entonnoir de traitement
def fig_pipeline():
    fig, ax = canvas(10, 2.05)
    steps = [
        ("1 h de vidéo", "source 720p\n≈ 1,6 Go", NEW),
        ("7 200 images", "échantillonnage\n2 images / s", API),
        ("≈ 1 000 images", "dédoublonnage :\nl'échiquier change\npeu entre 2 images", API),
        ("≈ 700 images", "échiquier détecté\n(2D ou 3D)", NEW),
        ("700 FEN brutes", "board-to-FEN\n+ score de confiance", NEW),
        ("≈ 100 positions", "lissage : suite de\ncoups légaux, plages\nde temps fusionnées", API),
        ("index", "fen → (vidéo, t)", DATA),
    ]
    w, gap = 12.2, 2.2
    for i, (t, b, c) in enumerate(steps):
        x = 0.5 + i * (w + gap)
        box(ax, x, 6, w, 13, t, b, c, size=7.2)
        if i:
            arrow(ax, (x - gap, 12.5), (x, 12.5))
    ax.text(50, 1.2, "Ordres de grandeur pour une vidéo pédagogique d'une heure (hypothèses de la section 6)",
            ha="center", fontsize=6.4, color=MUTED, style="italic")
    save(fig, "fig3_pipeline.png")


# ---------------------------------------------------------------- Figure 4 : feuille de route
def fig_roadmap():
    fig, ax = plt.subplots(figsize=(10, 3.0), dpi=200)
    phases = [
        ("Phase 0 · Cadrage juridique et partenariats", 0, 2, FRONT, "4 j"),
        ("Phase 1 · Chapitres YouTube (gain rapide)", 1, 2, API, "5 j"),
        ("Phase 2 · MVP échiquiers 2D + serveur MCP", 3, 7, NEW, "30 j"),
        ("Phase 3 · Échiquiers physiques (3D)", 10, 4, NEW, "18 j"),
        ("Phase 4 · Industrialisation", 14, 3, API, "13 j"),
    ]
    for i, (label, start, dur, color, jours) in enumerate(phases):
        y = len(phases) - i
        ax.barh(y, dur, left=start, height=0.55, color=color, edgecolor=EDGE, linewidth=0.8)
        ax.text(start + dur + 0.15, y, jours, va="center", fontsize=7, color=MUTED)
        ax.text(-0.3, y, label, va="center", ha="right", fontsize=7.5, color=INK)
    for x, txt in [(3, "Go / no-go 1\naccord de licence"), (10, "Go / no-go 2\n≥ 95 % de FEN exactes\nsur le jeu de test 2D")]:
        ax.axvline(x, color="#b23b3b", linewidth=0.8, linestyle="--")
        ax.text(x + 0.1, 5.75, txt, fontsize=6.2, color="#b23b3b", va="top")
    ax.set_xlim(0, 17.5)
    ax.set_ylim(0.4, 6.3)
    ax.set_yticks([])
    ax.set_xticks(range(0, 18, 1))
    ax.set_xlabel("semaines (1 développeur, phases 0 et 1 en parallèle)", fontsize=7, color=MUTED)
    ax.tick_params(axis="x", labelsize=6.5, colors=MUTED)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    save(fig, "fig4_roadmap.png")


if __name__ == "__main__":
    fig_poc()
    fig_cible()
    fig_pipeline()
    fig_roadmap()
