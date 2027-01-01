<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="src/divo/app/web/logo-terang.svg">
    <img src="src/divo/app/web/logo.svg" alt="Divo" width="220">
  </picture>
</p>
<p align="center"><b>Industrial Decarbonization Modeling Platform</b></p>
<p align="center">
  <a href="https://kyman-code.github.io/divo/">Situs</a> ·
  <a href="https://github.com/kyman-code/divo/releases/latest">Unduh untuk Windows</a> ·
  <a href="https://kyman-code.github.io/divo/demo/?bahasa=id">Coba di browser</a> ·
  <a href="docs/id/intro.md">Dokumentasi</a> ·
  <a href="README.md">English</a>
</p>

Divo adalah aplikasi desktop gratis untuk menghitung bagaimana sebuah industri menurunkan emisi gas rumah kacanya, dan berapa biayanya. Divo mencari jalur teknologi termurah tahun demi tahun, atau menunjukkan akibat dari rencana yang Anda tentukan sendiri.

![Halaman awal Divo: pabrik semen kecil dan jalur emisinya sampai 2050](situs/gambar/awal-id.webp)

## Yang bisa dikerjakan

- **Memodelkan pabrik atau sektor**: produk, alat, energi, bahan, dan umur setiap aset.
- **Optimasi atau accounting**: solver mencari kombinasi termurah, atau Anda mengisi pangsanya sendiri. Rumus keduanya sama.
- **Memuat banyak pabrik dalam satu proyek**: hasil per pabrik dan total, dengan batas emisi per pabrik atau gabungan.
- **Merencanakan tahun demi tahun atau seluruh periode**: dipilih per skenario, dengan anggaran karbon untuk beberapa tahun.
- **Melihat mengapa emisi turun**: selisih dua skenario atau dua tahun dipecah menjadi enam penyebab (LMDI, tanpa sisa), dan grafik wedge per proses.
- **Menguji hasilnya**: kurva abatement berurutan, penggeser yang menghitung ulang, serta Monte Carlo dengan P10, P50, dan P90.
- **Menyajikannya**: PDF, Word, dan PowerPoint dengan grafik yang bisa diedit, beserta catatan pada tahun penting.
- **Merencanakan pasokan dan permintaan bersama**: PLN, PLTS atap, PPA, REC, dan kogenerasi di samping teknologi pabrik, dengan Scope 2 berbasis lokasi dan berbasis pasar.
- **Menerapkan teknologi rendah karbon** dari daftar bawaan berisi 186 teknologi untuk semen, baja, pulp dan kertas, amonia dan pupuk, tekstil, makanan dan minuman, serta utilitas umum. Setiap angkanya menyebut sumber dan halamannya.
- **Menghitung lebih dari CO2**: CH4, N2O, HFC, PFC, dan SF6 dalam CO2e, dengan faktor bahan bakar Indonesia (ESDM) dan campuran biodiesel.
- **Menguji yang paling menentukan**: sensitivitas tornado dan dua arah atas harga, investasi, pemakaian energi, produksi, harga karbon, kurs, dan tingkat diskonto.
- **Menghitung pendanaannya**: kredit, leasing, ESCO, PPA, dan hibah; arus kas, NPV, IRR, dan kemampuan bayar utang setiap pihak, risiko beserta penanggungnya, dan ekspor Excel berumus.
- **Menggambar pabriknya**: diagram proses dengan 61 alat serta neraca massa dan energi otomatis.
- **Menjelaskan hasilnya**: grafik, neraca, Sankey, kurva abatement, biaya-manfaat, dan alasan setiap teknologi dipilih.
- **Memakai bahasa Indonesia atau Inggris**, bisa diganti kapan saja.

## Mulai memakai

