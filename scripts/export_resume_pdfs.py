"""Export the five final Markdown resumes to readable PDFs for Djinni upload."""

from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


ROOT = Path(__file__).resolve().parents[1]
INPUTS = [
    ROOT / "docs/resumes/CV_AI_Engineer.md",
    ROOT / "docs/resumes/CV_Agentic_AI_Engineer.md",
    ROOT / "docs/resumes/CV_ML_Engineer.md",
    ROOT / "docs/resumes/CV_RAG_AI_Data_Engineer.md",
    ROOT / "docs/resumes/CV_AI_Platform_Inference.md",
]
OUTPUT = ROOT / "output/pdf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def clean(value: str) -> str:
    return (value.replace("\u2013", "-").replace("\u2014", "-").replace("\u2011", "-").replace("\u2019", "'").strip())


def paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    text = html.escape(clean(text), quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return Paragraph(text, style)


def build_pdf(source: Path, target: Path) -> None:
    pdfmetrics.registerFont(TTFont("DejaVu", FONT))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("ResumeTitle", parent=styles["Title"], fontName="DejaVu-Bold", fontSize=17, leading=21, textColor="#123b5d", spaceAfter=5))
    styles.add(ParagraphStyle("ResumeH2", parent=styles["Heading2"], fontName="DejaVu-Bold", fontSize=11.5, leading=14, textColor="#123b5d", spaceBefore=8, spaceAfter=3))
    styles.add(ParagraphStyle("ResumeH3", parent=styles["Heading3"], fontName="DejaVu-Bold", fontSize=9.8, leading=12, textColor="#1f4e79", spaceBefore=5, spaceAfter=2))
    styles.add(ParagraphStyle("ResumeBody", parent=styles["BodyText"], fontName="DejaVu", fontSize=8.2, leading=10.5, alignment=TA_LEFT, spaceAfter=3))
    styles.add(ParagraphStyle("ResumeBullet", parent=styles["BodyText"], fontName="DejaVu", fontSize=8.1, leading=10.2, leftIndent=10, firstLineIndent=-6, bulletIndent=1, spaceAfter=1.5))
    styles.add(ParagraphStyle("ResumeSmall", parent=styles["BodyText"], fontName="DejaVu", fontSize=7.4, leading=9, textColor="#444444", spaceAfter=2))

    target.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(target), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm, title=source.stem)
    story: list[object] = []
    lines = source.read_text(encoding="utf-8").splitlines()
    in_table = False
    for raw in lines:
        line = clean(raw)
        if not line:
            if story and not isinstance(story[-1], Spacer):
                story.append(Spacer(1, 2))
            continue
        if line.startswith("|"):
            if set(line.replace("|", "").replace("-", "").replace(":", "").strip()) == set():
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            text = "  |  ".join(cells)
            story.append(paragraph(text, styles["ResumeSmall"]))
            in_table = True
            continue
        if in_table:
            story.append(Spacer(1, 1))
            in_table = False
        if line.startswith("#### "):
            story.append(paragraph(line[5:], styles["ResumeH3"]))
        elif line.startswith("### "):
            story.append(paragraph(line[4:], styles["ResumeH3"]))
        elif line.startswith("## "):
            story.append(paragraph(line[3:], styles["ResumeH2"]))
        elif line.startswith("# "):
            story.append(paragraph(line[2:], styles["ResumeTitle"]))
        elif re.match(r"^[-*] ", line):
            text = html.escape(line[2:], quote=False)
            text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
            story.append(Paragraph(text, styles["ResumeBullet"], bulletText="-"))
        else:
            story.append(paragraph(line, styles["ResumeBody"]))

    def footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont("DejaVu", 7)
        canvas.setFillColorRGB(0.35, 0.35, 0.35)
        canvas.drawRightString(A4[0] - 16 * mm, 8 * mm, f"{source.stem}  |  page {canvas.getPageNumber()}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def main() -> None:
    for source in INPUTS:
        build_pdf(source, OUTPUT / f"{source.stem}.pdf")
    print(f"exported {len(INPUTS)} PDFs to {OUTPUT}")


if __name__ == "__main__":
    main()
