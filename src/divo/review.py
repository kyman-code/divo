"""Excel hasil v0.2: ringkasan, semua nilai per tahun beserta asalnya, perbedaan skenario, gabungan, dan data hasil."""
from __future__ import annotations

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from . import plants, units
from .bahasa import J, T, Unit, revive, rowname, say
from .book import BASE, Book, View, layer
from .schema import SPEC, Addr
from . import TAGLINE
from .model import PURCHASE
from .sheet import BLACK, BOLD, BRAND, FONT, RED, _front, _save, describe, head, lang, put, sheet

COLORS = ["2A78D6", "1BAF7A", "EDA100", "008300", "4A3AA7", "E34948", "E87BA4", "EB6834"]
TITLE = Font(name=FONT, size=14, bold=True)
RIGHT, LEFT = Alignment(horizontal="right"), Alignment(horizontal="left")


def _fmt(x) -> str:
    """Bilangan bulat tanpa koma desimal di ujungnya, angka kecil tetap terbaca."""
    if 0 < abs(x) < 0.001:
        return "General"
    return "#,##0" if round(x, 4) == int(round(x, 4)) else "#,##0.####"


CODES = ("hasil", "pakai", "baru", "awal", "biaya", "neraca", "umur", "dini", "beli", "kontrak", "rec")      # kode di kolom arah dan asal


SUPPLY = ("scope2_pasar", "beban_daya", "rec")        # kolom modul Pasokan, tampil hanya bila modulnya dipakai


def _word(v):
    """Beli dari luar adalah kata milik Divo; nama lain milik pengguna."""
    return T(v) if v == PURCHASE else v


def _tidy(c):
    """Garis bantu tipis, dan tidak ada judul yang menimpa gambar."""
    c.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="DEDED8", w=6350))
    c.title.overlay = False
    for x in (c.legend, c.y_axis.title):
        if x is not None:
            x.overlay = False


def write_review(b: Book, runs: list, path, problems=(), lang="id") -> None:
    """`runs` = [(Result, Run)]."""
    wb = Workbook()
    wb.lang = lang
    _summary(wb.active, b, runs)
    if problems:
        _problems(sheet(wb, "Periksa"), problems)
    _violations(sheet(wb, "Pelanggaran batas"), runs)
    _values(b, sheet(wb, "Lihat data"), sheet(wb, "Nilai tahunan"))
    _diffs(sheet(wb, "Perbedaan"), b)
    _overlaps(sheet(wb, "Gabungan"), b)
    _sources(sheet(wb, "Tanpa sumber"), b)
    for title, table in (("Data emisi", "emisi_total"), ("Data biaya", "biaya"), ("Data neraca", "neraca"),
                         ("Data aktivitas", "aktivitas"), ("Data pembangunan", "pembangunan"), ("Data pensiun", "pensiun"), ("Data perpanjangan umur", "perpanjangan"), ("Data pembelian", "pembelian")):
        if table == "pembelian" and not b.supply_used():
            continue
        rows = [dict(skenario=r.scenario, **{k: v for k, v in x.items() if b.supply_used() or k not in SUPPLY}) for r, _ in runs for x in r.tables.get(table, ())]
        if rows:
            ws = sheet(wb, title)
            head(ws, [T(k.replace("_", " ")) for k in rows[0]], [26] + [16] * (len(rows[0]) - 1), "C2")
            for i, x in enumerate(rows, 2):
                for c, v in enumerate(x.values(), 1):
                    put(ws, i, c, _word(v) if v not in CODES else T(v), fmt="#,##0.00" if isinstance(v, float) else None)
            ws.auto_filter.ref = f"A1:{get_column_letter(len(rows[0]))}{len(rows) + 1}"
    _front(wb, 0)
    _save(wb, path)


