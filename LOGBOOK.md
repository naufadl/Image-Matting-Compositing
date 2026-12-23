# Logbook CPMK 4 — Visi Komputer

**NRP 5054241021 · Track M — Matting & Compositing**

## 16 Desember 2026 — Persiapan proyek dan pemeriksaan data

| Kegiatan | Hasil |
|---|---|
| Menentukan metode dari tiga digit NRP 021 | Dapat closed-form matting dengan trimap manual, alpha blending, Poisson MIXED_CLONE, dan harmonisasi Lab. |
| Menyiapkan repositori dan struktur folder | Sudah di-commit, yaitu commit awal `6809151` dan struktur folder `bce0f28`. |
| Memotret tanaman dan boneka berbulu | Dapat 2 foreground, 2 background, 2 ground truth, dan 5 frame pendamping. |
| Cek metadata dan frame pendamping | Sebelas file beresolusi 3120 × 4160 piksel. Model kamera (vivo 1902) dan tanggal pengambilan terbaca di EXIF, tapi tanggal di kertas belum kelihatan jelas. |
| Membandingkan BG dan GT | Sudut kameranya bergeser, terutama di pasangan boneka. Bagian bawah objek terpotong di kedua GT, dan tangan masih kelihatan di FG boneka. |
| Menyusun hipotesis | Draf prediksi dan rancangan pengujian ditulis di `HIPOTESIS.md`. |

Hipotesis dicatat di commit `11fa4d8`. Berikutnya perlu memperbaiki foto dan menyiapkan anotasi.

## 22 Desember 2026 — Implementasi dan evaluasi

| Kegiatan | Hasil |
|---|---|
| Menyusun ulang dataset | Tanaman diganti charger karena tanaman terlalu sulit anotasinya (daunnya kecil dan baanyak). Sekarang ada 10 foto utama dan 10 pendamping. GT komposit baru ada untuk gajah. |
| Memproses empat trimap | Dengan PyMatting, jadi empat matte dan foreground transparan ukuran 960 × 1280. |
| Mencoba blending dan harmonisasi | Dari enam pasangan jadi 24 komposit. Statistik Lab dihitung per kanal. |
| Evaluasi dengan acuan | Menghitung PSNR, SSIM, dan LPIPS untuk GT 03. Alpha dievaluasi pakai dua crop 200 × 200 piksel. |
| Mengubah kernel Gaussian | Mencoba empat ukuran di FG 03 dan BG 03. Hasil kernel 3 sama dengan baseline. |
| Menyiapkan uji responden | Lima paket awal diganti jadi satu draf Google Form berisi gambar Q01–Q06. Rekapnya dites dulu dengan tujuh respons simulasi. |
| Tes reproduksi dan demo | Pipeline bisa jalan berurutan. Input trimap dan mask biner sudah dicoba. |

## 23 Desember 2026 — Uji akhir program

| Kegiatan | Hasil |
|---|---|
| Menjalankan `python run_all.py` | Tujuh tahap selesai, menghasilkan empat matte dan 24 komposit dari enam pasangan. Kernel 3, 7, 15, dan 31 diuji pakai foto acuan gajah. |
| Tes demo dan editor | Demo bisa menerima trimap dan mask biner. Tombol ganti kernel, kekuatan Lab, dan tampilan matting diuji lewat simulasi. Fitur simpan di editor dicoba pada salinan file. |
| Cek dua acuan alpha | Perubahannya hanya di area *unknown*. Ukuran dan format kedua PNG sudah cocok untuk program evaluasi. |
| Hitung ulang galat alpha | FG 02: SAD 546,5686 dan MSE 0,020850. FG 03: SAD 296,4157 dan MSE 0,019625. |
| Cek data dan survei | Model kamera dan waktu di EXIF terbaca pada 20 file. Enam gambar survei dan kuncinya dibuat ulang, hasilnya sama. |
| Rekap survei | Terkumpul 18 respons lengkap (108 suara). Alpha dan Alpha + Lab masing-masing 48 suara, MIXED_CLONE 9, dan MIXED_CLONE + Lab 3. Hasil per soal sudah sesuai kunci Q01–Q06. |