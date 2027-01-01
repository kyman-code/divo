"""Hasil sebagai grafik dan tabel yang bisa diiris (R-01), dan perbandingan skenario (R-02).

Setiap ukuran diubah dulu menjadi baris seragam {tahun, komponen, aliran, proses, teknologi, nilai, satuan},
lalu disaring dan dijumlahkan menurut pilihan pengguna. Datanya diambil dari salinan yang tersimpan bersama
hasilnya, jadi hasil lama tetap terbaca benar walaupun proyeknya sudah berubah.
"""
from __future__ import annotations

from collections import Counter
from ..bahasa import J, Num, T, Unit, canon, revive, rowname, unit as unit_words
from .. import units
from ..analysis import model
from ..book import Book, LimitInfo
from ..gases import GROUP, co2e_unit
from ..model import PURCHASE
from ..series import SeriesError
from ..store import Run, plant_run
from ..variables import Reader

MEASURES = {
    "emisi": (T("Emisi CO2 Scope 1 bersih"), ("komponen", "proses", "teknologi")),
    "emisi_total": (T("Emisi CO2 Scope 1 dan 2"), ("komponen",)),
    "emisi_rinci": (T("Rincian emisi CO2"), ("komponen", "proses", "teknologi")),
    "energi": (T("Pemakaian energi"), ("aliran", "proses", "teknologi")),
    "bahan": (T("Pemakaian per aliran"), ("aliran", "proses", "teknologi")),
    "beli": (T("Pembelian dari luar"), ("aliran",)),
    "produksi": (T("Produksi"), ("teknologi", "proses", "aliran")),
    "kapasitas": (T("Kapasitas terpasang"), ("teknologi", "proses")),
    "bangun": (T("Kapasitas baru"), ("teknologi", "komponen")),
    "biaya": (T("Biaya sistem"), ("komponen",)),
    "bayar": (T("Yang dibayar perusahaan"), ("komponen",)),
    "investasi": (T("Investasi"), ("teknologi",)),
    "pensiun": (T("Kapasitas pensiun"), ("teknologi", "komponen")),
    "umur": (T("Umur rata-rata aset"), ("teknologi", "proses")),
    "sisa_nilai": (T("Sisa nilai aset yang dipensiunkan dini"), ("teknologi",)),
    "belanja": (T("Biaya energi dan bahan"), ("aliran",)),
    "pembelian": (T("Pembelian per pemasok"), ("pemasok", "aliran")),
    "biaya_pemasok": (T("Biaya per pemasok"), ("pemasok", "aliran", "komponen")),
    "daya": (T("Daya tersambung"), ("pemasok", "aliran")),
    "scope2": (T("Scope 2 menurut basis"), ("komponen",)),
    "emisi_gas": (T("Massa gas selain CO2"), ("komponen", "proses", "teknologi")),
}
GHG_TITLES = {"emisi": T("Emisi GRK Scope 1 bersih (CO2e)"), "emisi_total": T("Emisi GRK Scope 1 dan 2 (CO2e)"), "emisi_rinci": T("Rincian emisi GRK")}
SUPPLY = ("pembelian", "biaya_pemasok", "daya", "scope2")      # hanya ditawarkan setelah modul Pasokan dipakai (P-5)
APART = ("emisi_rinci", "scope2", "emisi_gas")       # komponennya berdiri sendiri, jadi tidak pernah dijumlahkan
DIMS = {"komponen": T("Komponen"), "aliran": T("Aliran"), "proses": T("Proses"), "teknologi": T("Teknologi"), "pemasok": T("Pemasok")}
SLICE = ("komponen", "aliran", "proses", "teknologi", "pemasok")
OWN = "var:"                            # awalan kunci untuk variabel buatan sendiri
SIZES = {"energi": ("TJ", "PJ", "GJ", "GWh", "MWh", "ktoe"), "massa": ("kt", "Mt", "t"), "daya": ("MW", "GW", "kW"), "volume": ("m3",)}
ENERGY = "TJ"
OTHER = T("Lainnya")
SLOTS = 8


