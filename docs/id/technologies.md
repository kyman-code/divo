# Teknologi rendah karbon

Divo membawa daftar teknologi rendah karbon (LCT) dan alat pabrik. Setiap angka menyebut sumber, halaman, tahun harga, dan wilayahnya.

> Harga berasal dari Amerika Serikat dan Eropa, sebagian harga tahun 2008 dan 2009. Pakai sebagai perkiraan awal, isi faktor lokasi, dan ganti dengan penawaran pemasok sebelum memutuskan investasi.

## Cara harganya disesuaikan

$$I^{\text{model}} = I^{\text{sumber}} \cdot \frac{\text{IHK}_{t_0}}{\text{IHK}_{t_s}} \cdot L \cdot x$$

*Rumus Divo. Kode: `lct.Penerap`*

| Lambang | Arti | Bawaan |
|---|---|---|
| $\text{IHK}$ | Indeks harga konsumen negara asal mata uangnya, di tahun dasar proyek dan di tahun harga sumbernya | CPI-U (USD) atau HICP (EUR) |
| $L$ | Faktor lokasi: harga di tempat Anda dibanding di negara sumbernya | 1 |
| $x$ | Kurs ke mata uang proyek | 1 EUR = 1,13 USD, rata-rata 2025 |

Ketiganya ditulis sebagai rumus di sel, bukan hasil jadi. Anda selalu bisa melihat angka asli sumbernya dan mengganti penyesuaiannya. Harga per kapasitas per jam diubah memakai jam operasi, bawaannya 8.000 jam per tahun. Kebutuhan panas diubah menjadi bahan bakar dengan efisiensi ketel gas 93%.

