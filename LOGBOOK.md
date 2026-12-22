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
| Menguji blending dan harmonisasi | Lima pasangan menghasilkan 20 komposit. Statistik Lab dihitung per kanal. |
| Mengevaluasi acuan | PSNR, SSIM dan LPIPS dihitung untuk GT 03. Dua acuan alpha 200 × 200 masih identik dengan draf otomatis. |
| Mengubah kernel Gaussian | Empat ukuran diuji pada FG 03 dan BG 03. Kernel 3 mereproduksi baseline. |
| Menyiapkan uji responden | Lima paket gambar diacak dan draf Google Form dibuat. Rekap awal masih kosong. |
| Menguji reproduksi dan demo | Pipeline berjalan berurutan. Input trimap dan mask biner diuji. Gambar survei serta data jawaban lama dipertahankan. |

Tahap berikutnya adalah validasi acuan manual, pengumpulan suara, penulisan analisis pribadi dan perekaman demo.