def _chart(ws, spot, title, unit, first, last, cols, low=None):
    c = LineChart()
    c.title, c.height, c.width, c.roundedCorners = say(title, lang(ws)), 8.5, 17, False
    c.add_data(Reference(ws, min_col=1, max_col=cols, min_row=first, max_row=last), titles_from_data=True, from_rows=True)
    c.set_categories(Reference(ws, min_col=2, max_col=cols, min_row=first - 1))
    for i, s in enumerate(c.series):
        s.graphicalProperties.line.solidFill = COLORS[i % len(COLORS)]
        s.graphicalProperties.line.width = 22000
        s.smooth = False
    c.y_axis.title, c.y_axis.number_format = say(Unit(unit), lang(ws)), "#,##0"
    c.x_axis.delete = c.y_axis.delete = False
    c.x_axis.tickLblPos, c.x_axis.tickLblSkip = "low", 5
    c.legend.position = "b"
    _tidy(c)
    ws.add_chart(c, spot)


def _summary(ws, b, runs):
    ws.title = say(T("Ringkasan"), lang(ws))
    put(ws, 1, 1, b.name, TITLE)
    if b.note:
        put(ws, 2, 1, b.note, RED)
    put(ws, 3, 1, f"Divo | {TAGLINE}", BRAND)
    years = list(range(b.base_year, b.end_year + 1))
    r = 4
    for c, t in enumerate(("Skenario", "Mode", "Status", "Induk", "Gabungan dari", "Dihitung"), 1):
        put(ws, r, c if c < 4 else 3 * c - 6, T(t), BOLD)
    for res, run in runs:
        r += 1
        s = b.scenario(res.scenario)
        first = min((v["tahun"] for v in res.violations), default=None)
        status = T("layak") if first is None else T("melanggar batas sejak {0}", first)
        for c, x in ((1, res.scenario), (2, T(res.mode)), (3, status), (6, s.parent if s else None), (9, "; ".join(s.sources) if s else None), (12, run.time[:16].replace("T", " "))):
            put(ws, r, c, x or None, RED if x == status and first else BLACK)
    if runs:
        v = runs[0][1].versions
        put(ws, r + 1, 1, T("Divo {0}, solver HiGHS {1}. Data yang dipakai setiap perhitungan tersimpan di file .divo.", v["divo"], v["highs"]))
    r += 3
    marks = []
    for title, table, col, unit in ((T("Emisi bersih Scope 1"), "emisi_total", "scope1", b.emission_unit), (T("Emisi listrik Scope 2"), "emisi_total", "scope2", b.emission_unit),
                                    (T("Biaya sistem"), "biaya", "biaya_sistem", b.money), (T("Investasi"), "biaya", "investasi", b.money)):
        for c, x in enumerate([T("{0} ({1})", title, Unit(unit))] + years, 1):
            put(ws, r, c, x, BOLD)
        marks.append((title, unit, r + 1, r + len(runs)))
        for res, _ in runs:
            r += 1
            for c, x in enumerate([res.scenario] + list(res.series(table, col).values()), 1):
                put(ws, r, c, x, fmt="#,##0.0" if c > 1 else None)
        r += 2
    ws.column_dimensions["A"].width = 38
    for c in range(2, len(years) + 2):
        ws.column_dimensions[get_column_letter(c)].width = 11
    ws.freeze_panes = "B1"
    for i, (title, unit, a, z) in enumerate((marks[0], marks[2])):
        _chart(ws, f"{'BK'[i]}{r + 1}", title, unit, a, z, len(years) + 1)


def _problems(ws, problems):
    head(ws, ["Skenario", "Data", "Yang perlu diperiksa"], (26, 56, 100))
    for r, p in enumerate(problems, 2):
        for c, x in enumerate((p.scenario, str(p.addr) if p.addr else None, p.text), 1):
            put(ws, r, c, x, wrap=c > 1)


def _violations(ws, runs):
    head(ws, ["Skenario", "Tahun", "Batas", "Arah", "Besar", "Satuan", "Batas yang saling bertentangan"], (28, 9, 44, 22, 12, 18, 100))
    r = 1
    for res, _ in runs:
        clash = {c["tahun"]: J("; ", [rowname(x) for x in c["batas"]]) for c in res.conflicts}
        for v in res.violations:
            r += 1
            for c, x in enumerate((res.scenario, v["tahun"], rowname(v["batas"]), revive(v["arah"]), v["besar"], revive(v["satuan"]), clash.get(v["tahun"])), 1):
                put(ws, r, c, x, fmt="#,##0.0" if c == 5 else None)
    if r == 1:
        put(ws, 2, 1, T("Tidak ada batas yang dilanggar."))


