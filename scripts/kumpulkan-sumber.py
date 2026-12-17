"""Arsip sumber publik CPNS; tidak membuat atau mengubah soal.

Dependensi: beautifulsoup4, markdownify, pypdf. Tidak memakai akun/login.
Jalankan dari workspace. Manifest diperbarui hanya untuk berkas hasil skrip ini.
"""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import date
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
import json
import re

from bs4 import BeautifulSoup
from markdownify import markdownify
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "soal/sumber-eksternal"
CHECKED = "2026-12-16"
CSS = """
body{font:17px/1.65 system-ui,sans-serif;max-width:960px;margin:32px auto;padding:0 24px;color:#16324a}
h1,h2,h3{line-height:1.3}h2{margin-top:2em}a{color:#166a70}article{margin:30px 0;padding:20px;border:1px solid #ccd8df;border-radius:10px}
.asal{padding:14px;background:#e7f3f4}.opts,.dp-choices{list-style:none;padding-left:0}.opt{display:flex;gap:12px;text-align:left;background:none;border:0;color:inherit;font:inherit;padding:6px}
.opt b{min-width:20px}.dp-choice{display:flex;gap:12px;margin:9px 0}.dp-choice-letter{font-weight:bold}details{background:#f4f7fa;padding:12px;margin-top:12px}summary{cursor:pointer}
.fseq,.fopts{display:flex;flex-wrap:wrap;gap:12px;align-items:center}svg{max-width:100%;vertical-align:middle}img{max-width:100%;height:auto}table{border-collapse:collapse}td,th{border:1px solid #ccd8df;padding:8px}
.fmat{display:grid;grid-template-columns:repeat(3,64px);gap:10px;margin:14px 0}.fq{display:flex;align-items:center;justify-content:center;min-height:64px;font-size:30px}
@media print{body{font-size:11pt;margin:0;max-width:none}article{break-inside:avoid}details>*{display:block!important}summary{display:none}a{overflow-wrap:anywhere}}
"""


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (CPNS personal study archive)"}), timeout=35) as response:
        return response.read(), response.geturl(), response.headers.get("Content-Type", "")


def relative(path):
    return str(path.relative_to(ROOT))


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise FileExistsError(f"Berkas sudah ada dengan isi berbeda: {relative(path)}")
    path.write_bytes(data)


def document(title, url, body):
    return f'''<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><style>{CSS}</style></head><body>
<h1>{escape(title)}</h1><p class="asal">Arsip sumber eksternal, diambil {CHECKED}. <a href="{escape(url, quote=True)}">Halaman penyedia</a>. Isi soal dan pembahasan berasal dari penyedia; tidak ditulis ulang oleh AI. Klaim aturan/tahun mengikuti teks sumber dan perlu dicocokkan dengan dokumen resmi.</p>
{body}</body></html>'''


