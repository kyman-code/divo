"""Tabel isian seperti spreadsheet (D-02, U-03, F-06).

Setiap baris satu data; kolomnya cara mengisi, nilai, satuan, tahun, sumber, dan keterangan. Penanda sel:
e = diisi di skenario ini, i = diisi di induknya, c = dihitung, x = tidak bisa diisi di sini,
y = berbeda dari induknya, r = bermasalah.
"""
from __future__ import annotations

import json
import re
from copy import deepcopy

from ..bahasa import Formula, T, Unit, canon, cap, formula, listed, low, source
from ..book import ACCOUNT, BASE, DEFAULT, Book, View, _same
from ..model import PURCHASE, REST
from ..schema import ASSUMPTION, FLOW, LIMIT, LIMIT_TYPES, NEEDS, PROJECT, SPEC, STATS, SUPPLIER, SUPPLIER_TYPES, TECH, VARS, Addr
from ..schema import PLANS as PLAN
from .. import links, references
from ..expression import FUNCTIONS, CycleError, PlaceError
from ..series import SeriesError, Value, compile_formula, parse_number
from .. import units
from .objects import KIND_OF, EditError, assumptions, clean_name, delete_row, inside, mixes, split_key, tree  # noqa: F401

FOLLOW = "ikuti induk"
SHARE = ("pangsa", "pangsa campuran")
ADVANCED = {"pajak energi", "tingkat pasokan", "porsi bahan baku", "penghematan operasi", "subsidi investasi", "subsidi operasi",
            "tingkat operasi", "cara pensiun", "bentuk Weibull", "subsidi retrofit", "umur cicilan retrofit",
            "harga karbon untuk Scope 2", "faktor emisi biogenik", *STATS, "faktor kalibrasi",
            "investasi pemasangan", "investasi infrastruktur", "penurunan investasi", "masa bangun", "biaya operasi tetap", "biaya operasi tetap dari investasi",
            "faktor ketersediaan", "beban minimum", "penurunan kinerja", "tahun tersedia", "TRL",
            "basis Scope 2 untuk harga karbon", "faktor emisi Scope 2 pasar", "biaya beban", "daya tersambung", "batas daya", "faktor beban"}
ROOM = ("kapasitas maksimum", "luas tersedia", "kebutuhan luas", "pangsa pasokan maksimum")
POWER = ("biaya beban", "daya tersambung", "batas daya", "faktor beban")
CO2E_ONLY = ("edisi GWP", "gas untuk harga karbon", "faktor emisi CH4", "faktor emisi N2O")
BOUGHT = ("harga", "pajak energi", "faktor emisi Scope 2", "faktor emisi Scope 2 pasar", *POWER)       # isian pemasok "Beli"
GROUPS = {
    PROJECT: {"Umum": ("harga karbon", "harga karbon untuk Scope 2", "basis Scope 2 untuk harga karbon", "diskonto sosial",
                       "cakupan gas", "edisi GWP", "gas untuk harga karbon"), "Kalibrasi": STATS[:2]},
    ASSUMPTION: {"Asumsi": ("nilai",)},
    FLOW: {"Permintaan dan harga": ("permintaan", "harga", "pajak energi", "tingkat pasokan"),
           "Emisi dan nilai kalor": ("faktor emisi fosil", "faktor emisi biogenik", "faktor emisi CH4", "faktor emisi N2O", "faktor emisi Scope 2",
                                     "faktor emisi Scope 2 pasar", "nilai kalor"),
           "Biaya beban": POWER,
           "Pangsa pemasok": ("pangsa",), "Kalibrasi": ("statistik pemakaian", "faktor kalibrasi")},
    TECH: {"Energi dan bahan": ("hasil", "pemakaian", "efisiensi", "porsi bahan baku", "kebutuhan campuran", "pilihan campuran", "penghematan operasi", "penurunan kinerja"),
           "Emisi": ("CO2 proses", "tingkat penangkapan", "faktor CH4 pembakaran", "faktor N2O pembakaran", "gas proses"),
           "Biaya": ("investasi", "investasi pemasangan", "investasi infrastruktur", "penurunan investasi", "masa bangun", "subsidi investasi", "porsi valuta asing",
                     "biaya operasi", "biaya operasi tetap", "biaya operasi tetap dari investasi", "subsidi operasi", "tingkat diskonto"),
           "Kapasitas dan umur": ("umur", "kapasitas awal", "boleh dibangun", "tahun tersedia", "TRL", "tingkat operasi", "faktor ketersediaan", "beban minimum",
                                  "cara pensiun", "bentuk Weibull"),
           "Batas pasokan": ROOM,
           "Pergantian aset": ("cara pergantian", "biaya perpanjangan", "lama perpanjangan", "biaya pembongkaran", "nilai sisa"),
           "Retrofit": ("biaya retrofit", "subsidi retrofit", "umur cicilan retrofit"),
           "Rencana analis": ("pangsa campuran", *PLAN)},
    LIMIT: {"Batas": ("minimum", "maksimum", "laju minimum", "laju maksimum", "dasar laju")},
    SUPPLIER: {"Harga dan emisi": BOUGHT[:4], "Volume dan masa kontrak": ("volume minimum", "volume maksimum", "tahun mulai", "tahun selesai"), "Biaya beban": POWER,
               "Rencana analis": ("rencana pembelian",)},
}
GROUP_OF = {(k, v): g for k, d in GROUPS.items() for g, vs in d.items() for v in vs}
LABEL = {"hasil": "Hasil: {0}", "pemakaian": "Pemakaian: {0}", "porsi bahan baku": "Porsi bahan baku: {0}",
         "kebutuhan campuran": "Kebutuhan campuran {0}", "pilihan campuran": "Pilihan campuran {0}: {1}",
         "pangsa campuran": "Pangsa campuran {0}: {1}", "kapasitas awal": "Kapasitas awal, dipasang {0}",
         "biaya retrofit": "Biaya retrofit dari {0}", "subsidi retrofit": "Subsidi retrofit dari {0}",
         "umur cicilan retrofit": "Umur cicilan retrofit dari {0}", "rencana retrofit": "Rencana retrofit dari {0}", "pangsa": "Pangsa: {0}",
         "efisiensi": "Efisiensi: {0}", "biaya operasi": "Biaya operasi variabel", "tingkat diskonto": "Biaya modal (tingkat diskonto)",
         "faktor CH4 pembakaran": "Faktor CH4 pembakaran: {0}", "faktor N2O pembakaran": "Faktor N2O pembakaran: {0}", "gas proses": "Gas proses: {0}"}
