"""Template Excel dan CSV: ekspor, impor, dan pratinjau perubahan (D-03, F-03).

Yang ditulis ke Excel adalah isian pengguna apa adanya, lengkap dengan satuannya, sehingga impor kembali
menghasilkan data yang sama persis.
"""
from __future__ import annotations

import csv
import io
import json
import re
import warnings
from dataclasses import dataclass, field, fields
from pathlib import Path

import openpyxl.cell._writer as _xl_writer
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from . import pfd, plants, units
from .bahasa import Formula, J, Num, T, Unit, canon, code, english, formula, listed, say, source, unit
from .book import BASE, HORIZONS, MODES, OPTIMIZE, YEARLY, WRONG, Book, Currency, FlowInfo, LimitInfo, Scenario, SupplierInfo, TechInfo, UserVar, View, layer, shared, unlayer
from .expression import FUNCTIONS, compile_formula
from .fuels import Fuel
from .gases import CO2, CO2E, SCOPES
from .model import BASES, PURCHASE, REST, DataError
from .schema import FLOW, FLOW_KINDS, KINDS, LIMIT, LIMIT_TYPES, SPEC, SUPPLIER, SUPPLIER_TYPES, TECH, VARS, Addr
from .series import WAYS, SeriesError, Value, parse_number
from .references import settle
from .store import clone, to_dict
from . import TAGLINE
from .app.merek import colors

PROJECT_ROWS = [
    ("name", "Nama proyek", "Nama yang tampil di semua hasil.", str),
    ("region", "Wilayah", "Negara, perusahaan, atau pabrik yang dihitung.", str),
    ("boundary", "Batas model", "Proses yang masuk hitungan, dengan kata-kata sendiri.", str),
    ("first_year", "Tahun data pertama", "Awal data historis.", int),
    ("base_year", "Tahun dasar", "Perhitungan mulai di sini. Kapasitas awal adalah keadaan tahun ini.", int),
    ("start_year", "Tahun mulai skenario", "Sebelum tahun ini, semua skenario memakai Data dasar.", int),
    ("end_year", "Tahun akhir", "Tahun terakhir yang dihitung.", int),
    ("money", "Satuan uang", "Satuan hasil biaya, misalnya ribu USD.", str),
    ("emission_unit", "Satuan emisi", "Satuan hasil emisi, misalnya kt CO2.", str),
    ("note", "Keterangan", "Catatan bebas.", str),
]
# {lembar: (atribut Book, kelas, [(kolom, atribut, jenis isian)])}
TABLES = {
    "Aliran": ("flows", FlowInfo, [("Nama", "name", str), ("Jenis", "kind", str), ("Satuan", "unit", str),
                                   ("Bahan bakar acuan", "fuel", str), ("Keterangan", "note", str)]),
    "Teknologi": ("techs", TechInfo, [("Nama", "name", str), ("Proses", "process", str), ("Produk utama", "output", str),
                                      ("Satuan kapasitas", "capacity_unit", str), ("Keterangan", "note", str), ("Di modul Pasokan", "supply", bool)]),
    "Pemasok": ("suppliers", SupplierInfo, [("Nama", "name", str), ("Aliran", "flow", str), ("Jenis", "kind", str), ("Keterangan", "note", str)]),
    "Batas": ("limits", LimitInfo, [("Nama", "name", str), ("Jenis", "type", str), ("Teknologi", "techs", list), ("Aliran", "flow", str),
                                    ("Campuran", "mix", str), ("Proses", "processes", list), ("Termasuk Scope 2", "scope2", bool),
                                    ("Keterangan", "note", str), ("Basis Scope 2", "basis", str), ("Gas", "gas", str),
                                    ("Dari tahun", "first", float), ("Sampai tahun", "last", float), ("Gabungan semua pabrik", "joint", bool)]),
    "Skenario": ("scenarios", Scenario, [("Nama", "name", str), ("Induk", "parent", str), ("Gabungan dari", "sources", list),
                                         ("Mode", "mode", str), ("Keterangan", "note", str), ("Periode", "horizon", str)]),
    "Bahan bakar": ("fuels", Fuel, [("Nama", "name", str), ("Nilai kalor (GJ/t)", "heat", float), ("CO2 fosil (t CO2/GJ)", "ef_fossil", float),
                                    ("CO2 biogenik (t CO2/GJ)", "ef_bio", float), ("Sumber", "source", str), ("Keterangan", "note", str),
                                    ("CH4 (kg/TJ)", "ef_ch4", float), ("N2O (kg/TJ)", "ef_n2o", float), ("Sumber CH4 dan N2O", "ghg_source", str)]),
    "Mata uang": ("currencies", Currency, [("Kode", "code", str), ("Nilai dalam mata uang utama", "rate", float), ("Sumber", "source", str)]),
    "Variabel sendiri": ("variables", UserVar, [("Nama", "name", str), ("Rumus", "formula", str), ("Satuan", "unit", str), ("Keterangan", "note", str)]),
}
PLANT = "Pabrik"                         # lembar dan kolom yang hanya ada di proyek banyak pabrik
NEW = ("Di modul Pasokan", "Basis Scope 2", "Gas", "CH4 (kg/TJ)", "N2O (kg/TJ)", "Sumber CH4 dan N2O", "Dari tahun", "Sampai tahun", "Periode",
       "Gabungan semua pabrik", PLANT)     # kolom sesudah v1.0: boleh tidak ada di berkas lama
KIND_NAMES = {v[0]: k for k, v in SUPPLIER_TYPES.items()}       # jenis pemasok ditulis dengan namanya, bukan kodenya
DATA_COLS = ["Skenario", "Objek", "Nama", "Variabel", "Rincian", "Rincian 2", "Cara", "Nilai", "Satuan", "Sumber", "Keterangan"]
DETAIL = "Rincian salinan"
TREE = "Susunan pohon"
BOARD = "Dasbor"
LINKS = "Salinan Excel"
PICTURES = "Gambar"                      # gambar pabrik, alat yang dipakainya, dan letak kotak diagram
SHEET, TOOL, SPOT = T("Lembar"), T("Alat"), T("Letak kotak")
CELL = 30000                             # satu sel Excel paling banyak 32.767 huruf
YES, NO = "ya", "tidak"


@dataclass
class Rejected:
    sheet: str
    row: int
    text: str
    raw: list = field(default_factory=list)

    def message(self, name=""):
        """`name`: nama berkas pengguna, bila yang dibaca salinan sementaranya."""
        return T("{0} baris {1}: {2}", name if name and "." in self.sheet else T(self.sheet), self.row, self.text)

    __str__ = message


@dataclass
class Import:
    book: Book
    rejected: list
    rows: int                           # baris data yang diterima
    lang: str = "id"                    # bahasa berkasnya
    spots: dict = field(default_factory=dict)       # {(skenario, Addr) atau (lembar, nama): nomor baris}


class SheetError(Exception):
    """Berkasnya sendiri tidak bisa dibaca."""


# ---- Baris data -------------------------------------------------------------

def sorted_cells(b: Book) -> list:
    """[(skenario, Addr, Value)] dalam urutan yang enak dibaca. Urutan rincian dipertahankan."""
    scen = {s: i for i, s in enumerate([BASE] + [s.name for s in b.scenarios])}
    kind = {k: i for i, k in enumerate(KINDS)}
    var = {(v.kind, v.name): i for i, v in enumerate(VARS)}
    objs = {(k, x.name): i for k, xs in ((FLOW, b.flows), (TECH, b.techs), (LIMIT, b.limits), (SUPPLIER, b.suppliers)) for i, x in enumerate(xs)}
    plant = {p: i for i, p in enumerate(b.plants)}
    rows = [(s, a, v) for s, cells in b.cells.items() for a, v in cells.items()]
    at = lambda s: (scen.get(unlayer(s)[0], 999), plant.get(unlayer(s)[1], 0))
    return sorted(rows, key=lambda r: (*at(r[0]), kind.get(r[1].kind, 9), objs.get(r[1][:2], 0), var.get((r[1].kind, r[1].var), 999)))


