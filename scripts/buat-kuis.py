#!/usr/bin/env python3
"""Membuat halaman belajar interaktif dari soal yang sudah ada di workspace.

Keluaran (relatif terhadap --keluaran, bawaan: akar workspace):
  belajar.html                              indeks semua materi, dipisah per asal
  soal/sumber-eksternal/kuis.html           kuis soal penyedia (JadiASN, AYOCPNS, Detik, Eksam.id)
  soal/buatan-ai/latihan-dasar/kuis.html    kuis 30 soal buatan AI

Soal eksternal dibaca dari soal/sumber-eksternal/<penyedia>/latihan/*.json dan
soal/sumber-eksternal/<penyedia>/2025/*.json (satu artikel = satu sumber). Soal 2025
yang kuncinya bermasalah menurut soal/buatan-ai/pemeriksaan-2025/catatan-kunci.json
tidak dimasukkan ke kuis, tetapi tetap ada di arsip. Soal eksternal ditampilkan tanpa perubahan isi (hanya tampilannya yang berbeda). Soal buatan AI
dibaca dari berkas Markdown di soal/buatan-ai/latihan-dasar/. Kedua jenis soal
tidak pernah digabung dalam satu berkas.

Jalankan ulang setelah menambah atau memperbarui soal:
  python3 scripts/buat-kuis.py
"""

import argparse
import html
import json
import re
from datetime import date
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
KATEGORI = {"twk": "TWK", "tiu": "TIU", "tkp": "TKP"}
NAMA_KATEGORI = {
    "TWK": "Tes Wawasan Kebangsaan",
    "TIU": "Tes Intelegensia Umum",
    "TKP": "Tes Karakteristik Pribadi",
}
PENYEDIA = {"jadiasn": "JadiASN", "ayocpns": "AYOCPNS", "alfaiz": "Alfaiz", "viracun": "Viracun",
            "detik": "Detik", "eksam": "Eksam.id"}
HURUF = "ABCDE"

POLA_OPSI_JADIASN = re.compile(
    r'^<button class="opt" data-i="\d" type="button"><b>[A-E]</b><span>(.*)</span></button>$', re.S
)
POLA_OPSI_AYOCPNS = re.compile(
    r'^<li class="dp-choice"([^>]*)><span class="dp-choice-letter">[A-E]</span>'
    r'<div class="dp-choice-body dp-rich">(.*)</div>'
    r'<span aria-hidden="true" class="dp-choice-status"></span></li>$',
    re.S,
)


def bersihkan(h: str) -> str:
    """Buang skrip dan atribut event dari HTML penyedia sebelum disematkan."""
    h = re.sub(r"<script\b.*?</script\s*>", "", h, flags=re.S | re.I)
    h = re.sub(r"""\son[a-z]+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)""", "", h, flags=re.I)
    return re.sub(r"javascript:", "", h, flags=re.I)


def judul_dari_slug(slug: str) -> str:
    return " ".join(k.capitalize() for k in slug.split("-"))


# ---------------------------------------------------------------- soal eksternal


def baca_paket_eksternal(sumber: Path):
    paket = []
    for berkas in sorted(sumber.glob("soal/sumber-eksternal/*/latihan/*.json")):
        penyedia = berkas.parent.parent.name
        data = json.loads(berkas.read_text(encoding="utf-8"))
        awalan, _, sisa = berkas.stem.partition("-")
        kat = KATEGORI.get(awalan)
        if not kat:
            raise SystemExit(f"Kategori tidak dikenali dari nama berkas: {berkas}")
        if penyedia == "ayocpns":
            judul = f"Pembahasan publik {kat}"
        else:
            judul = judul_dari_slug(sisa)
        soal = [ubah_soal_eksternal(penyedia, kat, q, berkas) for q in data["questions"]]
        rel = berkas.relative_to(sumber).with_suffix("")
        paket.append(
            {
                "id": f"{penyedia}/{berkas.stem}",
                "penyedia": PENYEDIA.get(penyedia, penyedia),
                "kat": kat,
                "judul": judul,
                "url": data.get("source_url", ""),
                "diperiksa": data.get("checked_on", ""),
                "rel": str(rel),
                "qs": soal,
            }
        )
    paket += baca_paket_2025(sumber)
    urutan = list(KATEGORI.values())
    return sorted(paket, key=lambda p: (urutan.index(p["kat"]), "tahun" in p, p["penyedia"] != "JadiASN", p["judul"]))


def baca_paket_2025(sumber: Path):
    """Satu artikel bisa memuat TWK, TIU, dan TKP; pecah per kategori, tetap satu sumber per paket."""
    catatan = json.loads((sumber / "soal/buatan-ai/pemeriksaan-2025/catatan-kunci.json").read_text(encoding="utf-8"))
    lewati = {(c["berkas"], c["nomor"]) for c in catatan["catatan"] if c["keluarkan_dari_kuis"]}
    paket = []
    for berkas in sorted(sumber.glob("soal/sumber-eksternal/*/2025/*.json")):
        data = json.loads(berkas.read_text(encoding="utf-8"))
        rel = str(berkas.relative_to(sumber))
        dasar = rel[: -len(".json")]
        folder = str(Path(rel).parent.relative_to("soal/sumber-eksternal"))
        for kat in KATEGORI.values():
            soal = []
            for q in data["questions"]:
                if q["category"] != kat or (rel, q["number"]) in lewati:
                    continue
                gambar = lambda h: bersihkan(h).replace('src="aset/', f'src="{folder}/aset/')
                skor = q["scores_from_source"]
                soal.append({
                    "n": q["number"], "q": gambar(q["question_html"]),
                    "o": [gambar(re.search(r"<span>(.*)</span>", o, re.S).group(1)) for o in q["options_html"]],
                    # TKP tanpa bobot lengkap dari penyedia dinilai dari kunci terbaiknya saja.
                    "t": "s" if skor else "b", "k": int(q["answer_index_from_source"]), "s": skor,
                    "p": gambar(q["answer_html"]), "u": q["source_url"]})
            if soal:
                paket.append({"id": f"{Path(dasar).parts[2]}/2025/{berkas.stem}/{kat.lower()}",
                              "penyedia": PENYEDIA[data["provider"]], "kat": kat, "tahun": 2025,
                              "judul": "[2025] " + data["title"], "url": data["source_url"],
                              "diperiksa": data["checked_on"], "rel": dasar, "qs": soal})
    return paket