# Peran setiap isian (T7-1). Yang dihitung optimasi memakai sebutan hasilnya, bukan "rencana".
ROLES = {"isi": T("Anda isi"), "batas": T("Batas"), "periksa": T("Batas, hanya diperiksa"), "hitung": T("Dihitung optimasi"), "hasil": T("Hasil perhitungan")}
MADE = {"rencana pembangunan": "Pembangunan", "rencana retrofit": "Retrofit dari {0}", "rencana pensiun dini": "Pensiun dini", "rencana perpanjangan": "Perpanjangan umur", "rencana pembelian": "Pembelian REC"}
CALC = "hasil:"                           # awalan id baris yang dihitung


def row_id(a) -> str:
    return json.dumps(list(a), ensure_ascii=False)


def to_addr(text) -> Addr:
    return Addr(*(json.loads(text) if isinstance(text, str) else text))


def solved(b: Book, scenario: str, a: Addr) -> bool:
    """Data ini keputusan solver di skenario itu, jadi tidak diisi pengguna."""
    return scenario != BASE and SPEC[a.kind, a.var].decision and not b.planned(scenario, a.kind, a.name)


def label(a: Addr) -> str:
    name = lambda x: T("Beli dari luar") if x == PURCHASE else x
    return cap(T(LABEL[a.var], name(a.item), name(a.sub)) if a.var in LABEL else T(a.var))


def plain(var: str) -> str:
    """Nama satu jenis isian tanpa rinciannya, sama dengan yang tampil di cabang objeknya."""
    return cap(T(LABEL[var] if var in LABEL and "{" not in LABEL[var] else var))


def title(a: Addr) -> str:
    """Letak data dalam kalimat, untuk pesan dan riwayat."""
    return T("{0}, {1}", a.name, low(label(a))) if a.name else label(a)


# ---- Baris yang ditampilkan -------------------------------------------------

def addresses(b: Book, view: View, kind: str, name: str) -> list:
    """Semua baris satu objek, termasuk yang belum diisi."""
    out = []
    co2e = view.scalar(Addr(PROJECT, "", "cakupan gas")) == "CO2e"
    kinds = LIMIT_TYPES[b.limit(name).type][2] if kind == LIMIT and b.limit(name).type in LIMIT_TYPES else SUPPLIER_TYPES[b.supplier(name).kind][2] if kind == SUPPLIER else None
    power = kind not in (FLOW, SUPPLIER) or b.energy(name if kind == FLOW else b.supplier(name).flow) is not None and _dim(b, name if kind == FLOW else b.supplier(name).flow) == "energi"
    for g in GROUPS[kind].values():
        for var in g:
            if kinds is not None and var not in kinds:
                continue
            if var in POWER and not power and all(Addr(kind, name, var) not in cells for cells in b.cells.values()):
                continue                                 # daya tersambung hanya berarti untuk aliran bersatuan energi
            if var in CO2E_ONLY and not co2e and all(Addr(kind, name, var) not in cells for cells in b.cells.values()):
                continue                                 # layar proyek CO2 tetap seperti sebelumnya
            spec, have = SPEC[kind, var], view.items(kind, name, var)
            if var in NEEDS and view.scalar(Addr(kind, name, "cara pergantian")) != NEEDS[var]:
                continue                                 # nilainya tetap tersimpan
            if var == "rencana retrofit" and solved(b, view.scenario, Addr(kind, name, var)):
                have = view.items(kind, name, "biaya retrofit")
            if not spec.item:
                out.append(Addr(kind, name, var))
            elif var == "hasil":
                out += [Addr(kind, name, var, k) for k in dict.fromkeys([b.tech(name).output, *have])]
            elif var == "pangsa":
                names = [t.name for t in b.techs if t.output == name]
                if view.book.find(view.scenario, (FLOW, name, "harga"))[0] is not None:
                    names.append(PURCHASE)
                names += [s.name for s in b.suppliers if s.flow == name and s.kind != "rec"]
                out += [Addr(kind, name, var, k) for k in dict.fromkeys([*(names if len(names) > 1 else []), *have])]
            elif var == "pangsa campuran":
                for m in dict.fromkeys([*view.items(kind, name, "pilihan campuran"), *have]):
                    opts = view.items(kind, name, "pilihan campuran", m)
                    out += [Addr(kind, name, var, m, k) for k in dict.fromkeys([*(opts if len(opts) > 1 else []), *view.items(kind, name, var, m)])]
            elif spec.sub:
                out += [Addr(kind, name, var, m, k) for m in have for k in view.items(kind, name, var, m)]
            elif var == "kapasitas awal":
                out += [Addr(kind, name, var, k) for k in sorted(have)]
            else:
                out += [Addr(kind, name, var, k) for k in have]
    return out


def _dim(b, flow) -> str:
    try:
        return units.dimension(b.flow(flow).unit)
    except units.UnitError:
        return ""


def shown_years(b: Book, step: int, points=()) -> list:
    ys = {y for y in range(b.first_year, b.end_year + 1) if step <= 1 or y % step == 0}
    return sorted(ys | {b.base_year, b.end_year} | {y for y in points if b.first_year <= y <= b.end_year})


ALL = "*"                                 # susunan Daftar: semua variabel cabang di satu halaman


