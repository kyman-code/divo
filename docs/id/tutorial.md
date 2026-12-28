# Tutorial Divo

<!-- Dibuat oleh tools/dokumen.py dari src/divo/app/web/tutorial.md -->

*Halaman ini sama dengan bantuan di dalam aplikasi (tekan F1).*

Sekitar satu setengah jam. Setiap langkah bisa dikerjakan di aplikasi maupun di demo web, kecuali yang menyimpan berkas. Angka di contoh adalah ilustrasi.

## Mengenal layar

Di langkah ini Anda membuka contoh, menghitungnya, dan melihat hasil pertama.

1. Buka menu **Berkas**, pilih **Contoh semen**.
2. Lihat pohon di panel **Model** sebelah kiri. Isinya produk, proses dan teknologi, energi, bahan, dan batas.
3. Klik **Kiln efisien** di bawah Proses dan teknologi. Datanya muncul di tengah.
4. Buka tab **Diagram** untuk melihat rantai prosesnya. Klik salah satu kotak untuk kembali ke datanya.
5. Tekan tombol **Hitung** di atas, atau F9.
6. Buka tab **Hasil**. Di baris pilihan di atas grafik, daftar pertama (**Tampilkan**) berisi **Emisi CO2 Scope 1 bersih**. Pada daftar kedua (**Pecah menurut**) pilih **Skenario**.

> Yang seharusnya terlihat: tahun 2050 skenario Acuan mengeluarkan 925,5 kt CO2, sedangkan Harga karbon saja tinggal 75,0 kt CO2. Pesan "1 skenario perlu diperiksa" memang wajar: skenario Target terlalu ketat sengaja dibuat mustahil supaya Anda bisa melihat penjelasannya di tab Perhitungan.

Panel bisa digeser dengan menyeret judulnya. Bila susunannya berantakan, buka **Tampilan**, lalu **Kembalikan susunan panel**.

## Mengubah satu angka

Sekarang lihat apa yang terjadi bila harga karbon tidak naik setinggi rencana.

1. Di pohon, buka **Asumsi kunci**, klik **Harga karbon Indonesia**.
2. Pastikan pilihan **Skenario** di atas adalah **Data dasar**, karena angka ini diisi di sana.
3. Klik sel di kolom **2050**, ketik `60`, lalu tekan Enter. Tahun di antara 2030 dan 2050 ikut dihitung lurus.
4. Tekan F9. Hanya skenario yang memakai harga karbon yang dihitung ulang.
5. Buka **Hasil** lagi.

> Yang seharusnya terlihat: emisi 2050 skenario Harga karbon saja menjadi 883,7 kt CO2. Pada harga 60 USD per ton, CCS tidak lagi terpilih.

6. Tekan Ctrl+Z untuk mengembalikan angka 110. Semua perubahan bisa diurungkan.

## Membuat skenario

Skenario hanya menyimpan yang berbeda dari induknya. Sisanya mengikuti.

1. Buka menu **Skenario**, pilih **Tambah skenario…**
2. Isi nama `Batu bara mahal`, pilih induk **Acuan**, mode **Optimasi biaya**, lalu tekan **Tambah**.
3. Di pohon, buka **Pasokan energi**, klik **Batu bara**.
4. Pada baris **Harga**, isi kolom **2050** dengan `12`. Geser tabelnya ke kanan bila kolom itu belum terlihat. Warnanya kuning karena berbeda dari Acuan.
5. Tekan F9.
6. Buka tab **Skenario**, klik baris Batu bara mahal. Di bagian bawah terlihat data yang berbeda dari Acuan.

> Yang seharusnya terlihat: emisi 2050 skenario Batu bara mahal 883,7 kt CO2, turun dari 925,5 di Acuan karena pabrik memakai lebih sedikit klinker.

Dua skenario bisa digabung lewat **Skenario**, lalu **Gabungkan skenario…**. Contoh ini sudah berisi satu, yaitu Harga karbon.

## Menentukan sendiri dengan accounting

Pada mode optimasi, solver mencari kombinasi termurah. Pada mode accounting, Anda yang menentukan pangsanya.

1. Di pilihan **Skenario** di atas, pilih **Rencana analis**. Modenya sudah accounting.
2. Di pohon, buka **Produk antara**, klik **Klinker**.
3. Cari baris **Pangsa: Kiln dengan CCS**. Isi kolom **2050** dengan `80`. Kiln efisien berisi "sisanya", jadi menyesuaikan sendiri.
4. Tekan F9, lalu buka **Hasil**.

> Yang seharusnya terlihat: emisi Scope 1 tahun 2050 skenario Rencana analis turun dari 409,8 menjadi 150,4 kt CO2.

Hasil optimasi juga bisa dijadikan titik awal: pilih skenario optimasi, lalu **Skenario**, **Salin hasil menjadi accounting…**

