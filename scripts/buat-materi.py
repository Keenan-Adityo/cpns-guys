#!/usr/bin/env python3
"""Membuat materi.html: belajar materi per subab, jadwal 42 hari, dan progres.

Dibaca:
  soal/sumber-eksternal/imajinasifas/materi-2026/kisi-kisi.json   daftar subab dan jadwal (sumber eksternal)
  soal/buatan-ai/materi/<bab>.md                                  penjelasan buatan AI, satu bagian "## Subab N." per subab
Penjelasan AI selalu tampil dalam kotak berlabel dan tidak ditulis ke folder sumber eksternal.

  python3 scripts/buat-materi.py
"""
import html
import importlib.util
import json
import re
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
SUMBER = "soal/sumber-eksternal/imajinasifas/materi-2026"
AI = "soal/buatan-ai/materi"
JADIASN = "soal/sumber-eksternal/jadiasn/materi"

_spec = importlib.util.spec_from_file_location("buat_kuis", AKAR / "scripts/buat-kuis.py")
kuis = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kuis)

# Paket latihan JadiASN yang topiknya paling dekat: per bab, atau per nomor subab untuk TIU.
LATIHAN_BAB = {"twk-1": "twk-nasionalisme", "twk-2": "twk-integritas", "twk-3": "twk-bela-negara",
               "twk-4a": "twk-pilar-negara", "twk-4b": "twk-pilar-negara", "twk-5": "twk-bahasa-negara",
               "tkp-1": "tkp-pelayanan-publik", "tkp-2": "tkp-jejaring-kerja", "tkp-3": "tkp-sosial-budaya",
               "tkp-4": "tkp-teknologi-informasi", "tkp-5": "tkp-profesionalisme", "tkp-6": "tkp-anti-radikalisme"}
LATIHAN_TIU = {
    "tiu-1": [(range(6, 11), "tiu-silogisme"), (range(11, 16), "tiu-penalaran-analitis"), (range(16, 18), "tiu-penalaran-induktif")],
    "tiu-2": [(range(1, 6), "tiu-berhitung"), (range(6, 11), "tiu-deret-angka"), ((11, 25, 31), "tiu-perbandingan-kuantitatif"),
              ((*range(12, 20), *range(21, 25), 26, 27, 28, 33), "tiu-soal-cerita"), ((29,), "tiu-kecukupan-data"), ((32,), "tiu-deret-angka")],
    "tiu-3": [((1, 2, 3, 4, 8, 15), "tiu-serial-figural"), ((7,), "tiu-ketidaksamaan-figural"), ((9,), "tiu-penalaran-matriks"),
              ((14,), "tiu-analogi-figural")],
}


def latihan(bab, no):
    if bab in LATIHAN_BAB:
        return LATIHAN_BAB[bab]
    return next((p for nomor, p in LATIHAN_TIU[bab] if no in nomor), None)


def inline(t):
    t = kuis.md_inline(t)
    return re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", t)


def md_ke_html(baris):
    """Markdown sederhana: ###, daftar, tabel, paragraf."""
    keluar, i = [], 0
    while i < len(baris):
        b = baris[i]
        if not b.strip():
            i += 1
        elif b.startswith("### "):
            keluar.append(f"<h3>{inline(b[4:])}</h3>")
            i += 1
        elif b.startswith("|"):
            blok = []
            while i < len(baris) and baris[i].startswith("|"):
                blok.append([inline(c.strip()) for c in baris[i].strip().strip("|").split("|")])
                i += 1
            kepala = "".join(f"<th>{c}</th>" for c in blok[0])
            isi = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in blok[2:])
            keluar.append(f'<div class="gulir"><table><thead><tr>{kepala}</tr></thead><tbody>{isi}</tbody></table></div>')
        elif re.match(r"^(- |\d+\. )", b):
            tag, pola = ("ul", r"^- ") if b.startswith("- ") else ("ol", r"^\d+\. ")
            butir = []
            while i < len(baris) and re.match(pola, baris[i]):
                butir.append(f"<li>{inline(re.sub(pola, '', baris[i]))}</li>")
                i += 1
            keluar.append(f"<{tag}>{''.join(butir)}</{tag}>")
        else:
            keluar.append(f"<p>{inline(b)}</p>")
            i += 1
    return "".join(keluar)


