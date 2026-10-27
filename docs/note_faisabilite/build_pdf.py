"""Génère le PDF de la note à partir de NOTE.md (sous-ensemble de Markdown : titres, paragraphes,
listes, tableaux, images, gras, italique, code en ligne).

Usage, depuis la racine du dépôt :
    uv run --with matplotlib python docs/note_faisabilite/figures.py
    uv run --with reportlab python docs/note_faisabilite/build_pdf.py [sortie.pdf]
"""

import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.doctemplate import BaseDocTemplate, PageTemplate
from reportlab.platypus.frames import Frame
from reportlab.platypus.tableofcontents import TableOfContents

HERE = Path(__file__).parent
SOURCE = HERE / "NOTE.md"
DEFAULT_OUT = HERE / "Note_faisabilite_analyse_video.pdf"

# ---------------------------------------------------------------- polices (accents, ≥, →, « »)
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
pdfmetrics.registerFont(TTFont("Sans", FONT_DIR / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", FONT_DIR / "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Oblique", FONT_DIR / "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("Sans-BoldOblique", FONT_DIR / "DejaVuSans-BoldOblique.ttf"))
pdfmetrics.registerFont(TTFont("Mono", FONT_DIR / "DejaVuSansMono.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Oblique",
                              boldItalic="Sans-BoldOblique")

ACCENT = colors.HexColor("#2f6f4e")
INK = colors.HexColor("#1f2933")
MUTED = colors.HexColor("#52606d")
RULE = colors.HexColor("#cbd2d9")
HEAD_BG = colors.HexColor("#e3f1e8")

S = {
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9.2, leading=12.7, textColor=INK,
                           alignment=TA_JUSTIFY, spaceAfter=4.5),
    "item": ParagraphStyle("item", fontName="Sans", fontSize=9.2, leading=12.4, textColor=INK,
                           alignment=TA_LEFT, spaceAfter=2.5),
    "h1": ParagraphStyle("h1", fontName="Sans-Bold", fontSize=14.5, leading=18, textColor=ACCENT,
                         spaceBefore=12, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Sans-Bold", fontSize=11, leading=14, textColor=INK,
                         spaceBefore=8, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8.1, leading=10.4, textColor=INK),
    "cellh": ParagraphStyle("cellh", fontName="Sans-Bold", fontSize=8.1, leading=10.4, textColor=INK),
    "caption": ParagraphStyle("caption", fontName="Sans-Oblique", fontSize=8.2, leading=10.5,
                              textColor=MUTED, alignment=TA_CENTER, spaceBefore=3, spaceAfter=9),
    "title": ParagraphStyle("title", fontName="Sans-Bold", fontSize=22, leading=28, textColor=INK,
                            alignment=TA_CENTER),
    "subtitle": ParagraphStyle("subtitle", fontName="Sans", fontSize=11, leading=16, textColor=MUTED,
                               alignment=TA_CENTER),
    "small": ParagraphStyle("small", fontName="Sans", fontSize=7.8, leading=10.2, textColor=INK,
                            alignment=TA_LEFT, spaceAfter=1.5),
    "toc1": ParagraphStyle("toc1", fontName="Sans", fontSize=10, leading=15, textColor=INK),
    "toc2": ParagraphStyle("toc2", fontName="Sans", fontSize=8.8, leading=12, leftIndent=14,
                           textColor=MUTED),
}


def inline(text: str) -> str:
    """Markdown en ligne → balises reportlab (après échappement XML)."""
    t = escape(text)
    t = re.sub(r"(https?://[^\s<]+[^\s<.,;)])", r'<link href="\1" color="#2f6f4e">\1</link>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r'<font name="Mono" size="8.6">\1</font>', t)
    return t


class NoteDoc(BaseDocTemplate):
    def __init__(self, path, title):
        super().__init__(str(path), pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm,
                         topMargin=2.0 * cm, bottomMargin=1.9 * cm, title=title,
                         author="Chess Opening Agent – POC FFE", subject="Livrable 2 : note de faisabilité")
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=self._decor)])
        self.short_title = title

    def _decor(self, canvas, doc):
        if doc.page == 1:
            return
        canvas.saveState()
        canvas.setFont("Sans", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(doc.leftMargin, A4[1] - 1.25 * cm, self.short_title)
        canvas.drawRightString(A4[0] - doc.rightMargin, 1.1 * cm, f"{doc.page}")
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.5)
        canvas.line(doc.leftMargin, A4[1] - 1.4 * cm, A4[0] - doc.rightMargin, A4[1] - 1.4 * cm)
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("h1", "h2"):
            level = 0 if flowable.style.name == "h1" else 1
            text = flowable.getPlainText()
            key = f"h{id(flowable)}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level)
            if level == 0:  # sommaire limité aux sections : il tient sur la page de titre
                self.notify("TOCEntry", (level, text, self.page, key))