def ubah_soal_eksternal(penyedia, kat, q, berkas):
    opsi, skor, kunci = [], [], None
    for i, o in enumerate(q["options_html"]):
        m = POLA_OPSI_JADIASN.match(o)
        if m:
            opsi.append(bersihkan(m.group(1)))
            continue
        m = POLA_OPSI_AYOCPNS.match(o)
        if not m:
            raise SystemExit(f"Format opsi tidak dikenal: {berkas} soal {q['number']}")
        atribut, isi = m.groups()
        opsi.append(bersihkan(isi))
        if "data-dp-correct" in atribut:
            kunci = i
        poin = re.search(r'data-dp-point="(\d+)"', atribut)
        skor.append(int(poin.group(1)) if poin else 0)

    pembahasan = bersihkan(q["answer_html"])
    if kat == "TKP":
        if penyedia == "jadiasn":
            pasangan = dict(re.findall(r"([A-E]) = (\d)", q["answer_html"]))
            skor = [int(pasangan[h]) for h in HURUF[: len(opsi)]]
        if len(skor) != len(opsi) or max(skor) == 0:
            raise SystemExit(f"Skor TKP tidak lengkap: {berkas} soal {q['number']}")
        jenis, kunci = "s", skor.index(max(skor))
    else:
        jenis, skor = "b", None
        if kunci is None and q.get("answer_index_from_source") not in (None, ""):
            kunci = int(q["answer_index_from_source"])
        if kunci is None:
            raise SystemExit(f"Kunci tidak ditemukan: {berkas} soal {q['number']}")
    return {
        "n": q["number"],
        "q": bersihkan(q["question_html"]),
        "o": opsi,
        "t": jenis,
        "k": kunci,
        "s": skor,
        "p": pembahasan,
        "u": q.get("source_url", ""),
    }


# ---------------------------------------------------------------- soal buatan AI


