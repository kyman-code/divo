# Konsep dasar

Halaman ini menjelaskan cara Divo memandang sebuah industri. Setelah membacanya, istilah di layar dan rumus di halaman berikutnya akan mudah diikuti.

## Industri sebagai jaringan aliran

Divo menggambarkan industri dengan tiga hal:

| Istilah | Arti | Contoh |
|---|---|---|
| **Aliran** | Sesuatu yang dipakai atau dihasilkan | Klinker, semen, batu bara, listrik, uap, panas buang |
| **Teknologi** | Alat yang mengubah aliran menjadi aliran lain | Kiln lama, kiln efisien, kiln dengan CCS |
| **Proses** | Kelompok teknologi yang tugasnya sama | Kiln, penggilingan, utilitas |

Rantainya terbentuk sendiri: bila kiln menghasilkan klinker dan penggilingan memakainya, keduanya tersambung lewat aliran klinker. Aliran boleh berputar. Panas buang dari kiln, misalnya, bisa menjadi listrik yang dipakai kiln lagi.

Permintaan diisi untuk produk akhir. Kebutuhan semua aliran di belakangnya dihitung dari sana. Dengan cara pandang ini, yang dipenuhi adalah permintaan layanan, dan yang dipilih adalah alat yang memenuhinya.

## Tahun dasar, tahun simulasi, dan angkatan

- **Tahun dasar** adalah tahun pertama yang dihitung. Kapasitas yang sudah berdiri di tahun itu adalah data, bukan keputusan.
- **Tahun akhir** adalah tahun terakhir. Divo menghitung setiap tahun di antaranya, tanpa dilompati.
- **Angkatan** adalah kapasitas yang dibangun di tahun yang sama. Pabrik tahun 2010 dan pabrik tahun 2030 boleh berbeda efisiensi, biaya, dan sisa umurnya, jadi Divo menghitungnya terpisah.

## Dua cara menghitung

| | Optimasi biaya | Accounting |
|---|---|---|
| Pertanyaannya | Kombinasi apa yang paling murah? | Apa akibatnya bila rencananya seperti ini? |
| Yang menentukan pangsa teknologi | Solver | Anda |
| Batas (emisi, pasokan, pangsa) | Wajib dipenuhi | Diperiksa, lalu dilaporkan bila terlanggar |
| Kapasitas yang kurang | Dibangun bila itu termurah | Dibangun otomatis bila teknologinya boleh dibangun |
| Cocok untuk | Mencari jalur, menguji harga karbon | Rencana perusahaan, proyeksi, membaca ulang angka laporan |

Kedua cara memakai rumus energi, emisi, dan biaya yang sama. Hasil optimasi bisa disalin menjadi rencana accounting, dan angkanya tetap sama sampai Anda mengubahnya.

Ada juga dua cara campuran: **optimasi pasokan** (teknologi pabrik ditentukan Anda, sumber energinya dipilih solver) dan **optimasi permintaan** (kebalikannya).

## Tahun demi tahun

Bawaannya, optimasi Divo berjalan satu tahun setiap kali. Tahun 2031 dihitung setelah 2030 selesai, dengan kapasitas yang tersisa dari 2030. Solver tidak mengetahui harga atau batas tahun-tahun berikutnya.

Cara ini sama dengan manual acuannya dan menyerupai keputusan investasi yang memakai keadaan hari ini. Akibatnya perlu diingat: bila batas emisi mendadak ketat di tahun 2040, solver tidak bersiap sejak 2035. Divo menampilkan catatan bila hal itu mungkin terjadi.

Setiap skenario bisa juga memakai **seluruh periode**: semua tahun dipilih sekaligus, sehingga solver bersiap untuk batas dan harga di tahun-tahun berikutnya. Rumusnya di [Rumus inti](model.md#seluruh-periode).

## Skenario mewarisi

**Data dasar** berisi data yang berlaku untuk semua skenario. Setiap skenario hanya menyimpan yang berbeda dari induknya. Bila harga batu bara diubah di Data dasar, semua skenario yang tidak mengubahnya ikut berubah.

Urutan pencarian nilai:

1. skenario itu sendiri;
2. skenario yang digabungkan ke dalamnya, dari yang disebut pertama;
3. induknya, lalu induk dari induknya;
4. Data dasar.

## Modul pasokan dan permintaan

Model dibagi menjadi dua sisi. **Permintaan** berisi pabrik: produk, proses, dan teknologinya. **Pasokan energi** berisi asal energinya: PLN, PLTS atap, kontrak jual beli listrik (PPA), sertifikat energi terbarukan (REC), kogenerasi, atau pembelian bahan bakar. Keduanya diselesaikan bersama sebagai satu persoalan, jadi pilihan antara menghemat listrik dan membeli listrik bersih ditimbang dengan ukuran yang sama.

## Scope 1 dan Scope 2

- **Scope 1**: CO2 yang keluar dari pabrik sendiri, dari pembakaran dan dari reaksi kimia.
- **Scope 2 berbasis lokasi**: CO2 dari listrik yang dibeli, memakai faktor emisi jaringan.
- **Scope 2 berbasis pasar**: CO2 dari listrik yang dibeli menurut kontraknya. Hanya dasar ini yang turun karena REC.

Pembagian dan dua dasar Scope 2 mengikuti [GHG Protocol](sources.md#standar-dan-faktor-emisi). Bawaannya hanya CO2. Bila cakupan gas proyek dipilih CO2e, CH4, N2O, HFC, PFC, dan SF6 ikut dihitung; lihat [Gas rumah kaca selain CO2](model.md#gas-rumah-kaca-selain-co2).

## Dari mana cara ini berasal

Rumus intinya mengikuti manual pemodelan yang sudah terbit, dan mesin hitungnya HiGHS. Yang tidak ada di manual itu ditandai sebagai rumus Divo sendiri. Daftar lengkapnya di [Sumber](sources.md).
