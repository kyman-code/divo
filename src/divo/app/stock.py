"""Layar Stok: kapasitas menurut tahun pasang, umur, dan pergantiannya (T7-5 sampai T7-7)."""
from __future__ import annotations

from collections import defaultdict

from ..analysis import model, number
from ..bahasa import T, Unit, cap
from ..book import BASE, Book, View
from ..model import DataError, State
from ..physics import carry_over, coef, initial_stock, years_left
from ..schema import TECH, Addr
from . import table

GROUPS = 6                              # kelompok tahun pasang di grafik; lebih dari ini warnanya sulit dibedakan


def picks(b: Book) -> list:
    """[[kunci, nama]]: setiap teknologi, dan semua teknologi satu produk bila satuan kapasitasnya sama."""
    out = []
    for f in b.flows:
        mine = [t for t in b.techs if t.output == f.name]
        if len(mine) > 1 and len({t.capacity_unit for t in mine}) == 1:
            out.append(["aliran:" + f.name, T("Semua teknologi {0}", f.name)])
        out += [["teknologi:" + t.name, t.name] for t in mine]
    return out


def build(b: Book, scenario: str, run=None, pick="", year=None) -> dict:
    """`run`: hasil terakhir skenario ini; tanpa hasil, yang tampil hanya sisa aset yang sudah ada."""
    options = picks(b)
    if not options:
        return dict(empty=T("Belum ada teknologi. Tambahkan dulu di layar Data."))
    keys, view = [k for k, _ in options], View(b, scenario)
    if pick not in keys:                                 # yang pertama punya kapasitas awal
        old = {a.name for a in b.cells[BASE] if a.kind == TECH and a.var == "kapasitas awal"}
        pick = next((k for k in keys if k.startswith("aliran:") and any(t.name in old and t.output == k[7:] for t in b.techs)),
                    next((k for k in keys if k[10:] in old), keys[0]))
    kind, _, name = pick.partition(":")
    techs = [t for t in b.techs if (t.output if kind == "aliran" else t.name) == name]
    head = dict(options=options, pick=pick, cara=_ways(b, view, scenario, techs), horizon=b.horizon(scenario), mode="accounting" if scenario != BASE and b.planned(scenario, TECH, techs[0].name) else "optimasi")
    try:
        m = model(run) if run else None
        p = m.p if m else view.build()[0]
        if p is None:
            raise DataError([])
        if any(t.name not in p.tech for t in techs):     # teknologinya baru ditambahkan sesudah dihitung
            m, p = None, View(b, scenario).build()[0]
            if p is None:
                raise DataError([])
    except (DataError, KeyError):
        return head | dict(empty=T("Data teknologi ini belum lengkap. Perbaiki dulu yang ditandai Salah di panel Pesan."))
    names, info = {t.name for t in techs}, techs[0]
    unit = info.capacity_unit or b.flow(info.output).unit
    years = m.years if m else list(p.years)
    year = min(years, key=lambda y: abs(y - (year or years[0])))
    if m:
        rows = {y: {State(r["teknologi"], r["dibangun"], r["kinerja"], r.get("sampai", 0)): r for r in m.rows("aktivitas", y) if r["teknologi"] in names and r["kapasitas"] > 0} for y in years}
        stock = {y: {s: r["kapasitas"] for s, r in rows[y].items()} for y in years}
        need = {y: sum(r["aktivitas"] / coef(p, s, y).rate for s, r in rows[y].items() if r["aktivitas"] > 0) for y in years}
    else:
        stock, now = {}, {s: v for s, v in initial_stock(p).items() if s.tech in names}
        for y in years:
            now = now if y == years[0] else carry_over(p, now, y)
            stock[y] = now
        need = {}
    top = max((v for d in stock.values() for v in d.values()), default=0.0)
    stock = {y: {s: v for s, v in d.items() if v > 1e-9 * top} for y, d in stock.items()}
    old = lambda s: s.built in p.tech[s.tech].existing or s.built < years[0]
    gone = defaultdict(dict)                             # {sebab: {tahun: kapasitas yang tidak lagi berdiri}}
    for r in m.tables.get("pensiun", ()) if m else ():
        if r["teknologi"] in names:
            gone[r["cara"]][r["tahun"]] = gone[r["cara"]].get(r["tahun"], 0.0) + r["kapasitas"]
    for r in m.tables.get("pembangunan", ()) if m else ():
        if r["asal"] in names and r["teknologi"] not in names:
            gone["retrofit"][r["tahun"]] = gone["retrofit"].get(r["tahun"], 0.0) + r["kapasitas"]
    return head | dict(empty="", unit=Unit(unit), years=years, year=year, hasil=bool(m), bertahap=any(p.tech[n].retirement != "umur" for n in names),
                       chart=_chart(stock, need, years, old), angkatan=_vintages(b, m, p, stock[year], year, old, len(techs) > 1, unit), tahunan=_yearly(b, m, p, stock, need, gone, names, years, old, unit),
                       umur=_age(stock[year], year), total=table._clean(sum(stock[year].values())))


def _ways(b, view, scenario, techs) -> list:
    out, row = [], lambda t, var: table.row_id(Addr(TECH, t.name, var))
    for t in techs:
        a = Addr(TECH, t.name, "cara pergantian")
        v, origin = b.find(scenario, a)
        way = view.scalar(a)
        out.append(dict(tech=t.name, id=table.row_id(a), way=way, own=origin == scenario, branch="objek:Teknologi/" + t.name,
                        isi={"Biaya": row(t, "biaya operasi tetap"), "Pergantian aset": row(t, "biaya perpanjangan" if way == "perpanjang" else "biaya pembongkaran")},
                        rencana=way != "alami" and scenario != BASE and b.planned(scenario, TECH, t.name)))
    return out