def archive_page(provider, slug, url, mode="questions"):
    raw, final_url, _ = fetch(url)
    soup = BeautifulSoup(raw, "html.parser")
    title = (soup.find("h1") or soup.title).get_text(" ", strip=True)
    nodes = soup.select("article.q, article.dp-question")
    directory = OUT / provider / ("latihan" if mode == "questions" else "materi")
    stem = directory / slug
    snapshot = stem.with_suffix(".sumber.html")
    write_new(snapshot, raw)
    records = []
    for index, node in enumerate(nodes, 1):
        question = node.select_one(".qs") or node.select_one(":scope > .dp-rich")
        options = node.select("button.opt, li.dp-choice")
        answer = node.select_one(".bhb, .dp-reveal-body")
        assert question and len(options) == 5, (url, index, len(options))
        assert answer and answer.get_text(strip=True), (url, index, "pembahasan kosong")
        records.append({
            "number": index,
            "source_id": node.get("id"),
            "question_html": str(question),
            "options_html": [str(option) for option in options],
            "answer_html": str(answer),
            "answer_index_from_source": node.get("data-k"),
            "source_url": url + "#" + node.get("id", f"soal-{index}"),
            "fingerprint": sha256((str(question) + "".join(str(x) for x in options)).encode()).hexdigest(),
        })
    if nodes:
        content = BeautifulSoup("<section></section>", "html.parser").section
        for node in nodes:
            cloned = deepcopy(node)
            for item in cloned.select(".dp-reveal-lock, .dp-hint, .dp-choice-status, .qr, .dp-result"):
                item.decompose()
            reveal = cloned.select_one(".dp-reveal")
            if reveal:
                details = soup.new_tag("details")
                summary = soup.new_tag("summary")
                summary.string = "Kunci dan pembahasan dari penyedia"
                details.append(summary)
                details.append(deepcopy(reveal.select_one(".dp-reveal-body")))
                reveal.replace_with(details)
            for button in cloned.select("button"):
                button.name = "div"
            content.append(cloned)
    else:
        content = soup.select_one(".entry, .entry-content, .elementor-widget-theme-post-content, #jaKisi")
        if content is None or len(content.get_text(strip=True)) < 400:
            raise ValueError(f"Isi artikel/soal tidak ditemukan: {url}")
        content = deepcopy(content)
    for item in content.select("script, style, iframe, form"):
        item.decompose()
    assets = []
    for image in content.select("img"):
        src = image.get("data-src") or image.get("src", "")
        if not src or src.startswith("data:"):
            continue
        src = urljoin(final_url, src)
        body, _, _ = fetch(src)
        suffix = Path(urlparse(src).path).suffix.lower()
        if suffix not in [".png", ".jpg", ".jpeg", ".webp", ".svg"]:
            suffix = ".bin"
        asset = directory / "aset" / (sha256(body).hexdigest()[:18] + suffix)
        write_new(asset, body)
        image["src"] = "aset/" + asset.name
        for attr in ["srcset", "data-src", "data-srcset", "loading"]:
            image.attrs.pop(attr, None)
        assets.append(relative(asset))
    html_path, md_path = stem.with_suffix(".html"), stem.with_suffix(".md")
    offline = document(title, url, str(content))
    write_new(html_path, offline.encode())
    write_new(md_path, (f"# {title}\n\nSumber: {url}\n\nDiambil: {CHECKED}. Arsip teks sumber eksternal; gambar/diagram lengkap ada dalam HTML pasangannya.\n\n" + markdownify(str(content), heading_style="ATX")).encode())
    paths = [relative(snapshot), relative(html_path), relative(md_path)]
    if records:
        data_path = stem.with_suffix(".json")
        write_new(data_path, json.dumps({"provider": provider, "source_url": url, "checked_on": CHECKED, "questions": records}, ensure_ascii=False, indent=2).encode())
        paths.append(relative(data_path))
    return {
        "provider": provider, "kind": "scraped_public_questions" if records else "scraped_public_article",
        "status": "downloaded_and_extracted", "source_url": url, "title": title,
        "checked_on": CHECKED, "local_path": relative(html_path), "local_paths": paths,
        "question_count": len(records) if records else None,
        "assets": sorted(set(assets)), "sha256": sha256(html_path.read_bytes()).hexdigest(),
        "notes": ["Salinan redaksi dan pembahasan penyedia tanpa koreksi AI.", "HTML menyimpan diagram SVG; Markdown hanya versi teks."]
    }


def download_pdf(provider, slug, url, source_post):
    raw, final_url, _ = fetch(url)
    if not raw.startswith(b"%PDF-"):
        raise ValueError(f"Respons bukan PDF: {url}")
    target = OUT / provider / "pdf" / (slug + ".pdf")
    write_new(target, raw)
    reader = PdfReader(target)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    text_path = target.with_suffix(".teks.txt")
    write_new(text_path, text.encode())
    numbers = re.findall(r"(?m)^\s*(\d{1,3})[.)]\s+", text)
    return {
        "provider": provider, "kind": "downloaded_original", "status": "downloaded_and_opened",
        "title": slug, "source_post": source_post, "download_url": url, "resolved_url": final_url,
        "checked_on": CHECKED, "local_path": relative(target), "local_paths": [relative(target), relative(text_path)],
        "bytes": len(raw), "sha256": sha256(raw).hexdigest(), "pages": len(reader.pages),
        "question_count": None, "detected_number_markers": numbers,
        "notes": ["Berkas asli diunduh tanpa perubahan. Jumlah soal harus diperiksa dari isi; judul artikel bukan dasar hitungan."]
    }


