# Kuesioner User Acceptance Testing

Untuk Google Forms. Responden: mahasiswa tingkat akhir dan lulusan baru di luar tim, minimal 30 orang
(subbab 3.3.9). Responden mencoba CVCheck dengan CV masing-masing sebelum mengisi.

## Bagian 1: Persetujuan

Penelitian ini menguji aplikasi CVCheck untuk mata kuliah Software Engineering, BINUS University. CV yang kamu
unggah hanya diproses selama sesi dan tidak disimpan. Jawaban kuesioner hanya dilaporkan secara agregat, dan
kamu boleh berhenti kapan saja.

- [ ] Saya bersedia berpartisipasi (wajib)

## Bagian 2: Profil

1. Status: mahasiswa tingkat akhir / lulusan baru (maksimal 2 tahun) / lainnya
2. Posisi yang kamu pilih di aplikasi: (jawaban singkat)

## Bagian 3: System Usability Scale

Skala 1 (sangat tidak setuju) sampai 5 (sangat setuju). Beri judul kolom `SUS1`-`SUS10` atau salin
pernyataan persis seperti di bawah agar `score_uat.py` dapat membacanya.

| Kode | Pernyataan |
|---|---|
| SUS1 | Saya rasa saya akan sering menggunakan sistem ini. |
| SUS2 | Saya merasa sistem ini terlalu rumit. |
| SUS3 | Saya merasa sistem ini mudah digunakan. |
| SUS4 | Saya membutuhkan bantuan teknisi untuk dapat menggunakan sistem ini. |
| SUS5 | Saya merasa fungsi-fungsi dalam sistem ini terintegrasi dengan baik. |
| SUS6 | Saya merasa ada terlalu banyak ketidakkonsistenan dalam sistem ini. |
| SUS7 | Saya rasa kebanyakan orang akan cepat belajar menggunakan sistem ini. |
| SUS8 | Saya merasa sistem ini sangat merepotkan untuk digunakan. |
| SUS9 | Saya merasa sangat percaya diri saat menggunakan sistem ini. |
| SUS10 | Saya perlu mempelajari banyak hal sebelum dapat menggunakan sistem ini. |

## Bagian 4: Kebermanfaatan umpan balik (RQ3)

Skala 1 (sangat tidak setuju) sampai 5 (sangat setuju).

| Kode | Pernyataan |
|---|---|
| FB1 | Saran yang diberikan relevan dengan posisi yang saya pilih. |
| FB2 | Saya tahu apa yang perlu saya ubah pada CV setelah membaca saran. |

## Bagian 5: Pertanyaan terbuka (opsional)

1. Bagian aplikasi yang paling membantu:
2. Bagian aplikasi yang membingungkan atau perlu diperbaiki:

## Mengolah hasil

Unduh jawaban dari Google Forms sebagai CSV, simpan sebagai `uat/responses.csv`, lalu:

```bat
py uat/score_uat.py uat/responses.csv
```
