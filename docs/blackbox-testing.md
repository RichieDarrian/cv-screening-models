# Lembar Black-Box Testing (Tabel 3.9)

Dijalankan oleh minimal lima mahasiswa di luar tim (subbab 3.3.9). Satu lembar per penguji.

- Nama penguji:
- Tanggal:
- Perangkat dan peramban:
- Versi aplikasi (commit):

## Persiapan oleh tim

```bat
py tests/fixtures/make_fixtures.py
py -m streamlit run app.py
```

Berkas uji ada di `tests/fixtures/`. Untuk skenario 8, jalankan aplikasi tanpa `OPENAI_API_KEY` (atau dengan
kunci yang salah) agar layanan LLM tidak merespons.

## Skenario

| No | Fitur | Langkah | Berkas/masukan | Keluaran yang diharapkan | Keluaran aktual | Berhasil (ya/tidak) |
|---|---|---|---|---|---|---|
| 1 | F1 | Unggah berkas, pilih posisi Data Analyst, klik Analyze | `cv_valid.pdf` | Teks terbaca dan analisis berjalan | | |
| 2 | F1 | Sama seperti no. 1 | `cv_valid.docx` | Teks terbaca dan analisis berjalan | | |
| 3 | F1 | Unggah berkas, pilih posisi, klik Analyze | `cv_notes.txt` | Pesan kesalahan format ditampilkan | | |
| 4 | F1 | Unggah berkas, pilih posisi, klik Analyze | `cv_scanned.pdf` | Pesan bahwa teks tidak dapat dibaca | | |
| 5 | F1 | Unggah berkas, pilih posisi, klik Analyze | `cv_large.pdf` (lebih dari 5 MB) | Pesan batas ukuran ditampilkan | | |
| 6 | F2 | Unggah `cv_valid.pdf` tanpa memilih posisi | - | Tombol Analyze tidak aktif | | |
| 7 | F2, F3 | Pilih posisi bertanda "(limited data)", misalnya DevOps Engineer, klik Analyze | `cv_valid.pdf` | Hasil tampil dengan penanda "limited data" | | |
| 8 | F5 | Jalankan aplikasi tanpa kunci LLM, analisis CV | `cv_valid.pdf` | Probabilitas, skor kemiripan, dan temuan tetap tampil tanpa kalimat LLM | | |
| 9 | F7 | Setelah analisis, klik Download PDF report | - | Berkas PDF berisi seluruh hasil analisis | | |
| 10 | F5 | Analisis CV dua kolom, lalu CV bertabel | `cv_two_column.pdf`, `cv_table.docx` | Peringatan keterbacaan format bagi ATS ditampilkan pada umpan balik | | |
| 11 | F8 | Buka "Match with a job posting (optional)", tempel isi `job_posting.txt`, analisis | `cv_valid.pdf` | Skor kecocokan dan daftar istilah lowongan yang belum ada pada CV ditampilkan | | |
| 12 | F8 | Analisis tanpa mengisi lowongan | `cv_valid.pdf` | Hasil F3-F7 tetap tampil, bagian kecocokan lowongan tidak ditampilkan | | |

## Catatan penguji

Tulis kendala atau perilaku aneh yang ditemukan di luar skenario.

## Pengujian otomatis

Skenario 1-5 dan 7-12 juga diuji otomatis oleh tim sebelum sesi dengan penguji:

```bat
py -m pytest -q
```