def table(b: Book, k: str, scenario: str, tab: str = "", step: int = 5, look: dict | None = None, out=None, trl: int = 0) -> dict:
    """Isi satu cabang: satu objek dengan semua datanya, atau satu data untuk semua objek di cabang itu.

    `look`: pilihan pengguna, `lanjutan` (tampilkan semua) dan `variabel` ({"Teknologi/umur": tampil atau tidak}).
    Yang disembunyikan tetap dihitung di `vars`, supaya layar selalu bisa menyebut jumlahnya.
    `out`: Outcome dari hasil terakhir skenario ini. `trl`: hanya teknologi dengan TRL paling sedikit segini.
    """
    look, more = look or {}, {}
    what, a, name = split_key(k)
    if k in ("acuan", "uang"):
        return _list_table(b, k)
    view = View(b, scenario)
    one = what in ("objek", "proyek", "beli")            # satu objek dengan semua datanya
    if one:
        kind = {"proyek": PROJECT, "beli": FLOW}.get(what, a)
        addrs = addresses(b, view, kind, "" if what == "proyek" else name)
        if what == "beli":
            addrs, look = [x for x in addrs if x.var in BOUGHT], look | dict(lanjutan=True)
        every, vars_ = addrs, _vars(b, scenario, addrs, look)
        seen = {v["g"] for v in vars_ if v["on"]}
        have = [g for g in dict.fromkeys(GROUP_OF[x.kind, x.var] for x in addrs) if g in seen]
        tabs = ["Semua", *have] if len(have) > 1 else []
        tab = tab if tab != ALL else "Semua" if not tabs else ALL
        tab = tab if tab in (*tabs, ALL) else (tabs[0] if tabs else "")
        addrs = [x for x in addrs if tab in ("", "Semua", ALL) or GROUP_OF[x.kind, x.var] == tab]
        group = (lambda x: GROUP_OF[x.kind, x.var]) if tab in ("Semua", ALL) else lambda x: ""
        names = label
    else:
        kind = {"proses": TECH, "pasok": TECH, "modul": FLOW}.get(what) or KIND_OF[name if what == "bagian" else a]
        objs, level = inside(b, k), {}
        if kind == TECH:
            level = {n: view.scalar(Addr(TECH, n, "TRL")) for _, n in objs}
            if trl and any(level.values()):
                objs = [o for o in objs if (level[o[1]] or 0) >= trl]
        more = dict(trl=trl, trl_ada=any(level.values()), trl_buang=sum((x or 0) < trl for x in level.values()) if trl and any(level.values()) else 0)
        every = [x for o in objs for x in addresses(b, view, *o)]
        vars_ = _vars(b, scenario, every, look)
        have = {v["k"].partition("/")[2] for v in vars_ if v["on"]}
        tabs = [v.name for v in VARS if v.kind == kind and v.name in have]
        if kind == ASSUMPTION:
            tabs = []
        first = {FLOW: "permintaan" if name == "produk" or what == "modul" else "harga", TECH: "investasi", LIMIT: "maksimum"}.get(kind, "nilai")
        if tab == ALL and tabs:
            order = {v: i for i, v in enumerate(tabs)}
            addrs, group = sorted((x for x in every if x.var in order), key=lambda x: order[x.var]), lambda x: cap(T(x.var))
        else:
            tab = tab if tab in tabs else first if first in tabs or not tabs else tabs[0]
            addrs, group = [x for x in every if x.var == tab], lambda x: ""

        def names(x):
            own = x.sub or x.item
            return x.name if not x.item else T("{0}: {1}", x.name, T("Beli dari luar") if own == PURCHASE else own if ":" in LABEL[x.var] else label(x))
    pts = [y for x in addrs if (v := b.find(scenario, x)[0]) for y in v.points]
    years = shown_years(b, step, pts)
    up = None if scenario == BASE else View(b, b.scenario(scenario).parent)
    rows = [(_solved_row(b, scenario, x, years, out) if solved(b, scenario, x) else _row(b, view, up, x, years)) | dict(name=names(x), group=T(group(x)) if group(x) else "") for x in addrs]
    for x, r in zip(addrs, rows):
        if r["calc"] and one:
            r["name"] = T(MADE[x.var], x.item) if x.var in MADE else r["name"]
    for x, r in zip(addrs, rows):
        r["hid"], r["isi"] = not _shown(look, x, r["adv"]), b.find(scenario, x)[1] in b.cells
    for x, r in zip(addrs, rows):                        # setelah semua dibaca, supaya masalah silang ikut
        r["err"] = next((p.text for p in view.problems if p.level == "salah" and p.addr == x), "")
    if kind == LIMIT:                                    # besaran yang dibatasi, tepat di bawah batasnya
        rows = _beside(b, scenario, rows, addrs, years, out, one, tab)
    mine = {(kind, x.name) for x in every}
    for r in rows:
        r["peran"] = ROLES[r["role"]]
    hidden = len({x for n in view.chain for x in b.cells.get(n, ()) if x[:2] in mine and solved(b, scenario, x)}) if scenario != BASE else 0
    cols = [dict(k="cara", label=T("Cara mengisi"), type="pick"), dict(k="nilai", label=T("Nilai"), type="any"), dict(k="satuan", label=T("Satuan"), type="text"),
            *(dict(k=str(y), label=str(y), type="num", past=scenario != BASE and y < b.start_year) for y in years if any(SPEC[x.kind, x.var].form == "deret" for x in addrs)),
            dict(k="sumber", label=T("Sumber"), type="text"), dict(k="ket", label=T("Keterangan"), type="text")]
    filled = lambda t: any(v["isi"] and (t in ("Semua", v["g"]) if one else v["k"].endswith("/" + t)) for v in vars_)
    place = lambda t: "" if one else GROUP_OF.get((kind, t), "")
    tabs = [dict(k=t, n=plain(t), g=T(place(t)) if place(t) else "", isi=t != "Semua" and filled(t)) for t in (tabs if tab != ALL else [])]
    tabs.sort(key=lambda t: list(GROUPS[kind]).index(t["g"]) if t["g"] else -1)
    return dict(kind="data", tabs=tabs, tab=tab, cols=cols, rows=rows, vars=vars_, simpan=hidden, ada_hasil=out is not None, **more,
                parent="" if scenario == BASE else b.scenario(scenario).parent)


