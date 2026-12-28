# Pasokan energi

Manual acuan mengenal satu harga dan satu faktor emisi untuk setiap energi. Divo memperluasnya: satu aliran, misalnya listrik, boleh datang dari beberapa pemasok dengan harga, kontrak, dan emisi sendiri. Kecuali disebut lain, semua rumus di halaman ini **rumus Divo**.

## Jenis pemasok

| Jenis | Contoh | Yang khas |
|---|---|---|
| Beli | PLN, pembelian batu bara | Harga, pajak, biaya beban, faktor emisi |
| Kontrak | PPA surya atau angin | Volume minimum dan maksimum, masa kontrak |
| REC | Sertifikat energi terbarukan | Tidak membawa listrik, hanya mengubah Scope 2 berbasis pasar |
| Teknologi sendiri | PLTS atap, kogenerasi | Dimodelkan sebagai teknologi: ada investasi, umur, dan kapasitas |

## Neraca pemasok

$$\sum_{j} P_{j,k} + \sum_{s} o_{s,k} \, \eta_k \, X_s \ge \text{pemakaian}_k + D_{k,t}$$

*Asal: Hanaoka dkk. (2015), persamaan 8 dan 9, dengan pembelian dipecah per pemasok. Kode: `yearly.build_year`*

## Volume dan masa kontrak

$$P^{\min}_{j,t} \le P_{j,t} \le P^{\max}_{j,t} \quad \text{selama kontrak berlaku}$$

*Rumus Divo. Kode: baris "Volume" di `yearly.build_year`*

Di luar masa kontrak, pembeliannya nol.

## Daya tersambung dan biaya beban

Tarif listrik industri biasanya terdiri atas harga per kWh dan biaya beban per kapasitas sambungan. Daya yang dibayar:

$$C_{j,t} \cdot 8760 \cdot \kappa_{j} \ge P_{j,t} \qquad C_{j,t} \ge C^{0}_{j,t}$$

*Rumus Divo. Kode: baris "Daya tersambung" di `yearly.build_year`, `physics.Buy.power`*

$C$ adalah daya tersambung dalam MW, $\kappa$ faktor beban (rata-rata dibagi puncak), dan $C^0$ daya yang sudah tersambung. Biaya bebannya tarif per MW per tahun dikalikan $C$. Batas daya $C \le C^{\max}$ boleh diisi.

Contoh: membeli 52.560 MWh setahun dengan faktor beban 0,75 memerlukan sambungan $52560 / (8760 \times 0{,}75) = 8$ MW.

## PLTS atap dan batas lahan

Kapasitas pembangkit sendiri dibatasi luas yang tersedia:

$$S_{l,t} \le \frac{L^{\text{tersedia}}}{L^{\text{per MW}}}$$

*Rumus Divo, memakai batas stok Hanaoka dkk. (2015), persamaan 21. Kode: `StockLimit`*

Pangsa maksimumnya terhadap seluruh pasokan listrik juga bisa dibatasi, misalnya karena aturan sambungan.

## REC

$$\sum_{c} z_{c,j,t} \le P_{j,t}$$

*Rumus Divo. Kode: `yearly._green`*

$z_{c,j}$ adalah sertifikat $c$ yang menutup pembelian $j$. Jumlahnya paling banyak sebesar pembelian itu. Biayanya harga sertifikat dikalikan $z$.

## Scope 2 dua dasar

$$\text{Scope 2}^{\text{lokasi}} = \sum_{j} \varepsilon^{\text{lok}}_{j} \, P_{j}$$

$$\text{Scope 2}^{\text{pasar}} = \sum_{j} \varepsilon^{\text{psr}}_{j} \, \left( P_{j} - z_{j} \right)$$

*Asal: dua dasar pelaporan dari [GHG Protocol Scope 2 Guidance](sources.md#standar-dan-faktor-emisi). Penulisannya di model adalah rumus Divo. Kode: `physics.evaluate`*

- $z_j$ adalah bagian pembelian yang ditutup REC.
- Faktor pasar yang kosong mengikuti faktor lokasi pemasok itu. Faktor lokasi yang kosong mengikuti faktor alirannya.
- Listrik dari teknologi sendiri dihitung lewat Scope 1 bahan bakarnya.
- Batas emisi dan harga karbon memakai satu dasar yang Anda pilih. Bawaannya lokasi.

## Mengoptimasi satu sisi saja

| Mode | Yang ditentukan Anda | Yang dipilih solver |
|---|---|---|
| Optimasi biaya | Tidak ada | Semuanya |
| Optimasi pasokan | Teknologi dan campuran di pabrik | Asal energinya |
| Optimasi permintaan | Pangsa setiap pemasok | Teknologi pabrik |
| Accounting | Semuanya | Tidak ada |

Membandingkan keempatnya menunjukkan nilai dari merencanakan kedua sisi bersama. Contoh **Pasokan dan permintaan** di aplikasi sudah berisi perbandingan itu.

Yang belum ada: listrik per jam, baterai, dan tarif waktu beban puncak. Semua energi dihitung per tahun.
