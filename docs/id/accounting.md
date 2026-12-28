# Mode accounting

Di mode accounting Anda menentukan pangsa setiap teknologi, dan Divo menghitung akibatnya. Tidak ada yang dioptimalkan. Rumus energi, emisi, dan biayanya sama dengan [rumus inti](model.md); yang berbeda cara mendapatkan aktivitasnya. Cara hitung di halaman ini **rumus Divo**.

## Dari pangsa ke aktivitas

Kebutuhan bersih aliran $k$ adalah permintaan, ditambah yang dipakai proses lain, dikurangi hasil samping. Teknologi $l$ dengan pangsa $\theta_l$ memproduksi:

$$Y_{l,k} = \theta_{l} \left( D_{k} + \sum_{m} e_{m,k} \, X_{m} - B_{k} \right)$$

*Rumus Divo. Kode: `run._solve_chain`*

$B_k$ adalah hasil samping, yaitu $k$ yang keluar dari teknologi yang produk utamanya bukan $k$. Karena $X$ muncul di kedua sisi, semua aliran diselesaikan sekaligus sebagai sistem persamaan linear:

$$(\mathbf{I} - \mathbf{A}) \, \mathbf{x} = \mathbf{d}$$

Dengan begitu rantai yang berputar, seperti listrik panas buang yang dipakai lagi oleh kiln, terhitung tepat dalam satu langkah. Bila hasil samping sudah melebihi kebutuhan, sisanya dicatat sebagai kelebihan dan tidak ada yang diproduksi khusus untuk aliran itu.

## Aturan pangsa

- Pangsa setiap aliran harus berjumlah 100%.
- Satu isian boleh berupa **sisanya**, yang mengisi kekurangannya.
- Pembelian juga dianggap pemasok dan boleh diberi pangsa.
- Aliran yang hanya punya satu pemasok tidak perlu diisi.

Campuran bahan bakar memakai aturan yang sama.

## Membagi ke setiap angkatan

Produksi satu teknologi dibagi ke setiap angkatannya sebanding kapasitas yang tersedia:

$$X_{s} = Y_{l} \cdot \frac{S_{s} \, \Lambda_{s}}{\sum_{s' \in l} S_{s'} \, \Lambda_{s'}}$$

*Rumus Divo. Kode: `run._allocate`*

Bagian yang melebihi kapasitas satu angkatan pindah ke angkatan lain yang masih punya ruang. Bila rencana itu disalin dari hasil optimasi, porsi setiap angkatan ikut disalin, sehingga hasilnya tetap sama.

## Bila kapasitasnya kurang

1. Kapasitas yang Anda rencanakan dibangun lebih dulu.
2. Kekurangannya dibangun otomatis bila teknologinya boleh dibangun dan sudah tersedia.
3. Bila tidak boleh, Divo tetap menghitung dan menampilkan peringatan berisi tahun dan besar kekurangannya.

## Batas di mode accounting

Batas emisi, pasokan, dan lainnya tidak mengubah hasil. Divo memeriksanya dan menyebut batas mana yang terlanggar, di tahun berapa, dan sebesar apa. Baris batasnya sama persis dengan yang dipakai mode optimasi.

## Menyalin hasil optimasi

**Skenario**, **Salin hasil menjadi accounting…** mengubah keputusan solver menjadi pangsa dan rencana yang bisa diubah. Cara ini cocok untuk memulai dari jalur termurah, lalu menyesuaikannya dengan rencana perusahaan. Pangsa campuran per angkatan yang disalin hanya dipakai selama Anda belum mengubah campurannya.
