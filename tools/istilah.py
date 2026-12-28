"""Daftar istilah dua bahasa untuk diperiksa pemilik produk (T11-9). Diambil langsung dari kamus, jadi selalu sama dengan layar.

    python tools/istilah.py tujuan.xlsx
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from divo.bahasa import PREFIX, RESULT, cap, english, say
from divo.schema import VARS
from divo.sheet import LIMIT_TYPES, WAYS

UMUM = {"Data dasar": "Data yang berlaku untuk semua skenario", "Acuan": "Skenario pembanding", "Skenario": "", "Induk": "Skenario yang diwarisi", "Asumsi kunci": "Angka yang dipakai banyak data lewat rumus",
        "Aliran": "Energi, bahan, produk antara, atau produk", "Teknologi": "", "Proses": "Kelompok teknologi yang menghasilkan hal yang sama", "Batas": "Syarat yang harus dipenuhi perhitungan", "Produk utama": "Produk yang menentukan aktivitas teknologi",
        "Produk antara": "Dibuat dan dipakai di dalam pabrik", "Bahan": "", "Energi": "", "Campuran": "Beberapa bahan bakar yang saling menggantikan", "Pangsa": "", "Optimasi biaya": "Mode yang mencari biaya terendah",
        "Accounting": "Mode yang menghitung rencana yang Anda isi", "Neraca": "", "Biaya-manfaat": "", "Kurva abatement": "", "Pilihan teknologi": "", "Kalibrasi": "", "Kapasitas terpasang": "", "Beli dari luar": "Pasokan yang dibeli, bukan dibuat sendiri",
        "Batas model": "Yang dihitung dan yang tidak", "Tahun dasar": "", "Variabel sendiri": "Rumus buatan pengguna", "Bahan bakar acuan": "Sumber nilai kalor dan faktor emisi"}


def rows():
    for k, arti in UMUM.items():
        yield "Umum", k, english(k), arti
    for v in VARS:
        yield f"Data {v.kind.lower()}", cap(v.name), cap(english(v.name)), str(v.help)
    for title, d in (("Cara mengisi", {k: x for k, x in WAYS.items()}), ("Jenis batas", {k: x[0] for k, x in LIMIT_TYPES.items()})):
        for k, x in d.items():
            yield title, cap(k), cap(english(k)), say(x, "id")
    for k, x in RESULT.items():
        yield "Hasil di rumus", k, x, "Dipakai di rumus sebagai [nama]"
    for k, x in PREFIX.items():
        yield "Hasil di rumus", f"{k} …", f"{x} …", "Diikuti nama aliran, teknologi, atau asumsi"


def main(path):
    wb = Workbook()
    ws, font = wb.active, "Segoe UI"
    ws.title = "Istilah"
    ws["A1"], ws["A2"] = "Istilah Divo dalam dua bahasa", "Pilih ya atau ganti di kolom kuning. Bila ganti, tulis istilah Inggris yang Anda mau. Contohnya ada di baris pertama."
    ws["A1"].font, ws["A2"].font = Font(name=font, size=14, bold=True, color="374151"), Font(name=font, size=10)
    head = ["Kelompok", "Indonesia", "Inggris", "Arti", "Setuju?", "Usulan Anda"]
    data = [("Contoh", "Pabrik", "Factory", "Baris contoh, abaikan", "ganti", "Plant"), *((*r, None, None) for r in rows())]
    for r, x in enumerate([head, *data], 4):
        for c, v in enumerate(x, 1):
            cell = ws.cell(r, c, v)
            cell.font = Font(name=font, size=10, bold=r == 4, italic=r == 5, color="FFFFFF" if r == 4 else "595F64" if r == 5 else "000000")
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if r == 4 or c > 4:
                cell.fill = PatternFill("solid", fgColor="374151" if r == 4 else "FFF9DB")
    for c, w in zip("ABCDEF", (18, 30, 30, 62, 11, 30)):
        ws.column_dimensions[c].width = w
    v = DataValidation(type="list", formula1='"ya,ganti"', allow_blank=True)
    ws.add_data_validation(v)
    v.add(f"E5:E{4 + len(data)}")
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:F{4 + len(data)}"
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight, ws.sheet_properties.pageSetUpPr.fitToPage = "landscape", 1, 0, True
    wb.save(path)
    print(len(data) - 1, "istilah;", [x[:3] for x in data if not x[2]] or "semua punya padanan")


if __name__ == "__main__":
    main(sys.argv[1])
