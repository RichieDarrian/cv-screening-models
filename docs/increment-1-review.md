# Tinjauan Inkremen 1

Catatan wawancara tinjauan Inkremen 1. Isi kolom masukan selama atau segera setelah sesi, lalu ringkas hasilnya
ke bagian evaluasi subjektif di laporan dan ke baris 1.1 log iterasi.

- Tanggal: Kamis, 17 Desember 2026, pukul 15.00 WIB
- Narasumber: Bapak Jeffrey, dosen dari sisi model
- Bentuk: wawancara semi-terstruktur, sekitar 30-45 menit
- Pewawancara dan pencatat:
- Izin pencantuman nama di laporan: ya / tidak
- Izin rekaman audio: ya / tidak
- Commit yang ditinjau: tag `v0.1-increment1` dan perbaikan anonimisasi nama (commit `6bbffd2`)

## Materi yang disiapkan

- Penyaringan data dan bukti label template (macro F1 0,501 pada baris template, 0,630 pada baris spesifik)
- Perbaikan anonimisasi nama alat dan pembersihan teks template generator
- Kinerja empat model, pemilihan model dengan uji t pada cross-validation, dan uji McNemar
- Perbandingan R1 dan R2 (SBERT)
- Macro F1 per posisi
- Standar industri dan kata yang dikeluarkan
- Dashboard CVCheck yang sudah berjalan, untuk demo singkat bila diminta

## Ringkasan yang dibacakan

Sistem analisis CV ini berorientasi pada pelamar. Pengguna mengunggah CV dan memilih posisi, lalu sistem memberi
probabilitas kelolosan dan saran perbaikan yang dapat ditelusuri ke temuan model dan aturan. Survei tim terhadap
53 responden menunjukkan 56% dari 43 responden yang pernah melamar pernah ditolak tanpa tahu alasannya dan 55%
tidak tahu bagian CV yang perlu diperbaiki.

| Aspek | Hasil Inkremen 1 |
|---|---|
| Data | 10.174 baris, setelah penyaringan 2.670 baris dari 25 posisi (2.136 latih, 534 uji) |
| Data yang dibuang | 503 teks bukan CV (99,8% reject) dan 6.998 baris beralasan template (72,4%) |
| Pemilihan model | Model paling sederhana yang tidak signifikan lebih buruk dari skor CV tertinggi (corrected resampled t-test, LR vs XGBoost p = 0,114) |
| Model terbaik | LR, macro F1 CV 0,642, macro F1 uji 0,630, ROC-AUC 0,728 |
| Uji McNemar terhadap LR | Tidak ada yang signifikan (p 0,283-0,545) |
| SBERT (RQ2) | Macro F1 0,630 menjadi 0,620 (p = 0,441) sehingga dashboard memakai R1 |
| Ambang keputusan | 0,53 dari cross-validation pada data latih. Macro F1 uji tetap 0,629, recall reject naik dari 0,484 menjadi 0,561 |
| Waktu analisis satu CV | Rata-rata 0,39 detik, paling lama 0,51 detik |
| Standar industri | 57 kata dan 61 bigram dikeluarkan setelah peninjauan manual, ditambah 17 kata artefak kemurnian kelas. Bigram hanya dibentuk di dalam satu baris atau kalimat |
| Anonimisasi | CV yang masih memuat nama turun dari 693 menjadi 45. Nama alat seperti Java dan Docker tidak lagi dianggap nama orang (token [NAMA] turun dari 51.082 menjadi 14.464) |
| Pembersihan template | Judul bagian, paragraf persona generator, catatan tentang resume, dan placeholder dibuang dari input model |
| Posisi terlemah | UI Engineer (0,526) dan Product Manager (0,542). Sebagian besar kesalahannya berasal dari CV dengan alasan keputusan pendek seperti "experience" atau "cultural fit" yang tidak tampak pada teks CV |

## Pertanyaan dan masukan

| No | Pertanyaan | Lanjutan bila perlu | Masukan narasumber |
|---|---|---|---|
| 1 | Apakah rumusan masalah dan empat pertanyaan penelitian kami sudah jelas dan layak dijawab dengan data yang ada? | Perlukah RQ1-RQ2 dibatasi secara eksplisit pada dataset sintetis ini? | |
| 2 | Apakah empat algoritma (LR, Linear SVM, RF, XGBoost) dengan TF-IDF sudah cukup, atau ada algoritma atau representasi lain yang sebaiknya dicoba, dengan target web memberi hasil di bawah 30 detik? | Perlukah transformer yang di-fine-tune atau bigram pada TF-IDF? | |
| 3 | Apakah macro F1-score tepat sebagai metrik utama, atau perlu metrik tambahan seperti PR-AUC atau MCC? | Karena dashboard menampilkan probabilitas, perlukah Brier score dilaporkan sebagai metrik utama? | |
| 4 | Apakah satu kali pembagian data 80/20 dengan satu seed dan data uji 534 CV sudah memadai, atau sebaiknya memakai repeated CV atau beberapa seed? | XGBoost unggul di cross-validation (0,687) tetapi tidak di data uji (0,644). Bagaimana melaporkannya? | |
| 5 | Apakah menghapus 72% baris berlabel noise dapat dipertanggungjawabkan secara metodologis dan bagaimana sebaiknya kami melaporkannya? | Perlukah hasil model pada data sebelum penyaringan dilaporkan sebagai pembanding? | |
| 6 | Uji t pada cross-validation dan uji McNemar pada data uji sama-sama tidak signifikan sehingga kami memilih LR karena paling sederhana dan mudah ditafsirkan. Apakah kesimpulan ini tepat, atau perlu uji lain? | Perlukah interval kepercayaan bootstrap atau uji 5x2cv (Dietterich, 1998)? | |
| 7 | Apakah pendekatan standar industri dari rata-rata nilai SHAP dengan filter dan peninjauan manual ini wajar dan adakah cara yang lebih sistematis? | Perlukah peninjauan manual dilakukan lebih dari satu orang? | |
| 8 | Apa satu kelemahan terbesar yang harus kami perbaiki sebelum lanjut ke Inkremen 2 dan apakah kami boleh lanjut? | Perbaikan mana yang wajib sebelum Inkremen 2 dan mana yang boleh paralel? | |

## Keputusan

- [ ] Lanjut ke Inkremen 2 tanpa perubahan
- [ ] Lanjut ke Inkremen 2 dengan perbaikan paralel (tulis di tindak lanjut)
- [ ] Ulangi Inkremen 1 (alur Koreksi atau Verifikasi) dengan perubahan berikut:

## Tindak lanjut

| Tindakan | Penanggung jawab | Tenggat |
|---|---|---|
| | | |

## Baris log iterasi (salin ke log iterasi di laporan)

| Inkremen/iterasi | Tanggal | Artefak yang ditinjau | Peninjau dan cara tinjauan | Temuan | Keputusan |
|---|---|---|---|---|---|
| 1.1 | 17 Desember 2026 | Hasil pelatihan empat model | Bapak Jeffrey, dosen dari sisi model, wawancara | | |
