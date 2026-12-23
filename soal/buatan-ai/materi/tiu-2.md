# TIU Bab 2: Kemampuan Numerik — penjelasan buatan AI (asisten)

Buatan AI (asisten), disusun 23 Desember 2026. Mengikuti daftar pokok bahasan ImajinasiFAS Learning, tetapi isinya bukan tulisan ImajinasiFAS dan bukan materi resmi BKN. Contoh hitungan disusun AI dan diperiksa dengan skrip.

## Subab 1. Operasi Hitung Campuran Bilangan Bulat

**Inti:** kerjakan kurung, lalu pangkat dan akar, lalu kali dan bagi, terakhir tambah dan kurang.

### Aturan

1. Kali dan bagi **setara**: kerjakan dari kiri ke kanan.
2. Tambah dan kurang juga setara: dari kiri ke kanan.
3. Tanda: negatif × negatif = positif; negatif × positif = negatif.
4. Mengurangi bilangan negatif berarti menambah: `5 − (−3) = 8`.

### Contoh

- `48 ÷ 6 × 2 = 8 × 2 = 16`. Bukan 48 ÷ 12 = 4.
- `−3² = −9`, sedangkan `(−3)² = 9`.
- `20 − 4 × (7 − 9) + 6 = 20 − 4 × (−2) + 6 = 20 + 8 + 6 = 34`.

### Cara cepat

- Kelompokkan pasangan bulat: `37 + 48 + 63 + 52 = 100 + 100 = 200`.
- Keluarkan faktor yang sama: `17 × 46 + 17 × 54 = 17 × 100 = 1.700`.
- Kalikan lewat angka terdekat: `25 × 98 = 2.500 − 50 = 2.450`.

**Jebakan soal:** lupa membalik tanda saat membuka kurung: `10 − (4 − 7) = 10 − 4 + 7 = 13`.

## Subab 2. Manipulasi Pecahan, Desimal, Persentase, dan Permil

**Inti:** ubah semua ke bentuk yang paling mudah dihitung. Pecahan biasanya lebih cepat daripada desimal.

### Hafalkan

| Pecahan | Desimal | Persen |
| --- | --- | --- |
| 1/8 | 0,125 | 12,5% |
| 1/6 | 0,1667 | 16,67% |
| 1/5 | 0,2 | 20% |
| 1/4 | 0,25 | 25% |
| 1/3 | 0,3333 | 33,33% |
| 3/8 | 0,375 | 37,5% |
| 5/8 | 0,625 | 62,5% |
| 2/3 | 0,6667 | 66,67% |
| 7/8 | 0,875 | 87,5% |

Permil berarti per seribu: `5‰ = 0,005 = 0,5%`.

### Operasi

- Tambah/kurang: samakan penyebut. `2/3 + 1/4 = 8/12 + 3/12 = 11/12`.
- Kali: coret dulu. `3/8 × 16/9 = 2/3`.
- Bagi: balik pecahan kedua. `3/4 ÷ 3/8 = 3/4 × 8/3 = 2`.

### Contoh

- `37,5% × 240 = 3/8 × 240 = 90`.
- Persen bisa ditukar: `16% × 25 = 25% × 16 = 4`.
- Naik 20% lalu turun 20%: `1,2 × 0,8 = 0,96`, jadi **turun 4%**, bukan kembali semula.

**Jebakan soal:** naik dari 20% ke 25% berarti naik **5 poin persen**, tetapi secara relatif naik 25%.

## Subab 3. Sifat-Sifat Eksponen & Operasi Bentuk Akar

**Inti:** samakan bilangan pokoknya, baru olah pangkatnya.

### Sifat pangkat (a ≠ 0)

| Sifat | Contoh |
| --- | --- |
| aᵐ × aⁿ = aᵐ⁺ⁿ | 2³ × 2⁴ = 2⁷ = 128 |
| aᵐ ÷ aⁿ = aᵐ⁻ⁿ | 3⁵ ÷ 3³ = 3² = 9 |
| (aᵐ)ⁿ = aᵐˣⁿ | (2³)² = 2⁶ = 64 |
| a⁰ = 1 | 7⁰ = 1 |
| a⁻ⁿ = 1/aⁿ | 2⁻³ = 1/8 |
| a^(m/n) = akar pangkat n dari aᵐ | 8^(2/3) = 2² = 4 |

### Bentuk akar

- `√72 = √36 × √2 = 6√2`.
- Hanya akar sejenis yang bisa dijumlahkan: `3√2 + 5√2 = 8√2`.
- `√3 × √12 = √36 = 6`.
- Rasionalkan: `6/√3 = 6√3/3 = 2√3`.

