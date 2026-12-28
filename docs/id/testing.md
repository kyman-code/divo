# Pengujian

Halaman ini menjawab: **seberapa bisa angka Divo dipercaya?** Setiap versi harus lolos lebih dari 1.600 uji otomatis yang ada di folder `tests` repositori ini. Yang terpenting adalah pembanding di bawah.

## Dibandingkan dengan program lain

Rumus yang sama ditulis dua kali: sekali di Divo, sekali di program pembanding yang sengaja tidak memakai satu pun modul Divo. Keduanya diberi soal acak yang sama, lalu hasilnya dibandingkan tahun demi tahun.

| Yang diuji | Pembanding | Jumlah soal | Toleransi |
|---|---|---|---|
| Rumus inti | `tests/manual_acuan.py`, ditulis langsung dari manual, diselesaikan lewat `scipy` | 40 proyek acak, masing-masing dua cara | Biaya 0,01%, emisi 0,1% |
| Umur aset dan rincian biaya | `tests/manual_aset.py` | 400 proyek acak | $10^{-6}$ relatif |
| Pasokan energi, REC, Scope 2 | `tests/manual_pasokan.py` | 400 proyek acak | $10^{-6}$ relatif |
| Neraca alat di PFD | `tests/manual_pfd.py` | 600 gambar acak | $10^{-6}$ relatif |
| Fungsi deret waktu | `numpy` | 300 rangkaian acak | $10^{-9}$ relatif |
| Operator dan fungsi hitungan | Python | 2.000 rumus acak | $10^{-9}$ relatif |

Bila soalnya tidak punya jawaban, keduanya harus gagal di tahun pertama yang sama.

Batas pembanding ini perlu diketahui: `scipy` juga memakai HiGHS, tetapi dengan metode titik interior. Yang benar-benar terpisah adalah rumus dan susunan modelnya, bukan pustaka solvernya.

## Hitungan tangan

Setiap persamaan juga diuji dengan contoh kecil yang dihitung tangan. Hitungannya ditulis di samping ujinya, di `tests/test_v01_hitungan_tangan.py` dan berkas lain, supaya bisa diperiksa siapa saja.

## Uji lain

| Uji | Yang dipastikan |
|---|---|
| Gas rumah kaca | CO2e sama dengan hitungan tangan, nilai GWP sama dengan tabel GHG Protocol, dan tanpa CO2e hasilnya tidak berubah |
| Sensitivitas | Hasil uji sama dengan menghitung ulang proyek yang angkanya diubah satu per satu |
| Keuangan | Arus kas dicocokkan dengan hitungan terpisah dari tabel hasil; rumus di ekspor Excel dihitung ulang dan harus sama dengan Divo |
| Dua mode | Hasil optimasi yang disalin ke accounting memberi energi, emisi, dan biaya yang sama |
| Kompatibilitas | Tanpa fitur baru, persoalan yang dikirim ke solver sama persis dengan v1.0 |
| Satuan | Contoh semen dan baja memberi hasil yang sama dalam satuan apa pun |
| Contoh acuan | Hasil contoh tidak berubah tanpa alasan yang dicatat |
| Berkas | Simpan, buka, impor, ekspor, dan berkas yang rusak |
| Panduan | Setiap contoh rumus di dokumentasi dihitung ulang |
| Bahasa | Setiap teks punya padanan Inggris, dan angkanya sama di kedua bahasa |
| Layar | Uji klik di Microsoft Edge pada dua bahasa dan dua lebar layar, serta klik acak |

## Menjalankannya sendiri

```powershell
python -m pip install -e ".[test,excel]"
```

```powershell
python -m pytest
```

Seluruhnya memerlukan beberapa menit. Untuk pembanding saja:

```powershell
python -m pytest tests/test_v02_v05.py tests/test_v11_aset.py tests/test_v11_pasokan.py
```

## Yang belum diuji

- Divo belum dibandingkan dengan hasil program asli dari manual acuannya. Pembandingnya ditulis dari manual, bukan dari program aslinya.
- Divo belum ditinjau pihak luar.
- Installer hanya diuji di Windows 11.

Bila Anda menemukan angka yang meragukan, [laporkan](https://github.com/kyman-code/divo/issues) beserta langkah untuk mengulanginya.
