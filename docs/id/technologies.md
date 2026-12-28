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
| $x$ | Kurs ke mata uang proyek | 1 EUR = 1,13 USD, rata-rata 2025; 1 USD = 6,31 CNY, kurs di sumber yuan |

Ketiganya ditulis sebagai rumus di sel, bukan hasil jadi. Anda selalu bisa melihat angka asli sumbernya dan mengganti penyesuaiannya. Harga per kapasitas per jam diubah memakai jam operasi, bawaannya 8.000 jam per tahun. Kebutuhan panas diubah menjadi bahan bakar dengan efisiensi ketel gas 93%.

Harga dalam yuan (2012) tidak disesuaikan inflasinya, karena paket tidak punya indeks harga yuan.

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

Paket versi 1.1.0 berisi 186 teknologi; 117 di antaranya siap diterapkan.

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
| Perbaikan digester batch | pulp dan kertas | retrofit | 6,6 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Perbaikan digester kontinu | pulp dan kertas | retrofit | 1,25 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Evaporator lindi hitam film jatuh | pulp dan kertas | retrofit | 90 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Pemekatan lindi hitam | pulp dan kertas | retrofit | 31,76 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Perbaikan tanur kapur | pulp dan kertas | retrofit | 2,5 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Perbaikan refiner pulp mekanis | pulp dan kertas | retrofit | 7,7 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Pemanasan awal klorin dioksida | pulp dan kertas | retrofit | 2,06 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Refiner cakram ganda efisien | pulp dan kertas | retrofit | 0,89 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Pengepres sepatu (shoe press) | pulp dan kertas | retrofit | 30,24 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Sifon diam di silinder pengering | pulp dan kertas | retrofit | 0,05 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Batang turbulator di silinder pengering | pulp dan kertas | retrofit | 0,5 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Tudung tertutup mesin kertas | pulp dan kertas | retrofit | 7,93 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Optimasi sistem udara pengering | pulp dan kertas | retrofit | 1,68 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Optimasi sistem vakum | pulp dan kertas | retrofit | 0 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Penggerak kecepatan variabel pabrik kertas | pulp dan kertas | retrofit | 0,95 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Penerangan hemat energi pabrik kertas | pulp dan kertas | retrofit | 1,2 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Perawatan steam trap pabrik kertas | pulp dan kertas | retrofit | 1,24 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Pengembalian kondensat pabrik kertas | pulp dan kertas | retrofit | 1,18 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Manajemen energi waktu nyata pabrik kertas | pulp dan kertas | retrofit | 4,41 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Katalis sintesis amonia baru | amonia dan pupuk | retrofit | 280,5 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Menara sintesis aksial dan radial skala besar | amonia dan pupuk | retrofit | 225 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Internal menara sintesis tipe JR | amonia dan pupuk | retrofit | 165 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Pemulihan amonia tanpa daya | amonia dan pupuk | retrofit | 8 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Pengering saringan molekul gas sintesis | amonia dan pupuk | retrofit | 57,6 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Kendali otomatis suhu reaktor sintesis | amonia dan pupuk | retrofit | 5 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Teknologi reforming gas alam hemat energi | amonia dan pupuk | retrofit | 1.100 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Pre-reformer adiabatik | amonia dan pupuk | retrofit | 67,7 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Gasifikasi batu bara bertekanan tinggi | amonia dan pupuk | retrofit | 60 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Gasifikasi bubur batu bara multi-nozel | amonia dan pupuk | retrofit | 925 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Gasifikasi serbuk batu bara bertekanan | amonia dan pupuk | retrofit | 900 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Gasifikasi bubur batu bara slag dan non-slag | amonia dan pupuk | retrofit | 800 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Penghilangan CO2 dengan larutan MDEA | amonia dan pupuk | retrofit | 28 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Penghilangan CO2 dengan PSA dua tahap | amonia dan pupuk | retrofit | 200 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Penghilangan CO2 hemat energi (NHD) | amonia dan pupuk | retrofit | 310 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Absorpsi metanol suhu rendah (Rectisol) | amonia dan pupuk | retrofit | 370 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Metanolisasi dan metanasi autotermik | amonia dan pupuk | retrofit | 250 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Pemurnian metanolisasi-hidrokarbilasi | amonia dan pupuk | retrofit | 140 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Konversi geser suhu rendah penuh | amonia dan pupuk | retrofit | 100 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Konversi geser suhu menengah dan rendah | amonia dan pupuk | retrofit | 60 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Siklus gabungan pabrik amonia | amonia dan pupuk | retrofit | 250 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Kondensor evaporatif | amonia dan pupuk | retrofit | 15 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Rotor efisiensi tinggi | amonia dan pupuk | retrofit | 2 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Pita spindel sandwich sintetis | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Pencelupan cold-pad-batch | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Pengering bobin gelombang mikro tekanan rendah | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Pengering bobin frekuensi tinggi tekanan rendah | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Pengembalian kondensat di pencelupan | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Penguatan isolasi mesin dan sistem uap | tekstil | retrofit | 5,2 USD/(t/tahun) | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Perbaikan kebocoran udara tekan | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Saringan batu bara spiral untuk ketel | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Isolasi pipa, katup, dan flensa uap | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Kondensor uap ketel wort | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Kompresi ulang uap secara termal | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pendidihan wort sistem Merlin | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pendidihan wort bertekanan rendah | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pelucutan wort (wort stripping) | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pendinginan wort hemat energi | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pasteurisasi kilat | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Perawatan ketel pabrik minuman | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Kendali proses ketel pabrik minuman | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Perawatan steam trap pabrik minuman | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Perbaikan kebocoran uap | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pengembalian kondensat pabrik minuman | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Isolasi pipa uap pabrik minuman | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |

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
| Pemanfaatan panas pabrik pulp termomekanis | pulp dan kertas | retrofit | 21 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Pemanfaatan panas buang mesin kertas | pulp dan kertas | retrofit | 17,6 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Pemanfaatan panas gas buang reformer | amonia dan pupuk | retrofit | 3,5 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Pemanfaatan panas buang gas reformer untuk listrik | amonia dan pupuk | retrofit | 8,5 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |
| Pemanfaatan panas mesin cuci kontinu | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Pemanfaatan air pendingin mesin celup batch | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Pemanfaatan panas air bilas | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Penukar panas air limbah proses basah | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Ekonomiser gas buang ketel tekstil | tekstil | retrofit | – | 2010 | belum | [lbnl-tekstil](#lbnl-tekstil) |
| Pemanfaatan panas pasteurisasi | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pemanfaatan panas pencucian kemasan | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pemanfaatan panas gas buang ketel | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |
| Pemanfaatan uap blowdown ketel | makanan dan minuman | retrofit | – | 2003 | belum | [lbnl-bir](#lbnl-bir) |

### Bahan bakar rendah karbon

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Bahan bakar limbah untuk sinter | baja | retrofit | 0,29 USD/(t/tahun) | 2008 | ya | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Ketel uap biomassa | utilitas umum | pengganti | 765,437 EUR/kW | 2025 | ya | [dea](#dea) |
| Pembakaran langsung biomassa padat | utilitas umum | pengganti | 278,55 EUR/kW | 2025 | ya | [dea](#dea) |
| Kogenerasi biomassa | utilitas umum | pengganti | 4.597,92 EUR/kW | 2025 | ya | [dea](#dea) |
| Kogenerasi limbah | utilitas umum | pengganti | 11.146 EUR/kW | 2025 | ya | [dea](#dea) |
| Pengolahan air limbah anaerobik dengan pemanfaatan metana | pulp dan kertas | retrofit | 3,72 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Pemanfaatan lumpur sebagai bahan bakar | pulp dan kertas | retrofit | 1,26 USD/(t/tahun) | 2010 | ya | [lbnl-kertas](#lbnl-kertas) |
| Tungku pembakaran unggun fluida tiga limbah | amonia dan pupuk | retrofit | 65 CNY/(t/tahun) | 2012 | belum | [lbnl-amonia](#lbnl-amonia) |

### CCS/CCUS

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Penangkapan CO2 pascabakar kiln semen | semen | penangkap | 3.520.537 EUR/(t CO2/jam) | 2025 | ya | [dea](#dea) |
| Penangkapan CO2 kiln semen, data Amerika Serikat | semen | penangkap | 3.253.639 USD/(t CO2/jam) | 2025 | ya | [npc](#npc) |
| Penangkapan CO2 pascabakar ketel besar | utilitas umum | penangkap | 3.143.337 EUR/(t CO2/jam) | 2025 | ya | [dea](#dea) |
| Penangkapan CO2 pabrik amonia | amonia dan pupuk | penangkap | 1.169.011 USD/(t CO2/jam) | 2025 | ya | [npc](#npc) |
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

### Pengurangan gas proses

| Teknologi | Industri | Pemasangan | Investasi | Harga tahun | Siap | Sumber |
|---|---|---|---|---|---|---|
| Pengurangan N2O primer (katalis oksidasi amonia) | amonia dan pupuk | retrofit | – | 2010 | belum | [epa-nitrat](#epa-nitrat) |
| Katalis dekomposisi N2O sekunder | amonia dan pupuk | retrofit | – | 2010 | belum | [epa-nitrat](#epa-nitrat) |
| Reaktor katalitik N2O tersier | amonia dan pupuk | retrofit | – | 2010 | belum | [epa-nitrat](#epa-nitrat) |
| Reduksi katalitik non-selektif (NSCR) | amonia dan pupuk | retrofit | – | 2010 | belum | [epa-nitrat](#epa-nitrat) |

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
| <a id="lbnl-kertas"></a>`lbnl-kertas` | [Lawrence Berkeley National Laboratory, LBNL-6107E (2013), Analysis of Energy-Efficiency Opportunities for the Pulp and Paper Industry in China](https://www.osti.gov/servlets/purl/1172119) | Tiongkok | Laporan lembaga riset pemerintah Amerika Serikat; angkanya dikutip satu per satu |
| <a id="lbnl-amonia"></a>`lbnl-amonia` | [Lawrence Berkeley National Laboratory, LBNL-183064 (2015), potensi efisiensi energi dan pengurangan CO2 industri amonia Tiongkok](https://eta-publications.lbl.gov/sites/default/files/lbnl-183064.pdf) | Tiongkok | Laporan lembaga riset pemerintah Amerika Serikat; angkanya dikutip satu per satu |
| <a id="epa-nitrat"></a>`epa-nitrat` | [US EPA (2010), Available and Emerging Technologies for Reducing Greenhouse Gas Emissions from the Nitric Acid Production Industry](https://19january2021snapshot.epa.gov/sites/static/files/2015-12/documents/nitricacid.pdf) | Amerika Serikat | Dokumen pemerintah Amerika Serikat |
| <a id="lbnl-tekstil"></a>`lbnl-tekstil` | [Lawrence Berkeley National Laboratory, LBNL-3970E (2010), Energy-Efficiency Improvement Opportunities for the Textile Industry](https://www.osti.gov/servlets/purl/991751-BePVH5/) | Dunia | Laporan lembaga riset pemerintah Amerika Serikat; angkanya dikutip satu per satu |
| <a id="lbnl-bir"></a>`lbnl-bir` | [Lawrence Berkeley National Laboratory, LBNL-50934 (2003), Energy Efficiency Improvement and Cost Saving Opportunities for Breweries](https://www.energystar.gov/sites/default/files/buildings/tools/LBNL-50934.pdf) | Amerika Serikat | Laporan lembaga riset pemerintah Amerika Serikat; angkanya dikutip satu per satu |

<!-- akhir -->
