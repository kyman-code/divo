"""Mengekstrak data masukan dan hasil (F-04), dan menulis tabel apa pun ke Excel atau CSV (R-07).

Kunci variabel: "masukan/Aliran/harga", "hasil/emisi", atau "sendiri/Intensitas emisi".
"""
from __future__ import annotations

import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from ..bahasa import J, T, Unit, cap, say
from .. import __version__
from ..book import BASE, View
from ..model import PURCHASE
from ..schema import KINDS, SPEC, STATS
from ..series import SeriesError
from ..sheet import BLACK, BOLD, FONT, _save, head, put
from . import results, table

HEAD = [T("Skenario"), T("Kelompok"), T("Variabel"), T("Objek"), T("Rincian"), T("Satuan")]
GENTLE = Font(name=FONT, size=10, color="5F5E5A")


def catalog(book, runs) -> list:
    """Yang bisa dipilih: [{group, items: [[kunci, nama]]}]. Hanya data yang benar-benar ada."""
    used = {(a.kind, a.var) for cells in book.cells.values() for a in cells}
    out = [dict(group=T("Data masukan: {0}", T(k)), items=[[f"masukan/{k}/{v}", cap(T(v))] for (kind, v) in SPEC if kind == k and (kind, v) in used])
           for k in KINDS]
    if runs:
        out.append(dict(group=T("Hasil"), items=[[f"hasil/{k}", v[0]] for k, v in results.measures(runs).items()]))
        out.append(dict(group=T("Variabel sendiri"), items=[[f"sendiri/{v.name}", v.name] for v in book.variables]))
    return [g for g in out if g["items"]]


def extract(book, runs, keys, scenarios, first=None, last=None, step=1, layout="mendatar", plant="") -> dict:
    """Satu tabel berisi semua yang dipilih. `layout`: tahun ke samping ("mendatar") atau satu baris per angka ("menurun").
    Pada banyak pabrik, `plant` yang dipilih (kosong: semua); data masukan ditulis per pabrik, hasil mengikuti `runs`."""
    first, last = first or book.first_year, last or book.end_year
    first, last = min(first, last), max(first, last)
    every = range(min(book.first_year, first), max(book.end_year, last) + 1)
    years = [y for y in every if first <= y <= last and (step <= 1 or y % step == 0 or y in (first, last))]
    rows, notes, sites = [], [], []                       # [(skenario, kelompok, variabel, objek, rincian, satuan, {tahun: nilai})]
    each = [(p, book.for_plant(p) if p else book) for p in ([plant] if plant else book.plants or [""])]
    whole = plant or T("Semua pabrik")
    by = {r.scenario: r for r in runs}
    known = [BASE, *(s.name for s in book.scenarios)]
    for s in [n for n in known if n in scenarios]:
        views_ = [(p, one, View(one, s)) for p, one in each]
        for key in keys:
            sites += [whole] * (len(rows) - len(sites))
            kind, _, name = key.partition("/")
            if kind == "masukan":
                for p, one, view in views_:
                    rows += _inputs(one, view, s, *name.split("/", 1))
                    sites += [p] * (len(rows) - len(sites))
            elif s == BASE and book.scenarios:
                continue                                 # Data dasar hanya berisi masukan
            elif s not in by:
                notes.append(T("{0} belum dihitung, jadi hasilnya tidak ikut.", s))
            elif kind == "hasil" and name in results.MEASURES:
                rows += _results(by[s], s, name)
            elif kind == "sendiri" and (v := next((v for v in book.variables if v.name == name), None)):
                got, bad = results.own_series(by[s], book.variables, name)
                notes += [T("{0}, {1}: {2}", s, name, bad)] if bad else []
                rows.append((s, T("Variabel sendiri"), name, "", "", v.unit, got))
    sites += [whole] * (len(rows) - len(sites))
    heads = HEAD
    rows = [(T(BASE) if r[0] == BASE else r[0], *r[1:]) for r in rows]
    if book.plants:
        heads = [HEAD[0], T("Pabrik"), *HEAD[1:]]
        rows = [(r[0], site, *r[1:]) for r, site in zip(rows, sites)]
    n = len(heads)                                        # sesudah kolom-kolom ini baru angka per tahun
    if layout == "menurun":
        cols = [*((h, "text") for h in heads), (T("Tahun"), "year"), T("Nilai")]
        body = [[*r[:n], y, r[n].get(y)] for r in rows for y in years if r[n].get(y) not in (None, "")]
    else:
        years = [y for y in years if any(r[n].get(y) not in (None, "") for r in rows)]
        cols = [*((h, "text") for h in heads), *map(str, years)]
        body = [[*r[:n], *(r[n].get(y) for y in years)] for r in rows]
    return dict(title=T("Ekstrak data"), notes=list(dict.fromkeys(notes)), tables=[dict(title=T("Data"), cols=[list(c) if isinstance(c, tuple) else [c, "num"] for c in cols], rows=body, bold=[])],
                rows=len(body))


