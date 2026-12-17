---
title: Sentimen EasyCash
emoji: 💬
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---

# Analisis Sentimen Ulasan EasyCash dengan IndoBERT

Tugas kelompok mata kuliah Informatika Sosial. Aplikasi web yang mengklasifikasikan ulasan Google Play Store aplikasi EasyCash menjadi **Positif** atau **Negatif**, lengkap dengan tingkat keyakinan (confidence).

- Model (publik): https://huggingface.co/Andreansyah12/indobert-easycash-sentimen
- Model dasar: `indobenchmark/indobert-base-p1`, di-fine-tune di Google Colab (GPU T4).

## Fitur
- **Prediksi teks tunggal**: hasil Positif/Negatif dengan confidence (%) per kelas dan progress bar.
- **Prediksi batch**: unggah file CSV atau Excel (.xlsx), lihat tabel preview, lalu unduh hasil sebagai CSV atau Excel.
- **Dashboard otomatis**: pie chart, bar chart, dan WordCloud terpisah untuk ulasan positif dan negatif.
- **Penanganan error**: pesan jelas bila file kosong, format salah, atau kolom teks tidak ditemukan.

## Tampilan aplikasi

### Prediksi teks tunggal dengan confidence
![Prediksi positif](aset/04_prediksi_positif.png)
![Prediksi negatif](aset/05_prediksi_negatif.png)

<!-- Setelah aset/08_dashboard.png dibuat, hapus tanda komentar pada baris berikut:
### Dashboard hasil prediksi batch
![Dashboard](aset/08_dashboard.png)
-->

### Penanganan error
![File kosong](aset/06_error_file_kosong.png)
![Kolom teks tidak ditemukan](aset/07_error_tanpa_kolom.png)

## Hasil
Data uji berisi 5.926 ulasan (hasil undersampling, relatif seimbang).

| Model | Akurasi | Macro-F1 |
|---|---|---|
| TF-IDF + Logistic Regression (baseline) | 91,61% | 0,92 |
| **IndoBERT (fine-tuned)** | **93,18%** | **0,93** |

IndoBERT membuat 404 kesalahan dari 5.926 data uji, sedangkan baseline 497.

![Confusion matrix baseline](aset/03_baseline_confusion.png)
![Confusion matrix IndoBERT](aset/02_indobert_confusion.png)

Hasil pada data validasi per epoch (model terbaik dipilih dari epoch 2 berdasarkan macro-F1):

| Epoch | Loss validasi | Akurasi | Macro-F1 |
|---|---|---|---|
| 1 | 0,1965 | 0,9343 | 0,9342 |
| **2** | **0,1922** | **0,9382** | **0,9382** |
| 3 | 0,2226 | 0,9365 | 0,9365 |

Loss validasi naik pada epoch 3, tanda awal overfitting, sehingga model dari epoch 2 yang dipakai.

## Data dan metode
- Sumber: hasil scraping ulasan EasyCash di Google Play Store. Bintang 5 diberi label positif dan bintang 1 label negatif. **Data mentah tidak disertakan** karena berisi data pribadi (nama pengguna di dalam ulasan).
- Pembersihan ringan: huruf kecil, hapus URL, rapikan huruf berulang. Stopword dan kata negasi tidak dihapus agar makna tetap utuh.
- Setelah dibersihkan terdapat 166.367 ulasan (negatif 137.093, positif 29.274).

![Distribusi data](aset/01_distribusi_data.png)

- Karena tidak seimbang, kelas negatif di-undersample menjadi 30.000 sebelum data dibagi, dan loss memakai bobot kelas.
- Pembagian data stratified 80/10/10: latih 47.403, validasi 5.925, uji 5.926.
- IndoBERT: 3 epoch, learning rate 2e-5, batch 32, max length 64.

