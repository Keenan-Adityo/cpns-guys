"""Arsip soal latihan SKD terbitan 2025 dari halaman publik; tidak membuat atau mengubah soal.

Setiap sumber disimpan terpisah di soal/sumber-eksternal/<penyedia>/2025/:
  <slug>.sumber.html  halaman asli (dipakai ulang bila sudah ada, sehingga hasil tetap sama)
  <slug>.json/.html/.md/.pdf  soal, opsi, kunci, dan pembahasan dari penyedia

Dependensi: beautifulsoup4, markdownify, pypdf, reportlab, svglib, Pillow.
Jalankan dari workspace: python3 scripts/kumpulkan-soal-2025.py
"""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html import escape, unescape
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from time import sleep
from urllib.parse import urljoin, urlparse
import json
import re

from bs4 import BeautifulSoup, NavigableString
from markdownify import markdownify
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "soal/sumber-eksternal"
CHECKED = "2026-12-23"
HURUF = "ABCDE"


def modul(nama):
    spec = spec_from_file_location(nama.replace("-", "_"), ROOT / "scripts" / (nama + ".py"))
    m = module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ambil(kumpul, url, percobaan=3):
    """Sebagian situs kadang tidak merespons; coba lagi dengan jeda."""
    for n in range(percobaan):
        try:
            return kumpul.fetch(url)[0]
        except OSError:
            if n == percobaan - 1:
                raise
            sleep(3 * (n + 1))


# "mulai" menentukan awal soal: regex pada teks blok, "sebelum-A" (satu blok sebelum opsi A),
# atau daftar awal teks bila penyedia tidak memakai pola yang konsisten.
SUMBER = [
    dict(penyedia="detik", slug="skd-sekdin-2025-detikedu", terbit="2025-08-07", jumlah=15,
         url="https://www.detik.com/edu/detikpedia/d-8047800/15-contoh-soal-skd-sekolah-kedinasan-2025-twk-tiu-dan-tkp-lengkap-dengan-jawaban",
         ambil="?single=1", mulai=r"\d+\. ", asal="Menurut artikel, soal dikutip dari buku Tim Garuda Eduka (2024), Taufik Hidayat (2020), dan modul Garda Cendekia."),
    dict(penyedia="detik", slug="skd-sekdin-2025-detiksumut", terbit="2025-07-17", jumlah=31,
         url="https://www.detik.com/sumut/berita/d-8015520/30-contoh-soal-skd-kedinasan-2025-lengkap-dengan-kunci-jawaban",
         ambil="?single=1", mulai=r"Soal (TWK|TIU|TKP) #\d+$", opsi_li=True),
    dict(penyedia="eksam", slug="simulasi-skd-sekdin-2025", terbit="2025-08-04", jumlah=30,
         url="https://eksam.id/blog/simulasi-skd-sekdin-2025-lengkap-dengan-pembahasan/",
         mulai={"TWK": "sebelum-A", "TIU": r"\d+\. ", "TKP": r"\d+\. [^?]+$"}),
    dict(penyedia="jadiasn", slug="tiu-cpns-2025-apa-saja", terbit="2025-06-12", jumlah=15, kategori="TIU",
         url="https://jadiasn.id/tiu-cpns-2025-apa-saja/",
         mulai=["Rian tengah", "Dito sedang", "Semua pelukis", "Sebuah riset", "Di kebun binatang", "71, 256", "264, 355",
                "8. Jika A", "9. Seorang", "10. Berapa", "[gambar ad9c471f", "[gambar 7e4ae04f", "13. Temukan",
                "14. Tentukan", "[gambar 8419778a"],
         kunci="EDDECDECDABCBAB", kunci_dari_gambar={11, 12}),
    dict(penyedia="jadiasn", slug="contoh-soal-tiu-2025", terbit="2025-07-18", jumlah=7, kategori="TIU",
         url="https://jadiasn.id/contoh-soal-tiu-2/", mulai=r"[1-7]\. (Sinonim|Antonim|Analogi|Deret Angka|Aritmatika Cerita|Persentase|Pola Gambar)$"),
    dict(penyedia="jadiasn", slug="tiu-sering-keluar-2025", terbit="2025-06-12", jumlah=10, kategori="TIU",
         url="https://jadiasn.id/soal-cpns-tiu-yang-sering-keluar-2/",
         mulai=["Apa makna yang serupa", "Jika Ibu pergi", "Empat jurnalis", "Berikut adalah deret", "Diketahui bahwa",
                "Sebuah toko elektronik", "Diberikan persamaan", "[gambar 97960979", "Tentukan gambar yang tidak", "Carilah gambar"],
         kunci="DBCCBCBDEA"),
    dict(penyedia="jadiasn", slug="prediksi-soal-cpns-2025", terbit="2025-07-24", jumlah=30,
         url="https://jadiasn.id/soal-cpns-2025/", mulai="sebelum-A"),
    dict(penyedia="jadiasn", slug="soal-tkp-sering-keluar-2025", terbit="2025-08-04", jumlah=10, kategori="TKP",
         url="https://jadiasn.id/soal-tkp-cpns-3/", mulai=r"Soal \d+: "),
    dict(penyedia="jadiasn", slug="kumpulan-soal-tkp-2025", terbit="2025-07-16", jumlah=10, kategori="TKP",
         url="https://jadiasn.id/kumpulan-soal-tkp-cpns-terbaru-2025/", mulai="sebelum-A", judul_blok=True),
    dict(penyedia="jadiasn", slug="twk-sejarah-2025", terbit="2025-07-16", jumlah=10, kategori="TWK",
         url="https://jadiasn.id/twk-sejarah-cpns-2025/", mulai="sebelum-A"),
    dict(penyedia="jadiasn", slug="soal-cat-bps-2025", terbit="2025-07-16", jumlah=15,
         url="https://jadiasn.id/contoh-soal-cat-cpns-bps/", mulai="sebelum-A"),
]