## Membaca alasan di balik hasil

1. Buka **Hasil**, tab **Pilihan teknologi**. Pilih produk **Klinker**, skenario **Harga karbon saja**, tahun **2050**. Tabelnya menjelaskan mengapa setiap kiln dipakai atau tidak, dan berapa biaya per tonnya.
2. Buka tab **Kurva abatement**, pilih skenario **Acuan**, tahun **2050**. Lebar batang adalah potensi penurunan emisi, tingginya biaya per ton.
3. Buka tab **Biaya-manfaat** dengan skenario acuan **Acuan**.
4. Buka tab **Sankey** untuk melihat aliran energi satu tahun. Geser tahunnya.

> Yang seharusnya terlihat: di kurva abatement, Kiln dengan CCS berbiaya 51,3 USD per ton CO2. Karena itu CCS terpilih pada harga karbon 110, tetapi tidak pada 60: solver memakai tingkat diskonto perusahaan 10%, bukan 5%, jadi ambangnya lebih tinggi.

## Menerapkan teknologi rendah karbon

Divo membawa kumpulan teknologi rendah karbon (LCT) dengan biaya, kinerja, dan sumbernya. Di langkah ini Anda memasang satu di antaranya pada kiln.

1. Buka tab **LCT**, lalu cari `Isolasi dalam selubung kiln` dan klik barisnya. Panel kanan memuat angka beserta sumbernya.
2. Tekan **Terapkan ke model…** Di isian **Dipasang di**, pilih **Kiln efisien**.
3. Periksa angka asli dan hasil konversinya, lalu tekan **Terapkan**. Teknologi baru muncul di pohon.
4. Tekan F9, lalu buka **Hasil** dan pilih **Grafik**.

> Yang seharusnya terlihat: emisi 2050 skenario Acuan turun dari 925,5 menjadi 897,1 kt CO2, karena kiln yang diisolasi memakai lebih sedikit batu bara.

5. Tekan Ctrl+Z untuk melepas LCT itu lagi, supaya angka di langkah berikutnya cocok.

Harga di paket berasal dari Amerika Serikat dan Eropa. Sebelum dipakai untuk keputusan, sesuaikan faktor lokasinya di **Asumsi kunci**.

## Memeriksa gambar pabrik

1. Pilih skenario **Acuan**, lalu tekan F9 bila hasilnya belum terkini.
2. Buka tab **Diagram**, lalu pilih **PFD**. Contoh ini sudah berisi gambar pabrik semen.
3. Pilih tahun 2050, lalu klik kiln. Panel kanan menampilkan hasil hitungan dan neracanya.

> Yang seharusnya terlihat: massa yang masuk ke kiln 216,1 t/jam dan yang keluar 217,8 t/jam. Selisihnya di bawah 1%, jadi keadaannya **Seimbang**.

4. Klik tempat kosong, ubah **Selisih yang dianggap wajar (%)** menjadi `0,5`. Kiln dan pemanas awal menjadi merah karena selisihnya sekarang di luar batas. Tekan Ctrl+Z.
5. Seret kiln ke tempat lain. Garisnya mengikuti, dan **Rapikan otomatis** mengembalikan susunannya.

Gambar ini tidak pernah mengubah hasil optimasi.

## Dasbor dan laporan

1. Di tab **Hasil**, atur grafik yang Anda perlukan, lalu tekan **Ke dasbor**. Beri judul dan pilih lebarnya.
2. Ulangi untuk dua atau tiga tampilan lain, misalnya kurva abatement dan Sankey.
3. Buka tab **Dasbor**. Seret judul gambar untuk menyusunnya, seret sudut kanan bawah untuk mengubah ukurannya.
4. Buka menu **Hasil**, pilih **Ekstrak data…** untuk mengambil angka mentah dari beberapa variabel dan skenario sekaligus.
5. Di aplikasi unduhan, buka menu **Hasil**, pilih **Buat laporan PDF dan Word…**

## Menyimpan dan riwayat versi

Langkah menyimpan hanya ada di aplikasi unduhan. Riwayat versi bisa dicoba di demo, tetapi ikut hilang saat tab ditutup.

1. Tekan Ctrl+S dan pilih tempat menyimpan. Satu proyek adalah satu berkas `.divo`, berisi data, skenario, hasil, dasbor, dan versinya.
2. Buka **Berkas**, pilih **Riwayat versi…**
3. Beri nama, misalnya `Sebelum rapat`, lalu tekan **Simpan versi sekarang**.
4. Tutup kotaknya, ubah satu angka apa saja, lalu buka **Riwayat versi…** lagi. Bagian bawah menampilkan apa yang berubah sejak versi itu.
5. Tekan **Pulihkan** pada versi tersebut. Bila ternyata keliru, tekan Ctrl+Z.

