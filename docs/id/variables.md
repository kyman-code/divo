# Variabel

Semua data yang bisa diisi, dikelompokkan menurut tempatnya di pohon model. Kolom Satuan menunjukkan jenis satuannya; satuan yang tepat dipilih di proyek.

"Basis" berarti hanya bisa diisi di Data dasar, sehingga sama untuk semua skenario.

<!-- tabel:variabel -->

### Proyek

| Variabel | Satuan | Bawaan | Arti |
|---|---|---|---|
| **Harga karbon** | mata uang per CO2 | 0 | Harga atau pajak karbon. |
| **Harga karbon untuk Scope 2** | – | `tidak` | Apakah CO2 listrik jaringan ikut dikenai harga karbon. Pilihan: `ya`, `tidak`. |
| **Basis Scope 2 untuk harga karbon** | – | `lokasi` | lokasi = memakai faktor emisi jaringan; pasar = memakai faktor emisi kontrak, sehingga REC ikut mengurangi biayanya. Pilihan: `lokasi`, `pasar`. |
| **Diskonto sosial** | – | 5% | Tingkat diskonto untuk melaporkan biaya program. |
| **Cakupan gas** (Basis) | – | `CO2` | Gas rumah kaca yang dihitung. CO2e menambahkan CH4, N2O, dan gas proses, lalu menyetarakannya dengan CO2. Pilihan: `CO2`, `CO2e`. |
| **Edisi GWP** (Basis) | – | `AR5` | Edisi IPCC untuk nilai pemanasan global. AR5 sama dengan inventarisasi GRK Indonesia. Pilihan: `AR4`, `AR5`, `AR6`. |
| **Gas untuk harga karbon** | – | `CO2` | CO2: harga karbon hanya mengenai CO2. CO2e: gas lain ikut dikenai. Pilihan: `CO2`, `CO2e`. |
| **Statistik emisi Scope 1** (Basis) | CO2 | kosong | Emisi tahun dasar menurut catatan resmi, untuk kalibrasi. Tidak ikut dihitung. |
| **Statistik emisi Scope 2** (Basis) | CO2 | kosong | Emisi listrik tahun dasar menurut catatan resmi, untuk kalibrasi. Tidak ikut dihitung. |

### Asumsi

| Variabel | Satuan | Bawaan | Arti |
|---|---|---|---|
| **Nilai** | bebas | kosong | Angka yang dipakai banyak data lewat rumus. Satuannya hanya keterangan. |

### Aliran

| Variabel | Satuan | Bawaan | Arti |
|---|---|---|---|
| **Permintaan** | satuan aliran | 0 | Permintaan akhir per tahun. |
| **Harga** | mata uang per satuan aliran | kosong | Harga beli dari luar. Kosong berarti tidak bisa dibeli. |
| **Pajak energi** | mata uang per satuan aliran | 0 | Pajak per satuan yang dibeli. |
| **Nilai kalor** (Basis) | energi per massa | kosong | Nilai kalor bersih, untuk mengubah ton menjadi energi. |
| **Faktor emisi fosil** | CO2 per satuan aliran | 0 | CO2 fosil per satuan yang dibakar. |
| **Faktor emisi biogenik** | CO2 per satuan aliran | 0 | CO2 biogenik per satuan yang dibakar. |
| **Faktor emisi Scope 2** | CO2 per satuan aliran | 0 | CO2 per satuan yang dibeli, untuk listrik jaringan. |
| **Faktor emisi Scope 2 pasar** | CO2 per satuan aliran | kosong | CO2 per satuan yang dibeli menurut kontraknya (berbasis pasar). Kosong berarti sama dengan faktor emisi Scope 2. |
| **Faktor emisi CH4** | kg CH4 per satuan aliran | 0 | CH4 per satuan yang dibakar. Dipakai hanya bila cakupan gas CO2e. |
| **Faktor emisi N2O** | kg N2O per satuan aliran | 0 | N2O per satuan yang dibakar. Dipakai hanya bila cakupan gas CO2e. |
| **Biaya beban** | mata uang per MW | 0 | Biaya per MW daya tersambung per tahun. Tarif per kVA per bulan boleh ditulis apa adanya, misalnya Rp/kVA/bulan. |
| **Daya tersambung** | MW | 0 | Daya yang tetap dibayar walau pemakaiannya lebih rendah. Di atasnya, daya mengikuti pembelian. |
| **Batas daya** | MW | kosong | Daya tersambung paling besar. Kosong berarti tidak dibatasi. |
| **Faktor beban** | – | 100% | Pemakaian rata-rata dibagi daya tersambung. Bila dayanya dalam kVA, kalikan juga dengan faktor daya. |
| **Tingkat pasokan** | – | 100% | Bagian produksi yang sampai ke pemakai. |
| **Pangsa** | – | kosong | Accounting: pangsa setiap pemasok. Jumlahnya 100%; satu pemasok boleh 'sisanya'. |
| **Statistik pemakaian** (Basis) | satuan aliran | kosong | Pembelian tahun dasar menurut catatan resmi, untuk kalibrasi. Tidak ikut dihitung. |
| **Faktor kalibrasi** (Basis) | – | 100% | Pengali pemakaian aliran ini di semua teknologi, supaya tahun dasar cocok dengan statistik. |

