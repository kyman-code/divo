"""Isian data dan cara mengisinya antartahun (D-05): tetap, interpolasi, pertumbuhan, per tahun, atau rumus."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .bahasa import T, listed
from .expression import Scope, SeriesError, _eval, compile_formula, evaluate, formula_names  # noqa: F401
from .model import REST, at

WAYS = {
    "tetap": T("Satu angka untuk semua tahun. Isi kolom Nilai."),
    "interpolasi": T("Isi beberapa kolom tahun. Tahun di antaranya dihitung lurus; sesudah tahun terakhir nilainya tetap."),
    "pertumbuhan": T("Isi laju per tahun di kolom Nilai, dalam persen (2,5 berarti 2,5%). Titik awalnya kolom tahun yang terisi, atau nilai historis terakhir."),
    "per tahun": T("Hanya tahun yang diisi yang berlaku; tahun lain nol. Untuk rencana pembangunan dan retrofit."),
    "rumus": T("Isi rumus di kolom Nilai, misalnya Interp(2030, 50, 2050, 80), [Harga karbon] * 0.5, atau [Kiln baru:Investasi] * 0.9. Tombol fx menampilkan semua fungsinya."),
    "sisanya": T("Untuk pangsa: mengisi kekurangannya sampai 100%."),
    "kosong": T("Data atau batas ini tidak berlaku. Dipakai untuk mencabut isian dari skenario induk."),
    "pilihan": T("Isi kolom Nilai dengan pilihan teks, misalnya ya atau tidak."),
}


LARGEST = 1e15                          # di atas ini solver menganggapnya tak terbatas


def fits(x, year=None):
    """Angka yang masih bisa dihitung; yang terlalu besar ditolak dengan penjelasan."""
    if isinstance(x, float) and not abs(x) <= LARGEST:
        raise SeriesError(T("Nilainya terlalu besar{0} ({1} dalam satuan model). Periksa angka dan satuannya, atau kosongkan bila maksudnya tidak ada batas.", T(" di {0}", year) if year else "", format(x, ".3g")))
    return x


@dataclass
class Value:
    """Isi satu data di satu skenario, sesuai yang ditulis pengguna (belum dikonversi)."""
    way: str = "tetap"
    number: float | None = None         # nilai tetap, atau laju pertumbuhan dalam persen per tahun
    points: dict = field(default_factory=dict)       # {tahun: angka}
    text: str = ""                      # rumus atau pilihan
    unit: str = ""
    source: str = ""
    note: str = ""

    def problem(self) -> str | None:
        """Kekurangan isian yang bisa dilihat tanpa data lain."""
        if self.way not in WAYS:
            return T("Cara mengisi '{0}' tidak dikenal. Pilihannya: {1}.", T(self.way), listed(WAYS))
        if self.way in ("tetap", "pertumbuhan") and self.number is None:
            return T("Cara '{0}' membutuhkan angka di kolom Nilai.", T(self.way))
        if self.way in ("interpolasi", "per tahun") and not self.points:
            return T("Cara '{0}' membutuhkan angka di minimal satu kolom tahun.", T(self.way))
        if self.way in ("rumus", "pilihan") and not self.text:
            return T("Cara '{0}' membutuhkan isi di kolom Nilai.", T(self.way))
        if self.way in ("tetap", "rumus", "sisanya", "kosong", "pilihan") and self.points:
            return T("Cara '{0}' tidak memakai kolom tahun. Kosongkan, atau pilih interpolasi.", T(self.way))
        if self.way in ("interpolasi", "per tahun") and self.number is not None:
            return T("Cara '{0}' memakai kolom tahun, bukan kolom Nilai. Kosongkan kolom Nilai.", T(self.way))
        return None


def expand(v: Value, years, factor: float, lookup=None, anchor: tuple | None = None, first: int = 0, scope=None) -> dict:
    """Nilai setiap tahun; lihat `_expand`. Hasil yang terlalu besar ditolak."""
    try:
        return {y: fits(x, y) for y, x in _expand(v, years, factor, lookup, anchor, first, scope).items()}
    except OverflowError:
        raise SeriesError(T("Nilainya terlalu besar. Periksa angka dan lajunya.")) from None


def _expand(v, years, factor, lookup, anchor, first, scope) -> dict:
    """Nilai setiap tahun dalam satuan model. `factor` pengali satuan; `anchor` = (tahun, nilai) historis terakhir.

    `lookup(nama, tahun)` mengambil asumsi untuk rumus. `first` = tahun data pertama: untuk pabrik yang lebih tua,
    rumus memakai nilai tahun itu.
    """
    conv = (lambda x: float(x)) if factor == 1 else (lambda x: float(x) * factor)
    if v.way == "kosong":
        return {y: None for y in years}
    if v.way == "sisanya":
        return {y: REST for y in years}
    if v.way == "tetap":
        c = conv(v.number)
        return {y: c for y in years}
    if v.way == "per tahun":
        return {y: conv(v.points.get(y, 0.0)) for y in years}
    if v.way == "rumus":
        if scope is not None:                            # data di pohon: boleh merujuk cabang, tahun, dan skenario lain
            return {y: None if (x := scope.at(y)) is None else conv(x) for y in years}
        tree = compile_formula(v.text)
        return {y: conv(evaluate(tree, max(y, first), Scope(lookup, tree))) for y in years}
    pts = {y: conv(x) for y, x in v.points.items()}
    if anchor is not None and anchor[1] is not None and not any(y <= anchor[0] for y in pts):
        pts[anchor[0]] = anchor[1]
    if v.way == "interpolasi":
        return {y: at(pts, y) for y in years}
    if v.way == "pertumbuhan":
        if not pts:
            raise SeriesError(T("Pertumbuhan membutuhkan titik awal: isi satu kolom tahun, atau nilai historisnya di Data dasar."))
        last, g = max(pts), 1 + v.number / 100
        return {y: at(pts, y) if y <= last else pts[last] * g ** (y - last) for y in years}
    raise SeriesError(T("Cara mengisi '{0}' tidak menghasilkan angka.", T(v.way)))


def parse_number(text: str, decimal: str | None = None) -> float:
    """Angka yang diketik sebagai teks; lihat `_parse`."""
    x = _parse(text, decimal)
    if abs(x) > 1e100 or 0 < abs(x) < 1e-100:
        raise SeriesError(T("'{0}' di luar batas angka yang bisa dihitung.", str(text)[:40]))
    return x


def _parse(text, decimal) -> float:
    """Angka yang diketik sebagai teks. Tulisan yang bisa berarti dua hal ditolak, tidak ditebak.

    `decimal`: tanda desimal yang pasti (dari CSV berpemisah koma); None bila tidak diketahui.
    """
    t = str(text).strip().replace("\u00a0", "").replace(" ", "")
    if decimal == ".":
        if re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", t):
            return float(t)
        raise SeriesError(T("'{0}' bukan angka. Berkas ini memakai titik sebagai tanda desimal.", text))
    if re.fullmatch(r"[+-]?\d{1,3}(\.\d{3})+,\d+", t):             # 1.234,5
        return float(t.replace(".", "").replace(",", "."))
    if re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+\.\d+", t):             # 1,234.5
        return float(t.replace(",", ""))
    if decimal == "," and re.fullmatch(r"[+-]?\d+,\d+([eE][+-]?\d+)?", t):
        return float(t.replace(",", "."))
    if re.fullmatch(r"[+-]?[1-9]\d{0,2}([.,]\d{3})+", t):
        raise SeriesError(T("'{0}' bisa berarti ribuan atau desimal. Tulis tanpa pemisah ribuan.", text))
    if re.fullmatch(r"[+-]?(\d+[.,]?\d*|[.,]\d+)([eE][+-]?\d+)?", t):
        return float(t.replace(",", "."))
    raise SeriesError(T("'{0}' bukan angka.", text))
