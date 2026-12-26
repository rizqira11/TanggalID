# TanggalID

Evaluasi penguraian ungkapan waktu bahasa Indonesia. B1 berisi 240 frasa pengembangan, B2 berisi 100 kalimat buatan dengan target dan 20 kontrol buatan. Nama berkas lama dataset_kalimat_nyata.csv dipertahankan untuk kompatibilitas. Kalimat tersebut bukan percakapan atau berita yang dikumpulkan dari pengguna.

B3 memuat metadata 54 kutipan publik dari Antara dan CNN Indonesia. Teks asli dan normalisasinya tidak didistribusikan. Berkas hasil memuat prediksi, label, dan status agar penghitungan skor dapat diulang tanpa mengunduh artikel. Label acuan belum diverifikasi oleh penilai independen.

## Replikasi

Gunakan Python 3.15.3, Node.js 24.22.0, dan zona waktu Asia/Jakarta. Jalankan dari direktori utama pada salinan kerja karena skrip memperbarui CSV hasil.

```sh
export TZ=Asia/Jakarta
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --prefix js_eval
python eval_python.py
node js_eval/eval_js.js
python analisis_hasil.py
python eval_tahap2.py
python skor.py
```

Untuk menguji ulang pengurai pada B3, sediakan teks yang diperoleh secara sah dalam teks_lokal.csv dengan kolom id,text untuk setiap ID di dataset_berita_publik.csv. Jalankan `python eval_berita.py`. Isi halaman berita dapat berubah dan URL saja tidak menjamin kutipan identik. Jangan unggah teks lokal. Skor B3 dalam skor.py memakai prediksi arsip.

PLAN.md dan nilai pemeriksanya merujuk pada tahap pertama. Sepuluh konfigurasi diringkas menjadi sembilan baris karena kedua konfigurasi dateparser Indonesia memiliki status identik. Pengembangan data buatan, kode, dan analisis dibantu AI.
