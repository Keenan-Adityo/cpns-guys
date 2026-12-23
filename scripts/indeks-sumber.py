"""Bangun katalog berkas eksternal dari manifest tanpa mengubah soal."""

from collections import defaultdict
from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "soal/sumber-eksternal"


TERBITAN_2025 = ["JadiASN — terbitan 2025", "Detik — terbitan 2025", "Eksam.id — terbitan 2025"]


def link(path):
    return Path(path).relative_to("soal/sumber-eksternal").as_posix()


def main():
    manifest = json.loads((ROOT / "soal/manifest-unduhan.json").read_text())
    groups = defaultdict(list)
    counts = defaultdict(int)
    names = {"Privat Al Faiz": "Alfaiz", "alfaiz": "Alfaiz", "VIRACUN": "Viracun", "viracun": "Viracun", "jadiasn": "JadiASN", "ayocpns": "AYOCPNS", "resmi": "Dokumen resmi", "detik": "Detik", "eksam": "Eksam.id", "imajinasifas": "ImajinasiFAS Learning"}
    for item in manifest["items"]:
        name = names[item["provider"]] + (" — terbitan 2025" if item.get("year") == 2025 else "")
        if item["kind"] != "page_extract":
            counts[name] += item.get("question_count") or 0
        groups[name].append(item)
    lines = [
        "# Katalog soal dan materi sumber eksternal", "",
        "Diambil dan diperiksa: 16 Desember 2026; paket terbitan 2025 pada 23 Desember 2026. Semua isi soal dan pembahasan di sini berasal dari sumber eksternal; materi buatan AI berada di folder terpisah.", "",
        "## Ringkasan", "",
        "| Sumber | Butir soal dalam arsip | Isi |", "| --- | --- | --- |",
        f"| JadiASN | {counts['JadiASN']} | 240 soal per topik, 110 soal dalam tiga PDF asli, 50 soal penalaran induktif |",
        f"| AYOCPNS | {counts['AYOCPNS']} | 37 soal pembahasan publik dan 50 soal pada lima artikel latihan 2023 |",
        f"| Alfaiz | {counts['Alfaiz']} | 11 soal dari modul sebelumnya dan 17 soal bergambar kanal publik |",
        f"| Viracun | {counts['Viracun']} | 13 soal bergambar kanal publik |",
        *[f"| {n} | {counts[n]} | {len(groups[n])} artikel terbitan 2025, satu paket per artikel |" for n in TERBITAN_2025], "",
        f"Total: **{sum(counts.values())} butir dalam arsip**, termasuk 11 soal Alfaiz yang sudah ada sebelumnya. Ekstraksi dua halaman Alfaiz tidak dihitung dua kali. Angka ini bukan jumlah soal unik: topik, redaksi, atau pertanyaan dapat berulang antarartikel/paket. Versi HTML, Markdown, JSON, dan PDF dari halaman yang sama dihitung sebagai satu paket.", "",
        "## Cara memakai", "",
        "1. Mulai dari tiga PDF asli JadiASN (TWK/TIU/TKP) untuk latihan campuran.",
        "2. Pilih paket 10 soal per topik pada bagian JadiASN untuk memperbaiki kelemahan.",
        "3. Gunakan pembahasan publik AYOCPNS sebagai variasi kasus.",
        "4. Pelajari materi induktif dan dokumen resmi sebagai acuan cakupan.",
        "5. Latihan gambar Alfaiz/Viracun dapat dikerjakan tanpa menganggap hasil polling sebagai kunci.", "",
        "PDF hasil ekspor memisahkan soal dan pembahasan bila data sumber terstruktur. PDF asli dan artikel mempertahankan urutan sumber, sehingga pembahasan bisa langsung berada setelah soal. HTML dapat dibuka offline dan mempertahankan diagram SVG; Markdown adalah versi teks. HTML asli juga disimpan sebagai bukti sumber dan memerlukan koneksi jika dibuka dengan aset situs.", "",
        "## Catatan kualitas sumber", "",
        "- Redaksi, kunci, serta pembahasan disalin dari penyedia dan belum diaudit kebenarannya satu per satu. Ada kekeliruan yang terlihat pada sumber: pembahasan silogisme JadiASN nomor 1 merujuk huruf opsi secara tidak konsisten; artikel AYOCPNS tentang TWK 2023 memuat rujukan pasal yang tidak konsisten. Isi asli tetap dipertahankan.",
        "- Label tahun pada gambar dapat berbeda dari tanggal postingan. Materi 2023–2024 digunakan untuk fondasi; cocokkan cakupan dengan dokumen seleksi yang berlaku.",
        "- Materi bimbel tentang pengembangan soal tidak otomatis menjadi ketentuan resmi. PDF KepmenPANRB 674/2026 menyebut penalaran induktif dan matriks; istilah kecukupan data tidak ditemukan sebagai istilah tersendiri dalam teks PDF tersebut.",
        "- Paket 2025: tahun mengikuti tanggal terbit halaman penyedia. Semuanya soal latihan, bukan soal resmi BKN; artikel detikEdu mengutip buku terbitan 2020 dan 2024. Beberapa kunci sumber salah atau ganda; lihat [catatan pemeriksaan buatan AI](../buatan-ai/pemeriksaan-2025/catatan-kunci.md).",
        "- PDF Viracun `TIU PERBANDINGAN YT.pdf` masih berupa tautan Telegram yang belum berhasil diunduh. Ini berbeda dari 13 gambar soal Viracun yang sudah tersimpan.", "",
    ]
    for name in ["JadiASN", "AYOCPNS", "Alfaiz", "Viracun", *TERBITAN_2025, "ImajinasiFAS Learning", "Dokumen resmi"]:
        lines.extend([f"## {name}", "", "| Paket / materi | Butir | Berkas lokal | Sumber |", "| --- | --- | --- | --- |"])
        for item in groups[name]:
            path = item.get("local_path")
            title = item.get("title") or (Path(path).name if path else "Tautan berkas")
            title = title.replace("|", " / ")
            links = []
            for p in item.get("local_paths", [path] if path else []):
                if p and p.endswith((".pdf", ".html", ".md", ".jpg")) and ".sumber." not in p and ".post." not in p:
                    label = Path(p).suffix[1:].upper()
                    links.append(f"[{label}]({link(p)})")
            url = item.get("source_url") or item.get("source_post") or item.get("source_urls", [""])[0]
            q = item.get("question_count")
            count = "salinan" if item["kind"] == "page_extract" else (str(q) if q else "—")
            lines.append(f"| {title} | {count} | {' · '.join(links) if links else 'Belum tersimpan'} | [Asal]({url}) |")
        lines.append("")
    lines.extend([
        "## Bukti sumber dan pengambilan ulang", "",
        "[Manifest eksternal](../manifest-unduhan.json) mencatat URL, tanggal, status, lokasi, dan checksum. Halaman latihan terstruktur memiliki JSON pasangan berisi redaksi soal, opsi, dan pembahasan dari HTML penyedia. Gambar memiliki metadata postingan tersendiri.", "",
        "Skrip pengumpulan: `scripts/kumpulkan-sumber.py` dan `scripts/kumpulkan-soal-2025.py`; ekspor PDF: `scripts/ekspor-sumber-pdf.py`; arsip gambar: `scripts/arsip-gambar-telegram.py`; katalog: `scripts/indeks-sumber.py`. Semua skrip dijalankan dari workspace. Pengambilan ulang dapat mendeteksi perubahan halaman; jangan menimpa salinan lama tanpa memeriksa perbedaannya.", "",
    ])
    (OUT / "KATALOG.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