BLOK = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "div", "ol", "ul", "figure", "section", "blockquote"}
JUDUL = {"h1", "h2", "h3", "h4", "h5", "h6"}
SELINGAN = re.compile(r"(?i)^(advertisement$|scroll to continue|baca juga|sumber ?: freepik|sumber gambar)")
PENUTUP = re.compile(r"^(Soal seperti ini|Berikut adalah soal-soal|Menghadapi Tes|Bagaimana detikers|Serial Gambar$|Ketidaksamaan Gambar$"
                     r"|Silogisme$|Analitis$|Perbandingan Kuantitatif$|Soal Cerita$|Operasi Berhitung$|Deret Angka$|Analogi Gambar$)")


def blok_isi(isi, dasar_url):
    """Ratakan artikel menjadi blok (tag, teks, html, url_gambar) sesuai urutan halaman."""
    hasil, teks = [], []

    def tutup(tag):
        h = re.sub(r"\s+", " ", "".join(teks)).strip()
        teks.clear()
        if h:
            hasil.append((tag, unescape(re.sub(r"</?su[bp]>", "", h)), h, None))

    def telusuri(el, tag):
        for anak in el.children:
            if isinstance(anak, NavigableString):
                if type(anak) is NavigableString:
                    teks.append(escape(str(anak), quote=False))
            elif anak.name in {"script", "style", "iframe", "noscript", "form"}:
                continue
            elif anak.name == "br":
                tutup(tag)
            elif anak.name == "img":
                src = next((anak.get(a) for a in ("data-lazy-src", "data-src", "src") if anak.get(a) and not anak[a].startswith("data:")), None)
                if src:
                    tutup(tag)
                    src = urljoin(dasar_url, src)
                    hasil.append(("img", "[gambar " + Path(urlparse(src).path).name + "]", "", src))
            elif anak.name == "table":
                tutup(tag)
                baris = "".join("<tr>" + "".join(f"<{s.name}>{escape(s.get_text(' ', strip=True), quote=False)}</{s.name}>"
                                                    for s in tr.find_all(["td", "th"])) + "</tr>" for tr in anak.find_all("tr"))
                hasil.append(("table", anak.get_text(" ", strip=True), f"<table>{baris}</table>", None))
            elif anak.name in BLOK:
                tutup(tag)
                telusuri(anak, anak.name)
                tutup(anak.name)
            elif anak.name in {"sup", "sub"}:
                teks.append(f"<{anak.name}>{escape(anak.get_text(), quote=False)}</{anak.name}>")
            else:
                telusuri(anak, tag)

    telusuri(isi, "p")
    return [b for b in hasil if not SELINGAN.match(b[1])]