### Contoh

Bila `2^(x+1) = 32`, maka `2^(x+1) = 2⁵`, sehingga `x = 4`.

**Jebakan soal:** `√(9 + 16) = √25 = 5`, bukan 3 + 4 = 7. Akar tidak bisa dipecah pada penjumlahan. Begitu pula `2³ + 2³ = 2 × 2³ = 2⁴`, bukan 2⁶.

## Subab 4. Pola Aljabar Istimewa

**Inti:** kenali tiga pola ini supaya tidak perlu mengalikan panjang.

| Pola | Hasil |
| --- | --- |
| (a + b)² | a² + 2ab + b² |
| (a − b)² | a² − 2ab + b² |
| (a + b)(a − b) | a² − b² |

Turunannya: `a² + b² = (a + b)² − 2ab`.

### Contoh

- `103 × 97 = 100² − 3² = 10.000 − 9 = 9.991`.
- `75² − 25² = (75 + 25)(75 − 25) = 100 × 50 = 5.000`.
- `102² = 10.000 + 400 + 4 = 10.404`.
- Bila `a + b = 10` dan `ab = 21`, maka `a² + b² = 100 − 42 = 58`.
- Bila `x + 1/x = 3`, maka `x² + 1/x² = 9 − 2 = 7`.

### Kuadrat berakhiran 5

Kalikan puluhannya dengan angka berikutnya, lalu tulis 25 di belakangnya: `65²` → 6 × 7 = 42 → **4.225**.

**Jebakan soal:** `(a + b)²` tidak sama dengan `a² + b²`. Suku `2ab` sering tertinggal.

## Subab 5. Trik Estimasi & Pembulatan Nilai Terdekat

**Inti:** bila pilihan jawabannya berjauhan, taksir saja. Bila berdekatan, taksir untuk membuang pilihan lalu hitung sisanya.

### Pembulatan

Lihat satu angka di kanan posisi yang dibulatkan: 0–4 tetap, 5–9 naik. `3,746` ke dua desimal = `3,75`; ke satu desimal = `3,7`.

### Teknik

1. **Bulatkan berlawanan** pada penjumlahan supaya selisihnya saling menutup.
2. **Pada perkalian**, naikkan satu bilangan dan turunkan yang lain.
3. **Pada pembagian**, geser keduanya ke arah yang sama.
4. **Pakai pecahan terdekat**: 33% ≈ 1/3, 24,8% ≈ 1/4.
5. **Periksa angka satuan** untuk membuang pilihan pada perkalian bilangan bulat.

### Contoh

- `24,8% × 1.204 ≈ 1/4 × 1.200 = 300`. Hasil tepatnya 298,592.
- `398 × 51 ≈ 400 × 50 = 20.000`. Hasil tepatnya 20.298.
- `√50` sedikit di atas 7 karena 7² = 49. Hasilnya kira-kira 7,07.
- Satuan `47 × 83`: 7 × 3 = 21, jadi berakhir 1. Hasilnya 3.901.

**Jebakan soal:** jangan membulatkan berkali-kali. `2,449` ke satu desimal adalah `2,4`; bukan 2,45 lalu 2,5.

## Subab 6. Deret Larik Tunggal (Pola Aritmatika & Geometri)

**Inti:** periksa selisihnya dulu. Bila selisihnya membesar cepat, periksa rasionya.

| | Aritmatika | Geometri |
| --- | --- | --- |
| Ciri | Selisih tetap (b) | Rasio tetap (r) |
| Suku ke-n | a + (n − 1)b | a × rⁿ⁻¹ |
| Jumlah n suku | n/2 × (suku pertama + suku terakhir) | a(rⁿ − 1)/(r − 1), r ≠ 1 |

### Contoh

- `7, 11, 15, 19, …` selisih 4. Suku ke-20 = `7 + 19 × 4 = 83`.
- `3, 6, 12, 24, …` rasio 2. Suku ke-8 = `3 × 2⁷ = 384`.
- `81, 27, 9, 3, …` rasio 1/3. Berikutnya **1**.
- `1 + 2 + … + 50 = 50/2 × 51 = 1.275`.

### Langkah saat ujian

1. Tulis selisih antarsuku di bawah deret.
2. Selisih sama: aritmatika. Selisih berlipat tetap: coba geometri.
3. Selisihnya sendiri berpola: deret bertingkat (Subab 8).
4. Naik-turun tidak teratur: coba dua larik (Subab 7).
5. Cocokkan pola dengan **semua** suku, bukan dua suku pertama saja.

**Jebakan soal:** pengalinya `n − 1`, bukan `n`. Suku ke-20 hanya melewati 19 selisih.
