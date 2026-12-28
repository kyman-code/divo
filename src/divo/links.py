"""Tautan ke sel Excel di dalam rumus (T6-5). Isinya disalin ke proyek, sehingga proyek tetap bisa dihitung di komputer lain.

Berkas hanya dibaca saat rumusnya diketik atau saat pengguna memilih "Perbarui dari Excel", tidak pernah diam-diam ketika proyek dibuka:
proyek dari orang lain tidak bisa membuat Divo membuka berkas atau folder jaringan tanpa sepengetahuan pengguna.
"""
from __future__ import annotations

import contextvars
import re
import warnings
from datetime import datetime
from pathlib import Path

from .bahasa import T
from .expression import SERIES, SeriesError, compile_formula, walk

FOLDER = contextvars.ContextVar("folder", default=None)        # folder proyek yang sedang dibuka; False = tidak boleh membaca berkas (demo web)
LARGEST = 5000                                                 # sel paling banyak dalam satu rentang


def key(file: str, area: str) -> str:
    return f"{file.strip()}|{area.strip()}"


def wanted(text: str) -> list:
    """[(berkas, rentang)] yang disebut sebuah rumus."""
    if ".xls" not in text.lower():
        return []
    out = []
    for n in walk(compile_formula(text)):
        if n.kind == "fungsi" and n.parts and n.parts[0].kind == "teks" and n.value in ("Excel", *SERIES):
            out += [(n.parts[0].value, p.value) for p in n.parts[1:] if p.kind == "teks"]
    return out


def used(b) -> dict:
    """{kunci: (berkas, rentang)} semua tautan yang masih dipakai rumus di proyek."""
    out = {}
    for cells in b.cells.values():
        for v in cells.values():
            if v.way == "rumus":
                try:
                    out |= {key(*x): x for x in wanted(v.text)}
                except SeriesError:
                    pass
    return out


def fetch(b, text: str) -> None:
    """Membaca tautan baru di rumus yang baru diketik. Yang sudah punya salinan tidak dibaca ulang."""
    for file, area in wanted(text):
        if key(file, area) not in b.links:
            b.links[key(file, area)] = read(file, area)


def refresh(b) -> list:
    """Membaca ulang semua tautan. Yang gagal tetap memakai salinan lamanya: [(berkas, rentang, waktu salinan, pesan)]."""
    out, live = [], used(b)
    b.links = {k: v for k, v in b.links.items() if k in live}
    for k, (file, area) in live.items():
        says = ""
        try:
            b.links[k] = read(file, area)
        except SeriesError as e:
            says = e.args[0]
        out.append((file, area, b.links.get(k, {}).get("waktu", ""), says))
    return out


def place(file: str) -> Path:
    path = Path(file)
    return path if path.is_absolute() else Path(FOLDER.get() or ".") / path