def baca_penjelasan(kenal):
    hasil = {}
    for berkas in sorted((AKAR / AI).glob("t??-*.md")):
        teks = berkas.read_text(encoding="utf-8")
        if "buatan AI" not in teks.splitlines()[0]:
            raise SystemExit(f"Label buatan AI tidak ada di judul: {berkas}")
        for m in re.finditer(r"^## Subab (\d+)\. (.+?)\n(.*?)(?=^## |\Z)", teks, re.S | re.M):
            kunci = f"{berkas.stem}-{m[1]}"
            if kenal.get(kunci) != m[2].strip():
                raise SystemExit(f"Judul tidak cocok dengan kisi-kisi: {kunci} {m[2]!r}")
            hasil[kunci] = md_ke_html(m[3].splitlines())
    return hasil


CSS = """
nav.atas{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}
nav.atas a{padding:6px 14px;border:1px solid var(--garis);border-radius:999px;text-decoration:none;background:var(--kartu);color:var(--teks)}
nav.atas a.aktif{background:var(--aksen);border-color:var(--aksen);color:#fff}
@media (prefers-color-scheme:dark){nav.atas a.aktif{color:#06221f}}
.kemajuan{height:7px;background:var(--garis);border-radius:5px;overflow:hidden;margin:6px 0}.kemajuan div{height:100%;background:var(--benar)}
details.kartu summary{cursor:pointer}
.sub{display:flex;gap:10px;align-items:baseline;padding:8px 2px;border-top:1px solid var(--garis);text-decoration:none;color:inherit}
.sub:hover .jd{text-decoration:underline}.sub .jd{flex:1}.tanda{width:1.4em;text-align:center;font-weight:700}
.paham{color:var(--benar)}.ulang{color:var(--kuning)}
.lencana{font-size:.75rem;font-weight:700;border-radius:6px;padding:1px 7px;background:var(--aksen-muda);color:var(--aksen);white-space:nowrap}
.lencana.ai{background:var(--kuning-muda);color:var(--kuning)}
.baris-tombol{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0}
button.pilih{border:2px solid var(--aksen);background:var(--aksen-muda);font-weight:600}
.isi-ai{border-left:4px solid var(--kuning)}.isi-ai h3{font-size:1.05rem;margin:1.3em 0 .3em}.isi-ai li{margin:4px 0}
.gulir{overflow-x:auto;margin:8px 0}.gulir table{font-size:.95rem}th{text-align:left;background:var(--bg)}
code{background:var(--bg);border-radius:5px;padding:1px 5px;font-size:.95em}
textarea,input,select{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--garis);border-radius:8px;padding:7px 10px;max-width:100%}
textarea{width:100%;min-height:90px}.atur{display:flex;flex-wrap:wrap;gap:14px}.atur label{display:grid;gap:3px;font-size:.92rem}
.hari{display:grid;grid-template-columns:auto 6.6em 1fr;gap:4px 10px;padding:9px 2px;border-top:1px solid var(--garis);align-items:start}
.hari input{width:18px;height:18px;margin-top:5px}.hari.kini{background:var(--aksen-muda);border-radius:8px;padding-left:8px;padding-right:8px}
.hari.lewat .tgl{color:var(--salah)}.tautan{display:flex;flex-wrap:wrap;gap:4px 8px;font-size:.88rem}
"""