def _inputs(book, view, s, kind, var):
    spec, out = SPEC.get((kind, var)), []
    if spec is None:
        return out
    order = {n: i for i, n in enumerate([*(f.name for f in book.flows), *(t.name for t in book.techs), *(x.name for x in book.suppliers), *(x.name for x in book.limits)])}
    found = dict.fromkeys(a for n in reversed(view.chain) for a in book.cells.get(n, {}) if (a.kind, a.var) == (kind, var))
    for a in sorted(found, key=lambda a: order.get(a.name, 999)):
        v = book.find(s, a)[0]
        k, unit = table._scale(book, a, v), table.hint(book, a) if v.unit == "*" else v.unit
        try:
            got = view.read(a)
        except SeriesError:
            got = None
        if not isinstance(got, dict):
            got = dict.fromkeys(range(book.first_year, book.end_year + 1) if var not in STATS else [book.base_year], got)
        back = lambda x: table._clean(x / k) if isinstance(x, (int, float)) and k else T(x) if isinstance(x, str) else x
        out.append((s, T("Masukan"), cap(T(var)), a.name, J(" / ", [T("Beli dari luar") if x == PURCHASE else x for x in (a.item, a.sub) if x]), Unit(unit), {y: back(x) for y, x in got.items()}))
    return out


def _results(run, s, measure):
    title, dims = results.MEASURES[measure]
    out, order, weight = {}, [], {}
    for x in results.long(run, measure):
        obj = x.get("teknologi") or x.get("pemasok") or x.get("aliran") or x.get("komponen") or ""
        rest = [x[d] for d in ("proses", "aliran", "komponen") if x.get(d) and x[d] != obj]
        key = (obj, J(" / ", rest), Unit(x["satuan"]))
        if key not in out:
            out[key] = {}
            order.append(key)
        out[key][x["tahun"]] = out[key].get(x["tahun"], 0.0) + x["nilai"]
        if "bobot" in x:
            weight[key, x["tahun"]] = weight.get((key, x["tahun"]), 0.0) + x["bobot"]
    for (key, y), w in weight.items():                   # rata-rata tertimbang, misalnya umur aset
        out[key][y] /= w
    return [(s, T("Hasil"), title, *key, out[key]) for key in order if any(out[key].values())]


# ---- Menulis ----------------------------------------------------------------

def info_rows(book, sub="", runs=(), plant="") -> list:
    """Keterangan di atas tabel: proyek, skenario, dan kapan dihitung (R-07)."""
    out = [(T("Proyek"), book.name)] + ([(T("Pabrik"), plant or T("Semua pabrik"))] if book.plants else []) + ([(T("Skenario"), sub)] if sub else [])
    if runs:
        out.append((T("Dihitung"), "; ".join(f"{r.scenario}: {r.time[:16].replace('T', ' ')}" for r in runs)))
    return out + ([(T("Keterangan"), book.note)] if book.note else []) + [(T("Dibuat dengan"), f"Divo {__version__}")]


def write(path, title, tables, info=(), notes=(), semicolon=True, chart=None, lang="id") -> None:
    path = Path(path)
    if path.suffix.lower() == ".csv":
        _csv(path, title, tables, info, notes, semicolon, lang)
    else:
        _xlsx(path, title, tables, info, notes, chart, lang)


def _csv(path, title, tables, info, notes, semicolon, lang):
    def show(x):
        if isinstance(x, float):
            x = repr(int(x)) if x.is_integer() and abs(x) < 1e15 else repr(x)
            return x.replace(".", ",") if semicolon else x
        return "" if x is None else x
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";" if semicolon else ",")
        for k, v in ([(say(T("Tabel"), lang), title), *info] if info else []):
            w.writerow([k, v])
        for n in notes:
            w.writerow([say(T("Catatan"), lang), n])
        for i, t in enumerate(tables):
            if info or i:
                w.writerow([])
            if len(tables) > 1:
                w.writerow([t["title"]])
            w.writerow([c[0] for c in t["cols"]])
            w.writerows([show(x) for x in r] for r in t["rows"])


