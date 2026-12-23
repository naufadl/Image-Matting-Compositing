# Logbook CPMK 4 — Visi Komputer

**NRP 5054241021 · Track M — Matting & Compositing**

## 16 Desember 2026 — Persiapan proyek dan pemeriksaan data

| Kegiatan | Hasil |
|---|---|
| Menentukan metode dari tiga digit NRP 021 | Closed-form matting dengan trimap manual, alpha blending, Poisson MIXED_CLONE, dan harmonisasi Lab |
| Menyiapkan repositori dan struktur folder | Commit awal `6809151` dan commit struktur folder `bce0f28` tercatat di Git. |
| Memotret tanaman dan boneka berbulu | Tersedia 2 foreground, 2 background, 2 ground truth, dan 5 frame pendamping. |
| Memeriksa metadata dan frame pendamping | Sebelas file beresolusi 3120 × 4160 piksel. Model kamera vivo 1902 dan tanggal pengambilan terbaca di EXIF. Tanggal pada kertas belum terlihat jelas. |
| Membandingkan BG dan GT secara visual | Sudut kamera bergeser, terutama pada pasangan boneka. Bagian bawah objek terpotong pada kedua GT. Tangan terlihat pada FG boneka. |
| Menyusun hipotesis | Draf prediksi dan rancangan pengujian tersedia di `HIPOTESIS.md`. |

Hipotesis dicatat pada commit `11fa4d8`. Tahap berikutnya adalah memperbaiki pemotretan dan menyiapkan anotasi.

## 22 Desember 2026 — Implementasi dan evaluasi

| Kegiatan | Hasil |
|---|---|
| Menyusun ulang dataset | Tanaman diganti charger. Tersedia 10 foto utama dan 10 pendamping. Hanya gajah memiliki GT komposit. |
| Memproses empat trimap | PyMatting menghasilkan empat matte dan foreground transparan pada 960 × 1280. |
| Menguji blending dan harmonisasi | Enam pasangan menghasilkan 24 komposit. Statistik Lab dihitung per kanal. |
| Mengevaluasi acuan | PSNR, SSIM dan LPIPS dihitung untuk GT 03. Evaluasi alpha menggunakan dua crop berukuran 200 × 200 piksel. |
| Mengubah kernel Gaussian | Empat ukuran diuji pada FG 03 dan BG 03. Kernel 3 mereproduksi baseline. |
| Menyiapkan uji responden | Lima paket awal diganti dengan satu draf Google Form berisi gambar Q01–Q06. Rekap diuji terpisah dengan tujuh respons simulasi. |
| Menguji reproduksi dan demo | Pipeline berjalan berurutan. Input trimap dan mask biner diuji. Gambar survei serta data jawaban lama dipertahankan. |

Tahap berikutnya adalah validasi acuan manual, pengumpulan suara, penulisan analisis pribadi dan perekaman demo.


## 23 Desember 2026 — Uji akhir program

| Kegiatan | Hasil |
|---|---|
| Menjalankan `python run_all.py` | Tujuh tahap selesai. Empat matte dan enam pasangan menghasilkan 24 komposit. Pengujian kernel 3, 7, 15 dan 31 menggunakan foto acuan gajah. |
| Menguji demo dan editor | Demo menerima trimap dan mask biner. Uji tombol secara simulasi mencakup penggantian kernel, kekuatan Lab dan tampilan matting. Penyimpanan editor diuji pada salinan sementara. |
| Memeriksa dua acuan alpha | Seluruh perubahan berada di area *unknown*. Ukuran dan format kedua PNG sesuai dengan masukan program evaluasi. |
| Menghitung ulang galat alpha | FG 02 menghasilkan SAD 546,5686 dan MSE 0,020850. FG 03 menghasilkan SAD 296,4157 dan MSE 0,019625. |
| Memeriksa data dan survei | EXIF model kamera dan waktu terbaca pada 20 berkas. Enam gambar survei beserta kuncinya identik saat dibuat ulang. |
| Merekap survei | 18 respons lengkap menghasilkan 108 suara. Alpha dan Alpha + Lab masing-masing memperoleh 48 suara, MIXED_CLONE 9 suara dan MIXED_CLONE + Lab 3 suara. Hasil per soal sesuai dengan kunci Q01–Q06. |

Tindak lanjut mencakup pemeriksaan bukti kertas NRP bertanggal, izin foto dan validasi acuan manual.
