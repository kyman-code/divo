# Perubahan

## v2.0.0 (Januari 2027)

Rilis ini menggantikan v1.2.1, dan juga memuat semua yang disiapkan sebagai v1.3, yang tidak dirilis terpisah. Proyek v1.2 memberi hasil yang sama selama fitur barunya belum dipakai.

**Banyak pabrik**

- Banyak pabrik dalam satu proyek. Pabrik berikutnya hanya menyimpan data yang berbeda dari pabrik pertama.
- Hasil per pabrik dan total, dengan perbandingan antarpabrik di grafik, laporan, dan PowerPoint.
- Batas emisi dan anggaran karbon per pabrik atau gabungan. Dengan batas gabungan, emisi diturunkan di pabrik yang paling murah.
- Harga karbon dan harga lain bisa diisi khusus untuk satu pabrik. Excel dan CSV membawa kolom Pabrik.

**Perencanaan dan analisis**

- Optimasi seluruh periode, dipilih per skenario, dengan anggaran karbon untuk beberapa tahun. Tahun demi tahun tetap bawaan.
- Penyebab selisih emisi antara dua skenario atau dua tahun, dipecah menjadi enam (LMDI, tanpa sisa), dan grafik wedge.
- Kurva biaya abatement berurutan: langkah termurah diterapkan dulu. Kurva satu per satu tetap ada.
- Penggeser untuk enam angka penting yang langsung menghitung ulang, dan bisa disimpan ke skenario.
- Simulasi Monte Carlo dengan rentang yang Anda isi: P10, P50, P90, pita emisi per tahun, dan seberapa sering teknologi dipasang.

**Laporan**

- Ekspor ke PowerPoint dengan grafik yang bisa diedit, untuk laporan atau satu tampilan.
- Catatan tahun pada grafik, ikut ke laporan dan PowerPoint.

**Perbaikan**

- Kembalikan ke induk di daftar bahan bakar atau mata uang tidak lagi menimbulkan galat.

**Berkas proyek.** Proyek yang memakai seluruh periode, anggaran karbon, atau catatan tahun disimpan dengan format 7. Proyek dengan lebih dari satu pabrik, atau dengan batas gabungan, disimpan dengan format 8. Keduanya tidak bisa dibuka v1.2.1, dan berkas aslinya disalin dulu. Proyek lain tetap format 6.

## v1.2.1 (Desember 2026)

Rilis ini menggantikan v1.2.0. Format proyeknya sama.

- Bahan bakar bawaan kini berisi faktor CH4 dan N2O pembakaran dari IPCC 2006 Jilid 2 Bab 2 Tabel 2.3 (industri manufaktur dan konstruksi). Berlaku untuk proyek baru. Proyek lama mendapatkannya dengan memakai lagi set bahan bakarnya.
- Faktor CO2 tidak berubah, jadi hasil yang hanya menghitung CO2 tetap sama. Contoh Amonia dan pupuk menghitung CO2e, jadi angkanya bergeser sedikit.
- Perbaikan: CH4 atau N2O yang Anda isi sendiri di daftar bahan bakar tidak lagi tertimpa saat pindah set bahan bakar.

## v1.2.0 (Desember 2026)

Rilis ini menggantikan v1.1.0. Proyek v1.1 memberi hasil yang sama selama fitur barunya belum dipakai.

