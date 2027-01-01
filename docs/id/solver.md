# Penyelesaian

Halaman ini menjelaskan bagaimana persoalan di [Rumus inti](model.md) diselesaikan, dan apa yang terjadi bila tidak ada jawabannya.

## Mesin hitung

Setiap tahun adalah satu persoalan program linear (LP), diselesaikan dengan [HiGHS](sources.md#mesin-hitung). Tidak ada keputusan bilangan bulat: Divo boleh memilih 37% kiln baru. Untuk satu pabrik dengan beberapa alat besar, bacalah hasilnya sebagai arah, lalu bulatkan sendiri di mode accounting.

| Pengaturan | Nilai |
|---|---|
| Toleransi kelayakan primal dan dual | $10^{-9}$ |
| Utas | 1, supaya hasilnya bisa diulang |
| Cadangan bila gagal | tanpa presolve, lalu tanpa penskalaan, lalu titik interior |

## Penskalaan

Solver mengabaikan koefisien yang sangat kecil, sehingga hasil bisa bergantung pada satuan yang dipilih. Untuk mencegahnya, setiap keputusan, batas, dan biaya dibagi dulu dengan ukuran wajarnya. Ukuran itu diperkirakan dari permintaan dan rantai proses, lalu dibulatkan ke pangkat dua supaya tidak ada angka yang berubah karena pembagian. Bila perkiraannya ternyata jauh dari jumlah yang terpakai, persoalannya dihitung lagi.

*Cara Divo. Persamaannya tidak berubah. Kode: `YearModel.refit`, `yearly.solve`*

Contoh semen dan baja dihitung ulang dalam beberapa susunan satuan, dan hasilnya harus sama.

## Bila dua pilihan sama murahnya

Tanpa aturan tambahan, solver boleh memilih yang mana saja, dan hasil tahun berikutnya ikut berubah. Divo menambahkan selisih yang sangat kecil pada perhitungan, tetapi tidak pada biaya yang dilaporkan:

- retrofit mendahulukan pabrik termuda;
- pensiun dini mendahulukan yang sisa umurnya paling pendek.

## Bila target mustahil

Permintaan harus dipenuhi, dan batas harus ditaati. Kadang keduanya tidak bisa sekaligus. Divo tidak berhenti dengan pesan galat, tetapi melakukan dua hal.

**1. Mencari pelanggaran terkecil.** Setiap batas yang boleh dilonggarkan diberi variabel pelanggaran $\delta_i$ dan bobot:

$$\min \sum_{i} w_i \, \delta_i$$

*Rumus Divo, dengan teknik pelonggaran batas yang umum di program linear. Kode: `yearly.solve`*

| Yang dilonggarkan | Bobot $w_i$ |
|---|---|
| Batas emisi | 1 |
| Batas lain | 10 |
| Rencana yang Anda tetapkan | 100 |
| Permintaan | 1.000 |

Batas emisi paling dulu dikorbankan, dan permintaan paling akhir. Setelah pelanggaran terkecil ditemukan, biayanya diminimalkan tanpa menambah pelanggaran.

**2. Mencari penyebabnya.** Batas dilepas satu per satu. Yang tidak berpengaruh dibuang, sampai tersisa kumpulan kecil yang saling bertentangan: bila salah satunya dilepas, persoalannya punya jawaban. Kumpulan itulah yang ditampilkan di tab **Perhitungan**.

*Teknik penyaring penghapusan (deletion filter) yang umum di program linear. Kode: `yearly.conflict`*

Contoh semen memuat skenario **Target terlalu ketat** untuk memperlihatkan hal ini.

## Harga bayangan

Solver juga memberi harga setiap batas: berapa biaya berkurang bila batas itu dilonggarkan satu satuan. Divo memakainya untuk dua hal: menilai produk antara di [biaya per satuan produk](analysis.md#biaya-per-satuan-produk), dan menampilkan batas mana yang paling mahal.

## Keterbatasan

- Pada tahun demi tahun, keputusan diambil tanpa melihat tahun berikutnya. Seluruh periode menganggap semua harga dan batas masa depan sudah pasti.
- Keputusan bilangan bulat hanya dipakai untuk batas laju pembangunan berdasar minimum pada seluruh periode.
- Semua hubungan linear. Skala ekonomi (alat besar lebih murah per ton) tidak dihitung.
- Ketidakpastian tidak ikut dalam optimasi. Pakai uji sensitivitas, simulasi Monte Carlo, atau beberapa skenario.
