# Data, satuan, dan bahan bakar

## Cara mengisi nilai antartahun

| Cara | Artinya |
|---|---|
| Tetap | Satu angka untuk semua tahun |
| Interpolasi | Isi beberapa tahun. Di antaranya garis lurus; sesudah tahun terakhir nilainya tetap |
| Pertumbuhan | Laju persen per tahun dari titik terakhir yang diketahui |
| Per tahun | Hanya tahun yang diisi yang berlaku, lainnya nol. Untuk rencana pembangunan |
| Rumus | Expression, misalnya `Growth(3%)` atau `[Harga karbon] * 0.5` |
| Sisanya | Untuk pangsa: mengisi kekurangan sampai 100% |

Interpolasi di antara dua titik:

$$y(t) = y_1 + (y_2 - y_1) \, \frac{t - t_1}{t_2 - t_1}$$

*Interpolasi linear. Kode: `model.at`, `series.expand`*

Pertumbuhan:

$$y(t) = y_0 (1 + g)^{t - t_0}$$

*Pertumbuhan majemuk. Kode: `series.expand`, `expression._growth`*

## Rumus di balik fungsi proyeksi

| Fungsi | Cara hitung |
|---|---|
| `GrowthAs` | $y(t) = y_0 \left( z(t) / z_0 \right)^{\epsilon}$, dengan $z$ data rujukan dan $\epsilon$ elastisitas |
| `Smooth` | Polinom berderajat jumlah titik dikurangi satu, paling tinggi 4 |
| `LinForecast` | Garis lurus dari regresi kuadrat terkecil |
| `ExpForecast` | $y = e^{a + bt}$, regresi kuadrat terkecil pada logaritma nilainya |
| `LogisticForecast` | Kurva S di antara nilai pertama dan nilai terakhir |

*Rumus proyeksi yang umum. Kode: `expression.py`*

Penjelasan dan contoh semua fungsi ada di [Expression](expression.md).

## Satuan

Anda boleh mengisi setiap data dalam satuan yang tersedia di sumbernya. Divo mengubahnya ke satuan model dengan faktor konversi berupa pecahan tepat:

| Satuan | Nilai |
|---|---|
| 1 kalori | 4,1868 J |
| 1 toe | 41,868 GJ |
| 1 BTU | 1.055,05585262 J |
| 1 kWh | 3,6 MJ |

Massa atau volume bahan bakar diubah ke energi lewat nilai kalornya. Satuan yang meragukan, misalnya "mt", ditolak dan Divo meminta kejelasan. Kurs mata uang tetap untuk semua tahun.

## Angka yang meragukan ditolak

`1.250` bisa berarti seribu dua ratus lima puluh atau satu koma dua lima. Divo tidak menebak: angka seperti itu ditolak dan Anda diminta menulisnya tanpa pemisah ribuan. Angka di atas $10^{15}$ juga ditolak.

## Bahan bakar

Proyek baru memakai **set Indonesia (ESDM)**: faktor nasional untuk BBM, gas, dan batu bara, ditambah jenis lain dari IPCC 2006. Contoh bawaan dan proyek lama tetap memakai set **IPCC 2006**. Semua angka bisa diganti, dan kolom Sumber menyebut asal tiap angka.

Di layar **Bahan bakar acuan**, tombol **Pakai set** memindahkan proyek ke set yang lain. Bahan bakar senama ikut memakai angka set itu, jadi hasil bisa berubah. Angka yang Anda ubah atau buat sendiri tetap, dan tindakan ini bisa diurungkan.

### Campuran biodiesel

Tombol **Campuran biodiesel** menghitung B35, B40, atau persen lain dari solar di daftar. Persen diisi menurut volume. CO2 fosil dan biogenik dibagi menurut **porsi energi**, dengan $v$ porsi volume dan $r = 119\,550 / 128\,488$ energi per liter biodiesel dibanding solar:

$$s = \frac{v\,r}{v\,r + (1 - v)}$$

CO2 fosil campuran = $(1 - s)$ x faktor solar, dan CO2 biogenik = $s$ x 70,8 kg/GJ. Nilai kalornya memakai massa jenis solar 837,5 kg/m3 dan biodiesel 870 kg/m3 (tengah rentang SNI). Contoh B40 dari Solar CN 48: 41,42 GJ/t, fosil 45,23 dan biogenik 27,10 kg/GJ.

### Bahan bakar alternatif

Cangkang sawit, sekam padi, dan serbuk gergaji diisi nilai umum IPCC. Ganti dengan hasil uji laboratorium Anda. **RDF, ban bekas, dan lumpur sengaja kosong**, karena porsi fosil dan nilai kalornya sangat beragam dan belum ada sumber resminya. Selama kosong, Divo memperingatkan bahwa emisinya dihitung nol.