def book_of(run: Run) -> Book:
    return model(run).book


def measures(runs: list) -> dict:
    """Ukuran yang ditawarkan untuk hasil-hasil ini."""
    used = any(book_of(r).supply_used() for r in runs)
    gas = any(r.result.get("tables", {}).get("emisi_gas") for r in runs)
    out = {k: v for k, v in MEASURES.items() if (used or k not in SUPPLY) and (gas or k != "emisi_gas")}
    if any(wide(r) for r in runs):
        out |= {k: (title, out[k][1]) for k, title in GHG_TITLES.items()}
    return out


def wide(run: Run) -> bool:
    """Hasil ini menghitung gas selain CO2, sehingga emisinya dinyatakan dalam CO2e."""
    rows = run.result.get("tables", {}).get("emisi_total")
    return bool(rows) and "scope1_co2e" in rows[0]


def seller(r) -> str:
    """Nama pemasok untuk grafik; "Beli" selalu disebut bersama alirannya."""
    return T("{0} dibeli", r["aliran"]) if r["pemasok"] == PURCHASE else r["pemasok"]


def unit_choices(b: Book, unit: str) -> dict:
    """{satuan: pengali} yang bisa dipilih untuk menampilkan angka bersatuan `unit` (U-05)."""
    try:
        (p,), k = units.parse(unit, b.rates())
    except (units.UnitError, ValueError):
        return {}
    if p.power != 1 or k != 1:
        return {}
    tail = (" CO2e" if unit.endswith("CO2e") else " CO2") if p.label == "co2" else ""
    names = [f"{s}{c.code}" for c in b.currencies for s in (("", "thousand ", "million ", "billion ") if unit_words(unit, "id") != unit else ("", "ribu ", "juta ", "miliar "))] if p.dim == "uang" else [x + tail for x in SIZES.get(p.dim, ())]
    return {n: float(p.factor / units.parse(n, b.rates())[0][0].factor) for n in dict.fromkeys([unit, *names])}