- Proyek baru memakai set bahan bakar Indonesia (ESDM). Proyek lama dan contoh tetap IPCC 2006, dan hasilnya tidak berubah.
- Pindah set bahan bakar di layar Bahan bakar acuan.
- Campuran biodiesel (B35, B40, atau persen lain) dengan CO2 fosil dan biogenik terpisah.
- Cangkang sawit, sekam padi, serbuk gergaji, RDF, ban bekas, dan lumpur di daftar bahan bakar.
- Gas rumah kaca selain CO2: CH4 dan N2O dari pembakaran, serta CH4, N2O, PFC, HFC, dan SF6 dari proses, dalam CO2e dengan GWP AR4, AR5, atau AR6. Faktor CH4 dan N2O pembakaran belum terisi bawaan.
- Batas emisi dan harga karbon bisa memilih CO2 atau CO2e.
- Empat industri baru di LCT: pulp dan kertas, amonia dan pupuk, tekstil, serta makanan dan minuman. Masing-masing dengan teknologi bersumber sampai halaman dan satu proyek contoh.
- Paket LCT versi 1.1.0: 186 teknologi; 117 siap diterapkan. Sisanya perlu harga atau umur yang Anda isi, karena sumbernya tidak memberikannya.
- Penghematan per kiloliter untuk produk bersatuan volume, dan retrofit yang mengurangi N2O dari proses.
- Porsi valuta asing per teknologi, dipakai uji kurs.
- Uji sensitivitas di layar Hasil: grafik tornado dan tabel dua arah untuk biaya total, emisi kumulatif, dan biaya per ton. Yang bisa diuji: harga energi dan bahan, investasi, pemakaian energi, produksi, harga karbon, kurs, dan tingkat diskonto. Uji yang mengubah pilihan teknologi ditandai, bisa dihentikan, dan tidak mengubah isi proyek. Hasilnya bisa diekspor ke Excel atau CSV.
- Mode Keuangan: paket investasi, kredit, leasing, ESCO bagi hasil dan jaminan hemat, PPA, hibah, dan campurannya. NPV, IRR, balik modal, dan DSCR setiap pihak, sembilan risiko dengan penanggungnya, perbandingan skema, ekspor Excel berumus, dan tombol menyalin biaya modal ke tingkat diskonto. Hasil teknis tidak berubah oleh pendanaan.
- Perbaikan: membuka pemilih rumus tepat sesudah teknologi atau pemasok dihapus, atau ringkasan persoalan untuk skenario yang sudah tidak ada, tidak lagi memunculkan galat program. Mengklik layar lama tepat saat layar Stok sedang dibuka juga tidak lagi memunculkan galat.
- Format berkas proyek naik ke 6. Salinan asli disimpan sebelum berkas lama ditimpa, dan v1.1.0 tidak bisa membuka berkas format baru.

## v1.1.0 (Desember 2026)

Rilis ini menggantikan v1.0.0. Proyek v1.0 memberi hasil yang sama selama fitur barunya belum diisi.

| Bagian | Yang baru |
|---|---|
| Tampilan | Halaman awal, bilah atas, logo, dan ikon baru. Bilah atas punya tiga gaya: pita, samping, dan klasik |
| Dua bahasa | Indonesia dan Inggris untuk layar, bantuan, contoh, laporan, Excel, dan pemasang. Bisa diganti tanpa menutup proyek |
| Tabel data | Setiap angka menyebut perannya: Anda isi, Batas, atau Dihitung optimasi |
| Biaya dan teknologi | Pemasangan, infrastruktur, masa bangun, biaya operasi tetap, pembongkaran, nilai sisa, ketersediaan, beban minimum, efisiensi, dan TRL |
| Stok | Umur, sisa umur, dan tahun pensiun setiap aset. Aset bisa dipensiunkan lebih awal atau diperpanjang umurnya |
| LCT | 101 teknologi rendah karbon untuk semen, baja, dan utilitas umum, lengkap dengan sumber dan halamannya; 93 siap diterapkan |
| Pasokan energi | PLN, PPA, REC, PLTS atap, dan pembangkit sendiri dalam satu perhitungan. Scope 2 berbasis lokasi dan berbasis pasar |
| Rumus | 39 fungsi, tombol **fx**, saran saat mengetik, dan rujukan antarcabang |
| Diagram | RES, Proses, dan gambar pabrik (PFD). Kotaknya bisa digeser. 61 alat dengan neraca massa dan energi |
| Contoh | Contoh ketiga: pasokan dan permintaan dioptimasi bersama |
| Bantuan | Panduan dan tutorial dua belas langkah dalam dua bahasa, serta satu halaman untuk setiap fungsi rumus |

### Pindah dari v1.0.0

Jalankan pemasang yang baru. v1.0.0 diganti, sedangkan proyek dan pengaturan Anda tetap ada. Saat proyek lama pertama kali disimpan, Divo menyalin berkas aslinya ke folder yang sama. Setelah itu proyeknya tidak bisa dibuka lagi di v1.0.

### Batasannya

- Optimasi berjalan tahun demi tahun dan tidak melihat tahun berikutnya. Pensiun dini dinilai dari penghematan tahun itu saja.
- Perhitungan memakai total tahunan. Listrik per jam, baterai, dan penjualan listrik ke jaringan belum ada.
- Gas selain CO2 dan analisis sensitivitas otomatis belum ada.
- Divo tidak membawa tarif PLN atau harga REC. Semua angka di contoh adalah ilustrasi.
- Pemasang belum bertanda tangan digital, jadi Windows menampilkan peringatan.

## v1.0.0 (Desember 2026)

Versi lengkap pertama: optimasi biaya dan accounting, skenario yang mewarisi, diagram proses, analisis hasil, dasbor, laporan, pemasang Windows, dan demo di browser.