## Keterbatasan
- Hanya dua kelas (tanpa netral), sehingga ulasan ambigu tetap dipaksa menjadi positif atau negatif.
- Label berasal dari jumlah bintang, yang bisa tidak sesuai dengan isi teks.
- Model bisa terlalu yakin pada kalimat ambigu atau di luar domain ulasan aplikasi pinjaman.

## Cara menjalankan

### Prasyarat
- Python 3.10 atau lebih baru (`python --version`).
- Git.
- Koneksi internet saat pertama kali menjalankan (model sekitar 500 MB diunduh otomatis dari Hugging Face, lalu disimpan di cache).
- RAM minimal sekitar 4 GB. GPU tidak diperlukan.

### Windows (PowerShell)
```powershell
git clone https://github.com/fahrezaandreansyah-197/sentimen-easycash.git
cd sentimen-easycash
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd app
$env:MODEL_ID="Andreansyah12/indobert-easycash-sentimen"
python app.py
```

### macOS / Linux
```bash
git clone https://github.com/fahrezaandreansyah-197/sentimen-easycash.git
cd sentimen-easycash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
cd app
export MODEL_ID="Andreansyah12/indobert-easycash-sentimen"
python app.py
```

Tunggu sampai muncul `Running on http://127.0.0.1:5000`, lalu buka alamat itu di browser. Pemuatan pertama bisa memakan waktu beberapa menit. **Jangan tekan Ctrl+C** selama menunggu. Untuk berhenti, tekan Ctrl+C di terminal.

### Mencoba
1. **Prediksi tunggal**: ketik ulasan lalu klik tombol prediksi.
2. **Batch**: unggah `contoh/contoh_ulasan.csv` (kolom `ulasan`), lalu lihat dashboard dan unduh hasilnya.
3. **Uji error**: unggah file di folder `uji_error/` untuk melihat pesan kesalahan.

Format file batch: CSV atau .xlsx dengan kolom teks bernama `comment`, `ulasan`, `text`, `review`, `teks`, atau `content`. Jika hanya ada satu kolom non-angka, kolom itu dipakai otomatis.

## Pengaturan (variabel lingkungan)
| Variabel | Fungsi | Default |
|---|---|---|
| `MODEL_ID` | ID model di Hugging Face, atau path folder model lokal | wajib bila `model/` tidak ada |
| `MAX_ROWS` | Maksimum baris per unggahan batch | 1000 |
| `MAX_MB` | Maksimum ukuran file unggahan (MB) | 5 |
| `HOST` | Alamat server | 127.0.0.1 |
| `PORT` | Port server | 5000 |

Contoh (PowerShell): `$env:PORT="8000"` lalu `python app.py`.

## Troubleshooting
| Masalah | Solusi |
|---|---|
| `Activate.ps1 cannot be loaded` (Windows) | Jalankan `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, lalu coba lagi |
| `pip` error setelah folder diganti namanya | Buat ulang `venv` dan pakai `python -m pip`, bukan `pip` |
| `KeyboardInterrupt` saat memuat model | Jangan menekan Ctrl+C. Jalankan ulang dan tunggu |
| Port 5000 sudah dipakai (sering di macOS) | Set `PORT` ke 8000, lalu buka `http://127.0.0.1:8000` |
| Tidak ada model / `MODEL_ID` kosong | Pastikan variabel `MODEL_ID` diset di terminal yang sama dengan `python app.py` |
| CSV hasil tampil di satu kolom di Excel | Gunakan tombol unduh Excel (.xlsx), atau impor CSV dengan pemisah titik koma |
| Download model lambat atau gagal | Cek koneksi internet, lalu jalankan ulang |

## Struktur proyek
```
app/            aplikasi Flask (app.py, templates/index.html)
aset/           gambar hasil
contoh/         contoh_ulasan.csv untuk uji batch
notebooks/      pra-pemrosesan dan baseline (data mentah tidak disertakan)
uji_error/      file untuk menguji pesan error
requirements.txt
```
Data (`data/`) dan model (`model/`) tidak disimpan di repositori ini. Model diunduh dari Hugging Face.
