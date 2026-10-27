# Note de faisabilité : analyse vidéo (livrable 2)

- `NOTE.md` : texte de la note, source unique.
- `Note_faisabilite_analyse_video.pdf` : version à déposer (10 pages), à renommer selon la convention
  OpenClassrooms (`Nom_Prenom_2_Note_faisabilite_102026.pdf`).
- `figures/` : les 4 schémas, produits par `figures.py`.

Régénérer après une modification, depuis la racine du dépôt :

```bash
uv run --with matplotlib python docs/note_faisabilite/figures.py
uv run --with reportlab python docs/note_faisabilite/build_pdf.py
```

Le générateur lit un sous-ensemble de Markdown (titres, paragraphes, listes, tableaux, images, gras,
italique) et utilise les polices DejaVu du système (`/usr/share/fonts/truetype/dejavu`).