def _solved_row(b, s, a, years, out, x=None) -> dict:
    """Baris hasil: tidak bisa diisi, angkanya dari perhitungan terakhir."""
    got, flag, unit = out and out.series(a, x), "xh", hint(b, a)
    try:
        k = float(b.factor(a, Value("tetap", 1.0, unit=unit)))
    except (units.UnitError, KeyError, AttributeError):
        k = 1.0
    c = dict(cara=["", "x"], nilai=["", "x"], satuan=[Unit(unit), "xh"], sumber=["", "x"], ket=["", "x"])
    for y in years:
        v = got.get(y) if got else None
        c[str(y)] = ["" if v is None else float(f"{0.0 if abs(v / k) < 1e-9 else v / k:.6g}"), flag]
    return dict(id=CALC + row_id(a), c=c, own=False, origin="", help=T("Angka hasil perhitungan terakhir."), ways=[], choices=[], form="deret", adv=False, base=False, empty=got is None,
                item=False, calc=True, role="hitung")


def _beside(b, scenario, rows, addrs, years, out, alone, tab) -> list:
    """Menyisipkan baris hasil di bawah minimum dan maksimum setiap batas."""
    made = []
    for i, (x, r) in enumerate(zip(addrs, rows)):
        made.append(r)
        last = i + 1 == len(rows) or addrs[i + 1].name != x.name or (not alone and addrs[i + 1].var != x.var)
        if alone and x.var == "minimum" and any(y.var == "maksimum" for y in addrs):
            last = False
        elif alone:
            last = x.var == "maksimum"
        if last and x.var in ("minimum", "maksimum") and scenario != BASE and (limit := b.limit(x.name)):
            q = _solved_row(b, scenario, x, years, out, limit)
            word = T("Hasil perhitungan") if b.planned(scenario) else T("Hasil optimasi")
            made.append(q | dict(name=word if alone else T("{0}: {1}", x.name, low(word)), group=r["group"], hid=r["hid"], isi=False, err="", role="hasil" if b.planned(scenario) else "hitung"))
    return made


def _shown(look, a, adv) -> bool:
    own = look.get("variabel", {}).get(f"{a.kind}/{a.var}")
    return own if isinstance(own, bool) else bool(look.get("lanjutan")) or not adv


def _vars(b, scenario, addrs, look) -> list:
    """Setiap jenis variabel di cabang ini: kelompoknya, tampil atau tidak, dan sudah diisi pengguna atau belum."""
    out = {}
    for a in addrs:
        v, origin = b.find(scenario, a)
        x = out.setdefault(a.var, dict(k=f"{a.kind}/{a.var}", n=plain(a.var), g=T(GROUP_OF[a.kind, a.var]), on=False, isi=False))
        x["isi"] |= origin in b.cells
        x["on"] |= _shown(look, a, _advanced(b, a, scenario) and (v is None or origin == DEFAULT))
    order = list(GROUPS[addrs[0].kind]) if addrs else []
    return sorted(out.values(), key=lambda x: order.index(x["g"]))


def _clean(x):
    """Membuang sisa pembulatan biner dari konversi satuan."""
    return float(f"{x:.12g}") if isinstance(x, float) else x


def _scale(b, a, v):
    try:
        return float(b.factor(a, v)) if v.way not in ("kosong", "sisanya", "pilihan") else 1.0
    except (units.UnitError, KeyError, AttributeError, OverflowError):
        return None


def hint(b: Book, a: Addr) -> str:
    return b.hint(a)


def ways(a: Addr, scenario: str) -> list:
    spec = SPEC[a.kind, a.var]
    if spec.form == "pilihan":
        out = ["pilihan"]
    elif spec.form != "deret":
        out = ["tetap"]
    elif a.var in PLAN:
        out = ["per tahun", "tetap", "rumus"]
    else:
        out = ["tetap", "interpolasi", "pertumbuhan", "rumus", *(["sisanya"] if a.var in SHARE else [])]
    if spec.default is None and spec.form == "deret":
        out.append("kosong")
    return out + ([FOLLOW] if scenario != BASE else [])


def _advanced(b, a, s=BASE) -> bool:
    """Data yang jarang dipakai untuk jenis objek ini; disembunyikan selama belum diisi."""
    if a.var == "biaya operasi tetap" and (way := b.find(s, a._replace(var="cara pergantian"))[0]) and way.text == "dini":
        return False                                     # inilah yang ditimbang untuk pensiun dini
    if a.kind == SUPPLIER:
        return a.var in ("pajak energi", *POWER[1:]) or (a.var == "biaya beban" and b.supplier(a.name).kind != "beli")
    if a.kind == TECH and b.tech(a.name).supply and a.var in ("tingkat operasi", *ROOM):
        return False                                     # faktor kapasitas dan batas serapan adalah isian utama PLTS
    if a.kind == TECH and a.var in ROOM:
        return True
    if a.var in ADVANCED or a.kind != FLOW:
        return a.var in ADVANCED
    kind = b.flow(a.name).kind
    return a.var == "permintaan" and kind != "produk" or a.var in ("faktor emisi fosil", "nilai kalor", "faktor emisi Scope 2") and kind == "produk" \
        or a.var == "faktor emisi Scope 2" and kind == "antara"


