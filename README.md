# Matting dan compositing foto objek

**Izzah Naufalia Adila · 5054241021 · EA234503 Visi Komputer · ITS**

Tiga digit akhir 021 menentukan Track M (D1 ganjil), Poisson `MIXED_CLONE` (D2 mod 3 = 2), dan closed-form matting dengan trimap (D3 mod 2 = 0). Eksperimen membandingkan alpha blending dan Poisson dengan serta tanpa harmonisasi Lab.

## Menjalankan proyek

Gunakan Python 3.12 dari direktori repositori. Contoh PowerShell untuk lingkungan baru:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_all.py
```

Jika dependensi sudah terpasang, cukup jalankan `python run_all.py`. Eksekusi pertama membutuhkan internet untuk bobot SqueezeNet. PyMatting juga mengompilasi fungsi numerik saat pertama kali dipakai. Uji sekali sebelum demo. Bobot model tidak dimasukkan ke Git.

Pipeline membaca foto asli di `data/raw`, trimap yang disimpan di `data/trimap`, acuan di `data/alpha_gt`, dan jawaban di `results/qualitative/forms/admin/votes.csv`. Anotasi dan jawaban merupakan input eksternal. Program tidak mengarang nilai yang belum tersedia. File hasil utama diperbarui saat perintah dijalankan ulang.

## Demo

```powershell
python demo.py --show
python demo.py --image "data/raw/foreground/fg_03.jpg" --mask "data/trimap/trimap_03.png" --bg "data/raw/background/bg_03.jpg" --kernel 7 --strength 0.75 --x 0.5 --bottom 0.94 --height 0.55 --show
```

Ganti tiga path untuk input baru. Foto dan mask harus sama ukuran setelah orientasi EXIF diterapkan. Objek berwarna putih. Mask biner 0/255 atau 0/1 dikonversi menjadi trimap melalui erosi dan dilasi. Nilai tengah trimap dapat berupa 127 atau 128. Gunakan PNG agar label utuh.

| Kontrol | Efek |
|---|---|
| 1, 2, 3, 4 | Kernel 3, 7, 15, 31 untuk dua kolom Alpha |
| - dan + | Kekuatan Lab turun atau naik 0,25 |
| M | Tampilkan masukan, trimap, matte, dan foreground |
| Q atau Esc | Tutup demo dari jendela utama |

Tanpa `--show`, hasil disimpan di `results/demo` tanpa membuka jendela. `--output` memilih folder lain. Posisi horizontal, posisi dasar, dan tinggi relatif diatur dengan `--x`, `--bottom`, dan `--height`. Sisi terpanjang demo dibatasi 960 piksel. Gunakan `--max-side 1280` untuk resolusi eksperimen. Posisi demo bebas, sedangkan eksperimen memakai enam konfigurasi tetap di `src/blending.py`.

## Membaca keluaran

| Folder di results | Isi |
|---|---|
| alpha | Matte, PNG RGBA, waktu dan sumber trimap |
| composite | Enam pasangan dengan kernel 3, ambang 128 dan pusat mask yang sama untuk kedua metode |
| harmonization | Perbandingan sebelum dan sesudah transfer statistik warna ke foreground |
| metrics | Metrik terhadap GT 03, SAD dan MSE per crop, ringkasan Lab |
| comparison | Kolase data dan detail 180 × 180 pada koordinat yang sama untuk empat kondisi |
| ablation | Empat ukuran kernel, grafik dan tabel untuk gajah tanpa harmonisasi |
| qualitative | Gambar untuk responden, kunci pengacakan, suara dan rekap |

Hanya pasangan gajah 03 memiliki acuan foto nyata. PSNR, SSIM dan LPIPS SqueezeNet v0.1 dihitung pada RGB seluruh gambar 960 × 1280. Posisi, fokus dan pose GT berbeda sehingga angka juga dipengaruhi ketidakselarasan. Statistik Lab memakai piksel foreground dengan alpha minimal 128 dan seluruh latar. SAD adalah jumlah galat absolut pada skala 0–1 tanpa pembagian 1000. MSE adalah rata-rata kuadrat galat pada piksel trimap 128.

## Evaluasi alpha

Evaluasi membandingkan hasil matting dengan dua acuan berukuran 200 × 200 piksel. SAD dan MSE hanya mencakup piksel pada area *unknown*.

| Objek | Piksel unknown | SAD | MSE |
|---|---:|---:|---:|
| Boneka pink (FG 02) | 6.141 | 546,5686 | 0,020850 |
| Gajah (FG 03) | 3.464 | 296,4157 | 0,019625 |

Jalankan `python alpha_editor.py` untuk membuka anotasi yang tersimpan. Tekan **N** jika ingin memulai ulang dari trimap. Tekan **S** untuk menyimpan hasil. Metrik tersedia di [alpha.csv](results/metrics/alpha.csv).

Untuk mengubah trimap, jalankan `python trimap.py`. Setelah mengubah trimap, buat ulang hasil dan tinjau kembali acuan terkait.

## Evaluasi responden

Sebanyak 18 respons lengkap menghasilkan 108 suara untuk enam skenario.

| Metode | Suara | Persentase |
|---|---:|---:|
| Alpha | 48 | 44,44% |
| Alpha + Lab | 48 | 44,44% |
| MIXED_CLONE | 9 | 8,33% |
| MIXED_CLONE + Lab | 3 | 2,78% |

Ada 15 inisial berbeda. Tiga inisial satu huruf masing-masing muncul dua kali dengan waktu dan pilihan berbeda. Semua respons dihitung karena kesamaan inisial saja tidak cukup untuk memastikan pengisian ganda.

Semua responden mengisi inisial dan memilih satu versi paling realistis pada setiap gambar Q01–Q06 di Google Form. Posisi metode A–D diacak per skenario dengan seed 5054241021. Gambar ada di `results/qualitative/forms`. Simpan kunci di folder admin dan pisahkan jawaban paket lama R01–R05.

Ekspor respons Google Forms sebagai CSV, ekstrak ZIP jika perlu, lalu jalankan:

```powershell
python src/qualitative.py --forms "C:\lokasi\jawaban.csv"
```

Gunakan ekspor lengkap dari respons terlama ke terbaru. Periksa pengisian ganda sebelum impor. Rekap ada di `results/qualitative/forms/admin/summary.csv`. Minimal lima responden berbeda dengan total enam suara per orang. Inisial dan email tidak disalin ke rekap.

## Data dan kondisi pencahayaan

[Kolase dataset](results/comparison/dataset.jpg) memuat empat foto objek, lima latar, satu foto acuan gajah, dan sepuluh foto pendamping. Seluruh foto asli berukuran 3120 × 4160 setelah koreksi orientasi. EXIF memuat model vivo 1902 dan waktu pemotretan.

Tepi halus terlihat pada bulu boneka pink (FG 02) dan telinga boneka gajah (FG 03). Dua contoh perpindahan dari dalam ruangan ke area luar beratap menggunakan latar yang berbeda.

| Skenario | Pasangan | Rata-rata L* objek | Rata-rata L* latar | Selisih absolut |
|---|---|---:|---:|---:|
| Q04 | Pengisi daya dan meja luar (FG 01, BG 04) | 63,71 | 43,54 | 20,17 |
| Q05 | Tas pink dan teras (FG 04, BG 05) | 68,88 | 33,45 | 35,43 |

[Statistik Lab](results/harmonization/lab_stats.csv) memakai piksel objek dengan alpha minimal 128 sebelum harmonisasi dan seluruh piksel latar. L* mengukur kecerahan perseptual dalam gambar. Warna material juga memengaruhi nilai ini sehingga selisih L* saja tidak mengukur intensitas cahaya di lokasi.

## Bukti foto dan privasi

Sembilan foto pendamping menampilkan NRP pada layar laptop. Pendamping FG 02 memakai kertas, tetapi tanggal tidak terlihat jelas. Bukti tersebut belum memenuhi seluruh ketentuan kertas NRP dan tanggal. Pendamping FG 03 juga memperlihatkan latar yang berbeda dari foto objek.

Status izin orang lain yang mungkin terekam belum terkonfirmasi. Publikasi foto yang menampilkan orang lain memerlukan izin mereka. Berkas asli memuat identitas dan metadata kamera. Simpan ekspor mentah Google Form di luar repo agar inisial peserta tidak ikut terunggah.

Rincian proses tersedia di [logbook](LOGBOOK.md), [hipotesis](HIPOTESIS.md) dan [deklarasi AI](AI_DECLARATION.md).
