"""Ekspor arsip sumber eksternal ke PDF tanpa menyusun ulang soal/pembahasan.

Dependensi: beautifulsoup4, reportlab, svglib, pypdf, Pillow.
PDF hanya menambahkan judul, atribusi, URL, dan nomor halaman arsip.
"""

from copy import deepcopy
from html import escape
from io import BytesIO
from pathlib import Path
import json
import re

from bs4 import BeautifulSoup, NavigableString
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Table,
    TableStyle, KeepTogether,
)
from pypdf import PdfReader
from svglib.svglib import svg2rlg


ROOT = Path(__file__).resolve().parents[1]
EXTERNAL = ROOT / "soal/sumber-eksternal"
FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
pdfmetrics.registerFont(TTFont("ExternalUnicode", FONT))
BODY = ParagraphStyle("SourceBody", fontName="ExternalUnicode", fontSize=10, leading=15, spaceAfter=7, textColor=colors.HexColor("#16324A"))
TITLE = ParagraphStyle("SourceTitle", parent=BODY, fontSize=20, leading=27, spaceAfter=16)
HEADING = ParagraphStyle("SourceHeading", parent=BODY, fontSize=13, leading=18, spaceBefore=12, spaceAfter=9, keepWithNext=True)
SMALL = ParagraphStyle("SourceSmall", parent=BODY, fontSize=8, leading=11)
WIDTH = A4[0] - 84
TANGGAL = "16 Desember 2026"


def para(text, style=BODY):
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


def image(path, max_height=630):
    obj = Image(str(path))
    scale = min(WIDTH / obj.imageWidth, max_height / obj.imageHeight, 1)
    obj.drawWidth, obj.drawHeight = obj.imageWidth * scale, obj.imageHeight * scale
    return obj


def svg(tag):
    text = str(tag).replace("viewbox=", "viewBox=")
    if "xmlns=" not in text:
        text = text.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    drawing = svg2rlg(BytesIO(text.encode()))
    if drawing is None:
        raise ValueError("SVG tidak dapat dibaca")
    if drawing.width > WIDTH:
        ratio = WIDTH / drawing.width
        drawing.scale(ratio, ratio)
        drawing.width *= ratio
        drawing.height *= ratio
    return drawing


def render(tag, base):
    if isinstance(tag, NavigableString):
        return [para(str(tag))] if str(tag).strip() else []
    if tag.name in {"script", "style", "summary", "iframe"}:
        return []
    if tag.name == "svg":
        return [svg(tag)]
    if tag.name == "img":
        src = tag.get("src", "")
        if not src:
            return []
        if src.startswith(("https:", "http:", "data:")):
            return [para("Gambar sumber tersedia pada halaman aslinya: " + src[:150], SMALL)]
        return [image(base / src), Spacer(1, 8)]
    if tag.name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        return [para(tag.get_text(" ", strip=True), HEADING)]
    if tag.name == "table":
        rows = [[para(cell.get_text(" ", strip=True), SMALL) for cell in row.find_all(["td", "th"], recursive=False)] for row in tag.find_all("tr")]
        rows = [row for row in rows if row]
        if not rows:
            return []
        count = max(map(len, rows))
        for row in rows:
            row.extend([""] * (count - len(row)))
        table = Table(rows, colWidths=[WIDTH / count] * count, repeatRows=1)
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#ccd8df")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e7f3f4")), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        return [table, Spacer(1, 10)]
    if tag.name in {"p", "li"} and not tag.select("svg, img, p, ul, ol, table"):
        return [para(tag.get_text(" ", strip=True))]
    classes = tag.get("class", [])
    if "fmat" in classes:
        cells = [svg(child) if child.name == "svg" else para(child.get_text(" ", strip=True)) for child in tag.find_all(recursive=False)]
        assert len(cells) == 9, len(cells)
        return [Table([cells[i:i + 3] for i in range(0, 9, 3)], colWidths=[76] * 3, hAlign="LEFT"), Spacer(1, 10)]
    if "fseq" in classes or "fopts" in classes:
        drawings = [svg(item) for item in tag.find_all("svg")]
        if drawings:
            return [Table([drawings], hAlign="LEFT"), Spacer(1, 10)]
    if not tag.find(recursive=False):
        return [para(tag.get_text(" ", strip=True))] if tag.get_text(strip=True) else []
    out = []
    for child in tag.children:
        out.extend(render(child, base))
    return out


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("ExternalUnicode", 8)
    canvas.setFillColor(colors.HexColor("#506170"))
    canvas.drawString(42, 24, "ARSIP SUMBER EKSTERNAL | Isi dari penyedia | Diambil " + TANGGAL)
    canvas.drawRightString(A4[0] - 42, 24, str(doc.page))
    canvas.restoreState()