def long(run: Run, measure: str) -> list:
    """Baris seragam satu ukuran."""
    b, t = book_of(run), run.result["tables"]
    unit = {f.name: f.unit for f in b.flows}
    kind = {f.name: f.kind for f in b.flows}
    tech = {x.name: x for x in b.techs}
    out = []

    def add(r, value, unit_, **dims):
        out.append(dict(tahun=r["tahun"], nilai=value, satuan=unit_, **dims))

    ghg = wide(run)
    emission = co2e_unit(b.emission_unit) if ghg else b.emission_unit

    def gas_rows(label):
        for r in t.get("emisi_gas", ()):
            add(r, r["co2e"], emission, komponen=label(r["gas"]), proses=r["proses"], teknologi=r["teknologi"])

    if measure == "emisi_rinci":                         # R-04: setiap jenis berdiri sendiri, jadi tidak dijumlahkan
        for r in t["emisi"]:
            for name, col in ((T("Scope 1 bersih"), "bersih"), (T("CO2 proses##hasil"), "co2_proses"), (T("CO2 pembakaran fosil"), "co2_energi"), (T("CO2 biogenik"), "co2_biogenik"),
                              (T("CO2 tertangkap"), "ditangkap")):
                add(r, r[col], emission, komponen=name, proses=r["proses"], teknologi=r["teknologi"])
            if ghg:
                add(r, r["co2e"], emission, komponen=T("Scope 1 bersih CO2e"), proses=r["proses"], teknologi=r["teknologi"])
        gas_rows(lambda g: T("{0} (CO2e)", GROUP[g]))
        for r in t["emisi_total"]:
            add(r, r["scope2"], emission, komponen=T("Scope 2 (listrik dibeli)"))
            if b.supply_used():
                add(r, r.get("scope2_pasar", r["scope2"]), emission, komponen=T("Scope 2 berbasis pasar"))
    elif measure == "scope2":
        for r in t["emisi_total"]:
            add(r, r["scope2"], b.emission_unit, komponen=T("Scope 2 berbasis lokasi"))
            add(r, r.get("scope2_pasar", r["scope2"]), b.emission_unit, komponen=T("Scope 2 berbasis pasar"))
    elif measure in ("pembelian", "biaya_pemasok", "daya"):
        for y in model(run).years:
            for r in model(run).purchases(y):
                d = dict(pemasok=seller(r), aliran=r["aliran"])
                if measure == "pembelian" and r["jenis"] != "rec":
                    add(r, r["jumlah"], unit[r["aliran"]], **d)
                elif measure == "daya" and (r["daya"] or r["biaya_beban"]):
                    add(r, r["daya"], "MW", **d)
                elif measure == "biaya_pemasok":
                    add(r, r["belanja"], b.money, komponen=T("REC##hasil") if r["jenis"] == "rec" else T("Pembelian"), **d)
                    if r["biaya_beban"]:
                        add(r, r["biaya_beban"], b.money, komponen=T("Biaya beban"), **d)
    elif measure == "emisi":
        for r in t["emisi"]:
            d = dict(proses=r["proses"], teknologi=r["teknologi"])
            add(r, r["co2_proses"], emission, komponen=T("CO2 proses##hasil"), **d)
            add(r, r["co2_energi"], emission, komponen=T("CO2 pembakaran"), **d)
            add(r, -r["ditangkap"], emission, komponen=T("CO2 ditangkap"), **d)
        gas_rows(lambda g: GROUP[g])
    elif measure == "emisi_total":
        for r in t["emisi_total"]:
            add(r, r["scope1"], emission, komponen=T("Scope 1 bersih"))
            if ghg:
                add(r, r["scope1_co2e"] - r["scope1"], emission, komponen=T("Gas selain CO2 (Scope 1)"))
            add(r, r["scope2"], emission, komponen=T("Scope 2 (listrik dibeli)"))
    elif measure == "emisi_gas":
        for r in t.get("emisi_gas", ()):
            add(r, r["massa_t"], "t", komponen=r["gas"], proses=r["proses"], teknologi=r["teknologi"])
    elif measure in ("energi", "bahan", "produksi"):
        way = "hasil" if measure == "produksi" else "pakai"
        heat = {f.name: _to_energy(b, f.name, f.unit) for f in b.flows if f.kind == "energi"} if measure == "energi" else {}
        for r in t["aliran_teknologi"]:
            if r["arah"] != way or (measure == "energi" and kind.get(r["aliran"]) != "energi"):
                continue
            u, k = unit.get(r["aliran"], ""), 1.0
            if measure == "energi":
                k = heat[r["aliran"]]
                if k is None:
                    continue
                u = ENERGY
            add(r, r["jumlah"] * k, u, aliran=r["aliran"], proses=r["proses"], teknologi=r["teknologi"])
    elif measure == "beli":
        for r in t["neraca"]:
            if r["beli"] or _bought(run, r["aliran"]):
                add(r, r["beli"], r["satuan"], aliran=r["aliran"])
    elif measure == "kapasitas":
        for r in t["aktivitas"]:
            x = tech[r["teknologi"]]
            add(r, r["kapasitas"], x.capacity_unit or unit[x.output], aliran=x.output, proses=r["proses"], teknologi=r["teknologi"])
    elif measure in ("bangun", "investasi"):
        for r in t["pembangunan"]:
            x = tech[r["teknologi"]]
            how = T("Baru") if r["asal"] == "baru" else T("Retrofit")
            if measure == "investasi":
                add(r, r["investasi"], b.money, proses=x.process, teknologi=r["teknologi"])
            else:
                add(r, r["kapasitas"], x.capacity_unit or unit[x.output], aliran=x.output, proses=x.process, teknologi=r["teknologi"], komponen=how)
        for r in t.get("perpanjangan", ()):
            x = tech[r["teknologi"]]
            if measure == "investasi":
                add(r, r["investasi"], b.money, proses=x.process, teknologi=r["teknologi"])
    elif measure == "pensiun":
        for r in t["aktivitas"]:                         # tahun tanpa pensiun tetap terlihat sebagai nol
            x = tech[r["teknologi"]]
            add(r, 0.0, x.capacity_unit or unit[x.output], aliran=x.output, proses=r["proses"], teknologi=r["teknologi"], komponen=T("Umurnya habis"))
        for r in t.get("pensiun", ()):
            x = tech[r["teknologi"]]
            add(r, r["kapasitas"], x.capacity_unit or unit[x.output], aliran=x.output, proses=x.process, teknologi=r["teknologi"],
                komponen=T("Dipensiunkan dini") if r["cara"] == "dini" else T("Umurnya habis"))
    elif measure == "sisa_nilai":
        for r in t["aktivitas"]:                         # tahun dan teknologi tanpa pensiun dini tetap terlihat sebagai nol
            add(r, 0.0, b.money, proses=r["proses"], teknologi=r["teknologi"])
        for r in t.get("pensiun", ()):
            if r["cara"] == "dini":
                add(r, r["sisa_nilai"], b.money, proses=tech[r["teknologi"]].process, teknologi=r["teknologi"])
    elif measure == "umur":                              # rata-rata tertimbang kapasitas: `total` membaginya dengan bobot
        for r in t["aktivitas"]:
            if r["kapasitas"] > 0:
                add(r, r["kapasitas"] * (r["tahun"] - r["dibangun"]), T("tahun"), bobot=r["kapasitas"], aliran=tech[r["teknologi"]].output, proses=r["proses"], teknologi=r["teknologi"])
    elif measure == "belanja":
        for y in model(run).years:
            for r in model(run).purchases(y):
                if r["jumlah"] or r["biaya_beban"] or _bought(run, r["aliran"]):
                    add(r, r["belanja"] + r["biaya_beban"], b.money, aliran=r["aliran"])
    elif measure in ("biaya", "bayar"):
        some = lambda *cols: any(r.get(c) for r in t["biaya"] for c in cols)
        parts = [(T("Cicilan investasi"), "cicilan_semua", 1)]
        if some("cicilan_pemasangan", "cicilan_infrastruktur", "cicilan_bunga", "cicilan_perpanjangan"):        # dirinci seperti isiannya (T9)
            parts = [(n, c, 1) for n, c in ((T("Cicilan alat"), "cicilan_alat"), (T("Cicilan pemasangan"), "cicilan_pemasangan"), (T("Cicilan infrastruktur"), "cicilan_infrastruktur"),
                                            (T("Bunga selama pembangunan"), "cicilan_bunga"), (T("Cicilan retrofit"), "cicilan_retrofit"), (T("Cicilan perpanjangan umur"), "cicilan_perpanjangan")) if some(c)]
        parts += [(T("Operasi variabel"), "operasi", 1), (T("Operasi tetap"), "operasi_tetap", 1)] if some("operasi_tetap") else [(T("Operasi"), "operasi", 1)]
        parts += [(n, c, k) for n, c, k in ((T("Pembongkaran"), "pembongkaran", 1), (T("Nilai sisa"), "nilai_sisa", -1)) if some(c)]
        parts += [(T("Energi"), "energi", 1), (T("Bahan"), "bahan", 1)] + [(n, c, 1) for n, c in ((T("Biaya beban"), "beban_daya"), (T("REC##hasil"), "rec")) if some(c)]
        spent = {(r["tahun"], c): 0.0 for r in t["biaya"] for c in ("energi", "bahan")}
        for y in model(run).years:
            for r in model(run).purchases(y):
                spent[y, "energi" if kind[r["aliran"]] == "energi" else "bahan"] += r["belanja"] if r["jenis"] != "rec" else 0.0
        if measure == "bayar":
            parts += [(T("Pajak energi"), "pajak_energi", 1), (T("Harga karbon"), "pajak_karbon", 1),
                      (T("Subsidi investasi"), "subsidi_investasi", -1), (T("Subsidi operasi"), "subsidi_operasi", -1)]
        for r in t["biaya"]:
            for name, col, sign in parts:
                add(r, sign * (spent[r["tahun"], col] if col in ("energi", "bahan") else r[col]), b.money, komponen=name)
    return out


