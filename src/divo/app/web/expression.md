# Expression

Isi sel dengan rumus, bukan hanya angka.

## Saya ingin…

| Saya ingin… | Tulis | Fungsi |
|---|---|---|
| menulis pertumbuhan tetap per tahun | `Growth(3%)` | [Growth](#growth) |
| mengganti laju pertumbuhan di tahun tertentu | `Growth(3%, 2035, 1%)` | [Growth](#growth) |
| mengikuti pertumbuhan PDB | `GrowthAs([PDB])` | [GrowthAs](#growthas) |
| naik bertahap ke target | `Interp(2030, 50, 2050, 80)` | [Interp](#interp) |
| berganti sekaligus di tahun tertentu | `Step(2030, 50, 2040, 80)` | [Step](#step) |
| meneruskan tren data lama | `LinForecast(2018, 90, 2020, 96, 2023, 105)` | [LinForecast](#linforecast) |
| lebih rendah 10% dari skenario acuan | `BaselineValue * 0.9` | [BaselineValue](#baselinevalue) |
| mengisi pangsa yang tersisa sampai 100% | `Remainder(100)` | [Remainder](#remainder) |
| memakai nilai yang berbeda sebelum dan sesudah 2030 | `If(Year < 2030, 10, 20)` | [If](#if) |
| memakai angka dari cabang lain | `[Kiln baru:Investasi] * 0.9` | [Merujuk cabang lain](#merujuk-cabang-lain) |
| mengubah satuan | `250 * ConvUnits(GWh, GJ)` | [ConvUnits](#convunits) |
| mengambil angka dari Excel | `Excel(data.xlsx, Sheet1!B2)` | [Excel](#excel) |
| menahan nilai di antara dua batas | `Constrain([PDB], 0, 150)` | [Constrain](#constrain) |

Klik tombol fx di atas tabel untuk memilih fungsi, mengisi isiannya, dan melihat grafiknya sebelum disimpan. Saat mengetik, Divo menyarankan nama fungsi dan cabang; tekan Tab untuk memakainya. Tekan F1 di sel yang berisi fungsi untuk membuka halaman fungsi itu.

## Cara menulis rumus

- Hitungan: `+ - * / ^`, kurung, dan persen. `5%` sama dengan 0.05.
- Perbandingan: `=  <>  <  >  <=  >=`, digabung dengan And, Or, dan Not.
- Desimal ditulis dengan titik dan isian dipisah koma: `Interp(2030, 50.5)`. Bila Anda memisahkan isian dengan titik koma, desimalnya boleh koma: `Interp(2030; 50,5)`.
- Year adalah tahun yang sedang dihitung. BaseYear, FirstScenarioYear, LastHistoricalYear, dan EndYear juga bisa dipakai.
- Huruf besar dan kecil dianggap sama. Tanda = di depan tidak wajib.
- `tumbuh 2%` dan rumus dari Divo v1.0 tetap berarti sama.

### Nilai tahun dasar

Di skenario, Interp, Step, Smooth, Growth, dan GrowthAs selalu berangkat dari nilai tahun dasar di Data dasar. Anda tidak perlu menulisnya, dan pasangan untuk tahun dasar atau sebelumnya diabaikan. Tahun historis selalu dibaca dari Data dasar.

Di Data dasar belum ada titik awal, jadi titik-titiknya dipakai apa adanya. Growth, BaselineValue, dan ScenarioValue hanya bisa dipakai di skenario.

### Merujuk cabang lain

Tulis nama cabang, titik dua, lalu variabelnya: `Kiln baru:Investasi`. Divo memberinya kurung siku dan satuan: `[Kiln baru:Investasi, USD/t]`.

- Asumsi cukup namanya: `[Harga karbon]`.
- Variabel yang punya rincian ditulis dengan rinciannya: `[Kiln baru:Pemakaian:Listrik]`.
- Nama cabang saja berarti variabel yang sama di cabang itu.
- Satuan sesudah koma boleh diganti; nilainya ikut dikonversi.
- Bila cabangnya berganti nama, rumusnya ikut berubah. Cabang yang masih dipakai rumus tidak bisa dihapus.
- Rumus yang akhirnya membaca dirinya sendiri ditolak, dan Divo menyebut urutan cabangnya.

```coba
[Kiln baru:Investasi] * 0.5
2025: 40 | 2026: 99 | 2030: 95 | 2040: 85 | 2050: 75
```

### Kotak latihan

Setiap contoh punya tombol Coba. Contohnya dihitung di proyek latihan kecil yang terpisah, jadi proyek Anda tidak berubah. Rumusnya berada di skenario Kebijakan, dengan nilai tahun dasar 40.

| Isi proyek latihan | Nilai |
|---|---|
| Latihan, di skenario Acuan | 40 di 2025, naik lurus ke 90 di 2050 |
| Tetangganya: Bagian gas | 35 |
| Tetangganya: Bagian biomassa | 25 di 2025, naik lurus ke 50 di 2050 |
| PDB | 100 di 2025, naik lurus ke 200 di 2050 |
| Harga karbon | 0 di 2025, naik lurus ke 50 di 2050 |
| Produksi pabrik A | 30 |
| Produksi pabrik B | 70 di 2025, naik lurus ke 120 di 2050 |
| Data lama | 50 di 2020, 56 di 2022, 65 di 2025 |
| Investasi Kiln baru | 200 di 2025, turun lurus ke 150 di 2050 |
| Harga Listrik | 80 di 2025, naik lurus ke 130 di 2050 |

## Pertumbuhan

- [Growth](#growth): Tumbuh dari nilai tahun dasar dengan laju tetap, atau laju yang berganti di tahun tertentu.
- [GrowthAs](#growthas): Tumbuh secepat variabel lain, misalnya permintaan yang mengikuti PDB.

### Growth

Nilai tumbuh setiap tahun dari nilai tahun dasar dengan persentase tetap. Lajunya boleh berganti di tahun tertentu.

```
Growth(laju, tahun mulai, laju baru, …)
```

```coba
Growth(3%)
2025: 40 | 2026: 41.2 | 2030: 46.371 | 2040: 62.3187 | 2050: 83.7511
```

```coba
Growth(3%, 2035, 1%)
2025: 40 | 2026: 41.2 | 2030: 46.371 | 2040: 55.4017 | 2050: 61.198
```

Kesalahan yang sering terjadi:

- Menulis `Growth(3)`. Artinya 300% per tahun. Tulis `Growth(3%)`.
- Memakainya di Data dasar. Di sana belum ada tahun dasar untuk titik awal, jadi Divo menolaknya. Isi tahun dasarnya di Data dasar, lalu tulis Growth di skenario.

### GrowthAs

Tumbuh secepat variabel lain. Cocok untuk permintaan yang mengikuti PDB atau jumlah penduduk. Dengan elastisitas 0.8, kenaikan PDB 1% menaikkan nilainya sekitar 0,8%.

```
GrowthAs(cabang dan variabelnya, elastisitas)
```

```coba
GrowthAs([PDB])
2025: 40 | 2026: 41.6 | 2030: 48 | 2040: 64 | 2050: 80
```

```coba
GrowthAs([PDB], 0.8)
2025: 40 | 2026: 41.275 | 2030: 46.2812 | 2040: 58.2581 | 2050: 69.644
```

Kesalahan yang sering terjadi:

- Mengira nilainya menjadi sama dengan rujukannya. Yang diikuti hanya lajunya; titik awalnya tetap nilai tahun dasar sel ini.

## Deret waktu

- [Interp](#interp): Garis lurus dari nilai tahun dasar ke nilai yang Anda tulis untuk tahun tertentu.
- [Step](#step): Berganti nilai sekaligus di tahun yang ditulis, lalu tetap sampai pergantian berikutnya.
- [Smooth](#smooth): Kurva mulus lewat titik-titik yang ditulis. Butuh paling sedikit tiga titik.
- [Data](#data): Data per tahun apa adanya. Tahun yang tidak ditulis bernilai nol.

### Interp

Garis lurus dari nilai tahun dasar ke target yang Anda tulis, lalu dari target ke target berikutnya. Sesudah tahun terakhir nilainya tetap, atau tumbuh dengan laju yang ditulis paling belakang.

```
Interp(tahun, nilai, tahun, nilai, …, laju sesudahnya)
```

```coba
Interp(2030, 50, 2050, 80)
2025: 40 | 2026: 42 | 2030: 50 | 2040: 65 | 2050: 80
```

```coba
Interp(2030, 50, 2040, 60, 1%)
2025: 40 | 2026: 42 | 2030: 50 | 2040: 60 | 2050: 66.2773
```

Kesalahan yang sering terjadi:

- Menulis nilai tahun dasar di skenario. Nilai itu diabaikan, karena Interp selalu berangkat dari Data dasar.
- Menulis `50%` di sel yang satuannya sudah %. Tulis 50 saja.
- Memakainya di dalam rumus lain tanpa titik awal. Tulis `Interp(BaseYear, BaseYearValue, 2030, 50) * 2`.

### Step

Nilai berganti sekaligus di tahun yang ditulis, lalu tetap sampai pergantian berikutnya. Cocok untuk aturan yang mulai berlaku di tahun tertentu.

```
Step(tahun, nilai, tahun, nilai, …)
```

```coba
Step(2030, 50, 2040, 80)
2025: 40 | 2026: 40 | 2030: 50 | 2040: 80 | 2050: 80
```

Kesalahan yang sering terjadi:

- Mengharapkan kenaikan bertahap. Untuk itu pakai [Interp](#interp).

### Smooth

Kurva mulus lewat titik-titik yang ditulis dan nilai tahun dasar. Bila titiknya lebih dari lima, kurvanya mendekati titik-titik itu dan tidak selalu tepat melewatinya. Sesudah titik terakhir nilainya tetap.

```
Smooth(tahun, nilai, tahun, nilai, …)
```

```coba
Smooth(2035, 65, 2050, 80)
2025: 40 | 2026: 43.04 | 2030: 54 | 2040: 73 | 2050: 80
```

Kesalahan yang sering terjadi:

- Memakai titik yang naik turun tajam. Kurvanya bisa melewati nilai tertinggi yang Anda tulis. Periksa grafiknya, atau pakai [Interp](#interp).

### Data

Data per tahun apa adanya. Tahun yang tidak ditulis bernilai nol, bukan garis lurus.

```
Data(tahun, nilai, tahun, nilai, …)
```

```coba
Data(2030, 50, 2050, 80)
2025: 40 | 2026: 0 | 2030: 50 | 2040: 0 | 2050: 80
```

Kesalahan yang sering terjadi:

- Memakainya untuk target. Tahun di antaranya menjadi nol. Pakai [Interp](#interp).

## Proyeksi data lama

- [LinForecast](#linforecast): Garis tren lurus dari data lama.
- [ExpForecast](#expforecast): Tren yang tumbuh dengan persentase tetap, dari data lama.
- [LogisticForecast](#logisticforecast): Tren berbentuk huruf S dari data lama. Butuh paling sedikit empat titik.

### LinForecast

Meneruskan data lama dengan garis tren lurus. Garisnya dihitung dengan regresi, jadi tidak selalu melewati titik terakhir.

```
LinForecast(tahun, nilai, tahun, nilai, …)
```

```coba
LinForecast(2018, 90, 2020, 96, 2023, 105)
2025: 40 | 2026: 114 | 2030: 126 | 2040: 156 | 2050: 186
```

```coba
LinForecast([Data lama])
2025: 40 | 2026: 68 | 2030: 80 | 2040: 110 | 2050: 140
```

Kesalahan yang sering terjadi:

- Mengira garisnya berangkat dari nilai tahun dasar. Bila data lamanya berbeda dari nilai tahun dasar, ada lompatan di tahun skenario pertama.

### ExpForecast

Meneruskan data lama dengan pertumbuhan persentase tetap yang paling cocok dengan data itu.

```
ExpForecast(tahun, nilai, tahun, nilai, …)
```

```coba
ExpForecast(2018, 90, 2020, 96, 2023, 105)
2025: 40 | 2026: 115.236 | 2030: 130.321 | 2040: 177.247 | 2050: 241.07
```

Kesalahan yang sering terjadi:

- Memakainya untuk jangka panjang tanpa melihat hasilnya. Pertumbuhan tetap menjadi sangat besar dalam 25 tahun.
- Memasukkan nilai nol. Semua nilainya harus lebih dari nol.

### LogisticForecast

Tren berbentuk huruf S: lambat, cepat, lalu mendatar. Cocok untuk teknologi yang pasarnya menjadi jenuh. Batas bawahnya nilai pertama dan batas atasnya nilai terakhir.

```
LogisticForecast(tahun, nilai, …), paling sedikit empat pasang
```

```coba
LogisticForecast(2010, 5, 2015, 15, 2020, 40, 2025, 60, 2030, 70)
2025: 40 | 2026: 62.8902 | 2030: 68.021 | 2040: 69.9326 | 2050: 69.9978
```

Kesalahan yang sering terjadi:

- Menulis data terakhir yang belum jenuh. Hasilnya tidak akan melewati nilai terakhir itu, jadi tulis batas jenuhnya sebagai pasangan terakhir.

## Nilai lain

- [BaseYearValue](#baseyearvalue): Nilai di tahun dasar, untuk sel ini atau variabel lain.
- [PrevYearValue](#prevyearvalue): Nilai tahun sebelumnya, untuk sel ini atau variabel lain.
- [Value](#value): Nilai sel ini atau variabel lain di satu tahun tertentu.
- [BaselineValue](#baselinevalue): Nilai di skenario acuan, yaitu skenario yang langsung berinduk ke Data dasar.
- [ScenarioValue](#scenariovalue): Nilai sel ini di skenario lain.

### BaseYearValue

Nilai di tahun dasar, untuk sel ini atau variabel lain.

```
BaseYearValue atau BaseYearValue(cabang dan variabelnya)
```

```coba
BaseYearValue * 1.5
2025: 40 | 2026: 60 | 2030: 60 | 2040: 60 | 2050: 60
```

```coba
40 * [PDB] / BaseYearValue([PDB])
2025: 40 | 2026: 41.6 | 2030: 48 | 2040: 64 | 2050: 80
```

Kesalahan yang sering terjadi:

- Memakainya sebelum tahun dasar diisi di Data dasar.

### PrevYearValue

Nilai tahun sebelumnya. Dipakai untuk rumus yang berjalan dari tahun ke tahun.

```
PrevYearValue atau PrevYearValue(cabang dan variabelnya)
```

```coba
PrevYearValue * 1.02 + 0.5
2025: 40 | 2026: 41.3 | 2030: 46.7653 | 2040: 62.4814 | 2050: 81.6394
```

Kesalahan yang sering terjadi:

- Menulis nama sel ini sendiri, misalnya `[Latihan] * 1.02`. Itu rujukan melingkar; pakai PrevYearValue.

### Value

Nilai sebuah variabel di satu tahun tertentu, sama untuk semua tahun.

```
Value(cabang dan variabelnya, tahun)
```

```coba
Value([PDB], 2030)
2025: 40 | 2026: 120 | 2030: 120 | 2040: 120 | 2050: 120
```

Kesalahan yang sering terjadi:

- Menulis tahun yang belum dihitung untuk sel ini sendiri, misalnya `Value(2040)`. Untuk sel sendiri, pakai tahun yang sudah lewat.

### BaselineValue

Nilai sel ini di skenario acuan, yaitu skenario yang langsung berinduk ke Data dasar. Bila acuannya berubah, rumus ini ikut berubah.

```
BaselineValue atau BaselineValue(cabang dan variabelnya)
```

```coba
BaselineValue * 0.9
2025: 40 | 2026: 37.8 | 2030: 45 | 2040: 63 | 2050: 81
```

```coba
BaselineValue * Interp(BaseYear, 1, 2050, 0.8)
2025: 40 | 2026: 41.664 | 2030: 48 | 2040: 61.6 | 2050: 72
```

Kesalahan yang sering terjadi:

- Memakainya di skenario acuan itu sendiri atau di Data dasar. Tidak ada acuan yang bisa dibaca di sana.

### ScenarioValue

Nilai sel ini di skenario lain yang Anda sebut.

```
ScenarioValue(nama skenario, tahun)
```

```coba
ScenarioValue(Acuan)
2025: 40 | 2026: 42 | 2030: 50 | 2040: 70 | 2050: 90
```

```coba
ScenarioValue(Acuan, 2030)
2025: 40 | 2026: 50 | 2030: 50 | 2040: 50 | 2050: 50
```

Kesalahan yang sering terjadi:

- Membuat dua skenario saling membaca. Divo menolaknya sebagai rujukan melingkar.

## Antar cabang

- [Remainder](#remainder): Sisa supaya jumlah sel ini dan tetangganya sama dengan total.
- [Sum](#sum): Jumlah semua tetangga, atau jumlah sebuah variabel sejak tahun dasar.
- [Share](#share): Pangsa sebuah variabel dari jumlahnya bersama tetangganya, dalam persen.
- [Parent](#parent): Nilai di cabang induknya, misalnya harga di aliran sebuah pemasok.

### Remainder

Sisa supaya sel ini dan semua tetangganya berjumlah tepat sebesar total. Cocok untuk pangsa yang harus berjumlah 100%.

```
Remainder(total)
```

```coba
Remainder(100)
2025: 40 | 2026: 39 | 2030: 35 | 2040: 25 | 2050: 15
```

Kesalahan yang sering terjadi:

- Memakainya di dua sel yang bertetangga. Cukup satu; yang lain diisi biasa.
- Lupa bahwa sisanya bisa negatif bila tetangganya sudah melebihi total. Periksa grafiknya.

### Sum

Tanpa isian: jumlah semua tetangga sel ini. Dengan rujukan: jumlah sebuah variabel dari tahun ke tahun, sejak tahun dasar sampai tahun yang dihitung.

```
Sum atau Sum(cabang dan variabelnya, tahun awal, tahun akhir)
```

```coba
Sum
2025: 40 | 2026: 61 | 2030: 65 | 2040: 75 | 2050: 85
```

```coba
Sum([PDB])
2025: 40 | 2026: 204 | 2030: 660 | 2040: 2080 | 2050: 3900
```

```coba
Sum([PDB], 2030)
2025: 40 | 2026: 660 | 2030: 660 | 2040: 660 | 2050: 660
```

Kesalahan yang sering terjadi:

- Menulis `Sum(10, 20)`. Untuk menjumlahkan angka, pakai tanda +.

### Share

Pangsa sebuah variabel, dalam persen, dari jumlahnya bersama semua tetangganya.

```
Share(cabang dan variabelnya)
```

```coba
Share([Produksi pabrik A])
2025: 40 | 2026: 29.4118 | 2030: 27.2727 | 2040: 23.0769 | 2050: 20
```

Kesalahan yang sering terjadi:

- Menghitung pangsa sel yang sekelompok dengan sel ini. Hasilnya melingkar, jadi Divo menolaknya.

### Parent

Nilai di cabang induk. Induk pemasok, batas, dan teknologi adalah alirannya; induk yang lain adalah proyek. Contoh ini memakai harga Kontrak PLTS, yang induknya Listrik.

```
Parent atau Parent(variabel)
```

```coba pemasok
Parent * 0.9
2025: 60 | 2026: 73.8 | 2030: 81 | 2040: 99 | 2050: 117
```

Kesalahan yang sering terjadi:

- Memakainya untuk variabel yang tidak dimiliki induknya. Tulis variabelnya di dalam kurung, atau pakai rujukan lengkap.

## Logika

- [If](#if): Memilih nilai menurut syarat.
- [And](#and): Benar bila semua syaratnya benar.
- [Or](#or): Benar bila salah satu syaratnya benar.
- [Not](#not): Membalik syarat.
- [Between](#between): Benar bila sebuah angka berada di antara dua batas.
- [Choose](#choose): Mengambil nilai ke-n dari sebuah daftar.
- [Lookup](#lookup): Membaca tabel: nilai yang bergantung pada variabel lain.

### If

Memilih nilai menurut syarat. Boleh berisi beberapa syarat; yang pertama benar dipakai.

```
If(syarat, nilai bila benar, nilai bila salah)
```

```coba
If(Year < 2030, 10, 20)
2025: 40 | 2026: 10 | 2030: 20 | 2040: 20 | 2050: 20
```

```coba
If(Year < 2030, 10, Year < 2040, 15, 20)
2025: 40 | 2026: 10 | 2030: 15 | 2040: 20 | 2050: 20
```

Kesalahan yang sering terjadi:

- Lupa nilai terakhir, yaitu nilai bila tidak ada syarat yang benar.

### And

Benar (1) bila semua syaratnya benar, selain itu 0. Dipakai di dalam If. Boleh juga ditulis di antara dua syarat.

```
And(syarat, syarat, …) atau syarat And syarat
```

```coba
If(And(Year >= 2030, Year < 2040), 1, 0)
2025: 40 | 2026: 0 | 2030: 1 | 2040: 0 | 2050: 0
```

```coba
If(Year >= 2030 And Year < 2040, 1, 0)
2025: 40 | 2026: 0 | 2030: 1 | 2040: 0 | 2050: 0
```

Kesalahan yang sering terjadi:

- Menulis `2030 <= Year < 2040`. Tulis dua syarat dan gabungkan dengan And.

### Or

Benar (1) bila paling sedikit satu syaratnya benar, selain itu 0.

```
Or(syarat, syarat, …) atau syarat Or syarat
```

```coba
If(Or(Year < 2030, Year >= 2045), 1, 0)
2025: 40 | 2026: 1 | 2030: 0 | 2040: 0 | 2050: 1
```

Kesalahan yang sering terjadi:

- Menulis `Year = 2030 Or 2035`. Tulis syaratnya lengkap: `Year = 2030 Or Year = 2035`.

### Not

Membalik syarat: yang benar menjadi 0, yang salah menjadi 1.

```
Not(syarat)
```

```coba
If(Not(Year < 2030), 1, 0)
2025: 40 | 2026: 0 | 2030: 1 | 2040: 1 | 2050: 1
```

Kesalahan yang sering terjadi:

- Memakainya padahal bisa ditulis langsung. `Year >= 2030` sama dengan contoh di atas.

### Between

Benar (1) bila sebuah angka berada di antara dua batas. Kedua batasnya ikut dihitung.

```
Between(angka, batas bawah, batas atas)
```

```coba
If(Between(Year, 2030, 2040), 1, 0)
2025: 40 | 2026: 0 | 2030: 1 | 2040: 1 | 2050: 0
```

Kesalahan yang sering terjadi:

- Menukar batasnya. Batas bawah ditulis lebih dulu.

### Choose

Mengambil nilai ke-n dari daftar. Berguna untuk memilih tingkat kebijakan dari satu asumsi.

```
Choose(urutan, nilai 1, nilai 2, …)
```

```coba
Choose(2, 10, 20, 30)
2025: 40 | 2026: 20 | 2030: 20 | 2040: 20 | 2050: 20
```

Kesalahan yang sering terjadi:

- Memulai urutan dari 0. Urutan pertama adalah 1. Urutan yang melebihi daftar memakai nilai terakhir.

### Lookup

Membaca tabel: hasilnya bergantung pada nilai variabel lain, bukan pada tahun. Linear mengambil garis lurus di antara dua titik; Step memakai titik terakhir yang sudah dilewati.

```
Lookup(Linear atau Step, angka, bila bernilai, hasilnya, …)
```

```coba
Lookup(Linear, [PDB], 100, 10, 200, 20)
2025: 40 | 2026: 10.4 | 2030: 12 | 2040: 16 | 2050: 20
```

```coba
Lookup(Step, [PDB], 100, 10, 150, 20)
2025: 40 | 2026: 10 | 2030: 10 | 2040: 20 | 2050: 20
```

Kesalahan yang sering terjadi:

- Menulis tabelnya tidak berurutan. Angka pencariannya harus naik dari kecil ke besar.

## Hitungan

- [Min](#min): Angka terkecil.
- [Max](#max): Angka terbesar.
- [Constrain](#constrain): Menahan angka di antara dua batas.
- [Abs](#abs): Angka tanpa tanda minus.
- [Round](#round): Membulatkan ke bilangan bulat, atau ke pangkat sepuluh yang dipilih.
- [Floor](#floor): Membulatkan ke bawah.
- [Ceil](#ceil): Membulatkan ke atas.
- [Int](#int): Membuang angka di belakang koma.
- [Sqrt](#sqrt): Akar kuadrat.
- [Ln](#ln): Logaritma natural.
- [Log](#log): Logaritma basis 10.
- [Exp](#exp): Bilangan e dipangkatkan.

### Min

Angka terkecil di antara isiannya. Dipakai untuk memberi batas atas.

```
Min(angka, angka, …)
```

```coba
Min([PDB], 150)
2025: 40 | 2026: 104 | 2030: 120 | 2040: 150 | 2050: 150
```

Kesalahan yang sering terjadi:

- Tertukar dengan Max. Untuk batas atas pakai Min, untuk batas bawah pakai Max.

### Max

Angka terbesar di antara isiannya. Dipakai untuk memberi batas bawah.

```
Max(angka, angka, …)
```

```coba
Max([PDB], 150)
2025: 40 | 2026: 150 | 2030: 150 | 2040: 160 | 2050: 200
```

Kesalahan yang sering terjadi:

- Tertukar dengan Min. Untuk batas bawah pakai Max.

### Constrain

Menahan angka di antara dua batas. Dengan satu batas saja, angkanya ditahan di antara minus batas itu dan batas itu.

```
Constrain(angka, batas bawah, batas atas)
```

```coba
Constrain([PDB], 0, 150)
2025: 40 | 2026: 104 | 2030: 120 | 2040: 150 | 2050: 150
```

Kesalahan yang sering terjadi:

- Memakainya untuk menutupi data yang salah. Perbaiki dulu datanya.

### Abs

Angka tanpa tanda minus.

```
Abs(angka)
```

```coba
Abs([Harga karbon] - 30)
2025: 40 | 2026: 28 | 2030: 20 | 2040: 0 | 2050: 20
```

Kesalahan yang sering terjadi:

- Memakainya untuk biaya yang negatif. Penghematan akan berubah menjadi biaya.

### Round

Membulatkan angka. Isian kedua adalah pangkat sepuluh: -2 berarti dua angka di belakang koma, 3 berarti ribuan. Tanpa isian kedua, dibulatkan ke bilangan bulat; bila tepat di tengah, ke bilangan genap.

```
Round(angka, pangkat sepuluh)
```

```coba
Round([PDB] / 7, -1)
2025: 40 | 2026: 14.9 | 2030: 17.1 | 2040: 22.9 | 2050: 28.6
```

```coba
Round([PDB], 1)
2025: 40 | 2026: 100 | 2030: 120 | 2040: 160 | 2050: 200
```

Kesalahan yang sering terjadi:

- Menulis 2 untuk dua angka di belakang koma, seperti di Excel. Di sini tandanya terbalik: tulis -2.

### Floor

Membulatkan ke bawah.

```
Floor(angka)
```

```coba
Floor([PDB] / 30)
2025: 40 | 2026: 3 | 2030: 4 | 2040: 5 | 2050: 6
```

Kesalahan yang sering terjadi:

- Memakainya untuk membuang desimal angka negatif. `Floor(-2.2)` menjadi -3; pakai [Int](#int).

### Ceil

Membulatkan ke atas. Cocok untuk jumlah unit yang harus utuh.

```
Ceil(angka)
```

```coba
Ceil([PDB] / 30)
2025: 40 | 2026: 4 | 2030: 4 | 2040: 6 | 2050: 7
```

Kesalahan yang sering terjadi:

- Membulatkan terlalu awal. Bulatkan hasil akhirnya, bukan setiap langkah.

### Int

Membuang angka di belakang koma, ke arah nol.

```
Int(angka)
```

```coba
Int([PDB] / 30)
2025: 40 | 2026: 3 | 2030: 4 | 2040: 5 | 2050: 6
```

Kesalahan yang sering terjadi:

- Mengira Int membulatkan ke yang terdekat. Untuk itu pakai [Round](#round).

### Sqrt

Akar kuadrat.

```
Sqrt(angka)
```

```coba
10 * Sqrt([PDB] / 100)
2025: 40 | 2026: 10.198 | 2030: 10.9545 | 2040: 12.6491 | 2050: 14.1421
```

Kesalahan yang sering terjadi:

- Memberinya angka negatif. Hasilnya tidak ada, jadi Divo menolaknya.

### Ln

Logaritma natural, kebalikan dari Exp.

```
Ln(angka)
```

```coba
100 * Ln([PDB] / 100)
2025: 40 | 2026: 3.92207 | 2030: 18.2322 | 2040: 47.0004 | 2050: 69.3147
```

Kesalahan yang sering terjadi:

- Tertukar dengan [Log](#log), yang basisnya 10.

### Log

Logaritma basis 10.

```
Log(angka)
```

```coba
Log([PDB])
2025: 40 | 2026: 2.01703 | 2030: 2.07918 | 2040: 2.20412 | 2050: 2.30103
```

Kesalahan yang sering terjadi:

- Tertukar dengan [Ln](#ln). Di bahasa pemrograman, log sering berarti logaritma natural.

### Exp

Bilangan e (2,718…) dipangkatkan. Dipakai untuk pertumbuhan atau penyusutan yang terus-menerus.

```
Exp(angka)
```

```coba
40 * Exp(-0.05 * (Year - BaseYear))
2025: 40 | 2026: 38.0492 | 2030: 31.152 | 2040: 18.8947 | 2050: 11.4602
```

Kesalahan yang sering terjadi:

- Memasukkan angka besar. `Exp(1000)` terlalu besar untuk dihitung.

## Satuan dan file

- [ConvUnits](#convunits): Pengali untuk mengubah satu satuan ke satuan lain.
- [Excel](#excel): Membaca satu sel dari berkas Excel. Divo menyimpan salinannya di proyek.

### ConvUnits

Pengali untuk mengubah satu satuan ke satuan lain. Mata uang dihitung dengan kurs proyek.

```
ConvUnits(dari satuan, ke satuan)
```

```coba
250 * ConvUnits(GWh, GJ)
2025: 40 | 2026: 900000 | 2030: 900000 | 2040: 900000 | 2050: 900000
```

Kesalahan yang sering terjadi:

- Mengubah satuan rujukan dengan ConvUnits padahal bisa langsung: `[Kiln baru:Investasi, USD/kg]`.

### Excel

Membaca satu sel dari berkas Excel. Divo menyimpan salinan nilainya di proyek, jadi proyek tetap bisa dihitung di laptop lain. Interp, Step, Smooth, Data, dan fungsi tren juga bisa membaca tahun dan nilainya dari rentang Excel.

```
Excel(nama berkas, sel)
```

```coba
Excel(data.xlsx, Sheet1!B2)
2025: 40 | 2026: 50 | 2030: 50 | 2040: 50 | 2050: 50
```

```coba
Interp(data.xlsx, Sheet1!A2:B4)
2025: 40 | 2026: 42 | 2030: 50 | 2040: 65 | 2050: 80
```

Kesalahan yang sering terjadi:

- Mengira nilainya ikut berubah sendiri. Setelah mengubah berkas Excel, pilih Berkas, lalu Perbarui dari Excel.
- Menaruh berkasnya di folder lain. Nama berkas saja dicari di folder proyek; untuk folder lain, tulis alamat lengkapnya.
