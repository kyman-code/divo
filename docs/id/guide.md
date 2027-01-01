# Panduan Divo

<!-- Dibuat oleh tools/dokumen.py dari src/divo/app/web/panduan.md -->

*Halaman ini sama dengan bantuan di dalam aplikasi (tekan F1).*

Tekan F1 di aplikasi untuk membuka bagian yang sesuai dengan layar yang sedang dipakai. Baru pertama kali? Mulai dari [tutorial](tutorial.md).

## Halaman awal

Mulai dari **Proyek baru**, **Buka proyek**, atau **Mulai dari Excel**, yang membaca template yang sudah diisi. Template kosong dibuat dengan mengekspor proyek baru.

**Jelajahi contoh** menampilkan hasil hitung Divo untuk setiap proyek contoh: semen, baja, pasokan dan permintaan, pulp dan kertas, amonia dan pupuk, tekstil, serta makanan dan minuman. Pilih skenario, lalu geser tahunnya atau tekan **Putar**; pabrik dan grafiknya ikut berubah. **Buka contoh ini** membuka proyeknya dengan skenario itu terpilih. Mengubah contoh tidak merusaknya: setiap kali dibuka, contoh kembali ke isi awal.

**Pekerjaan yang belum disimpan** muncul bila aplikasi tertutup sebelum Anda menyimpan. Tekan **Pulihkan** untuk melanjutkannya.

Baru pertama kali memakai Divo? Ikuti [tutorial](tutorial.md), sekitar satu setengah jam.

## Data

Pilih cabang di pohon sebelah kiri, lalu isi datanya di tabel. Setiap baris satu data; kolomnya cara mengisi, nilai, satuan, dan tahun.

| Warna | Arti |
|---|---|
| Biru | Diisi di skenario yang sedang dipilih |
| Hitam | Mengikuti skenario induk |
| Abu-abu | Dihitung dari isian lain, atau nilai bawaan |
| Kuning | Berbeda dari induknya |

- Pilih dulu **Skenario** di baris tombol. Data yang sama untuk semua skenario diisi di **Data dasar**.
- **Tambah baris** menambah pemakaian energi, hasil samping, campuran bahan bakar, kapasitas yang sudah ada, atau retrofit.
- **Susunan** mengatur kelompok data: tab bertumpuk, satu baris, atau daftar. **Variabel** menyembunyikan data yang tidak Anda perlukan; yang disembunyikan tetap dihitung.
- Panel **Properti** menjelaskan sel yang dipilih dan dari mana nilainya.
- Klik kanan di tabel atau di pohon untuk pilihan lain.

Kolom **Peran** menyebut siapa yang menentukan angkanya di mode skenario yang dipilih:

| Peran | Arti |
|---|---|
| Anda isi | Angkanya dipakai apa adanya |
| Batas | Wajib dipenuhi solver. Pada mode accounting hanya diperiksa |
| Dihitung optimasi | Diisi solver. Baris ini tidak bisa diketik; untuk membatasinya, tambahkan batas |

Setelah dihitung, pangsa hasil optimasi tampil di baris itu dan tepat di bawah batasnya. Rencana yang tidak dipakai mode optimasi disembunyikan, tetapi nilainya tetap tersimpan.