def cari_awal(blok, s):
    """Kembalikan [(indeks awal, kategori)]."""
    awal, kat, daftar = [], s.get("kategori"), list(s["mulai"]) if isinstance(s["mulai"], list) else None
    for i, (tag, teks, _, _) in enumerate(blok):
        if tag in JUDUL and not s.get("kategori"):
            m = re.search(r"\b(TWK|TIU|TKP)\b", teks)
            kat = m.group(1) if m else kat
        aturan = s["mulai"].get(kat) if isinstance(s["mulai"], dict) else s["mulai"]
        if daftar is not None:
            if daftar and teks.startswith(daftar[0]):
                awal.append((i, kat))
                daftar.pop(0)
        elif aturan == "sebelum-A":
            if re.match(r"A\. ?\S", teks):
                j = i - 1
                if s.get("judul_blok") and blok[j - 1][0] in JUDUL:
                    j -= 1
                awal.append((j, kat))
        elif aturan and kat and re.match(aturan, teks):
            awal.append((i, kat))
    if daftar:
        raise ValueError(f"Awal soal tidak ditemukan: {daftar[0]}")
    return awal


def susun(potongan):
    keluar, daftar = [], []
    for tag, teks, h, gambar in potongan + [("akhir", "", "", None)]:
        if tag == "li":
            daftar.append(f"<li>{h}</li>")
            continue
        if daftar:
            keluar.append("<ul>" + "".join(daftar) + "</ul>")
            daftar = []
        if tag == "table":
            keluar.append(h)
        elif tag == "img":
            keluar.append(f'<p><img src="{gambar}" alt="Gambar soal dari penyedia"></p>')
        elif h:
            keluar.append(f"<p>{h}</p>")
    return "".join(keluar)