### Teknologi

| Variabel | Satuan | Bawaan | Arti |
|---|---|---|---|
| **Hasil** | satuan aliran per produk utama | kosong | Hasil per satuan produk utama. Produk utama sendiri 1. |
| **Pemakaian** | satuan aliran per produk utama | kosong | Pemakaian energi atau bahan per satuan produk utama. |
| **Porsi bahan baku** | – | 0% | Bagian yang tidak dibakar, jadi tidak menghasilkan CO2. |
| **Efisiensi** | – | kosong | Pilihan selain pemakaian: energi hasil dibagi energi masuk. Divo menghitung pemakaiannya. Pakai salah satu saja. |
| **Penurunan kinerja** | – | 0% | Tambahan pemakaian energi setiap tahun umur alat, sejak dibangun atau diretrofit. |
| **Kebutuhan campuran** | panas campuran per produk utama | kosong | Kebutuhan yang boleh dipenuhi beberapa bahan bakar. |
| **Pilihan campuran** | satuan aliran per panas campuran | kosong | Bahan bakar yang boleh dipakai. 100% berarti sama efisiennya. |
| **Pangsa campuran** | – | kosong | Accounting: pangsa setiap bahan bakar dalam campuran. |
| **CO2 proses** | CO2 per produk utama | 0 | CO2 bukan dari pembakaran, misalnya kalsinasi. |
| **Tingkat penangkapan** | – | 0% | Bagian CO2 yang ditangkap. |
| **Faktor CH4 pembakaran** | kg CH4 per satuan aliran | kosong | Menggantikan faktor CH4 bahan bakar itu khusus di teknologi ini, misalnya karena jenis tungkunya. |
| **Faktor N2O pembakaran** | kg N2O per satuan aliran | kosong | Menggantikan faktor N2O bahan bakar itu khusus di teknologi ini. |
| **Gas proses** | kg gas per produk utama | kosong | Gas rumah kaca dari proses, bukan pembakaran, misalnya N2O asam nitrat atau PFC peleburan aluminium. Tidak ikut ditangkap. |
| **Investasi** | mata uang per kapasitas | 0 | Investasi per satuan kapasitas tahunan. Bila pemasangan dan infrastruktur diisi terpisah, di sini cukup alatnya. |
| **Investasi pemasangan** | mata uang per kapasitas | 0 | Biaya pemasangan, ditambahkan ke investasi. |
| **Investasi infrastruktur** | mata uang per kapasitas | 0 | Biaya infrastruktur pendukung, misalnya gardu atau pipa. Ditambahkan ke investasi. |
| **Penurunan investasi** | – | 0% | Penurunan investasi setiap tahun sesudah tahun dasar, mengikuti tahun pasang. Berlaku untuk ketiga bagian investasi. |
| **Masa bangun** | tahun | 0 | Lama pembangunan. Menambah bunga selama pembangunan; tidak menunda tahun mulai beroperasi. |
| **Subsidi investasi** | – | 0% | Bagian investasi yang ditanggung subsidi. |
| **Porsi valuta asing** | – | 0% | Bagian biaya investasi yang dibayar menurut harga luar negeri. Diisi 100% saat harga dari paket LCT dipakai. Dipakai uji kurs di layar Sensitivitas. |
| **Biaya operasi** | mata uang per produk utama | 0 | Biaya operasi variabel di luar energi dan bahan. Dibayar sesuai produksi. |
| **Biaya operasi tetap** | mata uang per kapasitas | 0 | Dibayar setiap tahun selama alatnya berdiri, dipakai atau tidak. Bisa menjadi alasan pensiun dini. |
| **Biaya operasi tetap dari investasi** | – | 0% | Seperti biaya operasi tetap, tetapi diisi sebagai persen dari investasi per tahun. Bila keduanya diisi, keduanya dijumlahkan. |
| **Subsidi operasi** | – | 0% | Bagian biaya operasi yang ditanggung subsidi. |
| **Tingkat operasi** | produk utama per kapasitas | 100% | Pemakaian kapasitas paling tinggi dalam setahun. |
| **Faktor ketersediaan** | – | 100% | Bagian tahun saat alat bisa dipakai, sisanya untuk perawatan. Mengalikan tingkat operasi. |
| **Beban minimum** | – | 0% | Produksi paling rendah selama alatnya berdiri, dalam persen dari kapasitas. |
| **Penghematan operasi** | – | 0% | Penghematan energi dari perbaikan operasi. |
| **Tingkat diskonto** | – | 10% | Biaya modal teknologi ini, yaitu tingkat pengembalian yang diminta investor. Menghitung cicilan tahunannya. |
| **Umur** (Basis) | tahun | 20 | Umur pakai, dalam tahun. |
| **Kapasitas awal** (Basis) | kapasitas | kosong | Stok di tahun dasar menurut tahun pasang. Rincian = tahun pasang. |
| **Boleh dibangun** (Basis) | – | `ya` | Apakah kapasitas baru boleh dibangun. Pilihan: `ya`, `tidak`. |
| **Tahun tersedia** | angka | kosong | Tahun pertama teknologi ini boleh dibangun. Kosong berarti sudah tersedia. |
| **TRL** (Basis) | angka | kosong | Tingkat kesiapan teknologi, 1 sampai 9. Hanya untuk menyaring tabel; tidak ikut dihitung. |
| **Cara pensiun** (Basis) | – | `umur` | umur = utuh sampai umur habis; rata = 1/umur tiap tahun; weibull = bertahap. Pilihan: `umur`, `rata`, `weibull`. |
| **Cara pergantian** | – | `alami` | alami = menunggu umurnya habis; dini = boleh dipensiunkan lebih awal; perpanjang = umurnya boleh diperpanjang dengan biaya. Pilihan: `alami`, `dini`, `perpanjang`. |
| **Biaya perpanjangan** | mata uang per kapasitas | 0 | Biaya memperpanjang umur, dibayar sekali saat umurnya habis dan dicicil selama masa perpanjangan. |
| **Lama perpanjangan** | tahun | 10 | Tambahan umur setelah diperpanjang. Setiap alat hanya bisa diperpanjang satu kali. |
| **Biaya pembongkaran** | mata uang per kapasitas | 0 | Dibayar saat alatnya pensiun. |
| **Nilai sisa** | mata uang per kapasitas | 0 | Diterima saat alatnya pensiun, misalnya dari penjualan besi tua. |
| **Bentuk Weibull** (Basis) | angka | 3 | Bentuk kurva pensiun Weibull. |
| **Biaya retrofit** | mata uang per kapasitas | kosong | Biaya mengubah teknologi asal (Rincian) menjadi teknologi ini. |
| **Subsidi retrofit** | – | 0% | Bagian biaya retrofit yang ditanggung subsidi. |
| **Umur cicilan retrofit** (Basis) | tahun | kosong | Kosong berarti umur teknologi ini. |
| **Rencana pembangunan** | kapasitas | 0 | Accounting: kapasitas baru di tahun tertentu. Kekurangannya dibangun otomatis. |
| **Rencana retrofit** | kapasitas | kosong | Accounting: kapasitas teknologi asal (Rincian) yang diubah di tahun tertentu. |
| **Rencana pensiun dini** | kapasitas | 0 | Accounting: kapasitas yang dipensiunkan lebih awal di tahun tertentu. Yang tertua lebih dulu. |
| **Rencana perpanjangan** | kapasitas | 0 | Accounting: kapasitas habis umur yang diperpanjang di tahun tertentu. |
| **Kapasitas maksimum** | kapasitas | kosong | Kapasitas terpasang paling besar, misalnya karena lahan atau izin. Kosong berarti tidak dibatasi. |
| **Luas tersedia** | luas | kosong | Luas atap atau lahan yang bisa dipakai. Dibagi kebutuhan luas menjadi kapasitas maksimum. |
| **Kebutuhan luas** | luas per kapasitas | kosong | Luas yang dibutuhkan setiap satuan kapasitas, misalnya m2/kW untuk PLTS. |
| **Pangsa pasokan maksimum** | – | kosong | Bagian paling besar dari pasokan aliran yang dihasilkannya, misalnya batas serapan listrik PLTS. |

