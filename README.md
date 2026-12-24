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
- **Prediksi teks tunggal**: hasil Positif/Negatif dengan keyakinan (confidence) per kelas, progress bar, dan tombol contoh cepat (Contoh Positif, Contoh Negatif, Contoh Ambigu).
- **Prediksi batch**: unggah file CSV atau Excel (.xlsx), lihat pratinjau (maksimal 50 baris) dengan filter sentimen dan pencarian kata, lalu unduh hasil sebagai CSV atau Excel. Tersedia tombol **Unduh Contoh CSV**.
- **Dashboard otomatis**: statistik ringkas, pie chart, bar chart, dan WordCloud terpisah untuk ulasan positif dan negatif.
- **Penanganan error**: pesan jelas bila file kosong, format salah, atau kolom teks tidak ditemukan.

## Tampilan aplikasi

### Prediksi teks tunggal dengan confidence
Contoh Positif: Positif 99,7%.

![Prediksi positif](aset/04_prediksi_positif.png)

Contoh Negatif: Negatif 99,5%.

![Prediksi negatif](aset/05_prediksi_negatif.png)

Contoh Ambigu: ulasan yang memuji tampilan tetapi mengeluh bunga tetap diprediksi Positif 99,3%. Model hanya punya dua kelas dan cenderung terlalu yakin pada kalimat ambigu.

![Prediksi ambigu](aset/06_prediksi_ambigu.png)

<!-- Setelah aset/08_dashboard.png dibuat, hapus tanda komentar pada baris berikut:
### Dashboard hasil prediksi batch
![Dashboard](aset/08_dashboard.png)
-->

### Penanganan error
Contoh: file tanpa kolom teks.

![Kolom teks tidak ditemukan](aset/07_error_tanpa_kolom.png)

| File yang diunggah | Pesan yang muncul |
|---|---|
| File hanya berisi header (`uji_error/uji_file_kosong.csv`) | File kosong, tidak ada data untuk dianalisis. |
| Tidak ada kolom teks (`uji_error/uji_tanpa_kolom_ulasan.csv`) | Kolom teks tidak ditemukan. Beri nama kolom ulasan: comment, ulasan, text, atau review. |
| Bukan CSV/Excel (`uji_error/uji_format_salah.txt`) | Format file tidak didukung. Gunakan .csv atau .xlsx. |
| Tidak memilih file | Pilih file CSV atau Excel (.xlsx) terlebih dahulu. |

## Hasil
Data uji berisi 5.928 ulasan (hasil undersampling, relatif seimbang).

| Model | Akurasi | Macro-F1 |
|---|---|---|
| TF-IDF + Logistic Regression (baseline) | 91,28% | 0,91 |
| **IndoBERT (fine-tuned)** | **93,25%** | **0,93** |

IndoBERT membuat 400 kesalahan dari 5.928 data uji (209 negatif salah ditebak positif, 191 positif salah ditebak negatif), sedangkan baseline 517.

![Confusion matrix baseline](aset/03_baseline_confusion.png)
![Confusion matrix IndoBERT](aset/02_indobert_confusion.png)

Hasil pada data validasi per epoch (model terbaik dipilih dari epoch 3 berdasarkan macro-F1):

| Epoch | Loss latih | Loss validasi | Akurasi | Macro-F1 |
|---|---|---|---|---|
| 1 | 0,2368 | 0,2001 | 0,9307 | 0,9306 |
| 2 | 0,1617 | 0,2071 | 0,9335 | 0,9335 |
| **3** | **0,1156** | **0,2312** | **0,9340** | **0,9340** |

![Kurva loss dan metrik validasi](aset/09_kurva_loss.png)

Loss validasi naik dari epoch ke epoch sementara loss latih terus turun, tanda overfitting ringan. Macro-F1 validasi masih naik tipis sampai epoch 3, sehingga epoch 3 yang dipakai.

## Data dan metode
- Sumber: hasil scraping ulasan EasyCash di Google Play Store (170.378 ulasan, hanya bintang 1 dan bintang 5). Bintang 5 diberi label positif dan bintang 1 label negatif. **Data mentah tidak disertakan** karena berisi data pribadi (nama pengguna di dalam ulasan).

![Distribusi bintang pada data mentah](aset/01_distribusi_data.png)

- Pembersihan ringan: huruf kecil, hapus URL, rapikan huruf berulang dan spasi, buang ulasan yang terlalu pendek, buang ulasan duplikat, dan buang teks yang sama tetapi berlabel bertentangan. Stopword dan kata negasi tidak dihapus agar makna tetap utuh.
- Setelah dibersihkan terdapat 165.520 ulasan (negatif 136.246, positif 29.274).
- Karena tidak seimbang, kelas negatif di-undersample secara acak menjadi 30.000 sebelum data dibagi.
- Pembagian data stratified 80/10/10: latih 47.419, validasi 5.927, uji 5.928.
- IndoBERT: 3 epoch, learning rate 2e-5, batch 32, max length 64, mixed precision (fp16) di GPU T4 Google Colab, sekitar 3,5 menit per epoch.

## Notebook (Google Colab)
Seluruh proses (EDA, pembersihan, pembagian data, baseline, fine-tuning IndoBERT, evaluasi, dan unggah model ke Hugging Face) ada di satu notebook, dan setiap baris kodenya diberi komentar:

[![Buka di Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/fahrezaandreansyah-197/sentimen-easycash/blob/main/notebooks/EasyCash_Sentimen_IndoBERT_Colab.ipynb)

Cara menjalankan: pilih *Runtime → Change runtime type → T4 GPU*, jalankan sel dari atas ke bawah, dan unggah `easycash.csv` saat diminta. Data mentah tidak ada di repositori ini, jadi file itu harus disediakan sendiri.

## Keterbatasan
- Hanya dua kelas (tanpa netral), sehingga ulasan ambigu tetap dipaksa menjadi positif atau negatif.
- Label berasal dari jumlah bintang, yang bisa tidak sesuai dengan isi teks.
- Data uji sengaja diseimbangkan (undersampling sebelum pembagian), jadi akurasi 93,25% berlaku untuk data sekitar 50:50, bukan distribusi asli (sekitar 82% negatif dan 18% positif).
- Model bisa terlalu yakin pada kalimat di luar domain ulasan aplikasi pinjaman. Confidence tinggi bukan jaminan jawaban benar (contoh: kalimat ambigu di atas mendapat 99,3%).
- Selisih akurasi 1,97 poin dari baseline belum diuji signifikansi statistik, dan belum ada validasi silang.
- Aplikasi berjalan di CPU dengan batas 1.000 baris dan 5 MB per unggahan.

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
1. **Prediksi tunggal**: klik salah satu tombol contoh cepat atau ketik ulasan sendiri, lalu klik **Analisis Sentimen**.
2. **Batch**: klik **Unduh Contoh CSV** (atau pakai `contoh/contoh_ulasan.csv`, kolom `ulasan`), unggah, lalu lihat dashboard, filter pratinjau, dan unduh hasilnya.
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
notebooks/      notebook Google Colab: pembersihan, baseline, fine-tuning, evaluasi (data mentah tidak disertakan)
uji_error/      file untuk menguji pesan error
requirements.txt
```
Data (`data/`) dan model (`model/`) tidak disimpan di repositori ini. Model diunduh dari Hugging Face.