def columns(b: Book) -> list:
    """Judul kolom lembar Data. Proyek banyak pabrik punya kolom Pabrik sesudah Skenario."""
    return [DATA_COLS[0], PLANT, *DATA_COLS[1:]] if b.plants else DATA_COLS


def data_row(s, a, v, years, plants_=False) -> list:
    """Kode milik Divo dibungkus T supaya ditulis dalam bahasa berkasnya; nama dan catatan pengguna tidak."""
    shown = v.number if v.way in ("tetap", "pertumbuhan") else Formula(v.text) if v.way == "rumus" and v.text else T(v.text) if v.text else None
    own = lambda x: T(x) if x == PURCHASE else x
    s, plant = unlayer(s)
    head_ = [s, plant] if plants_ else [s]
    return head_ + [T(a.kind), a.name, T(a.var), own(a.item), own(a.sub), T(v.way), shown, Unit(v.unit), source(v.source), v.note] + [v.points.get(y) for y in years]


def _kind(x):
    return SUPPLIER_TYPES[x][0] if x in SUPPLIER_TYPES else T(x)


def _text(x) -> str:
    if x is None:
        return ""
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    return str(x).strip()


def _pick(x, options):
    """Mencocokkan tulisan dengan daftar, mengabaikan huruf besar-kecil bila tidak meragukan."""
    if x in options:
        return x
    if (known := canon(x, options)) in options:          # kode milik Divo boleh ditulis dalam kedua bahasa
        return known
    hits = [o for o in options if o.casefold() == x.casefold()]
    return hits[0] if len(hits) == 1 else x


def _number(x, percent=False, unit="", decimal=None):
    if isinstance(x, bool):
        raise SeriesError(T("'{0}' bukan angka.", x))
    if isinstance(x, (int, float)):
        out = float(x)
        return round(out * 100, 12) if percent else out
    t = _text(x)
    if t.endswith("%"):
        if unit != "%":
            raise SeriesError(T("'{0}' ditulis dalam persen, padahal satuannya '{1}'. Isi kolom Satuan dengan %.", t, unit or T("kosong")))
        t = t[:-1]
    if t.startswith("#"):
        raise SeriesError(T("Sel berisi kesalahan Excel {0}.", t))
    return parse_number(t, decimal)


def read_row(b: Book, get, years, decimal=None, percent=lambda col: False):
    """Satu baris data menjadi (skenario, Addr, Value). None bila barisnya belum diisi. SeriesError bila salah."""
    raw = {c: get(c) for c in DATA_COLS}
    points_raw = {y: get(y) for y in years if _text(get(y)) != ""}
    way, shown = canon(_text(raw["Cara"]).lower(), WAYS), raw["Nilai"]
    if not way and _text(shown) == "" and not points_raw:
        return None
    s = _pick(_text(raw["Skenario"]) or BASE, [BASE] + [x.name for x in b.scenarios])
    kind = _pick(_text(raw["Objek"]), KINDS)
    var = _pick(_text(raw["Variabel"]), [v.name for v in VARS if v.kind == kind])
    names = {FLOW: b.flows, TECH: b.techs, LIMIT: b.limits, SUPPLIER: b.suppliers}.get(kind)
    name = _text(raw["Nama"])
    name = _pick(name, [x.name for x in names]) if names is not None else name
    spec = SPEC.get((kind, var))
    pool = {"aliran": [f.name for f in b.flows], "teknologi": [t.name for t in b.techs], "pemasok": [x.name for x in (*b.techs, *b.suppliers)] + [PURCHASE]}
    item, sub = _text(raw["Rincian"]), _text(raw["Rincian 2"])
    if spec:
        item, sub = _pick(item, pool.get(spec.item, [item])), _pick(sub, pool.get(spec.sub, [sub]))
    a = Addr(kind, name, var, item, sub)
    if s != BASE and b.scenario(s) is None:
        raise SeriesError(T("Skenario '{0}' belum ada di lembar Skenario.", s))
    bad = View(b, BASE).misplaced(a)
    if bad:
        raise SeriesError(bad)
    own = unit(_text(raw["Satuan"]), "id")
    v = Value(way, unit=own, source=code(source(_text(raw["Sumber"]))), note=_text(raw["Keterangan"]))
    text = "" if isinstance(shown, (int, float)) and not isinstance(shown, bool) else _text(shown)
    if isinstance(shown, bool):
        text = YES if shown else NO
    if spec.choices or canon(text, (REST,)) == REST:
        text = canon(text, (*spec.choices, REST))
    if not way:                                          # cara mengisi ditebak dari letak isiannya
        v.way = ("sisanya" if text.lower() == REST else "interpolasi" if points_raw and _text(shown) == "" else
                 "pilihan" if spec.form == "pilihan" else "rumus" if "[" in text or text.startswith("=") or re.match(rf"-?\s*(?:{'|'.join(FUNCTIONS)})\s*\(", text, re.I) else "tetap")
    if v.way not in WAYS:
        raise SeriesError(v.problem())
    if v.way in ("rumus", "pilihan"):
        v.text = formula(text, "id", shown=False) if v.way == "rumus" else text
    elif _text(shown) != "" and not (v.way == "sisanya" and text.lower() == REST):
        growth = v.way == "pertumbuhan"
        v.number = _number(shown, percent("Nilai") and (growth or own == "%"), "%" if growth else own, decimal)
    for y, x in points_raw.items():
        v.points[y] = _number(x, percent(y) and own == "%", own, decimal)
    bad = v.problem()
    if bad:
        raise SeriesError(bad)
    if plant := _text(get(PLANT)):
        if plant not in b.plants:
            raise SeriesError(T("Pabrik '{0}' tidak ada.", plant))
        if plant != b.plants[0]:                          # pabrik pertama adalah dasarnya
            if shared(b, a):
                raise SeriesError(T("Data ini berlaku untuk semua pabrik, jadi kolom Pabrik harus kosong."))
            s = layer(s, plant)
    return s, a, v


def _check_cell(b: Book, s, a, v) -> str | None:
    """Pemeriksaan yang membutuhkan seluruh tabel: jenis isian dan satuan (D-04)."""
    view = plants.view(b, s)
    if not view._usable(a, v, unlayer(s)[0], SPEC[a.kind, a.var]):
        return view.problems[-1].text
    if v.way in ("kosong", "sisanya", "pilihan"):
        return None
    try:
        if a.var == "nilai kalor":
            units.heat_value(v.number, v.unit)
        else:
            b.factor(a, v)
    except units.UnitError as e:
        return str(e)
    except (AttributeError, ValueError):                 # objek lain bermasalah; dilaporkan di tempatnya
        return None
    return None


def _settle(b) -> None:
    """Rumus yang ditulis di Excel tanpa kurung siku, misalnya Kiln baru:Investasi * 0.5, dibakukan setelah semua cabangnya terbaca."""
    for s, cells in b.cells.items():
        for a, v in cells.items():
            if v.way == "rumus":
                try:
                    compile_formula(v.text)
                except SeriesError:
                    try:
                        v.text = settle(b, unlayer(s)[0], a, v.text)
                    except (SeriesError, units.UnitError):
                        pass                             # dilaporkan bersama masalah data lainnya


