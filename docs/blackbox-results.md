# Hasil Black-Box Testing

Skenario dan langkah ada di [`blackbox-testing.md`](blackbox-testing.md). Hasil per penguji ada di
[`blackbox/blackbox_results.csv`](blackbox/blackbox_results.csv).

- Penguji: lima mahasiswa di luar tim (P1-P5). Nama penguji disimpan oleh tim dan tidak dimuat di repo publik.
- Berkas uji: `tests/fixtures/`
- Tanggal pengujian: 12 Desember 2026
- Versi yang diuji: aplikasi di https://check-cv-feedback.streamlit.app, versi terakhir pada `main` (merge PR #9, commit `9eb992b`, 11 Desember 2026)
- Perangkat: empat penguji memakai peramban di laptop, satu penguji memakai peramban di ponsel

## Ringkasan

| No | Fitur | Skenario | Berhasil |
|---|---|---|---|
| 1 | F1 | Unggah PDF berteks yang valid | 5 dari 5 |
| 2 | F1 | Unggah DOCX yang valid | 5 dari 5 |
| 3 | F1 | Unggah berkas dengan format lain | 5 dari 5 |
| 4 | F1 | Unggah PDF hasil pindaian tanpa teks | 5 dari 5 |
| 5 | F1 | Unggah berkas lebih dari 5 MB | 5 dari 5 |
| 6 | F2 | Analisis tanpa memilih posisi | 5 dari 5 |
| 7 | F2, F3 | Posisi dengan data terbatas | 5 dari 5 |
| 8 | F5 | Layanan LLM tidak merespons | 5 dari 5 |
| 9 | F7 | Unduh laporan | 5 dari 5 |
| 10 | F5 | Unggah CV yang memakai tabel atau tata letak dua kolom | 5 dari 5 |
| 11 | F8 | Tempelkan deskripsi lowongan berbahasa Inggris | 5 dari 5 |
| 12 | F8 | Analisis tanpa menempelkan deskripsi lowongan | 5 dari 5 |
| | | **Total** | **60 dari 60 (100%)** |

Seluruh 12 skenario berhasil pada kelima penguji, dan tidak ada catatan kendala di luar skenario. Karena
semua skenario lolos, Inkremen 3 tidak memerlukan iterasi perbaikan dari sisi fungsi. Black-box testing hanya
memeriksa apakah fitur berjalan sesuai harapan. Kegunaan dashboard diukur terpisah melalui user acceptance
testing dengan SUS.