def _sheet_name(title, taken, lang="id"):
    name = "".join(" " if c in "[]:*?/\\'" else c for c in title).strip()[:31].strip() or say(T("Tabel"), lang)
    n, out = 1, name
    while out.casefold() in taken:
        n += 1
        out = f"{name[:27].strip()} {n}"
    taken.add(out.casefold())
    return out


def _xlsx(path, title, tables, info, notes, chart, lang):
    wb, taken = Workbook(), set()
    for i, t in enumerate(tables):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = _sheet_name(t["title"], taken, lang)
        r = 1
        if info:
            put(ws, r, 1, t["title"], Font(name=FONT, size=13, bold=True))
            for k, v in info:
                r += 1
                put(ws, r, 1, k, GENTLE)
                put(ws, r, 2, v)
            for n in notes:
                r += 1
                put(ws, r, 1, say(T("Catatan"), lang), GENTLE)
                put(ws, r, 2, n)
            r += 2
        top = r
        if top == 1:
            head(ws, [c[0] for c in t["cols"]])
        else:
            for c, (label, _) in enumerate(t["cols"], 1):
                x = put(ws, top, c, label, BOLD)
                x.fill, x.border = _style()
                x.alignment = Alignment(wrap_text=True, vertical="center")
            ws.freeze_panes = ws.cell(top + 1, 2)
        for n, row in enumerate(t["rows"]):
            for c, x in enumerate(row, 1):
                if x is not None:
                    big = isinstance(x, float)
                    put(ws, top + 1 + n, c, x, BOLD if n in t["bold"] else BLACK, fmt=_format(x) if big else None, wrap=isinstance(x, str) and len(x) > 60)
        for c, (label, kind) in enumerate(t["cols"], 1):
            wide = max([len(str(r[c - 1])) for r in t["rows"][:300] if isinstance(r[c - 1], str)] + [min(len(label), 22 if kind == "num" else 40)], default=10)
            ws.column_dimensions[get_column_letter(c)].width = min(60, max(12, wide + 3))
        if t["rows"] and top == 1:
            ws.auto_filter.ref = f"A1:{get_column_letter(len(t['cols']))}{len(t['rows']) + 1}"
        if chart and i == 0 and t["rows"] and len(t["cols"]) > 2:
            _native_chart(ws, t, top, chart, title)
    _save(wb, path)


def _style():
    from ..sheet import HEAD, LINE
    return HEAD, LINE


def _format(x) -> str:
    return "General" if 0 < abs(x) < 0.001 else "#,##0" if abs(x) >= 1000 else "#,##0.0##"


def _native_chart(ws, t, top, kind, title):
    """Grafik Excel asli di bawah tabel, jadi masih bisa diubah pengguna."""
    from ..review import COLORS, _tidy
    line = kind in ("garis", "area")
    c = LineChart() if line else BarChart()
    if not line:
        c.type = "col"
        c.grouping, c.overlap = ("clustered", None) if kind == "kelompok" else ("stacked", 100)
    rows = len(t["rows"]) - (1 if t["bold"] else 0)
    c.add_data(Reference(ws, min_col=1, max_col=len(t["cols"]), min_row=top + 1, max_row=top + rows), titles_from_data=True, from_rows=True)
    c.set_categories(Reference(ws, min_col=2, max_col=len(t["cols"]), min_row=top))
    for i, s in enumerate(c.series):
        fill = COLORS[i % len(COLORS)]
        if line:
            s.graphicalProperties.line.solidFill, s.graphicalProperties.line.width, s.smooth = fill, 22000, False
        else:
            s.graphicalProperties.solidFill = fill
    c.title, c.height, c.width, c.roundedCorners = t["title"], 9, 20, False
    c.x_axis.delete = c.y_axis.delete = False
    c.x_axis.tickLblPos, c.y_axis.number_format, c.legend.position = "low", "#,##0", "b"
    _tidy(c)
    ws.add_chart(c, f"A{top + len(t['rows']) + 3}")
