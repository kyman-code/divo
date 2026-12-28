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

Nilai awal di setiap proyek baru. Semuanya bisa diganti.

<!-- tabel:bahan-bakar -->

| Bahan bakar | Nilai kalor (GJ/t) | CO2 fosil (kg/GJ) | CO2 biogenik (kg/GJ) |
|---|---|---|---|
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
| Gas alam | 48 | 56,1 | – |
| Minyak mentah | 42,3 | 73,3 | – |
| Bensin | 44,3 | 69,3 | – |
| Minyak tanah | 43,8 | 71,9 | – |
| Solar | 43 | 74,1 | – |
| Minyak bakar | 40,4 | 77,4 | – |
| LPG | 47,3 | 63,1 | – |
| Etana | 46,4 | 61,6 | – |
| Nafta | 44,5 | 73,3 | – |
| Kokas minyak bumi | 32,5 | 97,5 | – |
| Gas kilang | 49,5 | 57,6 | – |
| Minyak bekas | 40,2 | 73,3 | – |
| Limbah industri | – | 143 | – |
| Kayu dan limbah kayu | 15,6 | 0 | 112 |
| Biomassa padat lain | 11,6 | 0 | – |
| Arang | 29,5 | 0 | – |
| Biodiesel | 27 | 0 | – |
| Bioetanol | 27 | 0 | – |
| Biogas | 50,4 | 0 | – |

*Sumber: Peraturan (EU) 2018/2066, Lampiran VI Tabel 1; CO2 biogenik kayu dari Brack (2017). Lihat [Sumber](sources.md#standar-dan-faktor-emisi).*

<!-- akhir -->

## Contoh bawaan

| Contoh | Isi |
|---|---|
| Semen kecil | Tiga kiln, dua cara penggilingan, pembangkit panas buang, enam skenario |
| Baja kecil | Tanur tinggi, reduksi langsung, busur listrik, lima skenario |
| Pasokan dan permintaan | Pabrik makanan dengan PLN, PLTS atap, PPA, REC, dan kogenerasi, lima skenario |

**Angka di ketiga contoh adalah ilustrasi.** Angkanya dipilih supaya setiap fitur terlihat bekerja, bukan untuk menggambarkan pabrik atau kebijakan tertentu. Jangan mengutipnya.
