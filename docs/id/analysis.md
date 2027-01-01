# Analisis hasil

Semua analisis membaca hasil yang tersimpan beserta salinan datanya. Tidak ada yang mengubah hasil. Kecuali disebut lain, cara hitung di halaman ini **rumus Divo** atau rumus ekonomi teknik yang umum.

## Neraca

Untuk setiap aliran dan tahun:

$$\text{produksi} + \text{pembelian} + \text{kekurangan} = \text{pemakaian} + \text{permintaan} + \text{hilang} + \text{kelebihan}$$

*Kode: `analysis.balance`*

Energi ditulis dalam TJ lewat nilai kalornya, sehingga bahan bakar yang satuannya berbeda bisa dijumlahkan.

## Sankey

Lebar garisnya diambil dari neraca. Bila energi yang masuk ke satu proses lebih besar daripada yang keluar, selisihnya digambar sebagai "terpakai dan hilang di proses". Kode: `analysis.sankey`.

## Biaya per satuan produk

$$c_l = c^{\text{operasi}} + \sum_k e_{l,k} \, \pi_k + \tau \, q_l + c^{\text{inv}} - \sum_k b_{l,k} \, \pi_k$$

*Rumus Divo. Kode: `analysis.Costs`*

$\pi_k$ adalah nilai aliran $k$, $q_l$ emisinya per satuan produk, dan $b_{l,k}$ hasil sampingnya.

- Di mode **optimasi**, $\pi_k$ adalah **harga bayangan** dari solver: biaya untuk memasok satu satuan tambahan.
- Di mode **accounting**, $\pi_k$ adalah biaya rata-rata pasokan, tanpa pengurangan hasil samping.
- Pabrik yang sudah berdiri tidak dibebani cicilan, karena cicilannya tetap harus dibayar apa pun pilihannya.
- Batas emisi yang mentok dihitung sebagai harga karbon tambahan sebesar harga bayangannya.

Tab **Pilihan teknologi** memakai angka ini untuk menjelaskan mengapa sebuah teknologi terpilih atau tidak.

## Kurva biaya abatement

$$\text{biaya abatement} = \frac{c_{\text{langkah}} - c_{\text{acuan}}}{q_{\text{acuan}} - q_{\text{langkah}}}$$

*Definisi umum kurva biaya abatement marginal (MACC). Pilihan biaya dan acuannya adalah rumus Divo. Kode: `analysis.macc`*

- Biaya memakai tingkat diskonto sosial, tanpa pajak dan subsidi. Tingkatnya bisa diganti di layar.
- CO2 mencakup Scope 1, listrik, dan produk antara yang dipakai.
- Acuannya teknologi yang paling banyak berproduksi di tahun itu, dan bisa diganti.
- Lebar batang adalah potensi, dibatasi batas pangsa dan kapasitas.

Setiap langkah dibandingkan satu per satu dengan acuannya. **Potensi dua langkah yang menggantikan acuan yang sama tidak boleh dijumlahkan.**

## Kurva abatement berurutan

Langkahnya sama dengan kurva di atas, tetapi diterapkan satu per satu. Mulai dari keadaan hasil perhitungan, Divo mencoba setiap langkah yang tersisa, menerapkan yang biayanya paling rendah per ton sebanyak yang bisa, lalu menghitung ulang langkah sisanya dari keadaan baru.

$$\text{biaya}_i = \frac{H_i - H_{i-1}}{E_{i-1} - E_i}$$

*Rumus Divo. Kode: `analysis.sequential`*

$H_i$ adalah biaya sistem seluruh pabrik sesudah $i$ langkah, dan $E_i$ emisinya. Keduanya mengikuti rantai pasokan: perubahan di satu proses ikut mengubah kebutuhan, biaya, dan emisi produk antara yang dipakainya. Karena itu potensinya boleh dijumlahkan, dan jumlahnya sama dengan emisi awal dikurangi emisi akhir. Urutannya urutan penerapan, sehingga biaya satu langkah bisa lebih rendah daripada langkah sebelumnya.

## Penyebab perubahan emisi

Selisih emisi antara dua keadaan, yaitu dua skenario pada satu tahun atau dua tahun, dipecah menjadi enam penyebab: jumlah produksi, pemakaian energi per produk, ganti bahan bakar, faktor listrik, emisi proses, dan penangkapan CO2. Emisinya Scope 1 bersih ditambah Scope 2 pada basis proyek. Untuk proses $p$ dan bahan bakar atau listrik $j$, emisinya ditulis sebagai hasil kali:

$$v_{pj} = D \cdot \frac{E_p}{D} \cdot \frac{q_{pj}}{E_p} \cdot f_j$$

*Pemilihan faktornya rumus Divo. Kode: `decomposition.breakdown`*

$D$ jumlah produksi, $E_p$ energi proses $p$, $q_{pj}$ pemakaian $j$ di proses itu, dan $f_j$ faktor emisinya. Pengaruh faktor $k$ atas selisihnya:

$$\Delta V_k = \sum_{p,j} \frac{v^{1}_{pj} - v^{0}_{pj}}{\ln v^{1}_{pj} - \ln v^{0}_{pj}} \ln \frac{x^{1}_{k,pj}}{x^{0}_{k,pj}}$$

*Asal: LMDI aditif, Ang (2005); nilai nol ditangani menurut Ang dan Liu (2007). Kode: `decomposition.compare`*