def own_series(run: Run, variables, name) -> tuple:
    """({tahun: nilai}, masalah) sebuah variabel buatan sendiri."""
    try:
        return Reader(model(run), variables).series(name), ""
    except SeriesError as e:
        return dict.fromkeys(years_of(run)), str(e)


def _bought(run, flow):
    return any(r["beli"] for r in run.result["tables"]["neraca"] if r["aliran"] == flow)


def _to_energy(b, flow, unit) -> float | None:
    """Pengali dari satuan aliran ke TJ, memakai nilai kalor bila alirannya dalam massa atau volume."""
    try:
        return float(units.factor(unit, [units.Slot(ENERGY, 1, flow.casefold(), b.heat(flow))]))
    except units.UnitError:
        return None


def without_energy(run) -> list:
    """Energi yang tidak bisa dijumlahkan karena nilai kalornya belum diisi."""
    b = book_of(run)
    used = {r["aliran"] for r in run.result["tables"]["aliran_teknologi"] if r["arah"] == "pakai"}
    return [f.name for f in b.flows if f.kind == "energi" and f.name in used and _to_energy(b, f.name, f.unit) is None]


def years_of(run) -> list:
    return [r["tahun"] for r in run.result["tables"]["biaya"]]


def query(runs: list, measure="emisi", by="komponen", scenario="", value="mutlak", reference="", scenarios=(), filters=None,
          first=None, last=None, step=1, order=(), unit="", variables=()) -> dict:
    """Satu tampilan hasil. `runs`: hasil terbaru setiap skenario, sesuai urutan skenario."""
    runs = [r for r in runs if r.result.get("tables", {}).get("biaya")]
    if not runs:
        return dict(empty=True)
    mine_ = {f"{OWN}{v.name}": v for v in variables}
    offered = measures(runs)
    measure = measure if measure in offered or measure in mine_ else "emisi"
    title = mine_[measure].name if measure in mine_ else offered[measure][0]
    dims, wanted, trouble = () if measure in mine_ else MEASURES[measure][1], unit, []
    sites = list(dict.fromkeys(p for r in runs for p in r.result.get("plants", {})))     # pabrik, bila yang dilihat totalnya (D6-2)
    by = by if by in (*dims, "skenario", "total", *(["pabrik"] if sites else [])) else (*dims, "skenario")[0]
    names = [r.scenario for r in runs]
    scenario = scenario if scenario in names else names[0]
    chosen = [n for n in names if n in scenarios] or names
    reference = reference if reference in names else names[0]
    value = value if value in (("mutlak", "selisih", "selisih%") if by == "skenario" else ("mutlak", "persen")) else "mutlak"
    mine, before = {}, set()
    for n, r in zip(names, runs):
        if n not in (chosen + [reference] if by == "skenario" else [scenario]):
            continue
        if measure in mine_:
            got, bad = own_series(r, variables, mine_[measure].name)
            trouble += [T("{0}: {1}", n, bad)] if bad else []
            mine[n] = [dict(tahun=y, nilai=v, satuan=mine_[measure].unit) for y, v in got.items()]
        else:
            mine[n] = long(r, measure)
            if measure in ("pensiun", "sisa_nilai") and "pensiun" not in r.result["tables"]:
                before.add(n)                            # nol akan keliru: versi itu tidak mencatatnya
                mine[n] = []
                trouble.append(T("{0} dihitung dengan versi sebelum 1.1, yang belum mencatat pensiun aset. Hitung ulang untuk melihatnya.", n))
    every = [x for rows in mine.values() for x in rows]

    # Pilihan irisan mengikuti data yang ada; satuan yang berbeda tidak pernah dijumlahkan
    filters = {k: canon(v, {x[k]: 1 for x in every if k in x}) if k == "komponen" else v for k, v in (filters or {}).items()}
    filters = {k: v for k, v in filters.items() if k in SLICE and v and any(x.get(k) == v for x in every)}
    options = {k: list(dict.fromkeys(x[k] for x in every if k in x)) for k in SLICE}
    if measure in APART and by != "komponen":
        filters.setdefault("komponen", options["komponen"][0])
    fits = lambda x: all(x.get(k) == v for k, v in filters.items())
    kept = [x for x in every if fits(x)]
    note = ""
    if len({x["satuan"] for x in kept}) > 1 or (measure in ("bahan", "produksi", "kapasitas", "bangun", "pensiun", "umur", "pembelian") and "aliran" not in filters and by != "aliran" and kept):
        flows = list(dict.fromkeys(x["aliran"] for x in kept if "aliran" in x))
        if flows and "aliran" not in filters:
            same = {x["satuan"] for x in kept}
            pick = _main(runs, flows)
            if measure == "pembelian":                   # yang pemasoknya lebih dari satu lebih dulu
                pick = next((x.flow for x in book_of(runs[0]).suppliers if x.flow in flows), pick)
            if len(same) > 1 and by == "aliran":
                u = next(x["satuan"] for x in kept if x["aliran"] == pick)
                note = T("Hanya aliran bersatuan {0} yang ditampilkan. Pilih aliran lain lewat saringan Aliran.", Unit(u))
                mine = {n: [x for x in rows if x["satuan"] == u] for n, rows in mine.items()}
            else:
                filters["aliran"] = pick
    rows = {n: [x for x in r if fits(x)] for n, r in mine.items()}
    unit = next((x["satuan"] for r in rows.values() for x in r), "")

    ys = sorted({y for r in runs if r.scenario in mine for y in years_of(r)})
    lo, hi = first if first in ys else ys[0], last if last in ys else ys[-1]
    ys = [y for y in ys if min(lo, hi) <= y <= max(lo, hi)]
    shown = [y for y in ys if step <= 1 or y % step == 0 or y in (ys[0], ys[-1])]

    def total(xs):
        xs = list(xs)
        if measure == "umur":
            top, low_ = (dict.fromkeys(shown, 0.0) for _ in range(2))
            for x in xs:
                if x["tahun"] in top:
                    top[x["tahun"]] += x["nilai"]
                    low_[x["tahun"]] += x["bobot"]
            return [top[y] / low_[y] if low_[y] else None for y in shown]
        got = dict.fromkeys(shown, 0.0)
        for x in xs:
            if x["tahun"] in got:
                got[x["tahun"]] = None if x["nilai"] is None else got[x["tahun"]] + x["nilai"]
        return [got[y] for y in shown]

    series = []
    if by == "skenario":
        covered = {r.scenario: set() if r.scenario in before else set(years_of(r)) for r in runs}
        line = lambda n: [v if y in covered[n] else None for y, v in zip(shown, total(rows[n]))]
        ref = line(reference)
        for n in chosen:
            v = line(n)
            if value != "mutlak":
                v = [None if a is None or r is None or (value == "selisih%" and not r) else (a - r) * (100 / r if value == "selisih%" else 1) for a, r in zip(v, ref)]
            series.append(dict(n=n, y=v, c=names.index(n)))
        unit = "%" if value == "selisih%" else unit
    elif by == "total":
        series.append(dict(n=title, y=total(rows[scenario]), c=0))
    elif by == "pabrik":
        run = runs[names.index(scenario)]
        factor = {x["satuan"] for x in rows[scenario]}
        for i, site in enumerate(sites):
            if site not in run.result.get("plants", {}):
                continue
            part = plant_run(run, site)
            got = [dict(tahun=y, nilai=v, satuan=next(iter(factor), "")) for y, v in own_series(part, variables, mine_[measure].name)[0].items()] \
                if measure in mine_ else long(part, measure)
            series.append(dict(n=site, y=total(x for x in got if fits(x) and x["satuan"] in factor), c=i))
    else:
        entity = _entities(runs, measure, by, order)
        for n in [e for e in entity if any(x.get(by) == e for x in rows[scenario])]:
            series.append(dict(n=n, y=total(x for x in rows[scenario] if x.get(by) == n), c=entity.index(n)))
        series = [s for s in series if any(s["y"]) or measure == "scope2"] or series[:1]      # kedua basis selalu disebut, juga yang nol (T10-3)
    sums = [sum(v) for v in zip(*(s["y"] for s in series))] if series and measure != "umur" and by not in ("skenario", "total") and not (measure in APART and by == "komponen") else None
    if measure == "umur":                                # rata-rata tidak bisa dijumlahkan
        notes_ = [T("Rata-rata tertimbang menurut kapasitas, dihitung dari tahun pasang.")]
    else:
        notes_ = [T("Garis lurus menurut umur: investasi saat dipasang × sisa umur ÷ umur.")] if measure == "sisa_nilai" else []
    if value == "persen" and sums:
        for s in series:
            s["y"] = [100 * v / t if t else None for v, t in zip(s["y"], sums)]
        sums, unit = [100.0 if t else None for t in sums], "%"
    if value == "persen" and not sums:
        value = "mutlak"
    choices = {} if unit == "%" else unit_choices(book_of(runs[0]), unit)
    wanted = next((u for u in choices if unit_words(u, "id") == unit_words(wanted, "id")), "")
    if wanted and wanted != unit:
        k, unit = choices[wanted], wanted
        for s in series:
            s["y"] = [None if v is None else v * k for v in s["y"]]
        sums = sums and [None if v is None else v * k for v in sums]
    notes = [*([note] if note else []), *trouble, *notes_]
    if measure == "emisi_rinci":
        notes.append(T("Setiap jenis emisi berdiri sendiri dan tidak dijumlahkan: Scope 1 bersih sudah memuat CO2 proses dan pembakaran, dikurangi yang tertangkap."))
    if measure == "emisi_gas":
        notes.append(T("Massa gas yang berbeda tidak dijumlahkan. Untuk totalnya, lihat emisi dalam CO2e."))
    if measure in GHG_TITLES and (first_wide := next((r for r in runs if r.scenario in mine and wide(r)), None)) is not None:
        notes.append(T("CO2e memakai GWP 100 tahun IPCC {0}.", model(first_wide).p.gwp))
    if measure == "scope2":
        notes.append(T("Berbasis lokasi memakai faktor emisi jaringan. Berbasis pasar memakai faktor emisi kontrak dan memperhitungkan REC. Keduanya emisi yang sama dilihat dari dua sisi, jadi tidak dijumlahkan."))
    if measure == "energi" and (left := without_energy(next(r for r in runs if r.scenario == scenario))):
        notes.append(T("Belum terhitung karena nilai kalornya kosong: {0}.", ', '.join(left)))
    return dict(empty=False, measure=measure, by=by, scenario=scenario, value=value, reference=reference, scenarios=chosen, filters=filters,
                first=lo, last=hi, step=step, years=shown, unit=unit, series=series, total=sums, notes=notes, title=title, base_unit=next((u for u in choices), unit),
                options=dict(measure=[[k, v[0]] for k, v in offered.items()] + [[k, v.name] for k, v in mine_.items()], unit=[Unit(u) for u in choices], by=[*([d, DIMS[d]] for d in dims), *([["pabrik", T("Pabrik")]] if sites else []), ["skenario", T("Skenario")], ["total", T("Tidak dipecah")]],
                             scenario=names, years=sorted({y for r in runs for y in years_of(r)}),
                             **{k: v for k, v in options.items() if v}))