def pdf_doc(path, title, provider, story):
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=42, rightMargin=42, topMargin=40, bottomMargin=42, title=title, author=f"Sumber: {provider}; pengarsipan lokal")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def cover(title, provider, url):
    return [para(title, TITLE), para("Sumber: " + provider), para(url, SMALL), para("Arsip untuk belajar offline. Isi soal, kunci, dan pembahasan disalin dari penyedia. Tidak ada soal atau pembahasan baru buatan AI dalam berkas ini. Redaksi sumber dipertahankan, termasuk bila ada kekeliruan pada sumber. Ketentuan seleksi perlu dicocokkan dengan dokumen resmi."), Spacer(1, 12)]


def export_page(item):
    path = ROOT / item["local_path"]
    data_path = next((ROOT / p for p in item.get("local_paths", []) if p.endswith(".json")), None)
    provider, title = item["provider"], item["title"]
    target = path.with_suffix(".pdf")
    if data_path:
        questions = json.loads(data_path.read_text())["questions"]
        story = cover(title, provider, item["source_url"])
        story.append(para(f"Jumlah soal yang diambil: {len(questions)}. Kunci dan pembahasan ada setelah seluruh soal."))
        for q in questions:
            story.append(PageBreak())
            story.append(para(f"Soal {q['number']}", HEADING))
            story.extend(render(BeautifulSoup(q["question_html"], "html.parser"), path.parent))
            for index, option in enumerate(q["options_html"]):
                node = BeautifulSoup(option, "html.parser")
                story.append(para("ABCDE"[index] + ".", HEADING))
                if node.select("svg, img"):
                    for b in node.select("b, .dp-choice-letter, .dp-choice-status"):
                        b.decompose()
                    story.extend(render(node, path.parent))
                else:
                    for b in node.select("b, .dp-choice-letter, .dp-choice-status"):
                        b.decompose()
                    story.append(para(node.get_text(" ", strip=True)))
        story.extend([PageBreak(), para("Kunci dan pembahasan dari penyedia", TITLE)])
        for q in questions:
            story.append(para("Soal " + str(q["number"]), HEADING))
            story.extend(render(BeautifulSoup(q["answer_html"], "html.parser"), path.parent))
    else:
        soup = BeautifulSoup(path.read_text(), "html.parser")
        body = soup.body
        for item_to_remove in list(body.find_all(["h1", "p"], recursive=False))[:2]:
            item_to_remove.decompose()
        story = cover(title, provider, item["source_url"])
        story.extend(render(body, path.parent))
    pdf_doc(target, title, provider, story)
    return target


def main():
    manifest_path = ROOT / "soal/manifest-unduhan.json"
    manifest = json.loads(manifest_path.read_text())
    for item in manifest["items"]:
        # Arsip 2025 diekspor oleh kumpulkan-soal-2025.py dengan tanggal pengambilannya sendiri.
        if item["kind"] not in {"scraped_public_questions", "scraped_public_article"} or item.get("year") == 2025:
            continue
        target = export_page(item)
        rel = str(target.relative_to(ROOT))
        if rel not in item["local_paths"]:
            item["local_paths"].append(rel)
        item["pdf_pages"] = len(PdfReader(target).pages)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        print(rel, item["pdf_pages"], "halaman", flush=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