def _load_cells(b: Book, rows, years, rejected, sheet, decimal=None, spots=None) -> int:
    """`rows` = [(nomor baris, get, percent)]. Mengisi `b.cells`; baris bermasalah ditolak."""
    placed, seen = [], {}
    for n, get, percent in rows:
        raw = [get(c) for c in DATA_COLS] + [get(y) for y in years]
        try:
            got = read_row(b, get, years, decimal, percent)
        except SeriesError as e:
            rejected.append(Rejected(sheet, n, str(e), raw))
            continue
        if got is None:
            continue
        s, a, v = got
        if (s, a) in seen:
            rejected.append(Rejected(sheet, n, T("Data yang sama sudah diisi di baris {0}.", seen[s, a]), raw))
            continue
        seen[s, a] = n
        if spots is not None:
            spots[s, a] = n
        placed.append((n, s, a, v, raw, b.cells.setdefault(s, {}).get(a)))
        b.cells[s][a] = v
    count = 0
    for n, s, a, v, raw, old in placed:
        bad = _check_cell(b, s, a, v)
        if bad:
            rejected.append(Rejected(sheet, n, bad, raw))
            if old is None:
                del b.cells[s][a]
            else:
                b.cells[s][a] = old                      # nilai lama tetap dipakai
        else:
            count += 1
    rejected.sort(key=lambda r: (r.sheet, r.row))
    return count


# ---- Membaca Excel ----------------------------------------------------------

def _names(options) -> dict:
    """{tulisan dalam salah satu bahasa: kodenya}."""
    return {x: k for k in options for x in (k, english(k)) if x}


def _grid(ws, wf, sheet, heads, rejected):
    """[(nomor baris, get, percent)] dari satu lembar; `get(kolom)` mengambil isi sel."""
    first, known = {}, _names([*heads, *DATA_COLS, *NEW])
    for c in ws[1]:
        key = _text(c.value)
        key = known.get(key, key)
        if key:
            first.setdefault(int(key) if key.isdigit() and len(key) == 4 else key, c.column)
    missing = [h for h in heads if h not in first]
    if missing:
        raise SheetError(T("Lembar '{0}' tidak punya kolom {1}. Judul kolom ada di baris pertama dan tidak boleh diubah.", ws.title, listed(missing)))
    out = []
    for r in range(2, ws.max_row + 1):
        if all(ws.cell(r, c).value in (None, "") and wf.cell(r, c).value in (None, "") for c in first.values()):
            continue
        lost = [k for k, c in first.items() if ws.cell(r, c).value is None and wf.cell(r, c).data_type == "f"]
        if lost:
            rejected.append(Rejected(sheet, r, T("Rumus Excel di kolom {0} belum punya hasil. Buka dan simpan dulu berkasnya di Excel.", T(str(lost[0])))))
            continue
        out.append((r, lambda k, r=r: ws.cell(r, first[k]).value if k in first else None,
                    lambda k, r=r: k in first and "%" in str(ws.cell(r, first[k]).number_format)))
    return out, first


def _scope(code) -> str:
    return next((name for name, c in SCOPES.items() if c == code), code)


def _convert(x, form, decimal=None):
    t = _text(x)
    if form is list:
        return [p.strip() for p in t.split(";") if p.strip()]
    if form is bool:
        t = canon(t, (YES, NO))
        if t.lower() not in ("", YES, NO, "true", "false"):
            raise SeriesError(T("'{0}' harus {1} atau {2}.", t, T(YES), T(NO)))
        return x is True or t.lower() in (YES, "true")
    if form is float:
        return None if t == "" else _number(x, decimal=decimal)
    if form is int:
        v = _number(x, decimal=decimal) if t else None
        if v is None or v != int(v):
            raise SeriesError(T("'{0}' harus bilangan bulat.", t))
        return int(v)
    return t


def read_workbook(path) -> Import:
    """Membaca seluruh proyek dari template Excel. Baris yang salah masuk `rejected`, sisanya tetap terbaca."""
    path = Path(path)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")              # hanya soal hiasan yang tidak dipakai Divo
            wv, wf = load_workbook(path, data_only=True), load_workbook(path)
    except PermissionError:
        raise SheetError(T("'{0}' sedang dibuka aplikasi lain. Tutup dulu berkasnya.", path.name)) from None
    except FileNotFoundError:
        raise SheetError(T("Berkas '{0}' tidak ditemukan.", path)) from None
    except Exception:
        raise SheetError(T("'{0}' bukan berkas Excel .xlsx yang bisa dibaca.", path.name)) from None
    known = _names(["Proyek", PLANT, *TABLES, "Data", TREE, BOARD, DETAIL, LINKS, PICTURES])
    sheets = {known.get(n, n): n for n in wv.sheetnames}          # {kode lembar: namanya di berkas ini}
    lost = [n for n in ("Proyek", "Aliran", "Teknologi", "Data") if n not in sheets]
    if lost:
        raise SheetError(T("Lembar {0} tidak ada. Mulai dari template Divo.", listed(lost)))
    lang = "id" if sheets["Proyek"] == "Proyek" else "en"
    b, rejected, spots = Book(), [], {}
    grid = lambda sheet, heads: _grid(wv[sheets[sheet]], wf[sheets[sheet]], sheet, heads, rejected)
    rows, _ = grid("Proyek", ["Isian", "Nilai"])
    labels = _names([x[1] for x in PROJECT_ROWS])
    given = {labels.get(_text(g("Isian")), ""): (r, g("Nilai")) for r, g, _ in rows}
    for attr, label, _, form in PROJECT_ROWS:
        if label not in given:
            continue
        r, x = given[label]
        try:
            x = _convert(x, form)
            setattr(b, attr, unit(x, "id") if attr in ("money", "emission_unit") else x)
        except SeriesError as e:
            rejected.append(Rejected("Proyek", r, T("{0}: {1}", T(label), str(e))))
    if PLANT in sheets:
        for r, g, _ in grid(PLANT, ["Nama"])[0]:
            try:
                plants.enlist(b, _text(g("Nama")))
            except DataError as e:
                rejected.append(Rejected(PLANT, r, str(e)))
        if len(b.plants) < 2:
            b.plants = []
    for sheet, (attr, cls, cols) in TABLES.items():
        if sheet not in sheets:
            continue                                     # misalnya template lama tanpa Mata uang: pakai bawaan
        items = []
        rows, _ = grid(sheet, [c for c, _, _ in cols if c not in NEW])
        for r, g, _ in rows:
            try:
                x = {a: _convert(g(c), form) for c, a, form in cols}
                if not x[cols[0][1]]:
                    raise SeriesError(T("Kolom {0} belum diisi.", T(cols[0][0])))
                if cls is Currency and x["rate"] is None:
                    raise SeriesError(T("Nilai mata uang belum diisi."))
                if any(getattr(i, cols[0][1]) == x[cols[0][1]] for i in items):
                    raise SeriesError(T("'{0}' sudah ada di baris lain.", x[cols[0][1]]))
                if cls is Scenario:
                    x["parent"], x["mode"] = canon(x["parent"] or BASE, (BASE,)), canon(x["mode"].lower() or OPTIMIZE, tuple(MODES))
                    x["horizon"] = canon(x["horizon"].lower() or YEARLY, tuple(HORIZONS))
                    if canon(x["name"], (BASE,)) == BASE:
                        raise SeriesError(T("'{0}' sudah tersedia dan tidak perlu ditulis.", T(BASE)))
                if cls in (FlowInfo, LimitInfo):
                    k = "kind" if cls is FlowInfo else "type"
                    x[k] = canon(x[k].lower(), FLOW_KINDS if cls is FlowInfo else LIMIT_TYPES)
                if cls is SupplierInfo:
                    x["kind"] = KIND_NAMES.get(canon(x["kind"], tuple(KIND_NAMES)), x["kind"].lower() or "beli")
                if cls is LimitInfo:
                    x["joint"] = x["joint"] and bool(b.plants)
                    for k in ("first", "last"):
                        x[k] = int(x[k] or 0)
                    x["basis"] = canon(x["basis"].lower(), BASES) or "lokasi"
                    x["gas"] = x["gas"].strip().lower() or CO2
                    if x["gas"] not in (CO2, CO2E):
                        raise SeriesError(T("'{0}' bukan pilihan. Pilihannya: {1}.", x["gas"], ", ".join(SCOPES)))
                for k in {"unit", "capacity_unit"} & x.keys():
                    x[k] = unit(x[k], "id")
                if "source" in x:
                    x["source"] = code(source(x["source"]))
                items.append(cls(**x))
                spots[sheet, x[cols[0][1]]] = r
            except SeriesError as e:
                rejected.append(Rejected(sheet, r, str(e)))
        setattr(b, attr, items)
    for v in b.variables:
        v.formula = formula(v.formula, "id", {x.name for x in b.variables})
    b.cells = {BASE: {}, **{s.name: {} for s in b.scenarios}}
    if TREE in sheets:
        _read_tree(b, wv[sheets[TREE]])
    if BOARD in sheets:
        for r, (_, text) in enumerate(wv[sheets[BOARD]].iter_rows(min_row=2, max_col=2, values_only=True), 2):
            try:
                b.board += [json.loads(text)] if text else []
            except (ValueError, TypeError):
                rejected.append(Rejected(BOARD, r, T("Isinya berubah dan tidak bisa dibaca. Simpan ulang grafiknya di dasbor.")))
    if DETAIL in sheets:
        _read_detail(b, wv[sheets[DETAIL]], rejected)
    if LINKS in sheets:
        for r, (k, when, text) in enumerate(wv[sheets[LINKS]].iter_rows(min_row=2, max_col=3, values_only=True), 2):
            try:
                if text:
                    b.links.setdefault(str(k), dict(isi=[], waktu=str(when or "")))["isi"] += json.loads(text)
            except (ValueError, TypeError):
                rejected.append(Rejected(LINKS, r, T("Isinya berubah dan tidak bisa dibaca. Pilih Perbarui dari Excel sesudah proyek dibuka.")))
    if PICTURES in sheets:
        _read_pictures(b, wv[sheets[PICTURES]], rejected)
    rows, first = grid("Data", DATA_COLS)
    try:
        for s in b.scenarios:
            b.order(s.name)
    except DataError as e:                               # induk salah: data tidak bisa ditelusuri
        rejected.append(Rejected("Skenario", 1, str(e)))
        return Import(b, rejected, 0, lang, spots)
    n = _load_cells(b, rows, [k for k in first if isinstance(k, int)], rejected, "Data", spots=spots)
    _settle(b)
    return Import(b, rejected, n, lang, spots)


