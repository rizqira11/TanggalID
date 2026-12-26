# Rencana Eksperimen Terkunci: TanggalID (Evaluasi Parser Tanggal dan Waktu Bahasa Indonesia)

Tanggal penguncian: 2026-12-26  
Lokasi kerja: `TanggalID/`

## 1. Tujuan dan Pertanyaan Penelitian
Mengukur keandalan pustaka parser tanggal-waktu siap pakai (lintas Python dan JavaScript) pada ungkapan tanggal dan waktu bahasa Indonesia secara sistematis.

- **RQ1 (Akurasi):** Berapa tingkat ketepatan (*exact match*) masing-masing pustaka parser pada 240 ungkapan waktu bahasa Indonesia di 8 kategori?
- **RQ2 (Gagal Baca vs. Salah Diam-diam):** Seberapa sering parser gagal baca secara eksplisit (`None`/kosong/galat) dibandingkan mengembalikan tanggal atau jam yang **salah diam-diam** (*silent error*)?
- **RQ3 (Pola Kesalahan & Pengaruh Konfigurasi):** Kategori kebahasaan mana yang paling sering memicu kegagalan atau salah diam-diam, dan sejauh mana pengaturan bawaan vs. pengaturan lokal Indonesia (seperti `languages=['id']` dan `DATE_ORDER='DMY'`) memengaruhi hasil?

## 2. Tanggal Acuan (Anchor)
- `RELATIVE_BASE`: `2026-12-25 10:00:00` (Jumat, 25 Desember 2026, pukul 10:00).
- Setiap kasus memiliki jawaban acuan (*gold standard*) tunggal dalam format ISO-8601 (`YYYY-MM-DD` untuk granularitas `date`, atau `YYYY-MM-DD HH:MM` untuk granularitas `datetime`).

## 3. Struktur Korpus Uji (240 Kasus, 8 Kategori x 30 Kasus)
1. **C1_Tanggal_Baku (30):** Tanggal absolut baku bahasa Indonesia, termasuk nama hari dan singkatan bulan baku.
2. **C2_Ejaan_dan_Variasi (30):** Ejaan lama/tidak baku (`Pebruari`, `Nopember`, `Jum'at`, `Ags`, `Sept`, `tgl`, huruf kapital/kecil).
3. **C3_Format_Numerik_DMY (30):** Format numerik Indonesia (`DD/MM/YYYY`, `DD-MM-YYYY`, `DD.MM.YYYY`, `DD/MM/YY`), terdiri dari 15 kasus tidak ambigu (tanggal > 12) dan 15 kasus rawan tertukar `MM/DD` (tanggal <= 12 dan tanggal != bulan).
4. **C4_Relatif_Lokal (30):** Ungkapan relatif dengan angka atau kata khusus (`hari ini`, `kemarin`, `besok`, `lusa`, `kemarin lusa`, `3 hari lalu`, `2 minggu lagi`, `sebulan yang lalu`, `minggu depan`, dll.).
5. **C5_Angka_Terbilang (30):** Ungkapan relatif menggunakan kata bilangan bahasa Indonesia (`tiga hari yang lalu`, `dua minggu lagi`, `setengah jam lagi`, dll.).
6. **C6_Jam_dan_Bagian_Hari (30):** Penyebutan jam lokal (`pukul 14.30`, `jam 2 siang`, `jam 7 malam`, konvensi `setengah delapan` = `07:30`, `kurang 15`, `lewat 15`).
7. **C7_Zona_Waktu_ID (30):** Tanggal dan jam disertai penanda zona waktu Indonesia (`WIB`, `WITA`, `WIT`). Evaluasi utama mencocokkan tanggal dan jam dinding (*wall-clock time*) yang tertera pada teks; pencatatan sekunder mengecek apakah informasi zona waktu/offset ikut dikenali.
8. **C8_Ragam_Percakapan_Chat (30):** Singkatan dan gaya pesan singkat sehari-hari (`bsk`, `kmrn`, `tgl`, `mlm`, `pg`, `sr`, `2 hr lagi`, `3 mgg lalu`, tahun 2 digit).

## 4. Kriteria Penilaian
Setiap keluaran parser pada satu kasus diklasifikasikan ke dalam tepat satu label:
- **OK (Benar):** Tanggal (untuk granularitas `date`) atau tanggal dan jam-menit (untuk granularitas `datetime`) cocok persis dengan jawaban acuan.
- **SALAH (Salah Diam-diam):** Parser mengembalikan objek tanggal/waktu yang valid tanpa galat, tetapi nilainya tidak cocok dengan jawaban acuan.
- **KOSONG (Gagal Baca):** Parser mengembalikan `None`, daftar kosong, atau melempar pengecualian (*exception*).

## 5. Pustaka yang Dievaluasi
Pustaka yang sudah tersedia atau mudah dipasang di lingkungan lokal (Python & Node.js):
- **Python:** `dateparser` (mode default `id`, mode `id` + `DATE_ORDER='DMY'`, dan mode auto-detect tanpa `languages`), `python-dateutil` (`fuzzy=True`, `dayfirst=True`), `parsedatetime`, `datefinder`.
- **JavaScript (Node.js):** `chrono-node` (default & locale `id` bila tersedia), `any-date-parser`.
- **Aturan tambahan:** Jika suatu pustaka tidak mendukung `id` secara resmi, statusnya dicatat secara eksplisit sebagai pembanding umum (*general baseline*), bukan diklaim sebagai parser bahasa Indonesia.
