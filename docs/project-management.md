# Manajemen Proyek (Gantt Chart dan Analisis Risiko)

Dokumen ini sama dengan Tabel 3.13 sampai 3.16 pada subbab 3.5 laporan. Kolom PIC adalah penanggung jawab utama,
sedangkan anggota lain tetap membantu. Pekerjaan pemrograman dipantau melalui commit dan pull request pada repo ini,
sehingga tanggal pada tugas pemrograman mengikuti riwayat commit.

## Gantt chart

Setiap bulan dibagi menjadi lima minggu, yaitu tanggal 1-7, 8-14, 15-21, 22-28, dan 29-31. Status "selesai" berarti
pekerjaan sudah berjalan sampai minggu kedua Desember 2026, dan status "rencana" berarti dijadwalkan pada minggu
berikutnya.

| No | Tugas | PIC | Jadwal |
|---|---|---|---|
| **1** | **Perencanaan** |  |  |
| 1.1 | Penentuan topik | Tim | Sep minggu 1 (Selesai) |
| 1.2 | Penulisan proposal (Bab 1 dan Bab 2) | Darren | Sep minggu 2 sampai Sep minggu 3 (Selesai) |
| 1.3 | Pemilihan dataset (Hugging Face) | Richie | Sep minggu 2 (Selesai) |
| 1.4 | Penyusunan dan penyebaran survei kebutuhan | Theo | Nov minggu 2 sampai Nov minggu 3 (Selesai) |
| 1.5 | Analisis survei dan penetapan kebutuhan | Richie | Nov minggu 4 (Selesai) |
| **2** | **Inkremen 1 (model klasifikasi)** |  |  |
| 2.1 | Pembersihan data dan anonimisasi | Darren | Nov minggu 4 sampai Nov minggu 5 (Selesai) |
| 2.2 | Pelatihan dan evaluasi empat algoritma | Richie | Nov minggu 4 sampai Nov minggu 5 (Selesai) |
| 2.3 | Penyaringan teks template dan pelatihan ulang | Darren | Des minggu 2 (Selesai) |
| 2.4 | Penentuan ambang keputusan dan analisis kesalahan | Darren | Des minggu 2 (Selesai) |
| 2.5 | Tinjauan Inkremen 1 (wawancara Bapak Jeffrey) | Darren | Des minggu 3 (Selesai) |
| 2.6 | Eksplorasi model lanjutan (TF-IDF karakter dan SBERT) | Darren | Des minggu 3 sampai Des minggu 4 (Berjalan, sisanya rencana) |
| **3** | **Inkremen 2 (penjelasan dan umpan balik)** |  |  |
| 3.1 | Segmentasi CV dan pemeriksaan aturan | Farrel | Des minggu 1 (Selesai) |
| 3.2 | Modul SHAP dan standar industri | Cheryl | Des minggu 1 sampai Des minggu 2 (Selesai) |
| 3.3 | Penyusun umpan balik dengan LLM | Farrel | Des minggu 1 sampai Des minggu 2 (Selesai) |
| 3.4 | Uji keterlacakan pada 40 CV uji | Farrel | Des minggu 2 (Selesai) |
| 3.5 | Penilaian kebenaran umpan balik (Cohen's kappa) | Farrel | Des minggu 3 (Rencana) |
| 3.6 | Tinjauan internal Inkremen 2 | Farrel | Des minggu 3 (Rencana) |
| **4** | **Inkremen 3 (dashboard dan pengujian)** |  |  |
| 4.1 | Pembaca berkas PDF dan DOCX | Theo | Des minggu 1 (Selesai) |
| 4.2 | Dashboard Streamlit dan laporan PDF | Cheryl | Des minggu 1 sampai Des minggu 2 (Selesai) |
| 4.3 | Deploy ke Streamlit Community Cloud | Cheryl | Des minggu 2 (Selesai) |
| 4.4 | Unit test dan skenario black-box testing | Darren | Des minggu 1 (Selesai) |
| 4.5 | Black-box testing | Darren | Des minggu 2 (Selesai) |
| 4.6 | User acceptance testing dengan SUS | Theo | Des minggu 3 sampai Des minggu 4 (Rencana) |
| **5** | **Dokumentasi dan pengumpulan** |  |  |
| 5.1 | Pengelolaan repositori dan pull request | Richie | Nov minggu 5 sampai Jan minggu 1 (Berjalan, sisanya rencana) |
| 5.2 | Penulisan Bab 3 dan Bab 4 | Richie | Nov minggu 3 sampai Des minggu 4 (Berjalan, sisanya rencana) |
| 5.3 | Penulisan Bab 5 dan finalisasi laporan | Richie | Jan minggu 1 sampai Jan minggu 2 (Rencana) |
| 5.4 | Slide presentasi (PPT) | Richie | Des minggu 4 sampai Jan minggu 1 (Rencana) |
| 5.5 | Poster | Theo | Des minggu 4 sampai Jan minggu 1 (Rencana) |
| 5.6 | Video demo | Theo | Des minggu 4 sampai Jan minggu 1 (Rencana) |
| 5.7 | Pengumpulan AoL (14 Januari 2027) | Richie | Jan minggu 2 (Rencana) |

Tugas 3.5, 3.6, dan 4.6 sudah dikerjakan pada 12-19 Desember 2026, hasilnya ada di `docs/increment-2-review.md` dan
`docs/uat-results.md`. Uji keterlacakan (3.4) dipegang Farrel dan poster (5.5) dipegang Theo sesuai pembagian peran
terakhir tim.

## Analisis risiko

Setiap risiko dinilai dari kemungkinan (K) dan dampak (D) dengan skala 1-5. Skor adalah hasil kali K dan D, bernilai
1-25, lalu dikelompokkan menjadi empat tingkat.

| Nilai | Kemungkinan (K) | Dampak (D) |
|---|---|---|
| 1 | Sangat jarang, hampir tidak mungkin terjadi selama proyek | Sangat kecil, tidak memengaruhi hasil maupun jadwal |
| 2 | Jarang, terjadi hanya pada kondisi tertentu | Kecil, dapat diatasi dalam beberapa jam tanpa mengubah jadwal |
| 3 | Mungkin terjadi | Sedang, menunda satu tugas atau menurunkan kualitas satu fitur |
| 4 | Sering, kemungkinan besar terjadi | Besar, menunda satu inkremen atau membuat evaluasi harus diulang |
| 5 | Hampir pasti terjadi | Sangat besar, fitur utama tidak dapat dipakai, data pribadi bocor, atau tenggat terlewati |

Tingkat risiko:

- Rendah, skor 1-4
- Sedang, skor 5-9
- Tinggi, skor 10-14
- Sangat tinggi, skor 15-25

### Daftar risiko dan mitigasi

Diurutkan dari skor tertinggi. Mitigasi yang sudah dijalankan ditulis bersama kejadian yang memicunya.

| ID | Risiko | Kategori | K | D | Skor | Mitigasi | PIC |
|---|---|---|---|---|---|---|---|
| R1 | Dataset sintetis tidak mewakili CV dan keputusan rekrutmen nyata sehingga hasil model sulit digeneralisasi | Data | 4 | 4 | 16 (sangat tinggi) | - Keterbatasan dinyatakan di laporan, dan hasil ditampilkan sebagai peluang, bukan keputusan<br>- Kata dan frasa hasil SHAP ditinjau manual sebelum dijadikan saran<br>- Validasi dengan CV nyata diusulkan sebagai penelitian lanjutan<br>- Diterima sebagai keterbatasan penelitian | Darren |
| R2 | Data pribadi dalam CV (nama dan kontak) bocor atau terkirim ke layanan pihak ketiga | Keamanan dan privasi | 3 | 5 | 15 (sangat tinggi) | - CV hanya diproses selama sesi dan tidak disimpan<br>- Nama dan data kontak dianonimkan dengan regex dan spaCy NER sebelum teks dikirim ke LLM<br>- Aplikasi memberi tahu pengguna bahwa saran ditulis oleh Gemini<br>- Nama penguji diganti P1-P5 pada repositori publik | Richie |
| R3 | Label keputusan mengandung noise karena alasan keputusan terlalu singkat atau berupa template | Data | 4 | 3 | 12 (tinggi) | - Baris beralasan template dihapus sebelum pelatihan<br>- Kesalahan model dianalisis per posisi<br>- Terjadi pada CV beralasan pendek (akurasi 50,5%) dan dicatat sebagai keterbatasan | Darren |
| R4 | LLM menulis saran yang tidak sesuai isi CV (halusinasi) | Teknis | 3 | 4 | 12 (tinggi) | - LLM hanya menulis ulang temuan dan wajib menyertakan ID temuan<br>- Butir tanpa ID yang valid dibuang melalui uji keterlacakan<br>- Kebenaran saran dinilai oleh dua penilai dengan Cohen's kappa<br>- Bila LLM gagal, temuan ditampilkan langsung | Richie |
| R5 | Layanan LLM gagal atau dibatasi (rate limit dan galat API) | Teknis | 4 | 3 | 12 (tinggi) | - Panggilan dicoba ulang dan CV yang sudah selesai tidak diproses ulang<br>- Kalimat cadangan dari temuan dipakai bila LLM gagal<br>- Hasil uji diperiksa sebelum dinilai<br>- Terjadi pada uji keterlacakan 11 Desember 2026 (40 dari 40 panggilan gagal) sehingga uji diulang | Richie |
| R6 | Model tidak adil terhadap posisi tertentu | Etika | 3 | 4 | 12 (tinggi) | - Keadilan antarposisi dianalisis pada subbab 4.2.6 dan posisi di bawah ambang ditandai<br>- Posisi dengan data terbatas diberi peringatan di dashboard<br>- Keputusan akhir tetap berada pada perekrut | Darren |
| R7 | Jadwal terlambat karena bentrok dengan tugas mata kuliah lain dan ujian | Proyek | 4 | 3 | 12 (tinggi) | - Bagian yang tidak saling bergantung dikerjakan paralel<br>- Setiap tugas memiliki PIC dan kemajuannya dipantau melalui pull request<br>- Pekerjaan utama ditargetkan selesai Desember agar tersisa waktu sebelum 14 Januari 2027 | Theo |
| R8 | API key Gemini bocor melalui repositori publik atau grup percakapan | Keamanan | 2 | 5 | 10 (tinggi) | - Key disimpan di Streamlit Secrets dan berkas .streamlit/secrets.toml lokal yang tidak di-commit<br>- Key tidak dibagikan di grup percakapan<br>- Key langsung diganti bila sempat terbuka | Cheryl |
| R9 | Berkas unggahan berukuran besar, berformat salah, atau rusak membuat aplikasi berhenti | Keamanan | 3 | 3 | 9 (sedang) | - Ukuran dibatasi 5 MB dan format diperiksa saat berkas ditambahkan<br>- Hanya satu CV per analisis<br>- PDF yang tidak terbaca diubah menjadi pesan yang jelas<br>- Terjadi saat uji PDF presentasi dan diperbaiki pada 10 Desember 2026 | Richie |
| R10 | Teks CV berisi instruksi tersembunyi untuk LLM (prompt injection) atau kode HTML yang ikut tampil | Keamanan | 2 | 4 | 8 (sedang) | - Keluaran LLM harus berupa JSON yang merujuk ID temuan<br>- Butir tanpa ID temuan dibuang<br>- Penanda huruf tebal di-escape sehingga HTML lain tidak dirender | Richie |
| R11 | Batas sumber daya Streamlit Community Cloud membuat aplikasi lambat atau tidak dapat diakses saat demo | Teknis | 3 | 3 | 9 (sedang) | - PyTorch versi CPU dan requirements khusus aplikasi dipakai agar ringan<br>- Model dimuat sekali lalu di-cache<br>- Aplikasi dibuka ulang sebelum demo, dan video demo disiapkan sebagai cadangan | Cheryl |
| R12 | Model berubah setelah evaluasi sehingga evaluasi harus diulang | Proyek | 3 | 3 | 9 (sedang) | - Setiap uji menyimpan versi prompt dan model<br>- Lembar penilaian yang sudah mulai diisi tidak ditimpa<br>- Penilaian dimulai setelah model final<br>- Terjadi setelah pelatihan ulang 10 Desember 2026 sehingga uji keterlacakan diulang | Richie |
| R13 | Jumlah responden UAT tidak mencukupi | Proyek | 3 | 3 | 9 (sedang) | - Responden direkrut dengan purposive dan snowball sampling sejak awal<br>- Penguji black-box diajak mengisi UAT | Theo |
| R14 | Konflik kode antaranggota atau commit pada branch yang salah | Tim dan VCS | 3 | 2 | 6 (sedang) | - Setiap perubahan melalui branch dan pull request yang ditinjau sebelum merge<br>- Panduan kontribusi ditulis di CONTRIBUTING.md<br>- Skrip commit memeriksa bahwa branch main sudah terbaru<br>- Terjadi pada 10 Desember 2026 dan ditangani | Richie |
| R15 | Versi pustaka berbeda antara lingkungan lokal dan cloud | Teknis | 3 | 2 | 6 (sedang) | - Requirements aplikasi dan pengembangan dipisah dengan versi dipatok<br>- Setiap anggota memakai virtual environment<br>- Terjadi pada konflik mlflow dan pandas dan ditangani | Cheryl |

### Matriks risiko

Baris menunjukkan kemungkinan (K) dan kolom menunjukkan dampak (D).

| K / D | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 5 |  |  |  |  |  |
| 4 |  |  | R3, R5, R7 | R1 |  |
| 3 |  | R14, R15 | R9, R11, R12, R13 | R4, R6 | R2 |
| 2 |  |  |  | R10 | R8 |
| 1 |  |  |  |  |  |

Enam risiko sudah terjadi selama proyek, yaitu R3, R5, R9, R12, R14, dan R15. Seluruhnya ditangani tanpa menggeser
tenggat pengumpulan.
