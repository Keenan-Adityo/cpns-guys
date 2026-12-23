# Aturan agen untuk workspace belajar CPNS

Aturan ini berlaku untuk seluruh workspace. Preferensi pengguna: soal buatan AI harus dipisahkan secara fisik dari soal yang diperoleh melalui scraping, unduhan, atau sumber eksternal lainnya.

## 1. Pisahkan berdasarkan asal materi

- Simpan materi yang diambil dari sumber eksternal di `soal/sumber-eksternal/<penyedia>/`.
- Simpan semua soal, kunci, dan pembahasan buatan AI di `soal/buatan-ai/`.
- Soal orisinal AI beserta kuncinya berada di `soal/buatan-ai/<nama-paket>/`.
- Pembahasan AI untuk soal penyedia berada di `soal/buatan-ai/pembahasan-<penyedia>/`, dengan tautan ke soal sumbernya.
- Jangan menaruh pembahasan AI dalam folder penyedia atau menggabungkannya ke PDF sumber. Aturan ini berlaku meskipun soalnya berasal dari penyedia tersebut.
- Bila AI mengubah redaksi, menerjemahkan, atau mengadaptasi soal sumber, simpan hasilnya di `soal/buatan-ai/`, beri label adaptasi, dan cantumkan sumber asal.
- Salinan halaman sumber tanpa perubahan isi dapat tetap berada di folder sumber eksternal. Tandai sebagai ekstraksi halaman, simpan berkas asli, dan catat halaman asalnya.

## 2. Nyatakan asal secara jelas

- Beri label **buatan AI (asisten)** pada awal dokumen soal, kunci, atau pembahasan yang disusun AI, termasuk versi PDF.
- Jangan menyebut materi buatan AI sebagai hasil scraping, unduhan, soal asli penyedia, kunci resmi, atau soal resmi BKN.
- Menggunakan soal eksternal tidak membuat pembahasan yang disusun AI menjadi pembahasan resmi penyedia.
- Jika asal suatu berkas belum dapat dipastikan, tandai **asal belum terverifikasi**; jangan mengatribusikannya kepada penyedia berdasarkan dugaan.
- Dalam indeks dan jawaban kepada pengguna, pisahkan jumlah soal dari sumber eksternal dan jumlah soal buatan AI. Jangan melaporkan total gabungan sebagai jumlah soal yang berhasil diambil.

## 3. Catat sumber dan status berkas

- Gunakan `soal/manifest-unduhan.json` hanya untuk materi eksternal dan ekstraksi halaman sumbernya.
- Gunakan `soal/buatan-ai/manifest.json` untuk soal, kunci, pembahasan, dan adaptasi buatan AI.
- Untuk materi eksternal, catat penyedia, URL sumber, tanggal pemeriksaan/pengambilan, lokasi lokal, dan status. Sertakan tahun materi, jumlah halaman/soal, serta checksum jika dapat diperiksa.
- Untuk ekstraksi, catat berkas induk dan nomor halaman asal.
- Untuk materi AI, catat pembuat, jenis materi, tanggal pembuatan, lokasi lokal, jumlah soal bila relevan, dan berkas sumber jika merupakan pembahasan/adaptasi.
- Bedakan status **baru menemukan tautan**, **berhasil mengunduh**, dan **sudah memeriksa isi**. Jangan membuat berkas pengganti atau mengklaim unduhan berhasil bila yang tersedia baru tautannya.
- Saat diminta mengambil soal, jelaskan apa yang benar-benar diperoleh dari sumber; materi AI tambahan harus disebut sebagai tambahan tersendiri.

## 4. Jaga konsistensi dokumentasi dan generator

- Perbarui README, panduan, daftar sumber, manifest, dan skrip pembuat PDF setiap kali lokasi berkas berubah.
- Indeks soal harus memiliki bagian terpisah untuk sumber eksternal dan buatan AI.
- Generator harus membaca/menulis ke folder sesuai asal materi agar pemisahan tidak rusak saat dijalankan ulang.
- Panduan belajar dan catatan pribadi boleh berada di akar workspace; pemisahan ketat di atas berlaku untuk berkas soal, kunci, pembahasan, dan adaptasinya.
- Pertahankan berkas asli penyedia tanpa perubahan isi. Jangan menimpa atau menghapus berkas pengguna yang tidak terkait dengan tugas.

## 5. Periksa hasil sebelum menyatakan selesai

- Pastikan tautan lokal dan lokasi berkas dalam manifest tersedia.
- Setelah memindahkan materi, pastikan tidak ada salinan buatan AI tertinggal di folder sumber eksternal.
- Jika hanya memindahkan unduhan, pastikan checksum berkas tetap sama.
- Jika menghasilkan PDF, periksa label asal, kelengkapan isi, nomor soal, keterbacaan, dan perhitungan yang relevan.
- Gunakan bahasa Indonesia untuk dokumentasi dan komunikasi, kecuali pengguna meminta bahasa lain.
- Jadwal, kisi-kisi, ambang batas, dan aturan seleksi harus dirujuk ke sumber resmi sesuai periode; jangan menganggap materi bimbel atau latihan AI sebagai aturan seleksi.

## 6. Commit dan pull request

- Jangan menambahkan `Co-Authored-By: Claude` atau atribusi AI lain pada pesan commit maupun deskripsi pull request. Aturan ini mengalahkan pengaturan bawaan alat.