def _row(b, view, up, a, years) -> dict:
    s, spec = view.scenario, SPEC[a.kind, a.var]
    v, origin = b.find(s, a)
    own = origin == s
    locked = spec.base_only and s != BASE
    mark = "x" if locked else "e" if own else "c" if origin == DEFAULT else "i"
    pv = up and b.find(up.scenario, a)[0]
    diff = "y" if up and not locked and v is not None and (pv is None or not _same(v, pv)) else ""
    c, empty = {}, v is None or (v.unit == "*" and not own)
    unit = "" if v is None else hint(b, a) if v.unit == "*" else v.unit
    head = mark + diff
    if v is None:
        c = dict(cara=["", mark], nilai=["", mark], satuan=[Unit(hint(b, a)), "x" if locked else "c"], sumber=["", mark], ket=["", mark])
    else:
        nilai = v.text if v.way in ("rumus", "pilihan") else v.number if v.way in ("tetap", "pertumbuhan") else ""
        if v.way == "rumus":
            nilai = Formula("=" + nilai.lstrip("="))
        c = dict(cara=[v.way, head], nilai=[nilai, head], satuan=[Unit(unit), head], sumber=[source(v.source), mark], ket=[v.note, mark])
    if spec.form == "deret":
        now = view.series(a) if v is not None else None
        before = up.series(a) if up else None
        k, start = _scale(b, a, v) if v is not None else None, 0 if s == BASE else b.start_year
        for y in years:
            past = y < start
            x = now.get(y) if now else None
            flag = "x" if past or locked else ("e" if own else "i") if v and y in v.points else "c"
            if up and not past and not _near(x, before.get(y) if before else None):
                flag += "y"
            if isinstance(x, (int, float)):
                x = v.points[y] if v and y in v.points and not past else _clean(x / k) if k else None
            c[str(y)] = ["" if x is None else T(x) if isinstance(x, str) else x, flag]
    return dict(id=row_id(a), c=c, own=own, origin="" if own else origin, help=spec.help, ways=ways(a, s), choices=list(spec.choices),
                form=spec.form, adv=_advanced(b, a, s) and (v is None or origin == DEFAULT), base=spec.base_only, empty=empty,
                calc=False, role="isi" if a.kind != LIMIT else "periksa" if s != BASE and b.mode(s) == ACCOUNT else "batas", item=bool(spec.item) and a.var not in SHARE and not (a.var == "hasil" and b.tech(a.name).output == a.item))


def _near(x, y):
    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
        return abs(x - y) <= 1e-12 * max(1.0, abs(x), abs(y))
    return x == y


# ---- Mengisi ----------------------------------------------------------------

def number(text, decimal=",") -> float:
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return float(text)
    t = str(text).strip().removesuffix("%").strip()
    if decimal == "." and "," in t and not re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?", t):
        raise SeriesError(T("'{0}' bukan angka. Tanda desimal yang dipilih adalah titik.", text))
    try:
        return parse_number(t.replace(",", "") if decimal == "." else t, "." if decimal == "." else ",")
    except SeriesError as e:
        raise SeriesError(T("'{0}' bukan angka. Pengaturan Anda memakai titik sebagai tanda desimal.", t) if "Berkas ini" in str(e) else str(e)) from None


def _model(b, view, a, y):
    s = view.series(a)
    return None if s is None else s.get(y)


def put(b: Book, scenario: str, a: Addr, col: str, raw, decimal=",", years=()) -> None:
    """Menulis satu sel. `raw`: teks yang diketik, angka, atau None untuk mengosongkan."""
    raw = raw.strip() if isinstance(raw, str) else raw
    raw = None if raw == "" else raw
    spec, cells = SPEC[a.kind, a.var], b.cells[scenario]
    own, (v, origin) = cells.get(a), b.find(scenario, a)
    if spec.base_only and scenario != BASE:
        raise EditError(T("{0}: data ini berlaku untuk semua skenario, jadi diisi di Data dasar.", title(a)))
    first = b.base_year if scenario == BASE else b.start_year
    if own is not None:
        new = deepcopy(own)
    elif v is not None:                                  # mengubah nilai turunan: isinya disalin, sumbernya tidak ikut
        new = Value(v.way, v.number, dict(v.points), v.text, v.unit)
        if scenario != BASE and a.var not in PLAN:
            new.points = {y: x for y, x in v.points.items() if y >= b.start_year} or dict(v.points)
    else:
        new = Value("tetap")
    if new.unit in ("", "*") and not (own is not None and col == "satuan"):
        new.unit = hint(b, a)

    def current(y):
        """Nilai yang sekarang berlaku di tahun `y`, dalam satuan baris ini."""
        x = _model(b, View(b, scenario), a, y) if v is not None and spec.form == "deret" else None
        k = _scale(b, a, v) if v is not None else None
        return _clean(x / k) if isinstance(x, (int, float)) and k else None

    if col in ("sumber", "ket"):
        if own is None:
            raise EditError(T("{0}: isi dulu nilainya di sini.", title(a)) if v is None or origin not in b.cells else
                            T("{0}: nilai ini berasal dari '{1}'. Ubah sumber dan keterangannya di sana.", title(a), origin))
        setattr(new, "source" if col == "sumber" else "note", str(raw or ""))
    elif col == "satuan":
        if v is None or (own is None and v.unit == "*"):
            raise EditError(T("{0}: isi dulu nilainya, lalu satuannya.", title(a)))
        new.unit = str(raw or "")
        if a.kind != ASSUMPTION and new.way not in ("kosong", "sisanya", "pilihan"):
            try:
                units.heat_value(new.number or 1, new.unit) if a.var == "nilai kalor" else b.factor(a, new)
            except units.UnitError as e:
                raise EditError(T("{0}: {1}", title(a), str(e))) from None
    elif col == "cara":
        if raw is None:
            cells.pop(a, None)
            return
        raw = canon(raw, (*ways(a, scenario), FOLLOW))
        if raw == FOLLOW:
            cells.pop(a, None)
            return
        if raw not in ways(a, scenario):
            raise EditError(T("{0}: pilih salah satu: {1}.", title(a), listed(ways(a, scenario))))
        if raw == new.way and (own is not None or v is not None):
            if own is None:
                cells[a] = new
            return
        now = current(first)
        new.way, points = raw, new.points
        new.number, new.points, new.text = None, {}, ""
        if raw == "tetap":
            new.number = now if now is not None else 0.0
        elif raw == "interpolasi":
            new.points = points or {first: now if now is not None else 0.0}
        elif raw == "pertumbuhan":
            new.number = 0.0
            new.points = {y: x for y, x in points.items() if y <= first} or ({first: now or 0.0} if scenario == BASE or now is None else {})
        elif raw == "per tahun":
            new.points = points or {first: now or 0.0}
        elif raw == "rumus":
            new.text = repr(now if now is not None else 0.0)
    elif col == "nilai":
        if raw is None and own is not None and own.way in ("interpolasi", "per tahun", "sisanya", "kosong"):
            return                                       # kolom ini memang kosong pada cara tersebut
        if raw is None:
            cells.pop(a, None)
            return
        _value(b, a, spec, new, raw, decimal, scenario)
    else:
        year = int(col)
        if spec.form != "deret":
            raise EditError(T("{0}: hanya menerima satu angka untuk semua tahun. Isi kolom Nilai.", title(a)))
        if scenario != BASE and year < b.start_year:
            raise EditError(T("{0}: tahun {1} adalah data historis, jadi diisi di Data dasar.", title(a), year))
        if raw is None:
            if own is None or year not in new.points:
                return
            del new.points[year]
            if not new.points and new.way != "pertumbuhan":
                cells.pop(a, None)
                return
        else:
            if isinstance(raw, str) and canon(raw, (REST, "kosong")) in (REST, "kosong"):
                raise EditError(T("{0}: tulis '{1}' di kolom Nilai.", title(a), T(canon(raw, (REST, "kosong")))))
            try:
                x = number(raw, decimal)
            except SeriesError as e:
                raise EditError(T("{0}, {1}: {2}", title(a), year, str(e))) from None
            if new.way not in ("interpolasi", "per tahun") and not (new.way == "pertumbuhan" and year in new.points):
                points = {}
                if a.var not in PLAN:
                    if new.way in ("rumus", "pertumbuhan"):          # angka di tahun lain tidak berubah
                        points = {y: z for y in years if y >= (b.first_year if scenario == BASE else b.start_year) and (z := current(y)) is not None}
                    elif new.way == "tetap" and new.number is not None and scenario == BASE:
                        points = {b.base_year: new.number}
                new.way = "per tahun" if a.var in PLAN else "interpolasi"
                new.number, new.text, new.points = None, "", points
            new.points[year] = x
            new.points = dict(sorted(new.points.items()))
    cells[a] = new