def table(rows: list[list[str]], width: float):
    header, body = rows[0], rows[1:]
    ncol = len(header)
    # Largeurs : proportionnelles à la longueur moyenne du texte de chaque colonne, bornées
    lengths = [max(6, sum(len(r[i]) for r in rows) / len(rows)) for i in range(ncol)]
    total = sum(lengths)
    widths = [max(0.17 if ncol > 2 else 0.3, min(0.62, l / total)) * width for l in lengths]
    scale = width / sum(widths)
    widths = [w * scale for w in widths]
    data = [[Paragraph(inline(c), S["cellh"]) for c in header]]
    data += [[Paragraph(inline(c), S["cell"]) for c in r] for r in body]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    for i, r in enumerate(body, start=1):  # lignes de total en gras sur fond léger
        if r[0].startswith("**"):
            style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f5f2ec")))
    t.setStyle(TableStyle(style))
    return t


def figure(path: Path, caption: str, width: float):
    img = Image(str(path))
    ratio = img.imageHeight / img.imageWidth
    w = min(width, 8.2 * cm / ratio)  # hauteur bornée à 8,2 cm
    img.drawWidth, img.drawHeight = w, w * ratio
    return KeepTogether([img, Paragraph(inline(caption), S["caption"])])


def parse(md: str, width: float):
    lines = md.splitlines()
    title = lines[0].lstrip("# ").strip()
    subtitle = lines[2].strip()
    story = [
        Spacer(1, 3.0 * cm),
        Paragraph(escape(title), S["title"]),
        Spacer(1, 0.5 * cm),
        Paragraph(escape(subtitle).replace(" · ", "<br/>"), S["subtitle"]),
        Spacer(1, 2.4 * cm),
        Paragraph("Sommaire", S["h1"].clone("tochead")),
    ]
    toc = TableOfContents()
    toc.levelStyles = [S["toc1"], S["toc2"]]
    story += [toc, PageBreak()]

    i, para, section = 3, [], ""

    def flush():
        if para:
            story.append(Paragraph(inline(" ".join(para)), S["body"]))
            para.clear()

    while i < len(lines):
        line = lines[i]
        if not line.strip():
            flush()
        elif line.startswith("### "):
            flush()
            story += [CondPageBreak(3 * cm), Paragraph(inline(line[4:]), S["h2"])]
        elif line.startswith("## "):
            flush()
            section = line[3:].strip()
            story += [CondPageBreak(3.5 * cm), Paragraph(inline(line[3:]), S["h1"])]
        elif m := re.match(r"!\[(.+?)\]\((.+?)\)", line):
            flush()
            story.append(figure(HERE / m.group(2), m.group(1), width))
        elif line.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            story += [table(rows, width), Spacer(1, 7)]
            continue
        elif re.match(r"^(- |\d+\. )", line):
            flush()
            numbered = bool(re.match(r"^\d+\. ", line))
            items = []
            while i < len(lines) and re.match(r"^(- |\d+\. )", lines[i]):
                text = re.sub(r"^(- |\d+\. )", "", lines[i])
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip():
                    text += " " + lines[i].strip()
                    i += 1
                style = S["small"] if section == "Sources" else S["item"]
                items.append(ListItem(Paragraph(inline(text), style), leftIndent=14))
            story.append(ListFlowable(items, bulletType="1" if numbered else "bullet",
                                      start="1" if numbered else "•",
                                      bulletFontName="Sans", bulletFontSize=8.5, leftIndent=14,
                                      bulletColor=ACCENT, spaceAfter=4))
            continue
        else:
            para.append(line.strip())
        i += 1
    flush()
    return title, story


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    md = SOURCE.read_text(encoding="utf-8")
    probe = NoteDoc(out, "")
    title, story = parse(md, probe.width)
    doc = NoteDoc(out, "Analyse vidéo des positions d'échecs – étude de faisabilité")
    doc.multiBuild(story)
    print(f"écrit {out} ({doc.page} pages)")


if __name__ == "__main__":
    main()
