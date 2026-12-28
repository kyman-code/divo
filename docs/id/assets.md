# Umur aset dan biaya

Manual acuan memakai satu angka investasi dan satu cara pensiun. Pabrik sungguhan lebih rumit: ada biaya pemasangan, bunga selama pembangunan, pembongkaran, dan pilihan memperpanjang umur. Semua rumus di halaman ini **rumus Divo**, kecuali disebut lain. Bila isiannya dibiarkan kosong, persoalan yang dihitung sama persis dengan rumus inti.

Lambang: $t$ tahun yang dihitung, $v$ tahun pasang, $t_0$ tahun dasar, $r$ tingkat diskonto, $n$ umur.

## Rincian investasi

$$I(v) = \left( I^{\text{alat}} + I^{\text{pasang}} + I^{\text{infra}} \right) (1 - \ell)^{v - t_0}$$

*Rumus Divo. Kode: `physics.build_cost`*

$\ell$ adalah penurunan harga per tahun, misalnya 2% untuk teknologi yang makin murah.

## Masa bangun

Dana pembangunan dianggap keluar merata selama $m$ tahun, rata-rata di tengah setiap tahun. Bunganya menambah cicilan:

$$B(r, m) = \frac{1}{m} \sum_{i=0}^{m-1} (1+r)^{i + 0.5}$$

*Rumus Divo. Kode: `physics.building`*

Cicilan per tahun menjadi $I(v) \, (1-\sigma) \, \phi(r,n) \, B(r,m)$. Tahun mulai operasinya tidak bergeser.

Contoh: masa bangun 3 tahun dan bunga 10% memberi $B = 1{,}157$, yaitu cicilan 15,7% lebih besar.

## Biaya operasi tetap

$$c^{\text{tetap}}_{s,t} = c^{\text{kap}}_{l,t} + q_{l,t} \, I(v)$$

*Rumus Divo. Kode: `physics.fixed_cost`*

Biaya ini dibayar untuk setiap satuan kapasitas yang berdiri, dipakai atau tidak. $c^{\text{kap}}$ adalah biaya per kapasitas dan $q$ persentase dari investasi.

## Tiga cara pergantian

Untuk setiap teknologi Anda memilih satu cara:

| Cara | Yang terjadi |
|---|---|
| **Alami** | Berhenti saat umurnya habis |
| **Boleh pensiun dini** | Solver boleh menghentikannya lebih awal bila itu menghemat |
| **Boleh diperpanjang** | Saat umurnya habis, bisa diperpanjang satu kali dengan biaya tertentu |

### Pensiun dini

Menghentikan satu satuan kapasitas lebih awal dinilai sebesar:

$$c^{D}_{s,t} = r_l \left( K_{l,t} - V_{l,t} \right) - c^{\text{tetap}}_{s,t}$$

*Rumus Divo. Kode: `physics.early_cost`*

$K$ adalah biaya pembongkaran dan $V$ nilai sisa. Keduanya tetap akan datang saat umur pabrik habis, jadi pensiun dini hanya memajukannya. Yang ditimbang karena itu bunganya selama setahun, dikurangi biaya tetap yang tidak lagi dibayar. Cicilan yang tersisa tidak ikut ditimbang karena tetap harus dilunasi.

Stok tahun dasar adalah data, jadi pensiun dini baru mungkin sesudahnya. Pensiun dini yang tidak menghemat apa pun tidak terjadi.

### Perpanjangan umur

$$c^{E}_{s,t} = I^{E}_{l,t} \, \phi(r_l, n^{E}_l) + c^{\text{tetap}}_{s,t}$$

*Rumus Divo, memakai faktor cicilan Hanaoka dkk. (2015), persamaan 33. Kode: `yearly.build_year`*

$I^E$ adalah biaya perpanjangan dan $n^E$ lamanya. Yang bisa diperpanjang paling banyak sebesar kapasitas yang umurnya habis tahun itu.

## Retrofit

Retrofit mengubah pabrik yang sudah berdiri menjadi teknologi lain, misalnya memasang CCS di kiln lama. Biayanya:

$$c^{M}_{s \to l,t} = I^{M}_{l,t} (1 - \sigma^{M}) \, \phi(r_l, n^{M}) + c^{\text{tetap}}_{l,t} - c^{\text{tetap}}_{s,t}$$

*Asal: retrofit di Hanaoka dkk. (2015), persamaan 27, 28, dan 34. Selisih biaya tetap adalah rumus Divo. Kode: `yearly.build_year`*

## Biaya sistem dan sisa nilai

**Biaya sistem** setahun adalah cicilan + operasi + biaya tetap + energi dan bahan + pembongkaran − nilai sisa. Pembongkaran dan nilai sisa dicatat penuh di tahun pensiun.

**Sisa nilai** aset yang dihentikan lebih awal dihitung garis lurus:

$$W_{s,t} = I(v) \cdot \frac{\text{sisa umur}}{n}$$

*Rumus Divo, penyusutan garis lurus. Kode: `physics.evaluate`*

Angka ini hanya dilaporkan, untuk melihat besarnya aset yang terlantar. Solver tidak menimbangnya.