JS = r"""
const D = __DATA__;
const $ = s => document.querySelector(s), app = $('#app');
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const simpan = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('materi:' + k)) ?? d } catch (e) { return d } },
  set(k, v) { try { localStorage.setItem('materi:' + k, JSON.stringify(v)); return true } catch (e) { return false } }
};
const SEMUA = D.bab.flatMap(b => b.subab.map(s => Object.assign(s, { bab: b })));
const PER = Object.fromEntries(SEMUA.map(s => [s.id, s]));
const NAMA = { TWK: 'Tes Wawasan Kebangsaan', TIU: 'Tes Intelegensia Umum', TKP: 'Tes Karakteristik Pribadi' };
const KODE = { M: 'Materi & latihan', T: 'Tugas soal', F: 'Ulas & flashcard', S: 'Simulasi CAT', P: 'Penguatan', U: 'Persiapan ujian' };
const status = () => simpan.get('status', {});
const tanda = v => v === 'paham' ? '<span class="tanda paham" title="Sudah paham">✓</span>' : v === 'ulang' ? '<span class="tanda ulang" title="Perlu diulang">↻</span>' : '<span class="tanda redup" title="Belum dipelajari">○</span>';
const bar = (n, m) => `<div class="kemajuan"><div style="width:${m ? 100 * n / m : 0}%"></div></div>`;
const hitung = l => { const st = status(); return l.filter(s => st[s.id] === 'paham').length };

// Tanggal dihitung sebagai hari kalender lokal, bukan UTC.
const tglAwal = () => simpan.get('mulai', D.mulai);
function tanggal(i) { const [y, m, d] = tglAwal().split('-').map(Number); return new Date(y, m - 1, d + i) }
function hariKe() { const n = new Date(), a = tanggal(0); return Math.round((new Date(n.getFullYear(), n.getMonth(), n.getDate()) - a) / 864e5) }
const jadwal = () => D.jadwal.find(j => j.id === simpan.get('tipe', '')) || null;

function barisSub(s) {
  return `<a class="sub" href="#s=${s.id}">${tanda(status()[s.id])}<span class="jd">${s.no}. ${esc(s.judul)}</span>${s.ai ? '<span class="lencana ai">Penjelasan AI</span>' : ''}</a>`;
}

function kartuHariIni() {
  const j = jadwal();
  if (!j) return `<div class="kartu"><b>Belum memilih jadwal</b><p class="redup">Ada empat jadwal 42 hari. Pilih yang paling sesuai dengan keadaanmu.</p><a class="tombol utama" href="#jadwal">Pilih jadwal</a></div>`;
  const i = hariKe();
  if (i < 0 || i >= j.hari.length) return `<div class="kartu"><b>${i < 0 ? 'Jadwal belum mulai' : 'Jadwal 42 hari sudah lewat'}</b><p><a href="#jadwal">Atur tanggal mulai</a></p></div>`;
  const h = j.hari[i], selesai = simpan.get('hari', {});
  const tunda = j.hari.slice(0, i).filter((_, n) => !selesai[j.id + '-' + n]).length;
  return `<div class="kartu"><b>Hari ini: H-${i + 1}</b> <span class="lencana">${KODE[h.k]}</span>
    <p>${esc(h.t)}</p>${h.s.length ? h.s.map(x => barisSub(PER[x])).join('') : '<p><a class="tombol utama" href="' + D.kuis + '">Buka kuis</a></p>'}
    <p class="redup">${tunda ? tunda + ' hari sebelumnya belum ditandai selesai. ' : ''}<a href="#jadwal">Lihat jadwal lengkap</a></p></div>`;
}

function beranda() {
  const ulang = SEMUA.filter(s => status()[s.id] === 'ulang');
  app.innerHTML = kartuHariIni()
    + (ulang.length ? `<div class="kartu"><b>Perlu diulang (${ulang.length})</b>${ulang.map(barisSub).join('')}</div>` : '')
    + '<h2>Semua materi</h2><p><input id="cari" type="search" placeholder="Cari topik, misalnya: silogisme" aria-label="Cari topik" style="width:100%"></p><div id="daftar"></div>';
  const gambar = () => {
    const q = $('#cari').value.trim().toLowerCase();
    const cocok = s => !q || (s.judul + ' ' + s.tujuan + ' ' + s.pokok.join(' ')).toLowerCase().includes(q);
    const isi = ['TWK', 'TIU', 'TKP'].map(k => {
      const bab = D.bab.filter(b => b.kat === k), l = bab.flatMap(b => b.subab);
      const blok = bab.map(b => { const c = b.subab.filter(cocok); return c.length ? `<details class="kartu" ${q ? 'open' : ''}><summary><b>${esc(b.nama)}</b> <span class="redup">${hitung(b.subab)}/${b.subab.length} paham</span></summary>${b.id === 'twk-4b' ? '<p class="redup">Pada PDF sumber, 17 subab ini sama dengan subab 1–17 Bab 4 Bagian A. Cukup dibaca sekali; tandai di kedua tempat.</p>' : ''}${c.map(barisSub).join('')}</details>` : '' }).join('');
      return blok ? `<h3>${k}: ${NAMA[k]} <span class="redup">${hitung(l)}/${l.length} paham</span></h3>${bar(hitung(l), l.length)}${blok}` : '';
    }).join('');
    $('#daftar').innerHTML = isi || '<p class="redup">Tidak ada topik yang cocok.</p>';
  };
  $('#cari').oninput = gambar; gambar();
}

function halamanSub(s) {
  const i = SEMUA.indexOf(s), st = status()[s.id], kembar = s.bab.id === 'twk-4b' ? PER['twk-4a-' + s.no] : null;
  const p = SEMUA[i - 1], n = SEMUA[i + 1];
  app.innerHTML = `<p class="redup"><a href="#">Semua materi</a> › ${s.bab.kat} › ${esc(s.bab.nama)}</p>
  <h2>${s.no}. ${esc(s.judul)} ${tanda(st)}</h2>
  <div class="kartu"><span class="lencana">Kisi-kisi: ImajinasiFAS Learning</span>
    <p>${esc(s.tujuan)}</p><b>Yang perlu dikuasai</b><ul>${s.pokok.map(x => `<li>${esc(x.replace(/^[A-Z]\. /, ''))}</li>`).join('')}</ul>
    <p class="redup"><a href="${D.pdf[s.bab.kat]}#page=${s.hal}">Lihat di PDF sumber, halaman ${s.hal}</a></p></div>
  ${kembar ? `<p class="redup">Topik ini sama dengan <a href="#s=${kembar.id}">Bab 4 Bagian A subab ${kembar.no}</a>.</p>` : ''}
  ${s.ai ? `<div class="kartu isi-ai"><span class="lencana ai">Penjelasan buatan AI (asisten)</span> <span class="redup">Bukan materi resmi BKN atau ImajinasiFAS. Cocokkan pasal dan aturan dengan sumber resmi.</span>${s.ai}</div>`
    : `<div class="kartu"><b>Penjelasan belum tersedia</b><p class="redup">PDF sumber hanya memuat daftar pokok bahasan. Pakai daftar di atas sebagai panduan membaca, atau mulai dari bacaan ini:</p><ul>${D.bacaan.map(b => `<li><a href="${b.u}">${esc(b.j)}</a></li>`).join('')}</ul></div>`}
  <div class="kartu"><b>Latihan</b>${s.lat ? `<p>${esc(s.lat.j)} <span class="redup">(JadiASN, ${s.lat.n} soal, topik terdekat)</span></p><a class="tombol utama" href="${D.kuis}#set=${s.lat.id}">Kerjakan</a>` : `<p class="redup">Belum ada paket yang khusus membahas topik ini.</p><a class="tombol" href="${D.kuis}">Buka semua kuis</a>`}</div>
  <div class="kartu"><b>Bagaimana pemahamanmu?</b><div class="baris-tombol">
    ${[['paham', '✓ Sudah paham'], ['ulang', '↻ Perlu diulang'], ['', '○ Belum dipelajari']].map(([v, t]) => `<button data-v="${v}" aria-pressed="${(st || '') === v}" class="${(st || '') === v ? 'pilih' : ''}">${t}</button>`).join('')}</div>
    <label for="cat">Catatanku</label><textarea id="cat" placeholder="Tulis dengan kata-katamu sendiri"></textarea><p class="redup" id="tersimpan" role="status"></p></div>
  <div class="baris-tombol">${p ? `<a class="tombol" href="#s=${p.id}">← ${esc(p.judul)}</a>` : ''}${n ? `<a class="tombol" href="#s=${n.id}">${esc(n.judul)} →</a>` : ''}</div>`;
  app.querySelectorAll('button[data-v]').forEach(b => b.onclick = () => {
    const x = status(); if (b.dataset.v) x[s.id] = b.dataset.v; else delete x[s.id];
    simpan.set('status', x); const y = scrollY; halamanSub(s); scrollTo(0, y);
  });
  const cat = $('#cat'); cat.value = simpan.get('catatan', {})[s.id] || '';
  cat.oninput = () => { const c = simpan.get('catatan', {}); if (cat.value.trim()) c[s.id] = cat.value; else delete c[s.id];
    $('#tersimpan').textContent = simpan.set('catatan', c) ? 'Tersimpan di browser ini.' : 'Gagal menyimpan: browser memblokir penyimpanan.' };
}

function halamanJadwal() {
  const j = jadwal(), selesai = simpan.get('hari', {}), kini = hariKe();
  const n = j ? j.hari.filter((_, i) => selesai[j.id + '-' + i]).length : 0;
  app.innerHTML = `<h2>Jadwal 42 hari</h2>
  <div class="kartu"><div class="atur"><label>Keadaanku <select id="tipe"><option value="">Pilih…</option>${D.jadwal.map(x => `<option value="${x.id}" ${j && x.id === j.id ? 'selected' : ''}>${esc(x.nama)}</option>`).join('')}</select></label>
    <label>Tanggal mulai <input type="date" id="mulai" value="${tglAwal()}"></label></div>
    <p class="redup">Jadwal dari ImajinasiFAS Learning, aslinya mulai 22 Desember 2026. Mengubah tanggal mulai akan menggeser semua hari.${j ? ` <a href="${D.gambar[j.id]}">Lihat gambar asli</a>` : ''}</p>
    ${j ? `<b>${n}/42 hari selesai</b>${bar(n, 42)}` : ''}</div>
  ${j ? '<div class="kartu">' + j.hari.map((h, i) => { const k = j.id + '-' + i, ok = selesai[k];
    return `${i % 7 ? '' : `<h3>Minggu ${i / 7 + 1}</h3>`}<div class="hari ${i === kini ? 'kini' : ''} ${i < kini && !ok ? 'lewat' : ''}"><input type="checkbox" data-k="${k}" ${ok ? 'checked' : ''} aria-label="Tandai H-${i + 1} selesai">
    <div class="tgl"><b>H-${i + 1}</b><br><span class="redup">${tanggal(i).toLocaleDateString('id-ID', { weekday: 'short', day: 'numeric', month: 'short' })}</span></div>
    <div><span class="lencana">${KODE[h.k]}</span>${i === kini ? ' <b>Hari ini</b>' : ''}<br>${esc(h.t)}
    <div class="tautan">${h.s.length ? h.s.map(x => `<a href="#s=${x}" title="${esc(PER[x].judul)}">${PER[x].bab.kat} ${x.split('-')[1].toUpperCase()}.${PER[x].no}</a>`).join('') : (h.k === 'S' ? '<a href="https://cat.bkn.go.id/simulasi/">Simulasi CAT BKN</a>' : '') + (h.k === 'U' ? '' : `<a href="${D.kuis}">Buka kuis</a>`)}</div></div></div>` }).join('') + '</div>' : ''}`;
  $('#tipe').onchange = e => { simpan.set('tipe', e.target.value); halamanJadwal() };
  $('#mulai').onchange = e => { if (e.target.value) { simpan.set('mulai', e.target.value); halamanJadwal() } };
  app.querySelectorAll('input[data-k]').forEach(c => c.onchange = () => { const x = simpan.get('hari', {}); if (c.checked) x[c.dataset.k] = 1; else delete x[c.dataset.k]; simpan.set('hari', x); const y = scrollY; halamanJadwal(); scrollTo(0, y) });
}

function rute() {
  const h = location.hash.slice(1), s = PER[h.replace(/^s=/, '')];
  if (h === 'jadwal') halamanJadwal(); else if (s) halamanSub(s); else beranda();
  document.querySelectorAll('nav.atas a[data-h]').forEach(a => a.classList.toggle('aktif', a.dataset.h === (h === 'jadwal' ? 'jadwal' : '')));
  scrollTo(0, 0);
}
addEventListener('hashchange', rute); rute();
"""