def read(file: str, area: str) -> dict:
    """Isi sebuah rentang: {"isi": [[…]], "waktu": …}."""
    from openpyxl import load_workbook
    from openpyxl.utils import range_boundaries
    if FOLDER.get() is False:
        raise SeriesError(T("Tautan ke Excel hanya ada di aplikasi unduhan."))
    path = place(file)
    if not path.is_absolute() and not FOLDER.get():
        raise SeriesError(T("Simpan proyek ini dulu, supaya '{0}' bisa dicari di folder yang sama. Atau tulis alamat lengkapnya.", file))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            wb = load_workbook(path, data_only=True)
    except PermissionError:
        raise SeriesError(T("'{0}' sedang dibuka aplikasi lain. Tutup dulu berkasnya.", path.name)) from None
    except FileNotFoundError:
        raise SeriesError(T("Berkas '{0}' tidak ditemukan.", path)) from None
    except Exception:
        raise SeriesError(T("'{0}' bukan berkas Excel .xlsx yang bisa dibaca.", path.name)) from None
    sheet, _, cells = area.rpartition("!")
    sheet = sheet.strip().strip("'")
    if not sheet and not re.fullmatch(r"\$?[A-Za-z]{1,3}\$?\d+(:\$?[A-Za-z]{1,3}\$?\d+)?", cells.strip()):
        name = next((d for n, d in wb.defined_names.items() if n.casefold() == cells.strip().casefold()), None)
        if name is None:
            raise SeriesError(T("Rentang '{0}' tidak ada di '{1}'. Tulis misalnya Sheet1!B2:C15.", area, path.name))
        sheet, cells = next(iter(name.destinations), ("", ""))
    if not sheet:
        sheet = wb.sheetnames[0]
    real = next((n for n in wb.sheetnames if n.casefold() == sheet.casefold()), None)
    if real is None:
        raise SeriesError(T("Lembar '{0}' tidak ada di '{1}'.", sheet, path.name))
    try:
        c1, r1, c2, r2 = range_boundaries(cells.replace("$", "").strip())
        if None in (c1, r1, c2, r2):
            raise ValueError
    except (ValueError, TypeError):
        raise SeriesError(T("Rentang '{0}' tidak ada di '{1}'. Tulis misalnya Sheet1!B2:C15.", area, path.name)) from None
    if (c2 - c1 + 1) * (r2 - r1 + 1) > LARGEST:
        raise SeriesError(T("Rentang '{0}' terlalu besar.", area))
    plain = lambda x: float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None if x is None else str(x)
    grid = [[plain(x) for x in row] for row in wb[real].iter_rows(min_row=r1, max_row=r2, min_col=c1, max_col=c2, values_only=True)]
    return dict(isi=grid, waktu=datetime.now().astimezone().isoformat(timespec="seconds"))


def cell(b, file, area) -> float:
    grid = _copy(b, file, area)
    if len(grid) != 1 or len(grid[0]) != 1:
        raise SeriesError(T("Excel membaca satu sel saja. Untuk deret tahun, tulis Interp({0}, {1}).", file, area))
    return _number(grid[0][0], file, area)


def pairs(b, file, *areas) -> dict:
    """{tahun: nilai} dari dua kolom atau dua baris, atau dari dua rentang yang sama panjangnya."""
    if len(areas) == 2:
        a, z = ([x for row in _copy(b, file, r) for x in row] for r in areas)
        if len(a) != len(z):
            raise SeriesError(T("Rentang tahun dan rentang nilainya tidak sama panjang."))
        rows = list(zip(a, z))
    else:
        grid = _copy(b, file, areas[0])
        year = lambda x: isinstance(x, float) and x == int(x) and 1800 <= x <= 2500
        if len(grid) == 2 and (len(grid[0]) != 2 or all(map(year, grid[0])) and not year(grid[1][0])):
            rows = list(zip(*grid))
        elif len(grid[0]) == 2:
            rows = [tuple(r) for r in grid]
        else:
            raise SeriesError(T("Rentang '{0}' harus dua kolom atau dua baris: tahun, lalu nilainya.", areas[0]))
    out = {}
    for t, x in rows:
        if t is None or x is None:                       # sel kosong berarti tahun itu tidak punya data
            continue
        t = _number(t, file, areas[0])
        if t != int(t) or not 1800 <= t <= 2500 or int(t) in out:
            raise SeriesError(T("'{0}' bukan tahun, atau tertulis dua kali, di '{1}'.", format(t, "g"), areas[0]))
        out[int(t)] = _number(x, file, areas[-1])
    if not out:
        raise SeriesError(T("Rentang '{0}' di '{1}' kosong.", areas[0], file))
    return dict(sorted(out.items()))


def _copy(b, file, area) -> list:
    got = b.links.get(key(file, area))
    if got is None:
        raise SeriesError(T("'{0}' belum pernah dibaca. Pilih Berkas, lalu Perbarui dari Excel.", file))
    return got["isi"]


def _number(x, file, area) -> float:
    if not isinstance(x, (int, float)):
        raise SeriesError(T("Isi '{0}' di '{1}' bukan angka: {2}.", area, file, "-" if x is None else x[:30]))
    return float(x)
