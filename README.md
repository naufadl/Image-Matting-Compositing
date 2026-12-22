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

Pipeline membaca foto asli di `data/raw`, trimap yang disimpan di `data/trimap`, acuan di `data/alpha_gt`, dan jawaban di `results/qualitative/admin/votes.csv`. Anotasi dan jawaban merupakan input eksternal. Program tidak mengarang nilai yang belum tersedia. File hasil utama diperbarui saat perintah dijalankan ulang.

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

Tanpa `--show`, hasil disimpan di `results/demo` tanpa membuka jendela. `--output` memilih folder lain. Posisi horizontal, posisi dasar, dan tinggi relatif diatur dengan `--x`, `--bottom`, dan `--height`. Sisi terpanjang demo dibatasi 960 piksel. Gunakan `--max-side 1280` untuk resolusi eksperimen. Posisi demo bebas, sedangkan eksperimen memakai lima konfigurasi tetap di `src/blending.py`.

## Membaca keluaran

| Folder di results | Isi |
|---|---|
| alpha | Matte, PNG RGBA, waktu dan sumber trimap |
| composite | Lima pasangan dengan kernel 3, ambang 128 dan pusat mask yang sama untuk kedua metode |
| harmonization | Perbandingan sebelum dan sesudah transfer statistik warna ke foreground |
| metrics | Metrik terhadap GT 03, SAD dan MSE per crop, ringkasan Lab |
| comparison | Kolase data dan detail 180 × 180 pada koordinat yang sama untuk empat kondisi |
| ablation | Empat ukuran kernel, grafik dan tabel untuk gajah tanpa harmonisasi |
| qualitative | Gambar untuk responden, kunci pengacakan, suara dan rekap |

Hanya pasangan gajah 03 memiliki acuan foto nyata. PSNR, SSIM dan LPIPS SqueezeNet v0.1 dihitung pada RGB seluruh gambar 960 × 1280. Posisi, fokus dan pose GT berbeda sehingga angka juga dipengaruhi ketidakselarasan. Statistik Lab memakai piksel foreground dengan alpha minimal 128 dan seluruh latar. SAD adalah jumlah galat absolut pada skala 0–1 tanpa pembagian 1000. MSE adalah rata-rata kuadrat galat pada piksel trimap 128.

## Anotasi dan evaluasi responden

Gunakan `python trimap.py` untuk mengubah trimap. Setelah mengubah trimap, buat ulang hasil dan tinjau kembali acuan terkait. Untuk acuan independen, jalankan `python alpha_editor.py`, pilih objek lalu tekan N untuk mulai dari trimap. Tentukan opasitas berdasarkan foto, D menyimpan progres dan S menyimpan PNG. Ulangi untuk dua crop. Periksa status di `results/metrics/alpha.csv`. Acuan yang masih identik dengan saran otomatis belum memenuhi anotasi manual.

Setiap responden mendapat satu paket berbeda di `results/qualitative/share`. Kode R01–R05 harus sesuai dengan paketnya. Setiap orang memilih satu gambar A–D untuk S01–S05. Urutan metode memakai seed 5054241021. Jangan bagikan folder admin. Paket ZIP yang sudah dikirim dipertahankan saat menjalankan ulang. Jika stimulus berubah, pisahkan survei lama sebelum memulai sesi baru.

Ekspor respons Google Forms sebagai CSV, ekstrak ZIP jika perlu, lalu jalankan:

```powershell
python src/qualitative.py --forms "C:\lokasi\jawaban.csv"
```

Alternatifnya, isi `votes.csv` lalu jalankan `python src/qualitative.py`. Respons yang bertentangan untuk satu kode akan ditolak. Rekap per metode berada di `admin/summary.csv`. Periksa total 25 suara dari lima kode unik sebelum pelaporan.

## Data dan privasi

Data memuat empat foreground, lima background, satu GT dan sepuluh foto pendamping. Beberapa pendamping memakai layar laptop atau tidak memperlihatkan tanggal. Periksa kembali ketentuan kertas bertanggal sebelum pengumpulan. Izin setiap orang lain yang muncul perlu dikonfirmasi oleh pemilik foto. Jangan memublikasikan data pribadi atau EXIF tanpa mempertimbangkan izin. Rincian proses tersedia di [logbook](LOGBOOK.md), [hipotesis](HIPOTESIS.md) dan [deklarasi AI](AI_DECLARATION.md).