def _read_tree(b, ws):
    """Kelompok di pohon. Isinya hanya hiasan, jadi baris yang tidak lengkap dilewati."""
    for section, folder, what in ws.iter_rows(min_row=2, max_col=3, values_only=True):
        section, folder, what = canon(_text(section), (*KINDS, *FLOW_KINDS)), _text(folder), _text(what)
        if section and folder:
            names = b.folders.setdefault(section, [])
            if folder not in names:
                names.append(folder)
            if what:
                kind, _, name = what.partition("/")
                b.placed[f"{canon(kind, KINDS)}/{name}"] = folder


def _read_detail(b, ws, rejected):
    blank = lambda: {k: [] for k in ("vintages", "state_mix", "surplus", "retrofits", "mixes")}
    for r in range(2, ws.max_row + 1):
        name, part, text, plant = (ws.cell(r, c).value for c in (1, 2, 3, 4))
        s = b.scenario(_text(name))
        if s is None or not text:
            continue
        try:
            s.detail = s.detail or blank()
            into = s.detail.setdefault("pabrik", {}).setdefault(_text(plant), blank()) if _text(plant) else s.detail
            if part in ("early", "longer"):              # hanya ditulis bila ada isinya
                into.setdefault(part, [])
            into[part] += json.loads(text)
        except (KeyError, ValueError, TypeError):
            rejected.append(Rejected(DETAIL, r, T("Isinya berubah dan tidak bisa dibaca. Salin ulang hasil optimasinya.")))


# ---- Menulis Excel ----------------------------------------------------------

FONT = "Arial"
MAIN, GREEN = (colors()[k].lstrip("#").upper() for k in ("merek", "merek-hijau"))
HEAD = PatternFill("solid", fgColor=MAIN)
TITLES = Font(name=FONT, size=10, bold=True, color="FFFFFF")
BRAND = Font(name=FONT, size=9, color=GREEN)
EMPTY = PatternFill("solid", fgColor="FFF6C9")
SCEN = PatternFill("solid", fgColor="F3F3F0")
BLUE = Font(name=FONT, size=10, color="0000FF")
BLACK = Font(name=FONT, size=10)
BOLD = Font(name=FONT, size=10, bold=True)
RED = Font(name=FONT, size=10, bold=True, color="B00020")
LINK = Font(name=FONT, size=10, color="0563C1", underline="single")
LINE = Border(bottom=Side(style="thin", color="A8A8A0"))
WRAP = Alignment(wrap_text=True, vertical="top")
SPARE = 300                             # baris kosong yang sudah punya daftar pilihan


def lang(ws) -> str:
    """Bahasa buku kerja yang sedang ditulis."""
    return getattr(ws.parent, "lang", "id")


def sheet(wb, code_, *at):
    """Lembar baru dengan nama dalam bahasa buku kerjanya."""
    return wb.create_sheet(say(T(code_), wb.lang), *at)


def put(ws, r, c, x, font=BLACK, fill=None, wrap=False, fmt=None):
    cell = ws.cell(r, c)
    if isinstance(x, str):
        x = say(x, lang(ws))
        cell.value = x
        if x[:1] in "=+-@":                              # teks tidak boleh dibaca Excel sebagai rumus
            cell.data_type = "s"
            cell.quotePrefix = True
    else:
        cell.value = x
    cell.font = font
    if fill:
        cell.fill = fill
    if wrap:
        cell.alignment = WRAP
    if fmt:
        cell.number_format = fmt
    return cell


def head(ws, titles, widths=(), freeze="A2"):
    for i, t in enumerate(titles, 1):
        c = put(ws, 1, i, T(t) if isinstance(t, str) else t, TITLES, HEAD)
        c.border, c.alignment = LINE, Alignment(vertical="center", wrap_text=True)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = freeze


def choose(ws, col, name, ref, last, message=""):
    """Daftar pilihan lewat nama rentang; rujukan langsung ke lembar lain hilang setelah disimpan Excel lalu dibaca openpyxl."""
    ws.parent.defined_names[name] = DefinedName(name, attr_text=ref)
    v = DataValidation(type="list", formula1=name, allow_blank=True, showErrorMessage=False)
    if message:
        v.prompt, v.promptTitle, v.showInputMessage = say(message, lang(ws))[:250], "Divo", True
    ws.add_data_validation(v)
    v.add(f"{col}2:{col}{last}")


