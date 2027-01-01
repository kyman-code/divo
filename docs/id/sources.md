# Sumber

Daftar ini memuat semua acuan di balik rumus, data, dan perangkat lunak yang dipakai Divo.

## Model yang menjadi acuan

### Rumus inti

Rumus inti Divo mengikuti manual ini. Nomor persamaan di seluruh dokumentasi mengacu ke bagian I.2.1, halaman 36–50.

> Hanaoka, T. (ed.), Masui, T., Matsuoka, Y., Hibino, G., Fujiwara, K., Motoki, Y., Oshiro, K. (2015). *AIM Enduse Model Manual*. AIM Interim Report 2015. National Institute for Environmental Studies, Jepang.

Latar belakang model itu:

> Kainuma, M., Matsuoka, Y., Morita, T. (eds.) (2003). *Climate Policy Assessment: Asia-Pacific Integrated Modeling*. Springer. [doi:10.1007/978-4-431-53985-8](https://doi.org/10.1007/978-4-431-53985-8)

Bacaan tambahan, tidak ada kodenya yang disalin:

- [AIM/Technology core](https://github.com/KUAtmos/AIMTechnology_core), Kyoto University, lisensi Apache 2.0.
- Oshiro, K., Fujimori, S. (2022). *Applied Energy* 313, 118803. [doi:10.1016/j.apenergy.2022.118803](https://doi.org/10.1016/j.apenergy.2022.118803)
- Oshiro, K. dkk. (2021). *Energy* 227, 120464. [doi:10.1016/j.energy.2021.120464](https://doi.org/10.1016/j.energy.2021.120464)

### Tampilan

Tampilan Divo terinspirasi dari antarmuka LEAP (Stockholm Environment Institute). Divo proyek mandiri, tidak berafiliasi dengan pembuatnya, dan tidak memuat kode, teks, atau ikonnya.

### Persamaan mana yang dipakai

| Persamaan di manual | Isi | Halaman |
|---|---|---|
| 1, 2 | Emisi setiap teknologi | [Emisi CO2](model.md#emisi-co2) |
| 3 | Pemakaian energi | [Pemakaian energi](model.md#pemakaian-energi) |
| 4 | Batas emisi | [Batas emisi](model.md#batas-emisi) |
| 5, 6 | Batas pasokan energi | [Pangsa, stok, dan pasokan](model.md#pangsa-stok-dan-pasokan) |
| 7 | Kapasitas dan tingkat operasi | [Kapasitas](model.md#kapasitas) |
| 8, 9 | Permintaan dan neraca antara | [Neraca dan permintaan](model.md#neraca-dan-permintaan) |
| 10–13 | Batas pangsa | [Pangsa, stok, dan pasokan](model.md#pangsa-stok-dan-pasokan) |
| 14, 15 | Pangsa antarwilayah | Tidak dipakai |
| 16–19 | Pembangunan dan laju pertumbuhannya | [Pembangunan](model.md#pembangunan) |
| 20, 21 | Batas stok | [Pangsa, stok, dan pasokan](model.md#pangsa-stok-dan-pasokan) |
| 22, 23, 26–28 | Neraca stok, pensiun, retrofit | [Stok dan pensiun](model.md#stok-dan-pensiun) |
| 29–31 | Kinerja rata-rata stok | Diganti perhitungan per angkatan |
| 32–34 | Cicilan investasi | [Cicilan investasi](model.md#cicilan-investasi) |
| 35, 36, 38 | Alat penangkap | Diisi sebagai data teknologi |
| 37, 39 | Biaya operasi dan fungsi tujuan | [Fungsi tujuan](model.md#fungsi-tujuan) |
| 40, 41 | Kalibrasi | [Kalibrasi](analysis.md#kalibrasi) |

### Mengurai emisi

- Ang, B. W. (2005). The LMDI approach to decomposition analysis: a practical guide. *Energy Policy*, 33(7), 867–871.
- Ang, B. W., & Liu, N. (2007). Handling zero values in the logarithmic mean Divisia index decomposition approach. *Energy Policy*, 35(1), 238–246.

Dipakai untuk [penyebab perubahan emisi](analysis.md#penyebab-perubahan-emisi).

## Mesin hitung

> Huangfu, Q., Hall, J.A.J. (2018). Parallelizing the dual revised simplex method. *Mathematical Programming Computation* 10(1), 119–142. [doi:10.1007/s12532-017-0130-5](https://doi.org/10.1007/s12532-017-0130-5)

Perangkat lunaknya: [HiGHS](https://highs.dev), lisensi MIT.

## Standar dan faktor emisi

| Yang diambil | Sumber |
|---|---|
| Nilai kalor dan faktor emisi fosil pada set IPCC 2006, dan jenis lain di set Indonesia | [Peraturan (EU) 2018/2066](https://eur-lex.europa.eu/eli/reg_impl/2018/2066/2024-07-01/eng/pdf), Lampiran VI Tabel 1, yang mengutip Pedoman IPCC 2006 |
| Faktor emisi CO2 dan nilai kalor BBM, gas, dan batu bara nasional | [ESDM, faktor emisi bahan bakar minyak dan batubara](https://www.esdm.go.id/assets/media/content/content-faktor-emisi-bahan-bakar-minyak-bbm-dan-batubara.pdf) |
| CO2 biogenik dan nilai kalor biomassa, biodiesel, dan biogas pada set Indonesia; massa jenis solar 837,5 kg/m3 | [ESDM, Pedoman Penghitungan dan Inventarisasi GRK Sub Bidang Ketenagalistrikan (revisi 2019)](https://apple-gatrik.esdm.go.id/public/pdf/Pedoman_Penghitungan_dan_Inventarisasi_GRK_Sub_Bidang_Ketenagalistrikan%20_Revisi_Jan_2019.pdf), lampiran 3 dan 5 |
| Massa jenis biodiesel, rentang SNI 04-7182-2006 | [Jurnal Lemigas](https://journal.lemigas.esdm.go.id/index.php/LPMGB/article/view/148/136) |
| Energi per liter biodiesel dibanding solar | [US DOE AFDC, Fuel Properties Comparison](https://afdc.energy.gov/fuels/properties) |
| CO2 biogenik kayu pada set IPCC, 112 t CO2/TJ | [Brack, D. (2017), *Woody Biomass for Power and Heat*](https://www.chathamhouse.org/2017/02/woody-biomass-power-and-heat), Chatham House |
| Faktor CH4 dan N2O pembakaran bahan bakar, industri manufaktur dan konstruksi | IPCC (2006), *Guidelines for National Greenhouse Gas Inventories*, Jilid 2, Bab 2, Tabel 2.3 |
| Nilai pemanasan global (GWP) 100 tahun AR4, AR5, dan AR6 | [GHG Protocol, IPCC Global Warming Potential Values](https://ghgprotocol.org/sites/default/files/2024-08/Global-Warming-Potential-Values%20%28August%202024%29.pdf), versi 2.0 (Agustus 2024) |
| Scope 2 berbasis lokasi dan berbasis pasar | [GHG Protocol Scope 2 Guidance](https://ghgprotocol.org/sites/default/files/2023-03/Scope%202%20Guidance.pdf), WRI dan WBCSD |

Di set IPCC 2006, faktor biogenik selain kayu dibiarkan kosong karena sumbernya tidak memuatnya.

## Data teknologi dan alat

Sumber setiap angka di daftar teknologi rendah karbon dan daftar alat ada di [Teknologi rendah karbon](technologies.md#sumber-data), beserta tautan, wilayah, dan ketentuan pemakaiannya.

## Rumus Divo sendiri

Rumus berikut tidak ada di manual itu. Sebagian adalah rumus ekonomi teknik yang umum, sebagian pilihan rancangan Divo.

| Rumus | Halaman |
|---|---|
| Penurunan kinerja karena umur, faktor ketersediaan, beban minimum | [Rumus inti](model.md) |
| CO2 biogenik yang ditangkap | [Emisi CO2](model.md#emisi-co2) |
| Bunga masa bangun, biaya tetap, pembongkaran, nilai sisa | [Umur aset dan biaya](assets.md) |
| Pensiun dini dan perpanjangan umur | [Umur aset dan biaya](assets.md#tiga-cara-pergantian) |
| Kontrak, daya tersambung, REC, dua dasar Scope 2 | [Pasokan energi](supply.md) |
| Rantai pangsa di mode accounting | [Mode accounting](accounting.md) |
| Seluruh periode, anggaran karbon, banyak pabrik | [Rumus inti](model.md#seluruh-periode) |
| Kurva abatement berurutan | [Analisis hasil](analysis.md#kurva-abatement-berurutan) |
| Urutan pelonggaran dan pencarian batas yang bertentangan | [Penyelesaian](solver.md#bila-target-mustahil) |
| Penyesuaian harga teknologi | [Teknologi rendah karbon](technologies.md#cara-harganya-disesuaikan) |

## Perangkat lunak lain

| Paket | Guna | Lisensi |
|---|---|---|
| [NumPy](https://numpy.org) | Hitungan matriks | BSD-3-Clause |
| [openpyxl](https://openpyxl.readthedocs.io) | Membaca dan menulis Excel | MIT |
| [Pyodide](https://pyodide.org) | Python di browser, hanya untuk demo | MPL-2.0 |

## Cara mengutip Divo

Bila Divo dipakai untuk laporan atau makalah, tulis versinya, dan kutip juga Hanaoka dkk. (2015) sebagai asal rumusnya:

> Firmansyah, V. (2027). *Divo: Industrial Decarbonization Modeling Platform*, versi 2.0.0. https://github.com/kyman-code/divo

```bibtex
@software{divo2026,
  title   = {Divo: Industrial Decarbonization Modeling Platform},
  author  = {Firmansyah, Vicky},
  year    = {2027},
  version = {2.0.0},
  license = {Apache-2.0},
  url     = {https://github.com/kyman-code/divo}
}
```

Sebutkan juga sumber data yang Anda isi sendiri. Angka di contoh bawaan adalah ilustrasi dan tidak untuk dikutip.