def discover_jadiasn():
    jobs = []
    for subtest in ["twk", "tiu", "tkp"]:
        url = f"https://jadiasn.id/latihan-soal-cpns/{subtest}/"
        raw, _, _ = fetch(url)
        soup = BeautifulSoup(raw, "html.parser")
        links = sorted({a["href"] for a in soup.select("a[href]") if re.fullmatch(rf"https://jadiasn.id/latihan-soal-cpns/{subtest}/[^/]+/", a["href"])})
        jobs.extend(("page", "jadiasn", subtest + "-" + u.rstrip("/").split("/")[-1], u) for u in links)
    return jobs


def main():
    jobs = discover_jadiasn()
    for category in ["tiu", "twk", "tkp"]:
        tail = "pembahasan-soal-skd-tkp-terbaru" if category == "tkp" else f"pembahasan-soal-skd-{category}-cpns-terbaru"
        jobs.append(("page", "ayocpns", category + "-pembahasan-publik", "https://ayocpns.com/pembahasan-soal/" + tail))
    for slug in [
        "tes-wawasan-kebangsaan-kamu-latihan-soal-pembahasan",
        "prediksi-soal-tiu-skd-cpns-2023-lengkap-dengan-pembahasan",
        "sesuai-kisi-kisi-latihan-soal-tiu-skd-cpns-2023-hots",
        "twk-cpns-2023-asah-wawasan-kebangsaan-kamu-di-sini",
        "latihan-soal-tiu-cpns-2023-dilengkapi-pembahasan-super-hots",
    ]:
        jobs.append(("article", "ayocpns", slug, "https://blog.ayocpns.com/panduan/latihan-soal/" + slug + "/"))
    for slug in ["materi-cpns-2026-pdf", "materi-cpns-pdf", "penalaran-induktif-cpns", "kisi-kisi-cpns"]:
        jobs.append(("article", "jadiasn", slug, "https://jadiasn.id/" + slug + "/"))
    for kind, file_id in {"twk": "13r-dhBZLjKs1tP9N1s2X6pzCr8fo5JNt", "tiu": "156vnMGHUkgBEIIzWde22iCOBFhAaKTwI", "tkp": "1aHvDch5D7_L9v30w2S28zJLv08hgwIRr"}.items():
        jobs.append(("pdf", "jadiasn", "latihan-" + kind, "https://drive.google.com/uc?export=download&id=" + file_id))
    jobs.extend([
        ("pdf", "resmi", "materi-pokok-skb-cat-cpns-2024", "https://www.bkn.go.id/storage/2024/11/5457_Materi-Pokok-SKB-dengan-CAT-Pengadaan-CPNS-TA-2024.pdf"),
        ("pdf", "resmi", "kepmenpanrb-674-2026", "https://data-jdih.menpan.go.id/dokumen/2026kepmenpanrb674.pdf"),
    ])
    def run(job):
        kind, provider, slug, url = job
        try:
            if kind == "pdf":
                source = "https://jadiasn.id/soal-cpns-2026-pdf-kunci-jawaban-grati/" if provider == "jadiasn" else url
                return download_pdf(provider, slug, url, source)
            return archive_page(provider, slug, url, "questions" if kind == "page" else "article")
        except Exception as exc:
            return {"provider": provider, "source_url": url, "checked_on": CHECKED, "status": "fetch_failed", "error": str(exc)}
    results = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(run, jobs):
            results.append(result)
            print(result["provider"], result.get("question_count"), result["status"], result.get("title", result.get("error")), flush=True)
    manifest_path = ROOT / "soal/manifest-unduhan.json"
    manifest = json.loads(manifest_path.read_text())
    for result in results:
        if result["status"] == "fetch_failed":
            continue
        key = result.get("local_path")
        manifest["items"] = [item for item in manifest["items"] if item.get("local_path") != key]
        manifest["items"].append(result)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    report = OUT / "hasil-pengumpulan.json"
    report.write_text(json.dumps({"checked_on": CHECKED, "results": results}, ensure_ascii=False, indent=2) + "\n")
    print("Total soal terstruktur:", sum(item.get("question_count") or 0 for item in results), flush=True)


if __name__ == "__main__":
    main()
