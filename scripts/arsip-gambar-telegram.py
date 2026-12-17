"""Simpan gambar soal yang sudah diperiksa dari postingan publik Telegram.

Input: direktori staging berisi records.json dan gambar asli. Tidak mengisi
kunci jawaban dari polling. Manifest sumber diperbarui setelah berkas selesai.
"""

from hashlib import sha256
from html import escape
from pathlib import Path
import argparse
import json
import runpy


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("staging", type=Path)
    args = parser.parse_args()
    records = json.loads((args.staging / "records.json").read_text())
    exporter = runpy.run_path(str(ROOT / "scripts/ekspor-sumber-pdf.py"))
    manifest_path = ROOT / "soal/manifest-unduhan.json"
    manifest = json.loads(manifest_path.read_text())
    for provider in ["alfaiz", "viracun"]:
        selected = [record for record in records if record["provider"] == provider]
        assert len({record["sha256"] for record in selected}) == len(selected)
        destination = ROOT / "soal/sumber-eksternal" / provider / "soal-gambar-telegram"
        destination.mkdir(parents=True, exist_ok=True)
        title = f"{provider.title()}: {len(selected)} soal bergambar dari kanal publik"
        html = [f"<h1>{escape(title)}</h1><p>Gambar asli penyedia, diambil 16 Desember 2026. Kunci jawaban tidak diambil dari hasil polling. Tidak ada pembahasan baru buatan AI.</p>"]
        story = exporter["cover"](title, provider, selected[0]["source_post"])
        paths = []
        for index, record in enumerate(selected, 1):
            target = destination / record["filename"]
            raw = (args.staging / record["filename"]).read_bytes()
            assert sha256(raw).hexdigest() == record["sha256"]
            if target.exists():
                assert target.read_bytes() == raw
            target.write_bytes(raw)
            snapshot = target.with_suffix(".post.html")
            snapshot.write_text(record["snapshot_html"])
            paths.extend([str(target.relative_to(ROOT)), str(snapshot.relative_to(ROOT))])
            record["local_path"] = str(target.relative_to(ROOT))
            html.append(f'<article><h2>Soal {index}</h2><p><a href="{escape(record["source_post"])}">{escape(record["source_post"])}</a> | Diposting {escape(record["post_date"])}</p><img alt="Soal {index} dari {provider}" src="{target.name}"></article>')
            story.extend([exporter["PageBreak"](), exporter["para"](f"Soal {index}", exporter["HEADING"]), exporter["para"](record["source_post"], exporter["SMALL"]), exporter["image"](target, 650)])
        offline = destination / "kumpulan-soal.html"
        offline.write_text('<!doctype html><html lang="id"><head><meta charset="utf-8"><title>' + escape(title) + '</title><style>body{font:17px/1.6 system-ui;max-width:900px;margin:30px auto;padding:20px;color:#16324a}article{margin:30px 0;border-top:1px solid #ccd8df}img{max-width:100%;height:auto}a{color:#166a70}</style></head><body>' + "\n".join(html) + '</body></html>')
        pdf = destination / "kumpulan-soal.pdf"
        exporter["pdf_doc"](pdf, title, provider, story)
        metadata = destination / "sumber.json"
        metadata.write_text(json.dumps({"provider": provider, "checked_on": "2026-12-16", "question_count": len(selected), "records": selected}, ensure_ascii=False, indent=2) + "\n")
        item = {
            "provider": provider, "kind": "downloaded_public_question_images", "status": "downloaded_and_visually_checked",
            "checked_on": "2026-12-16", "title": title,
            "source_urls": [record["source_post"] for record in selected],
            "local_path": str(pdf.relative_to(ROOT)), "local_paths": [str(pdf.relative_to(ROOT)), str(offline.relative_to(ROOT)), str(metadata.relative_to(ROOT))] + paths,
            "question_count": len(selected), "pages": len(exporter["PdfReader"](pdf).pages), "sha256": sha256(pdf.read_bytes()).hexdigest(),
            "notes": ["Setiap gambar diperiksa berisi satu soal; gambar asli dipertahankan.", "Tidak ada kunci jawaban yang disimpulkan dari hasil polling. Tahun postingan dan label tahun materi bisa berbeda."]
        }
        manifest["items"] = [old for old in manifest["items"] if old.get("local_path") != item["local_path"]]
        manifest["items"].append(item)
        print(provider, len(selected), "soal bergambar tersimpan", flush=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
