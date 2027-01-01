# Dokumentasi Divo

Divo adalah perangkat lunak pemodelan untuk menjawab satu pertanyaan: **bagaimana sebuah industri menurunkan emisinya, dan berapa biayanya?** Dokumentasi ini menjelaskan semuanya dari pemasangan sampai asal setiap rumus.

## Pilih titik mulai

| Anda ingin | Buka |
|---|---|
| Memasang Divo | [Memasang](install.md) |
| Belajar memakainya | [Tutorial](tutorial.md), dua belas langkah, sekitar satu setengah jam |
| Mencari cara kerja satu layar | [Panduan layar](guide.md) |
| Menulis rumus di sel | [Expression](expression.md), 39 fungsi |
| Memahami cara hitungnya | [Konsep dasar](concepts.md), lalu [Rumus inti](model.md) |
| Memeriksa asal rumus dan data | [Sumber](sources.md) |
| Mengutip Divo di laporan | [Cara mengutip](sources.md#cara-mengutip-divo) |

## Yang bisa dikerjakan

- Memodelkan rantai proses satu pabrik atau satu sektor: produk, alat, energi, bahan, dan umur alatnya.
- Mencari kombinasi teknologi termurah, tahun demi tahun atau untuk seluruh periode, atau menghitung akibat dari rencana yang Anda tentukan sendiri.
- Membandingkan skenario: harga karbon, batas emisi, harga energi, ketersediaan teknologi.
- Memilih asal listrik: PLN, PLTS atap, PPA, REC, dan kogenerasi.
- Menerapkan teknologi rendah karbon dari daftar bawaan yang setiap angkanya bersumber.
- Menggambar diagram proses pabrik dan memeriksa neraca massa dan energinya.
- Membaca hasil lewat grafik, neraca, Sankey, biaya-manfaat, dan kurva abatement, lalu membuat laporan PDF, Word, atau PowerPoint.
- Memuat beberapa pabrik dalam satu proyek, dengan batas emisi per pabrik atau gabungan.
- Memecah penyebab perubahan emisi.
- Menghitung gas rumah kaca selain CO2 dalam CO2e.
- Menguji angka mana yang paling menentukan hasil, juga dengan simulasi Monte Carlo.
- Menghitung siapa membayar, siapa mendapat apa, dan siapa menanggung risiko dari sebuah investasi.

## Yang belum bisa

- Listrik per jam, baterai, dan tarif beban puncak.
- Beberapa wilayah sekaligus.
- Aliran bahan antarpabrik.
- Keputusan bilangan bulat, misalnya "bangun satu atau dua kiln".

## Asal-usulnya

Rumus intinya mengikuti manual pemodelan yang sudah terbit (Hanaoka dkk., 2015), dan persoalannya diselesaikan dengan HiGHS. Kode Divo ditulis sendiri. Setiap rumus di dokumentasi ini menyebut asalnya, dan daftar pustakanya ada di [Sumber](sources.md).

Divo tidak berafiliasi dengan ketiga lembaga itu dan tidak disahkan oleh mereka.

## Lisensi

Divo gratis dan bersumber terbuka dengan lisensi Apache 2.0. Anda boleh memakainya untuk pekerjaan komersial, mengubahnya, dan membagikannya, selama lisensinya disertakan. Ketentuan data pihak ketiga ada di [NOTICE](../../NOTICE).