def urai(blok, s):
    awal = cari_awal(blok, s)
    soal = []
    for n, (i, kat) in enumerate(awal, 1):
        bagian = blok[i:awal[n][0] if n < len(awal) else len(blok)]
        a, z = None, None
        if s.get("opsi_li"):
            a = next(j for j, b in enumerate(bagian) if b[0] == "li")
            z = a + 5
            assert all(b[0] == "li" for b in bagian[a:z]), (s["slug"], n)
        else:
            a = next((j for j, b in enumerate(bagian) if re.match(r"A\. ?\S", b[1])), None)
            if a is not None:
                z = a
                while z < len(bagian) and z - a < 5 and re.match(HURUF[z - a] + r"\. ?\S", bagian[z][1]):
                    z += 1
        if a is None:  # opsi berada di dalam gambar penyedia
            z = a = next(j for j, b in enumerate(bagian) if b[1].startswith("Pembahasan"))
            opsi = None
        else:
            opsi = [re.sub(r"^[A-E]\. ?", "", b[2]) if not s.get("opsi_li") else b[2] for b in bagian[a:z]]
            assert len(opsi) in (4, 5), (s["slug"], n, len(opsi))
        tanya, jawab = bagian[:a], bagian[z:]
        akhir = next((j for j, b in enumerate(jawab) if b[0] in JUDUL or PENUTUP.match(b[1])), len(jawab))
        jawab = jawab[:akhir]
        skor, kunci = None, None
        teks_jawab = "\n".join(b[1] for b in jawab)
        if s.get("opsi_li"):  # kunci tertulis di akhir pertanyaan
            m = re.search(r"\s*\(Jawaban: ([A-E])\)", tanya[-1][2])
            if m:
                kunci = m.group(1)
                b = tanya[-1]
                tanya[-1] = (b[0], b[1], b[2].replace(m.group(0), ""), b[3])
                jawab = [("p", "", f"Jawaban: {kunci}", None)]
            else:
                jawab = []
        if kat == "TKP" and opsi:
            nilai = [re.search(r"\s*\(([1-5])\)$", o) for o in opsi]
            if all(nilai):
                skor = [int(m.group(1)) for m in nilai]
                opsi = [o[:m.start()] for o, m in zip(opsi, nilai)]
                jawab = [("p", "", "Skor: " + ", ".join(f"{HURUF[j]} = {v}" for j, v in enumerate(skor)), None)] + jawab
            else:
                pasangan = dict(re.findall(r"Skor ([A-E]) ?= ?([1-5])", teks_jawab))
                skor = [int(pasangan[h]) for h in HURUF] if len(pasangan) == 5 else None
            if skor:
                kunci = HURUF[skor.index(max(skor))]
        if s.get("kunci"):
            kunci = s["kunci"][n - 1]
        if kunci is None:
            m = re.search(r"(?:Jawaban(?: terbaik)?|Kunci) ?: ?([A-E])\b", teks_jawab)
            if not m:
                raise ValueError(f"Kunci tidak ditemukan: {s['slug']} soal {n}")
            kunci = m.group(1)
        assert jawab and tanya, (s["slug"], n)
        soal.append(dict(number=n, category=kat, tanya=tanya, opsi=opsi, jawab=jawab, kunci=kunci, skor=skor))
    if len(soal) != s["jumlah"]:
        raise ValueError(f"{s['slug']}: diharapkan {s['jumlah']} soal, terbaca {len(soal)}")
    return soal