def _main(runs, flows):
    """Aliran yang ditampilkan lebih dulu: produk akhir bila ada."""
    b = book_of(runs[0])
    return next((f.name for k in ("produk", "antara") for f in b.flows if f.kind == k and f.name in flows), flows[0])


def _entities(runs, measure, by, order) -> list:
    """Urutan tetap untuk warna: sama di semua skenario dan tidak berubah oleh saringan."""
    seen = dict.fromkeys(x[by] for r in runs for x in long(r, measure) if by in x)
    return [n for n in order if n in seen] + [n for n in seen if n not in order]


def warnings(run: Run) -> list:
    """Keterangan satu hasil dengan kata-kata biasa: {level, text, addr, scenario}.

    Pada banyak pabrik setiap keterangan disebut dengan nama pabriknya; yang sama di semua pabrik cukup sekali.
    """
    sites = list(run.result.get("plants", {}))
    if not sites:
        return _warnings(run)
    per = [(p, _warnings(plant_run(run, p))) for p in sites]
    count = Counter((w["level"], str(w["text"])) for _, ws in per for w in ws)
    out, said = [], set()
    for p, ws in per:
        for w in ws:
            key = (w["level"], str(w["text"]))
            if count[key] < len(sites):
                out.append(w | dict(text=T("{0}: {1}", p, w["text"])))
            elif key not in said:
                said.add(key)
                out.append(w)
    return out