| Cara | Yang dibutuhkan |
|---|---|
| [Installer](https://github.com/kyman-code/divo/releases/download/v2.0.0/Divo-2.0.0-pasang.exe) | Windows 10 atau 11, 64-bit. Tanpa Python, hak administrator, atau internet |
| [Versi tanpa pemasangan](https://github.com/kyman-code/divo/releases/download/v2.0.0/Divo-2.0.0-tanpa-pasang.zip) | Sama, untuk komputer yang tidak boleh dipasangi program |
| [Demo di browser](https://kyman-code.github.io/divo/demo/?bahasa=id) | Browser. Demo berjalan di komputer Anda sendiri; isian Anda tidak dikirim ke mana pun |
| Dari kode sumber | Python 3.11 ke atas: `python -m pip install -e ".[test,excel]"`, lalu `divo` |

Installer belum bertanda tangan digital, jadi Windows menampilkan peringatan "penerbit tidak dikenal". [Cara memeriksa berkasnya dulu](docs/id/install.md#peringatan-penerbit-tidak-dikenal).

Baru pertama kali? [Tutorialnya](docs/id/tutorial.md) sekitar satu setengah jam, dari membuka contoh sampai membuat model sendiri.

## Asal rumusnya

Rumus intinya mengikuti manual pemodelan yang sudah terbit, dan setiap rumusnya menyebut nomor persamaan sumbernya. Rumus yang dibuat Divo sendiri diberi tanda. Persoalannya diselesaikan dengan [HiGHS](https://highs.dev). Seluruh kode Divo ditulis sendiri; daftar pustakanya ada di [Sumber](docs/id/sources.md).

Tampilannya terinspirasi dari antarmuka LEAP. Divo proyek mandiri, tidak berafiliasi dengan pembuatnya.

| Baca | Tentang |
|---|---|
| [Rumus inti](docs/id/model.md) | Energi, emisi, kapasitas, stok, biaya, dan fungsi tujuan, beserta nomor persamaannya |
| [Umur aset dan biaya](docs/id/assets.md), [Pasokan energi](docs/id/supply.md) | Yang ditambahkan Divo di luar manual |
| [Penyelesaian](docs/id/solver.md) | Penskalaan, pilihan yang sama murah, dan bila target mustahil |
| [Pengujian](docs/id/testing.md) | Cara hasilnya dibandingkan dengan program yang ditulis terpisah |
| [Sumber](docs/id/sources.md) | Daftar pustaka lengkap, dan cara mengutip Divo |

## Memakai dari Python

```python
import divo

proyek = divo.cement_book()                        # atau divo.open_project("pabrik.divo")
hasil = proyek.run("Harga karbon")
print(hasil.series("emisi_total", "scope1"))       # CO2 Scope 1 bersih per tahun
```

Selengkapnya di [Python dan perintah terminal](docs/id/python.md).

## Batasan v2.0

- Pabrik-pabrik memakai satu daftar skenario yang sama, dan tidak ada aliran bahan di antaranya.
- Optimasi tahun demi tahun tidak melihat tahun berikutnya; seluruh periode menganggap semua harga dan batas masa depan sudah pasti.
- Energi dihitung per tahun: belum ada listrik per jam dan baterai.
- Satu wilayah. Keputusan bilangan bulat hanya dipakai untuk batas laju pembangunan berdasar minimum pada seluruh periode.
- Tidak ada bunga atau tarif pasar bawaan, dan angka keuangannya bukan nasihat investasi.
- Harga teknologi berasal dari Amerika Serikat dan Eropa, sebagian dari tahun 2008 dan 2009. Isi faktor lokasi sebelum memakainya untuk keputusan.
- Angka di contoh bawaan adalah ilustrasi.
- Hanya diuji di Windows.

## Isi repositori

| Folder | Isi |
|---|---|
| `src/divo` | Mesin hitung: `model.py`, `physics.py`, `yearly.py`, `run.py`; data dan skenario: `book.py`, `schema.py`, `expression.py`; analisis: `analysis.py` |
| `src/divo/app` | Server lokal dan layar, dengan HTML, CSS, dan JavaScript biasa |
| `src/divo/data` | Paket teknologi rendah karbon dan alat, beserta sumbernya |
| `tests` | Uji otomatis, termasuk program pembanding yang terpisah |
| `docs` | Dokumentasi [Indonesia](docs/id/intro.md) dan [Inggris](docs/en/intro.md) |
| `situs` | Situs web |
| `tools` | Pembuat situs, demo, dan rilis Windows |

Pertanyaan, laporan kesalahan, dan sumbangan kode diterima dalam kedua bahasa; lihat [CONTRIBUTING.md](CONTRIBUTING.md).

## Pembuat

Vicky Firmansyah ([@kyman-code](https://github.com/kyman-code)). Dibantu AI: Claude Code.

## Lisensi

[Apache 2.0](LICENSE). Ketentuan data dan perangkat lunak pihak ketiga ada di [NOTICE](NOTICE).