def proses(s, kumpul):
    folder = OUT / s["penyedia"] / "2025"
    dasar = folder / s["slug"]
    snapshot = folder / (s["slug"] + ".sumber.html")
    if not snapshot.exists():
        raw = ambil(kumpul, s["url"] + s.get("ambil", ""))
        folder.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(raw)
    sup = BeautifulSoup(snapshot.read_bytes(), "html.parser")
    judul = sup.find("h1").get_text(" ", strip=True)
    if s["terbit"] not in snapshot.read_text(errors="replace"):
        raise ValueError(f"Tanggal terbit {s['terbit']} tidak ada di halaman {s['url']}")
    isi = (sup.select_one(".detail__body-text") or sup.select_one(".elementor-widget-theme-post-content")
           or sup.select_one(".entry-content"))
    soal = urai(blok_isi(isi, s["url"]), s)

    aset = {}

    def lokalkan(h):
        for src in re.findall(r'<img src="(https?:[^"]+)"', h):
            if src not in aset:
                nama = sha256(src.encode()).hexdigest()[:18] + Path(urlparse(src).path).suffix.lower()
                tujuan = folder / "aset" / nama
                if not tujuan.exists():
                    tujuan.parent.mkdir(parents=True, exist_ok=True)
                    tujuan.write_bytes(ambil(kumpul, src))
                aset[src] = tujuan
            h = h.replace(src, "aset/" + aset[src].name)
        return h

    rekaman, badan = [], []
    for q in soal:
        tanya, jawab = lokalkan(susun(q["tanya"])), lokalkan(susun(q["jawab"]))
        opsi = q["opsi"] or ["(lihat opsi pada gambar)"] * 5
        opsi_html = [f'<div class="opt"><b>{HURUF[j]}</b><span>{o}</span></div>' for j, o in enumerate(opsi)]
        r = {"number": q["number"], "category": q["category"], "question_html": f'<div class="qs">{tanya}</div>',
             "options_html": opsi_html, "answer_html": f"<div>{jawab}</div>",
             "answer_index_from_source": str(HURUF.index(q["kunci"])), "scores_from_source": q["skor"], "source_url": s["url"],
             "options_in_image": q["opsi"] is None,
             "fingerprint": sha256((tanya + "".join(opsi)).encode()).hexdigest()}
        if q["number"] in s.get("kunci_dari_gambar", ()):
            r["key_note"] = "Penyedia menunjukkan jawaban berupa gambar; huruf opsi dicocokkan dari gambar tersebut."
        rekaman.append(r)
        badan.append(f'<article><h2>Soal {q["number"]} ({q["category"]})</h2>{r["question_html"]}{"".join(opsi_html)}'
                     f'<details><summary>Kunci dan pembahasan dari penyedia</summary>{r["answer_html"]}</details></article>')

    keterangan = f"Diterbitkan penyedia {s['terbit']}; diambil {CHECKED}. Soal latihan dari penyedia, bukan soal resmi BKN. " + s.get("asal", "")
    data = {"provider": s["penyedia"], "title": judul, "year": 2025, "published_on": s["terbit"], "source_url": s["url"],
            "checked_on": CHECKED, "questions": rekaman}
    dasar.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    kumpul.CHECKED = CHECKED
    isi_html = f"<p>{escape(keterangan.strip())}</p>" + "".join(badan)
    dasar.with_suffix(".html").write_text(kumpul.document(judul, s["url"], isi_html))
    dasar.with_suffix(".md").write_text(f"# {judul}\n\nSumber: {s['url']}\n\n" + markdownify(isi_html, heading_style="ATX").strip() + "\n")
    rel = lambda p: str(p.relative_to(ROOT))
    return {
        "provider": s["penyedia"], "kind": "scraped_public_questions", "status": "downloaded_and_extracted",
        "source_url": s["url"], "title": judul, "year": 2025, "published_on": s["terbit"], "checked_on": CHECKED,
        "local_path": rel(dasar.with_suffix(".html")),
        "local_paths": [rel(snapshot)] + [rel(dasar.with_suffix(e)) for e in (".html", ".md", ".json")],
        "question_count": len(rekaman),
        "question_count_by_category": {k: sum(r["category"] == k for r in rekaman) for k in ("TWK", "TIU", "TKP")},
        "assets": sorted(rel(p) for p in aset.values()),
        "sha256": sha256(dasar.with_suffix(".html").read_bytes()).hexdigest(),
        "source_snapshot_sha256": sha256(snapshot.read_bytes()).hexdigest(),
        "notes": ["Redaksi soal, kunci, dan pembahasan dari penyedia tanpa koreksi AI; iklan dan tautan promosi tidak disertakan.",
                  "Tahun 2025 berdasarkan tanggal terbit pada halaman penyedia."] + ([s["asal"]] if s.get("asal") else []),
    }


def main():
    kumpul = modul("kumpulkan-sumber")
    with ThreadPoolExecutor(max_workers=4) as pool:
        hasil = list(pool.map(lambda s: proses(s, kumpul), SUMBER))
    ekspor = modul("ekspor-sumber-pdf")
    ekspor.TANGGAL = "23 Desember 2026"
    for item in hasil:
        pdf = ekspor.export_page(item)
        rel = str(pdf.relative_to(ROOT))
        item["local_paths"].append(rel)
        item["pdf_pages"] = len(PdfReader(pdf).pages)
        item["pdf_sha256"] = {rel: sha256(pdf.read_bytes()).hexdigest()}
        print(item["provider"], item["question_count"], item["question_count_by_category"], item["title"], flush=True)
    jalur = ROOT / "soal/manifest-unduhan.json"
    manifest = json.loads(jalur.read_text())
    baru = {i["local_path"] for i in hasil}
    manifest["items"] = [i for i in manifest["items"] if i.get("local_path") not in baru] + hasil
    jalur.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print("Total:", sum(i["question_count"] for i in hasil))


if __name__ == "__main__":
    main()
