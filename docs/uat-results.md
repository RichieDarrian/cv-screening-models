# Hasil User Acceptance Testing

Kuesioner ada di [`../uat/kuesioner.md`](../uat/kuesioner.md). Data yang dipakai ada di
[`../uat/responses.csv`](../uat/responses.csv), dihitung dengan `py uat/score_uat.py uat/responses.csv`, dan hasilnya
ada di `results/uat/`.

| Keterangan | Isi |
|---|---|
| Waktu pengambilan data | 14-19 Desember 2026 |
| Formulir | "Survei Kegunaan Aplikasi CVCheck" (Google Forms) |
| Isian yang masuk | 35 |
| Isian yang dianalisis | 30 |
| Isian yang tidak dianalisis | 5, yaitu 3 mahasiswa semester 1-4 dan 2 responden yang belum mencoba aplikasi dengan CV sendiri |

Seluruh 30 responden adalah mahasiswa semester 5 ke atas di luar tim. Posisi yang dipilih adalah Data Scientist (11),
Data Analyst (6), Software Developer (4), Business Analyst (4), AI Engineer (3), dan Data Engineer (2).

## System Usability Scale (RQ4)

| Ukuran | Nilai |
|---|---|
| Rata-rata | 82,75 |
| Median | 86,25 |
| Simpangan baku | 13,90 |
| Terendah dan tertinggi | 50 dan 100 |
| Responden dengan skor 68 ke atas | 23 dari 30 (76,7%) |
| Acuan | 68 |

Rata-rata berada di atas acuan 68 dan batas 70 untuk kegunaan yang dapat diterima. Tidak ada responden dengan skor di
bawah 50.

## Kebermanfaatan umpan balik (RQ3)

| Butir | Rata-rata | Skor 4-5 |
|---|---|---|
| FB1. Saran relevan dengan posisi yang dipilih | 4,27 | 96,7% |
| FB2. Responden tahu apa yang perlu diubah pada CV | 4,23 | 90,0% |

## Catatan

- `uat/responses.csv` hanya memuat status, posisi, jawaban SUS1-SUS10, dan FB1-FB2. Waktu pengisian, tangkapan
  layar, dan jawaban terbuka tidak dimuat agar responden tidak dapat dikenali.
- Hasil yang sama dengan Tabel 4.21 dan 4.22 pada laporan.