def _warnings(run: Run) -> list:
    r, out, own = run.result, [], {x["name"] for x in run.snapshot["limits"]}
    basis = {x.name: x.covers for x in (LimitInfo(**d) for d in run.snapshot["limits"]) if x.scope2 and x.covers}
    label = lambda n: T("{0} ({1})", n, basis[n]) if n in basis else rowname(n, own)
    clash = {}                                           # kumpulan batas yang sama cukup disebut sekali
    for c in r["conflicts"]:
        clash.setdefault(tuple(c["batas"]), []).append(c["tahun"])
    for limits, years in clash.items():
        out.append(dict(level="salah", text=T("{0}: tidak ada kombinasi teknologi yang memenuhi semua batas. Yang saling bertentangan: {1}. Longgarkan salah satunya.", _span(years), J(", ", [label(n) for n in limits])), addr=_limit_addr(run, limits), scenario=run.scenario))
    for name in dict.fromkeys(v["batas"] for v in r["violations"]):
        those = [v for v in r["violations"] if v["batas"] == name]
        worst = max(those, key=lambda v: v["besar"])
        size = f"{worst['besar']:,.3g}" if worst["besar"] < 100 else f"{worst['besar']:,.0f}"
        out.append(dict(level="salah", text=T("Batas '{0}' {1} di {2}; paling besar {3} {4} di {5}.", label(name), revive(worst['arah']), _span([v['tahun'] for v in those]), Num(size), revive(worst['satuan']), worst['tahun']), addr=_limit_addr(run, [name]), scenario=run.scenario))
    return out + [dict(level="periksa", text=revive(t), addr=None, scenario=run.scenario) for t in r["notes"]]


def _span(years) -> str:
    ys = sorted(set(years))
    if len(ys) == 1:
        return str(ys[0])
    return T("{0} sampai {1}", ys[0], ys[-1]) if len(ys) == ys[-1] - ys[0] + 1 else ", ".join(map(str, ys))


def _limit_addr(run, names):
    have = {x["name"] for x in run.snapshot["limits"]}
    if got := next((["Batas", n, ""] for n in names if n in have), None):
        return got
    b = book_of(run)                                     # batas yang berasal dari isian teknologi atau pemasoknya sendiri
    for kind, xs, words in (("Teknologi", b.techs, (("Kapasitas maksimum", "kapasitas maksimum"), ("Pangsa pasokan", "pangsa pasokan maksimum"))),
                            ("Pemasok", b.suppliers, (("Volume", "volume maksimum"), ("Batas daya", "batas daya"))), ("Aliran", b.flows, (("Batas daya Beli", "batas daya"),))):
        for x in xs:
            for word, var in words:
                if f"{word} {x.name}" in names:
                    return [kind, x.name, var]
    return None
