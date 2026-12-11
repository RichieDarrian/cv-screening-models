# Panduan Kontribusi

Panduan ini menjelaskan cara tim bekerja dengan Git dan GitHub: kapan membuat branch, seperti apa commit dan
Pull Request (PR) yang baik, bagaimana melakukan review, dan kapan sebuah PR boleh di-merge. Tujuannya satu:
`main` selalu bisa dijalankan dan setiap perubahan di dalamnya sudah dilihat minimal dua orang.

## Prinsip

- **`main` selalu stabil.** Isinya harus bisa di-install, lolos tes, dan menjalankan aplikasi. Streamlit
  Community Cloud men-deploy langsung dari `main`.
- **Semua perubahan masuk lewat PR.** Tidak ada commit langsung ke `main`, termasuk perubahan kecil.
- **Satu PR untuk satu tujuan.** Perbaikan bug, fitur baru, dan perapian dokumen dipisah supaya mudah
  di-review dan mudah dibatalkan bila bermasalah.
- **Penulis tidak me-review dan me-merge PR-nya sendiri.**

## Branch

- Selalu buat branch dari `main` yang terbaru (`git switch main`, `git pull`, lalu `git switch -c ...`).
- Beri nama `jenis/deskripsi-singkat` dengan huruf kecil dan tanda hubung, misalnya `fix/phone-masking`.

  | Awalan | Untuk |
  |---|---|
  | `feat/` | fitur baru |
  | `fix/` | perbaikan bug |
  | `ui/` | tampilan dashboard |
  | `test/` | pengujian dan hasilnya |
  | `eval/` | evaluasi (keterlacakan, kappa, UAT) |
  | `docs/` | dokumentasi |

- Buat branch berumur pendek. Usahakan PR dibuka dan di-merge dalam satu sampai dua hari. Branch yang lama
  terbuka makin jauh tertinggal dari `main` dan makin sering konflik.
- Bila `main` sudah berubah saat kamu masih bekerja, ambil perubahannya ke branch-mu dengan
  `git pull origin main`, lalu jalankan tes lagi. Jangan `push --force` ke branch yang sedang di-review orang lain.
- Hapus branch setelah di-merge.

## Commit

- Satu commit berisi satu perubahan yang utuh dan tetap bisa dijalankan. Hindari commit "WIP" atau
  "fix lagi"; rapikan dulu sebelum push.
- Pesan commit berbahasa Inggris, diawali kata kerja perintah, dan menjelaskan apa serta alasannya, misalnya
  `Mask phone numbers only when they have at least nine digits`. Hindari pesan seperti `update` atau `fix bug`.
- Jangan commit:
  - kunci API atau `.streamlit/secrets.toml`
  - file zip, hasil sementara, atau folder `cache/`
  - data pribadi asli (CV orang sungguhan)
- Pakai email akun GitHub di `git config user.email` supaya commit tercatat di profil masing-masing.

## Pull Request

- **Periksa sendiri dulu.** Sebelum meminta review, buka tab **Files changed** dan baca ulang perubahanmu.
  Pastikan `py -m pytest -q` lolos bila PR mengubah kode.
- **Kecil lebih baik.** PR yang bisa dibaca dalam 15 menit akan di-review dengan teliti. PR yang sangat besar
  cenderung di-approve tanpa dibaca.
- **Judul** mengikuti gaya pesan commit. **Deskripsi** menjawab empat hal:
  1. Apa yang berubah.
  2. Kenapa perlu berubah.
  3. Cara reviewer mengeceknya (perintah, CV contoh, atau tangkapan layar untuk perubahan tampilan).
  4. Dampaknya ke laporan, misalnya angka atau tabel yang ikut berubah.
- Gunakan **Draft PR** untuk pekerjaan yang belum selesai tetapi ingin diperlihatkan lebih awal.
- Pilih reviewer yang paling paham bagian yang diubah.

## Review

Review bertujuan menemukan masalah sebelum masuk `main`, bukan sekadar memberi tanda setuju.