### Batas

| Variabel | Satuan | Bawaan | Arti |
|---|---|---|---|
| **Minimum** | menurut batasnya | kosong | Batas bawah. Kosong berarti tidak ada. |
| **Maksimum** | menurut batasnya | kosong | Batas atas. Kosong berarti tidak ada. Batas emisi boleh negatif. |
| **Laju minimum** | – | kosong | Pertumbuhan paling rendah kapasitas baru terhadap tahun lalu. |
| **Laju maksimum** | – | kosong | Pertumbuhan paling tinggi kapasitas baru terhadap tahun lalu. |
| **Dasar laju** | menurut batasnya | 0 | Kapasitas baru terkecil yang dipakai sebagai dasar laju. |

### Pemasok

| Variabel | Satuan | Bawaan | Arti |
|---|---|---|---|
| **Harga** | mata uang per satuan aliran | kosong | Harga beli per satuan. Kosong berarti pemasok ini belum dipakai. Untuk REC, harga per MWh yang ditutup. |
| **Pajak energi** | mata uang per satuan aliran | 0 | Pajak per satuan yang dibeli. |
| **Faktor emisi Scope 2** | CO2 per satuan aliran | kosong | CO2 per satuan menurut jaringan tempatnya mengalir (berbasis lokasi). Kosong berarti sama dengan alirannya. |
| **Faktor emisi Scope 2 pasar** | CO2 per satuan aliran | kosong | CO2 per satuan menurut kontraknya (berbasis pasar). Kosong berarti sama dengan yang berbasis lokasi. |
| **Volume minimum** | satuan aliran | kosong | Volume per tahun yang wajib dibeli selama masa kontrak. |
| **Volume maksimum** | satuan aliran | kosong | Volume paling banyak per tahun. Kosong berarti tidak dibatasi. |
| **Tahun mulai** | angka | kosong | Tahun pertama bisa dibeli. Kosong berarti sejak tahun dasar. |
| **Tahun selesai** | angka | kosong | Tahun terakhir bisa dibeli. Kosong berarti sampai tahun akhir. |
| **Biaya beban** | mata uang per MW | 0 | Biaya per MW daya tersambung per tahun. Tarif per kVA per bulan boleh ditulis apa adanya, misalnya Rp/kVA/bulan. |
| **Daya tersambung** | MW | 0 | Daya yang tetap dibayar walau pemakaiannya lebih rendah. Di atasnya, daya mengikuti pembelian. |
| **Batas daya** | MW | kosong | Daya tersambung paling besar. Kosong berarti tidak dibatasi. |
| **Faktor beban** | – | 100% | Pemakaian rata-rata dibagi daya tersambung. Bila dayanya dalam kVA, kalikan juga dengan faktor daya. |
| **Rencana pembelian** | satuan aliran | 0 | Accounting: listrik yang ditutup REC ini per tahun, paling banyak sebesar pembeliannya. |

