"""Kotak latihan untuk tombol "Coba" di panduan (T6-8): proyek kecil di memori, terpisah dari proyek pengguna.

Semua contoh di bab Expression dihitung di sini, juga oleh uji otomatis (T6-10), jadi angka di panduan selalu sama dengan yang tampil.
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

from . import links
from .bahasa import Formula, Unit
from .book import BASE, Book, FlowInfo, SupplierInfo, TechInfo, View
from .expression import FormulaError, SeriesError
from .references import not_percent, settle
from .schema import ASSUMPTION, FLOW, SUPPLIER, TECH, Addr
from .series import Value

WORDS = dict(latihan="Practice", gas="Gas share", bio="Biomass share", campuran="Fuel mix", pdb="GDP", karbon="Carbon price", a="Output plant A", b="Output plant B", hasil="Output",
             semen="Cement", klinker="Clinker", listrik="Electricity", lama="Old kiln", baru="New kiln", proses="Clinker burning", plts="Solar contract", acuan="Reference", kebijakan="Policy", historis="Old data")
KATA = dict(latihan="Latihan", gas="Bagian gas", bio="Bagian biomassa", campuran="Campuran", pdb="PDB", karbon="Harga karbon", a="Produksi pabrik A", b="Produksi pabrik B", hasil="Produksi",
            semen="Semen", klinker="Klinker", listrik="Listrik", lama="Kiln lama", baru="Kiln baru", proses="Pembakaran klinker", plts="Kontrak PLTS", acuan="Acuan", kebijakan="Kebijakan", historis="Data lama")


@lru_cache(4)
def book(lang="id") -> Book:
    n = WORDS if lang == "en" else KATA
    b = Book(name="Latihan", first_year=2020, base_year=2025, start_year=2026, end_year=2050)
    b.flows += [FlowInfo(n["semen"], "produk"), FlowInfo(n["klinker"], "antara"), FlowInfo(n["listrik"], "energi", "GWh")]
    b.techs += [TechInfo(n["lama"], n["proses"], n["klinker"]), TechInfo(n["baru"], n["proses"], n["klinker"])]
    b.suppliers.append(SupplierInfo(n["plts"], n["listrik"], "kontrak"))
    b.add_scenario(n["acuan"], BASE)
    b.add_scenario(n["kebijakan"], n["acuan"])
    grow = lambda now, end: Value("interpolasi", points={2025: float(now), 2050: float(end)})

    def assume(key, value, unit="", group=""):
        a = Addr(ASSUMPTION, n[key], "nilai")
        value.unit = unit
        b.cells[BASE][a] = value
        if group:
            b.placed[f"{ASSUMPTION}/{n[key]}"] = n[group]
            b.folders.setdefault(ASSUMPTION, [])
            if n[group] not in b.folders[ASSUMPTION]:
                b.folders[ASSUMPTION].append(n[group])
    assume("latihan", Value("tetap", 40.0), "%", "campuran")
    assume("gas", Value("tetap", 35.0), "%", "campuran")
    assume("bio", grow(25, 50), "%", "campuran")
    assume("pdb", Value("interpolasi", points={2020: 80.0, 2025: 100.0, 2050: 200.0}), "")
    assume("karbon", grow(0, 50), "USD/t")
    assume("a", Value("tetap", 30.0), "kt", "hasil")
    assume("b", grow(70, 120), "kt", "hasil")
    assume("historis", Value("interpolasi", points={2020: 50.0, 2022: 56.0, 2025: 65.0}), "")
    b.set((TECH, n["lama"], "investasi"), 100, "USD/t")
    b.set((TECH, n["baru"], "investasi"), {2025: 200, 2050: 150}, "USD/t")
    b.set((FLOW, n["listrik"], "harga"), {2025: 80, 2050: 130}, "USD/MWh")
    b.set((SUPPLIER, n["plts"], "harga"), 60, "USD/MWh")
    b.set((FLOW, n["semen"], "permintaan"), 1000, "kt")
    b.cells[n["acuan"]][Addr(ASSUMPTION, n["latihan"], "nilai")] = Value("rumus", text="Interp(2050, 90)", unit="%")
    b.links = {links.key("data.xlsx", "Sheet1!B2"): dict(isi=[[50.0]], waktu=""),
               links.key("data.xlsx", "Sheet1!A2:B4"): dict(isi=[[2030.0, 50.0], [2040.0, 65.0], [2050.0, 80.0]], waktu="")}
    return b


def cells(lang="id") -> dict:
    """Sel yang bisa dipilih di kotak latihan: {kunci: alamat}."""
    n = WORDS if lang == "en" else KATA
    return {"latihan": Addr(ASSUMPTION, n["latihan"], "nilai"), "pemasok": Addr(SUPPLIER, n["plts"], "harga"), "kiln": Addr(TECH, n["baru"], "investasi")}


def attempt(b: Book, scenario: str, a: Addr, raw: str) -> dict:
    """Menghitung rumus yang belum disimpan. Proyeknya tidak berubah. Bila salah: pesannya, dan letaknya di teks yang diketik."""
    v, _ = b.find(scenario, a)
    unit = b.hint(a) if v is None or v.unit in ("", "*") and a.kind != ASSUMPTION else v.unit
    out = dict(years=list(range(b.first_year, b.end_year + 1)), unit=Unit(unit))
    try:
        trial = replace(b, links=dict(b.links))
        text = settle(trial, scenario, a, raw)
        not_percent(text, unit)
        links.fetch(trial, text)
        out["text"] = Formula(text)
        # Dihitung dari tulisan yang diketik, bukan dari tulisan bakunya, supaya letak kesalahannya cocok dengan yang tampil
        value = Value("rumus", text=raw, unit=unit)
        trial.cells = {**b.cells, scenario: {**b.cells[scenario], a: value}}
        view = View(trial, scenario)
        got = view.series(a)
        if got is None:
            e = view.errors.get(a)
            if e is None:
                raise SeriesError(next((p.text for p in reversed(view.problems) if p.addr == a), ""))
            raise e
        k = float(b.factor(a, value)) if a.kind != ASSUMPTION else 1.0
        out["values"] = [float(f"{x / k:.12g}") if isinstance(x, (int, float)) else None for x in (got[y] for y in out["years"])]
    except SeriesError as e:
        out |= dict(error=e.args[0], at=list(e.at) if isinstance(e, FormulaError) and e.at else None)
    except Exception as e:                               # satuan yang tidak cocok dan sejenisnya; kotak latihan tidak boleh macet
        from .units import UnitError
        if not isinstance(e, UnitError):
            raise
        out |= dict(error=e.args[0], at=None)
    return out


def run(raw: str, cell="latihan", lang="id") -> dict:
    n = WORDS if lang == "en" else KATA
    b = book(lang)
    was = links.FOLDER.set(False)                        # contoh dari panduan tidak pernah membuka berkas
    try:
        return attempt(b, n["kebijakan"], cells(lang)[cell], raw)
    finally:
        links.FOLDER.reset(was)
