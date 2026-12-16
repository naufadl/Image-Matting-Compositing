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