def is_formula(b, a, text) -> bool:
    """Apakah tulisan ini rumus: diawali =, memuat kurung siku, memakai fungsi, atau menyebut cabang."""
    if text.startswith("=") or "[" in text or re.match(rf"\s*-?\s*(?:{'|'.join(FUNCTIONS)})\s*\(", text, re.I):
        return True
    if not re.match(r"\s*[^\W\d]", text) or re.fullmatch(r"(?:tumbuh|growth)\s+[^(].*", text):
        return False
    first = re.match(r"\s*(\w+)", text)[1].lower()
    return first in {"tahun", "year", "baseyear", "endyear", *(n.lower() for n, f in FUNCTIONS.items() if f.bare)} or references.matcher(b, a)(text.lstrip(), 0) is not None


def _value(b, a, spec, new, raw, decimal, scenario):
    """Kolom Nilai: angka, rumus, laju pertumbuhan, pilihan, 'sisanya', atau 'kosong'."""
    def become(way, number_=None, text="", points=None):
        new.way, new.number, new.text, new.points = way, number_, text, points or {}

    text = canon(raw, (*spec.choices, REST, "kosong", "tidak berlaku")).lower() if isinstance(raw, str) else ""
    try:
        if spec.form == "pilihan":
            picked = next((c for c in spec.choices if c.lower() == text), None)
            if picked is None:
                raise EditError(T("{0}: pilih salah satu: {1}.", title(a), listed(spec.choices)))
            new.unit = ""
            become("pilihan", text=picked)
        elif text == REST:
            if a.var not in SHARE:
                raise EditError(T("{0}: 'sisanya' hanya berlaku untuk pangsa.", title(a)))
            become("sisanya")
        elif text in ("kosong", "tidak berlaku"):
            if spec.default is not None or spec.form != "deret":
                raise EditError(T("{0}: data ini harus punya nilai. Hapus isinya bila ingin memakai nilai bawaan.", title(a)))
            become("kosong")
        elif is_formula(b, a, text):
            if spec.form != "deret":
                raise EditError(T("{0}: hanya menerima angka.", title(a)))
            done = references.settle(b, scenario, a, raw)
            references.not_percent(done, new.unit)
            links.fetch(b, done)
            if new.unit in ("", "*") and a.kind != ASSUMPTION:
                new.unit = hint(b, a)
            become("rumus", text=done)
        elif m := re.fullmatch(r"(?:tumbuh|growth)\s*(.+)", text):
            if spec.form != "deret" or a.var in PLAN:
                raise EditError(T("{0}: tidak bisa diisi dengan pertumbuhan.", title(a)))
            new.points = new.points if new.points else ({b.base_year: new.number} if new.number is not None and new.way == "tetap" else {})
            become("pertumbuhan", number(m[1], decimal), points=new.points)
        elif new.way == "pertumbuhan":
            new.number = number(raw, decimal)
        else:
            x = number(raw, decimal)
            if spec.form == "bulat" and x != int(x):
                raise EditError(T("{0}: harus bilangan bulat.", title(a)))
            if a.var == "nilai kalor" and not x > 0:
                raise EditError(T("{0}: harus lebih dari nol.", title(a)))
            become("tetap", x)
    except SeriesError as e:
        raise _refused(a, e) from None


def _refused(a, e) -> EditError:
    out = EditError(T("{0}: {1}", title(a), e.args[0]))
    out.at = getattr(e, "at", None)
    return out