def md_inline(teks: str) -> str:
    t = html.escape(teks, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", t)


def md_blok(baris):
    """Ubah potongan Markdown sederhana (paragraf dan tabel) menjadi HTML."""
    keluaran, paragraf, tabel = [], [], []

    def tutup_paragraf():
        if paragraf:
            keluaran.append("<p>" + "<br>".join(md_inline(b) for b in paragraf) + "</p>")
            paragraf.clear()

    def tutup_tabel():
        if tabel:
            baris_html = []
            for j, b in enumerate(r for r in tabel if not re.match(r"^\|[\s:|-]+\|$", r)):
                sel = [c.strip() for c in b.strip().strip("|").split("|")]
                tag = "th" if j == 0 else "td"
                baris_html.append("<tr>" + "".join(f"<{tag}>{md_inline(c)}</{tag}>" for c in sel) + "</tr>")
            keluaran.append("<table>" + "".join(baris_html) + "</table>")
            tabel.clear()

    for b in baris:
        if b.startswith("|"):
            tutup_paragraf()
            tabel.append(b)
        elif not b.strip():
            tutup_paragraf()
            tutup_tabel()
        else:
            tutup_tabel()
            paragraf.append(b.strip())
    tutup_paragraf()
    tutup_tabel()
    return "".join(keluaran)


def baca_paket_ai(sumber: Path):
    folder = sumber / "soal/buatan-ai/latihan-dasar"
    teks_soal = (folder / "latihan-dasar-30-soal.md").read_text(encoding="utf-8").splitlines()
    teks_kunci = (folder / "kunci-dan-pembahasan.md").read_text(encoding="utf-8").splitlines()

    # Kunci TWK/TIU: | n | X | alasan |; bobot TKP: | n | a | b | c | d | e | X |
    kunci, bobot = {}, {}
    for b in teks_kunci:
        sel = [c.strip() for c in b.strip().strip("|").split("|")] if b.startswith("|") else []
        if len(sel) == 3 and sel[0].isdigit():
            kunci[int(sel[0])] = (HURUF.index(sel[1]), sel[2])
        elif len(sel) == 7 and sel[0].isdigit():
            bobot[int(sel[0])] = [int(x) for x in sel[1:6]]

    # Pembahasan TKP: bagian "### n. judul" di berkas kunci.
    alasan_tkp, nomor, isi = {}, None, []
    for b in teks_kunci + ["## akhir"]:
        m = re.match(r"^#{2,3} (?:(\d+)\. )?", b)
        if m:
            if nomor:
                alasan_tkp[nomor] = md_blok(isi)
            nomor = int(m.group(1)) if m.group(1) else None
            isi = []
        elif nomor:
            isi.append(b)

    soal, kat, nomor, judul, isi = [], None, None, None, []

    def simpan():
        if not nomor:
            return
        badan = [b for b in isi if not re.match(r"^[A-E]\. ", b)]
        opsi = [md_inline(b[3:]) for b in isi if re.match(r"^[A-E]\. ", b)]
        if len(opsi) != 5:
            raise SystemExit(f"Soal AI nomor {nomor} tidak memiliki 5 opsi")
        if kat == "TKP":
            s = bobot[nomor]
            k, t, p = s.index(max(s)), "s", alasan_tkp.get(nomor, "")
            p = "<p><b>Bobot latihan (buatan AI):</b> " + ", ".join(
                f"{HURUF[i]} = {v}" for i, v in enumerate(s)) + f". Pilihan tertinggi: <b>{HURUF[k]}</b>.</p>" + p
        else:
            k, alasan = kunci[nomor]
            s, t = None, "b"
            p = f"<p><b>Kunci (buatan AI): {HURUF[k]}</b></p><p>{md_inline(alasan)}</p>"
        soal.append({"n": nomor, "kat": kat, "judul": judul, "q": md_blok(badan), "o": opsi,
                     "t": t, "k": k, "s": s, "p": p, "u": ""})

    for b in teks_soal:
        m_bagian = re.match(r"^## [A-C]\. .*— (TWK|TIU|TKP)", b)
        m_soal = re.match(r"^### (\d+)\. (.+)$", b)
        if b.startswith("## "):
            simpan()
            nomor = None
            kat = m_bagian.group(1) if m_bagian else None
        elif m_soal and kat:
            simpan()
            nomor, judul, isi = int(m_soal.group(1)), m_soal.group(2), []
        elif nomor:
            isi.append(b)
    simpan()

    if len(soal) != 30:
        raise SystemExit(f"Diharapkan 30 soal AI, terbaca {len(soal)}")
    paket = []
    for kat_ in ("TWK", "TIU", "TKP"):
        qs = [dict(q, q=f"<p class='topik'>{html.escape(q['judul'])}</p>" + q["q"])
              for q in soal if q["kat"] == kat_]
        for q in qs:
            del q["kat"], q["judul"]
        paket.append({"id": f"ai/{kat_.lower()}", "penyedia": "Buatan AI", "kat": kat_,
                      "judul": f"Latihan dasar {kat_}", "url": "", "diperiksa": "",
                      "rel": "soal/buatan-ai/latihan-dasar/latihan-dasar-30-soal", "qs": qs})
    return paket


# ---------------------------------------------------------------- halaman kuis

CSS_DASAR = """
:root{--bg:#f6f8fa;--kartu:#fff;--teks:#16324a;--redup:#5b7083;--garis:#d5e0e8;--aksen:#14707a;
--aksen-muda:#e3f2f3;--benar:#1d7a46;--benar-muda:#e4f5ea;--salah:#b3261e;--salah-muda:#fbe9e7;--kuning:#8a6100;--kuning-muda:#fdf3dc}
@media (prefers-color-scheme:dark){:root{--bg:#0f1820;--kartu:#16232e;--teks:#e3ecf2;--redup:#9fb2c1;--garis:#2b3d4c;
--aksen:#5cc3cc;--aksen-muda:#15353a;--benar:#6fd39a;--benar-muda:#16352455;--salah:#ff8a80;--salah-muda:#4a1d1a55;--kuning:#f2c46b;--kuning-muda:#3d321655}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--teks);font:17px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:860px;margin:0 auto;padding:20px 16px 80px}
h1{font-size:1.6rem;line-height:1.25;margin:.4em 0}h2{font-size:1.2rem;margin:1.6em 0 .5em}
a{color:var(--aksen)}
.asal{background:var(--aksen-muda);border-left:4px solid var(--aksen);padding:10px 14px;border-radius:8px;font-size:.92rem}
.asal.ai{background:var(--kuning-muda);border-color:var(--kuning)}
.kartu{background:var(--kartu);border:1px solid var(--garis);border-radius:12px;padding:16px 18px;margin:12px 0}
button,.tombol{font:inherit;border-radius:10px;border:1px solid var(--garis);background:var(--kartu);color:var(--teks);
padding:9px 16px;cursor:pointer;text-decoration:none;display:inline-block}
button.utama,.tombol.utama{background:var(--aksen);border-color:var(--aksen);color:#fff;font-weight:600}
@media (prefers-color-scheme:dark){button.utama,.tombol.utama{color:#06221f}}
button:disabled{opacity:.45;cursor:default}
.redup{color:var(--redup);font-size:.9rem}
table{border-collapse:collapse;max-width:100%}td,th{border:1px solid var(--garis);padding:5px 9px}
svg,img{max-width:100%;height:auto;vertical-align:middle}
"""

CSS_KUIS = """
.chip{border-radius:999px;padding:5px 14px;font-size:.92rem}.chip.aktif{background:var(--aksen);border-color:var(--aksen);color:#fff}
.paket{display:flex;gap:10px;align-items:flex-start;padding:9px 4px;border-bottom:1px solid var(--garis)}
.paket:last-child{border-bottom:0}.paket label{flex:1;cursor:pointer}.paket input{margin-top:6px;width:18px;height:18px}
.lencana{font-size:.75rem;font-weight:700;border-radius:6px;padding:1px 7px;background:var(--aksen-muda);color:var(--aksen);margin-right:6px}
.atur{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));align-items:center}
.atur label{display:flex;gap:8px;align-items:center}
.baris-tombol{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid var(--garis)}
.bar .isi{flex:1;min-width:0}.bar .jam{font-variant-numeric:tabular-nums;font-weight:700}
.kemajuan{height:5px;background:var(--garis);border-radius:5px;overflow:hidden;margin-top:4px}.kemajuan div{height:100%;background:var(--aksen)}
.soal .qs,.soal .dp-rich{margin-bottom:6px}.topik{font-weight:700;color:var(--redup);font-size:.9rem;margin:0}
.fseq,.fopts{display:flex;flex-wrap:wrap;gap:12px;align-items:center}
.opsi{display:flex;flex-direction:column;gap:9px;margin-top:14px}
.opsi button{display:flex;gap:12px;text-align:left;align-items:flex-start;padding:11px 14px;width:100%}
.opsi button .h{font-weight:700;min-width:1.4em}.opsi button .x{flex:1}.opsi button .skor{font-weight:700;font-size:.85rem}
.opsi button:hover:not(:disabled){border-color:var(--aksen)}
.opsi button.pilih{border:2px solid var(--aksen);background:var(--aksen-muda)}
.opsi button.benar{border:2px solid var(--benar);background:var(--benar-muda)}
.opsi button.salah{border:2px solid var(--salah);background:var(--salah-muda)}
.opsi button:disabled{opacity:1;cursor:default}
.umpan{font-weight:700;margin:14px 0 4px}.umpan.ok{color:var(--benar)}.umpan.no{color:var(--salah)}.umpan.mid{color:var(--kuning)}
.bahas{background:var(--bg);border:1px solid var(--garis);border-radius:10px;padding:10px 14px;margin-top:10px}
.bahas .dp-result{display:none}.bahas .dp-key-scores{display:flex;gap:10px;flex-wrap:wrap}.bahas .dp-explanation-title{font-weight:700}
.kisi{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}.kisi button{width:42px;padding:6px 0;font-size:.85rem}
.kisi button.sudah{background:var(--aksen-muda);border-color:var(--aksen)}.kisi button.kini{outline:2px solid var(--aksen)}
.ringkas{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.ringkas .kartu{margin:0;text-align:center}.ringkas b{display:block;font-size:1.6rem}
details.hasil{border-bottom:1px solid var(--garis);padding:8px 0}details.hasil summary{cursor:pointer}
.ok{color:var(--benar)}.no{color:var(--salah)}.mid{color:var(--kuning)}
.kbd{font-size:.8rem;color:var(--redup)}
"""

JS_KUIS = r"""
const BANK = __BANK__;
const $ = s => document.querySelector(s);
const HURUF = 'ABCDE';
const KUNCI_SALAH = 'kuis:' + BANK.id + ':salah', KUNCI_RIWAYAT = 'kuis:' + BANK.id + ':riwayat';
const simpanan = {
  get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d } catch (e) { return d } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)) } catch (e) {} }
};
const semuaSoal = {};
BANK.sets.forEach(p => p.qs.forEach(q => { q.id = p.id + '#' + q.n; q.paket = p; semuaSoal[q.id] = q }));

let filterKat = 'Semua', sesi = null, detik = null;

function acak(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]] } return a }
function fmtWaktu(s) { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0') }
function poin(q, j) { if (j == null) return 0; return q.t === 's' ? q.s[j] : (j === q.k ? 5 : 0) }
function terbaik(q, j) { return j != null && (q.t === 's' ? q.s[j] === Math.max(...q.s) : j === q.k) }

// ------------------------------------------------------------ menu
function menu() {
  hentikanJam(); sesi = null;
  const salah = Object.keys(simpanan.get(KUNCI_SALAH, {})).filter(id => semuaSoal[id]);
  const riwayat = simpanan.get(KUNCI_RIWAYAT, []);
  const kats = ['Semua', ...new Set(BANK.sets.map(p => p.kat))];
  const terakhir = {};
  riwayat.forEach(r => (r.paket || []).forEach(id => { if (!terakhir[id]) terakhir[id] = r }));
  const daftar = BANK.sets.filter(p => filterKat === 'Semua' || p.kat === filterKat).map(p => {
    const r = terakhir[p.id];
    const info = r && r.paket.length === 1 ? ` · terakhir: ${r.nilai}/${r.maks}` : '';
    return `<div class="paket"><input type="checkbox" id="p-${p.id}" value="${p.id}">
      <label for="p-${p.id}"><span class="lencana">${p.kat}</span>${p.judul}
      <div class="redup">${p.penyedia} · ${p.qs.length} soal${info}</div></label></div>`
  }).join('');
  $('#app').innerHTML = `
  <h2>1. Pilih paket</h2>
  <div class="baris-tombol" style="margin-top:0">${kats.map(k => `<button class="chip ${k === filterKat ? 'aktif' : ''}" data-kat="${k}">${k}</button>`).join('')}</div>
  <div class="kartu">
    <div class="paket"><input type="checkbox" id="semua"><label for="semua"><b>Pilih semua yang tampil</b></label></div>
    ${daftar}
  </div>
  <h2>2. Atur latihan</h2>
  <div class="kartu atur">
    <label><input type="radio" name="mode" value="latihan" checked> <span><b>Latihan</b><br><span class="redup">Pembahasan muncul setelah menjawab</span></span></label>
    <label><input type="radio" name="mode" value="ujian"> <span><b>Simulasi berwaktu</b><br><span class="redup">1 menit/soal, nilai di akhir</span></span></label>
    <label><input type="checkbox" id="acak"> Acak urutan soal</label>
    <label>Maksimal <input type="number" id="maks" min="1" placeholder="semua" style="width:90px;font:inherit;padding:4px 8px"> soal</label>
  </div>
  <div class="baris-tombol">
    <button class="utama" id="mulai">Mulai</button>
    <button id="ulang-salah" ${salah.length ? '' : 'disabled'}>Ulangi soal yang pernah salah (${salah.length})</button>
  </div>
  <p class="redup" id="pesan"></p>
  ${riwayat.length ? `<h2>Riwayat</h2><div class="kartu">${riwayat.slice(0, 12).map(r =>
    `<div>${r.tgl} · ${r.mode === 'ujian' ? 'Simulasi' : 'Latihan'} · ${r.judul} — <b>${r.benar}/${r.jumlah}</b> terbaik, nilai ${r.nilai}/${r.maks}, ${fmtWaktu(r.durasi)}</div>`).join('')}
    <div class="baris-tombol"><button id="hapus-riwayat">Hapus riwayat &amp; catatan salah</button></div></div>` : ''}`;
  document.querySelectorAll('.chip').forEach(b => b.onclick = () => { filterKat = b.dataset.kat; menu() });
  $('#semua').onchange = e => document.querySelectorAll('.paket input[value]').forEach(c => c.checked = e.target.checked);
  $('#mulai').onclick = () => {
    const ids = [...document.querySelectorAll('.paket input[value]:checked')].map(c => c.value);
    if (!ids.length) { $('#pesan').textContent = 'Pilih minimal satu paket dulu.'; return }
    let qs = BANK.sets.filter(p => ids.includes(p.id)).flatMap(p => p.qs);
    mulai(qs, ids, ids.length === 1 ? BANK.sets.find(p => p.id === ids[0]).judul : ids.length + ' paket');
  };
  $('#ulang-salah').onclick = () => mulai(salah.map(id => semuaSoal[id]), [], 'Soal yang pernah salah');
  const h = $('#hapus-riwayat');
  if (h) h.onclick = () => { simpanan.set(KUNCI_RIWAYAT, []); simpanan.set(KUNCI_SALAH, {}); menu() };
  window.scrollTo(0, 0);
}

function mulai(qs, paket, judul, opsi) {
  const mode = opsi?.mode ?? document.querySelector('input[name=mode]:checked')?.value ?? 'latihan';
  qs = [...qs];
  if (opsi?.acak ?? $('#acak')?.checked) acak(qs);
  const maks = parseInt(opsi?.maks ?? $('#maks')?.value);
  if (maks > 0) qs = qs.slice(0, maks);
  sesi = { qs, jawab: qs.map(() => null), i: 0, mode, paket, judul, mulai: Date.now(), batas: qs.length * 60 };
  if (mode === 'ujian') mulaiJam();
  tampilSoal();
}

// ------------------------------------------------------------ jam
function mulaiJam() { hentikanJam(); detik = setInterval(() => { perbaruiJam(); if (sisa() <= 0) selesai() }, 1000) }
function hentikanJam() { if (detik) clearInterval(detik); detik = null }
function terpakai() { return (Date.now() - sesi.mulai) / 1000 }
function sisa() { return sesi.batas - terpakai() }
function perbaruiJam() { const j = $('#jam'); if (j) j.textContent = sesi.mode === 'ujian' ? '⏱ ' + fmtWaktu(sisa()) : fmtWaktu(terpakai()) }

// ------------------------------------------------------------ soal
function tampilSoal() {
  const { qs, i, mode } = sesi, q = qs[i], j = sesi.jawab[i];
  const dijawab = sesi.jawab.filter(x => x != null).length;
  const latihanSelesai = mode === 'latihan' && j != null;
  const opsi = q.o.map((o, n) => {
    let kls = '', skor = '';
    if (latihanSelesai) {
      if (q.t === 's') { kls = n === q.k ? 'benar' : (n === j ? 'pilih' : ''); skor = `<span class="skor">${q.s[n]}</span>` }
      else kls = n === q.k ? 'benar' : (n === j ? 'salah' : '');
    } else if (n === j) kls = 'pilih';
    return `<button data-n="${n}" class="${kls}" ${latihanSelesai ? 'disabled' : ''}><span class="h">${HURUF[n]}</span><span class="x">${o}</span>${skor}</button>`
  }).join('');
  let umpan = '';
  if (latihanSelesai) {
    const p = poin(q, j);
    const [kls, teks] = q.t === 's'
      ? (p === Math.max(...q.s) ? ['ok', `Pilihan terbaik! Skor ${p}/5`] : [p >= 3 ? 'mid' : 'no', `Skor ${p}/5 — pilihan terbaik: ${HURUF[q.k]}`])
      : (j === q.k ? ['ok', 'Benar! +5'] : ['no', `Kurang tepat. Jawaban: ${HURUF[q.k]}`]);
    umpan = `<p class="umpan ${kls}">${teks}</p><div class="bahas">${q.p}${q.u ? `<p class="redup"><a href="${q.u}" target="_blank" rel="noopener">Lihat di sumber asli</a></p>` : ''}</div>`;
  }
  const akhir = i === qs.length - 1;
  $('#app').innerHTML = `
  <div class="bar"><div class="isi"><b>Soal ${i + 1}/${qs.length}</b> <span class="redup">· <span class="lencana">${q.paket.kat}</span>${q.paket.penyedia} — ${q.paket.judul} no. ${q.n}</span>
    <div class="kemajuan"><div style="width:${100 * dijawab / qs.length}%"></div></div></div>
    <span class="jam" id="jam"></span><button id="akhiri">Akhiri</button></div>
  <div class="kartu soal">${q.q}<div class="opsi">${opsi}</div>${umpan}</div>
  <div class="baris-tombol">
    <button id="mundur" ${i === 0 ? 'disabled' : ''}>← Sebelumnya</button>
    ${mode === 'latihan'
      ? `<button class="utama" id="maju" ${j == null ? 'disabled' : ''}>${akhir ? 'Lihat hasil' : 'Berikutnya →'}</button>`
      : (akhir ? `<button class="utama" id="selesai">Selesai &amp; nilai</button>` : `<button class="utama" id="maju">Berikutnya →</button>`)}
  </div>
  ${mode === 'ujian' ? `<div class="kisi">${qs.map((_, n) => `<button data-ke="${n}" class="${sesi.jawab[n] != null ? 'sudah' : ''} ${n === i ? 'kini' : ''}">${n + 1}</button>`).join('')}</div>` : ''}
  <p class="kbd">Pintasan: tombol A–E untuk menjawab, → / Enter untuk lanjut, ← untuk kembali.</p>`;
  perbaruiJam();
  if (mode === 'latihan' && !detik) detik = setInterval(perbaruiJam, 1000);
  document.querySelectorAll('.opsi button').forEach(b => b.onclick = () => jawab(+b.dataset.n));
  document.querySelectorAll('.kisi button').forEach(b => b.onclick = () => pindah(+b.dataset.ke));
  $('#mundur').onclick = () => pindah(i - 1);
  const maju = $('#maju'); if (maju) maju.onclick = () => akhir ? selesai() : pindah(i + 1);
  const sel = $('#selesai'); if (sel) sel.onclick = () => selesai();
  $('#akhiri').onclick = () => selesai();
  window.scrollTo(0, 0);
}

function jawab(n) {
  if (sesi.mode === 'latihan' && sesi.jawab[sesi.i] != null) return;
  sesi.jawab[sesi.i] = n;
  if (sesi.mode === 'latihan') catatSalah(sesi.qs[sesi.i], n);
  tampilSoal();
}
function pindah(i) { if (i >= 0 && i < sesi.qs.length) { sesi.i = i; tampilSoal() } }

function catatSalah(q, j) {
  const salah = simpanan.get(KUNCI_SALAH, {});
  if (terbaik(q, j)) delete salah[q.id]; else salah[q.id] = 1;
  simpanan.set(KUNCI_SALAH, salah);
}

// ------------------------------------------------------------ hasil
function selesai() {
  if (!sesi) return;
  hentikanJam();
  const { qs, jawab, mode } = sesi;
  const durasi = Math.min(terpakai(), mode === 'ujian' ? sesi.batas : Infinity);
  if (mode === 'ujian') qs.forEach((q, n) => catatSalah(q, jawab[n]));
  const perKat = {};
  let benar = 0, nilai = 0;
  qs.forEach((q, n) => {
    const k = perKat[q.paket.kat] ??= { jumlah: 0, benar: 0, nilai: 0, dijawab: 0 };
    k.jumlah++; k.nilai += poin(q, jawab[n]); if (jawab[n] != null) k.dijawab++;
    if (terbaik(q, jawab[n])) { k.benar++; benar++ }
    nilai += poin(q, jawab[n]);
  });
  const maks = qs.length * 5;
  const riwayat = simpanan.get(KUNCI_RIWAYAT, []);
  riwayat.unshift({ tgl: new Date().toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' }), mode, judul: sesi.judul,
    paket: sesi.paket, benar, jumlah: qs.length, nilai, maks, durasi: Math.round(durasi) });
  simpanan.set(KUNCI_RIWAYAT, riwayat.slice(0, 50));

  const salahSesi = qs.filter((q, n) => !terbaik(q, jawab[n]));
  $('#app').innerHTML = `
  <h2>Hasil: ${sesi.judul}</h2>
  <div class="ringkas">
    <div class="kartu"><b>${benar}/${qs.length}</b>jawaban terbaik</div>
    <div class="kartu"><b>${nilai}/${maks}</b>nilai</div>
    <div class="kartu"><b>${fmtWaktu(durasi)}</b>waktu</div>
  </div>
  <div class="kartu">${Object.entries(perKat).map(([k, v]) =>
    `<div><span class="lencana">${k}</span>${k === 'TKP' ? `nilai ${v.nilai}/${v.jumlah * 5} (${v.benar} pilihan terbaik)` : `${v.benar}/${v.jumlah} benar (nilai ${v.nilai})`}${v.dijawab < v.jumlah ? ` · ${v.jumlah - v.dijawab} tidak dijawab` : ''}</div>`).join('')}
    <p class="redup">Nilai di sini hanya untuk latihan: benar TWK/TIU = 5, TKP = bobot pilihan 1–5 dari sumber soal. Bukan perkiraan nilai SKD resmi.</p></div>
  <div class="baris-tombol">
    ${salahSesi.length ? `<button class="utama" id="ulang">Ulangi ${salahSesi.length} soal yang belum tepat</button>` : ''}
    <button id="menu">Kembali ke menu</button>
  </div>
  <h2>Pembahasan per soal</h2>
  <div class="kartu">${qs.map((q, n) => {
    const j = jawab[n], ok = terbaik(q, j);
    const st = j == null ? '<span class="no">— tidak dijawab</span>' : ok ? '<span class="ok">✓</span>' : '<span class="no">✗</span>';
    const rinci = q.t === 's' ? `jawabanmu ${j == null ? '-' : HURUF[j] + ' (skor ' + q.s[j] + ')'}, terbaik ${HURUF[q.k]}` : `jawabanmu ${j == null ? '-' : HURUF[j]}, kunci ${HURUF[q.k]}`;
    return `<details class="hasil" ${ok ? '' : ''}><summary>${st} <b>${n + 1}.</b> <span class="lencana">${q.paket.kat}</span>${q.paket.judul} no. ${q.n} <span class="redup">— ${rinci}</span></summary>
      <div class="soal">${q.q}<ol type="A">${q.o.map((o, m) => `<li class="${m === q.k ? 'ok' : (m === j ? 'no' : '')}">${o}${q.t === 's' ? ` <b>(${q.s[m]})</b>` : ''}</li>`).join('')}</ol></div>
      <div class="bahas">${q.p}</div></details>`
  }).join('')}</div>`;
  const u = $('#ulang'); if (u) u.onclick = () => mulai(salahSesi, sesi.paket, 'Ulangan: ' + sesi.judul, { mode: sesi.mode, acak: false });
  $('#menu').onclick = menu;
  sesi.selesai = true;
  window.scrollTo(0, 0);
}

document.addEventListener('keydown', e => {
  if (!sesi || sesi.selesai || e.target.matches?.('input,textarea') || e.metaKey || e.ctrlKey || e.altKey) return;
  const n = HURUF.indexOf(e.key.toUpperCase());
  if (n >= 0 && n < sesi.qs[sesi.i].o.length) { jawab(n); return }
  if (e.key === 'ArrowRight' || e.key === 'Enter') { const m = $('#maju') || $('#selesai'); if (m && !m.disabled) m.click() }
  if (e.key === 'ArrowLeft') pindah(sesi.i - 1);
});

const awal = decodeURIComponent((location.hash.match(/set=([^&]+)/) || [])[1] || '');
const paketAwal = BANK.sets.find(p => p.id === awal);
if (paketAwal) mulai(paketAwal.qs, [paketAwal.id], paketAwal.judul, { mode: 'latihan', acak: false }); else menu();
"""


def halaman_kuis(bank, judul, asal_html, kelas_asal, kembali):
    data = json.dumps(bank, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(judul)}</title><style>{CSS_DASAR}{CSS_KUIS}</style></head>
<body><main>
<p class="redup"><a href="{kembali}">← Halaman belajar</a></p>
<h1>{html.escape(judul)}</h1>
<div class="asal {kelas_asal}">{asal_html}</div>
<div id="app"><p>Memuat… Jika tulisan ini tidak hilang, aktifkan JavaScript di browser.</p></div>
</main><script>{JS_KUIS.replace("__BANK__", data)}</script></body></html>
"""


# ---------------------------------------------------------------- indeks


def tautan_berkas(sumber: Path, dasar: str, label_html="Baca"):
    """Tautan HTML/PDF yang benar-benar ada untuk berkas dasar tanpa ekstensi."""
    bagian = []
    if (sumber / f"{dasar}.html").exists():
        bagian.append(f'<a href="{dasar}.html">{label_html}</a>')
    if (sumber / f"{dasar}.pdf").exists():
        bagian.append(f'<a href="{dasar}.pdf">PDF</a>')
    return " · ".join(bagian)


def judul_html(berkas: Path) -> str:
    m = re.search(r"<title>(.*?)</title>", berkas.read_text(encoding="utf-8", errors="ignore"), re.S)
    return html.unescape(m.group(1)).strip() if m else judul_dari_slug(berkas.stem)


def halaman_indeks(sumber: Path, eksternal, ai):
    hari_ini = date.today().isoformat()
    jml_eks = {}
    for p in eksternal:
        jml_eks[p["penyedia"]] = jml_eks.get(p["penyedia"], 0) + len(p["qs"])
    total_eks = sum(jml_eks.values())
    total_ai = sum(len(p["qs"]) for p in ai)

    # Latihan eksternal per kategori
    blok_latihan = []
    for kat in ("TWK", "TIU", "TKP"):
        baris = []
        for p in (x for x in eksternal if x["kat"] == kat):
            baris.append(
                f'<tr><td>{html.escape(p["judul"])}<div class="redup">{p["penyedia"]} · {len(p["qs"])} soal</div></td>'
                f'<td><a class="tombol utama kecil" href="soal/sumber-eksternal/kuis.html#set={p["id"]}">Kerjakan</a></td>'
                f'<td>{tautan_berkas(sumber, p["rel"], "Baca + pembahasan")}</td></tr>'
            )
        jumlah = sum(len(p["qs"]) for p in eksternal if p["kat"] == kat)
        blok_latihan.append(
            f'<details class="kartu" open><summary><b>{kat}</b> — {NAMA_KATEGORI[kat]} '
            f'<span class="redup">({jumlah} soal)</span></summary><table class="daftar">{"".join(baris)}</table></details>'
        )

    # Materi bacaan eksternal
    materi = []
    for berkas in sorted(sumber.glob("soal/sumber-eksternal/*/materi/*.html")):
        if berkas.name.endswith(".sumber.html"):
            continue
        dasar = str(berkas.relative_to(sumber).with_suffix(""))
        penyedia = PENYEDIA.get(berkas.parent.parent.name, berkas.parent.parent.name)
        materi.append(f"<li>{html.escape(judul_html(berkas))} <span class='redup'>({penyedia})</span> — "
                      f"{tautan_berkas(sumber, dasar)}</li>")

    # PDF dan soal bergambar
    lain = []
    for pdf in sorted(sumber.glob("soal/sumber-eksternal/jadiasn/pdf/*.pdf")):
        lain.append(f'<li>JadiASN — {judul_dari_slug(pdf.stem)} (PDF asli dengan pembahasan): '
                    f'<a href="{pdf.relative_to(sumber)}">PDF</a></li>')
    for penyedia in ("alfaiz", "viracun"):
        dasar = f"soal/sumber-eksternal/{penyedia}/soal-gambar-telegram/kumpulan-soal"
        if (sumber / f"{dasar}.html").exists():
            lain.append(f"<li>{PENYEDIA[penyedia]} — soal bergambar dari kanal publik "
                        f"(tanpa kunci): {tautan_berkas(sumber, dasar, 'Lihat')}</li>")
    for pdf in sorted(sumber.glob("soal/sumber-eksternal/alfaiz/*.pdf")):
        lain.append(f'<li>Alfaiz — {judul_dari_slug(pdf.stem)}: <a href="{pdf.relative_to(sumber)}">PDF</a></li>')

    resmi = [f'<li>{judul_dari_slug(p.stem)}: <a href="{p.relative_to(sumber)}">PDF</a></li>'
             for p in sorted(sumber.glob("soal/sumber-eksternal/resmi/pdf/*.pdf"))]

    rincian_eks = ", ".join(f"{k} {v}" for k, v in sorted(jml_eks.items()))
    return f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Belajar CPNS — mulai di sini</title><style>{CSS_DASAR}
.daftar{{width:100%;border:0}}.daftar td{{border:0;border-top:1px solid var(--garis);padding:8px 6px;vertical-align:middle}}
.daftar td:nth-child(2){{width:1%;white-space:nowrap}}.tombol.kecil{{padding:5px 12px;font-size:.9rem}}
details.kartu summary{{cursor:pointer}}ol li,ul li{{margin:4px 0}}
.langkah{{counter-reset:l;list-style:none;padding:0}}.langkah li{{counter-increment:l;padding-left:2.2em;position:relative;margin:8px 0}}
.langkah li::before{{content:counter(l);position:absolute;left:0;top:0;width:1.6em;height:1.6em;border-radius:50%;
background:var(--aksen);color:#fff;text-align:center;font-weight:700;font-size:.9rem;line-height:1.6em}}
.dua{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}.dua .kartu{{margin:0}}
</style></head><body><main>
<h1>Belajar CPNS — mulai di sini</h1>
<p class="redup">Halaman ini dibuat otomatis oleh <code>scripts/buat-kuis.py</code> pada {hari_ini}. Buka dengan browser (klik dua kali).</p>

<div class="kartu"><b>Cara belajar harian</b>
<ol class="langkah">
<li>Ikuti urutan topik di <a href="panduan-belajar.md">panduan belajar</a> (jadwal 8 minggu).</li>
<li>Baca <b>materi</b> topiknya dulu di <a href="materi.html">halaman belajar materi</a>, lalu klik <b>Kerjakan</b> pada latihan dengan topik yang sama.</li>
<li>Pakai mode <b>Latihan</b> saat belajar konsep, mode <b>Simulasi berwaktu</b> untuk melatih kecepatan (±1 menit/soal).</li>
<li>Soal yang salah tersimpan otomatis di browser. Tekan <b>Ulangi soal yang pernah salah</b> di halaman kuis sampai habis.</li>
<li>Tulis pola kesalahanmu di <a href="catatan-belajar.md">catatan belajar</a>, ulangi setiap akhir minggu.</li>
</ol></div>

<div class="kartu"><b>Belajar materi</b><br><span class="redup">165 subab TWK, TIU, dan TKP, jadwal 42 hari, penanda paham/perlu diulang, dan catatan. Daftar materi dari ImajinasiFAS Learning; penjelasan yang tersedia buatan AI dan diberi label.</span>
<p><a class="tombol utama" href="materi.html">Buka materi</a> <a class="tombol" href="materi.html#jadwal">Jadwal 42 hari</a></p></div>

<div class="dua">
<div class="kartu"><b>Kuis soal sumber eksternal</b><br><span class="redup">{total_eks} soal: {rincian_eks}. Isi dari penyedia, tanpa perubahan.</span>
<p><a class="tombol utama" href="soal/sumber-eksternal/kuis.html">Buka kuis eksternal</a></p></div>
<div class="kartu"><b>Kuis soal buatan AI</b><br><span class="redup">{total_ai} soal latihan dasar (10 TWK, 10 TIU, 10 TKP). Terpisah dari soal penyedia.</span>
<p><a class="tombol" href="soal/buatan-ai/latihan-dasar/kuis.html">Buka kuis buatan AI</a></p></div>
</div>

<h2>Sumber resmi</h2>
<div class="asal">Gunakan untuk aturan, kisi-kisi, dan ketentuan seleksi. Selalu cek versi terbaru untuk periode seleksimu.</div>
<ul>{"".join(resmi) or "<li class='redup'>Belum ada berkas resmi di folder ini.</li>"}</ul>

<h2>Soal dari sumber eksternal</h2>
<div class="asal">Soal, kunci, dan pembahasan berasal dari penyedia (JadiASN, AYOCPNS, Detik, Eksam.id, Alfaiz, Viracun) — bukan soal resmi BKN.
Paket berlabel <b>[2025]</b> berasal dari artikel terbitan 2025; satu paket hanya memuat satu sumber.
Tombol <b>Kerjakan</b> membuka soal yang sama dalam mode kuis; tautan <b>Baca</b> membuka halaman arsip dengan pembahasan terlipat.</div>
{"".join(blok_latihan)}

<h3>Materi bacaan</h3>
<ul>{"".join(materi)}</ul>

<h3>PDF dan soal bergambar</h3>
<ul>{"".join(lain)}</ul>
<p class="redup">Soal bergambar Alfaiz/Viracun belum punya kunci dari penyedia; kerjakan di kertas lalu diskusikan.
Pembahasan AI untuk 11 soal modul Alfaiz ada di bagian buatan AI di bawah.</p>

<h2>Soal dan pembahasan buatan AI</h2>
<div class="asal ai"><b>Buatan AI (asisten).</b> Bukan soal resmi BKN dan bukan kunci resmi penyedia. Dipakai sebagai latihan tambahan.</div>
<ul>
<li>Latihan dasar 30 soal — <a href="soal/buatan-ai/latihan-dasar/kuis.html">Kerjakan sebagai kuis</a> ·
<a href="soal/buatan-ai/latihan-dasar/latihan-dasar-30-soal.pdf">Soal PDF</a> · <a href="soal/buatan-ai/latihan-dasar/kunci-dan-pembahasan.pdf">Kunci PDF</a></li>
<li>Pembahasan pendamping 11 soal Alfaiz (buatan AI, bukan kunci resmi Alfaiz) —
<a href="soal/buatan-ai/pembahasan-alfaiz/pembahasan-pendamping.pdf">PDF</a></li>
</ul>
<p class="redup">Jumlah soal sumber eksternal ({total_eks}) dan buatan AI ({total_ai}) dihitung terpisah.
Riwayat dan catatan soal salah disimpan di browser ini saja.</p>
</main></body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sumber", type=Path, default=AKAR, help="akar workspace tempat soal dibaca")
    ap.add_argument("--keluaran", type=Path, default=AKAR, help="akar workspace tempat halaman ditulis")
    arg = ap.parse_args()
    sumber, keluaran = arg.sumber.resolve(), arg.keluaran.resolve()

    eksternal = baca_paket_eksternal(sumber)
    if not eksternal:
        raise SystemExit(f"Tidak ada soal eksternal di {sumber}/soal/sumber-eksternal/*/latihan/")
    ai = baca_paket_ai(sumber)

    asal_eks = ("<b>Asal soal: sumber eksternal</b> (JadiASN, AYOCPNS, Detik, dan Eksam.id; tiap paket satu sumber). Soal, pilihan, kunci, bobot TKP, dan pembahasan "
                "ditampilkan apa adanya dari arsip penyedia; hanya tampilan kuisnya yang dibuat ulang oleh skrip. "
                "Bukan soal resmi BKN. Beberapa soal 2025 dengan kunci sumber yang bermasalah tidak dimasukkan ke kuis. Tautan “Lihat di sumber asli” menuju halaman penyedia.")
    asal_ai = ("<b>Buatan AI (asisten).</b> 30 soal latihan dasar beserta kunci, pembahasan, dan bobot TKP disusun AI. "
               "Bukan soal resmi BKN, bukan hasil scraping, dan bukan kunci resmi penyedia mana pun.")

    keluaran_eks = keluaran / "soal/sumber-eksternal/kuis.html"
    keluaran_ai = keluaran / "soal/buatan-ai/latihan-dasar/kuis.html"
    keluaran_eks.parent.mkdir(parents=True, exist_ok=True)
    keluaran_ai.parent.mkdir(parents=True, exist_ok=True)
    keluaran_eks.write_text(halaman_kuis({"id": "eksternal", "sets": eksternal},
                                         "Kuis interaktif — soal sumber eksternal", asal_eks, "", "../../belajar.html"),
                            encoding="utf-8")
    keluaran_ai.write_text(halaman_kuis({"id": "ai-latihan-dasar", "sets": ai},
                                        "Kuis interaktif — latihan dasar buatan AI", asal_ai, "ai", "../../../belajar.html"),
                           encoding="utf-8")
    (keluaran / "belajar.html").write_text(halaman_indeks(sumber, eksternal, ai), encoding="utf-8")

    per_penyedia = {}
    for p in eksternal:
        per_penyedia[p["penyedia"]] = per_penyedia.get(p["penyedia"], 0) + len(p["qs"])
    print(f"Soal sumber eksternal: {sum(per_penyedia.values())} ({per_penyedia}) dalam {len(eksternal)} paket")
    print(f"Soal buatan AI: {sum(len(p['qs']) for p in ai)}")
    for f in (keluaran / "belajar.html", keluaran_eks, keluaran_ai):
        print(f"Ditulis: {f.relative_to(keluaran)} ({f.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