$x_{k,pj}$ adalah faktor ke-$k$, dan pangkat 0 serta 1 menandai keadaan awal dan akhir. Jumlah semua pengaruh sama persis dengan selisih emisinya, tanpa sisa. Emisi proses dan CO2 yang ditangkap masing-masing dipecah menjadi produksi dan jumlah per produk. Bahan yang tidak bisa diubah ke satuan energi tidak punya suku pangsa. Rujukannya ada di [Sumber](sources.md).

## Simulasi Monte Carlo

Angka tidak pasti yang Anda pilih, dari daftar yang sama dengan uji sensitivitas, diubah sekaligus. Setiap hitungan menarik satu nilai untuk setiap angka, saling bebas: rata antara batas bawah $a$ dan atas $b$, atau segitiga bila ada nilai yang paling mungkin. Untuk bilangan acak $u$ antara 0 dan 1:

$$x = a + u \, (b - a)$$

*Rumus statistik umum. Bentuk segitiga memakai kebalikan distribusinya. Kode: `montecarlo.quantile`*

P10, P50, dan P90 adalah persentil dari semua hitungan yang berhasil. Hubungan antarangka, misalnya harga gas dan batu bara, tidak dimodelkan. Benih yang sama memberi hasil yang sama. Bawaannya 500 hitungan, paling banyak 10.000.

## Biaya-manfaat

Selisih terhadap skenario acuan didiskonto ke tahun dasar:

$$\text{NPV} = - \sum_{t} \frac{C_t - C^{\text{acuan}}_t}{(1 + r)^{t - t_0}}$$

*Rumus nilai kini yang umum. Kode: `analysis.cost_benefit`*

$$\text{biaya per ton} = \frac{\sum_t (C_t - C^{\text{acuan}}_t) / (1+r)^{t-t_0}}{\sum_t (Q^{\text{acuan}}_t - Q_t)}$$

*Emisinya tidak didiskonto. Kode: `analysis.cost_benefit`*

- Investasi dihitung sebagai cicilan selama masa simulasi. Aset yang umurnya melewati tahun akhir karena itu tidak membebani seluruh biayanya.
- Pajak dan subsidi hanya memindahkan uang, jadi ditampilkan terpisah.
- Manfaat kesehatan atau iklim tidak dihitung.

## Kalibrasi

Hasil tahun dasar dibandingkan dengan statistik. Faktor yang diusulkan untuk setiap energi:

$$k^{\text{baru}} = k \cdot \frac{E^{\text{stat}} - E^{\text{model}} + E^{\text{proses}}}{E^{\text{proses}}}$$

*Asal: Hanaoka dkk. (2015), persamaan 40 dan 41, disesuaikan untuk energi yang diproduksi sendiri. Kode: `analysis.calibration`*

Bila energi itu seluruhnya dibeli dan hanya dipakai proses, rumusnya menjadi statistik dibagi hasil model. Pemakaian energi di semua proses dikalikan faktor ini, untuk semua tahun. Statistik emisi hanya dibandingkan, tidak diubah menjadi faktor.

## Neraca alat di gambar pabrik

Untuk setiap alat di PFD, bagi massa dan bagi energi:

$$\Delta = m_{\text{masuk}} (1 - w) - m_{\text{keluar}} \qquad \Delta_{\%} = \frac{100 \, \Delta}{\max(m_{\text{masuk}}, m_{\text{keluar}})}$$

*Rumus Divo, dari kekekalan massa dan energi. Kode: `pfd.neraca`*

$w$ adalah kehilangan yang wajar. Alat ditandai bila persennya melewati toleransi lembarnya, bawaannya 2%. Garis tanpa angka membuat neracanya berstatus "kurang data", bukan nol. Tidak ada angka PFD yang dikirim ke solver.

## Variabel sendiri

Anda bisa menulis indikator dari hasil, misalnya emisi per ton semen. Rumusnya dihitung dari hasil setiap tahun dan tidak pernah masuk ke perhitungan.

## Uji sensitivitas

Setiap angka yang diuji diubah di salinan proyek, lalu skenarionya dihitung ulang penuh; tidak ada pendekatan linier. Di skenario optimasi pilihan teknologinya boleh berubah, di accounting rencananya tetap. Yang bisa diuji dan cara membacanya ada di [Panduan layar](guide.md#sensitivitas).

## Keuangan

Mode Keuangan memakai selisih dua skenario yang sudah dihitung, lalu membagikannya kepada para pihak menurut skema pembiayaan. Hasil teknisnya tidak berubah.

Penghematan tahun $t$, dalam uang tahun berjalan:

$$H_t = \left( C^{\text{acuan}}_t - C^{\text{skenario}}_t \right) (1 + \pi)^{t - t_0}$$

Cicilan tetap sesudah masa tenggang:

$$A = \frac{P \, r}{1 - (1 + r)^{-n}}$$

Indikator tiap pihak dan kemampuan bayar utang:

$$\text{NPV} = \sum_t \frac{F_t}{(1 + d)^{t - t_0}} \qquad \text{DSCR}_t = \frac{S_t}{B_t}$$

*Rumus keuangan umum, bukan dari manual acuan. Kode: `finance.evaluate`, `finance.npv`*

| Lambang | Arti |
|---|---|
| $C$ | biaya energi, bahan, harga karbon, pajak energi, operasi, dan pembongkaran |
| $\pi$ | inflasi |
| $P$, $r$, $n$ | pokok pinjaman, bunga, dan tenor dikurangi masa tenggang |
| $F_t$, $d$ | arus kas sebuah pihak dan imbal hasil yang dimintanya |
| $S_t$, $B_t$ | penghematan paket dan cicilannya di tahun itu |

Aturan setiap skema, sembilan risiko, dan ekspor Excel ada di [Panduan layar](guide.md#keuangan). Angkanya bukan nasihat investasi.