GUIDE = [
    (T("Urutan mengisi"), None),
    (T("1. Proyek"), T("Nama, tahun, dan satuan hasil.")),
    (T("2. Aliran"), T("Semua energi, bahan, produk antara, dan produk akhir. Energi bisa mengambil nilai kalor dan faktor emisi dari lembar Bahan bakar lewat kolom Bahan bakar acuan.")),
    (T("3. Teknologi"), T("Semua pilihan alat, prosesnya, dan produk utamanya.")),
    (T("Pemasok"), T("Bila perlu: kontrak listrik, REC, atau pemasok lain untuk aliran yang sama. Pemasok Beli tidak perlu ditulis karena datanya ada di alirannya.")),
    (T("4. Data"), T("Satu baris untuk satu data: harga, permintaan, pemakaian energi, biaya, kapasitas awal, dan seterusnya. Lembar Daftar isian menjelaskan semua variabel.")),
    (T("5. Batas"), T("Bila perlu: pangsa, pembangunan, pasokan, stok, atau emisi. Angkanya diisi di Data dengan Objek = Batas.")),
    (T("6. Skenario"), T("Nama, induk, dan mode. Di Data, tulis hanya nilai yang berbeda dari induknya. Skenario tanpa perubahan, misalnya Acuan, berguna sebagai pembanding.")),
    ("", None),
    (T("Aturan penting"), None),
    (T("Satuan"), T("Tulis satuan aslinya, misalnya USD/t, GJ/t, kcal/kg, atau IDR/kWh. Divo yang mengubahnya. Satuan yang tidak cocok ditolak dengan penjelasan.")),
    (T("Antartahun"), T("Kolom Cara menentukan isian: tetap, interpolasi, pertumbuhan, per tahun, atau rumus. Bila kosong, Divo menebak: hanya Nilai = tetap, hanya kolom tahun = interpolasi.")),
    (T("Tahun historis"), T("Sebelum Tahun mulai skenario, semua skenario memakai Data dasar.")),
    (T("Skenario gabungan"), T("Isi Gabungan dari dengan beberapa nama, dipisah titik koma. Bila datanya sama, skenario yang disebut lebih dulu yang berlaku.")),
    (T("Mencabut nilai"), T("Tulis 'kosong' di Cara untuk membatalkan batas atau harga dari induknya.")),
    (T("Persen"), T("Satuan % dan nilai 10 berarti 10%. Sel berformat persen juga terbaca benar.")),
    (T("Warna"), T("Biru = isian. Latar kuning = data yang masih dibutuhkan.")),
    (T("Yang tidak boleh diubah"), T("Nama lembar dan judul kolom. Urutan baris dan kolom boleh diubah.")),
]


EXAMPLE = [("Data dasar", "Aliran", "Baja", "permintaan", "", "interpolasi", None, "kt", "2025: 500; 2050: 800"),
           ("Data dasar", "Aliran", "Batu bara", "harga", "", "tetap", 95, "USD/t", None),
           ("Data dasar", "Teknologi", "Tanur A", "pemakaian", "Batu bara", "tetap", 18, "GJ/t", None),
           ("Data dasar", "Teknologi", "Tanur A", "kapasitas awal", "2010", "tetap", 520, "kt", None),
           ("Hijau", "Proyek", "", "harga karbon", "", "pertumbuhan", 5, "USD/t CO2", "2030: 20")]