def _runs(b, scenario, addrs) -> None:
    """Rumus baru yang berputar, atau yang fungsinya tidak bisa dipakai di tempat itu, ditolak sekarang juga (T6-4)."""
    addrs = [a for a in addrs if (v := b.cells[scenario].get(a)) is not None and v.way == "rumus"]
    if not addrs:
        return
    below = [s.name for s in b.scenarios if scenario in b.order(s.name)[1:]]
    for s in [scenario, *below]:                         # rumus yang benar di sini bisa berputar di skenario yang mewarisinya
        view = View(b, s)
        for a in addrs:
            if b.find(s, a)[1] == scenario:
                view.series(a)
                if isinstance(e := view.errors.get(a), CycleError if s != scenario else (CycleError, PlaceError)):
                    raise _refused(a, e)


def add_item(b: Book, k: str, scenario: str, var: str, item="", sub="", value=None, decimal=",", options=()) -> str:
    """Menambah baris rincian: pemakaian, hasil, campuran, kapasitas awal, atau retrofit."""
    what, kind, name = split_key(k)
    spec = SPEC.get((kind, var))
    if what != "objek" or spec is None or not spec.item:
        raise EditError(T("Baris tidak bisa ditambah di sini."))
    item, sub = str(item or "").strip(), str(sub or "").strip()
    if spec.item == "tahun":
        if not re.fullmatch(r"\d{4}", item) or int(item) > b.base_year:
            raise EditError(T("Isi tahun pasang, paling akhir {0}.", b.base_year))
    elif spec.item == "campuran":
        item = clean_name(item, (), T("Nama campuran"))
    s = BASE if spec.base_only or b.scenario(scenario) is None else scenario
    if var == "efisiensi":
        value = 100 if value in (None, "") else value
        if view_has := next((x for x in View(b, s).items(TECH, name, "pemakaian") if x == item), None):
            raise EditError(T("Pemakaian {0} sudah diisi. Hapus dulu baris itu bila ingin memakai efisiensi.", view_has))
    if s != BASE and not spec.decision:                  # rincian baru dikenal semua skenario
        s = BASE
    a = Addr(kind, name, var, item, sub)
    if var == "kebutuhan campuran" and options:
        for f in options:
            b.cells[BASE].setdefault(Addr(kind, name, "pilihan campuran", item, f), Value("tetap", 100.0, unit="%"))
    text = View(b, s).misplaced(a)
    if text:
        raise EditError(text)
    if a in b.cells[s]:
        raise EditError(T("'{0}' sudah ada.", label(a)))
    if var == "pilihan campuran":
        value = value if value not in (None, "") else 100
    put(b, s, a, "nilai", 0 if value in (None, "") else value, decimal)
    return row_id(a)


def drop_item(b: Book, a: Addr) -> None:
    """Menghapus satu baris rincian dari semua skenario, beserta data yang bergantung padanya."""
    spec = SPEC[a.kind, a.var]
    gone = {a}
    if not spec.item:
        raise EditError(T("Baris ini bagian tetap dari objeknya. Kosongkan nilainya bila tidak dipakai."))
    for cells in b.cells.values():
        for x in cells:
            if x[:2] != a[:2]:
                continue
            if a.var == "kebutuhan campuran" and x.var in ("pilihan campuran", "pangsa campuran") and x.item == a.item:
                gone.add(x)
            if a.var == "pilihan campuran" and x.var == "pangsa campuran" and x[3:] == a[3:]:
                gone.add(x)
            if a.var == "pemakaian" and x.var == "porsi bahan baku" and x.item == a.item:
                gone.add(x)
            if a.var == "biaya retrofit" and x.var in ("subsidi retrofit", "umur cicilan retrofit", "rencana retrofit") and x.item == a.item:
                gone.add(x)
    for s, cells in b.cells.items():
        b.cells[s] = {x: v for x, v in cells.items() if x not in gone}


# ---- Bahan bakar acuan dan mata uang ----------------------------------------

_FUEL = [("heat", T("Nilai kalor (GJ/t)"), 1), ("ef_fossil", T("CO2 fosil (kg/GJ)"), 1000), ("ef_bio", T("CO2 biogenik (kg/GJ)"), 1000),
         ("ef_ch4", T("CH4 (kg/TJ)"), 1), ("ef_n2o", T("N2O (kg/TJ)"), 1)]


def _list_table(b, k) -> dict:
    if k == "acuan":
        cols = [dict(k=f, label=t, type="num") for f, t, _ in _FUEL] + [dict(k="source", label=T("Sumber"), type="text"),
            dict(k="ghg_source", label=T("Sumber CH4 dan N2O"), type="text"), dict(k="note", label=T("Keterangan"), type="text")]
        rows = [(f.name, {c: _clean(x * m) if (x := getattr(f, c)) is not None else "" for c, _, m in _FUEL} | dict(source=source(f.source), ghg_source=source(f.ghg_source), note=f.note)) for f in b.fuels]
    else:
        cols = [dict(k="rate", label=T("Nilai 1 satuan dalam {0}", b.currencies[0].code), type="num"), dict(k="source", label=T("Sumber"), type="text")]
        rows = [(c.code, dict(rate=c.rate, source=source(c.source))) for c in b.currencies]
    return dict(kind="daftar", tabs=[], tab="", vars=[], cols=cols, parent="", rows=[
        dict(id=n, name=n, group="", c={c: [x, "e"] for c, x in d.items()}, help="", err="", adv=False, hid=False, isi=False, item=True, own=True, form="daftar") for n, d in rows])


def put_list(b: Book, k: str, name: str, col: str, raw, decimal=",") -> None:
    raw = raw.strip() if isinstance(raw, str) else raw
    x = next(x for x in (b.fuels if k == "acuan" else b.currencies) if (x.name if k == "acuan" else x.code) == name)
    if col == "cara":                                    # "Kembalikan ke induk": daftar ini berlaku untuk semua skenario
        raise EditError(T("Daftar ini tidak punya induk, jadi tidak ada yang bisa dikembalikan."))
    if col in ("source", "note", "ghg_source"):
        setattr(x, col, str(raw or ""))
        return
    try:
        v = None if raw in (None, "") else number(raw, decimal)
    except SeriesError as e:
        raise EditError(T("{0}: {1}", name, str(e))) from None
    if k == "uang":
        if v is None or not v > 0:
            raise EditError(T("Kurs {0} harus lebih dari nol.", name))
        x.rate = v
        return
    if v is not None and (v < 0 or (col == "heat" and v == 0)):
        raise EditError(T("{0}: nilainya harus lebih dari nol.", name))
    scale = {f: m for f, _, m in _FUEL}[col]
    setattr(x, col, None if v is None else _clean(v / scale))