def _age(stock, year):
    total = sum(stock.values())
    return table._clean(round(sum(v * (year - s.built) for s, v in stock.items()) / total, 1)) if total else None


def _chart(stock, need, years, old) -> dict:
    """Aset lama, lalu tambahan menurut tahun pasang. Tahun pasang digabung per beberapa tahun bila terlalu banyak."""
    fresh = sorted({s.built for d in stock.values() for s in d if not old(s)})
    span = next((n for n in (1, 5, 10, 20, 50, 100) if len({y // n for y in fresh}) <= GROUPS), 100)
    series = [dict(n=T("Aset lama"), y=[sum(v for s, v in stock[y].items() if old(s)) for y in years], c="tua")]
    for i, g in enumerate(dict.fromkeys(y // span for y in fresh)):
        a, z = max(g * span, years[0]), min(g * span + span - 1, years[-1])
        series.append(dict(n=T("Dipasang {0}", a if a == z else f"{a}–{z}"), y=[sum(v for s, v in stock[y].items() if not old(s) and a <= s.built <= z) for y in years], c=f"baru{i}"))
    return dict(series=series, need=[need[y] for y in years] if need else None)


def _vintages(b, m, p, stock, year, old, many, unit) -> dict:
    """Satu baris setiap tahun pasang yang masih berdiri di `year`, dengan nasibnya sesudah tahun itu bila sudah dihitung."""
    early, longer, group = defaultdict(list), defaultdict(list), defaultdict(float)
    for s, v in stock.items():
        group[s.tech, s.built] += v
    for r in m.tables.get("pensiun", ()) if m else ():
        if r["cara"] == "dini" and r["tahun"] > year:
            early[r["teknologi"], r["dibangun"], r["kinerja"]].append(r)
    for r in m.tables.get("perpanjangan", ()) if m else ():
        if r["tahun"] > year:
            longer[r["teknologi"], r["dibangun"]].append(r)
    whole = lambda rows, v: bool(rows) and sum(r["kapasitas"] for r in rows) >= v * (1 - 1e-6)
    body = []
    for s, v in sorted(stock.items(), key=lambda x: (x[0].built, x[0])):
        t = p.tech[s.tech]
        said = [T("umurnya diperpanjang sampai {0}", s.until)] if s.until else []
        if s.perf != s.built:
            said.append(T("hasil retrofit tahun {0}", s.perf))
        cut, more = early[s.tech, s.built, s.perf], [] if s.until else longer[s.tech, s.built]
        said += [T("{0} {1} dipensiunkan dini tahun {2}", number(r["kapasitas"]), Unit(unit), r["tahun"]) for r in cut[:3]]
        said += [T("{0} {1} diperpanjang tahun {2} sampai {3}", number(r["kapasitas"]), Unit(unit), r["tahun"], r["sampai"]) for r in more[:3]]
        end = s.until or s.built + t.life                # bergeser hanya bila seluruh kapasitasnya ikut; sebagian cukup disebut di Keterangan
        end = max(r["tahun"] for r in cut) if whole(cut, v) else max(r["sampai"] for r in more) if whole(more, group[s.tech, s.built]) else end
        slow = t.retirement != "umur" and not s.until
        note = said[0] if said else ""
        for x in said[1:]:
            note = T("{0}; {1}", note, x)
        body.append([*([s.tech] if many else []), s.built, T("Aset lama") if old(s) else T("Tambahan baru"), table._clean(v), year - s.built, years_left(t, s, year),
                     T("bertahap") if slow and not whole(cut, v) else end, cap(note) if note else ""])
    cols = [*([[T("Teknologi"), "text"]] if many else []), [T("Tahun pasang"), "year"], [T("Asal"), "text"], [T("Kapasitas ({0})", Unit(unit)), "num"], [T("Umur (tahun)"), "num"],
            [T("Sisa umur (tahun)"), "num"], [T("Tahun pensiun"), "year"], [T("Keterangan"), "text"]]
    return dict(title=T("Menurut tahun pasang, keadaan {0}", year), cols=cols, rows=body, bold=[])


def _yearly(b, m, p, stock, need, gone, names, years, old, unit) -> dict:
    lost, known = defaultdict(float), bool(m) and "pensiun" in m.tables          # hasil sebelum v1.1 tidak mencatat pensiunnya
    for r in m.tables.get("pensiun", ()) if m else ():
        if r["teknologi"] in names and r["cara"] == "dini":
            lost[r["tahun"]] += r["sisa_nilai"]
    cols, rows = [[T("Tahun"), "year"], [T("Kapasitas ({0})", Unit(unit)), "num"], [T("Aset lama"), "num"], [T("Tambahan baru"), "num"], [T("Dibutuhkan"), "num"], [T("Umurnya habis"), "num"],
                  [T("Dipensiunkan dini"), "num"], [T("Diretrofit ke teknologi lain"), "num"], [T("Umur rata-rata (tahun)"), "num"], [T("Sisa nilai aset pensiun dini ({0})", Unit(b.money)), "num"]], []
    for y in years:
        d = stock[y]
        a = sum(v for s, v in d.items() if old(s))
        rows.append([y, *map(table._clean, (sum(d.values()), a, sum(d.values()) - a)), table._clean(need[y]) if need else None,
                     *(table._clean(gone[k].get(y, 0.0)) if m and (known or k == "retrofit") else None for k in ("umur", "dini", "retrofit")), _age(d, y), table._clean(lost[y]) if known else None])
    return dict(title=T("Per tahun"), cols=cols, rows=rows, bold=[])
