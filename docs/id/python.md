# Python dan perintah terminal

Semua yang dilakukan layar bisa dijalankan tanpa layar.

## Perintah

Di folder tempat Divo terpasang, ganti `divo` dengan `.\divo-cli.cmd`.

| Perintah | Guna |
|---|---|
| `divo` | Membuka aplikasi; `divo buka proyek.divo` langsung membuka proyek |
| `divo baru data.xlsx` | Template kosong; `--contoh`, `--contoh-baja`, atau `--contoh-pasokan` untuk contoh |
| `divo hitung data.xlsx` | Memeriksa dan menghitung semua skenario; `--buka` membuka hasilnya |
| `divo impor data.csv proyek.divo` | Melihat nilai lama dan baru; `--terapkan` untuk menulisnya |
| `divo ekspor proyek.divo data.xlsx` | Menulis proyek ke Excel atau CSV; `--titik-koma` untuk Excel Indonesia, `--timpa` untuk mengganti |
| `divo salin proyek.divo "Skenario" "Nama baru"` | Menyalin hasil optimasi menjadi rencana accounting |
| `divo laporan proyek.divo` | Laporan PDF dan Word dari hasil yang tersimpan |
| `divo ulang proyek.divo` | Menghitung ulang semua hasil dan membandingkannya |
| `divo gandakan a.divo b.divo` | Menggandakan proyek |

Untuk pesan berbahasa Inggris, tulis `--bahasa en` sebelum nama perintahnya: `divo --bahasa en hitung data.xlsx`. Nama perintahnya tetap Indonesia.

## Bekerja dengan proyek

```python
import divo

proyek = divo.cement_book()          # atau divo.open_project("pabrik.divo")
proyek.add_scenario("Batu bara mahal", "Acuan")
proyek.set(("Aliran", "Batu bara", "harga"), {2030: 6, 2050: 9}, "USD/GJ",
           scenario="Batu bara mahal")

hasil = proyek.run("Batu bara mahal")
print(hasil.series("emisi_total", "scope1"))
print(proyek.diff("Acuan", "Batu bara mahal"))

divo.save_project(proyek, "pabrik.divo")
```

Alamat setiap data adalah (jenis, nama, variabel, rincian). Daftarnya di [Variabel](variables.md).

## Tabel hasil

`hasil.tables` berisi daftar baris untuk setiap tabel, dan `hasil.series(tabel, kolom, **saringan)` menjumlahkan satu kolom per tahun.

| Tabel | Isi |
|---|---|
| `aktivitas` | Kapasitas dan produksi setiap angkatan |
| `aliran_teknologi` | Pemakaian dan hasil setiap teknologi |
| `emisi` | CO2 proses, pembakaran, biogenik, ditangkap, dan bersih |
| `emisi_total` | Scope 1, Scope 2 lokasi dan pasar |
| `neraca` | Produksi, pembelian, pemakaian, dan permintaan setiap aliran |
| `pembelian` | Jumlah, belanja, daya, dan emisi setiap pemasok |
| `pembangunan`, `pensiun`, `perpanjangan` | Perubahan kapasitas |
| `biaya` | Setiap suku biaya |

`hasil.violations` berisi batas yang terlanggar, dan `hasil.conflicts` kumpulan batas yang bertentangan.

## Memakai mesin hitungnya langsung

Untuk percobaan kecil, model bisa disusun tanpa berkas proyek:

```python
from divo import Flow, Project, Technology, optimize

p = Project("Coba", 2025, 2030,
    flows=[Flow("Uap", "GJ", "produk", demand=1000.0),
           Flow("Gas", "GJ", "energi", price=8.0, ef_fossil=0.0561),
           Flow("Listrik", "GJ", "energi", price=20.0)],
    techs=[Technology("Ketel gas", "Uap", "Uap", {"Uap": 1.0}, {"Gas": 1 / 0.9}, existing={2010: 1000.0}, life=30),
           Technology("Ketel listrik", "Uap", "Uap", {"Uap": 1.0}, {"Listrik": 1 / 0.99}, invest=10.0, life=20)],
    carbon_price={2025: 0.0, 2030: 300.0})

r = optimize(p)
print(r.series("emisi_total", "scope1"))
```

## Numpy

Bila `divo` diimpor sebelum numpy, numpy di proses itu memakai satu utas supaya hemat memori. Untuk mengubahnya, isi `OPENBLAS_NUM_THREADS` sebelum mengimpor.