def _unit(b, a, shown):
    """(satuan tampil, pengali)."""
    if not isinstance(shown, (int, float)) and not isinstance(shown, dict):
        return "", 1
    try:
        t = b.target(a)
    except (units.UnitError, AttributeError):
        return "", 1
    if t is None:
        return b.find(BASE, a)[0].unit if b.find(BASE, a)[0] else "", 1
    return (units.show(t), 1) if t else ("%", 100)


def _values(b, look, ws):
    """D-05 dan S-02: nilai setiap tahun dalam satuan model beserta asalnya, plus grafik yang bisa dipilih."""
    years = list(range(b.first_year, b.end_year + 1))
    head(ws, ["Pilihan", "Skenario", "Data", "Satuan", "Asal nilai", "Isian"] + years, [16, 24, 56, 18, 24, 34] + [10] * len(years), "G2")
    r = 1
    base = None
    each = [(p, b.for_plant(p) if p else b) for p in b.plants or [""]]          # banyak pabrik: setiap pabrik dengan datanya sendiri
    for s, plant, one in ((s, p, one) for p, one in each for s in [BASE] + [x.name for x in b.scenarios]):
        v = View(one, s)
        label = plants.title(layer(s, plant)) if plant else s
        addrs = {a: None for n in reversed(v.chain) for a in one.cells.get(n, {})}
        for f in b.flows:                                # nilai dari daftar bahan bakar ikut ditampilkan
            if f.fuel:
                addrs |= {Addr("Aliran", f.name, x): None for x in ("faktor emisi fosil", "faktor emisi biogenik")}
        for a in sorted(addrs, key=lambda a: (list(("Proyek", "Asumsi", "Aliran", "Pemasok", "Teknologi", "Batas")).index(a.kind) if (a.kind, a.var) in SPEC else 9)):
            if (a.kind, a.var) not in SPEC:
                continue
            shown = v.read(a)
            cell, origin = one.find(s, a)
            unit, k = _unit(one, a, shown)
            r += 1
            if base is None and isinstance(shown, dict) and a.var == "permintaan":
                base = r
            for c, x in enumerate((T("{0} | {1}", label, a), label, str(a), Unit(unit), T(origin) if origin == "Nilai bawaan" else origin, describe(cell) if cell else None), 1):
                put(ws, r, c, x or None)
            for i, y in enumerate(years, 7):
                x = shown[y] if isinstance(shown, dict) else shown
                if isinstance(x, (int, float)):
                    put(ws, r, i, x * k, fmt=_fmt(x * k))
                elif x is not None:
                    put(ws, r, i, T(x) if isinstance(x, str) else x)
    ws.auto_filter.ref = f"A1:{get_column_letter(6 + len(years))}{r}"
    put(look, 1, 1, T("Lihat satu data dari waktu ke waktu"), TITLE)
    put(look, 2, 1, T("Pilih data di sel B4. Angkanya diambil dari lembar Nilai tahunan."))
    put(look, 4, 1, T("Data"), BOLD)
    put(look, 4, 2, ws.cell(base or 2, 1).value, Font(name=FONT, size=10, color="0000FF"))
    ws.parent.defined_names["Divo_data"] = DefinedName("Divo_data", attr_text=f"'{ws.title}'!$A$2:$A${r}")
    v = DataValidation(type="list", formula1="Divo_data", allow_blank=False)
    look.add_data_validation(v)
    v.add("B4")
    find = f"MATCH($B$4,'{ws.title}'!$A:$A,0)"
    for i, (t, c) in enumerate((("Satuan", "D"), ("Asal nilai", "E"), ("Isian", "F")), 5):
        put(look, i, 1, T(t), BOLD)
        look.cell(i, 2, f"=INDEX('{ws.title}'!{c}:{c},{find})").font = BLACK
    put(look, 9, 1, T("Tahun"), BOLD)
    put(look, 9, 2, T("Nilai"), BOLD)
    for i, y in enumerate(years):
        look.cell(10 + i, 1, y).font = BLACK
        col = get_column_letter(7 + i)
        x = look.cell(10 + i, 2, f"=INDEX('{ws.title}'!{col}:{col},{find})")
        x.font, x.alignment = BLACK, LEFT
        look.cell(10 + i, 1).alignment = LEFT
    look.column_dimensions["A"].width, look.column_dimensions["B"].width = 14, 74
    c = LineChart()
    c.title, c.height, c.width, c.legend, c.roundedCorners = say(T("Nilai per tahun"), lang(ws)), 9.5, 19, None, False
    c.add_data(Reference(look, min_col=2, min_row=9, max_row=9 + len(years)), titles_from_data=True)
    c.set_categories(Reference(look, min_col=1, min_row=10, max_row=9 + len(years)))
    c.series[0].graphicalProperties.line.solidFill = COLORS[0]
    c.series[0].smooth = False
    c.x_axis.delete = c.y_axis.delete = False
    c.x_axis.tickLblPos, c.x_axis.tickLblSkip, c.y_axis.number_format = "low", 5, "General"
    _tidy(c)
    look.add_chart(c, "D4")


