"""Buat PDF materi AI di folder buatan-ai dan ekstraksi sumber di sumber-eksternal.

Dependensi: reportlab, pypdf. Jalankan dari direktori mana pun.
"""

from pathlib import Path
from html import escape
import re

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    HRFlowable, KeepTogether, LongTable, PageBreak, Paragraph,
    SimpleDocTemplate, Spacer, TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
INK = colors.HexColor("#16324A")
ACCENT = colors.HexColor("#166A70")
MUTED = colors.HexColor("#506170")
STYLES = getSampleStyleSheet()
STYLES.add(ParagraphStyle(
    "BodyCPNS", fontName="Helvetica", fontSize=10, leading=15,
    spaceAfter=7, textColor=INK,
))
STYLES.add(ParagraphStyle(
    "TitleCPNS", fontName="Helvetica-Bold", fontSize=24, leading=29,
    spaceAfter=16, textColor=INK,
))
STYLES.add(ParagraphStyle(
    "SectionCPNS", fontName="Helvetica-Bold", fontSize=15, leading=20,
    spaceBefore=14, spaceAfter=9, textColor=ACCENT, keepWithNext=True,
))
STYLES.add(ParagraphStyle(
    "QuestionCPNS", fontName="Helvetica-Bold", fontSize=11, leading=15,
    spaceBefore=12, spaceAfter=8, textColor=INK, keepWithNext=True,
))
STYLES.add(ParagraphStyle(
    "CellCPNS", fontName="Helvetica", fontSize=8.4, leading=12,
    textColor=INK, alignment=TA_LEFT,
))


def markup(text):
    """Escape prose, preserving supported Markdown emphasis and links."""
    text = escape(text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return text


def paragraph(text, style="BodyCPNS"):
    return Paragraph(markup(text), STYLES[style])


def render_table(lines, width):
    rows = []
    for line in lines:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            continue
        rows.append(cells)
    count = len(rows[0])
    if count == 3:
        ratios = [0.11, 0.12, 0.77]
    elif count == 7:
        ratios = [0.13, 0.09, 0.09, 0.09, 0.09, 0.09, 0.42]
    else:
        ratios = [1 / count] * count
    data = [
        [paragraph(cell, "CellCPNS") for cell in row]
        for row in rows
    ]
    table = LongTable(
        data, colWidths=[width * ratio for ratio in ratios],
        repeatRows=1, hAlign="LEFT",
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEEF0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, ACCENT),
        ("LINEBELOW", (0, -1), (-1, -1), 0.4, colors.HexColor("#CCD8DF")),
    ]))
    return table


def footer(canvas, doc):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#CCD8DF"))
    canvas.line(42, height - 33, width - 42, height - 33)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(42, height - 25, "CPNS / RUANG BELAJAR")
    canvas.drawString(42, 25, "Buatan AI (asisten) | 16 Desember 2026 | Bukan dokumen resmi seleksi")
    canvas.drawRightString(width - 42, 25, str(doc.page))
    canvas.restoreState()


def build_pdf(source, target):
    source = ROOT / source
    target = ROOT / target
    doc = SimpleDocTemplate(
        str(target), pagesize=A4, leftMargin=42, rightMargin=42,
        topMargin=48, bottomMargin=45,
        title=source.read_text().splitlines()[0].lstrip("# "),
        author="Asisten - workspace belajar CPNS",
    )
    lines = source.read_text().splitlines()
    story = []
    question = None
    body = []

    def emit(item):
        (question if question is not None else story).append(item)

    def flush_body():
        if body:
            emit(paragraph(" ".join(body)))
            body.clear()

    def flush_question():
        nonlocal question
        flush_body()
        if question is not None:
            story.append(KeepTogether(question))
            question = None

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            flush_body()
        elif line.startswith("# "):
            flush_question()
            story.append(paragraph(line[2:], "TitleCPNS"))
            story.append(HRFlowable(width="100%", thickness=2, color=ACCENT, spaceAfter=12))
        elif line.startswith("## "):
            flush_question()
            title = line[3:]
            if re.match(r"[ABC]\. ", title) or title in {
                "Perhitungan", "TKP — nomor 21–30",
            }:
                story.append(PageBreak())
            story.append(paragraph(title, "SectionCPNS"))
        elif line.startswith("### "):
            flush_question()
            question = [paragraph(line[4:], "QuestionCPNS")]
        elif line.startswith("|"):
            flush_question()
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            story.extend([render_table(table_lines, doc.width), Spacer(1, 10)])
            continue
        elif re.match(r"[A-E]\. ", line):
            flush_body()
            emit(paragraph(line))
        elif line.startswith("- "):
            flush_question()
            story.append(paragraph("• " + line[2:]))
        else:
            body.append(line)
        i += 1
    flush_question()
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return target


def main():
    original = ROOT / "soal/sumber-eksternal/alfaiz/alfaiz-skd-2024-part-25.pdf"
    reader = PdfReader(original)
    writer = PdfWriter()
    for index in (7, 8):
        writer.add_page(reader.pages[index])
    writer.add_metadata({
        "/Title": "Alfaiz - 11 soal TIU perbandingan (halaman 8-9 modul sumber)",
        "/Subject": "Salinan halaman; asal dan tautan modul tercatat pada sumber-belajar.md",
    })
    shortened = ROOT / "soal/sumber-eksternal/alfaiz/alfaiz-latihan-perbandingan-11-soal.pdf"
    with shortened.open("wb") as output:
        writer.write(output)
    pairs = [
        ("soal/buatan-ai/pembahasan-alfaiz/pembahasan-pendamping.md", "soal/buatan-ai/pembahasan-alfaiz/pembahasan-pendamping.pdf"),
        ("soal/buatan-ai/latihan-dasar/latihan-dasar-30-soal.md", "soal/buatan-ai/latihan-dasar/latihan-dasar-30-soal.pdf"),
        ("soal/buatan-ai/latihan-dasar/kunci-dan-pembahasan.md", "soal/buatan-ai/latihan-dasar/kunci-dan-pembahasan.pdf"),
    ]
    for source, target in pairs:
        output = build_pdf(source, target)
        print(f"{output.relative_to(ROOT)}: {len(PdfReader(output).pages)} halaman")
    print(f"{shortened.relative_to(ROOT)}: {len(PdfReader(shortened).pages)} halaman")


if __name__ == "__main__":
    main()