- **Tanggapi dalam 24 jam.** Bila belum sempat, beri tahu penulis.
- **Yang diperiksa:**
  - perubahannya benar dan sesuai deskripsi PR
  - tes lolos, dan perubahan perilaku sudah dicoba sendiri (jalankan aplikasi atau skripnya)
  - angka hasil sama dengan yang dilaporkan
  - tidak ada kunci API, data pribadi, atau file yang tidak perlu
  - nama dan komentar mudah dipahami anggota lain
- **Tulis komentar yang jelas dan sopan.** Kritik kodenya, bukan orangnya. Bedakan komentar yang wajib
  diperbaiki dengan saran opsional; awali saran opsional dengan `nit:`.
- **Pilih keputusan yang tepat:** *Approve* bila siap di-merge, *Request changes* bila ada yang wajib
  diperbaiki, dan *Comment* bila hanya bertanya.
- **Penulis menjawab setiap komentar.** Perbaiki dengan commit baru di branch yang sama (PR ikut terbarui),
  lalu balas komentarnya. Reviewer yang menandai komentar sebagai *resolved*.

## Merge

- Merge hanya bila:
  - sudah ada minimal satu *Approve* dari anggota lain
  - tidak ada *Request changes* yang belum selesai
  - tes lolos dan tidak ada konflik
- Reviewer yang memberi *Approve* menekan **Merge pull request**.
- Gunakan **Create a merge commit** supaya riwayat commit setiap anggota tetap terlihat. Hapus branch setelahnya.
- Setelah merge, semua anggota menjalankan `git switch main` dan `git pull` sebelum memulai tugas berikutnya.

## Konflik

- Selesaikan konflik di branch-mu sendiri, bukan di `main`.
- Ambil `main` terbaru dengan `git pull origin main`, pilih isi yang benar di setiap bagian yang ditandai
  `<<<<<<<` sampai `>>>>>>>`, hapus tandanya, jalankan tes, lalu commit dan push.
- Bila konflik menyentuh bagian milik anggota lain, tanyakan kepadanya sebelum memilih.

## Langkah per tugas

1. **Ambil `main` terbaru.**
   ```bat
   git switch main
   git pull
   ```

2. **Buat branch untuk tugasmu.**
   ```bat
   git switch -c fix/phone-masking
   ```

3. **Kerjakan, lalu commit sedikit demi sedikit.**
   ```bat
   git status
   git add path/ke/file
   git commit -m "Mask phone numbers only when they have at least nine digits"
   ```

4. **Jalankan tes bila mengubah kode.**
   ```bat
   py -m pytest -q
   ```

5. **Push branch-mu.**
   ```bat
   git push -u origin fix/phone-masking
   ```

6. **Buka Pull Request.** Buka repo di GitHub, klik **Compare & pull request**, isi judul dan deskripsi sesuai
   bagian Pull Request di atas, lalu pilih reviewer. Bila GitHub CLI sudah terpasang dan login:
   ```bat
   gh pr create --base main --title "Mask phone numbers only when they have at least nine digits" --reviewer username-reviewer
   ```

7. **Perbaiki bila diminta reviewer.** Commit lagi di branch yang sama lalu push; PR ikut terbarui.
   ```bat
   git add path/ke/file
   git commit -m "Keep year ranges such as 2015-2019 unmasked"
   git push
   ```

8. **Setelah di-merge**, bersihkan branch di laptop.
   ```bat
   git switch main
   git pull
   git branch -d fix/phone-masking
   ```

9. **Bila ada konflik** dengan `main`:
   ```bat
   git switch fix/phone-masking
   git pull origin main
   rem perbaiki file yang ditandai konflik, lalu:
   git add file-yang-diperbaiki
   git commit -m "Resolve merge conflict with main"
   git push
   ```

## Persiapan lingkungan

```bat
git clone https://github.com/RichieDarrian/cv-screening-models.git
cd cv-screening-models
py -m pip install -r requirements-dev.txt
py -c "import nltk; nltk.download('stopwords')"
```

Kunci LLM disimpan di `.streamlit/secrets.toml`. Salin dari `.streamlit/secrets.toml.example` dan jangan
di-commit.
