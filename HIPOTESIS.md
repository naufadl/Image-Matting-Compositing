# Hipotesis eksperimen matting dan compositing

**NRP 5054241021 · Track M · 16 Desember 2026**

Dokumen ini memuat prediksi sebelum eksperimen. Tiga digit terakhir NRP adalah 021. D1 = 1 menentukan Track M, D2 = 2 menentukan Poisson blending dengan `cv2.MIXED_CLONE`, dan D3 = 0 menentukan closed-form matting dengan trimap manual.

## H1 — Detail daun dan bulu

Pada tepi daun pakis dan bulu boneka, saya memperkirakan alpha blending dengan feathering ringan lebih mampu mempertahankan detail halus daripada Poisson MIXED_CLONE yang menggunakan mask biner. Alpha matte menyimpan tingkat opasitas setiap piksel. Ketika matte diubah menjadi mask biner, sebagian detail dengan opasitas rendah dapat hilang. MIXED_CLONE juga dapat mempertahankan tekstur latar yang kuat di tepi objek.

## H2 — Perbedaan pencahayaan

Pada pasangan dengan pencahayaan berbeda dan latar yang relatif polos, saya memperkirakan batas objek pada hasil MIXED_CLONE lebih menyatu dengan latar daripada hasil alpha blending sebelum harmonisasi. Poisson blending merekonstruksi intensitas dari gradien dengan nilai batas mengikuti citra tujuan. Alpha blending mempertahankan warna sumber pada bagian yang sepenuhnya opak.

## H3 — Harmonisasi warna Lab

Saya memperkirakan penyesuaian rata-rata dan simpangan baku per kanal L*, a*, dan b* akan memperkecil selisih statistik warna foreground dan background. Pada pasangan dengan perbedaan pencahayaan yang nyata, saya memperkirakan LPIPS terhadap foto acuan juga menurun. Jika warna dominan latar berasal dari motif kain, penyesuaian ini berpotensi mengubah warna asli boneka.