Lihat juga: [mengisi angka](#mengisi-angka), [batas](#batas), [biaya dan teknologi](#biaya-dan-teknologi), [satuan](#satuan).

## Diagram

Diagram punya tiga tampilan. Dua yang pertama disusun otomatis dari data:

- **RES** (Reference Energy System) menggambar sistem energi: sumber, pemasok, energi final, permintaan, lalu produk. Setelah skenarionya dihitung, tebal garis mengikuti besar alirannya di tahun yang dipilih. Kotak berbingkai hijau dipilih solver; kotak putus-putus tidak dipakai di tahun itu.
- **Proses** menggambar susunan proses, teknologi, dan semua alirannya, termasuk bahan.
- **PFD** adalah gambar pabrik yang Anda susun sendiri dari daftar alat. Lihat [gambar pabrik](#gambar-pabrik).

Di RES dan Proses:

- Klik kotak teknologi atau garis aliran untuk membuka datanya.
- Klik kanan untuk menambah bagian baru.
- Kotak bertanda merah punya data yang salah.

Bila sebuah teknologi tidak tersambung, periksa produk utama dan pemakaiannya.

### Menggeser dan menyimpan gambar

- Seret kotak ke mana saja; garisnya mengikuti. Garis bantu muncul saat kotak sejajar dengan kotak lain. Tahan Alt untuk mengabaikannya.
- Pilih beberapa kotak dengan Shift+klik, atau tarik bingkai di tempat kosong, lalu seret salah satunya. Tombol panah menggeser sedikit demi sedikit.
- Letak kotak tersimpan di berkas proyek. **Rapikan otomatis** mengembalikan susunan bawaan, dan bisa diurungkan dengan Ctrl+Z.
- Ctrl dan roda tetikus memperbesar. Tahan Spasi lalu seret untuk menggeser kanvas.
- Tombol gambar di kanan atas menyimpan diagram sebagai PNG atau SVG, sesuai letak kotaknya di layar.

### Gambar pabrik

Tampilan PFD menunjukkan alat di pabrik dan aliran di antaranya, lalu memeriksa neraca massa dan energi setiap alat. Gambar ini tidak mengubah hasil hitungan. Contoh semen sudah berisi satu gambar.

1. Tekan **Buat gambar pabrik…**, lalu pilih industrinya. Isi awalnya bisa disusun dari proses di model, atau kosong.
2. Seret alat dari daftar di kiri ke kanvas. Klik ganda juga bisa.
3. Arahkan penunjuk ke alat, lalu seret salah satu titiknya ke alat lain untuk membuat garis aliran.
4. Klik garisnya, lalu isi massa atau energinya di panel kanan.

Angka di garis diisi dengan salah satu cara ini:

- **Dari hasil hitungan** mengambil aliran di model untuk skenario dan tahun yang tampil. Atur bagiannya bila hanya sebagian yang lewat garis itu.
- **Diketik** untuk angka dari pengukuran atau rancangan pabrik.
- **Rasio terhadap aliran lain**, misalnya 1,55 t udara untuk setiap t klinker.

Isi **Tautkan ke model** di panel kanan supaya alat menampilkan hasil proses atau teknologi itu. Alat yang tidak ditautkan tetap berguna sebagai gambar.

### Neraca alat

Divo menjumlahkan garis yang masuk dan yang keluar dari setiap alat. Selisihnya adalah masuk dikurangi kehilangan wajar dan keluar. Bila lebih besar daripada batas di pengaturan lembar (bawaannya 2%), alatnya merah dan selisihnya tertulis di bawah namanya.

- Neraca hanya diperiksa bila kedua sisinya terisi dan semua angkanya lengkap.
- Isi kehilangan yang wajar, misalnya panas yang hilang lewat dinding tungku.
- Matikan pemeriksaannya untuk alat yang alirannya memang tidak digambar semua. Di contoh semen, neraca energi kiln dimatikan karena panas reaksinya tidak digambar.
- **Neraca semua alat** menampilkan semuanya dalam satu tabel yang bisa disalin ke Excel.

### Daftar alat dan ikon sendiri

Daftar alat menyesuaikan industri di lembar itu. Paket pertama berisi alat untuk semen, baja, dan utilitas umum. Klik alat di gambar untuk melihat fungsinya, rentang pemakaian energinya bila ada sumbernya, dan LCT yang cocok.

Menu di sebelah kolom pencarian alat berisi:

- **Tambah alat sendiri…** untuk alat yang belum ada, dengan ikon dari daftar atau berkas SVG Anda.
- **Paket alat…** untuk memasang paket baru dari berkas, atau mengekspor alat tambahan Anda ke komputer lain.

Alat yang dipakai di gambar ikut tersimpan di berkas proyek, jadi gambarnya tetap utuh di komputer lain.

## Pasokan energi

Pohon data terbagi dua: **Permintaan** berisi proses dan teknologinya, **Pasokan energi** berisi asal listrik, uap, dan bahan bakar. Keduanya dihitung dalam satu optimasi.

Setiap energi yang punya harga sudah punya satu pemasok bernama **Beli**. Proyek lama karena itu tidak perlu diubah, dan hasilnya tetap sama. Untuk menambah, pilih energinya, lalu **Tambah pemasok**:

| Bentuk | Isian yang menentukan |
|---|---|
| Beli dari jaringan (PLN) | Harga, biaya beban, faktor beban, batas daya, faktor emisi |
| Kontrak listrik (PPA) | Harga, volume minimum dan maksimum, tahun mulai dan selesai, faktor emisi |
| Sertifikat (REC) | Harga per MWh dan volume maksimum |
| Pemasok lain | Harga dan volume maksimum. Solver memilih yang termurah |
| Pembangkit captive, boiler, pompa panas | Bahan bakar, efisiensi, investasi, umur, stok awal |
| PLTS atap | Faktor kapasitas, investasi, kapasitas maksimum atau luas atap, pangsa pasokan maksimum |

**Biaya beban** dibayar menurut daya tersambung, bukan pemakaian. Tulis tarifnya apa adanya, misalnya Rp/kVA/bulan.

- Daya tersambung = pembelian setahun / (8.760 jam × faktor beban).
- Bila **daya tersambung** diisi, sebesar itulah yang paling sedikit dibayar.
- Bila tarifnya per kVA, kalikan faktor beban dengan faktor daya.

PLTS dihitung per tahun. Kapasitasnya dibatasi **kapasitas maksimum**, atau **luas tersedia** dibagi **kebutuhan luas**. Listrik siang hari yang tidak terserap belum dihitung per jam, jadi batasi dengan **pangsa pasokan maksimum**.

Scope 2 dilaporkan dua kali, mengikuti Scope 2 Guidance dari GHG Protocol:

- **Scope 2 berbasis lokasi** memakai faktor emisi jaringan. Kontrak dan REC tidak mengubahnya.
- **Scope 2 berbasis pasar** memakai faktor emisi kontrak, dan REC menguranginya. REC paling banyak sebesar listrik yang dibeli.

Batas emisi yang memuat Scope 2 selalu menyebut basisnya; pilih di **Properti**. Basis untuk harga karbon dipilih di cabang proyek.

Pembangkit yang dulu ditaruh di proses bisa dipindahkan: klik kanan, lalu **Pindahkan ke modul Pasokan**. Hasil hitungannya tidak berubah, dan Divo tidak pernah memindahkannya sendiri.

Pembelian per pemasok, biayanya, daya tersambung, dan kedua basis Scope 2 ada di **Hasil** setelah modul ini dipakai.

## Skenario

Skenario menyimpan hanya data yang berbeda dari induknya. Mengubah induk ikut mengubah semua turunannya.

- **Tambah skenario** membuat turunan. **Gabungkan** memakai perubahan dari beberapa skenario sekaligus; bila bertabrakan, yang teratas dipakai.
- **Mode** menentukan cara menghitung: [optimasi atau accounting](#optimasi-dan-accounting).
- **Periode** (untuk mode optimasi) memilih [tahun demi tahun atau seluruh periode](#tahun-demi-tahun-atau-seluruh-periode).
- Bagian bawah layar membandingkan data dua skenario, beserta sebab perbedaannya.
- **Tindakan lain…** berisi salin, ganti nama, ubah induk, salin hasil menjadi accounting, dan hapus.

Tahun historis hanya diisi di Data dasar, supaya semua skenario berangkat dari keadaan yang sama.

## Banyak pabrik

Satu proyek bisa memuat beberapa pabrik. Buka menu **Model**, **Tambah pabrik…**, beri nama pabrik yang sekarang dan pabrik barunya. Pabrik baru mula-mula sama persis dengan pabrik pertama.

- **Pabrik** di bilah atas memilih pabrik yang sedang diisi atau dilihat. Yang Anda ubah saat satu pabrik dipilih hanya berlaku di pabrik itu, kecuali data bersama: pengaturan proyek selain harga karbon, dan batas gabungan.
- Data yang tidak diubah mengikuti pabrik pertama. Mengubah pabrik pertama ikut mengubah pabrik lain di data yang belum mereka isi sendiri. Harga juga begitu: bisa diisi khusus untuk satu pabrik. Daftar skenarionya sama untuk semua pabrik.
- Baris bertanda **khusus** sudah berbeda dari pabrik pertama. Klik kanan, **Ikuti pabrik pertama**, untuk membuang bedanya. Di pilihan **Semua**, tanda **beda** menyebut pabrik mana yang mengisinya sendiri.
- Kapasitas yang sudah ada disimpan utuh per pabrik. Begitu satu tahun pemasangan diubah di sebuah pabrik, pabrik itu menyimpan semua tahun pemasangan teknologi tersebut, dan perubahan di pabrik pertama untuk data itu tidak lagi ikut. Di Excel atau CSV, tulis semua tahun pemasangan pabrik itu.
- Batas emisi dan anggaran karbon punya sifat **Cakupan pabrik**. **Tiap pabrik** berarti angka yang sama berlaku di masing-masing pabrik, kecuali pabrik itu mengisi angkanya sendiri. **Gabungan semua pabrik** berarti satu angka untuk jumlah seluruh pabrik, dan emisinya diturunkan di pabrik yang paling murah.
- Di Hasil, **Semua pabrik** menampilkan jumlahnya. Pilih pecahan **Pabrik** pada grafik untuk membandingkan jalur antarpabrik. Kurva abatement, pilihan teknologi, dan kalibrasi butuh satu pabrik, jadi pilih dulu pabriknya.
- Laporan dan PowerPoint untuk semua pabrik memuat total, perbandingan antarpabrik, dan kurva abatement tiap pabrik. Bila satu pabrik dipilih, isinya pabrik itu saja.
- Di Excel dan CSV muncul kolom **Pabrik**. Kosong berarti berlaku di semua pabrik yang tidak mengisinya sendiri.

Menghapus pabrik membuang isian khususnya, dan bisa diurungkan. Pabrik pertama tidak bisa dihapus. Antarpabrik tidak ada aliran bahan, misalnya klinker yang dikirim ke pabrik lain.

Proyek berisi lebih dari satu pabrik hanya bisa dibuka Divo 2.0 ke atas. Sebelum menulisnya, Divo menyimpan salinan berkas aslinya di folder yang sama. Proyek satu pabrik tidak berubah bentuknya.

## Stok

Kapasitas setiap teknologi menurut tahun pasangnya. Pilih satu teknologi, atau semua teknologi untuk satu produk, lalu geser tahunnya.

- Grafik menampilkan aset lama yang tersisa, tambahan baru, dan garis kapasitas yang dibutuhkan.
- Tabel pertama menampilkan umur, sisa umur, dan tahun pensiun setiap angkatan. Tabel kedua merangkumnya per tahun.

**Cara pergantian** dipilih untuk setiap teknologi:

| Cara | Yang terjadi |
|---|---|
| Menunggu umurnya habis | Bawaan. Aset pensiun saat umurnya habis |
| Boleh dipensiunkan lebih awal | Aset boleh berhenti sebelum umurnya habis. Sisa cicilannya tetap dibayar |
| Umurnya boleh diperpanjang dengan biaya | Aset yang umurnya habis boleh dipakai lagi, satu kali, selama masa perpanjangan |

Pada mode optimasi, solver yang memutuskan jumlahnya. Pada mode accounting, Anda mengisinya di **Rencana analis**.

Pada periode tahun demi tahun, pensiun dini dinilai dari penghematan tahun itu saja: biaya operasi tetap yang tidak perlu dibayar lagi dan biaya operasi yang lebih murah, dibanding cicilan penggantinya. Sisa umur aset tidak ikut ditimbang. Pada [seluruh periode](#tahun-demi-tahun-atau-seluruh-periode), penghematan di semua tahun yang tersisa dalam masa simulasi ikut ditimbang.

## Perhitungan

**Ringkasan persoalan** menampilkan apa yang diminimalkan, keputusan yang diambil solver, dan batas yang berlaku di skenario itu. Setelah dihitung, setiap batas diberi keterangan: menahan solver, tidak menahan, atau dilanggar beserta tahunnya.

**Hitung yang berubah** (F9) melewati skenario yang datanya belum berubah sejak dihitung. **Hitung ulang semua** menghitung semuanya.

Selama menghitung, Anda tetap bisa memakai layar lain atau menekan **Hentikan**.

| Status | Arti |
|---|---|
| Selesai | Semua batas terpenuhi |
| Melanggar batas | Batasnya mustahil dipenuhi. Tahun, batas, dan kekurangannya disebutkan |
| Data salah | Belum bisa dihitung. Klik pesannya untuk membuka datanya |

**Riwayat perhitungan** menampilkan semua perhitungan yang tersimpan di berkas proyek beserta pesannya.

## Hasil

Pilih jenis tampilan di baris tab, lalu atur skenario, tahun, dan satuannya. **Pilihan lain** berisi saringan dan bentuk tampilan.

- **Ke dasbor** menyimpan tampilan beserta pengaturannya.
- **Ekspor…** menulis tabel ke Excel atau CSV, gambar ke PNG atau SVG, atau satu tampilan ke PowerPoint.
- **Catatan tahun…** menandai tahun penting pada grafik per tahun, misalnya awal kebijakan atau tahun target. Tulis satu baris satu catatan, tahun lalu teksnya. Garisnya muncul di layar, laporan, dan PowerPoint, dan tersimpan di proyek.
- Bila ada pesan bahwa hasil tidak sesuai lagi dengan data terakhir, tekan F9.

### Grafik

**Tampilkan** memilih besarannya, **Pecah menurut** memilih rinciannya. Pilih **Skenario** untuk membandingkan semua skenario dalam satu grafik.

Di **Pilihan lain** Anda bisa menampilkan selisih terhadap acuan, menyaring proses atau teknologi, dan membatasi tahun.

Biaya dirinci dengan pembagian yang sama dengan isiannya, misalnya cicilan alat, operasi tetap, dan pembongkaran. **Kapasitas pensiun**, **Umur rata-rata aset**, dan **Sisa nilai aset yang dipensiunkan dini** menampilkan pergantian aset.

**Variabel sendiri…** membuat besaran baru dari hasil, misalnya emisi per ton produk. Rumusnya tidak memengaruhi perhitungan.

### Neraca

Jumlah yang masuk dan keluar untuk setiap aliran dalam satu tahun. Total masuk dan total keluar selalu sama.

### Sankey

Aliran energi atau bahan dalam satu tahun. Lebar pita sebanding dengan jumlahnya. Energi yang tidak menjadi produk antara tampil sebagai kehilangan di proses itu.

Seret kotaknya untuk mengatur letaknya; tebal pita tidak berubah. Letaknya dipakai juga di Dasbor dan Laporan. Klik kotak atau pita untuk melihat rincian yang masuk dan keluar.

### Biaya-manfaat

Selisih setiap skenario terhadap skenario acuan: tambahan biaya, emisi yang dihindari, dan biaya per ton. Semua dinilai kini dengan tingkat diskonto sosial. Pajak dan subsidi hanya memindahkan uang, jadi ditampilkan terpisah.

### Kurva abatement

Setiap langkah dibandingkan dengan teknologi acuan untuk produk yang sama. Tinggi batang adalah biaya per ton CO2, lebarnya potensi penurunan.

Ada dua **Cara**:

- **Berurutan** (bawaan). Langkah termurah diterapkan dulu, sebanyak yang bisa. Langkah berikutnya dihitung dari keadaan sesudahnya, jadi potensinya boleh dijumlahkan: ujung kurva sama dengan emisi bila semua langkah diterapkan sekaligus. Urutannya urutan penerapan, sehingga biaya sebuah langkah bisa lebih rendah daripada langkah sebelumnya.
- **Satu per satu**. Setiap langkah dibandingkan sendiri dengan keadaan hasil hitung, seperti di versi 1.2. Dua langkah yang saling memengaruhi terhitung ganda, jadi lebarnya tidak boleh dijumlahkan.

Contoh pengaruh berurutan: sesudah tungku listrik diterapkan, langkah yang menghemat kaca menghemat kaca dari tungku listrik, yang emisinya lebih kecil, sehingga potensinya turun. Langkah yang tidak dicentang dilewati, dan langkah sesudahnya dihitung ulang.

- Biaya negatif berarti langkahnya menghemat uang.
- Teknologi acuan bisa diganti di **Pilihan lain**, dan langkah bisa dimatikan lewat tandanya di tabel.
- Biayanya memakai tingkat diskonto sosial tanpa pajak dan subsidi, sehingga bisa berbeda dari pilihan solver yang memakai tingkat diskonto perusahaan.

### Pilihan teknologi

Mengapa setiap teknologi dipakai atau tidak pada satu tahun: biaya per satuan produk, kapasitas yang tersedia, dan batas yang mentok. Produk antara dinilai menurut biaya satu satuan tambahan.

### Penyebab

Mengapa emisi turun atau naik. Selisihnya dipecah menurut enam penyebab, dan jumlah keenamnya sama persis dengan selisihnya, tanpa sisa (metode LMDI, Ang 2005). Yang dipecah adalah Scope 1 bersih ditambah Scope 2 pada basis proyek.

- **Bandingkan dengan**: skenario acuan, atau **Antar tahun** untuk satu skenario pada dua tahun.
- **Wedge**: dari garis acuan ke garis skenario, satu lapisan untuk tiap proses, per tahun. Bagian yang diarsir adalah tambahan dari proses yang emisinya justru naik.
- **Per penyebab**: tangga dari emisi acuan ke emisi skenario pada tahun yang dipilih.

| Penyebab | Artinya |
|---|---|
| Jumlah produksi | Produk yang dibuat lebih banyak atau lebih sedikit |
| Pemakaian energi per produk | Energi dan bahan bakar per satuan produk |
| Ganti bahan bakar | Bagian setiap bahan bakar dalam energi proses, juga faktor emisinya |
| Faktor listrik | Emisi per satuan listrik atau energi lain yang dibeli, termasuk listrik buatan sendiri yang menggantikan pembelian |
| Emisi proses | Emisi bukan dari pembakaran per satuan produk |
| Penangkapan CO2 | CO2 yang ditangkap |

Kelompok teknologi pada wedge adalah proses, karena teknologi di dalam satu proses saling menggantikan. Bila satuan produknya berbeda-beda, jumlah produksi dihitung sebagai indeks terhadap tahun dasar. Ketiga tabelnya ikut dalam **Ekspor**, dan laporan punya bagian **Penyebab emisi**.

### Kalibrasi

Membandingkan hasil tahun dasar dengan statistik. Isi kolom statistik, lalu tekan **Terapkan** untuk menyimpan faktor pengalinya di Data dasar. **Lepas semua faktor** mengembalikannya ke 100%.

### Sensitivitas

Menunjukkan angka mana yang paling menentukan hasil. Tab ini tidak perlu **Hitung** lebih dulu, dan isi proyek tidak berubah karenanya.

1. Pilih **Skenario** yang diuji, **Skenario acuan**, dan **Jenis uji**: **Tornado** atau **Dua arah**.
2. Untuk **Tornado**, buka daftar angka yang diuji, centang yang perlu, lalu atur **Batas bawah** dan **Batas atas**. Untuk **Dua arah**, pilih dua angka dan jumlah langkahnya.
3. Tekan **Jalankan uji**. **Hentikan** membatalkannya kapan saja. Hasilnya bisa diekspor lewat **Ekspor…**.

Yang bisa diuji:

| Angka | Yang diubah | Batas bawaan |
| --- | --- | --- |
| Harga energi dan bahan | Harga dan biaya beban aliran itu, dari semua pemasoknya | ±20% |
| Investasi per teknologi | Investasi, pemasangan, infrastruktur, dan retrofit | ±20% |
| Pemakaian energi per teknologi | Semua pemakaian energinya | ±10% |
| Produksi per produk | Permintaannya | ±10% |
| Harga karbon | Harga karbon skenario | ±20% |
| Kurs | Investasi, sebesar porsi valuta asingnya | ±20% |
| Tingkat diskonto | Diskonto semua teknologi dan diskonto sosial | ±2 poin |

- Persen berarti perubahan dari angka di proyek. Batas bawaan hanyalah titik awal pengujian, bukan data dan bukan perkiraan peluang.
- **Kurs** muncul bila ada teknologi yang diisi porsi valuta asingnya. Porsi itu terisi 100% saat harga dari paket LCT dipakai.
- Untuk LCT yang dipasang sebagai retrofit, rentang penghematan, pengurangan gas, atau investasinya diambil dari sumbernya bila ada (tertulis **dari sumber**).
- Mengubah tingkat diskonto juga mengubah cara biaya dijumlahkan, sehingga batangnya sering paling panjang.

Ada tiga ukuran, semuanya dihitung untuk seluruh masa simulasi:

- **Biaya total**: nilai kini, pada tingkat diskonto sosial, dari cicilan investasi, operasi, energi dan bahan, harga karbon, dan pajak energi, dikurangi subsidi.
- **Emisi kumulatif**: jumlah Scope 1 dan 2.
- **Biaya per ton**: sama seperti di Biaya-manfaat, terhadap skenario acuan.

Di skenario optimasi setiap uji dioptimasi ulang; di skenario accounting rencananya tetap. Tanda ◆ berarti pilihannya berubah: porsi teknologi, bahan bakar campuran, atau pemasok bergeser lebih dari 1 poin persentase di salah satu tahun. Tanda ✕ berarti ada batas yang dilanggar.

Untuk memeriksa satu baris sendiri: ubah angka itu di Data dengan persentase yang sama, hitung, lalu bandingkan biaya per tonnya dengan yang di Biaya-manfaat; keduanya harus sama. Rumus lain yang merujuk angka itu tidak ikut berubah di dalam uji.

### Penggeser

Untuk mencoba asumsi sambil melihat grafiknya. Pilih **Jenis uji** **Penggeser** di tab **Sensitivitas**, lalu geser angkanya; hasilnya dihitung ulang setiap kali penggeser dilepas.

- Paling banyak enam angka sekaligus: harga karbon, tingkat diskonto, harga energi dan bahan, produksi, dan investasi per teknologi. Yang tampil bisa diganti di daftar di bawah penggeser.
- Persen berarti perubahan dari angka di skenario itu. Bila skenarionya belum punya harga karbon, penggesernya mengisi harga dalam USD per ton CO2.
- Yang tampil: biaya total, emisi kumulatif, emisi tahun akhir, emisi per tahun dibanding proyek, pilihan yang berubah, dan kurva abatement berurutan untuk **Tahun kurva** yang dipilih.
- Menggeser tidak mengubah proyek. **Simpan ke skenario** menulis angkanya ke skenario yang dipilih (turunannya ikut), dan bisa diurungkan. Sesudah disimpan, tekan **Hitung**. **Kembalikan** mengembalikan semua penggeser ke nol.
- Tahun historis tidak ikut berubah, karena selalu dibaca dari Data dasar. Angka yang disimpan menjadi angka biasa; rumus di sel itu diganti.

### Monte Carlo

Tornado mengubah satu angka saja setiap kali. Monte Carlo mengubah semua angka yang tidak pasti sekaligus, berkali-kali, sehingga terlihat seberapa lebar hasilnya bisa menyebar.

1. Di tab **Sensitivitas**, pilih **Jenis uji** **Monte Carlo**, lalu **Skenario** dan **Skenario acuan**.
2. Centang angka yang tidak pasti dan isi **Batas bawah** dan **Batas atas**. Daftarnya sama dengan uji tornado. Kosongkan **Paling mungkin** bila setiap nilai di dalam rentang sama peluangnya; isi bila ada nilai yang lebih mungkin (sebaran segitiga). Untuk angka dalam persen, 0 berarti angka di proyek.
3. Atur **Jumlah hitungan** (bawaan 500, paling banyak 10.000) dan **Benih acak**, lalu tekan **Jalankan simulasi**. **Hentikan** membatalkannya.

Yang tampil:

- P10, P50, P90 untuk biaya total, emisi kumulatif, dan biaya per ton. P50 adalah nilai tengah; 8 dari 10 hitungan berada di antara P10 dan P90. Grafik batangnya menunjukkan sebaran semua hitungan.
- **Emisi per tahun**: pita P10 sampai P90, garis P50, dan garis tanpa perubahan.
- **Seberapa sering teknologi dipasang** (skenario optimasi): berapa hitungan yang membangunnya atau memasangnya sebagai retrofit, dan tahun pertamanya.

Benih acak yang sama dengan isian yang sama mengulang hasil yang sama. Rentang adalah pilihan Anda, bukan data, sehingga P10 dan P90 hanya sebaik rentang yang diisi. Angka ditarik saling bebas: hubungan antarangka, misalnya harga gas yang naik bersama batu bara, belum dimodelkan. Isi proyek tidak berubah, dan isian rentang tidak disimpan di berkas proyek; **Ekspor…** ke Excel memuat rentang yang dipakai dan hasil setiap hitungan.

Lama hitungnya sebanding dengan jumlah hitungan dikali lama satu kali **Hitung**, dua kali bila skenario acuannya berbeda. Contoh semen kecil butuh sekitar dua sampai tiga menit untuk 500 hitungan. Cara seluruh periode lebih lama; mulailah dengan 100 hitungan.

## Dasbor

Kumpulan tampilan dari layar Hasil. Tambahkan dengan tombol **Ke dasbor**.

- Seret judul untuk memindahkan, seret sudut kanan bawah untuk mengubah ukuran.
- Tombol **⋯** pada gambar berisi ganti judul, lebar, isi, salin, ekspor, dan hapus.

Susunannya tersimpan di berkas proyek, dan bisa ikut di [laporan](#laporan).

## LCT

Kumpulan teknologi rendah karbon (LCT) untuk semen, baja, pulp dan kertas, amonia dan pupuk, tekstil, makanan dan minuman, serta utilitas umum, lengkap dengan biaya, kinerja, dan sumber setiap angkanya. Belum ada yang masuk ke proyek sampai Anda menerapkannya.

- **Daftar**: saring menurut industri, proses, atau kategori, lalu pilih satu teknologi. Panel kanan memuat angka, halaman sumber, dan tautannya.
- **Bandingkan**: centang dua sampai enam teknologi untuk melihatnya dalam satu tabel, dengan harga di tahun yang sama.
- **Dipakai di proyek**: LCT yang sudah diterapkan, versi datanya, dan apakah angkanya sudah berbeda dari paket sekarang.
- **Paket data**: versi paket, daftar sumber, memasang paket dari berkas, dan LCT tambahan Anda.

**Terapkan ke model…** menampilkan angka asli dan angka hasil konversinya sebelum apa pun berubah. Penghematan energi, misalnya, menjadi pilihan retrofit pada teknologi yang Anda pilih. Teknologi baru masuk ke pohon sebagai cabang sendiri. Bila hasilnya tidak sesuai, tekan Ctrl+Z.

Yang mengubah harga selalu terlihat di kelompok **LCT** di Asumsi kunci: indeks harga dari tahun sumber ke tahun dasar, faktor lokasi, dan jam operasi. Kurs ada di halaman Mata uang.

Yang perlu diperiksa sebelum dipakai untuk keputusan:

- Harga di paket berasal dari Amerika Serikat, Eropa, Tiongkok, dan kumpulan studi kasus dunia, bukan dari Indonesia, dan sebagian sudah lama. Faktor lokasi mulai dari 1, jadi isi sendiri bila Anda tahu bedanya.
- Yang bertulisan **tanpa harga** baru bisa diterapkan setelah Anda mengisi harganya. Ini termasuk hampir semua teknologi tekstil, minuman, dan asam nitrat.
- Harga dari sumber Tiongkok dalam yuan (2012) diubah dengan kurs di sumbernya dan tidak disesuaikan inflasinya, karena paket tidak punya indeks harga yuan.
- Sumber data amonia tidak memberi umur alat. Divo tidak menebaknya: cicilan retrofitnya mengikuti umur alat tempat dipasang.
- Data minuman berasal dari pabrik bir, per kiloliter produk. Pakai untuk produk lain hanya bila prosesnya mirip.
- Pengurangan N2O di pabrik asam nitrat memerlukan **Gas proses** N2O di teknologinya, dan baru terlihat di hasil bila cakupan gas proyek CO2e.
- Saat harga dari paket dipakai, **Porsi valuta asing** teknologi itu diisi 100%. Belum memengaruhi hasil; ubah bila sebagian dibeli di dalam negeri.
- Biaya angkut dan simpan CO2 dihitung nol sampai Anda mengisinya.
- Alat yang umurnya lebih pendek dari teknologi tempatnya dipasang tidak dihitung biaya penggantiannya.
- Beberapa penghematan di teknologi yang sama tidak selalu bisa dijumlahkan.
- PLTS dihitung per tahun, tanpa membedakan siang dan malam. Isi luas atau kapasitas maksimumnya, dan [pangsa pasokan maksimumnya](#pasokan-energi).
- Pada periode tahun demi tahun, LCT murah yang dipasang lebih dulu bisa menunda CCS di alat yang sama, sehingga biaya di satu dua tahun sesudahnya naik. Periode [seluruh periode](#tahun-demi-tahun-atau-seluruh-periode) melihat ke depan sebelum memasang.

**Tambah LCT sendiri…** meminta sumber untuk setiap angka. Untuk banyak sekaligus, buat contoh isian Excel, isi, lalu impor. **Ekspor untuk diusulkan…** menulis tambahan Anda ke Excel supaya bisa dikirim ke pengelola paket.

Memasang paket baru tidak pernah mengubah angka di proyek. Divo hanya memberi tanda di ikon LCT bila ada angka yang berbeda.

## Keuangan

Menjawab siapa membayar, siapa mendapat apa, dan siapa menanggung risiko. Hitung dulu dua skenario, lalu buka **Keuangan** (Ctrl+9).

1. Pilih **Skenario** yang ingin didanai dan **Skenario acuan**. Semua angka adalah selisih keduanya, jadi pilih acuan yang harga karbon dan harga energinya sama, hanya tanpa investasinya.
2. Tekan **Tambah paket**, beri nama, misalnya PLTS atap, lalu centang teknologinya. Daftarnya hanya berisi teknologi yang investasinya bertambah dibanding acuan.
3. Centang **Skema pembiayaan** dan isi syaratnya. Satu paket boleh memakai campuran; sisanya modal sendiri.
4. Baca hasilnya di tab **Arus kas**, **Risiko**, dan **Perbandingan**.

Pengaturannya tersimpan di berkas proyek dan bisa diurungkan. Hasil teknisnya tidak berubah, dan Divo tidak memberi nasihat investasi.

### Skema

| Skema | Membayar di depan | Yang Anda isi | Penanggung risiko kinerja bawaan |
|---|---|---|---|
| Modal sendiri | Pabrik | Imbal hasil yang diminta | Pabrik |
| Kredit bank atau kredit hijau | Bank dan pabrik | Porsi, bunga, tenor, masa tenggang | Pabrik |
| Leasing | Perusahaan leasing | Porsi, cicilan, lama leasing, opsi beli | Pabrik |
| ESCO bagi hasil | ESCO | Porsi, bagi hasil, lama kontrak | ESCO |
| ESCO jaminan hemat | Pabrik atau bank | Penghematan yang dijamin, biaya jasa, lama kontrak | ESCO sebatas jaminan |
| PPA (kontrak beli energi) | Pengembang | Tarif, kenaikan tarif, lama kontrak, investasi pengembang | Pengembang |
| Hibah atau insentif | Pemberi hibah, sebagian | Porsi | Pabrik |

**ESCO jaminan hemat** bukan cara membayar, melainkan kontrak tambahan di atas pendanaan yang dipilih.

### Cara arus kas dihitung

Untuk setiap tahun:

- **Penghematan** = biaya skenario acuan dikurangi biaya skenario: energi, bahan, harga karbon, pajak energi, operasi, serta pembongkaran dan nilai sisa. Angkanya bisa negatif, misalnya CCS yang menambah pemakaian listrik.
- **Investasi tambahan** = investasi skenario dikurangi acuan, sesudah subsidi investasi. Paket mendanai bagian yang bertambah; sisanya dibayar pabrik.
- Semua angka dikalikan inflasi sejak tahun pertama, lalu cicilan dan bunga dihitung.
- Sesudah tahun akhir model, penghematan tahun terakhir diteruskan sebanding dengan investasi yang masih berumur, sampai umurnya habis.
- Penghematan paket = porsi paket kali penghematan seluruh proyek. Porsi bawaannya sebanding dengan investasinya; ubah bila paketnya jelas menghemat lebih atau kurang.

| Skema | Aturan |
|---|---|
| Kredit | Cair di tahun investasi. Selama masa tenggang hanya bunga, lalu cicilan tetap sampai tenor habis. Tenor sudah termasuk masa tenggang |
| Leasing | Cicilan = persen nilai aset, mulai tahun sesudahnya. Opsi beli dibayar di akhir masa leasing |
| ESCO bagi hasil | ESCO membayar porsinya dan menerima persen dari penghematan paket yang positif selama kontrak, sejak tahun investasi |
| PPA | Pabrik membayar tarif kali energi teknologi paket, sejak tahun investasi selama kontrak. Sesudah itu aset menjadi milik pabrik. Pembayaran ke pemasok kontrak yang dicentang diganti tarif ini. Investasi pengembang bawaan hanya biaya teknologi paket, jadi isi sendiri bila pembangkit untuk kontrak itu ikut dibangun pengembang |
| ESCO jaminan hemat | ESCO membayar kekurangan bila penghematan di bawah persen yang dijamin. Pabrik membayar biaya jasa tiap tahun kontrak |
| Hibah | Menutup porsinya di tahun investasi |

Komitmen bank, leasing, dan hibah sebesar rencana; bila investasi membengkak, pabrik yang menutup selisihnya. ESCO dan pengembang membayar biaya sebenarnya.

Pajak penghasilan dimatikan secara bawaan. Bila dicentang, satu tarif berlaku untuk semua pihak kecuali pemberi hibah, penyusutan garis lurus seumur aset, dan rugi mengurangi pajak atas laba lain.

### Indikator

- NPV: nilai kini arus kas pihak itu pada tahun pertama, dengan imbal hasil yang diminta pihak itu. Kosong berarti tingkat diskonto sosial proyek.
- IRR dan **Balik modal (tahun)**: kosong bila arus kasnya tidak pernah negatif, atau modalnya tidak kembali.
- DSCR: penghematan paket dibagi cicilan tahun itu. Di bawah 1 berarti penghematan tidak cukup untuk membayar cicilan.

### Risiko

Setiap risiko diguncang sendiri, lalu ditampilkan perubahan NPV setiap pihak. Angka bawaannya hanya pilihan untuk menguji, bukan data; ubah sesuai keyakinan Anda. **Keterlambatan** menggeser penghematan, sementara investasinya tetap dibayar sesuai jadwal. **Kurs** hanya berpengaruh pada teknologi yang porsi valuta asingnya diisi. Gagal bayar pihak lawan hanya berupa catatan.

Di **Siapa menanggung**, pilih satu pihak bila kontrak memindahkan risiko itu kepadanya; **Sesuai kontrak** berarti mengikuti cara kerja skema.

### Ekspor dan biaya modal

**Ekspor ke Excel…** menghasilkan lembar berumus: ubah angka biru di lembar Asumsi, atau isi sel guncangan untuk menguji beberapa risiko sekaligus. Lembar Risiko dan Perbandingan berisi angka, bukan rumus.

**Salin biaya modal ke tingkat diskonto…**, di tab **Perbandingan**, menulis biaya modal campuran tiap paket (tanpa inflasi) ke tingkat diskonto teknologinya di skenario itu. Hitung ulang sesudahnya; pilihan teknologinya bisa berbeda. Langkah ini bisa diurungkan.

## Mengisi angka

| Cara | Yang diisi |
|---|---|
| Tetap | Satu angka di kolom Nilai untuk semua tahun |
| Interpolasi | Beberapa kolom tahun. Di antaranya dihitung lurus; sesudah tahun terakhir nilainya tetap |
| Pertumbuhan | Laju per tahun. Ketik `tumbuh 2%` di kolom Nilai |
| Per tahun | Hanya tahun yang diisi yang berlaku. Untuk rencana pembangunan |
| Rumus | Misalnya `Interp(2030, 50, 2050, 80)` atau `[Harga gas] * 1.1`. Klik tombol fx di atas tabel untuk memilih fungsi. Semuanya dijelaskan di [Expression](expression.md) |
| Sisanya | Untuk pangsa: mengisi kekurangannya sampai 100% |

Cara mengisi menyesuaikan sendiri saat Anda mengetik angka, jadi jarang perlu dipilih.

- Tempel blok dari Excel dengan Ctrl+V.
- Isi ke kanan dengan Ctrl+R, ke bawah dengan Ctrl+D.
- Rumus bisa membaca angka dari berkas Excel. Setelah berkasnya berubah, pilih **Berkas**, lalu **Perbarui dari Excel…** Salinan angkanya tersimpan di proyek.
- Delete mengosongkan sel. Di skenario, **Kembalikan ke induk** membuang isian skenario itu.

Tanda desimal, koma atau titik, dipilih di **Tampilan**, **Warna, kepadatan, dan angka…**

## Satuan

Data boleh diisi dalam satuan sumbernya, misalnya USD/t, GJ/t, atau MWh/t. Divo mengubahnya ke satuan model dan menolak satuan yang tidak cocok.

- Isi angkanya dulu, baru ganti satuannya. Mengganti satuan tidak mengubah angkanya.
- Mata uang lain bisa dipakai setelah kursnya diisi di cabang **Mata uang**.
- Bahan bakar yang dibeli dalam ton diubah ke energi memakai **Nilai kalor**.

## Optimasi dan accounting

**Optimasi biaya**: solver mencari kombinasi teknologi, bahan bakar, investasi, dan retrofit dengan biaya paling rendah yang memenuhi permintaan dan semua batas.

**Accounting**: Anda menentukan pangsa setiap teknologi dan bahan bakar. Kapasitas yang kurang dibangun otomatis. Pangsa satu aliran harus berjumlah 100%; salah satunya boleh "sisanya".

| Hal | Accounting | Optimasi |
|---|---|---|
| Permintaan, harga, data teknologi | Anda isi | Anda isi |
| Pangsa teknologi | Anda isi | Dihitung; boleh dibatasi |
| Pembangunan dan retrofit | Anda isi | Dihitung; boleh dibatasi |
| Campuran bahan bakar | Anda isi | Dihitung di dalam rentang yang diizinkan |
| Pensiun dini | Anda isi | Dihitung bila diizinkan |
| Batas emisi | Hanya diperiksa | Wajib dipenuhi |
| Anggaran karbon | Hanya diperiksa | Wajib dipenuhi pada seluruh periode; hanya dilaporkan pada tahun demi tahun |

**Optimasi pasokan saja** membiarkan solver memilih pemasok energi, sedangkan pangsa teknologi di proses mengikuti isian Anda. **Optimasi permintaan saja** sebaliknya.

Semuanya memakai data dan rumus yang sama, jadi hasilnya bisa dibandingkan langsung.

### Tahun demi tahun atau seluruh periode

Pilih di **Periode**, di sebelah **Mode** pada bilah atas. Pilihannya disimpan per skenario.

| Periode | Cara kerja | Kapan dipakai |
|---|---|---|
| **Tahun demi tahun** (bawaan) | Setiap tahun dipilih sendiri. Harga dan batas tahun berikutnya belum diketahui | Meniru pabrik yang memutuskan investasi berdasarkan keadaan saat itu |
| **Seluruh periode** | Semua tahun dipilih sekaligus, dengan biaya total paling rendah | Menyusun peta jalan menuju target, dan memakai anggaran karbon |

Pada seluruh periode, biaya setiap tahun dinilai ke tahun dasar dengan **tingkat diskonto sosial** proyek, dan investasi dihitung sebagai cicilan tahunan selama masih dalam masa simulasi. Hasilnya tetap dilaporkan per tahun.

Yang perlu diingat saat membacanya:

- Seluruh periode menganggap semua harga, permintaan, dan batas di masa depan sudah pasti. Hasilnya adalah jalur terbaik bila perkiraan itu benar, jadi cenderung lebih optimistis daripada kenyataan.
- Teknologi bisa dibangun lebih awal atau lebih lambat daripada tahun demi tahun. Untuk melihat bedanya, salin skenario atau buat turunannya, ganti **Periode**, hitung, lalu buka **Biaya-manfaat** dengan skenario yang satu sebagai acuan. Tabel investasi yang maju atau mundur muncul di bawahnya.
- Perhitungannya lebih lama. Bila ada batas laju pembangunan dengan "dasar laju", Divo juga memakai keputusan ya atau tidak, sehingga bisa lebih lama lagi.
- Divo 1.2.1 dan sebelumnya tidak bisa membuka proyek yang sudah memakai seluruh periode atau anggaran karbon. Saat menyimpan pertama kali, salinan berkas lama dibuat di folder yang sama.

## Batas

Tambahkan lewat **Model**, **Tambah batas…**, lalu isi minimum atau maksimumnya.

| Jenis | Contoh |
|---|---|
| Emisi | Emisi pabrik paling tinggi 500 kt CO2 pada 2035 |
| Anggaran karbon | Jumlah emisi 2025 sampai 2040 paling tinggi 6.000 kt CO2 |
| Pangsa teknologi | Semen klinker rendah paling banyak 60% |
| Pangsa campuran | Biomassa paling banyak 30% dari panas kiln |
| Pembangunan | Tanur baru paling banyak 300 kt per tahun |
| Stok | Kapasitas CCS paling banyak 800 kt |
| Pasokan | Skrap yang tersedia 700 kt per tahun |
| Retrofit | Kiln yang diubah paling banyak 200 kt per tahun |

**Anggaran karbon** membatasi jumlah emisi beberapa tahun sekaligus, bukan emisi setiap tahun. Isi satu angka di **maksimum**, lalu tahun awal dan akhirnya di **Properti**, **Dari tahun** dan **Sampai tahun**. Kosong berarti tahun dasar dan tahun akhir proyek. Solver bebas membagi anggaran itu antartahun, sehingga hanya berlaku pada [seluruh periode](#tahun-demi-tahun-atau-seluruh-periode). Skenario tahun demi tahun tetap menampilkan jumlah emisinya di catatan hasil.

Batas yang mustahil dipenuhi tidak menggagalkan perhitungan. Divo melaporkan batas mana yang bertentangan dan berapa kurangnya.

## Gas rumah kaca selain CO2

Proyek menghitung CO2 saja, kecuali Anda memilih lain. Di cabang proyek, bagian **Umum**:

| Isian | Pilihan |
|---|---|
| cakupan gas | **CO2** (bawaan), atau **CO2e**: CH4, N2O, dan gas proses ikut dihitung |
| edisi GWP | **AR5** (bawaan, sama dengan inventarisasi GRK Indonesia), AR4, atau AR6 |
| gas untuk harga karbon | **CO2**, atau **CO2e** bila gas lain ikut dikenai harga karbon |

Selama cakupan gas CO2, layar dan hasilnya sama seperti sebelumnya. Sesudah memilih CO2e:

- **Pembakaran.** Isi faktor CH4 dan N2O di daftar **Bahan bakar acuan** (kg/TJ) atau langsung di cabang aliran. Satu teknologi bisa memakai faktornya sendiri lewat **Tambah baris**, misalnya karena jenis tungkunya.
- **Proses.** Tambahkan CH4, N2O, PFC, HFC, atau SF6 di teknologinya lewat **Tambah baris**, **Gas proses**. Satuannya massa gas per satuan produk.
- **Batas.** Di **Properti** batas emisi, **Gas yang dibatasi** memilih CO2 atau CO2e.
- **Hasil.** Grafik emisi, laporan, biaya-manfaat, dan kurva abatement memakai CO2e, dengan rincian per gas. **Massa gas selain CO2** menampilkan massanya dalam ton.

Bahan bakar bawaan sudah berisi faktor CH4 dan N2O dari IPCC 2006 Jilid 2 Bab 2 Tabel 2.3, yaitu pembakaran stasioner di industri manufaktur dan konstruksi. Angkanya faktor default untuk satu jenis bahan bakar, bukan untuk satu jenis tungku; ganti bila Anda punya hasil uji. Faktor yang kosong, misalnya pada bahan bakar buatan sendiri, dihitung nol, dan daftar **Masalah** menyebut bahan bakarnya.

Proyek yang dibuat sebelum v1.2.1 menyimpan daftar bahan bakarnya sendiri, jadi belum berisi faktor ini. Untuk mengisinya, buka daftar **Bahan bakar acuan** dan pakai lagi set yang sama, yaitu **Pakai set Indonesia (ESDM)…** atau **Pakai set IPCC 2006…**. Angka yang sudah Anda ubah tidak tertimpa.

CH4 dan N2O dari biomassa tetap dihitung walaupun CO2 biogeniknya dipisahkan. Penangkapan karbon hanya menangkap CO2. CH4 memakai satu nilai GWP, yaitu CH4 non-fosil (AR5: 28), untuk pembakaran dan proses. Faktor emisi Scope 2 dipakai sebagaimana Anda isi.

## Biaya dan teknologi

Isian tambahan ini terlipat di setiap cabang teknologi. Semuanya boleh dikosongkan; hasilnya lalu sama dengan tanpa isian itu.

| Isian | Kegunaan |
|---|---|
| Investasi pemasangan, infrastruktur | Merinci investasi. Ketiganya dijumlahkan |
| Penurunan investasi | Persen per tahun sesudah tahun dasar, untuk teknologi yang makin murah |
| Masa bangun | Menambah bunga selama pembangunan. Tidak menunda tahun operasinya |
| Biaya operasi tetap | Dibayar selama alatnya berdiri, dipakai atau tidak. Isi per kapasitas atau sebagai persen dari investasi |
| Biaya operasi variabel | Dibayar sesuai produksi |
| Biaya pembongkaran, nilai sisa | Dibayar dan diterima saat alatnya pensiun |
| Faktor ketersediaan | Bagian tahun saat alat bisa dipakai |
| Beban minimum | Produksi paling rendah selama alatnya berdiri |
| Efisiensi | Pengganti pemakaian energi, untuk produk bersatuan energi seperti uap |
| Penurunan kinerja | Tambahan pemakaian energi setiap tahun umur |
| Tahun tersedia | Tahun pertama teknologi itu boleh dibangun |
| TRL | Tingkat kesiapan 1 sampai 9. Hanya untuk menyaring tabel |

Beban minimum bisa membuat batas lain mustahil dipenuhi. Divo menyebutnya bila itu sebabnya.

## Riwayat versi

Buka **Berkas**, **Riwayat versi…** Satu versi dicatat otomatis setiap proyek disimpan, bila isinya berubah. Tiga puluh versi otomatis terakhir disimpan; versi yang Anda beri nama tidak pernah dibuang otomatis.

- **Bandingkan** menampilkan data yang ditambah, diubah, dan dihapus.
- **Pulihkan** mengembalikan proyek ke versi itu. Bisa diurungkan dengan Ctrl+Z.

Yang disimpan adalah data, skenario, dasbor, dan variabel sendiri. Setelah memulihkan, hitung ulang skenario yang ditandai usang.

## Impor dan ekspor

**Berkas**, **Ekspor ke Excel atau CSV…** menulis seluruh data proyek. Ubah di Excel, lalu **Impor dari Excel atau CSV…** untuk melihat perubahannya satu per satu sebelum diterapkan. Baris yang salah ditolak beserta sebabnya; baris lain tetap bisa diterapkan.

**Hasil**, **Ekstrak data…** mengambil masukan dan hasil dari beberapa skenario sekaligus dalam satu tabel.

Berkas bisa ditulis dalam bahasa Indonesia atau Inggris, lihat [bahasa](#bahasa). Divo membaca keduanya, apa pun bahasa layarnya.

## Laporan

**Hasil**, **Buat laporan PDF dan Word…** Pilih judul, bahasa, skenario, dan bagiannya. Bagian kurva abatement memuat kurva berurutan lalu kurva satu per satu. Laporan dibuat memakai Microsoft Edge atau Google Chrome yang sudah ada di komputer Anda, tanpa internet.

Bila proyek memuat data ilustrasi, tandanya ikut tercetak.

### PowerPoint

Di jendela yang sama, **Buat PowerPoint…** menulis isi yang dipilih sebagai salindia. Grafiknya grafik PowerPoint asli: warna, judul, dan bentuknya bisa diubah, dan angkanya bisa dibuka dengan Edit Data. Angkanya sama dengan yang di layar. Untuk satu tampilan saja, pakai **Ekspor…** di Hasil, lalu pilih PowerPoint.

Diagram aliran (Sankey) tidak bisa dibuat sebagai grafik PowerPoint, jadi tidak disertakan; angkanya ada di tabel neraca. Membuat PowerPoint tidak memerlukan Edge atau Chrome.

Proyek yang berisi catatan tahun hanya bisa dibuka Divo 1.3 ke atas. Sebelum menulisnya, Divo menyimpan salinan berkas aslinya di folder yang sama.

## Bahasa

Pilih **ID** atau **EN** di kanan atas. Layar langsung berganti; proyek tetap terbuka dan isian Anda tidak hilang. Saat pertama kali dibuka, Divo mengikuti bahasa Windows.

- Nama, keterangan, dan sumber yang Anda ketik sendiri tidak pernah diterjemahkan.
- Berkas dan laporan bisa punya bahasa sendiri: **Tampilan**, **Warna, kepadatan, dan angka…**, **Bahasa berkas dan laporan**.
- Tanda desimal mengikuti bahasa, kecuali Anda memilihnya sendiri di tempat yang sama.

## Mengatur tampilan

Menu **Tampilan** berisi tema terang dan gelap, panel, dan tiga **Gaya bilah**: pita dengan ikon besar, ikon di sisi kiri, dan tab klasik di atas layar. **Warna, kepadatan, dan angka…** mengatur warna penanda dan tinggi baris.

Panel bisa dipindahkan dengan menyeret judulnya. Bila panel Model ditutup, tombol **Model** di tepi kiri membukanya lagi. **Kembalikan susunan panel** mengembalikan semuanya seperti semula.

## Berkas dan data Anda

| Letak | Isi |
|---|---|
| `Documents\Divo` | Proyek yang Anda simpan, kecuali Anda memilih folder lain |
| `.divo` di folder pengguna | Pengaturan tampilan, salinan pemulihan, dan catatan kesalahan |

Divo tidak mengirim data ke mana pun dan tidak membutuhkan internet. Melepas aplikasi tidak menghapus proyek Anda.

Demo web berbeda: proyeknya hanya ada di tab itu dan hilang saat tab ditutup. Pakai demo hanya untuk data contoh.

## Pindah dari v1.2

Pemasang v2.0 menggantikan v1.2 di folder yang sama. Proyek dan pengaturan Anda tetap ada.

- **Hasilnya sama.** Proyek v1.2 memberi angka yang sama selama fitur barunya belum dipakai.
- **Formatnya hanya berubah bila perlu.** Proyek yang mulai memakai seluruh periode, anggaran karbon, catatan tahun, atau lebih dari satu pabrik tidak bisa dibuka lagi di v1.2. Berkas aslinya disalin dulu di folder yang sama.

| Yang baru | Tempatnya |
|---|---|
| Banyak pabrik | [Banyak pabrik](#banyak-pabrik) |
| Seluruh periode dan anggaran karbon | [Tahun demi tahun atau seluruh periode](#tahun-demi-tahun-atau-seluruh-periode) |
| Penyebab perubahan emisi | [Penyebab](#penyebab) |
| Penggeser dan Monte Carlo | [Penggeser](#penggeser), [Monte Carlo](#monte-carlo) |
| PowerPoint | [PowerPoint](#powerpoint) |

## Pindah dari v1.1

Pemasang v1.2 menggantikan v1.1 di folder yang sama. Proyek dan pengaturan Anda tetap ada.

- **Hasilnya sama.** Proyek v1.1 memberi angka yang sama di v1.2 selama fitur barunya belum dipakai.
- **Berkas aslinya disalin.** Saat proyek v1.1 pertama kali disimpan di v1.2, salinan aslinya dibuat di folder yang sama. Berkas yang sudah disimpan di v1.2 tidak bisa dibuka lagi di v1.1.
- **Proyek baru memakai set bahan bakar Indonesia (ESDM).** Proyek lama tetap memakai set yang sudah ada.

| Yang baru | Tempatnya |
|---|---|
| Gas rumah kaca selain CO2 | [Gas rumah kaca selain CO2](#gas-rumah-kaca-selain-co2) |
| Empat industri baru dan teknologinya | [LCT](#lct) |
| Uji sensitivitas | [Sensitivitas](#sensitivitas) |
| Mode Keuangan | [Keuangan](#keuangan) |

## Pindah dari v1.0

Pemasang v1.1 menggantikan v1.0 di folder yang sama. Proyek dan pengaturan Anda tetap ada.

- **Hasilnya sama.** Proyek v1.0 memberi angka yang sama di v1.1 selama fitur barunya belum diisi. Untuk membuktikannya pada proyek Anda, jalankan `divo-cli.cmd ulang proyek.divo` dari folder tempat Divo terpasang.
- **Berkas aslinya disalin.** Saat proyek v1.0 pertama kali disimpan di v1.1, salinan aslinya dibuat di folder yang sama. Berkas yang sudah disimpan di v1.1 tidak bisa dibuka lagi di v1.0.
- **Rumus lama tetap berlaku.** Misalnya `tumbuh 2%`.

| Yang baru | Tempatnya |
|---|---|
| Teknologi rendah karbon bersumber | [LCT](#lct) |
| PLN, PPA, REC, PLTS atap, dan pembangkit sendiri | [Pasokan energi](#pasokan-energi) |
| Umur aset, pensiun dini, dan perpanjangan umur | [Stok](#stok) |
| Biaya tetap, masa bangun, beban minimum, dan isian lain | [Biaya dan teknologi](#biaya-dan-teknologi) |
| Apa yang dihitung solver | [Perhitungan](#perhitungan) |
| 39 fungsi rumus | [Expression](expression.md) |
| Diagram yang bisa digeser, gambar pabrik, dan neraca alat | [Diagram](#diagram) |
| Dua bahasa | [Bahasa](#bahasa) |

## Memakai dari Python

Semua yang dihitung di layar bisa dihitung lewat Python, dengan hasil yang sama.

```
import divo

proyek = divo.open_project(r"C:\Proyek\pabrik.divo")
proyek.set(("Aliran", "Batu bara", "harga"), {2030: 6, 2050: 9}, "USD/GJ", scenario="Acuan")
hasil, catatan = divo.calculate(proyek, "Acuan")
print(hasil.series("emisi_total", "scope1"))
divo.save_project(proyek, r"C:\Proyek\pabrik.divo", [catatan])
```

Tutup dulu proyek itu di aplikasi sebelum menulisnya dari Python, supaya yang satu tidak menimpa yang lain.

Aplikasi unduhan membawa Python sendiri. Dari folder tempat Divo terpasang:

```
python\python.exe skrip-saya.py
python\python.exe -m divo hitung data.xlsx
```

`python\python.exe -m divo --help` menampilkan semua perintah.

## Pintasan

| Tombol | Guna |
|---|---|
| F1 | Bantuan untuk layar yang terbuka. Di sel yang berisi fungsi: halaman fungsi itu |
| Shift+F3 | Pilih fungsi untuk sel ini |
| F9 | Hitung skenario yang datanya berubah |
| Ctrl+S | Simpan |
| Ctrl+Z, Ctrl+Y | Urungkan, ulangi |
| Ctrl+H | Cari dan ganti |
| Ctrl+F | Cari cabang di pohon |
| Ctrl+1 sampai 9 | Data, Diagram, Skenario, Stok, Perhitungan, Hasil, Dasbor, LCT, Keuangan |
| Panah, Shift+panah | Di Diagram: geser kotak yang dipilih, sedikit atau banyak |
| Ctrl+A, Esc | Di Diagram: pilih semua, batalkan pilihan |
| F2, Delete | Ubah, kosongkan atau hapus |

## Bila ada masalah

- **Tombol Hitung tidak menghasilkan apa-apa.** Buka panel Pesan. Data bertanda Salah harus diperbaiki dulu.
- **Hasil melanggar batas.** Buka Perhitungan, lalu lihat pesannya. Longgarkan batas yang disebut, atau tambah pilihan teknologi.
- **Teknologi tidak pernah terpilih.** Buka Hasil, Pilihan teknologi. Alasannya ditulis di sana.
- **Aplikasi tertutup sebelum disimpan.** Buka lagi Divo. Salinannya ditawarkan di halaman awal.
- **Berkas sudah berubah.** Berkas yang sama disimpan dari jendela lain sejak Anda membukanya. Pilih **Simpan sebagai…** untuk mempertahankan keduanya, atau **Timpa** untuk mengganti isinya dengan pekerjaan Anda.
- **Berkas tidak bisa disimpan.** Tutup dulu berkas itu di aplikasi lain, atau simpan di folder lain.
- **Laporan tidak bisa dibuat.** Pasang Microsoft Edge atau Google Chrome.
- **Panel hilang.** Buka Tampilan, lalu Kembalikan susunan panel.

Catatan kesalahan ada di `.divo\kesalahan.txt` di folder pengguna Anda.
