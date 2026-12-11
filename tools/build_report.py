"""Regenerate the editable DOCX and PDF from docs/Project_Report.md."""
from pathlib import Path
import re
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "Project_Report.md"
DOCX_OUT = ROOT / "docs" / "Project_Report.docx"
PDF_OUT = ROOT / "docs" / "Project_Report.pdf"


def clean_md(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    text = text.replace("**", "").replace("`", "")
    return re.sub(r"(?<!\*)\*(?!\*)(.*?)\*(?!\*)", r"\1", text).strip()


def parse_blocks(lines):
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        if line.startswith("|"):
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                row = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in row):
                    rows.append(row)
                index += 1
            yield "table", rows
            continue
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            yield "heading", (level, line[level:].strip())
            index += 1
            continue
        if re.match(r"^\d+\.\s", line):
            yield "number", re.sub(r"^\d+\.\s", "", line)
            index += 1
            continue
        if line.startswith("- "):
            yield "bullet", line[2:]
            index += 1
            continue
        paragraph = [line]
        index += 1
        while index < len(lines):
            next_line = lines[index].strip()
            if (not next_line or next_line.startswith(("#", "|", "- "))
                    or re.match(r"^\d+\.\s", next_line)):
                break
            paragraph.append(next_line)
            index += 1
        yield "paragraph", " ".join(paragraph)


def build_docx(blocks):
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(.7)
    section.bottom_margin = Inches(.7)
    section.left_margin = Inches(.8)
    section.right_margin = Inches(.8)
    normal = document.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(6)
    for name, size, color in (("Heading 1", 18, "17324D"),
                              ("Heading 2", 14, "24566B"),
                              ("Heading 3", 11, "24566B")):
        style = document.styles[name]
        style.font.name = "Aptos Display"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
    title = document.styles["Title"]
    title.font.name = "Aptos Display"
    title.font.size = Pt(26)
    title.font.color.rgb = RGBColor.from_string("17324D")
    for border in title.element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")

    for kind, data in blocks:
        if kind == "heading":
            level, value = data
            if level == 2 and value.startswith("9. Team roles"):
                document.add_page_break()
            style = "Title" if level == 1 else f"Heading {min(level - 1, 3)}"
            paragraph = document.add_paragraph(clean_md(value), style=style)
            if value == "Minimax, Alpha-Beta Pruning, and Heuristic Evaluation":
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind in ("paragraph", "number", "bullet"):
            style = "List Number" if kind == "number" else "List Bullet" if kind == "bullet" else "Normal"
            document.add_paragraph(clean_md(data), style=style)
        elif kind == "table":
            table = document.add_table(rows=0, cols=len(data[0]))
            table.style = "Light Shading Accent 1"
            for row in data:
                cells = table.add_row().cells
                for cell, value in zip(cells, row):
                    cell.text = clean_md(value)
                    for paragraph in cell.paragraphs:
                        paragraph.paragraph_format.space_after = Pt(2)
                        for run in paragraph.runs:
                            run.font.size = Pt(8)
            document.add_paragraph()
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("Intelligent Gomoku Player - Course Project").font.size = Pt(8)
    document.save(DOCX_OUT)


def build_pdf(blocks):
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"],
                              fontName="Helvetica-Bold", fontSize=23, leading=28,
                              textColor=colors.HexColor("#17324D"), alignment=1, spaceAfter=10))
    styles.add(ParagraphStyle(name="Subtitle", parent=styles["Heading2"],
                              fontName="Helvetica", fontSize=13, leading=17,
                              textColor=colors.HexColor("#24566B"), alignment=1, spaceAfter=18))
    styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontSize=16,
                              leading=20, textColor=colors.HexColor("#17324D"),
                              spaceBefore=12, spaceAfter=6, keepWithNext=True))
    styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontSize=12.5,
                              leading=16, textColor=colors.HexColor("#24566B"),
                              spaceBefore=9, spaceAfter=4, keepWithNext=True))
    styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"],
                              fontSize=9, leading=12, spaceAfter=6))
    styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"],
                              fontSize=7.6, leading=9.2, spaceAfter=3))
    story = []
    first_title = True
    number = 0
    for kind, data in blocks:
        if kind == "heading":
            level, value = data
            if level == 2 and value.startswith("9. Team roles"):
                story.append(PageBreak())
            if level == 1 and first_title:
                story.append(Paragraph(escape(clean_md(value)), styles["ReportTitle"]))
                first_title = False
            elif level == 1 and value.startswith("Minimax,"):
                story.append(Paragraph(escape(clean_md(value)), styles["Subtitle"]))
            else:
                story.append(Paragraph(escape(clean_md(value)), styles["H1x" if level == 2 else "H2x"]))
            number = 0
        elif kind in ("paragraph", "number", "bullet"):
            if kind == "number":
                number += 1
                text = f"{number}. {clean_md(data)}"
            elif kind == "bullet":
                number = 0
                text = f"- {clean_md(data)}"
            else:
                number = 0
                text = clean_md(data)
            story.append(Paragraph(escape(text), styles["Bodyx"]))
        elif kind == "table":
            number = 0
            rows = [[Paragraph(escape(clean_md(cell)), styles["Smallx"]) for cell in row]
                    for row in data]
            avail = A4[0] - 38 * mm
            widths = [avail / len(rows[0])] * len(rows[0])
            table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#bcc8ce")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#f1f5f6")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.extend((table, Spacer(1, 7)))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d3dde1"))
        canvas.line(19 * mm, 14 * mm, A4[0] - 19 * mm, 14 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#647780"))
        canvas.drawString(19 * mm, 9 * mm, "Intelligent Gomoku Player - Course Project")
        canvas.drawRightString(A4[0] - 19 * mm, 9 * mm, f"Page {doc.page}")
        canvas.restoreState()

    SimpleDocTemplate(str(PDF_OUT), pagesize=A4, rightMargin=19 * mm,
                      leftMargin=19 * mm, topMargin=17 * mm, bottomMargin=20 * mm,
                      title="Intelligent Gomoku Player Project Report",
                      author="Project Team").build(story, onFirstPage=footer,
                                                    onLaterPages=footer)


def main():
    content = list(parse_blocks(SOURCE.read_text(encoding="utf-8").splitlines()))
    build_docx(content)
    build_pdf(content)
    print(f"Wrote {DOCX_OUT}")
    print(f"Wrote {PDF_OUT}")


if __name__ == "__main__":
    main()
