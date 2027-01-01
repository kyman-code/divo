# Memasang

## Pilih cara membuka Divo

| Cara | Untuk siapa | Yang dibutuhkan |
|---|---|---|
| [Installer](https://github.com/kyman-code/divo/releases/download/v2.0.0/Divo-2.0.0-pasang.exe) | Pemakaian sehari-hari | Windows 10 atau 11, 64-bit |
| [Versi tanpa pemasangan](https://github.com/kyman-code/divo/releases/download/v2.0.0/Divo-2.0.0-tanpa-pasang.zip) | Komputer kantor yang tidak boleh dipasangi program | Windows 10 atau 11, 64-bit |
| Demo di browser | Mencoba dengan data contoh | Browser dan internet, sekitar 15 MB pertama kali |
| [Kode sumber](#dari-kode-sumber) | Pengembang | Python 3.11 ke atas |

Layar dan mesin hitungnya sama di semua cara. Installer dan versi tanpa pemasangan tidak memerlukan Python, hak administrator, atau internet.

## Memasang dengan installer

1. Unduh `Divo-2.0.0-pasang.exe` (sekitar 32 MB).
2. Klik dua kali berkas itu.
3. Bila Windows menampilkan "Windows protected your PC", baca bagian berikut.
4. Ikuti langkahnya. Divo dipasang ke `%LOCALAPPDATA%\Programs\Divo` dan muncul di menu Start.

### Peringatan "penerbit tidak dikenal"

Installer Divo belum bertanda tangan digital, karena sertifikatnya berbayar. Windows karena itu menampilkan peringatan. Pastikan dulu berkasnya asli dengan mencocokkan sidiknya:

```powershell
Get-FileHash Divo-2.0.0-pasang.exe
```

Bandingkan hasilnya dengan baris yang sama di [SHA256SUMS.txt](https://github.com/kyman-code/divo/releases/download/v2.0.0/SHA256SUMS.txt). Bila sama, pilih **Info selengkapnya**, lalu **Tetap jalankan**. Bila berbeda, hapus berkasnya dan unduh ulang dari halaman rilis.

### Memasang tanpa jendela

Untuk pemasangan di banyak komputer:

```powershell
.\Divo-2.0.0-pasang.exe /diam /tanpa-desktop
```

| Pilihan | Guna |
|---|---|
| `/diam` | Tanpa jendela |
| `/folder=C:\Alat\Divo` | Folder tujuan |
| `/tanpa-desktop` | Tidak membuat pintasan di desktop |
| `/tanpa-berkas` | Tidak menghubungkan berkas `.divo` dengan Divo |

## Tanpa pemasangan

Ekstrak `Divo-2.0.0-tanpa-pasang.zip` ke folder mana saja, lalu klik dua kali `Divo.exe`. Untuk menghapusnya, hapus foldernya.

## Demo di browser

Demo memuat semua contoh dan seluruh layar. Python dan solver berjalan di browser Anda, jadi tidak ada server yang menerima isian Anda. Membuka, mengunggah, dan menyimpan berkas dimatikan, dan isian hilang saat tab ditutup. Jangan memasukkan data perusahaan di sana.

## Dari kode sumber

Mesin hitung dan perintah terminalnya ditulis dalam Python biasa. Versi 2.0.0 hanya diuji di Windows; macOS dan Linux belum diuji.

```powershell
git clone https://github.com/kyman-code/divo.git
```

```powershell
python -m pip install -e "./divo[test,excel]"
```

```powershell
divo
```

Di Windows, `Buka Divo.cmd` di folder proyek melakukan hal yang sama lewat klik dua kali.

## Laporan PDF dan Word

Laporan dibuat lewat Microsoft Edge atau Google Chrome yang sudah terpasang. Tanpa keduanya, fitur lain tetap berjalan.

## Memperbarui dan melepas

- **Memperbarui**: jalankan installer versi baru. Proyek dan pengaturan tetap ada.
- **Melepas**: Setelan Windows, Aplikasi, Divo, Copot pemasangan. Proyek di `Documents\Divo` dan pengaturan di `%USERPROFILE%\.divo` tidak ikut dihapus.
- **Dari v1.1**: proyek lama bisa dibuka dan hasilnya sama. Saat pertama kali disimpan, berkas aslinya disalin dulu. Proyek yang sudah disimpan di v1.2 tidak bisa dibuka di v1.1.
- **Dari v1.0**: proyek lama bisa dibuka. Saat pertama kali disimpan, berkas aslinya disalin dulu. Proyek yang sudah disimpan di v1.1 tidak bisa dibuka di v1.0.

## Bila tidak mau terbuka

1. Tutup semua jendela Divo, tunggu sepuluh detik, lalu buka lagi.
2. Baca catatan kesalahan di `%USERPROFILE%\.divo\kesalahan.txt`.
3. Laporkan di [GitHub Issues](https://github.com/kyman-code/divo/issues) beserta isi catatan itu. Hapus dulu nama proyek atau data yang tidak boleh diketahui orang lain.