def edit(b: Book, k: str, scenario: str, changes: list, decimal=",", step=5) -> int:
    """Menulis banyak sel sekaligus (ketik, tempel, isi ke kanan). Satu sel salah membatalkan semuanya."""
    years = shown_years(b, step)
    for c in changes:
        if str(c["id"]).startswith(CALC):
            raise EditError(T("Baris ini dihitung optimasi, jadi tidak bisa diisi. Untuk membatasinya, tambahkan Batas."))
        if k in ("acuan", "uang"):
            put_list(b, k, c["id"], c["col"], c["v"], decimal)
        else:
            put(b, scenario, to_addr(c["id"]), c["col"], c["v"], decimal, years)
    if k not in ("acuan", "uang"):
        _runs(b, scenario, dict.fromkeys(to_addr(c["id"]) for c in changes))
    return len(changes)


# ---- Cari dan ganti ---------------------------------------------------------

_TEXT = {"text": "nilai", "unit": "satuan", "source": "sumber", "note": "keterangan"}


def search(b: Book, find: str, scenarios, only=None, decimal=",") -> list:
    """[(skenario, alamat, kolom, isi)]. Angka harus sama persis; teks cukup mengandung kata yang dicari."""
    find = str(find).strip()
    if not find:
        raise EditError(T("Isi dulu apa yang dicari."))
    try:
        n = number(find, decimal)
    except SeriesError:
        n = None
    out = []
    for s in scenarios:
        for a, v in b.cells.get(s, {}).items():
            if only is not None and a not in only:
                continue
            if n is not None:
                out += [(s, a, "nilai", v.number)] if v.number is not None and _near(v.number, n) else []
                out += [(s, a, str(y), x) for y, x in v.points.items() if _near(x, n)]
            else:
                out += [(s, a, f, getattr(v, f)) for f in _TEXT if find.casefold() in getattr(v, f).casefold()]
    return out


def replace(b: Book, find: str, new: str, scenarios, only=None, decimal=",") -> int:
    hits = search(b, find, scenarios, only, decimal)
    for s, a, f, old in hits:
        v = b.cells[s][a]
        try:
            if f == "nilai":
                v.number = number(new, decimal)
            elif f.isdigit():
                v.points[int(f)] = number(new, decimal)
            else:
                text = re.sub(re.escape(str(find).strip()), lambda _: new, old, flags=re.I)
                if f == "unit":
                    put(b, s, a, "satuan", text)
                    continue
                if f == "text" and v.way == "rumus":
                    text = references.settle(b, s, a, text)
                setattr(v, f, text)
        except SeriesError as e:
            raise EditError(T("{0}: {1}", title(a), str(e))) from None
    return len(hits)


def chart(b: Book, scenario: str, ids: list, out=None) -> list:
    """Deret semua tahun untuk grafik data: baris yang dipilih, dan induknya bila hanya satu baris."""
    made, out, view = out, [], View(b, scenario)
    lives = {TECH: b.tech, FLOW: b.flow, LIMIT: b.limit}
    ids = [i for i in ids if (a := to_addr(i.removeprefix(CALC))) and (a.kind not in lives or lives[a.kind](a.name))]      # layar bisa masih menyebut objek yang baru dihapus
    calc, named = [to_addr(i[len(CALC):]) for i in ids if i.startswith(CALC)], lambda s: T("Data dasar") if s == BASE else s
    addrs = [a for a in (to_addr(i) for i in ids if not i.startswith(CALC)) if SPEC[a.kind, a.var].form == "deret"][:8]
    years = list(range(b.first_year, b.end_year + 1))

    def line(v, a, name, unit):
        s, k = v.series(a), _scale(b, a, unit) if unit is not None else None
        if s is None or not k:
            return None
        ys = [_clean(s[y] / k) if isinstance(s.get(y), (int, float)) else None for y in years]
        return dict(n=name, y=ys) if any(y is not None for y in ys) else None

    for a in addrs:
        v = b.find(scenario, a)[0]
        got = line(view, a, title(a) if len(addrs) > 1 else named(scenario), v)
        if got:
            out.append(got | dict(unit=hint(b, a) if v.unit == "*" else v.unit))
    for a in calc[:8]:                                   # baris hasil: dari perhitungan terakhir, dalam satuan yang tampil
        got = made and made.series(a, b.limit(a.name) if a.kind == LIMIT else None)
        if got and any(v is not None for v in got.values()):
            k, name = float(b.factor(a, Value("tetap", 1.0, unit=hint(b, a)))), T("{0}, {1}", a.name, low(T(MADE[a.var], a.item))) if a.var in MADE else T("{0}: {1}", a.name, low(T("Hasil optimasi"))) if a.kind == LIMIT else title(a)
            out.append(dict(n=name, y=[None if got.get(y) is None else _clean(got[y] / k) for y in years], unit=hint(b, a)))
    if len(addrs) == 1 and not calc and scenario != BASE and out:
        parent = b.scenario(scenario).parent
        up = line(View(b, parent), addrs[0], named(parent), b.find(scenario, addrs[0])[0])
        if up:
            out.append(up | dict(ref=True, unit=out[0]["unit"]))
    units_ = {o["unit"] for o in out}
    return dict(years=years, title=title(addrs[0]) if len(addrs) == 1 and not calc else out[0]["n"] if len(out) == 1 else "", unit=units_.pop() if len(units_) == 1 else "",
                mixed=len(units_) > 1,
                series=out if len(units_) <= 1 else [])
