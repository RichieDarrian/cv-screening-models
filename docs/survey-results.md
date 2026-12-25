# Hasil Survei Kebutuhan Pengguna

Survei daring "Survei Kebutuhan Pengguna untuk Sistem Umpan Balik CV Otomatis" (Google Forms). Isi lengkap dan
gambar ada pada subbab 3.2.3 laporan. Jawaban mentah disimpan oleh tim dan tidak dimuat di repo publik.

| Keterangan | Isi |
|---|---|
| Waktu pengambilan data | 20-22 November 2026 |
| Responden | 53 orang, seluruhnya menyetujui lembar persetujuan |
| Teknik sampel | Purposive dan snowball sampling |
| Sasaran | Mahasiswa tingkat akhir, lulusan baru, dan pencari kerja |
| Analisis | Frekuensi dan persentase, rata-rata skor Likert, dan analisis tematik untuk jawaban terbuka |

## Ringkasan temuan

1. **Profil.** 52 responden (98%) mahasiswa aktif dan satu lulusan baru. Sebanyak 39 responden (74%) pernah melamar
   dalam enam bulan terakhir, dan 38 responden (72%) memakai CV berbahasa Inggris.
2. **Masalah yang dialami.** Dari 43 responden yang pernah melamar, 24 (56%) sering atau kadang-kadang ditolak tanpa
   mengetahui alasannya. Sebanyak 29 responden (55%) tidak tahu bagian CV yang perlu diperbaiki, dan 25 responden
   (47%) sulit menulis deskripsi pengalaman yang terukur. Sebanyak 28 dari 51 responden (55%) belum pernah mendapat
   umpan balik atas CV mereka, tetapi 34 dari 51 (67%) merasa CV mereka sudah memenuhi standar perusahaan.
3. **Kebutuhan terhadap sistem.** Rata-rata skor kebutuhan alat penilai CV 4,25, keinginan mengetahui persentase
   kemungkinan lolos 4,38, pentingnya penjelasan penilaian 4,38, dan pentingnya saran perbaikan yang spesifik 4,42.
   Kesediaan mengunggah CV hanya 3,85, dan 30 responden (57%) khawatir data pribadinya disalahgunakan. Sebanyak
   45 responden (85%) memberi skor 4 atau 5 untuk kemungkinan merekomendasikan aplikasi seperti ini.
4. **Prioritas fitur.** Saran perbaikan deskripsi pengalaman (74%), probabilitas kelayakan CV (72%), pengecekan
   format ATS (64%), dan daftar kata kunci yang kurang (55%). Harapan tambahan terbesar adalah mencocokkan CV dengan
   deskripsi lowongan, dipilih 44 responden (83%).
5. **Jawaban terbuka.** Dari 45 jawaban yang memuat alasan, 24 menyebut aplikasi membantu mahasiswa dan lulusan baru
   yang mencari kerja atau magang, dan 10 menyebut aplikasi menunjukkan kekurangan CV.

## Tindak lanjut hasil survei

| Temuan survei | Keputusan | Alasan |
|---|---|---|
| Mencocokkan CV dengan deskripsi lowongan dipilih 83% responden | Ditambahkan sebagai F8 yang bersifat opsional | Memakai model SBERT dan kosakata TF-IDF yang sudah dibangun sehingga tidak membutuhkan model baru |
| Pengecekan format ATS dipilih 64% responden dan 30% khawatir format CV tidak terbaca ATS | Ditambahkan sebagai aturan keterbacaan ATS pada F5 | Berbasis aturan dan memakai hasil ekstraksi teks yang sudah ada |
| 57% responden khawatir data pribadinya disalahgunakan | Pemberitahuan privasi pada F1 | Memperkuat rancangan yang sudah ada, yaitu anonimisasi dan CV tidak disimpan |
| Aplikasi gratis (60%) dan hasil cepat (51%) | Ditetapkan sebagai kebutuhan nonfungsional | Memakai library sumber terbuka dan menargetkan waktu analisis kurang dari 30 detik |
| Ringkasan CV hanya dipilih 40% responden | Tidak dikembangkan | Paling sedikit dipilih dan tidak berkaitan dengan RQ |
| Contoh atau template CV (57%) | Tidak dikembangkan | Penelitian berfokus pada penilaian CV, bukan pembuatan CV |
| Dukungan CV berbahasa Indonesia (47%) | Tidak dikembangkan | Dataset hanya berbahasa Inggris dan 72% responden sudah memakai CV berbahasa Inggris |
| Riwayat dan perbandingan versi CV (42%) | Tidak dikembangkan | Membutuhkan penyimpanan CV yang bertentangan dengan prinsip perlindungan data |
| Saran terbuka agar sistem menjelaskan alasan penilaian, menunjukkan bagian yang perlu diperbaiki, relevan dengan posisi, dan terbuka tentang standar penilaian | Dipenuhi oleh F5 dan F6 | Umpan balik merujuk pada standar industri setiap posisi dan dapat ditelusuri ke temuan sistem |
| Saran terbuka tentang tampilan yang menarik dan mudah digunakan | Diukur melalui user acceptance testing | Kegunaan dashboard dinilai dengan SUS untuk menjawab RQ4 |
| Saran terbuka tentang perbandingan dengan CV yang berhasil lolos | Dipenuhi sebagian oleh F5 | Standar industri disusun dari nilai SHAP CV berlabel select sehingga CV pengguna dibandingkan dengan pola CV yang lolos |
| Saran terbuka tentang kerja sama dengan penyedia lapangan kerja | Dicatat sebagai saran pengembangan | Membutuhkan kemitraan dengan perusahaan yang berada di luar lingkup proyek |
| Saran terbuka tentang rekomendasi proyek untuk beberapa posisi sekaligus | Tidak dikembangkan | Pengguna tetap dapat menganalisis CV yang sama untuk posisi berbeda satu per satu melalui F2 |
| CV magang melalui portal kampus dibuat otomatis | Dicatat sebagai batasan | Sistem tetap berguna untuk lamaran di luar portal kampus |
| Membaca seluruh isi lowongan, termasuk kualifikasi tambahan | Dipenuhi oleh F8 | Pengguna dapat menempelkan isi lowongan secara lengkap sehingga kualifikasi tambahan ikut dicocokkan dengan CV |
| Profil karyawan pada posisi yang dituju dan analisis profil pewawancara | Tidak dikembangkan | Mengambil data LinkedIn secara otomatis melanggar ketentuan layanan dan memprofilkan orang lain tanpa persetujuan bertentangan dengan UU Nomor 27 Tahun 2022 |
| Pertanyaan wawancara dan ulasan perusahaan dari Glassdoor | Tidak dikembangkan | Berada di luar fokus penilaian CV dan membutuhkan pengambilan data dari situs pihak ketiga |
| Rekomendasi workshop atau bootcamp bersertifikat | Dicatat sebagai saran pengembangan | Membutuhkan sumber data jadwal pelatihan yang selalu diperbarui |
