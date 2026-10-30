"""Remplit la fiche d'auto-évaluation de l'énoncé (cases et colonne « Notes »).

Depuis la racine du dépôt :

    uv run --with pypdf --with reportlab python docs/auto_evaluation/remplir_fiche.py

Le PDF produit reste éditable. Le formulaire d'origine n'a qu'un champ pour les deux cellules « Notes » de la
page 3 : il est scindé en deux champs, sinon le même texte s'afficherait dans les deux.
"""

from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, NameObject, NumberObject, TextStringObject
from reportlab.pdfbase.pdfmetrics import stringWidth

RACINE = Path(__file__).resolve().parents[2]
SORTIE = Path(__file__).with_name("Fiche_auto_evaluation.pdf")

TAILLE = 6.8  # corps des notes, en points
LARGEUR = 122  # largeur utile d'une cellule « Notes », en points

# Cases laissées vides : l'une n'est pas atteinte aujourd'hui, les autres relèvent d'un avis personnel.
# Retirer un nom de cette liste et relancer le script coche la case.
NON_COCHEES = {
    "Mon application est accessible depuis lextérieur",
    "Je suis satisfait de la pertinence des réponses de lagent",
    "Je suis satisfait de lexpérience utilisateur",
    "Je suis en capacité de présenter mes livrables den démontrer la",
}

NOTES = {
    "fill_1": """\
GRAPHE : 6 nœuds, 2 arêtes conditionnelles, vidéos en parallèle. Le code choisit le chemin (Lichess, puis RAG ou Stockfish) et le LLM rédige seulement : un modèle testé déformait la FEN passée en argument d'outil. À discuter : est-ce le sens attendu de « choisit des outils » ?

QUALITÉ : 131 tests backend, 38 front, ruff propre (30/10/2026). Routes fines, logique dans services/.

RAG : 15 pages, 15 chunks, e5-small choisi par mesure (Qwen3 : 2,7 Go et 3 à 9 s par phrase). Pertinence limitée : 3 questions sur 7 en tête, French Defense sort derrière la Scandinave. D'où la recherche par FEN puis ECO, le vecteur en dernier. À discuter : est-ce encore le RAG attendu ?

LLM : Groq gratuit. Coups fournis par les outils, mais pas de contrôle automatique des coups cités.

STOCKFISH : /evaluate accepte toute position ; dans l'agent, appelé hors théorie seulement, comme le demande l'énoncé.

ERREURS : timeouts, 401, 429, quota YouTube ; panne externe = réponse 200 avec le champ erreurs.

DOCKER : pile saine en 86 s depuis zéro, volumes vérifiés le 23/10. Compose orienté développement (reload, root). Pages Wikichess hors Git : un clone frais doit refaire leur enregistrement.""",
    "fill_2": """\
EXTÉRIEUR : non atteint. Ports publiés sur 0.0.0.0 ; OK depuis Windows en localhost, mais refusé sur l'IP Wi-Fi (test du 30/10), à cause du NAT de WSL2. À corriger avant une démo sur un autre poste (portproxy et pare-feu, voir BILAN_MENTOR.md).

ANGULAR : signaux, OnPush, anti-rebond 500 ms et une seule analyse en vol. États de chargement et erreurs 422 / 503 gérés. Analyse complète de 3 à 10 s, jusqu'à 60 s pour la première après redémarrage (chargement du modèle).""",
    "fill_3": """\
Note de 10 pages. Partis pris à valider :
- 2D d'abord : le 3D reste de la recherche (fenify-3D : 85 % par case sur vidéo réelle) ;
- juridique avant technique : l'API YouTube interdit le stockage, d'où un catalogue sous licence ;
- MCP justifié par la réutilisation : pour notre seul agent, une route REST suffirait.

COÛTS : 70 j, environ 46 k€ (MVP 2D : 25 k€), moins de 100 €/mois hors maintenance. Hypothèses : TJM 500 €, prix Scaleway d'octobre 2026, jours estimés sans retour d'expérience. À challenger.""",
}


def replier(texte: str) -> str:
    """Coupe le texte à la largeur de la cellule : l'aperçu généré ne replie pas les lignes."""
    lignes = []
    for paragraphe in texte.split("\n"):
        ligne = ""
        for mot in paragraphe.split():
            essai = f"{ligne} {mot}".strip()
            if stringWidth(essai, "Helvetica", TAILLE) > LARGEUR:
                lignes.append(ligne)
                ligne = mot
            else:
                ligne = essai
        lignes.append(ligne)
    return "\n".join(lignes)


def scinder_fill_2(writer: PdfWriter) -> None:
    """Fait des deux cellules de la page 3 deux champs indépendants : fill_2 en haut, fill_3 en bas."""
    champs = writer._root_object["/AcroForm"]["/Fields"]
    parent_ref = next(c for c in champs if c.get_object().get("/T") == "fill_2")
    parent = parent_ref.get_object()
    enfants = sorted(parent["/Kids"], key=lambda k: -float(k.get_object()["/Rect"][1]))
    champs.remove(parent_ref)
    for nom, ref in zip(("fill_2", "fill_3"), enfants, strict=True):
        enfant = ref.get_object()
        del enfant[NameObject("/Parent")]
        enfant[NameObject("/T")] = TextStringObject(nom)
        enfant[NameObject("/FT")] = NameObject("/Tx")
        enfant[NameObject("/Ff")] = NumberObject(4096)  # multiligne
        enfant[NameObject("/DA")] = TextStringObject("/Helv 0 Tf 0 g")
        champs.append(ref)


def main() -> None:
    source = next((RACINE / "docs" / "enonce").glob("P13*"))
    writer = PdfWriter(clone_from=PdfReader(source))
    scinder_fill_2(writer)

    cases = {
        a.get_object()["/T"]
        for page in writer.pages
        for a in page.get("/Annots", ArrayObject())
        if a.get_object().get("/FT") == "/Btn"
    }
    inconnues = NON_COCHEES - cases
    if inconnues:
        raise SystemExit(f"cases inconnues : {inconnues}")

    valeurs = {nom: "/On" for nom in cases - NON_COCHEES}
    valeurs |= {nom: replier(texte) for nom, texte in NOTES.items()}
    for page in writer.pages:
        for annot in page.get("/Annots", ArrayObject()):
            annot = annot.get_object()
            if annot.get("/T") in NOTES:
                annot[NameObject("/DA")] = TextStringObject(f"/Helv {TAILLE} Tf 0 g")
        writer.update_page_form_field_values(page, valeurs, auto_regenerate=False)

    writer.write(SORTIE)
    print(f"écrit {SORTIE} : {len(cases) - len(NON_COCHEES)}/{len(cases)} cases cochées")


if __name__ == "__main__":
    main()
