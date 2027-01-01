# Rumus inti

Halaman ini memuat rumus yang dipakai untuk setiap tahun perhitungan. Di bawah setiap rumus tertulis asalnya dan letaknya di kode.

**Asal rumus.** Nomor persamaan mengacu ke Hanaoka dkk. (2015), bagian I.2.1, halaman 36–50; lihat [Sumber](sources.md#model-yang-menjadi-acuan). Notasi di halaman ini milik Divo dan lebih ringkas daripada notasi manual. Tulisan **Rumus Divo** berarti rumus itu tidak ada di manual.

## Lambang

| Lambang | Arti |
|---|---|
| $t$ | tahun yang dihitung |
| $s$ | satu kelompok kapasitas: teknologi $l$, tahun bangun $b$, tahun kinerja $v$ |
| $k$ | aliran: energi, bahan, atau produk |
| $X_{s}$ | aktivitas (produksi) kelompok $s$ selama tahun $t$ |
| $S_{s}$ | kapasitas kelompok $s$ yang berdiri di tahun $t$ |
| $R_{l}$ | kapasitas baru teknologi $l$ |
| $M_{s,l}$ | kapasitas $s$ yang diretrofit menjadi teknologi $l$ |
| $F_{s,k}$ | bagian campuran bahan bakar yang diisi aliran $k$ |
| $P_{j}$ | pembelian dari pemasok $j$ |
| $D_{s}$, $E_{s}$ | kapasitas yang dipensiunkan dini dan yang diperpanjang umurnya |

Tahun kinerja $v$ sama dengan tahun bangun, kecuali untuk kapasitas yang pernah diretrofit: di sana $v$ adalah tahun retrofitnya. Yang dicari solver adalah $X$, $R$, $M$, $F$, $P$, $D$, dan $E$. Semuanya tidak boleh negatif.

## Pemakaian energi

$$e_{s,k,t} = e_{l,k}(v) \cdot (1 - \xi_{l,t}) \cdot (1 + a_l)^{t - v}$$

*Asal: Hanaoka dkk. (2015), persamaan 3. Faktor $(1+a)^{t-v}$ adalah rumus Divo. Kode: `physics.coef`*

$e_{l,k}(v)$ adalah pemakaian energi per satuan produk untuk pabrik yang dipasang di tahun $v$. $\xi$ adalah penghematan operasi, dan $a$ penurunan kinerja per tahun karena umur. Pemakaian bahan (bukan energi) tidak dikalikan kedua faktor itu.

Contoh: kiln memakai 3,2 GJ/t, dihemat 5%, dan menurun 0,5% per tahun. Pada tahun kesepuluh pemakaiannya $3{,}2 \times 0{,}95 \times 1{,}005^{10} = 3{,}195$ GJ/t.

## Emisi CO2

Bagian bahan bakar yang benar-benar dibakar:

$$g_{s,k,t} = e_{s,k,t} \cdot (1 - U_{l,k})$$

*Asal: Hanaoka dkk. (2015), persamaan 2. Kode: `physics.coef`*

$U$ adalah bagian yang dipakai sebagai bahan baku, sehingga tidak menjadi CO2.

CO2 bersih satu kelompok kapasitas:

$$Q_{s,t} = (1 - d_l)\left( f^{0}_{l} + \sum_k f_k \, g_{s,k,t} \right) X_{s} - d_l \left( \sum_k h_k \, g_{s,k,t} \right) X_{s}$$

*Asal: suku pertama Hanaoka dkk. (2015), persamaan 1 dan 2. Suku kedua (CO2 biogenik yang ditangkap) adalah rumus Divo. Kode: `physics.net_co2`*

| Lambang | Arti |
|---|---|
| $f^{0}_{l}$ | CO2 dari reaksi proses per satuan produk, misalnya kalsinasi |
| $f_k$ | faktor emisi fosil bahan bakar $k$ |
| $h_k$ | faktor emisi biogenik bahan bakar $k$ |
| $d_l$ | bagian CO2 yang ditangkap |

CO2 biogenik tidak dihitung sebagai emisi. Bila ditangkap dan disimpan, jumlahnya mengurangi emisi bersih, sehingga hasilnya bisa negatif.

## Gas rumah kaca selain CO2

Hanya dihitung bila cakupan gas proyek **CO2e**.

$$E_{s,t} = Q_{s,t} + \sum_g \text{GWP}_g \left( \sum_k \phi_{g,k} \, g_{s,k,t} + \theta_{g,l} \right) X_{s}$$

*Rumus Divo. Nilai GWP 100 tahun dari tabel GHG Protocol (AR4, AR5, atau AR6; bawaan AR5). Kode: `physics.other_gases`*

| Lambang | Arti |
|---|---|
| $\phi_{g,k}$ | massa gas $g$ (CH4 atau N2O) per satuan bahan bakar $k$ yang dibakar; angka per teknologi menggantikan angka bahan bakar |
| $\theta_{g,l}$ | massa gas $g$ dari proses per satuan produk |

Gas ini tidak ikut ditangkap, dan tetap dihitung untuk biomassa. Batas emisi dan harga karbon bisa memilih mengenai CO2 saja atau CO2e.

## Batas emisi

$$\sum_{s} Q_{s,t} + \text{Scope 2}_t \le \hat{Q}_t$$

*Asal: Hanaoka dkk. (2015), persamaan 4. Pilihan memasukkan Scope 2 adalah rumus Divo. Kode: `yearly.build_year`, `EmissionLimit`*

Batasnya bisa berlaku untuk seluruh industri atau hanya proses tertentu.

## Neraca dan permintaan

$$\sum_{s} o_{s,k} \, \eta_{k} \, X_{s} + \sum_{j} P_{j,k} \ge \sum_{s} e_{s,k,t} \, X_{s} + \sum_{s} F_{s,k} + D_{k,t}$$

*Asal: Hanaoka dkk. (2015), persamaan 8 dan 9. Kode: baris "Permintaan" dan "Neraca" di `yearly.build_year`*

Untuk setiap aliran, yang dihasilkan dan dibeli harus cukup untuk yang dipakai dan diminta. $o_{s,k}$ adalah hasil per satuan aktivitas, dan $\eta_k$ bagian yang sampai setelah hilang di penyaluran. $D_{k,t}$ hanya terisi untuk produk akhir.

## Kapasitas

$$X_{s} \le S_{s,t} \cdot \Lambda_{l,t} \cdot A_{l,t}$$

*Asal: Hanaoka dkk. (2015), persamaan 7. Faktor ketersediaan $A$ adalah rumus Divo. Kode: baris "Kapasitas" di `yearly.build_year`*

$\Lambda$ adalah tingkat operasi. Bila beban minimum $\lambda$ diisi, berlaku juga:

$$X_{s} \ge S_{s,t} \cdot \Lambda_{l,t} \cdot \lambda_{l,t}$$

*Rumus Divo. Kode: baris "Beban minimum" di `yearly.build_year`*

## Stok dan pensiun

Kapasitas yang tersisa dari tahun lalu, ditambah yang dibangun dan yang masuk lewat retrofit, dikurangi yang keluar:

$$S_{s,t} = r_{l}(t-b) \, S_{s,t-1} + R_{l,t} + M^{\text{masuk}}_{s,t} - M^{\text{keluar}}_{s,t} - D_{s,t} + E_{s,t}$$

*Asal: Hanaoka dkk. (2015), persamaan 22, 23, 27, dan 28. Pensiun dini $D$ dan perpanjangan $E$ adalah rumus Divo. Kode: `physics.carry_over`, `YearModel.stock_after`*

$r_l$ adalah bagian yang bertahan. Ada tiga cara mengisinya:

| Cara pensiun | Bagian yang bertahan di umur $n$ | Asal |
|---|---|---|
| `umur` (bawaan) | 1 sampai umurnya habis, lalu 0 | Rumus Divo |
| `weibull` | $1 - \beta \, n^{\beta-1} / T^{\beta}$ | Hanaoka dkk. (2015), persamaan 26 |
| `rata` | $1 - 1/T$ | Pensiun merata, cara yang lebih lama |

$T$ adalah umur pabrik dan $\beta$ bentuk kurva Weibull. Retrofit paling banyak sebesar stok yang tersisa. Umur pabrik yang diretrofit tetap dihitung dari tahun bangun aslinya.

## Pembangunan

$$R^{\min}_{t} \le \sum_{l} R_{l,t} \le R^{\max}_{t}$$

$$(1 + \gamma^{\min}) \, R_{t-1} \le R_{t} \le (1 + \gamma^{\max}) \cdot \max(R_{t-1}, R^{0})$$

*Asal: Hanaoka dkk. (2015), persamaan 16 sampai 19. Kode: `BuildLimit` di `yearly.build_year`*

$\gamma$ adalah laju pertumbuhan pembangunan. $R^0$ adalah titik awal, supaya teknologi yang belum pernah dibangun tetap bisa mulai.

## Pangsa, stok, dan pasokan

Pangsa sekelompok teknologi $G$ dari seluruh pasokan aliran $k$:

$$\theta^{\min} \cdot Z_k \le \sum_{s \in G} o_{s,k} \, \eta_k \, X_s \le \theta^{\max} \cdot Z_k$$

*Asal: Hanaoka dkk. (2015), persamaan 10 sampai 13. Kode: `ShareLimit`*

$Z_k$ adalah seluruh pasokan aliran itu, yaitu sisi kiri neraca di atas. Batas yang sama bisa dipasang pada campuran bahan bakar satu teknologi (`MixLimit`, rumus Divo).

$$S^{\min}_{t} \le \sum_{s \in G} S_{s,t} \le S^{\max}_{t}$$

*Asal: Hanaoka dkk. (2015), persamaan 20 dan 21. Kode: `StockLimit`*

$$\sum_{j} P_{j,k} \le P^{\max}_{k,t} \qquad \sum_{s} e_{s,k,t} \, X_{s} \ge e^{\min}_{k,t}$$

*Asal: Hanaoka dkk. (2015), persamaan 5 dan 6. Batas atas berlaku untuk pembelian dan batas bawah untuk pemakaian. Kode: `SupplyLimit`*

## Cicilan investasi

$$\phi(r, n) = \frac{r (1+r)^{n}}{(1+r)^{n} - 1}$$

*Asal: Hanaoka dkk. (2015), persamaan 33. Kode: `physics.crf`*

$$C^{\text{inv}}_{l,t} = I_{l,t} \, (1 - \sigma_l) \, \phi(r_l, n_l)$$

*Asal: Hanaoka dkk. (2015), persamaan 32 dan 34. Kode: `physics.pay_factor`*

$I$ adalah investasi per satuan kapasitas, $\sigma$ bagian yang disubsidi, $r$ tingkat diskonto teknologi itu, dan $n$ umur cicilannya. Bila $r = 0$, cicilannya $I/n$.

Contoh: investasi 160 USD/t, diskonto 10%, umur 25 tahun. Faktornya 0,1102, jadi cicilannya 17,63 USD/t per tahun.

Cicilan dari tahun-tahun lalu tetap dilaporkan, tetapi tidak memengaruhi pilihan tahun ini karena tetap harus dibayar.

## Fungsi tujuan

Untuk setiap tahun, solver mencari keputusan yang meminimalkan:

$$\min \; C^{\text{bangun}} + C^{\text{operasi}} + C^{\text{beli}} + C^{\text{karbon}} + C^{\text{akhir}}$$

*Asal: Hanaoka dkk. (2015), persamaan 37 dan 39, diperluas. Kode: `yearly.build_year`, `physics.evaluate`*

| Suku | Isi |
|---|---|
| $C^{\text{bangun}}$ | $\sum R_l \, C^{\text{inv}}_l$, ditambah cicilan retrofit dan perpanjangan umur |
| $C^{\text{operasi}}$ | $\sum X_s \, c_l (1 - \sigma^{c}_l)$ dan biaya tetap $\sum S_s \, c^{\text{tetap}}_l$ |
| $C^{\text{beli}}$ | $\sum P_j (p_j + \text{pajak}_j)$, biaya beban daya, dan REC |
| $C^{\text{karbon}}$ | $\tau_t \cdot \sum Q_s$, ditambah Scope 2 bila dipilih |
| $C^{\text{akhir}}$ | selisih bunga dari pensiun dini, lihat [Umur aset dan biaya](assets.md) |

## Seluruh periode

Bila skenario memakai seluruh periode, semua tahun diselesaikan dalam satu model. Persamaan setiap tahunnya sama dengan di atas, disambung oleh kapasitas yang terbawa ke tahun berikutnya. Yang diminimalkan:

$$\min \; \sum_{t} \frac{C_t}{(1 + r)^{t - t_0}}$$

*Rumus Divo: nilai kini biaya tahunan. Kode: `horizon.optimize_horizon`*

- $C_t$ adalah biaya tahun $t$ yang dilaporkan, dengan semua cicilan yang masih berjalan, bersih dari subsidi investasi. $r$ adalah tingkat diskonto sosial, dan $t_0$ tahun dasar.
- Investasi masuk sebagai cicilan hanya untuk tahun yang ada di dalam periode.
- Batas laju pembangunan yang punya dasar minimum memerlukan satu pilihan ya atau tidak per batas per tahun, sehingga modelnya menjadi program bilangan bulat campuran.

Anggaran karbon $B$ untuk tahun $a$ sampai $b$ menjadi satu batas atas jumlah emisinya:

$$\sum_{t = a}^{b} Q_t \le B$$

*Rumus Divo. Kode: `horizon.optimize_horizon`*

Hasilnya dilaporkan tahun demi tahun lewat jalur yang sama dengan optimasi biasa, sehingga tabelnya bisa dibandingkan langsung.

## Banyak pabrik

Setiap pabrik punya modelnya sendiri dengan permintaan, kapasitas, dan batasnya. Tanpa batas gabungan, model-model itu diselesaikan sendiri-sendiri, sehingga hasil satu pabrik sama persis dengan proyek yang berisi pabrik itu saja, dan total adalah jumlahnya. Batas emisi atau anggaran karbon gabungan menyatukan semua pabrik ke dalam satu model:

$$\min \; \sum_{p} C_{p,t} \quad \text{dengan} \quad \sum_{p} Q_{p,t} \le L_t$$

*Rumus Divo. Kode: `plants.run`*

Penurunan emisi karena itu dipilih di pabrik yang paling murah menurunkannya. Tidak ada aliran bahan antarpabrik.

## Persamaan manual yang tidak dipakai

| Persamaan | Isi | Alasannya |
|---|---|---|
| 14, 15 | Pangsa antarwilayah | Divo menghitung satu wilayah |
| 29–31 | Kinerja rata-rata semua angkatan | Diganti perhitungan per angkatan |
| 35, 36, 38 | Tambahan biaya dan energi alat penangkap | Diisi langsung sebagai data teknologinya |
| 40, 41 | Kalibrasi tahun awal | Ada di [Analisis hasil](analysis.md#kalibrasi) |

## Perbedaan yang disengaja dari manual

1. **Kinerja per angkatan.** Manual memakai kinerja rata-rata stok. Divo menghitung setiap angkatan, sehingga pabrik paling hemat bisa dijalankan lebih dulu. Hasilnya sama bila kinerja semua angkatan sama. Bila berbeda dan ada kapasitas menganggur, biaya Divo bisa lebih rendah.
2. **Subsidi operasi** hanya mengurangi biaya operasi di luar energi. Di manual, subsidi itu juga mengurangi biaya energi.
3. **Biaya energi dihitung saat dibeli**, bukan saat dipakai. Listrik dari pembangkit sendiri karena itu tidak dibayar dua kali.
4. **Batas pasokan maksimum** berlaku untuk pembelian dan batas minimum untuk pemakaian. Bila energinya seluruhnya dibeli, keduanya sama dengan manual.
5. **CO2 biogenik yang ditangkap** mengurangi emisi bersih. Manual tidak membahasnya.
6. **Umur pabrik yang diretrofit** mengikuti tahun bangun aslinya, sedangkan efisiensinya mengikuti tahun retrofit.
7. **Pensiun dini, perpanjangan umur, dan rincian biaya** tidak ada di manual. Rumusnya di [Umur aset dan biaya](assets.md).

Kesesuaian dengan manual diuji dengan program pembanding yang ditulis terpisah; lihat [Pengujian](testing.md).