def write_workbook(b: Book, path, problems=(), lang="id") -> None:
    """Menulis seluruh proyek ke template. `problems` menjadi lembar Masalah dengan tautan ke datanya."""
    wb = Workbook()
    wb.lang = lang
    ws = wb.active
    ws.title = say(T("Petunjuk"), lang)
    put(ws, 1, 1, T("Divo: data proyek {0}", b.name), Font(name=FONT, size=14, bold=True))
    if b.note:
        put(ws, 2, 1, b.note, RED)
    put(ws, 3, 1, f"Divo | {TAGLINE}", BRAND)
    for r, (a, t) in enumerate(GUIDE, 4):
        put(ws, r, 1, a, BOLD)
        if t:
            put(ws, r, 2, t, wrap=True)
    r = 4 + len(GUIDE) + 1
    put(ws, r, 1, T("Contoh baris di lembar Data (hanya contoh, tidak ikut dihitung)"), BOLD)
    for *x, way, number, unit, years_ in EXAMPLE:
        r += 1
        where = J(" | ", [T(t) for t in x if t])
        shown = J("; ", [t for t in (T("Nilai: {0}", number) if number is not None else "", T("kolom tahun {0}", years_) if years_ else "") if t])
        put(ws, r, 2, T("{0}  >  Cara: {1}; {2}; Satuan: {3}", where, T(way), shown, unit))
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 26, 110

    ws = sheet(wb, "Proyek")
    head(ws, ["Isian", "Nilai", "Penjelasan"], (24, 48, 74))
    for r, (attr, label, text, _) in enumerate(PROJECT_ROWS, 2):
        put(ws, r, 1, T(label), BOLD)
        put(ws, r, 2, Unit(getattr(b, attr)) if attr in ("money", "emission_unit") else getattr(b, attr), BLUE, wrap=True).alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")
        put(ws, r, 3, T(text), wrap=True)

    if b.plants:
        ws = sheet(wb, PLANT)
        head(ws, ["Nama"], (34,))
        for r, x in enumerate(b.plants, 2):
            put(ws, r, 1, x, BLUE)
    spots, sheets = {}, {}
    wide = {"Nama": 34, "Keterangan": 50, "Sumber": 60, "Teknologi": 40, "Gabungan dari": 40, "Induk": 26, "Bahan bakar acuan": 26, "Produk utama": 22, "Rumus": 60}
    for name in ("Aliran", "Teknologi", "Pemasok", "Batas", "Skenario"):
        sheets[name] = sheet(wb, name)
    data = sheet(wb, "Data")
    for name in ("Bahan bakar", "Mata uang", "Variabel sendiri"):
        sheets[name] = sheet(wb, name)
    own = {x.name for x in b.variables}
    shown = dict(unit=Unit, capacity_unit=Unit, source=source, kind=_kind, type=T, mode=T, horizon=T, basis=T, gas=_scope, formula=lambda x: Formula(x, own))
    for name, (attr, _, cols) in TABLES.items():
        ws = sheets[name]
        cols = [x for x in cols if x[1] != "joint" or b.plants]
        head(ws, [c for c, _, _ in cols], [wide.get(c, 18) for c, _, _ in cols])
        for r, x in enumerate(getattr(b, attr), 2):
            for c, (_, a, form) in enumerate(cols, 1):
                v = getattr(x, a)
                put(ws, r, c, "; ".join(v) if form is list else T(YES if v else NO) if form is bool else None if v == "" or (a in ("first", "last") and not v) else shown.get(a, lambda x: x)(v), BLUE)
            spots[name, getattr(x, cols[0][1])] = r

    ws = data
    pts = {y for cells in b.cells.values() for v in cells.values() for y in v.points}
    years = sorted(set(range(b.first_year, b.end_year + 1)) | pts)
    names, many = columns(b), bool(b.plants)
    at_ = {c: i for i, c in enumerate(names, 1)}
    wide_ = [20, 12, 28, 24, 24, 20, 13, 12, 16, 24, 24]
    if many:
        wide_.insert(1, 18)
    head(ws, names + years, (*wide_, *(8.5,) * len(years)), f"{get_column_letter(at_['Cara'] + 1)}2")
    n, fixed = 1, at_["Rincian 2"]
    for s, a, v in sorted_cells(b):
        n += 1
        spots[s, a] = n
        shade = SCEN if unlayer(s) != (BASE, "") else None
        for c, x in enumerate(data_row(s, a, v, years, many), 1):
            if x is not None and x != "":
                put(ws, n, c, x, BLACK if c <= fixed else BLUE, shade if c <= fixed else None)
    for p in problems:                                   # data yang dibutuhkan tetapi belum ada: baris kuning
        if _needs_row(p, spots):
            n += 1
            spots[p.scenario, p.addr] = n
            _blank_row(ws, n, b, p, at_)
    last = n + SPARE
    ws.auto_filter.ref = f"A1:{get_column_letter(len(names) + len(years))}{n}"

    ref = sheet(wb, "Daftar isian")
    _reference(ref)
    lists = sheet(wb, "Pilihan")
    lists.sheet_state = "hidden"
    for c, xs in enumerate((KINDS, list(dict.fromkeys(v.name for v in VARS)), WAYS, FLOW_KINDS, LIMIT_TYPES, MODES, (YES, NO), KIND_NAMES, BASES, tuple(SCOPES)), 1):
        for r, x in enumerate(xs, 1):
            lists.cell(r, c, say(T(x), lang))
    at = lambda name, col, last: f"'{say(T(name), lang)}'!${col}$2:${col}${last}"
    pick = lambda c, m: at("Pilihan", c, m).replace("$2:", "$1:")
    var_n = len(dict.fromkeys(v.name for v in VARS))
    letter = lambda c: get_column_letter(at_[c])
    choose(data, letter("Objek"), "Divo_objek", pick("A", len(KINDS)), last)
    choose(data, letter("Variabel"), "Divo_variabel", pick("B", var_n), last, T("Lihat lembar Daftar isian untuk arti, satuan, dan rinciannya."))
    choose(data, letter("Cara"), "Divo_cara", pick("C", len(WAYS)), last, T("Boleh kosong. Hanya Nilai = tetap; hanya kolom tahun = interpolasi."))
    choose(data, letter("Skenario"), "Divo_skenario", at("Skenario", "A", 100), last, T("Kosong berarti {0}.", T(BASE)))
    if many:
        choose(data, letter(PLANT), "Divo_pabrik", at(PLANT, "A", 100), last, T("Kosong berarti berlaku di semua pabrik yang tidak mengisinya sendiri."))
    choose(sheets["Aliran"], "B", "Divo_jenis_aliran", pick("D", len(FLOW_KINDS)), 500)
    choose(sheets["Aliran"], "D", "Divo_bahan_bakar", at("Bahan bakar", "A", max(len(b.fuels), 1) + 1), 500)
    choose(sheets["Teknologi"], "C", "Divo_aliran", at("Aliran", "A", 500), 500)
    choose(sheets["Batas"], "B", "Divo_jenis_batas", pick("E", len(LIMIT_TYPES)), 500)
    choose(sheets["Batas"], "D", "Divo_aliran", at("Aliran", "A", 500), 500)
    choose(sheets["Batas"], "G", "Divo_ya_tidak", pick("G", 2), 500)
    choose(sheets["Batas"], "I", "Divo_basis", pick("I", len(BASES)), 500)
    choose(sheets["Batas"], "J", "Divo_gas", pick("J", len(SCOPES)), 500)
    choose(sheets["Teknologi"], "F", "Divo_ya_tidak", pick("G", 2), 500)
    choose(sheets["Pemasok"], "B", "Divo_aliran", at("Aliran", "A", 500), 500)
    choose(sheets["Pemasok"], "C", "Divo_jenis_pemasok", pick("H", len(KIND_NAMES)), 500)
    choose(sheets["Skenario"], "D", "Divo_mode", pick("F", len(MODES)), 100)

    if b.folders:
        ws = sheet(wb, TREE)
        head(ws, ["Bagian", "Kelompok", "Isi"], (18, 34, 50))
        r = 1
        for section, names in b.folders.items():
            for f in names:
                inside = [k for k, x in b.placed.items() if x == f and _section(b, k) == section]
                for k in inside or [None]:
                    r += 1
                    kind, _, name = (k or "").partition("/")
                    for c, x in enumerate((T(section), f, k and T("{0}/{1}", T(kind), name)), 1):
                        put(ws, r, c, x)
    if b.board:
        ws = sheet(wb, BOARD)
        head(ws, ["Judul", "Isi (dibuat Divo, jangan diubah)"], (44, 110))
        for r, x in enumerate(b.board, 2):
            put(ws, r, 1, x.get("title", ""))
            put(ws, r, 2, json.dumps(x, ensure_ascii=False))
    if any(s.detail for s in b.scenarios):
        ws = sheet(wb, DETAIL)
        own_ = any("pabrik" in (s.detail or {}) for s in b.scenarios)
        head(ws, ["Skenario", "Bagian", "Isi (dibuat Divo, jangan diubah)", *([PLANT] if own_ else [])], (30, 14, 90, 24))
        r = 1
        for s in b.scenarios:
            detail = dict(s.detail or {})
            theirs = detail.pop("pabrik", {})
            blocks = [(part, chunk, "") for part, rows in detail.items() for chunk in _chunks(rows)]
            # Setiap bagian pabrik ditulis walaupun kosong, supaya tidak tertukar dengan rencana pabrik pertama
            blocks += [(part, chunk, plant) for plant, one in theirs.items() for part, rows in one.items() for chunk in (list(_chunks(rows)) or ["[]"])]
            for block in blocks:
                r += 1
                for c, x in enumerate((s.name, *block), 1):
                    put(ws, r, c, x or None)
    if b.links:                                          # isi Excel lain yang disebut rumus, supaya berkas ini tetap bisa dihitung di komputer lain
        ws = sheet(wb, LINKS)
        head(ws, ["Berkas dan rentang", "Dibaca", "Isi (dibuat Divo, jangan diubah)"], (50, 26, 90))
        r = 1
        for k, x in b.links.items():
            for chunk in _chunks(x["isi"]):
                r += 1
                for c, y in enumerate((k, x.get("waktu", ""), chunk), 1):
                    put(ws, r, c, y)
    if b.pfd or b.layouts:
        ws = sheet(wb, PICTURES)
        head(ws, ["Bagian", "Nama", "Isi (dibuat Divo, jangan diubah)"], (14, 34, 110))
        r = 1
        for part, name, x in (*((SHEET, s["nama"], s) for s in b.pfd), *((TOOL, k, x) for k, x in b.alat.items()), *((SPOT, k, x) for k, x in b.layouts.items())):
            text = json.dumps(x, ensure_ascii=False)
            for i in range(0, len(text), CELL):
                r += 1
                for c, y in enumerate((part, name, text[i:i + CELL]), 1):
                    put(ws, r, c, y)
    if problems:
        problem_sheet(sheet(wb, "Masalah", 1), problems, (), spots)
        _front(wb, 1)
    _save(wb, path)


def _section(b, key):
    kind, _, name = key.partition("/")
    f = b.flow(name) if kind == FLOW else None
    return f.kind if f else kind


def _front(wb, i):
    for ws in wb.worksheets:
        ws.sheet_view.tabSelected = False
    wb.active = i


def _needs_row(p, spots) -> bool:
    if p.addr is None or (p.addr.kind, p.addr.var) not in SPEC or (BASE, p.addr) in spots or (p.scenario, p.addr) in spots:
        return False
    spec = SPEC[p.addr.kind, p.addr.var]
    return bool(p.addr.name or p.addr.kind == KINDS[0]) and bool(p.addr.item or not spec.item) and bool(p.addr.sub or not spec.sub)


