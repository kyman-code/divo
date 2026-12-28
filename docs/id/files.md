# Berkas dan privasi

## Letak berkas

| Letak | Isi |
|---|---|
| `Documents\Divo` | Proyek `.divo` yang Anda simpan |
| `%USERPROFILE%\.divo` | Pengaturan, salinan pemulihan, dan catatan kesalahan |
| `%LOCALAPPDATA%\Programs\Divo` | Aplikasinya |

## Data tidak meninggalkan komputer

Divo tidak punya akun, tidak mengirim statistik pemakaian, dan tidak memeriksa pembaruan lewat internet. Layarnya dilayani server kecil di komputer Anda sendiri. Server itu:

- hanya mendengarkan di alamat lokal komputer Anda;
- menolak permintaan yang tidak membawa kunci acak, yang dibuat baru setiap kali Divo dibuka;
- berhenti setelah jendela Divo ditutup.

## Berkas `.divo`

Berkas `.divo` adalah basis data SQLite biasa. Anda bisa membukanya dengan alat lain bila suatu hari Divo tidak tersedia.

| Tabel | Isi |
|---|---|
| `info` | Nama proyek, tahun, satuan, dan pengaturan |
| `objek` | Aliran, teknologi, batas, pemasok, skenario, mata uang, dan bahan bakar |
| `data` | Setiap isian: skenario, tempatnya, cara mengisi, nilai, satuan, sumber, dan keterangan |
| `perhitungan` | Setiap hasil, beserta salinan data dan versi yang dipakai |
| `riwayat` | Catatan perhitungan |
| `versi` | Riwayat versi proyek |

Nilai `application_id` di kepala berkasnya `0x4449564F` ("DIVO"), dan `user_version` adalah nomor formatnya (6 untuk v1.2; 5 untuk v1.1). Pengaturan mode Keuangan ikut tersimpan di dalamnya.

Contoh membaca data dengan Python tanpa Divo:

```python
import sqlite3

db = sqlite3.connect("pabrik.divo")
for baris in db.execute("SELECT skenario, nama, variabel, nilai, satuan, sumber FROM data"):
    print(baris)
```

## Hasil bisa diperiksa ulang

Setiap hasil menyimpan salinan datanya, versi Divo, versi solver, dan sidik datanya. Perintah berikut menghitung ulang semua hasil yang tersimpan dan membandingkan setiap angka:

```powershell
divo ulang proyek.divo
```

Hasilnya dinyatakan sama bila selisih terbesarnya tidak lebih dari $10^{-9}$ relatif.

## Penyimpanan aman

- Berkas lama baru diganti setelah yang baru selesai ditulis.
- Pekerjaan yang belum disimpan disalin otomatis. Bila Divo tertutup paksa, salinannya ditawarkan di halaman awal.
- Tiga puluh versi otomatis terakhir disimpan di dalam proyek. Versi yang Anda beri nama tidak dihapus otomatis.
- Bila berkas yang sama diubah di jendela lain, Divo bertanya dulu sebelum menimpanya.

**Berkas proyek memuat riwayatnya.** Bila Anda mengirim `.divo` ke pihak lain, versi lama dan catatannya ikut terkirim. Bila itu tidak diinginkan, ekspor ke Excel dan kirim berkas Excel-nya.

## Excel dan CSV

Template Excel dan CSV bisa diimpor dalam kedua bahasa. Sebelum diterapkan, Divo menampilkan nilai lama dan nilai baru. Baris yang tidak terbaca ditolak dengan sebabnya; tidak ada yang ditebak.