## Mengoptimasi pasokan dan permintaan

Contoh ketiga adalah pabrik makanan yang memilih sumber listrik dan uap sekaligus teknologi prosesnya. Simpan dulu pekerjaan Anda bila perlu.

1. Buka menu **Berkas**, pilih **Contoh pasokan dan permintaan**, lalu tekan F9.
2. Buka **Hasil** dan pilih **Grafik**. Pada **Tampilkan** pilih **Emisi CO2 Scope 1 bersih**, dan pada **Pecah menurut** pilih **Skenario**.

> Yang seharusnya terlihat: emisi 2050 sebesar 16,08 kt CO2 di Permintaan saja dan 2,13 di Pasokan saja. Bila keduanya dioptimasi bersama, emisinya nol.

3. Pada **Tampilkan** pilih **Pembelian per pemasok**, lalu pilih skenario **Pasokan dan permintaan**. Tahun 2050 pabrik membeli 22,49 GWh listrik PLN, dan REC sebanyak itu juga.
4. Di pohon, buka **Pasokan energi**, **Listrik**, lalu klik **REC**. Dengan skenario **Data dasar**, ubah harganya dari 3 menjadi `40`, lalu tekan F9.

> Yang seharusnya terlihat: pembelian listrik PLN dan REC tahun 2050 menjadi nol. Tanpa REC yang murah, listrik PLN ikut terkena harga karbon, sehingga sumber lain lebih murah.

5. Buka tab **Diagram**, lalu pilih **RES** untuk melihat jalur energinya. Tekan Ctrl+Z untuk mengembalikan harga REC.

## Membuat model sendiri: data

Sekarang dari halaman kosong: pabrik bata dengan dua pilihan tungku. Angkanya dipilih supaya bisa Anda periksa dengan kalkulator. Satuan bawaan dibiarkan saja; `ribu USD/TJ` sama dengan USD/GJ, dan `TJ/kt` sama dengan GJ/t.

1. Buka **Berkas**, pilih **Proyek baru…** Isi nama `Pabrik bata`, tahun dasar `2025`, tahun akhir `2050`, lalu tekan **Buat**. Daftar langkah di layar menuntun urutannya.
2. Buka **Model**, **Tambah produk…** Isi nama `Bata`, satuan `kt`. Pada baris **Permintaan** isi kolom 2025 dengan `100` dan kolom 2050 dengan `150`.
3. Buka **Model**, **Tambah energi…** Pilih bahan bakar acuan **Batu bara bituminus**, ganti namanya menjadi `Batu bara`. Faktor emisinya terisi sendiri. Pada baris **Harga** isi kolom Nilai dengan `4`.
4. Buka **Model**, **Tambah teknologi…** Isi nama `Tungku lama`, proses `Pembakaran`, produk utama **Bata**.
5. Tekan **Tambah baris**, pilih **Pemakaian energi atau bahan**, **Batu bara**. Isi nilainya `3`. Pada baris **Investasi** isi `50`.
6. Tekan **Tambah baris** lagi, pilih **Kapasitas yang sudah ada**, tahun pasang `2015`. Isi nilainya `100`. Umur bawaan 20 tahun, jadi tungku ini habis sebelum 2035.
7. Tambahkan teknologi kedua, `Tungku hemat`, di proses yang sama. Pemakaian batu bara `2`, investasi `100`, tanpa kapasitas yang sudah ada.

> Panel Pesan di bawah menandai data yang masih memakai nilai bawaan dengan "Periksa". Itu tidak menghalangi perhitungan. Yang bertanda "Salah" harus diperbaiki dulu.

## Membuat model sendiri: hasil

1. Tekan F9, lalu buka **Hasil**.

> Yang seharusnya terlihat: emisi 28,38 kt CO2 di 2025 dan 42,57 di 2050. Periksa sendiri: 150 kt × 3 GJ/t × 0,0946 t CO2/GJ = 42,57.

2. Tambahkan skenario `Harga karbon` dengan induk **Acuan**.
3. Di pohon, klik nama proyek di baris paling atas. Dengan skenario Harga karbon terpilih, isi **Harga karbon** pada kolom Nilai dengan `60`.
4. Tekan F9, lalu lihat emisinya dan tab **Pilihan teknologi** untuk 2030 dan 2050.

> Yang seharusnya terlihat: emisi 22,70 di 2035 dan 28,38 di 2050. Pada 2030 tungku lama masih jalan karena biayanya 29,0 USD/t, lebih murah daripada membangun baru. Setelah umurnya habis, tungku hemat (31,1) mengalahkan tungku lama yang baru (34,9).

Anda sudah melalui seluruh alurnya. Berikutnya: [cara mengisi angka](guide.md#mengisi-angka), [batas](guide.md#batas), atau [mengisi lewat Excel](guide.md#impor-dan-ekspor).
