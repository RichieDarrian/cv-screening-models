# Tinjauan Inkremen 2

Tinjauan internal oleh tim (subbab 3.3.10, Tabel 3.10). Inkremen 2 lanjut ke Inkremen 3 hanya bila ketiga
kriteria terpenuhi.

| Kriteria | Batas | Sumber batas |
|---|---|---|
| Tingkat keterlacakan (Persamaan 2.22) | minimal 90% | ditetapkan tim |
| Cohen's kappa dua penilai (Persamaan 2.25) | minimal 0,61 | kesepakatan substansial (Landis & Koch, 1977) |
| Proporsi butir yang benar sesuai isi CV | minimal 80% | ditetapkan tim |

## Langkah

1. Set kunci API, lalu jalankan pengujian keterlacakan pada 40 CV uji (20 select, 20 reject):

   ```bat
   set OPENAI_API_KEY=sk-...
   py eval_feedback.py
   ```

2. Penilai 1 mengisi `results/feedback_eval/rating_rater1.xlsx` dan penilai 2 mengisi `rating_rater2.xlsx`
   secara terpisah. Jangan saling melihat isi lembar sebelum keduanya selesai.
   - Kolom `benar`: isi `1` bila butir sesuai isi CV, `0` bila tidak. Bandingkan dengan `cv_texts/cv_XX.txt`.
   - Contoh: butir yang menyatakan CV belum mencantumkan suatu keterampilan bernilai 1 hanya bila
     keterampilan tersebut memang tidak ada pada CV.
   - Jangan ubah, hapus, atau mengurutkan ulang baris.

3. Hitung kesepakatan sebelum diskusi:

   ```bat
   py review_feedback.py
   ```

4. Diskusikan butir pada `disagreements.xlsx`, isi kolom `keputusan_bersama` (1/0), lalu:

   ```bat
   py review_feedback.py --resolved
   ```

5. Salin hasil `review_summary.json` ke log iterasi di bawah dan ke subbab 4.2 laporan.

## Log iterasi (Tabel 3.11)

| Inkremen/iterasi | Tanggal | Artefak yang ditinjau | Peninjau dan cara tinjauan | Temuan | Keputusan |
|---|---|---|---|---|---|
| 2.1 | | Umpan balik 40 CV uji | Tim, pemeriksaan terhadap kriteria | FR = , kappa = , benar = % | |

## Bila iterasi diulang

| Kriteria tidak lolos | Kemungkinan penyebab | Tindakan |
|---|---|---|
| Keterlacakan | LLM tidak mencantumkan ID temuan | Perjelas prompt di `cvmodel/llm_feedback.py`, ganti model |
| Kappa | Definisi "benar" dipahami berbeda | Samakan panduan penilaian, nilai ulang dengan butir baru |
| Persen benar | Aturan pemeriksaan keliru (misalnya judul bagian tidak dikenali) | Perbaiki `cvmodel/rules.py` |
