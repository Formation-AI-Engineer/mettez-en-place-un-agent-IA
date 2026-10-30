"""Construit l'archive à déposer sur OpenClassrooms dans `livrables/` (dossier ignoré par Git).

Convention de l'énoncé : archive `Titre_du_projet_nom_prenom`, fichiers
`Nom_Prenom_n° du livrable_nom du livrable_date de démarrage du projet`.

    python docs/auto_evaluation/preparer_livrables.py
"""

import shutil
import zipfile
from pathlib import Path

NOM = "Camara_Lamine"
DEMARRAGE = "102026"  # mmaaaa : projet démarré le 18 octobre 2026
DEPOT = "https://github.com/Formation-AI-Engineer/mettez-en-place-un-agent-IA"

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "livrables"


def main() -> None:
    shutil.rmtree(SORTIE, ignore_errors=True)
    SORTIE.mkdir()

    (SORTIE / f"{NOM}_1_Lien-Git_{DEMARRAGE}.txt").write_text(f"{DEPOT}\n", encoding="utf-8")
    for numero, nom, source in (
        (2, "Note_faisabilite", RACINE / "docs/note_faisabilite/Note_faisabilite_analyse_video.pdf"),
        (3, "Fiche_auto-evaluation", RACINE / "docs/auto_evaluation/Fiche_auto_evaluation.pdf"),
    ):
        shutil.copy(source, SORTIE / f"{NOM}_{numero}_{nom}_{DEMARRAGE}.pdf")

    fichiers = sorted(SORTIE.iterdir())
    archive = SORTIE / f"Mettez_en_place_un_agent_IA_{NOM}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for fichier in fichiers:
            z.write(fichier, fichier.name)
    print(f"écrit {archive} : {[f.name for f in fichiers]}")


if __name__ == "__main__":
    main()