Indeksnya: [CPI-U, Federal Reserve Bank of Minneapolis](https://www.minneapolisfed.org/about-us/monetary-policy/inflation-calculator/consumer-price-index-1913-), [HICP, Eurostat](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_aind), dan kurs [Eurostat](https://ec.europa.eu/eurostat/databrowser/view/ert_bil_eur_a).

## Empat cara pemasangan

| Cara | Yang terjadi di model |
|---|---|
| Retrofit | Alat ditambahkan ke teknologi yang sudah ada; pemakaian energinya berkurang |
| Penangkap | Alat penangkap CO2 dipasang di teknologi yang sudah ada, beserta tambahan energinya |
| Pengganti | Teknologi baru yang menghasilkan produk yang sama |
| Tambahan | Teknologi baru untuk utilitas, misalnya PLTS atap atau pompa kalor |

## Daftar teknologi

Teknologi bertanda "belum" tidak punya angka yang cukup di sumbernya. Divo menampilkannya, tetapi meminta Anda mengisi yang kurang.

<!-- tabel:lct -->

Paket versi 1.0.0 berisi 101 teknologi; 93 di antaranya siap diterapkan.

### Efisiensi energi

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Konveyor mekanis tepung baku | semen | retrofit | 4,1 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Sabuk dan elevator timba | semen | retrofit | 3,43 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Silo pencampur gravitasi | semen | retrofit | 5 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Pencampuran bahan baku lebih merata | semen | retrofit | 2,5 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Penggiling rol efisien untuk bahan baku | semen | retrofit | 7,6 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Penggiling rol vertikal untuk bahan baku | semen | retrofit | 33 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Pemisah efisien untuk bahan baku | semen | retrofit | 3 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Kendali proses kiln | semen | retrofit | 0,3 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Perbaikan pembakaran kiln | semen | retrofit | 0,8 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Isolasi dalam selubung kiln | semen | retrofit | 0,21 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Refraktori kiln dan pemanas awal | semen | retrofit | 0,5 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Pendingin klinker tipe grate | semen | retrofit | 8 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Siklon bertekanan rendah | semen | retrofit | 2,9 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Pemanas awal bertingkat | semen | retrofit | 23 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Tambahan satu tingkat pemanas awal | semen | retrofit | 12,8 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Ubah kiln kering panjang ke pemanas awal | semen | retrofit | 88 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Ubah kiln kering panjang ke pemanas awal dan prakalsiner | semen | retrofit | 96 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Roller press untuk giling awal semen | semen | retrofit | 4,8 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Penggiling rol vertikal untuk semen | semen | retrofit | 35 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Pemisah efisien untuk semen | semen | retrofit | 2 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Motor efisiensi tinggi | semen | retrofit | 0,67 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Kipas efisiensi tinggi | semen | retrofit | 0,46 USD/(ston/tahun) | 2009 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Lapisan sinter lebih tebal | baja | retrofit | 0 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Kendali proses sinter | baja | retrofit | 0,21 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Kendali kelembapan batu bara kokas | baja | retrofit | 76,6 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemanasan kokas terprogram | baja | retrofit | 0,37 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Injeksi serbuk batu bara 130 kg/t | baja | retrofit | 11 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Injeksi serbuk batu bara 225 kg/t | baja | retrofit | 8,1 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Injeksi gas alam 140 kg/t | baja | retrofit | 7,8 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Otomatisasi tungku udara panas | baja | retrofit | 0,47 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Kendali tanur tinggi | baja | retrofit | 0,56 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Kipas ventilasi berkecepatan variabel | baja | retrofit | 0,31 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemanasan ladle dan tundish efisien | baja | retrofit | 0,09 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pengecoran slab tipis | baja | retrofit | 234,9 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Penggerak pabrik rol hemat energi | baja | retrofit | 0,3 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Kendali proses rol panas | baja | retrofit | 1,1 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Isolasi tungku rol | baja | retrofit | 15,6 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Kendali oksigen dan kipas pembakaran | baja | retrofit | 0,79 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Penghematan uap lini pikel | baja | retrofit | 4,4 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemantauan dan target energi otomatis | baja | retrofit | 1,7 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Perawatan pencegahan pabrik terpadu | baja | retrofit | 0,02 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Sistem manajemen energi pabrik terpadu | baja | retrofit | 0,23 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Kendali proses EAF dengan jaringan saraf | baja | retrofit | 1,5 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Transformator daya ultratinggi EAF | baja | retrofit | 4,3 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Praktik terak berbusa EAF | baja | retrofit | 15,6 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pembakar oksigen-bahan bakar EAF | baja | retrofit | 7,5 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Tungku busur arus searah | baja | retrofit | 6,1 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemantauan dan kendali gas buang EAF | baja | retrofit | 3,1 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pengeluaran baja dari dasar eksentrik (EBT) | baja | retrofit | 5 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Perawatan pencegahan pabrik EAF | baja | retrofit | 0,02 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Sistem manajemen energi pabrik EAF | baja | retrofit | 0,23 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Kogenerasi di pabrik baja | baja | retrofit | 22,7 USD/(t/tahun) | 2008 | belum | [epa-baja](#epa-baja) |
| Kecepatan variabel untuk pompa dan kipas | baja | retrofit | 2 USD/(t/tahun) | 2008 | belum | [epa-baja](#epa-baja) |
| Penggerak kecepatan variabel EAF | baja | retrofit | 2 USD/(t/tahun) | 2008 | belum | [epa-baja](#epa-baja) |
| Operasi EAF kedap udara | baja | retrofit | – | 2008 | belum | [epa-baja](#epa-baja) |
| Tungku Contiarc | baja | retrofit | – | 2008 | belum | [epa-baja](#epa-baja) |
| Refraktori rekayasa EAF | baja | retrofit | – | 2008 | belum | [epa-baja](#epa-baja) |
| Sistem pelumasan pabrik rol | baja | retrofit | – | 2008 | belum | [epa-baja](#epa-baja) |
| Kiln kering baru dengan pemanas awal dan prakalsiner | semen | pengganti | 1.462.704 EUR/(t/jam) | 2025 | ya | [jrc](#jrc), [ipcc](#ipcc), [epa-semen](#epa-semen) |
| Kogenerasi turbin gas | utilitas umum | pengganti | 768,087 EUR/kW | 2025 | ya | [dea](#dea) |

### Pemanfaatan panas buang

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Pembangkit listrik panas buang kiln | semen | retrofit | 3 USD/(ston/tahun) | 2008 | ya | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Pemanfaatan panas pabrik sinter | baja | retrofit | 4,7 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pendinginan kokas kering (CDQ) | baja | retrofit | 109,5 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Turbin tekanan gas puncak tanur (TRT) | baja | retrofit | 31,3 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemanfaatan gas tanur tinggi | baja | retrofit | 0,47 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Rekuperator tungku udara panas | baja | retrofit | 2,2 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemanfaatan gas dan panas tanur oksigen | baja | retrofit | 34,4 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pengisian panas ke tungku rol | baja | retrofit | 23,5 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pembakar rekuperatif dan regeneratif | baja | retrofit | 3,9 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemanfaatan panas air pendingin rol | baja | retrofit | 1,3 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemanfaatan panas lini anil | baja | retrofit | 4,2 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemanasan awal skrap, tungku terowongan (Consteel) | baja | retrofit | 7,8 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pemanasan awal skrap, tungku poros (Fuchs) | baja | retrofit | 9,4 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Tungku DC kembar dengan pemanasan skrap | baja | retrofit | 9,4 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pompa panas dari panas buang, 10 MW | utilitas umum | pengganti | 889,604 EUR/kW | 2025 | ya | [dea](#dea) |
| Pembangkit ORC dari panas buang | semen, baja, utilitas umum | tambahan | 1.730,09 EUR/kW | 2025 | ya | [orc](#orc) |

### Bahan bakar rendah karbon

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Bahan bakar limbah untuk sinter | baja | retrofit | 0,29 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Ketel uap biomassa | utilitas umum | pengganti | 765,437 EUR/kW | 2025 | ya | [dea](#dea) |
| Pembakaran langsung biomassa padat | utilitas umum | pengganti | 278,55 EUR/kW | 2025 | ya | [dea](#dea) |
| Kogenerasi biomassa | utilitas umum | pengganti | 4.597,92 EUR/kW | 2025 | ya | [dea](#dea) |
| Kogenerasi limbah | utilitas umum | pengganti | 11.146 EUR/kW | 2025 | ya | [dea](#dea) |

### CCS/CCUS

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Penangkapan CO2 pascabakar kiln semen | semen | penangkap | 3.520.537 EUR/(t CO2/jam) | 2025 | ya | [dea](#dea) |
| Penangkapan CO2 kiln semen, data Amerika Serikat | semen | penangkap | 3.253.639 USD/(t CO2/jam) | 2025 | ya | [npc](#npc) |
| Penangkapan CO2 pascabakar ketel besar | utilitas umum | penangkap | 3.143.337 EUR/(t CO2/jam) | 2025 | ya | [dea](#dea) |
| Ketel uap biomassa dengan penangkapan CO2 | utilitas umum | pengganti | 1.290,81 EUR/kW | 2025 | ya | [dea](#dea) |
| SMR dengan penangkapan CO2 | baja, utilitas umum | tambahan | 764,648 EUR/kW | 2025 | ya | [dea](#dea), [iea](#iea) |

### Hidrogen

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Baja dari besi spons hidrogen (reduksi langsung, busur listrik) | baja | pengganti | 574 EUR/(t/tahun) | 2018 | ya | [vogl](#vogl) |
| Pembangkit sel bahan bakar hidrogen | utilitas umum | tambahan | 1.602,96 EUR/kW | 2025 | ya | [dea](#dea) |
| Elektroliser alkali 100 MW | baja, utilitas umum | tambahan | – | 2025 | belum | [dea](#dea) |
| Elektroliser alkali 10 MW | baja, utilitas umum | tambahan | 1.760,27 EUR/kW | 2025 | ya | [dea](#dea) |

### Pembanding

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Ketel uap gas | utilitas umum | pengganti | 63,3068 EUR/kW | 2025 | ya | [dea](#dea) |
| Ketel air panas gas | utilitas umum | pengganti | 73,4692 EUR/kW | 2025 | ya | [dea](#dea) |
| Pembakaran langsung gas | utilitas umum | pengganti | 18,992 EUR/kW | 2025 | ya | [dea](#dea) |
| Reformasi gas alam (SMR) | baja, utilitas umum | tambahan | 659,179 EUR/kW | 2025 | ya | [dea](#dea), [iea](#iea) |

### Elektrifikasi

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Ketel uap listrik | utilitas umum | pengganti | 94,9602 EUR/kW | 2025 | ya | [dea](#dea) |
| Pompa panas industri sampai 125 °C | utilitas umum | pengganti | 1.044,56 EUR/kW | 2025 | ya | [dea](#dea) |
| Pompa panas industri sampai 150 °C | utilitas umum | pengganti | 1.253,47 EUR/kW | 2025 | ya | [dea](#dea) |
| Pompa panas udara, 3 MW | utilitas umum | pengganti | 1.270,86 EUR/kW | 2025 | ya | [dea](#dea) |
| Ketel air panas listrik | utilitas umum | pengganti | 86,8272 EUR/kW | 2025 | ya | [dea](#dea) |

### Energi terbarukan di lokasi

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| PLTS atap industri | semen, baja, utilitas umum | tambahan | 904,098 EUR/kW | 2025 | ya | [dea](#dea), [bankdunia](#bankdunia) |
| PLTS di lahan pabrik | semen, baja, utilitas umum | tambahan | 594,865 EUR/kW | 2025 | ya | [dea](#dea), [bankdunia](#bankdunia) |

<!-- akhir -->

## Daftar alat pabrik

Alat berikut tersedia untuk gambar pabrik (PFD). Anda juga bisa menambahkan alat sendiri.

<!-- tabel:alat -->

Paket versi 1.0.0 berisi 61 alat.

### Batas pabrik

| Alat | Industri | Fungsi |
|---|---|---|
| Sumber | umum | Tempat bahan atau energi masuk ke gambar. Neracanya tidak diperiksa. |
| Tujuan | umum | Tempat produk, limbah, atau energi keluar dari gambar. Neracanya tidak diperiksa. |
| Cerobong | umum | Melepas gas buang ke udara. Neracanya tidak diperiksa. |
| Pertemuan aliran | umum | Menggabung atau membagi aliran. |
| Unit proses | umum | Alat atau kelompok alat yang tidak ada di daftar. |

### Penanganan bahan

| Alat | Industri | Fungsi |
|---|---|---|
| Silo | umum | Menyimpan bahan curah. |
| Timbunan bahan | umum | Menyimpan dan meratakan mutu bahan di lapangan. |
| Konveyor | umum | Memindahkan bahan padat. |
| Pengemasan | semen | Mengisi semen ke kantong atau truk curah. |

### Penggilingan

| Alat | Industri | Fungsi |
|---|---|---|
| Penghancur | umum | Memecah batu menjadi ukuran umpan penggiling. |
| Ayakan | umum | Memisahkan bahan menurut ukuran. |
| Penggiling rol vertikal | semen | Menggiling sekaligus mengeringkan bahan baku atau semen. |
| Penggiling bola | semen | Menggiling dengan bola baja di tabung berputar. |
| Roller press | semen | Menekan bahan di antara dua rol sebelum digiling halus. |
| Pemisah | semen | Memisahkan tepung halus dari yang harus digiling lagi. |
| Penggiling batu bara | semen, baja | Menggiling dan mengeringkan batu bara untuk pembakar. |

### Reaksi dan pemisahan

| Alat | Industri | Fungsi |
|---|---|---|
| Pencampur | umum | Mencampur beberapa bahan. |
| Reaktor | umum | Tempat reaksi kimia. |
| Kolom distilasi | umum | Memisahkan campuran menurut titik didih. |
| Elektroliser | umum | Membuat hidrogen dari air dan listrik. |

### Cairan

| Alat | Industri | Fungsi |
|---|---|---|
| Tangki | umum | Menyimpan cairan. |
| Pompa | umum | Memindahkan cairan. |
| Pengolahan air limbah | umum | Membersihkan air limbah sebelum dibuang atau dipakai lagi. |

### Uap dan panas

| Alat | Industri | Fungsi |
|---|---|---|
| Boiler | umum | Membuat uap atau air panas dari bahan bakar. |
| Boiler panas buang | umum | Membuat uap dari gas buang yang masih panas. |
| Pompa panas | umum | Menaikkan suhu panas bersuhu rendah dengan listrik. |
| Penukar panas | umum | Memindahkan panas antara dua aliran tanpa mencampurnya. |
| Pengering | umum | Menguapkan air dari bahan. |

### Pembakaran dan tungku

| Alat | Industri | Fungsi |
|---|---|---|
| Tungku | umum | Memanaskan atau melelehkan bahan. |
| Menara pemanas awal | semen | Memanaskan tepung baku dengan gas kiln lewat beberapa siklon. |
| Kalsinator | semen | Mengurai sebagian besar batu kapur sebelum masuk kiln. |
| Kiln putar | semen | Membakar tepung baku menjadi klinker. |
| Pabrik sinter | baja | Menggumpalkan bijih halus menjadi umpan tanur. |
| Oven kokas | baja | Memanaskan batu bara tanpa udara menjadi kokas. |
| Tanur tinggi | baja | Mereduksi bijih besi menjadi besi cair. |
| Tungku udara panas | baja | Memanaskan udara tiup untuk tanur tinggi. |
| Konverter oksigen | baja | Meniup oksigen ke besi cair menjadi baja. |
| Tungku busur listrik | baja | Melelehkan skrap atau besi spons dengan listrik. |
| Tungku ladle | baja | Mengatur suhu dan susunan baja cair. |
| Tanur reduksi langsung | baja | Mereduksi bijih besi padat dengan gas alam atau hidrogen. |
| Tungku pemanas ulang | baja | Memanaskan slab sebelum dirol. |

### Listrik dan pembangkit

| Alat | Industri | Fungsi |
|---|---|---|
| Motor listrik | umum | Memutar mesin lain dengan listrik. |
| Turbin uap | umum | Mengubah tekanan uap menjadi tenaga putar. |
| Turbin gas | umum | Membakar gas untuk tenaga putar; gas buangnya masih panas. |
| Generator | umum | Mengubah tenaga putar menjadi listrik. |
| Trafo dan panel listrik | umum | Membagi listrik ke seluruh pabrik. |
| PLTS | umum | Membuat listrik dari sinar matahari. |
| Turbin gas puncak tanur | baja | Membuat listrik dari tekanan gas tanur tinggi. |

### Udara dan gas buang

| Alat | Industri | Fungsi |
|---|---|---|
| Kipas | umum | Mengalirkan udara atau gas buang. |
| Kompresor udara | umum | Membuat udara bertekanan. |
| Filter kain | umum | Menyaring debu dari gas buang dengan kantong kain. |
| Penangkap debu elektrostatik | umum | Menangkap debu dari gas buang dengan medan listrik. |
| Penangkap CO2 | umum | Menyerap CO2 dari gas buang dengan pelarut. |
| Kompresor CO2 | umum | Menaikkan tekanan CO2 untuk dikirim atau disimpan. |
| Penampung gas | baja | Menampung gas proses sebelum dipakai lagi. |

### Pendinginan

| Alat | Industri | Fungsi |
|---|---|---|
| Menara pendingin | umum | Mendinginkan air dengan penguapan. |
| Chiller | umum | Membuat air dingin untuk proses atau ruangan. |
| Pendingin klinker | semen | Mendinginkan klinker dan mengembalikan udara panas ke kiln. |

### Pembentukan

| Alat | Industri | Fungsi |
|---|---|---|
| Mesin cor kontinu | baja | Membekukan baja cair menjadi slab atau billet. |
| Pabrik rol panas | baja | Menipiskan slab panas menjadi lembaran atau batang. |
| Pabrik rol dingin | baja | Menipiskan lembaran pada suhu ruang. |

<!-- akhir -->

## Sumber data

<!-- tabel:sumber -->

| Kode | Sumber | Wilayah | Ketentuan |
|---|---|---|---|
| <a id="epa-semen"></a>`epa-semen` | [US EPA (2010), Available and Emerging Technologies for Reducing Greenhouse Gas Emissions from the Portland Cement Industry](https://www.epa.gov/sites/default/files/2015-12/documents/cement.pdf) | Amerika Serikat | Dokumen pemerintah Amerika Serikat |
| <a id="epa-baja"></a>`epa-baja` | [US EPA (2012), Available and Emerging Technologies for Reducing Greenhouse Gas Emissions from the Iron and Steel Industry](https://www.epa.gov/sites/default/files/2015-12/documents/ironsteel.pdf) | Amerika Serikat | Dokumen pemerintah Amerika Serikat |
| <a id="lbnl-baja"></a>`lbnl-baja` | [Lawrence Berkeley National Laboratory, LBNL-4314E (2010), kurva biaya hemat energi industri baja Amerika Serikat](https://www.osti.gov/biblio/1008330) | Amerika Serikat | Laporan lembaga riset pemerintah Amerika Serikat; angkanya dikutip satu per satu |
| <a id="lbnl-semen"></a>`lbnl-semen` | [Lawrence Berkeley National Laboratory, LBNL-4395E (2010), kurva biaya hemat energi industri semen Amerika Serikat](https://www.osti.gov/biblio/1011103) | Amerika Serikat | Laporan lembaga riset pemerintah Amerika Serikat; angkanya dikutip satu per satu |
| <a id="dea"></a>`dea` | [Danish Energy Agency, Technology Data, lewat kumpulan PyPSA technology-data (berkas costs_2025.csv)](https://ens.dk/technologydata) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | Denmark | CC BY 4.0 |
| <a id="jrc"></a>`jrc` | [European Commission JRC, JRC-EU-TIMES (2019), lewat kumpulan PyPSA technology-data (berkas costs_2025.csv)](https://zenodo.org/records/3544900) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | Uni Eropa | CC BY 4.0 |
| <a id="npc"></a>`npc` | [National Petroleum Council (2019), Meeting the Dual Challenge, lewat kumpulan PyPSA technology-data (berkas costs_2025.csv)](https://dualchallenge.npc.org/files/CCUS-Chap_2-030521.pdf) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | Amerika Serikat | Angkanya dikutip satu per satu |
| <a id="orc"></a>`orc` | [Tartière dan Astolfi (2017) serta Aghahosseini dan Breyer (2020), lewat kumpulan PyPSA technology-data (berkas costs_2025.csv)](https://doi.org/10.1016/j.egypro.2017.09.159) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | Dunia | Angkanya dikutip satu per satu |
| <a id="iea"></a>`iea` | [IEA (2019), biaya produksi hidrogen per sumber energi, lewat kumpulan PyPSA technology-data (berkas costs_2025.csv)](https://www.iea.org/data-and-statistics/charts/global-average-levelised-cost-of-hydrogen-production-by-energy-source-and-technology-2019-and-2050) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | Dunia | Angkanya dikutip satu per satu |
| <a id="ipcc"></a>`ipcc` | [IPCC (2006), Guidelines for National Greenhouse Gas Inventories, Vol. 3 bab 2, lewat kumpulan PyPSA technology-data (berkas costs_2025.csv)](https://www.ipcc-nggip.iges.or.jp/public/2006gl/vol3.html) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | Dunia | Angkanya dikutip satu per satu |
| <a id="vogl"></a>`vogl` | [Vogl, Åhman, dan Nilsson (2018), Assessment of hydrogen direct reduction for fossil-free steelmaking, Journal of Cleaner Production 203](https://doi.org/10.1016/j.jclepro.2018.08.279) | Eropa | CC BY 4.0 |
| <a id="bankdunia"></a>`bankdunia` | [World Bank/ESMAP (2020), Global Photovoltaic Power Potential by Country, bagian 3.2](https://documents1.worldbank.org/curated/en/466331592817725242/pdf/Global-Photovoltaic-Power-Potential-by-Country.pdf) | Indonesia | Hak cipta World Bank; satu angka dikutip |

<!-- akhir -->