def _blank_row(ws, n, b, p, col):
    """Baris kuning yang tinggal diisi."""
    a, own = p.addr, lambda x: T(x) if x == PURCHASE else x
    for c, x in zip(DATA_COLS, (p.scenario, T(a.kind), a.name, T(a.var), own(a.item), own(a.sub))):
        put(ws, n, col[c], x or None)
    put(ws, n, col["Satuan"], _wanted(b, p.addr), BLUE)
    for c in ("Cara", "Nilai"):
        ws.cell(n, col[c]).fill = EMPTY


def unexplained(got: Import, problems) -> list:
    """Masalah selain yang hanya muncul karena barisnya ditolak; alasannya sudah ada di baris itu."""
    low = lambda xs: tuple(_text(x).casefold() for x in xs)
    blocked = {low(r.raw[1:6]) for r in got.rejected if r.raw}
    return [p for p in problems if p.addr is None or low(p.addr) not in blocked]


def write_fixes(origin, path, got: Import, problems) -> None:
    """Salinan berkas pengguna dengan lembar Masalah di depan. Berkas aslinya tidak diubah."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        wb = load_workbook(origin)
    wb.lang = got.lang
    for name in _names(["Masalah"]):
        if name in wb.sheetnames:
            del wb[name]
    ws, spots = wb["Data"], dict(got.spots)
    known = _names(DATA_COLS)
    col = {known.get(c.value, c.value): c.column for c in ws[1]}
    n = max((r for r in range(1, ws.max_row + 1) if any(c.value not in (None, "") for c in ws[r])), default=1)
    for p in problems:
        if _needs_row(p, spots):
            n += 1
            spots[p.scenario, p.addr] = n
            _blank_row(ws, n, got.book, p, col)
    if ws.auto_filter.ref:
        ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{n}"
    problem_sheet(sheet(wb, "Masalah", 0), problems, got.rejected, spots)
    _front(wb, 0)
    _save(wb, path)


def _wanted(b, addr):
    try:
        t = b.target(addr)
        return None if t is None else Unit(units.show(t))
    except (units.UnitError, AttributeError):
        return None


def _read_pictures(b, ws, rejected):
    """Gambar pabrik dan letak kotak. Isi yang panjang terbagi di beberapa baris berturut-turut."""
    parts, first, known = {}, {}, {k.casefold(): v for k, v in _names([SHEET, TOOL, SPOT]).items()}
    for r, (part, name, text) in enumerate(ws.iter_rows(min_row=2, max_col=3, values_only=True), 2):
        part = known.get(_text(part).casefold())
        if part and text:
            parts[part, str(name)] = parts.get((part, str(name)), "") + str(text)
            first.setdefault((part, str(name)), r)
    for (part, name), text in parts.items():
        try:
            x = json.loads(text)
            if not isinstance(x, dict):
                raise ValueError
        except ValueError:
            rejected.append(Rejected(PICTURES, first[part, name], T("Isinya berubah dan tidak bisa dibaca. Simpan ulang gambarnya di tab Diagram.")))
            continue
        if part == SHEET:
            b.pfd.append(x)
        else:
            (b.alat if part == TOOL else b.layouts)[name] = x
    pfd.bersih(b)


def _chunks(rows, limit=CELL):
    """Teks JSON berisi beberapa baris; satu sel Excel paling banyak 32.767 huruf."""
    part, size = [], 0
    for x in rows:
        t = json.dumps(x, ensure_ascii=False)
        if part and size + len(t) > limit:
            yield "[" + ",".join(part) + "]"
            part, size = [], 0
        part.append(t)
        size += len(t) + 1
    if part:
        yield "[" + ",".join(part) + "]"


def problem_sheet(ws, problems, rejected, spots, link="Data"):
    """D-07: setiap masalah punya tautan ke lokasi datanya."""
    head(ws, ["Tingkat", "Skenario", "Data", "Masalah", "Letak"], (12, 24, 52, 90, 22))
    r = 1
    for x in rejected:
        r += 1
        for c, v in enumerate((T("ditolak"), None, _origin(x), x.text), 1):
            put(ws, r, c, v, RED if c == 1 else BLACK, wrap=c > 2)
        put(ws, r, 5, T("{0} baris {1}", T(x.sheet), x.row), LINK).hyperlink = f"#'{say(T(x.sheet), lang(ws))}'!A{x.row}"
    for p in sorted(problems, key=lambda p: p.level != WRONG):
        r += 1
        for c, v in enumerate((T(p.level), p.scenario, str(p.addr) if p.addr else None, p.text), 1):
            put(ws, r, c, v, RED if c == 1 and p.level == WRONG else BLACK, wrap=c > 2)
        name, row = _spot(p, spots, link)
        if name:
            cell = put(ws, r, 5, T("{0} baris {1}", T(name), row), LINK)
            cell.hyperlink = f"#'{say(T(name), lang(ws))}'!A{row}"


def _origin(x):
    return " / ".join(_text(v) for v in x.raw[1:6] if _text(v)) or None


def _spot(p, spots, link):
    if p.addr is None:
        return "Proyek" if not p.scenario or p.scenario == BASE else "Skenario", spots.get(("Skenario", p.scenario), 2)
    for s in (p.scenario, BASE):
        if (s, p.addr) in spots:
            return link, spots[s, p.addr]
    row = spots.get((p.addr.kind, p.addr.name))
    if row:
        return p.addr.kind, row
    return (link, 2)


def _reference(ws):
    head(ws, ["Objek", "Variabel", "Rincian", "Rincian 2", "Contoh satuan", "Bila tidak diisi", "Hanya di Data dasar", "Arti"],
         (12, 28, 14, 14, 26, 18, 14, 90))
    words = {"uang": "USD", "/co2": "/t CO2", "/aliran": "/satuan aliran", "aliran": "satuan aliran", "kalor": "GJ/t atau kcal/kg",
             "co2": "t CO2", "aliran:item": "satuan Rincian", "/utama": "/satuan produk utama", "campuran": "GJ", "aliran:sub": "satuan Rincian 2",
             "/campuran": "/satuan campuran, atau %", "daya": "MW", "/daya": "/MW", "luas": "m2", "/kapasitas": "/satuan kapasitas", "kapasitas": "satuan kapasitas", "utama": "%",
             "tahun": "tahun", "polos": "tanpa satuan", "batas": "sesuai jenis batas", "bebas": "bebas",
             "ch4": "kg CH4", "n2o": "kg N2O", "gas": "kg gas", "/aliran:item": "/satuan aliran"}
    r = 1
    for v in VARS:
        r += 1
        unit = "%" if v.name == "tingkat operasi" else J("", [T(words[u]) for u in v.unit]) if v.unit else T("ya / tidak") if v.form == "pilihan" else "%"
        if v.choices:
            unit = J(" / ", [T(c) for c in v.choices])
        d = v.default
        shown = T("tidak ada") if d is None else T(d.text) if d.way == "pilihan" else T("{0} {1}", f"{d.number:g}", Unit(d.unit)) if d.unit not in ("*", "") else f"{d.number:g}"
        for c, x in enumerate((T(v.kind), T(v.name), T(v.item), T(v.sub), unit, shown, T(YES) if v.base_only else None, T(v.help)), 1):
            put(ws, r, c, x or None, wrap=c == 8)
    r += 2
    for title, d in (("Cara mengisi", WAYS), ("Jenis batas", {k: v[0] for k, v in LIMIT_TYPES.items()}), ("Jenis pemasok", {v[0]: v[1] for v in SUPPLIER_TYPES.values()})):
        put(ws, r, 1, T(title), BOLD)
        for k, t in d.items():
            r += 1
            put(ws, r, 2, T(k), BOLD)
            put(ws, r, 8, T(t), wrap=True)
        r += 2


def _save(wb, path):
    """openpyxl menulis angka 16 digit; di sini semua digit ditulis supaya impor kembali persis sama."""
    plain = _xl_writer.safe_string
    _xl_writer.safe_string = lambda x: repr(float(x)) if isinstance(x, float) else plain(x)
    try:
        wb.save(path)
    except PermissionError:
        raise SheetError(T("'{0}' sedang dibuka aplikasi lain. Tutup dulu berkasnya.", Path(path).name)) from None
    finally:
        _xl_writer.safe_string = plain


# ---- CSV --------------------------------------------------------------------

def write_csv(b: Book, path, delimiter=",", lang="id") -> None:
    """Data semua skenario. Pemisah titik koma memakai koma desimal, supaya terbuka benar di Excel Indonesia."""
    pts = {y for cells in b.cells.values() for v in cells.values() for y in v.points}
    years = sorted(set(range(b.first_year, b.end_year + 1)) | pts)

    def show(x):
        if isinstance(x, float):
            x = repr(x)
            return x.replace(".", ",") if delimiter == ";" else x
        return "" if x is None else say(x, lang) if isinstance(x, str) else x

    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=delimiter)
        w.writerow([say(T(c), lang) for c in columns(b)] + years)
        for s, a, v in sorted_cells(b):
            w.writerow([show(x) for x in data_row(s, a, v, years, bool(b.plants))])


def read_csv(path, b: Book) -> Import:
    """Membaca data CSV ke salinan proyek `b`. Objek dan skenarionya harus sudah ada."""
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise SheetError(T("Tulisan di '{0}' tidak terbaca. Simpan sebagai CSV UTF-8, lalu coba lagi.", Path(path).name))
    top = text.split("\n", 1)[0]
    delimiter = max(",;\t", key=top.count)
    try:
        table = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    except csv.Error as e:
        raise SheetError(T("'{0}' bukan CSV yang bisa dibaca: {1}.", Path(path).name, e)) from None
    if not table:
        raise SheetError(T("Berkas CSV kosong."))
    first, known = {}, _names([*DATA_COLS, PLANT])
    for i, k in enumerate(known.get(x.strip(), x.strip()) for x in table[0]):
        first.setdefault(int(k) if k.isdigit() and len(k) == 4 else k, i)
    missing = [c for c in ("Objek", "Nama", "Variabel", "Satuan") if c not in first]
    if missing:
        raise SheetError(T("CSV tidak punya kolom {0}. Judul kolomnya sama dengan lembar Data di template.", listed(missing)))
    new, rejected = clone(b), []
    rows = [(n, lambda k, row=row: row[first[k]] if k in first and first[k] < len(row) else None, lambda k: False)
            for n, row in enumerate(table[1:], 2) if any(x.strip() for x in row)]
    n = _load_cells(new, rows, [k for k in first if isinstance(k, int)], rejected, Path(path).name, "." if delimiter == "," else ",")
    _settle(new)
    return Import(new, rejected, n)


# ---- Menggabungkan dan pratinjau --------------------------------------------

def merge(old: Book, new: Book) -> Book:
    """Menerapkan isi `new` ke `old`: yang ada di `new` menambah atau mengganti, sisanya tetap."""
    out = clone(old)
    for f in PROJECT_ROWS:
        setattr(out, f[0], getattr(new, f[0]))
    for attr, _, cols in TABLES.values():
        key, have = cols[0][1], getattr(out, attr)
        at = {getattr(x, key): i for i, x in enumerate(have)}
        for x in getattr(new, attr):
            k = getattr(x, key)
            if k in at:
                have[at[k]] = x
            else:
                have.append(x)
    for section, names in new.folders.items():
        have = out.folders.setdefault(section, [])
        have += [n for n in names if n not in have]
    out.placed.update(new.placed)
    out.board = new.board or out.board
    out.alat.update(new.alat)
    for k, x in new.layouts.items():
        out.layouts[k] = out.layouts.get(k, {}) | x
    for s in new.pfd:                                    # lembar yang namanya sama diganti
        i = next((i for i, x in enumerate(out.pfd) if x["nama"] == s["nama"]), None)
        if i is not None:
            out.pfd[i] = s | dict(id=out.pfd[i]["id"])
        else:
            ids, n = {x["id"] for x in out.pfd}, 1
            while f"l{n}" in ids:
                n += 1
            out.pfd.append(s | dict(id=f"l{n}"))
    for s, cells in new.cells.items():
        out.cells.setdefault(s, {}).update(cells)
    out.plants += [p for p in new.plants if p not in out.plants]
    if not new.plants:                                   # berkas satu pabrik tidak tahu cakupan batas
        joint = {x.name for x in old.limits if x.joint}
        for x in out.limits:
            x.joint = x.name in joint
    return clone(out)


def changes(old: Book, new: Book) -> list:
    """F-03: yang ditambah, diubah, dan dihapus, dengan nilai lama dan baru."""
    a, b, out = to_dict(old), to_dict(new), []

    def compare(where, x, y):
        for k in dict.fromkeys([*x, *y]):
            if x.get(k) != y.get(k):
                out.append(dict(jenis="tambah" if k not in x else "hapus" if k not in y else "ubah", letak=T(where), data=T(k) if type(k) is str and where == "Proyek" else k,
                                lama=x.get(k), baru=y.get(k)))

    label = {f[0]: f[1] for f in PROJECT_ROWS}
    compare("Proyek", *({label[k]: str(v) for k, v in d["info"].items() if k in label} for d in (a, b)))
    for sheet, (attr, cls, cols) in TABLES.items():
        names = {f.name: c for c, f_, _ in cols for f in fields(cls) if f.name == f_}
        own = dict(kind=_kind, type=T, mode=T, horizon=T, basis=T, gas=_scope, unit=Unit, capacity_unit=Unit, source=source)
        show = lambda x: J("; ", [T("{0}: {1}", T(names[k]), ", ".join(v) if isinstance(v, list) else T(YES) if v is True else own.get(k, lambda x: x)(v)) for k, v in x.items()
                                  if k in names and v not in ("", [], None, False) and (k, v) not in (("basis", "lokasi"), ("gas", CO2))])
        compare(sheet, {x[cols[0][1]]: show(x) for x in a[attr]}, {x[cols[0][1]]: show(x) for x in b[attr]})
    compare(PLANT, {p: p for p in old.plants}, {p: p for p in new.plants})
    compare("Data", {_key(plants.title(s), k): describe(v) for s, c in old.cells.items() for k, v in c.items()},
            {_key(plants.title(s), k): describe(v) for s, c in new.cells.items() for k, v in c.items()})
    return out


def _key(s, a):
    return T("[{0}] {1}", s, a)


def describe(v: Value) -> str:
    """Isian dalam satu baris, misalnya "2025: 4; 2050: 4,5 USD/GJ (interpolasi)"."""
    num = lambda x: Num(f"{x:.10g}")
    if v.way in ("sisanya", "kosong"):
        main = T(v.way)
    elif v.way in ("rumus", "pilihan"):
        main = Formula(v.text) if v.way == "rumus" else T(v.text)
    else:
        main = num(v.number) if v.number is not None else ""
        if v.way == "pertumbuhan":
            main = T("{0}% per tahun", main)
        if v.points:
            main = J("; ", [main] * bool(main) + [T("{0}: {1}", y, num(x)) for y, x in sorted(v.points.items())])
    way = "" if v.way in ("tetap", "sisanya", "kosong", "pilihan") else T(" ({0})", T(v.way))
    return J("", [main, T(" {0}", Unit(v.unit)) if v.unit else "", way, T(" [sumber: {0}]", source(v.source)) if v.source else ""])