def main():
    kisi = json.loads((AKAR / SUMBER / "kisi-kisi.json").read_text(encoding="utf-8"))
    kenal = {s["id"]: s["judul"] for b in kisi["bab"] for s in b["subab"]}
    penjelasan = baca_penjelasan(kenal)
    paket = {p["id"]: p for p in kuis.baca_paket_eksternal(AKAR)}
    for b in kisi["bab"]:
        for s in b["subab"]:
            nama = latihan(b["id"], s["no"])
            if nama:
                p = paket[f"jadiasn/{nama}"]
                s["lat"] = {"id": p["id"], "j": p["judul"], "n": len(p["qs"])}
            # Bab 4 Bagian B mengulang Bagian A, jadi penjelasannya dipakai bersama.
            isi = penjelasan.get(s["id"].replace("twk-4b", "twk-4a"))
            if isi:
                s["ai"] = isi
    gambar = {p.name[13]: f"{SUMBER}/{p.name}" for p in sorted((AKAR / SUMBER).glob("roadmap-tipe-*.jpg"))}
    data = {"bab": kisi["bab"], "jadwal": kisi["jadwal"], "mulai": kisi["mulai"], "gambar": gambar,
            "pdf": {k: f"{SUMBER}/Rangkuman_Materi_CPNS_{k}.pdf" for k in ("TWK", "TIU", "TKP")},
            "kuis": "soal/sumber-eksternal/kuis.html",
            "bacaan": [{"j": "Rangkuman TWK, TIU, dan TKP (JadiASN)", "u": f"{JADIASN}/materi-cpns-pdf.html"},
                       {"j": "Penalaran induktif (JadiASN)", "u": f"{JADIASN}/penalaran-induktif-cpns.html"},
                       {"j": "Kisi-kisi resmi: KepmenPANRB 674/2026 (PDF)", "u": "soal/sumber-eksternal/resmi/pdf/kepmenpanrb-674-2026.pdf"}]}
    isi = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    keluar = AKAR / "materi.html"
    keluar.write_text(f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Belajar materi CPNS</title><style>{kuis.CSS_DASAR}{CSS}</style></head><body><main>
<h1>Belajar materi CPNS</h1>
<nav class="atas"><a href="#" data-h="">Materi</a><a href="#jadwal" data-h="jadwal">Jadwal</a><a href="{data['kuis']}">Latihan soal</a><a href="belajar.html">Halaman utama</a></nav>
<div id="app"><p>Memuat… Jika tulisan ini tidak hilang, aktifkan JavaScript di browser.</p></div>
<p class="redup">Daftar materi dan jadwal: ImajinasiFAS Learning (sumber eksternal, bukan BKN). Penjelasan berlabel AI disusun asisten.
Progres dan catatan hanya tersimpan di browser ini.</p>
</main><script>{JS.replace("__DATA__", isi)}</script></body></html>
""", encoding="utf-8")
    unik = [i for i in kenal if not i.startswith("twk-4b")]
    print(f"Ditulis: materi.html ({keluar.stat().st_size // 1024} KB), {len(kenal)} subab, "
          f"penjelasan AI {len(penjelasan)}/{len(unik)} subab unik")


if __name__ == "__main__":
    main()
