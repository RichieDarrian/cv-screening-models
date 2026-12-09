# Alur Kerja Tim

Panduan Git untuk Kelompok 9. Setiap tugas dikerjakan di branch sendiri, lalu digabung ke `main` lewat
Pull Request (PR) yang di-review anggota lain. Jangan commit langsung ke `main`.

## Persiapan (sekali saja)

```bat
git config --global user.name "Nama Lengkap"
git config --global user.email "email-akun-github@contoh.com"
git clone https://github.com/RichieDarrian/cv-screening-models.git
cd cv-screening-models
py -m pip install -r requirements-dev.txt
py -c "import nltk; nltk.download('stopwords')"
```

Pakai email akun GitHub supaya commit tercatat di profil masing-masing.

## Alur per tugas

1. **Ambil versi terbaru `main`.**
   ```bat
   git switch main
   git pull
   ```

2. **Buat branch untuk tugasmu.** Nama branch: `jenis/deskripsi-singkat`.
   ```bat
   git switch -c test/blackbox-results
   ```

   | Awalan | Untuk |
   |---|---|
   | `feat/` | fitur baru |
   | `fix/` | perbaikan bug |
   | `test/` | pengujian dan hasilnya |
   | `docs/` | dokumentasi dan laporan |
   | `eval/` | hasil evaluasi (keterlacakan, kappa, UAT) |

3. **Kerjakan, lalu commit sedikit demi sedikit.** Satu commit untuk satu perubahan yang utuh.
   ```bat
   git status
   git add path/ke/file
   git commit -m "Add black-box test results from five testers"
   ```
   Pesan commit berbahasa Inggris dan diawali kata kerja: Add, Fix, Update, Remove.

4. **Push branch-mu.**
   ```bat
   git push -u origin test/blackbox-results
   ```

5. **Buka Pull Request di GitHub.** Buka repo, klik **Compare & pull request**, isi:
   - judul singkat, sama gaya dengan pesan commit
   - deskripsi: apa yang berubah dan cara mengeceknya
   - **Reviewers**: pilih satu anggota lain

6. **Review oleh anggota lain.** Reviewer membuka tab **Files changed**, memberi komentar bila perlu, lalu
   **Approve**. Bila diminta perbaikan, commit lagi di branch yang sama lalu `git push`; PR ikut terbarui.

7. **Merge.** Setelah di-approve, klik **Merge pull request**, lalu **Delete branch**. Di laptop:
   ```bat
   git switch main
   git pull
   git branch -d test/blackbox-results
   ```

## Bila terjadi konflik

GitHub menampilkan "This branch has conflicts" bila `main` sudah berubah di bagian yang sama.

```bat
git switch test/blackbox-results
git pull origin main
```

Buka file yang ditandai konflik, cari bagian berikut, pilih isi yang benar, lalu hapus tanda-tandanya:

```text
<<<<<<< HEAD
isi dari branch-mu
=======
isi dari main
>>>>>>> origin/main
```

```bat
git add file-yang-diperbaiki
git commit -m "Resolve merge conflict with main"
git push
```

## Aturan

- Jangan commit langsung ke `main`, dan jangan merge PR sendiri tanpa review.
- Jangan commit file zip, kunci API, atau `.streamlit/secrets.toml`.
- Jalankan `py -m pytest -q` sebelum membuka PR yang mengubah kode.
- Satu PR untuk satu tugas, supaya mudah di-review.
- Catat tugas dan penanggung jawabnya di papan proyek, lalu tautkan PR ke kartu tugasnya.

## Tugas yang tersisa

| Tugas | Branch | Penanggung jawab |
|---|---|---|
| Penilaian kebenaran umpan balik, penilai 1 | `eval/rating-rater1` | |
| Penilaian kebenaran umpan balik, penilai 2 | `eval/rating-rater2` | |
| Kappa dan keputusan tinjauan Inkremen 2 (`review_feedback.py`) | `eval/increment2-review` | |
| Catatan tinjauan Inkremen 1 setelah wawancara | `docs/increment1-review` | |
| Hasil black-box testing (`docs/blackbox-testing.md`) | `test/blackbox-results` | |
| Skor UAT dan grafik (`uat/score_uat.py`) | `eval/uat-results` | |
| Deploy ke Streamlit Community Cloud | `feat/deploy-streamlit` | |
