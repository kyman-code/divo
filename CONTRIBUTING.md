# Contributing to Divo

*Bahasa Indonesia ada di bagian bawah.*

Thank you for helping. Reports, corrections of data, translations, and code are all welcome, in English or Indonesian.

## Reporting a problem

Open an [issue](https://github.com/kyman-code/divo/issues/new/choose). For a wrong number, attach the smallest project that shows it, or the steps starting from a built-in example. **Do not attach company data**: a `.divo` file also contains its older versions.

## Correcting technology data

Every number in `src/divo/data/lct.json` needs a source that anyone can open, with the page or table, the price year, and the region. Corrections without a source cannot be accepted, even if the number looks more reasonable.

## Changing the code

```powershell
python -m pip install -e ".[test,excel]"
```

```powershell
python -m pytest
```

1. Keep the calculation engine free of new dependencies. It must also run in the browser.
2. A change to a formula needs a hand calculation in the tests and an update in `docs/id` and `docs/en`, including the origin of the formula.
3. Text on screen is written in Indonesian in the code, with its English counterpart in `src/divo/app/web/bahasa-en.json`. `python tools/bahasa.py` lists missing translations.
4. Tables in the documentation come from the code. Run `python tools/dokumen.py` after changing variables, fuels, technologies, or the in-app guide.
5. Do not copy code, icons, or text from other software.

Preview the website with `python tools/situs.py --buka`.

By contributing you agree that your work is licensed under [Apache 2.0](LICENSE).

---

# Ikut mengembangkan Divo

Laporan, perbaikan data, terjemahan, dan kode semuanya diterima, dalam bahasa Indonesia atau Inggris.

- **Melaporkan masalah**: buka [issue](https://github.com/kyman-code/divo/issues/new/choose). Untuk angka yang salah, lampirkan proyek terkecil yang menunjukkannya, atau langkahnya dari contoh bawaan. **Jangan melampirkan data perusahaan**: berkas `.divo` juga memuat versi lamanya.
- **Memperbaiki data teknologi**: setiap angka harus punya sumber yang bisa dibuka siapa saja, beserta halaman, tahun harga, dan wilayahnya.
- **Mengubah rumus**: sertakan hitungan tangan di uji, dan perbarui `docs/id` serta `docs/en` termasuk asal rumusnya.
- **Mengubah teks layar**: tulis dalam bahasa Indonesia di kode, lalu isi padanannya di `src/divo/app/web/bahasa-en.json`.
- **Tabel dokumentasi** berasal dari kode. Jalankan `python tools/dokumen.py` setelah mengubah variabel, bahan bakar, teknologi, atau panduan di aplikasi.
