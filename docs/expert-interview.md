# Hasil Wawancara Pakar Tinjauan Inkremen 1

Wawancara ini adalah tinjauan internal Inkremen 1 (model klasifikasi). Delapan topiknya sama dengan Tabel 3.10 pada
laporan, dan hasilnya sama dengan Tabel 4.15.

| Keterangan | Isi |
|---|---|
| Narasumber | Bapak Jeffrey, dosen dari sisi model |
| Tanggal | Kamis, 17 Desember 2026 |
| Bentuk | Wawancara semi-terstruktur, 8 menit |
| Pewawancara | Darren, didampingi Richie |
| Bahan yang ditinjau | Hasil sebelum teks template dibuang, yaitu macro F1-score LR sekitar 0,66 pada data uji |

Wawancara berlangsung lebih singkat daripada rencana karena tujuh dari delapan topik dinilai sudah sesuai.

## Tanggapan per topik

| No | Topik | Tanggapan narasumber | Tindak lanjut |
|---|---|---|---|
| 1 | Kejelasan rumusan masalah dan empat RQ | Sudah sesuai | Tidak ada perubahan |
| 2 | Kecukupan empat algoritma dan TF-IDF dengan batas waktu analisis 30 detik | Sudah sesuai karena alasan batas waktu dinyatakan dengan jelas | Tidak ada perubahan |
| 3 | Ketepatan macro F1-score sebagai metrik utama | Sudah sesuai | Tidak ada perubahan |
| 4 | Kecukupan satu pembagian data 80/20 dengan satu seed | Cukup karena kasusnya sederhana | Tidak ada perubahan |
| 5 | Penghapusan baris beralasan template sebagai label noise | Wajar karena alasannya dinyatakan dan macro F1-score naik setelah penghapusan | Tidak ada perubahan |
| 6 | Pemilihan LR ketika semua uji McNemar tidak signifikan | Sudah sesuai | Tidak ada perubahan |
| 7 | Kewajaran standar industri dari rata-rata nilai SHAP | Sudah sesuai | Tidak ada perubahan |
| 8 | Kelemahan terbesar dan keputusan lanjut ke Inkremen 2 | - Eksplorasi model masih kurang<br>- Macro F1-score masih rendah dan TF-IDF dengan LR terlalu sederhana<br>- LLM perlu dicoba sebagai pengklasifikasi berdasarkan penelitian terdahulu dengan melihat akurasi dan kecepatannya | - Tim menjelaskan bahwa LLM tidak diuji sebagai pengklasifikasi karena keputusannya tidak dapat dijelaskan per kata dengan SHAP<br>- Eksplorasi representasi E1-E3 pada subbab 4.2.8 |

## Keputusan

Tinjauan Inkremen 1 tidak meminta perubahan pada topik 1-7. Pada topik 8, tim menjelaskan bahwa LLM tidak diuji
sebagai pengklasifikasi dan menambahkan eksplorasi representasi E1-E3 (subbab 4.2.8 laporan), yang kodenya ada di
`explore_models.py` dengan hasil di `results/exploration/`.

## Catatan

Rekaman audio dan foto wawancara disimpan oleh tim dan tidak dimuat di repo publik.
