"""Angka yang membawa rumus Excel-nya sendiri.

Mode Keuangan menghitung dengan `Angka` dan `Buku`. Bila buku menulis, setiap baris yang diletakkan mendapat alamat sel, dan
angka turunannya membawa rumus yang menunjuk alamat itu. Jadi lembar Excel (D5-7) dan angka di layar datang dari satu hitungan.
Bila buku tidak menulis, tidak ada rumus yang dibuat.
"""
from __future__ import annotations


def kolom(n: int) -> str:
    """Huruf kolom Excel untuk kolom ke-`n` (1 = A)."""
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def _lit(x: float) -> str:
    text = repr(float(x))
    text = text[:-2] if text.endswith(".0") else text
    return f"({text})" if x < 0 else text


class Angka:
    __slots__ = ("v", "f")

    def __init__(self, v: float, f: str | None = None):
        self.v, self.f = float(v), f

    @property
    def rumus(self) -> str:
        return _lit(self.v) if self.f is None else self.f

    def __add__(self, o):
        return _op(self, o, self.v + _v(o), "+")

    def __radd__(self, o):
        return _op(o, self, _v(o) + self.v, "+")

    def __sub__(self, o):
        return _op(self, o, self.v - _v(o), "-")

    def __rsub__(self, o):
        return _op(o, self, _v(o) - self.v, "-")

    def __mul__(self, o):
        return _op(self, o, self.v * _v(o), "*")

    def __rmul__(self, o):
        return _op(o, self, _v(o) * self.v, "*")

    def __truediv__(self, o):
        return _op(self, o, self.v / _v(o), "/")

    def __pow__(self, o):
        return _op(self, o, self.v ** _v(o), "^")

    def __neg__(self):
        return Angka(-self.v, None if self.f is None else f"(-{self.f})")

    def __abs__(self):
        return fungsi("ABS", abs(self.v), self)


NOL = Angka(0.0)


def _v(x) -> float:
    return x.v if isinstance(x, Angka) else float(x)


def _t(x) -> str:
    return x.rumus if isinstance(x, Angka) else _lit(x)


def _op(a, b, value, sign) -> Angka:
    if not (isinstance(a, Angka) and a.f) and not (isinstance(b, Angka) and b.f):
        return Angka(value)
    # Menambah atau mengurangi nol, dan mengali satu, tidak ditulis: rumusnya jadi lebih pendek dan lebih mudah diperiksa.
    plain = lambda x, n: not (isinstance(x, Angka) and x.f) and _v(x) == n
    if sign == "+" and plain(a, 0):
        return Angka(value, _t(b))
    if sign in "+-" and plain(b, 0) or sign in "*/" and plain(b, 1):
        return Angka(value, _t(a))
    if sign == "*" and plain(a, 1):
        return Angka(value, _t(b))
    return Angka(value, f"({_t(a)}{sign}{_t(b)})")


def fungsi(nama: str, value: float, *args) -> Angka:
    """Fungsi Excel dengan hasil yang sudah dihitung pemanggil."""
    if not any(getattr(a, "f", None) for a in args):
        return Angka(value)
    return Angka(value, f"{nama}({','.join(a if isinstance(a, str) else _t(a) for a in args)})")


def maks(a, b) -> Angka:
    return fungsi("MAX", max(_v(a), _v(b)), a, b)


def jika(syarat: bool, teks: str | None, ya, tidak) -> Angka:
    """IF milik Excel. `teks` None bila tidak sedang menulis."""
    value = _v(ya) if syarat else _v(tidak)
    return Angka(value) if teks is None else Angka(value, f"IF({teks},{_t(ya)},{_t(tidak)})")


def jumlah(rows: list, n: int) -> list:
    """Menjumlahkan beberapa baris sel demi sel."""
    out = [NOL] * n
    for row in rows:
        out = [a + b for a, b in zip(out, row)]
    return out


class Baris(list):
    """Satu baris angka menurut tahun. `rentang` alamatnya, bila diletakkan di lembar."""
    rentang: str | None = None


class Buku:
    """Kumpulan lembar. Setiap lembar: daftar (label, jenis, isi)."""

    def __init__(self, tulis: bool, nama: dict | None = None):
        self.tulis, self.nama = tulis, nama or {}
        self.lembar = {k: [] for k in self.nama}

    def _alamat(self, lembar, col, row) -> str:
        return f"'{self.nama[lembar]}'!{col}{row}"

    def nilai(self, lembar: str, label, v: float, ket="") -> Angka:
        """Satu isian di kolom B."""
        if not self.tulis:
            return Angka(v)
        rows = self.lembar[lembar]
        rows.append((label, "isian", [Angka(v)], ket))
        return Angka(v, self._alamat(lembar, "$B", f"${len(rows)}"))

    def judul(self, lembar: str, label) -> None:
        if self.tulis:
            self.lembar[lembar].append((label, "judul", [], ""))

    def baris(self, lembar: str, label, cells: list, jenis="deret") -> Baris:
        if not self.tulis:
            return Baris(c if isinstance(c, Angka) else Angka(c) for c in cells)
        rows = self.lembar[lembar]
        cells = [c if isinstance(c, Angka) else Angka(c) for c in cells]
        rows.append((label, jenis, cells, ""))
        r = len(rows)
        out = Baris(Angka(c.v, self._alamat(lembar, kolom(i + 2), r)) for i, c in enumerate(cells))
        out.rentang = self._alamat(lembar, "$B", f"${r}") + f":${kolom(len(cells) + 1)}${r}"
        return out

    def kumulatif(self, lembar: str, label, cells: list) -> Baris:
        """Jumlah berjalan; setiap sel menambah sel di kirinya."""
        total, values = 0.0, []
        for c in cells:
            total += _v(c)
            values.append(total)
        if not self.tulis:
            return Baris(Angka(v) for v in values)
        r = len(self.lembar[lembar]) + 1
        out = [Angka(v, c.rumus if i == 0 else f"({self._alamat(lembar, kolom(i + 1), r)}+{c.rumus})") for i, (v, c) in enumerate(zip(values, cells))]
        return self.baris(lembar, label, out)

    def sumif(self, tahun: Baris, op: str, batas: Angka, nilai: Baris) -> Angka:
        """SUMIF(tahun, "<="&batas, nilai), atau sama dengan bila `op` kosong."""
        keep = (lambda y: y <= batas.v) if op == "<=" else (lambda y: y == batas.v)
        value = sum(v.v for y, v in zip(tahun, nilai) if keep(y.v))
        if not self.tulis:
            return Angka(value)
        crit = f'"<="&{batas.rumus}' if op == "<=" else batas.rumus
        return Angka(value, f"SUMIF({tahun.rentang},{crit},{nilai.rentang})")