Faktor emisi listrik per jaringan belum disertakan. Isi sendiri pada pemasok listrik.

<!-- tabel:bahan-bakar -->

### Set Indonesia (ESDM), versi 1.0.0 (2026-12-28)

| Bahan bakar | Nilai kalor (GJ/t) | CO2 fosil (kg/GJ) | CO2 biogenik (kg/GJ) |
|---|---|---|---|
| Bensin RON 98 | 44,62 | 68,91 | – |
| Bensin RON 92 | 44,61 | 69,04 | – |
| Bensin RON 90 | 44,61 | 69,29 | – |
| Bensin RON 88 | 44,61 | 69,67 | – |
| Avtur | 43,81 | 72,36 | – |
| Minyak tanah | 43,75 | 72,43 | – |
| Solar CN 53 | 43,55 | 72,85 | – |
| Solar CN 51 | 43,43 | 72,93 | – |
| Solar CN 48 | 43,27 | 73,28 | – |
| Minyak diesel | 42,63 | 74,52 | – |
| Minyak bakar | 40,79 | 77,9 | – |
| LPG | 46,12 | 65,41 | – |
| LGV | 46,29 | 64,89 | – |
| Gas alam | 45,22 | 57,64 | – |
| LNG | 47,12 | 57,27 | – |
| Batu bara Indonesia kalori rendah | 14,8 | 106,476 | – |
| Batu bara Indonesia kalori sedang | 18,7 | 100,575 | – |
| Batu bara Indonesia kalori tinggi | 24,1 | 94,715 | – |
| Batu bara Indonesia kalori sangat tinggi | 28,5 | 95,062 | – |
| Batu bara Indonesia rata-rata | 19,8 | 99,718 | – |
| Antrasit | 26,7 | 98,3 | – |
| Batu bara kokas | 28,2 | 94,6 | – |
| Batu bara bituminus | 25,8 | 94,6 | – |
| Batu bara subbituminus | 18,9 | 96,1 | – |
| Lignit | 11,9 | 101 | – |
| Briket batu bara | 20,7 | 97,5 | – |
| Kokas | 28,2 | 107 | – |
| Ter batu bara | 28 | 80,7 | – |
| Gambut | 9,76 | 106 | – |
| Gas oven kokas | 38,7 | 44,4 | – |
| Gas tanur tinggi | 2,47 | 260 | – |
| Gas tanur oksigen | 7,06 | 182 | – |
| Minyak mentah | 42,3 | 73,3 | – |
| Etana | 46,4 | 61,6 | – |
| Nafta | 44,5 | 73,3 | – |
| Kokas minyak bumi | 32,5 | 97,5 | – |
| Gas kilang | 49,5 | 57,6 | – |
| Minyak bekas | 40,2 | 73,3 | – |
| Limbah industri | – | 143 | – |
| Kayu dan limbah kayu | 15,6 | 0 | 112 |
| Biomassa padat lain | 11,6 | 0 | 100 |
| Arang | 29,5 | 0 | – |
| Biodiesel | 27 | 0 | 70,8 |
| Bioetanol | 27 | 0 | – |
| Biogas | 50,4 | 0 | 54,6 |
| Cangkang sawit | 11,6 | 0 | 100 |
| Sekam padi | 11,6 | 0 | 100 |
| Serbuk gergaji | 15,6 | 0 | 112 |
| RDF | – | – | – |
| Ban bekas | – | – | – |
| Lumpur | – | – | – |

### Yang berbeda di set IPCC 2006

Enam jenis ini menggantikan jenis per mutu di atas. Bahan bakar lain sama, tetapi CO2 biogenik hanya terisi untuk kayu.

| Bahan bakar | Nilai kalor (GJ/t) | CO2 fosil (kg/GJ) | CO2 biogenik (kg/GJ) |
|---|---|---|---|
| Bensin | 44,3 | 69,3 | – |
| Solar | 43 | 74,1 | – |

*Sumber: ESDM dan Peraturan (EU) 2018/2066, Lampiran VI Tabel 1. Lihat [Sumber](sources.md#standar-dan-faktor-emisi).*

<!-- akhir -->

## Contoh bawaan

| Contoh | Isi |
|---|---|
| Semen kecil | Tiga kiln, dua cara penggilingan, pembangkit panas buang, enam skenario |
| Baja kecil | Tanur tinggi, reduksi langsung, busur listrik, lima skenario |
| Pasokan dan permintaan | Pabrik makanan dengan PLN, PLTS atap, PPA, REC, dan kogenerasi, lima skenario |

**Angka di semua contoh adalah ilustrasi.** Angkanya dipilih supaya setiap fitur terlihat bekerja, bukan untuk menggambarkan pabrik atau kebijakan tertentu. Jangan mengutipnya.