<!-- akhir -->

## Jenis batas

<!-- tabel:batas -->

| Jenis | Yang dibatasi | Isian |
|---|---|---|
| **Pangsa teknologi** | Pangsa satu atau beberapa teknologi terhadap pasokan suatu aliran. | minimum, maksimum |
| **Pangsa campuran** | Pangsa satu bahan bakar dalam campuran suatu teknologi. | minimum, maksimum |
| **Pembangunan** | Kapasitas baru per tahun. | minimum, maksimum, laju minimum, laju maksimum, dasar laju |
| **Stok** | Kapasitas terpasang. | minimum, maksimum |
| **Pasokan** | Maksimum membatasi pembelian; minimum mewajibkan pemakaian. | minimum, maksimum |
| **Emisi** | CO2 bersih seluruh model, atau proses tertentu. | maksimum |
| **Anggaran karbon** | Jumlah CO2 bersih beberapa tahun sekaligus. Hanya optimasi seluruh periode yang memakainya. | maksimum |
| **Retrofit** | Kapasitas yang diretrofit per tahun. Teknologi diisi asal; tujuan. | maksimum |

<!-- akhir -->

## Jenis pemasok

<!-- tabel:pemasok -->

| Jenis | Arti |
|---|---|
| **Pembelian** | Dibeli dari luar tanpa ikatan volume, misalnya pemasok bahan bakar kedua atau golongan tarif lain. |
| **Kontrak** | Pembelian dengan masa kontrak serta volume minimum dan maksimum, misalnya PPA. |
| **REC** | Sertifikat listrik terbarukan. Hanya mengurangi Scope 2 berbasis pasar, tidak menambah listrik. |

<!-- akhir -->