def _diffs(ws, b):
    """S-05: setiap skenario dibandingkan dengan induknya."""
    mid = b.start_year + (b.end_year - b.start_year) // 2
    marks = list(dict.fromkeys((b.start_year, mid - mid % 5 if mid - mid % 5 > b.start_year else mid, b.end_year)))
    head(ws, ["Skenario", "Dibanding induknya", "Data", "Satuan", "Asal nilai", "Sebab"] + [T("{0} {1}", T(w), y) for y in marks for w in ("Induk", "Skenario")],
         [28, 24, 58, 18, 24, 14] + [13] * (2 * len(marks)), "D2")
    for c in range(7, 7 + 2 * len(marks)):
        ws.cell(1, c).alignment = RIGHT
    r = 1
    for s in b.scenarios:
        for d in b.diff(s.parent, s.name):
            r += 1
            some = d["b"] if d["b"] is not None else d["a"]
            unit, k = _unit(b, d["addr"], some) if (d["addr"].kind, d["addr"].var) in SPEC else ("", 1)
            for c, x in enumerate((s.name, s.parent, str(d["addr"]), Unit(unit), T(d["asal_b"]) if d["asal_b"] == "Nilai bawaan" else d["asal_b"], T(d["sebab"])), 1):
                put(ws, r, c, x or None)
            for i, y in enumerate(marks):
                for j, side in enumerate("ab"):
                    x = d[side][y] if isinstance(d[side], dict) else d[side]
                    x = x * k if isinstance(x, (int, float)) else T("tidak berlaku") if x is None else T(x) if isinstance(x, str) else x
                    put(ws, r, 7 + 2 * i + j, x, fmt=None if isinstance(x, str) else _fmt(x)).alignment = RIGHT
    ws.auto_filter.ref = f"A1:{get_column_letter(6 + 2 * len(marks))}{max(r, 2)}"


def _overlaps(ws, b):
    """S-06: data yang diubah lebih dari satu skenario sumber."""
    head(ws, ["Skenario gabungan", "Data", "Diubah oleh", "Yang dipakai", "Isinya"], (30, 58, 44, 28, 60))
    r = 1
    for s in b.scenarios:
        if not s.sources:
            continue
        rows = b.overlaps(s.name)
        for x in rows:
            r += 1
            text = T("sama") if x["sama"] else T("berbeda: {0}", J(" / ", [T("{0} = {1}", n, describe(b.cells[n][x["addr"]])) for n in x["sumber"]]))
            for c, t in enumerate((s.name, str(x["addr"]), "; ".join(x["sumber"]), x["dipakai"], text), 1):
                put(ws, r, c, t, BLACK if x["sama"] or c != 5 else RED, wrap=c == 5)
        if not rows:
            r += 1
            put(ws, r, 1, s.name)
            put(ws, r, 2, T("Tidak ada data yang diubah lebih dari satu skenario."))
    if r == 1:
        put(ws, 2, 1, T("Belum ada skenario gabungan."))


def _sources(ws, b):
    """D-06."""
    head(ws, ["Skenario", "Data", "Isian"], (28, 60, 60))
    rows = b.without_source()
    for r, (s, a) in enumerate(rows, 2):
        for c, x in enumerate((plants.title(s), str(a), describe(b.cells[s][a])), 1):
            put(ws, r, c, x)
    if not rows:
        put(ws, 2, 1, T("Semua data sudah punya sumber."))

