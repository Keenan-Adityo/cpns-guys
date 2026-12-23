#!/usr/bin/env python3
"""Ubah PDF rangkuman dan transkripsi jadwal ImajinasiFAS menjadi kisi-kisi.json.

Isi disalin dari sumber tanpa koreksi. Butuh pypdf; cukup dijalankan bila PDF sumber berubah:
  python3 scripts/urai-kisi-imajinasifas.py
"""
import json
import re
from pathlib import Path

from pypdf import PdfReader

AKAR = Path(__file__).resolve().parent.parent
FOLDER = AKAR / "soal/sumber-eksternal/imajinasifas/materi-2026"
JUMLAH = {"TWK": 67, "TIU": 58, "TKP": 40}  # tercantum di halaman pertama tiap PDF
KATA_BAB = {"nasionalisme": "twk-1", "integritas": "twk-2", "bela negara": "twk-3", "empat konsensus": "twk-4a",
            "pilar negara": "twk-4b", "bahasa indonesia": "twk-5", "verbal": "tiu-1", "numerik": "tiu-2",
            "figural": "tiu-3", "pelayanan publik": "tkp-1", "jejaring kerja": "tkp-2", "sosial budaya": "tkp-3",
            "sosbud": "tkp-3", "tik": "tkp-4", "profesionalisme": "tkp-5", "anti radikalisme": "tkp-6"}


def urai_pdf(sub):
    berkas = FOLDER / f"Rangkuman_Materi_CPNS_{sub}.pdf"
    bab, kini, tahap = [], None, None
    for hal, halaman in enumerate(PdfReader(str(berkas)).pages, 1):
        for b in (x.strip() for x in halaman.extract_text().splitlines()):
            m_bab = re.match(r"^Bab (\d)(?: \(Bagian ([AB])\))?: (.+)$", b)
            m_sub = re.match(r"^Subab (\d+)  ?(?!\()(.+)$", b)
            if not b or b.startswith("ImajinasiFAS Learning •"):
                continue
            if m_bab and "subab" not in b.lower():
                bab.append({"id": f"{sub.lower()}-{m_bab[1]}{(m_bab[2] or '').lower()}", "kat": sub,
                            "nama": b, "subab": []})
                kini, tahap = None, "bab"
            elif m_sub and bab and tahap and not re.match(r"^\d+ subab|^\d+–", m_sub[2]):
                kini = {"id": f"{bab[-1]['id']}-{m_sub[1]}", "no": int(m_sub[1]), "judul": m_sub[2],
                        "tujuan": "", "pokok": [], "hal": hal}
                bab[-1]["subab"].append(kini)
                tahap = "judul"
            elif not kini:
                continue
            elif b == "POKOK BAHASAN:":
                tahap = "pokok"
            elif tahap == "judul" and len(kini["judul"]) > 65 and len(b) < 25 and not b.endswith("."):
                kini["judul"] += " " + b  # judul panjang yang terlipat ke baris kedua
            elif tahap in ("judul", "tujuan"):
                tahap = "tujuan"
                kini["tujuan"] = (kini["tujuan"] + " " + b).strip()
            else:
                kini["pokok"].append(b)
    # Halaman pertama memuat tabel peta bab dengan pola nama yang sama; bab kosong dibuang.
    return [b for b in bab if b["subab"]]


def urai_target(teks, kenal):
    """'TIU Bab 3 Figural (Subab 1–4, 7–8)' -> daftar id subab."""
    ids = []
    for nama, rentang in re.findall(r"([^()&]+)\(Subab ([^)]+)\)", teks):
        cocok = [v for k, v in KATA_BAB.items() if re.search(rf"\b{k}\b", nama.lower())]
        if len(cocok) != 1:
            raise SystemExit(f"Bab tidak dikenali: {teks}")
        for r in rentang.split(","):
            a, _, z = r.strip().partition("–")
            ids += [f"{cocok[0]}-{n}" for n in range(int(a), int(z or a) + 1)]
    hilang = [i for i in ids if i not in kenal]
    if hilang or not ids:
        raise SystemExit(f"Subab jadwal tidak ada di PDF: {teks} {hilang}")
    return ids


def urai_jadwal(kenal):
    jadwal = []
    for b in (FOLDER / "jadwal-transkripsi.txt").read_text(encoding="utf-8").splitlines():
        if b.startswith("@"):
            jadwal.append({"id": b[1], "nama": b[3:], "hari": []})
        elif b and b[0] != "#":
            kode, target = b.split(" ", 1)
            jadwal[-1]["hari"].append({"k": kode, "t": target, "s": urai_target(target, kenal) if kode == "M" else []})
    for j in jadwal:
        semua = [i for h in j["hari"] for i in h["s"]]
        if len(j["hari"]) != 42 or sorted(semua) != sorted(kenal):
            ganda = sorted({i for i in semua if semua.count(i) > 1})
            raise SystemExit(f"Jadwal {j['id']}: {len(j['hari'])} hari, kurang {sorted(set(kenal) - set(semua))}, ganda {ganda}")
    return jadwal


def main():
    bab = []
    for sub, jumlah in JUMLAH.items():
        hasil = urai_pdf(sub)
        n = sum(len(b["subab"]) for b in hasil)
        if n != jumlah or any(not s["tujuan"] for b in hasil for s in b["subab"]):
            raise SystemExit(f"{sub}: terbaca {n} subab, seharusnya {jumlah}")
        bab += hasil
    kenal = [s["id"] for b in bab for s in b["subab"]]
    jadwal = urai_jadwal(kenal)
    (FOLDER / "kisi-kisi.json").write_text(json.dumps(
        {"penyusun": "ImajinasiFAS Learning", "mulai": "2026-12-22", "bab": bab, "jadwal": jadwal},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(kenal)} subab dalam {len(bab)} bagian; {len(jadwal)} jadwal × 42 hari, masing-masing mencakup semua subab")


if __name__ == "__main__":
    main()
