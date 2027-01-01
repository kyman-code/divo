"""Data proyek: objek, skenario, dan isian bertingkat (D-04 sampai D-11, S-01 sampai S-06).

`Book` menyimpan apa yang ditulis pengguna. `View` membaca satu skenario: mencari asal setiap nilai,
mengubah satuan, mengisi semua tahun, memeriksa, lalu menyusun `Project` dan `Plan` untuk mesin hitung.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field, replace
from fractions import Fraction as Fr

from .bahasa import J, T, Unit, listed, low
from . import links, references, units
from .fuels import Fuel, ipcc_fuels
from .gases import CO2, CO2E, DEFAULT_GWP, GASES, SCOPES
from .model import (BASES, PURCHASE, REST, BuildLimit, DataError, EmissionBudget, EmissionLimit, Flow, Mix, MixLimit, Project, Retrofit,
                    RetrofitLimit, ShareLimit, State, StockLimit, Supplier, SupplyLimit, Technology, at, validate)
from .horizon import optimize_horizon
from .run import Plan, Result, account, copy_to_plan, optimize, check_budgets
from .schema import (ASSUMPTION, BUDGET, EMISSION_TYPES, FLOW, FLOW_KINDS, KINDS, LIMIT, LIMIT_TYPES, OPEN, PLANS, PROJECT, SPEC, SUPPLIER, SUPPLIER_TYPES, TECH, Addr, Var)
from .expression import CycleError, FormulaError, PlaceError, Scope, evaluate
from .series import fits, SeriesError, Value, compile_formula, expand, formula_names

def choice(text, choices) -> str | None:
    """Pilihan yang dimaksud `text`, tanpa membedakan huruf besar."""
    t = str(text).strip().casefold()
    return next((c for c in choices if c.casefold() == t), None)


BASE = "Data dasar"
SEP = "\x1f"      # memisahkan skenario dan pabrik pada kunci lapisan `Book.cells`; tidak bisa diketik di nama apa pun
FUELS = T("Daftar bahan bakar")        # asal nilai yang diambil dari daftar bahan bakar
DEFAULT = "Nilai bawaan"
OPTIMIZE, ACCOUNT = "optimasi", "accounting"
FREE_SUPPLY, FREE_DEMAND = "optimasi pasokan", "optimasi permintaan"      # T10-6: satu modul dioptimalkan, modul lainnya mengikuti pangsa pengguna
YEARLY, PERIOD = "tahunan", "seluruh"         # cara optimasi melihat waktu (v1.3)
HORIZONS = {YEARLY: T("Tahun demi tahun"), PERIOD: T("Seluruh periode")}
MODES = {OPTIMIZE: T("Optimasi biaya"), ACCOUNT: T("Accounting (pangsa sendiri)"), FREE_SUPPLY: T("Optimasi pasokan, pangsa sendiri di permintaan"),
         FREE_DEMAND: T("Optimasi permintaan, pangsa sendiri di pasokan")}
DEMAND_SIDE, SUPPLY_SIDE = "permintaan", "pasokan"
WRONG, LOOK = "salah", "periksa"


def layer(scenario: str, plant: str) -> str:
    """Kunci isian skenario yang hanya berlaku di satu pabrik (v2.0)."""
    return scenario + SEP + plant


def unlayer(key: str) -> tuple:
    """(skenario, pabrik) dari satu kunci `Book.cells`; pabrik kosong untuk isian bersama."""
    scenario, _, plant = key.partition(SEP)
    return scenario, plant


def family(a: Addr) -> bool:
    """Isian menurut tahun pasang: pabrik menggantinya sekeluarga, tidak mencampurnya dengan pabrik pertama."""
    spec = SPEC.get((a.kind, a.var))
    return spec is not None and spec.item == "tahun"


def shared(b: "Book", a: Addr) -> bool:
    """Isian yang berlaku untuk semua pabrik: pengaturan proyek selain harga karbon, dan batas gabungan."""
    if a.kind == PROJECT:
        return a.var != "harga karbon"
    return a.kind == LIMIT and any(x.name == a.name and x.joint and x.type in EMISSION_TYPES for x in b.limits)


@dataclass
class FlowInfo:
    name: str
    kind: str = "bahan"
    unit: str = "kt"
    fuel: str = ""                  # nama di daftar bahan bakar
    note: str = ""


@dataclass
class TechInfo:
    name: str
    process: str
    output: str
    capacity_unit: str = ""         # kosong = satuan produk utama per tahun
    note: str = ""
    supply: bool = False            # berada di modul Pasokan


@dataclass
class SupplierInfo:
    """Pemasok tambahan suatu aliran. Pemasok "Beli" tidak perlu ditulis: datanya ada di alirannya."""
    name: str
    flow: str
    kind: str = "beli"              # beli | kontrak | rec
    note: str = ""


@dataclass
class LimitInfo:
    name: str
    type: str
    techs: list = field(default_factory=list)
    flow: str = ""
    mix: str = ""
    processes: list = field(default_factory=list)
    scope2: bool = False
    note: str = ""
    basis: str = "lokasi"           # Scope 2 yang dihitung: lokasi | pasar
    gas: str = CO2                  # batas emisi: co2 | co2e
    first: int = 0                  # anggaran karbon: tahun awal dan akhirnya; 0 = tahun dasar dan tahun akhir
    last: int = 0
    joint: bool = False             # batas emisi: berlaku untuk jumlah semua pabrik, bukan tiap pabrik


    @property
    def covers(self):
        """T10-4: emisi yang dihitung batas ini, beserta basis Scope 2-nya. Kosong untuk jenis batas lain."""
        if self.type not in EMISSION_TYPES:
            return ""
        return T("Scope 1") if not self.scope2 else T("Scope 1 dan 2, berbasis pasar") if self.basis == "pasar" else T("Scope 1 dan 2, berbasis lokasi")


@dataclass
class Scenario:
    name: str
    parent: str = BASE
    sources: list = field(default_factory=list)      # skenario yang digabung; yang teratas menang
    mode: str = OPTIMIZE
    note: str = ""
    detail: dict | None = None                       # rincian salinan hasil optimasi, lihat copy_result
    horizon: str = YEARLY                            # hanya untuk mode optimasi


@dataclass
class Currency:
    code: str
    rate: float                     # nilai satu satuan dalam mata uang utama proyek
    source: str = ""


@dataclass
class UserVar:
    """Variabel buatan sendiri (U-07): dihitung dari hasil, tidak pernah masuk ke perhitungan."""
    name: str
    formula: str = ""               # misalnya [Emisi Scope 1] / [Produksi Semen]
    unit: str = ""
    note: str = ""


@dataclass
class Problem:
    level: str                      # "salah" menghentikan perhitungan; "periksa" hanya peringatan
    text: str
    scenario: str = BASE
    addr: Addr | None = None        # letak data, untuk tautan

    def __str__(self):
        where = f"[{self.scenario}] {self.addr}: " if self.addr else f"[{self.scenario}] "
        return where + self.text


@dataclass
class Book:
    """Satu proyek. `start_year` = tahun pertama yang boleh berbeda antarskenario."""
    name: str = "Proyek baru"
    region: str = ""
    boundary: str = ""              # penjelasan batas model
    first_year: int = 2020
    base_year: int = 2025
    start_year: int = 2026
    end_year: int = 2050
    money: str = "ribu USD"
    emission_unit: str = "kt CO2"
    note: str = ""
    # Susunan pohon di layar; tidak memengaruhi perhitungan. {bagian: [kelompok]}, dan {"Aliran/nama": kelompok}
    folders: dict = field(default_factory=dict)
    placed: dict = field(default_factory=dict)
    board: list = field(default_factory=list)       # dasbor (U-06): [{title, width, height, what, choice}]
    # Gambar (T2, T8). Semuanya hanya tampilan, dan baru tersimpan bila dipakai
    layouts: dict = field(default_factory=dict)     # letak kotak yang digeser: {tampilan: {kotak: [x, y]}}
    pfd: list = field(default_factory=list)         # lembar gambar pabrik, lihat pfd.py
    alat: dict = field(default_factory=dict)        # salinan alat yang dipakai di gambar, supaya proyek terbuka utuh di komputer lain
    keuangan: dict = field(default_factory=dict)    # pengaturan mode Keuangan, lihat finance.py
    year_notes: list = field(default_factory=list)  # [{tahun, teks}]: catatan pada grafik per tahun (v1.3, D5-2)
    currencies: list = field(default_factory=lambda: [Currency("USD", 1.0, T("Mata uang utama"))])
    fuels: list = field(default_factory=ipcc_fuels)
    flows: list = field(default_factory=list)
    techs: list = field(default_factory=list)
    limits: list = field(default_factory=list)
    suppliers: list = field(default_factory=list)    # pemasok tambahan di modul Pasokan
    scenarios: list = field(default_factory=list)    # tanpa Data dasar
    variables: list = field(default_factory=list)    # variabel buatan sendiri
    links: dict = field(default_factory=dict)        # salinan isi Excel yang disebut rumus: {"berkas|rentang": {isi, waktu}}
    lct: list = field(default_factory=list)          # LCT yang diterapkan, beserta salinan angka sumbernya; tidak memengaruhi perhitungan
    plants: list = field(default_factory=list)      # nama pabrik; kosong selama hanya satu (v2.0), lihat plants.py
    cells: dict = field(default_factory=lambda: {BASE: {}})      # {skenario atau lapisan pabrik: {Addr: Value}}

    # ---- Mengisi ----------------------------------------------------------

    def flow(self, name):
        return next((f for f in self.flows if f.name == name), None)

    def tech(self, name):
        return next((t for t in self.techs if t.name == name), None)

    def limit(self, name):
        return next((x for x in self.limits if x.name == name), None)

    def supplier(self, name):
        return next((x for x in self.suppliers if x.name == name), None)

    def scenario(self, name):
        return next((s for s in self.scenarios if s.name == name), None)

    def for_plant(self, name) -> "Book":
        """Proyek satu pabrik biasa: di setiap skenario, isian pabrik `name` di atas isian pabrik pertama."""
        if name not in self.plants:
            raise DataError([T("Pabrik '{0}' tidak ada.", name)])
        cells = {}
        for s in [BASE, *(x.name for x in self.scenarios)]:
            base = self.cells.get(s, {})
            own = self.cells.get(layer(s, name), {}) if name != self.plants[0] else {}
            own = {a: v for a, v in own.items() if not shared(self, a)}
            whole = {a[:3] for a in own if family(a)}
            cells[s] = {a: v for a, v in base.items() if a[:3] not in whole} | own
        scenarios = []
        for s in self.scenarios:
            if s.detail and "pabrik" in s.detail:
                common = {k: v for k, v in s.detail.items() if k != "pabrik"}
                s = replace(s, detail=s.detail["pabrik"].get(name) or common)
            scenarios.append(s)
        return replace(self, plants=[], cells=cells, scenarios=scenarios)

    def horizon(self, scenario) -> str:
        return YEARLY if scenario == BASE else self.scenario(scenario).horizon

    def add_scenario(self, name, parent=BASE, sources=(), mode=OPTIMIZE, note=""):
        if name == BASE or self.scenario(name):
            raise DataError([T("Skenario '{0}' sudah ada.", name)])
        s = Scenario(name, parent, list(sources), mode, note)
        self.scenarios.append(s)
        self.cells[name] = {}
        try:
            self.order(name)
        except DataError:
            self.scenarios.remove(s)
            del self.cells[name]
            raise
        return s

    def set(self, addr, value=None, unit="", source="", note="", scenario=BASE, way=None):
        """Mengisi satu data. `value`: angka, {tahun: angka}, "sisanya", None (tidak berlaku), atau teks rumus/pilihan."""
        addr = Addr(*map(str, addr))
        spec = SPEC.get((addr.kind, addr.var))
        if way:
            v = Value(way)
        elif value is None:
            v = Value("kosong")
        elif value == REST:
            v = Value("sisanya")
        elif isinstance(value, dict):
            v = Value("interpolasi")
        elif isinstance(value, str):
            v = Value("pilihan" if spec and spec.form == "pilihan" else "rumus")
        else:
            v = Value("tetap")
        if isinstance(value, dict):
            v.points = {int(y): float(x) for y, x in value.items()}
        elif isinstance(value, str) and value != REST:
            v.text = value
        elif value is not None and value != REST:
            v.number = float(value)
        v.unit, v.source, v.note = unit, source, note
        self.cells.setdefault(scenario, {})[addr] = v
        return v

    def unset(self, addr, scenario):
        """Mengembalikan nilai ke induknya."""
        self.cells.get(scenario, {}).pop(Addr(*addr), None)

    def mode(self, scenario) -> str:
        return OPTIMIZE if scenario == BASE else self.scenario(scenario).mode

    def side(self, kind, name) -> str:
        """Modul tempat sebuah aliran atau teknologi berada. Energi selalu di Pasokan, karena yang dipilih di sana asalnya."""
        if kind == TECH:
            t = self.tech(name)
            return SUPPLY_SIDE if t and t.supply else DEMAND_SIDE
        f = self.flow(name)
        mine = f and (f.kind == "energi" or any(s.flow == name for s in self.suppliers) or any(t.supply and t.output == name for t in self.techs))
        return SUPPLY_SIDE if mine else DEMAND_SIDE

    def planned(self, scenario, kind=None, name="") -> bool:
        """Apakah pangsanya diisi pengguna. Tanpa `kind`: apakah ada bagian yang diisi pengguna."""
        mode = self.mode(scenario)
        if mode in (OPTIMIZE, ACCOUNT) or kind is None:
            return mode != OPTIMIZE
        if kind == SUPPLIER:
            kind, name = FLOW, getattr(self.supplier(name), "flow", "")
        return self.side(kind, name) == (DEMAND_SIDE if mode == FREE_SUPPLY else SUPPLY_SIDE)

    def co2e(self) -> bool:
        """Cakupan gas proyek: apakah CH4, N2O, dan gas proses dihitung."""
        v = self.cells.get(BASE, {}).get(Addr(PROJECT, "", "cakupan gas"))
        return v is not None and str(v.text).casefold() == CO2E

    def supply_used(self) -> bool:
        """Modul Pasokan baru muncul di hasil setelah ada isinya (P-5)."""
        extra = ("faktor emisi Scope 2 pasar", "biaya beban", "daya tersambung", "batas daya")
        return bool(self.suppliers) or any(t.supply for t in self.techs) or any(x.basis != "lokasi" for x in self.limits) or any(
            (a.kind == FLOW and a.var in extra) or a.var == "basis Scope 2 untuk harga karbon" for cells in self.cells.values() for a in cells)

    # ---- Pewarisan --------------------------------------------------------

    def order(self, name, _path=()) -> list:
        """Skenario yang dibaca dari yang paling menentukan sampai Data dasar.

        Skenario gabungan membaca sumbernya dari atas ke bawah, lalu induknya. Turunan selalu didahulukan
        dari leluhurnya sendiri.
        """
        if name == BASE:
            return [BASE]
        s = self.scenario(name)
        if s is None:
            raise DataError([T("Skenario '{0}' mengacu ke '{1}' yang belum ada.", _path[-1], name) if _path else
                             T("Skenario '{0}' belum ada.", name)])
        if name in _path:
            raise DataError([T("Skenario saling mewarisi secara berputar: {0}.", ' > '.join(_path + (name,)))])
        path = _path + (name,)
        full = [name]
        for src in list(s.sources) + [s.parent]:
            full += self.order(src, path)
        last = {n: i for i, n in enumerate(full)}
        return [n for i, n in enumerate(full) if last[n] == i]

    def find(self, scenario, addr) -> tuple:
        """(isian, asal). S-02: asal adalah nama skenario, Daftar bahan bakar, atau Nilai bawaan."""
        addr = Addr(*addr)
        for s in self.order(scenario):
            if addr in self.cells.get(s, {}):
                return self.cells[s][addr], s
        return self._fallback(addr)

    def _fallback(self, addr) -> tuple:
        if addr.kind == FLOW:
            f = self.flow(addr.name)
            fuel = next((x for x in self.fuels if f and x.name == f.fuel), None)
            pick = fuel and {"nilai kalor": (fuel.heat, "GJ/t"), "faktor emisi fosil": (fuel.ef_fossil, "t CO2/GJ"),
                             "faktor emisi biogenik": (fuel.ef_bio, "t CO2/GJ"),
                             "faktor emisi CH4": (fuel.ef_ch4, "kg CH4/TJ"), "faktor emisi N2O": (fuel.ef_n2o, "kg N2O/TJ")}.get(addr.var)
            if pick and pick[0] is not None:
                source = fuel.ghg_source if addr.var in ("faktor emisi CH4", "faktor emisi N2O") and fuel.ghg_source else fuel.source
                return Value("tetap", pick[0], unit=pick[1], source=source, note=fuel.name), FUELS
        t = self.tech(addr.name) if addr.kind == TECH else None
        if t and addr.var == "hasil" and addr.item == t.output:
            return Value("tetap", 100.0, unit="%"), DEFAULT
        spec = SPEC.get((addr.kind, addr.var))
        if spec and spec.default is not None:
            return spec.default, DEFAULT
        return None, ""

    def changes(self, name) -> dict:
        """{Addr: skenario} yang diubah `name` terhadap induknya, termasuk lewat gabungan."""
        s, out = self.scenario(name), {}
        above = set(self.order(s.parent))
        for n in self.order(name):
            if n not in above:
                for a in self.cells.get(n, {}):
                    out.setdefault(a, n)
        return out

    def overlaps(self, name) -> list:
        """S-06: data yang diubah lebih dari satu skenario sumber, beserta yang dipakai."""
        s = self.scenario(name)
        above, who = set(self.order(s.parent)), defaultdict(dict)
        for src in s.sources:
            for n in self.order(src):
                if n in above:
                    continue
                for a in self.cells.get(n, {}):
                    who[a].setdefault(src, n)
        out = []
        for a, by in who.items():
            owners = list(dict.fromkeys(by.values()))
            if len(owners) > 1:
                same = all(_same(self.cells[n][a], self.cells[owners[0]][a]) for n in owners)
                out.append(dict(addr=a, sumber=owners, dipakai=self.find(name, a)[1], sama=same))
        return out

    # ---- Satuan -----------------------------------------------------------

    def rates(self) -> dict:
        return {c.code: Fr(str(c.rate)) for c in self.currencies}

    def heat(self, flow) -> tuple | None:
        v, _ = self.find(BASE, (FLOW, flow, "nilai kalor"))
        if v is None or v.way != "tetap" or not v.number:
            return None
        try:
            return units.heat_value(v.number, v.unit)
        except units.UnitError:
            return None

    def energy(self, flow) -> float | None:
        """Pengali satuan aliran ke TJ, lewat nilai kalor bila alirannya dalam massa atau volume. None bila tidak bisa."""
        try:
            return float(units.factor(self.flow(flow).unit, [units.Slot("TJ", 1, flow.casefold(), self.heat(flow))]))
        except units.UnitError:
            return None

    def _flow_slot(self, name, power=1):
        f = self.flow(name)
        if f is None:
            raise units.UnitError(T("Aliran '{0}' belum ada di daftar Aliran.", name))
        return units.Slot(f.unit, power, f.name.casefold(), self.heat(name))

    def _capacity_slot(self, tech, power=1):
        t = self.tech(tech)
        if t.capacity_unit:
            f = self.flow(t.output)
            return units.Slot(t.capacity_unit, power, f.name.casefold() if f else "")
        return units.Slot(self._flow_slot(t.output).unit, power, t.output.casefold())

    def mix_flow(self, tech, mix) -> str:
        """Aliran pertama dalam campuran; satuannya menjadi satuan kebutuhan campuran."""
        for cells in self.cells.values():
            for a in cells:
                if a[:4] == (TECH, tech, "pilihan campuran", mix):
                    return a.sub
        raise units.UnitError(T("Campuran '{0}' belum punya pilihan bahan bakar.", mix))

    def target(self, addr) -> list | None:
        """Satuan yang diminta model untuk satu data; None bila satuannya bebas."""
        spec, out = SPEC[addr.kind, addr.var], []
        for code in spec.unit:
            power, code = (-1, code[1:]) if code.startswith("/") else (1, code)
            if code == "uang":
                out.append(units.Slot(self.money, power))
            elif code == "co2":
                out.append(units.Slot(self.emission_unit.replace("CO2", "").strip(), power, "co2"))
            elif code == "aliran":
                out.append(self._flow_slot(self.supplier(addr.name).flow if addr.kind == SUPPLIER else addr.name, power))
            elif code in ("ch4", "n2o", "gas"):
                out.append(units.Slot("kg", power, addr.item.casefold() if code == "gas" else code))
            elif code == "daya":
                out.append(units.Slot("MW", power))
            elif code == "luas":
                out.append(units.Slot("m2", power))
            elif code == "aliran:item":
                out.append(self._flow_slot(addr.item, power))
            elif code == "aliran:sub":
                out.append(self._flow_slot(addr.sub, power))
            elif code == "campuran":
                out.append(self._flow_slot(self.mix_flow(addr.name, addr.item), power))
            elif code == "utama":
                out.append(self._flow_slot(self.tech(addr.name).output, power))
            elif code == "kapasitas":
                out.append(self._capacity_slot(addr.name, power))
            elif code == "batas":
                out += self._limit_slots(self.limit(addr.name))
            elif code in ("bebas", "kalor", "polos"):
                return None
        return out

    def _limit_slots(self, x):
        if x.type in EMISSION_TYPES:
            return [units.Slot(self.emission_unit.replace("CO2", "").strip(), 1, "co2")]
        if x.type == "pasokan":
            return [self._flow_slot(x.flow)]
        if x.type in ("pembangunan", "stok", "retrofit"):
            slots = [self._capacity_slot(t) for t in x.techs if self.tech(t)]
            if len({s.unit for s in slots}) > 1:
                raise units.UnitError(T("Batas '{0}' menggabungkan teknologi yang satuan kapasitasnya berbeda.", x.name))
            return slots[:1]
        return []

    def factor(self, addr, value) -> Fr:
        target = self.target(addr)
        if target is None:
            return Fr(1, 100) if value.unit == "%" and SPEC[addr.kind, addr.var].unit == ("polos",) else Fr(1)
        if value.unit == "*":                            # nilai bawaan nol, berlaku untuk satuan apa pun
            return Fr(1)
        spec = SPEC[addr.kind, addr.var]
        if spec.unit == ("tahun",):
            if value.unit.strip().lower() not in units.YEAR | {""}:
                raise units.UnitError(T("Satuan '{0}' tidak cocok. Isi tahun.", value.unit))
            return Fr(1)
        if spec.name == "tingkat operasi":
            (a,), _ = units.parse(target[0].unit)
            (c,), _ = units.parse(target[1].unit)
            if (a.dim, c.dim) == ("energi", "daya"):      # persen dari 8.760 jam
                given, k = units.parse(value.unit)
                if given or not value.unit.strip():
                    raise units.UnitError(T("Satuan '{0}' tidak cocok. Isi persen (%) dari 8.760 jam.", value.unit))
                return k * c.factor * units.HOURS * 3600 / a.factor
        return units.factor(value.unit, target, self.rates())

    def hint(self, a: Addr) -> str:
        """Satuan yang diusulkan bila pengguna belum memilih."""
        spec = SPEC[a.kind, a.var]
        if spec.form == "pilihan" or a.kind == ASSUMPTION:
            return ""
        if a.var == "nilai kalor":
            return "GJ/t"
        if spec.unit == ("tahun",):
            return "tahun"
        if spec.unit == ("polos",):
            return ""
        if spec.unit == () and spec.form != "pilihan":
            return "%"
        if a.var in ("tingkat operasi", "pilihan campuran") or (a.var == "hasil" and self.tech(a.name) and self.tech(a.name).output == a.item):
            return "%"
        try:
            return units.show(self.target(a))
        except (units.UnitError, AttributeError):
            return ""

    def full_load(self, tech):
        """Produksi setahun per satuan kapasitas bila berjalan penuh 8.760 jam. None bila kapasitasnya bukan daya, jadi boleh melebihi 100%."""
        try:
            (made,), (size,) = units.parse(self.flow(tech.output).unit)[0], units.parse(tech.capacity_unit)[0]
        except (AttributeError, ValueError, units.UnitError):
            return None
        return float(size.factor * units.HOURS * 3600 / made.factor) if (made.dim, size.dim) == ("energi", "daya") else None

    # ---- Daftar untuk pengguna --------------------------------------------

    def without_source(self) -> list:
        """D-06: data yang belum punya sumber."""
        return [(s, a) for s, cells in self.cells.items() for a, v in cells.items()
                if not v.source.strip() and v.way not in ("kosong", "sisanya", "pilihan")]

    def diff(self, a: str, b: str) -> list:
        """S-05: semua data yang berbeda antara dua skenario."""
        va, vb, out = View(self, a), View(self, b), []
        ma, mb = self.mode(a), self.mode(b)
        if ma != mb:
            out.append(dict(addr=Addr(PROJECT, "", T("mode hitung")), a=ma, b=mb, asal_a=a, asal_b=b, sebab="diisi"))
        ha, hb = self.horizon(a), self.horizon(b)
        if ha != hb:
            out.append(dict(addr=Addr(PROJECT, "", T("periode optimasi")), a=ha, b=hb, asal_a=a, asal_b=b, sebab="diisi"))
        seen = {x: None for n in self.order(a) + self.order(b) for x in self.cells.get(n, {})}
        for addr in seen:
            if (addr.kind, addr.var) not in SPEC:
                continue
            x, y = va.read(addr), vb.read(addr)
            if x != y:
                (ca, oa), (cb, ob) = self.find(a, addr), self.find(b, addr)
                out.append(dict(addr=addr, a=x, b=y, asal_a=oa, asal_b=ob, sebab=T("ikut asumsi") if oa == ob else "diisi"))
        return out

    def check(self, scenario) -> list:
        """D-07: semua masalah satu skenario, tanpa menghitung."""
        if self.plants:
            return plants.check(self, scenario)
        return View(self, scenario).build()[2]

    def check_all(self) -> list:
        """Masalah semua skenario. Yang berasal dari induk hanya disebut sekali."""
        out, seen = [], set()
        for s in [x.name for x in self.scenarios] or [BASE]:
            for p in self.check(s):
                key = (p.level, p.text, p.addr, p.scenario)
                if key not in seen:
                    seen.add(key)
                    out.append(p)
        return out

    def run(self, scenario, tick=None, change=None) -> Result:
        """Memeriksa lalu menghitung satu skenario dengan mode yang dipilih (S-03).

        `change(project)` mengubah model yang sudah disusun sebelum dihitung; dipakai uji sensitivitas. Proyek tidak disentuh."""
        if self.plants:
            return plants.run(self, scenario, tick, change)
        p, plan, problems = View(self, scenario).build()
        wrong = [x for x in problems if x.level == WRONG]
        if wrong:
            e = DataError(map(str, wrong))
            e.details = wrong
            raise e
        if change:
            change(p)
        return self.solve(p, plan, scenario, tick)

    def solve(self, p, plan, scenario, tick=None, base=lambda name: name) -> Result:
        """Menghitung model yang sudah disusun. `base` mengembalikan nama di model gabungan ke nama di proyek."""
        mode = self.mode(scenario)
        if mode == ACCOUNT:
            return account(p, plan, scenario, tick)
        whole = self.horizon(scenario) == PERIOD
        solver = optimize_horizon if whole else optimize
        if mode == OPTIMIZE:
            return solver(p, scenario, tick)
        fixed = [{x.name for x in xs if self.planned(scenario, kind, base(x.name))} for kind, xs in ((FLOW, p.flows), (TECH, p.techs))]
        r = solver(p, scenario, tick, plan, fixed)
        r.mode = mode
        if not whole:
            check_budgets(r)
        return r

    def copy_result(self, r: Result, name: str, note="") -> Scenario:
        """S-04: hasil optimasi menjadi skenario accounting yang bisa diubah."""
        if r.plants:
            return plants.copy(self, r, name, note)
        plan, src = copy_to_plan(r), T("Disalin dari hasil optimasi '{0}'", r.scenario)
        s = self.add_scenario(name, r.scenario, mode=ACCOUNT, note=note or src)

        def put(addr, series, way=None, k=100.0, unit="%"):
            self.set(addr, {y: k * v for y, v in series.items()}, unit, src, scenario=name, way=way)

        for k, sh in plan.shares.items():
            if len(sh) > 1:
                for n, series in sh.items():
                    put((FLOW, k, "pangsa", n), series)
        for n, series in plan.rec.items():
            put((SUPPLIER, n, "rencana pembelian"), series, None, 1.0, self.flow(self.supplier(n).flow).unit)
        for (t, m), sh in plan.mixes.items():
            for k, series in sh.items():
                put((TECH, t, "pangsa campuran", m, k), series)
        for t in (t.name for t in r.project.techs):
            slot = self._capacity_slot(t).unit
            got = {y: v for y, v in plan.builds.get(t, {}).items() if v > 0}
            if got:
                put((TECH, t, "rencana pembangunan"), got, "per tahun", 1.0, slot)
        moved, other = defaultdict(lambda: defaultdict(dict)), {}
        for (state, dst), series in plan.retrofits.items():
            for y, v in series.items():
                moved[state.tech, dst][y][state] = v
        for part, var in (("early", "rencana pensiun dini"), ("longer", "rencana perpanjangan")):
            by = other[part] = defaultdict(lambda: defaultdict(dict))
            for state, series in getattr(plan, part).items():
                for y, v in series.items():
                    by[state.tech][y][state] = v
            for t, ys in by.items():
                put((TECH, t, var), {y: sum(d.values()) for y, d in ys.items()}, "per tahun", 1.0, self._capacity_slot(t).unit)
        for (a, b), by in moved.items():
            put((TECH, b, "rencana retrofit", a), {y: sum(d.values()) for y, d in by.items()}, "per tahun", 1.0,
                self._capacity_slot(b).unit)
        s.detail = dict(
            vintages=[[t, y, [_pack(st, w) for st, w in d.items()]] for (t, y), d in plan.vintages.items()],
            state_mix=[_pack(st, m, y, d) for (st, m, y), d in plan.state_mix.items()],
            surplus=[[k, y, v] for k, d in plan.surplus.items() for y, v in d.items()],
            retrofits=[[a, b, y, [_pack(st, v) for st, v in d.items()]] for (a, b), by in moved.items() for y, d in by.items()],
            mixes=[[t, m, k, y, v] for (t, m), d in plan.copied_mixes.items() for k, se in d.items() for y, v in se.items()])
        s.detail |= {part: [[t, y, [_pack(st, v) for st, v in d.items()]] for t, ys in by.items() for y, d in ys.items()] for part, by in other.items() if by}
        return s


def _flat(s):
    """Deret yang nilainya sama di semua tahun cukup satu angka; hasilnya sama, bacanya lebih cepat."""
    if isinstance(s, dict) and s:
        first = next(iter(s.values()))
        return first if first is not None and all(x == first for x in s.values()) else s
    return s


def _pack(s: State, *rest) -> list:
    """Satu kelompok kapasitas sebagai daftar. Tahun perpanjangan ditulis paling belakang dan hanya bila ada, sehingga berkas lama tetap terbaca."""
    return [s.tech, s.built, s.perf, *rest, *([s.until] if s.until else [])]


def _unpack(r, n) -> State:
    """`n`: banyaknya isian lain di antara angkatan dan tahun perpanjangannya."""
    return State(r[0], int(r[1]), int(r[2]), int(r[3 + n]) if len(r) > 3 + n else 0)


def _same(a: Value, b: Value) -> bool:
    return (a.way, a.number, a.points, a.text, a.unit) == (b.way, b.number, b.points, b.text, b.unit)


class CellScope(Scope):
    """Sel tempat sebuah rumus berada: tahunnya, nilai tahun dasarnya, tetangganya, induknya, dan skenario lain."""

    def __init__(self, view, addr, value, origin, k, past, whole):
        b = view.book
        super().__init__(root=references.compiled(b, value.text, addr))
        self.view, self.addr, self.k, self.past = view, addr, k, None if whole else past
        self.unit = b.hint(addr) if value.unit in ("", "*") else value.unit
        self.base, self.start, self.end, self.first = b.base_year, b.start_year, b.end_year, b.first_year
        self.implicit = origin != BASE                   # rumus yang diwarisi dari Data dasar tetap berarti sama di semua skenario
        self.history = not whole                         # tahun historis dibaca dari Data dasar, bukan dari rumus ini
        self.done, self.now, self.refs = {}, set(), {}

    def at(self, y):
        """Hasil rumus di tahun `y`, dalam satuan sel. None untuk tahun historis di skenario, yang nilainya dari Data dasar."""
        if self.history and y < self.start:
            return None
        y = max(y, self.first)
        if y not in self.done:
            if y in self.now:
                raise CycleError(T("Rumus ini membaca nilainya sendiri di tahun yang sama, {0}.", y))
            self.now.add(y)
            try:
                self.done[y] = evaluate(self.root, y, self)
            finally:
                self.now.discard(y)
        return self.done[y]

    def own(self, y):
        if not self.history or y >= self.start:
            return self.at(y)
        x = None if self.past is None else self.past.get(max(y, self.first))
        if not isinstance(x, (int, float)):
            raise SeriesError(T("Data ini belum punya angka untuk tahun {0} di Data dasar.", y))
        return x / self.k

    def own_base(self):
        x = None if self.past is None else self.past.get(self.base)
        return x / self.k if isinstance(x, (int, float)) else None

    def _ref(self, inner):
        if inner not in self.refs:
            self.refs[inner] = references.resolve(self.view.book, inner, self.addr)
        return self.refs[inner]

    def ref(self, inner, year):
        r = self._ref(inner)
        if r.addr == self.addr:
            return self.own(int(year))
        return self.view.number(r.addr, year, r.unit)

    def points(self, inner):
        """Titik-titik asli dari variabel yang diisi per tahun, supaya Interp dan kawan-kawannya bisa membacanya."""
        r = self._ref(inner)
        v, origin = self.view.book.find(self.view.scenario, r.addr)
        if v is not None and v.points and v.way in ("interpolasi", "per tahun"):
            unit = v.unit
            k = 1.0 if not r.unit or r.unit == unit else float(self.view.book.factor(r.addr, v) / self.view.book.factor(r.addr, Value(unit=r.unit)))
            return {y: x * k for y, x in sorted(v.points.items())}
        if v is not None and v.way == "rumus":
            tree = references.compiled(self.view.book, v.text, r.addr)
            if tree.kind == "fungsi" and tree.value in ("Data", "Interp", "Step", "Smooth"):
                from .expression import _points
                self.view.number(r.addr, self.base, r.unit)          # menolak rujukan yang berputar
                return _points(tree, CellScope(self.view, r.addr, v, origin, 1.0, None, True))
        raise SeriesError(T("[{0}] tidak berisi titik per tahun. Isi dengan interpolasi, atau dengan fungsi Data.", inner))

    def _others(self, addr, y, unit, asking=False):
        """Nilai semua tetangga `addr` di tahun `y`, dalam satuan `unit`."""
        out, b = [], self.view.book
        for a in references.neighbors(b, self.view, addr):
            v, _ = b.find(self.view.scenario, a)
            if v is None or v.way == "kosong" or a != addr and v.unit == "*":
                continue
            if asking and (v.way == "sisanya" or v.way == "rumus" and "remainder" in v.text.lower()):
                raise SeriesError(T("Remainder hanya boleh dipakai di satu tetangga. '{0}' juga memakai sisa.", a.sub or a.item or a.name))
            if a.kind == ASSUMPTION and v.unit.strip() != unit.strip():
                raise SeriesError(T("Tetangganya, {0}, memakai satuan lain: '{1}'.", a.name, v.unit))
            if a.kind != ASSUMPTION and unit:
                try:
                    b.factor(a, Value(unit=unit))
                except units.UnitError:                  # misalnya hasil klinker dalam ton dan panas dalam GJ
                    raise SeriesError(T("Tetangganya, {0}, memakai satuan lain: '{1}'.", a.sub or a.item or a.name, b.hint(a) if v.unit == "*" else v.unit)) from None
            out.append(self.view.number(a, y, unit))
        return out

    def neighbors(self, y, asking=False):
        return self._others(self.addr, y, self.unit, asking)

    def share(self, inner, y):
        r = self._ref(inner)
        if self.addr in (r.addr, *references.neighbors(self.view.book, self.view, r.addr)):
            raise CycleError(T("Share tidak bisa menghitung pangsa sel ini terhadap tetangganya sendiri, karena rumusnya akan berputar."))
        v, _ = self.view.book.find(self.view.scenario, r.addr)
        unit = r.unit or (v.unit if v else "")
        mine = self.view.number(r.addr, y, unit)
        total = mine + sum(self._others(r.addr, y, unit))
        return 100 * mine / total

    def parent(self, var, y):
        r = references.parent(self.view.book, self.addr, var)
        return self.view.number(r.addr, y, r.unit or (self.unit if r.addr.var == self.addr.var else ""))

    def baseline(self, inner, y):
        b, s = self.view.book, self.view.scenario
        if s == BASE:
            raise PlaceError(T("BaselineValue hanya bisa dipakai di skenario, bukan di Data dasar."))
        top = s
        while (p := b.scenario(top).parent) != BASE:
            top = p
        if top == s:
            raise PlaceError(T("'{0}' adalah skenario acuannya sendiri, jadi BaselineValue tidak bisa dipakai di sini.", s))
        return self._elsewhere(top, inner, y)

    def other(self, name, y):
        if self.view.scenario == BASE:
            raise PlaceError(T("ScenarioValue hanya bisa dipakai di skenario, bukan di Data dasar."))
        s = next((x.name for x in self.view.book.scenarios if x.name.casefold() == name.casefold()), None)
        if s is None:
            raise SeriesError(T("Skenario '{0}' belum ada.", name))
        if s == self.view.scenario:
            raise CycleError(T("ScenarioValue membaca '{0}', padahal rumus ini juga berlaku di skenario itu.", s))
        return self._elsewhere(s, None, y)

    def _elsewhere(self, scenario, inner, y):
        r = self._ref(inner) if inner else None
        return self.view.other(scenario).number(r.addr if r else self.addr, y, r.unit if r else self.unit)

    def excel(self, file, *areas, pairs=False):
        return links.pairs(self.view.book, file, *areas) if pairs else links.cell(self.view.book, file, *areas)

    def convert(self, old, new):
        try:
            return references.convert(self.view.book, old, new)
        except units.UnitError as e:
            raise SeriesError(str(e)) from None


class View:
    """Satu skenario yang siap dibaca: asal nilai, satuan, dan semua tahun."""

    def __init__(self, book: Book, scenario: str, family=None):
        self.book, self.scenario = book, scenario
        # Skenario lain yang disebut rumus dibaca lewat View yang sama, dan rumus yang sedang dihitung dicatat bersama supaya putaran ketahuan
        self.family = {} if family is None else family
        self.family[scenario] = self
        self.chain = book.order(scenario)
        self.base = self if scenario == BASE else View(book, BASE)
        # Keputusan hasil salinan optimasi berlaku sejak tahun dasar, juga di turunannya
        copy = next((n for n in self.chain if (s := book.scenario(n)) and s.detail), None)
        self.copy = self if copy == scenario else View(book, copy) if copy else None
        stock = [int(a.item) for a in book.cells.get(BASE, {}) if a.var == "kapasitas awal" and a.item.isdigit()]
        self.years = range(min([book.first_year, book.base_year] + stock), book.end_year + 1)
        self.problems, self._cache, self.errors = [], {}, {}
        self._busy = self.family.setdefault("", [])
        self._index = defaultdict(dict)                  # dari Data dasar dulu supaya urutannya tetap
        for s in reversed(self.chain):
            for a in book.cells.get(s, {}):
                self._index[a[:3]][a] = None

    def report(self, level, text, addr=None, origin=None):
        p = Problem(level, text, origin if origin in self.chain else self.scenario, addr)
        if not any((q.level, q.text, q.addr) == (p.level, p.text, p.addr) for q in self.problems):
            self.problems.append(p)

    def read(self, addr):
        """Nilai siap tampil: deret per tahun, satu angka, atau teks. None bila tidak ada."""
        spec = SPEC[addr.kind, addr.var]
        out = self.series(addr) if spec.form == "deret" else self.scalar(addr)
        return out

    def scalar(self, addr):
        addr = Addr(*addr)
        spec = SPEC[addr.kind, addr.var]
        v, origin = self.book.find(self.scenario, addr)
        if v is None or v.way == "kosong":
            return None
        if not self._usable(addr, v, origin, spec):
            return None
        if spec.form == "pilihan":
            text = choice(v.text, spec.choices)
            if text is None:
                self.report(WRONG, T("'{0}' bukan pilihan. Pilihannya: {1}.", T(v.text), listed(spec.choices)), addr, origin)
                return spec.default.text
            return text
        try:
            if addr.var == "nilai kalor":
                units.heat_value(v.number, v.unit)
                return v.number
            k = self.book.factor(addr, v)
        except units.UnitError as e:
            self.report(WRONG, str(e), addr, origin)
            return None
        try:
            x = fits(float(v.number) if k == 1 else v.number * float(k))
        except (SeriesError, OverflowError) as e:
            self.report(WRONG, str(e) if isinstance(e, SeriesError) else T("Nilainya terlalu besar. Periksa angka dan satuannya."), addr, origin)
            return None
        self._range(addr, spec, {0: x}, origin)
        if spec.form == "bulat":
            if x != int(x):
                self.report(WRONG, T("Nilai {0} harus bilangan bulat.", format(x, "g")), addr, origin)
            return int(x)
        return x

    def _usable(self, addr, v, origin, spec) -> bool:
        bad = v.problem()
        if not bad:
            if spec.form == "pilihan" and v.way != "pilihan":
                bad = T("Isi dengan salah satu pilihan: {0}.", listed(spec.choices))
            elif spec.form != "pilihan" and v.way == "pilihan":
                bad = T("'{0}' bukan angka. Untuk rumus, pilih cara 'rumus'.", v.text)
            elif spec.form in ("angka", "bulat") and v.way != "tetap":
                bad = T("Data ini hanya menerima satu angka untuk semua tahun (cara 'tetap').")
            elif v.way == "sisanya" and addr.var not in ("pangsa", "pangsa campuran"):
                bad = T("'sisanya' hanya berlaku untuk pangsa.")
            elif v.way == "per tahun" and addr.var not in PLANS:
                bad = T("Cara 'per tahun' hanya untuk rencana analis. Pilih interpolasi.")
            elif spec.base_only and origin not in (BASE, FUELS, DEFAULT):
                bad = T("Data ini hanya bisa diisi di Data dasar, karena berlaku untuk semua skenario.")
            elif addr.var in PLANS and v.way in ("interpolasi", "pertumbuhan"):
                bad = T("Rencana diisi dengan cara 'per tahun', supaya jelas tahun mana yang dibangun.")
        if bad:
            self.report(WRONG, bad, addr, origin)
        return not bad

    def series(self, addr) -> dict | None:
        """{tahun: nilai} dalam satuan model. Tahun historis selalu dari Data dasar (D-10)."""
        addr = Addr(*addr)
        if addr in self._cache:
            return self._cache[addr]
        spec = SPEC[addr.kind, addr.var]
        v, origin = self.book.find(self.scenario, addr)
        out = None
        if v is not None:
            history = self.copy if spec.decision and self.copy else self.base
            past = None if history is self else history.series(addr)
            start = self.book.start_year
            out = self._expand(addr, v, origin, spec, None if past is None else (start - 1, past[start - 1]), past, history is self)
            if out is not None and history is not self:
                out = {y: (None if past is None else past[y]) if y < start else x for y, x in out.items()}
                if addr.kind != LIMIT and addr.var not in OPEN and past is None and origin != BASE:
                    if not spec.decision:
                        self.report(WRONG, T("Isi juga di Data dasar, karena tahun historis selalu dibaca dari sana."), addr, origin)
                        out = None
        self._cache[addr] = out
        return out

    def other(self, scenario):
        return self.family.get(scenario) or View(self.book, scenario, self.family)

    def details(self, prefix) -> list:
        """Alamat semua rincian satu variabel."""
        return list(self._index.get(tuple(prefix), ()))

    def _expand(self, addr, v, origin, spec, anchor, past=None, own=True):
        if not self._usable(addr, v, origin, spec):
            return None
        if anchor is not None and not isinstance(anchor[1], (int, float)):
            anchor = None
        try:
            k = self.book.factor(addr, v) if v.way not in ("kosong", "sisanya") else Fr(1)
            scope = CellScope(self, addr, v, origin, float(k), past, own) if v.way == "rumus" else None
            self._busy.append((self.scenario, addr))
            try:
                out = expand(v, self.years, 1 if k == 1 else float(k), None, anchor, self.book.first_year, scope)
            finally:
                self._busy.pop()
        except CycleError as e:
            self.errors[addr] = e
            self.report(WRONG, e.args[0], addr, origin)
            return None
        except (units.UnitError, SeriesError) as e:
            self.errors[addr] = e
            self.report(WRONG, e.args[0] if isinstance(e, FormulaError) else str(e), addr, origin)
            return None
        except OverflowError:
            self.report(WRONG, T("Nilainya terlalu besar. Periksa angka dan satuannya."), addr, origin)
            return None
        self._range(addr, spec, out, origin)
        return out

    def _assume(self, name, year):
        return self.number(Addr(ASSUMPTION, name, "nilai"), year)

    def number(self, a: Addr, year: int, unit="") -> float:
        """Nilai satu data di satu tahun, dalam `unit` atau dalam satuan yang tertulis di data itu. Untuk rujukan di rumus."""
        what = lambda: T(a.name) if a.kind == ASSUMPTION else J(": ", [a.name or T(PROJECT), T(a.var), *(x for x in (a.item, a.sub) if x)])
        if (self.scenario, a) in self._busy:
            ring = [*self._busy[self._busy.index((self.scenario, a)):], (self.scenario, a)]
            one = lambda s, x: T(x.name) if x.kind == ASSUMPTION else J(":", [x.name or T(PROJECT), T(x.var), *(i for i in (x.item, x.sub) if i)])
            many = len({s for s, _ in ring}) > 1
            raise CycleError(T("Rumusnya berputar, memakai dirinya sendiri: {0}.", J(" > ", [T("{0} ({1})", one(s, x), s) if many else one(s, x) for s, x in ring])))
        if SPEC[a.kind, a.var].form == "deret":
            s = self.series(a)
            x = None if s is None else s[max(self.years[0], min(int(year), self.years[-1]))]
        else:
            s = x = self.scalar(a)
        if s is None and isinstance(self.errors.get(a), CycleError):
            raise self.errors[a]
        if s is None:
            raise SeriesError(T("Asumsi '{0}' belum ada atau isinya bermasalah.", a.name) if a.kind == ASSUMPTION else T("{0} belum diisi, atau isinya bermasalah.", what()))
        if x is None:
            raise SeriesError(T("Asumsi '{0}' tidak berlaku di tahun {1}.", a.name, year) if a.kind == ASSUMPTION else T("{0} tidak berlaku di tahun {1}.", what(), year))
        if x == REST:
            raise SeriesError(T("{0} berisi 'sisanya', jadi belum berupa angka saat rumus dihitung.", what()))
        if a.kind == ASSUMPTION or a.var == "nilai kalor":
            return x
        if not unit:
            v, _ = self.book.find(self.scenario, a)
            unit = self.book.hint(a) if v.unit == "*" else v.unit
        try:
            k = self.book.factor(a, Value(unit=unit))
        except units.UnitError as e:
            raise SeriesError(e.args[0]) from None
        return x if k == 1 else x / float(k)

    def _range(self, addr, spec, out, origin):
        hi = spec.hi
        if addr.kind == LIMIT and addr.var in ("minimum", "maksimum"):
            t = self.book.limit(addr.name)
            if t and t.type.startswith("pangsa"):
                hi = 1.0
            if t and t.type not in EMISSION_TYPES and addr.var == "maksimum":
                spec = Var(spec.kind, spec.name, spec.unit, "", lo=0.0)
        for y, x in out.items():
            if not isinstance(x, (int, float)) or spec.lo <= x <= hi:
                continue
            when = T(" di {0}", y) if y else ""
            if 1 < hi < x:
                self.report(WRONG, T("Nilainya {0}{1}, paling tinggi {2}.", format(x, ".4g"), when, format(hi, "g")), addr, origin)
            elif hi <= 1:
                self.report(WRONG, T("Nilainya {0}%{1}, harus {2}% sampai {3}%.", format(100 * x, ".4g"), when, format(100 * spec.lo, "g"), format(100 * hi, "g")), addr, origin)
            else:
                self.report(WRONG, T("Nilainya {0}{1}, tidak boleh di bawah {2}.", format(x, ".4g"), when, format(spec.lo, "g")) if spec.lo in (0, 1, -1) else
                            T("Nilainya {0}{1}, harus lebih dari nol.", format(x, ".4g"), when), addr, origin)
            return

    def items(self, kind, name, var, item=None) -> list:
        """Rincian yang ada untuk satu variabel."""
        found = self._index.get((kind, name, var), ())
        return list(dict.fromkeys(a.item if item is None else a.sub for a in found if item in (None, a.item)))

    # ---- Menyusun model ---------------------------------------------------

    def build(self) -> tuple:
        """(Project, Plan atau None, masalah). Project None bila masalahnya menghalangi penyusunan."""
        b = self.book
        self._structure()
        if any(p.level == WRONG for p in self.problems):
            return None, None, self.problems
        techs = [self._tech(t) for t in b.techs]
        need = {k for t in techs for k in (*t.outputs, *t.inputs, *(k for m in t.mixes for k in m.options))}
        need |= {x.flow for x in b.limits if x.flow}
        suppliers = [y for x in b.suppliers if (y := self._supplier(x)) is not None]
        flows = []
        for f in b.flows:
            demand = self._get((FLOW, f.name, "permintaan"), 0.0)
            if f.name in need or any(demand.values() if isinstance(demand, dict) else [demand]):
                flows.append(self._flow(f, demand, techs, suppliers))
        if not any(any(x > 0 for x in (f.demand.values() if isinstance(f.demand, dict) else [f.demand])) for f in flows):
            self.report(WRONG, T("Belum ada permintaan. Isi variabel 'permintaan' pada minimal satu produk."),
                        Addr(FLOW, next((f.name for f in b.flows if f.kind == "produk"), ""), "permintaan"), BASE)
        limits = [y for x in b.limits if (y := self._limit(x)) is not None] + [y for t in b.techs for y in self._room(t)]
        kept = {f.name for f in flows}
        p = Project(b.name, b.base_year, b.end_year, flows, techs, limits, self._get((PROJECT, "", "harga karbon"), 0.0),
                    self.scalar((PROJECT, "", "harga karbon untuk Scope 2")) == "ya",
                    self.scalar((PROJECT, "", "diskonto sosial")) or 0.0, b.money, b.emission_unit, b.note,
                    [x for x in suppliers if x.flow in kept], self.scalar((PROJECT, "", "basis Scope 2 untuk harga karbon")) or "lokasi",
                    self._scope("cakupan gas"), self.scalar((PROJECT, "", "edisi GWP")) or DEFAULT_GWP, self._scope("gas untuk harga karbon"))
        self._gas_notes(p)
        if not any(x.level == WRONG for x in self.problems):
            try:
                validate(p)
            except DataError as e:                       # jaring pengaman terakhir dari mesin hitung
                for text in e.problems:
                    self.report(WRONG, text, _guess(text))
        plan = self._plan(p) if b.planned(self.scenario) else None
        wrong = any(x.level == WRONG for x in self.problems)
        return None if wrong else p, None if wrong else plan, self.problems

    def _scope(self, var) -> str:
        return SCOPES.get(self.scalar((PROJECT, "", var)), CO2)

    def _gas_notes(self, p):
        """Isian gas yang tidak akan dihitung, dan bahan bakar yang CH4 atau N2O-nya kosong."""
        here = lambda text, addr: self.report(LOOK, text, addr, BASE)
        burned = {}                                  # {aliran: teknologi yang membakarnya}
        for t in p.techs:
            for k in (*t.inputs, *(k for m in t.mixes for k in m.options)):
                burned.setdefault(k, []).append(t)
        if p.ghg == CO2E:
            for k, techs in burned.items():
                if not (getattr(self.book.flow(k), "fuel", "") or any(at(x, y) for x in (p.flow[k].ef_fossil, p.flow[k].ef_bio) for y in p.years)):
                    continue                         # listrik, uap, dan bahan yang tidak dibakar
                missing = [gas for gas, own in (("CH4", "ch4"), ("N2O", "n2o"))
                           if self.book.find(self.scenario, (FLOW, k, f"faktor emisi {gas}"))[1] == DEFAULT and not all(k in getattr(t, own) for t in techs)]
                if missing:
                    here(T("Faktor {0} belum diisi, jadi dihitung nol.", J(", ", missing)), Addr(FLOW, k, f"faktor emisi {missing[0]}"))
            return
        if any(t.gases or t.ch4 or t.n2o for t in p.techs):
            here(T("Faktor CH4, N2O, atau gas proses sudah diisi, tetapi cakupan gas masih CO2, jadi belum dihitung."), Addr(PROJECT, "", "cakupan gas"))
        if p.carbon_gas == CO2E:
            here(T("Harga karbon memilih CO2e, tetapi cakupan gas masih CO2, jadi hanya CO2 yang dikenai."), Addr(PROJECT, "", "gas untuk harga karbon"))
        for x in self.book.limits:
            if x.type in EMISSION_TYPES and x.gas == CO2E:
                here(T("Batas {0} memilih CO2e, tetapi cakupan gas masih CO2, jadi hanya CO2 yang dibatasi.", x.name), Addr(PROJECT, "", "cakupan gas"))

    def _get(self, addr, default=None):
        s = self.series(addr)
        if s is None:
            return default
        return default if all(x is None for x in s.values()) else s

    def _structure(self):
        b, bad = self.book, lambda text, addr=None, s=BASE: self.report(WRONG, text, addr, s)
        if not b.first_year <= b.base_year < b.end_year:
            bad(T("Urutan tahun harus: tahun data pertama, tahun dasar, lalu tahun akhir."))
        if not b.base_year < b.start_year <= b.end_year:
            bad(T("Tahun mulai skenario harus sesudah tahun dasar dan tidak melewati tahun akhir."))
        for what, unit, dim in (("uang", b.money, "uang"), ("emisi", b.emission_unit, "massa")):
            try:
                parts, _ = units.parse(unit, b.rates())
                if len(parts) != 1 or parts[0].dim != dim:
                    raise units.UnitError(T("'{0}' bukan satuan {1}.", unit, T(what)))
            except units.UnitError as e:
                bad(T("Satuan {0} proyek: {1}", T(what), str(e)))
        for label, objs in ((T("Aliran"), b.flows), (T("Teknologi"), b.techs), (T("Batas"), b.limits), (T("Skenario"), b.scenarios),
                            (T("Bahan bakar"), b.fuels), (T("Pemasok"), b.suppliers)):
            names = [x.name for x in objs]
            for n in sorted({n for n in names if names.count(n) > 1}):
                bad(T("{0} '{1}' ditulis lebih dari satu kali.", label, n))
            for n in names:
                if not n.strip() or n != n.strip() or ";" in n or n == BASE:
                    bad(T("Nama {0} '{1}' tidak boleh kosong, berawalan atau berakhiran spasi, memuat titik koma, atau '{2}'.", low(label), n, T(BASE)))
        for c in b.currencies:
            if not c.rate > 0:
                bad(T("Kurs {0} harus lebih dari nol.", c.code))
        for f in b.flows:
            here = Addr(FLOW, f.name, "")
            if f.kind not in FLOW_KINDS:
                bad(T("Jenis '{0}' tidak dikenal. Pilihannya: {1}.", T(f.kind), listed(FLOW_KINDS)), here)
            if f.fuel and all(x.name != f.fuel for x in b.fuels):
                bad(T("Bahan bakar acuan '{0}' tidak ada di Daftar bahan bakar.", f.fuel), here)
            try:
                units.dimension(f.unit)
            except units.UnitError as e:
                bad(str(e), here)
        for t in b.techs:
            here = Addr(TECH, t.name, "")
            if b.flow(t.output) is None:
                bad(T("Produk utama '{0}' belum ada di daftar Aliran.", t.output), here)
            if not t.process:
                bad(T("Proses belum diisi."), here)
            if t.capacity_unit:
                try:
                    cap = units.dimension(t.capacity_unit)
                    out = units.dimension(b.flow(t.output).unit) if b.flow(t.output) else cap
                    if cap != out and (out, cap) != ("energi", "daya"):
                        bad(T("Satuan kapasitas '{0}' tidak cocok dengan produk utamanya.", t.capacity_unit), here)
                except units.UnitError as e:
                    bad(str(e), here)
        for x in b.limits:
            self._limit_structure(x, bad)
        for x in b.suppliers:
            here = Addr(SUPPLIER, x.name, "")
            if x.kind not in SUPPLIER_TYPES:
                bad(T("Jenis pemasok '{0}' tidak dikenal. Pilihannya: {1}.", T(x.kind), listed(SUPPLIER_TYPES)), here)
            if b.flow(x.flow) is None:
                bad(T("Aliran '{0}' belum ada.", x.flow) if x.flow else T("Kolom Aliran belum diisi."), here)
            if b.tech(x.name) or x.name == PURCHASE:
                bad(T("Nama '{0}' sudah dipakai teknologi. Pakai nama lain supaya pangsanya tidak tertukar.", x.name), here)
        for s in self.chain:
            sc = b.scenario(s)
            if sc and sc.mode not in MODES:
                bad(T("Mode '{0}' tidak dikenal. Pilihannya: {1}.", T(sc.mode), listed(MODES)), None, s)
            if sc and sc.horizon not in HORIZONS:
                bad(T("Periode optimasi '{0}' tidak dikenal. Pilihannya: {1}.", sc.horizon, listed(HORIZONS)), None, s)
            for a in b.cells.get(s, {}):
                text = self.misplaced(a)
                if text:
                    bad(text, a, s)

    def _limit_structure(self, x, bad):
        b, here = self.book, Addr(LIMIT, x.name, "")
        if x.type not in LIMIT_TYPES:
            bad(T("Jenis batas '{0}' tidak dikenal. Pilihannya: {1}.", T(x.type), listed(LIMIT_TYPES)), here)
            return
        needs = LIMIT_TYPES[x.type][1]
        if "aliran" in needs and b.flow(x.flow) is None:
            bad(T("Aliran '{0}' belum ada.", x.flow) if x.flow else T("Kolom Aliran belum diisi."), here)
        if "teknologi" in needs and not x.techs:
            bad(T("Kolom Teknologi belum diisi."), here)
        for t in x.techs:
            if b.tech(t) is None and not (x.type == "pangsa teknologi" and (t == PURCHASE or (s := b.supplier(t)) and s.kind != "rec" and s.flow == x.flow)):
                bad(T("Teknologi '{0}' belum ada.", t), here)
        if x.basis not in BASES:
            bad(T("Basis Scope 2 '{0}' tidak dikenal. Pilihannya: {1}.", T(x.basis), listed(BASES)), here)
        if x.type == "retrofit" and len(x.techs) != 2:
            bad(T("Batas retrofit membutuhkan dua teknologi: asal; tujuan."), here)
        if x.type == "pangsa campuran" and (len(x.techs) != 1 or not x.mix):
            bad(T("Batas pangsa campuran membutuhkan satu teknologi dan nama campurannya."), here)
        if x.type == BUDGET:
            total = self._get(Addr(LIMIT, x.name, "maksimum"))
            if isinstance(total, dict) and len({v for v in total.values() if v is not None}) > 1:
                bad(T("Anggaran karbon diisi satu angka untuk semua tahunnya, bukan angka per tahun."), Addr(LIMIT, x.name, "maksimum"))

    def misplaced(self, a) -> str | None:
        """Alasan sebuah alamat tidak sah, atau None."""
        b, spec = self.book, SPEC.get((a.kind, a.var))
        if a.kind not in KINDS:
            return T("Objek '{0}' tidak dikenal. Pilihannya: {1}.", a.kind, listed(KINDS))
        if spec is None:
            return T("Variabel '{0}' tidak ada untuk {1}. Lihat daftar isian.", T(a.var), T(a.kind))
        if a.kind == FLOW and b.flow(a.name) is None:
            return T("Aliran '{0}' belum ada di daftar Aliran.", a.name)
        if a.kind == TECH and b.tech(a.name) is None:
            return T("Teknologi '{0}' belum ada di daftar Teknologi.", a.name)
        if a.kind == LIMIT:
            x = b.limit(a.name)
            if x is None:
                return T("Batas '{0}' belum ada di daftar Batas.", a.name)
            if x.type in LIMIT_TYPES and a.var not in LIMIT_TYPES[x.type][2]:
                return T("Batas {0} tidak memakai '{1}'.", T(x.type), T(a.var))
        if a.kind == SUPPLIER:
            x = b.supplier(a.name)
            if x is None:
                return T("Pemasok '{0}' belum ada di daftar Pemasok.", a.name)
            if x.kind in SUPPLIER_TYPES and a.var not in SUPPLIER_TYPES[x.kind][2]:
                return T("Pemasok berjenis {0} tidak memakai '{1}'.", low(SUPPLIER_TYPES[x.kind][0]), T(a.var))
        if a.kind == ASSUMPTION and not a.name:
            return T("Nama asumsi belum diisi.")
        for what, x, col in ((spec.item, a.item, T("Rincian")), (spec.sub, a.sub, T("Rincian 2"))):
            if what and not x:
                return T("Kolom {0} harus berisi {1}.", col, T(what))
            if x and not what:
                return T("Kolom {0} harus kosong untuk '{1}'.", col, T(a.var))
            if what == "aliran" and b.flow(x) is None:
                return T("Aliran '{0}' belum ada di daftar Aliran.", x)
            if what == "teknologi" and (b.tech(x) is None or x == a.name):
                return T("Teknologi asal '{0}' tidak sah.", x)
            if what == "gas" and x not in GASES:
                return T("Gas '{0}' tidak dikenal. Pilihannya: {1}.", x, ", ".join(GASES))
            if what == "tahun" and not x.isdigit():
                return T("Kolom Rincian harus berisi tahun pasang.")
            if what == "tahun" and int(x) > b.base_year:
                return T("Tahun pasang {0} sesudah tahun dasar {1}. Kapasitas baru dihitung oleh model.", x, b.base_year)
            if what == "pemasok" and x != PURCHASE and not (b.tech(x) and b.tech(x).output == a.name) and not ((s := b.supplier(x)) and s.flow == a.name and s.kind != "rec"):
                return T("'{0}' bukan pemasok utama {1}. Isi nama teknologi, atau {2}.", x, a.name, PURCHASE)
        return None

    def _power(self, kind, name, unit) -> dict:
        """Biaya beban dan daya. Kosong bila tidak diisi, sehingga persoalannya sama dengan v1.0."""
        at_ = lambda var: Addr(kind, name, var)
        got = dict(charge=self._get(at_("biaya beban"), 0.0), connected=self._get(at_("daya tersambung"), 0.0), power_max=self._get(at_("batas daya")))
        some = lambda s: any(x for x in (s.values() if isinstance(s, dict) else [s]))
        if not some(got["charge"]) and got["power_max"] is None:
            return {}
        try:
            per = float(units.factor("MWh", [units.Slot(unit)])) * 8760          # aliran per MW setahun pada beban penuh
        except units.UnitError:
            self.report(WRONG, T("Biaya beban dan batas daya hanya berlaku untuk aliran bersatuan energi."), at_("biaya beban"), BASE)
            return {}
        if self.book.find(self.scenario, at_("faktor beban"))[1] == DEFAULT:
            self.report(LOOK, T("Faktor beban belum diisi, jadi dihitung 100%: daya tersambungnya serendah mungkin."), at_("faktor beban"), BASE)
        load = self._get(at_("faktor beban"), 1.0)
        return {k: _flat(v) for k, v in got.items()} | dict(load=_flat({y: per * x for y, x in load.items()} if isinstance(load, dict) else per * load))

    def _whole(self, addr, s) -> bool:
        """Harga harus ada di semua tahun."""
        if s is not None and isinstance(s, dict) and any(x is None for x in s.values()):
            self.report(WRONG, T("Harga harus berlaku di semua tahun. Untuk pemasok yang baru ada nanti, isi tahun mulainya."), addr, self.book.find(self.scenario, addr)[1])
            return False
        return s is not None

    def _supplier(self, x):
        at_ = lambda var: Addr(SUPPLIER, x.name, var)
        used, g = SUPPLIER_TYPES[x.kind][2], lambda var, d=None: self._get(at_(var), d) if var in SUPPLIER_TYPES[x.kind][2] else d
        price = g("harga")
        if price is None and not any(p.addr == at_("harga") for p in self.problems):
            self.report(LOOK, T("Harga belum diisi, jadi pemasok ini belum dipakai. Isi 0 bila memang gratis."), at_("harga"), BASE)
        if not self._whole(at_("harga"), price):
            return None
        return Supplier(x.name, x.flow, x.kind, price, g("pajak energi", 0.0), g("faktor emisi Scope 2"), g("faktor emisi Scope 2 pasar"), g("volume minimum"), g("volume maksimum"),
                        self.scalar(at_("tahun mulai")), self.scalar(at_("tahun selesai")), **(self._power(SUPPLIER, x.name, self.book.flow(x.flow).unit) if "biaya beban" in used else {}))

    def _room(self, t) -> list:
        """Batas yang diisi langsung di teknologinya: kapasitas, luas, dan pangsa pasokan."""
        A, out = lambda var: Addr(TECH, t.name, var), []
        most, area, need, share = (self._get(A(v)) for v in ("kapasitas maksimum", "luas tersedia", "kebutuhan luas", "pangsa pasokan maksimum"))
        if (area is None) != (need is None):
            self.report(LOOK, T("Luas tersedia dan kebutuhan luas harus diisi keduanya. Sekarang kapasitasnya belum dibatasi luas."), A("luas tersedia" if area is None else "kebutuhan luas"), BASE)
        elif area is not None:
            if any(x is not None and x <= 0 for x in need.values()):
                self.report(WRONG, T("Kebutuhan luas harus lebih dari nol."), A("kebutuhan luas"))
            else:
                room = {y: None if x is None or need[y] is None else x / need[y] for y, x in area.items()}
                most = room if most is None else {y: min((x for x in (most[y], room[y]) if x is not None), default=None) for y in room}
        if most is not None:
            out.append(StockLimit(T("Kapasitas maksimum {0}", t.name), [t.name], None, most))
        if share is not None:
            out.append(ShareLimit(T("Pangsa pasokan {0}", t.name), t.output, [t.name], None, share))
        return out

    def _flow(self, f, demand, techs, suppliers=()):
        at_ = lambda var: Addr(FLOW, f.name, var)
        price = self._get(at_("harga"))
        if price is not None and isinstance(price, dict) and any(x is None for x in price.values()):
            self.report(WRONG, T("Harga harus berlaku di semua tahun. Bila pasokan baru tersedia nanti, pakai batas pasokan 0."),
                        at_("harga"), self.book.find(self.scenario, at_("harga"))[1])
        makers = [t.name for t in techs if f.name in t.outputs] + [s.name for s in suppliers if s.flow == f.name and s.kind != "rec"]
        if price is None and not makers and not any(p.addr == at_("harga") for p in self.problems):
            self.report(WRONG, T("Belum punya pemasok. Isi harga beli, atau tambahkan teknologi yang menghasilkannya."), at_("harga"), BASE)
        if f.kind == "energi" and price is not None:
            got = [self.book.find(self.scenario, at_(v))[1] for v in ("faktor emisi fosil", "faktor emisi biogenik", "faktor emisi Scope 2")]
            if all(o == DEFAULT for o in got):
                self.report(LOOK, T("Faktor emisi belum diisi, jadi emisinya dihitung nol."), at_("faktor emisi fosil"), BASE)
            fuel = next((x for x in self.book.fuels if x.name == f.fuel), None)
            if fuel and fuel.ef_fossil == 0 and fuel.ef_bio is None and got[1] == DEFAULT:
                self.report(LOOK, T("Faktor CO2 biogenik belum ada di daftar bahan bakar, jadi CO2 biogeniknya dihitung nol."),
                            at_("faktor emisi biogenik"), BASE)
        g = lambda var, d=0.0: self._get(at_(var), d)
        return Flow(f.name, f.unit, f.kind, price, g("pajak energi"), g("faktor emisi fosil"), g("faktor emisi biogenik"),
                    g("faktor emisi Scope 2"), demand, g("tingkat pasokan", 1.0), g("faktor emisi Scope 2 pasar", None), ef_ch4=g("faktor emisi CH4"),
                    ef_n2o=g("faktor emisi N2O"), **self._power(FLOW, f.name, f.unit))

    def _tech(self, t):
        b, n = self.book, t.name
        A = lambda var, item="", sub="": Addr(TECH, n, var, item, sub)
        g = lambda var, d=0.0, item="", sub="": self._get(A(var, item, sub), d)
        for var in ("investasi", "biaya operasi", "umur", "tingkat diskonto"):
            if self.book.find(self.scenario, A(var))[1] == DEFAULT:
                if var == "investasi" and self.scalar(A("boleh dibangun")) == "tidak":
                    continue
                d = SPEC[TECH, var].default
                self.report(LOOK, T("Belum diisi; dipakai nilai bawaan {0}{1}.", format(d.number, "g"), "" if d.unit == "*" else T(" {0}", Unit(d.unit))), A(var), BASE)
        outputs = {k: g("hasil", 0.0, k) for k in dict.fromkeys([t.output] + self.items(TECH, n, "hasil"))}
        inputs = {k: self._calibrated(k, g("pemakaian", 0.0, k)) for k in self.items(TECH, n, "pemakaian")}
        for k in self.items(TECH, n, "efisiensi"):
            s = self._get(A("efisiensi", k))
            if s is None:
                continue
            here, used, made = A("efisiensi", k), b.energy(k), b.energy(t.output)
            if k in inputs:
                self.report(WRONG, T("Pemakaian {0} sudah diisi. Pakai salah satu: pemakaian atau efisiensi.", k), here, b.find(self.scenario, here)[1])
            elif not used or not made:
                self.report(WRONG, T("Efisiensi {0} belum bisa dihitung, karena {1} tidak bersatuan energi dan nilai kalornya kosong. Isi nilai kalornya, atau pakai pemakaian.", k,
                                     t.output if not made else k), here, b.find(self.scenario, here)[1])
            else:
                inputs[k] = self._calibrated(k, {y: None if x is None or x <= 0 else made / used / x for y, x in s.items()})
        mixes = []
        for m in dict.fromkeys(self.items(TECH, n, "kebutuhan campuran") + self.items(TECH, n, "pilihan campuran")):
            opts = {k: self._calibrated(k, g("pilihan campuran", 0.0, m, k)) for k in self.items(TECH, n, "pilihan campuran", m)}
            if not opts:
                self.report(WRONG, T("Campuran '{0}' belum punya pilihan bahan bakar.", m), A("pilihan campuran", m), BASE)
            elif self._get(A("kebutuhan campuran", m)) is None:
                self.report(WRONG, T("Kebutuhan campuran '{0}' belum diisi.", m), A("kebutuhan campuran", m), BASE)
            mixes.append(Mix(m, g("kebutuhan campuran", 0.0, m), opts))
        if not inputs and not mixes and not t.supply and not any(x["teknologi"] == n for x in b.lct):      # PLTS dan sejenisnya memang tanpa masukan
            self.report(LOOK, T("Teknologi ini tidak memakai energi atau bahan apa pun."), A("pemakaian"), BASE)
        feed = {k: g("porsi bahan baku", 0.0, k) for k in self.items(TECH, n, "porsi bahan baku")}
        retro = [Retrofit(s, g("biaya retrofit", 0.0, s), g("subsidi retrofit", 0.0, s), self.scalar(A("umur cicilan retrofit", s)))
                 for s in self.items(TECH, n, "biaya retrofit") if self._get(A("biaya retrofit", s)) is not None]
        stock = {int(y): self.scalar(A("kapasitas awal", y)) for y in self.items(TECH, n, "kapasitas awal")}
        vals = dict(process_co2=g("CO2 proses"), capture=g("tingkat penangkapan"), invest=g("investasi"),
                    subsidy=g("subsidi investasi"), opex=g("biaya operasi"), opex_subsidy=g("subsidi operasi"),
                    rate=g("tingkat operasi", 1.0), op_saving=g("penghematan operasi"), life=self.scalar(A("umur")),
                    discount=self.scalar(A("tingkat diskonto")), beta=self.scalar(A("bentuk Weibull")),
                    buildable=self.scalar(A("boleh dibangun")) == "ya", retirement=self.scalar(A("cara pensiun")),
                    install=g("investasi pemasangan"), infra=g("investasi infrastruktur"), fixed=g("biaya operasi tetap"),
                    fixed_share=g("biaya operasi tetap dari investasi"), lead=self.scalar(A("masa bangun")), learning=self.scalar(A("penurunan investasi")),
                    dismantle=g("biaya pembongkaran"), salvage=g("nilai sisa"), available=g("faktor ketersediaan", 1.0), least=g("beban minimum"),
                    aging=self.scalar(A("penurunan kinerja")), start=self.scalar(A("tahun tersedia")), replace=self.scalar(A("cara pergantian")),
                    extend_cost=g("biaya perpanjangan"), extend_years=self.scalar(A("lama perpanjangan")))
        if (full := b.full_load(t)) and max(vals["rate"].values() if isinstance(vals["rate"], dict) else [vals["rate"] or 0]) > full * (1 + 1e-9):
            self.report(LOOK, T("Tingkat operasinya lebih dari 100%, padahal setahun hanya 8.760 jam."), A("tingkat operasi"), b.find(self.scenario, A("tingkat operasi"))[1])
        usual = dict(life=20, discount=0.1, beta=3.0, retirement="umur", lead=0, learning=0.0, aging=0.0, replace="alami", extend_years=10)
        vals |= {k: d for k, d in usual.items() if vals[k] is None}
        vals = {k: _flat(v) for k, v in vals.items()}
        self.scalar(A("TRL"))                            # dibaca hanya supaya isian yang salah ketahuan
        stock = {y: c for y, c in stock.items() if c is not None}
        other = lambda var: {k: _flat(s) for k in self.items(TECH, n, var) if (s := self._get(A(var, k))) is not None}
        return Technology(n, t.process, t.output, outputs, inputs, feed, mixes, existing=stock, retrofits=retro,
                          ch4=other("faktor CH4 pembakaran"), n2o=other("faktor N2O pembakaran"), gases=other("gas proses"), **vals)

    def _calibrated(self, flow, use):
        """H-06: pemakaian dikalikan faktor kalibrasi alirannya."""
        k = self.scalar((FLOW, flow, "faktor kalibrasi"))
        if k in (None, 1.0):
            return use
        return {y: None if x is None else k * x for y, x in use.items()} if isinstance(use, dict) else k * use

    def _limit(self, x):
        g = lambda var: self._get(Addr(LIMIT, x.name, var))
        lo, hi = (g(v) if v in LIMIT_TYPES[x.type][2] else None for v in ("minimum", "maksimum"))
        if x.type == "pembangunan":
            glo, ghi = g("laju minimum"), g("laju maksimum")
            if lo is hi is glo is ghi is None:
                return None
            return BuildLimit(x.name, list(x.techs), lo, hi, glo, ghi, self.scalar((LIMIT, x.name, "dasar laju")) or 0.0)
        if lo is None and hi is None:
            return None                                  # tidak berlaku di skenario ini
        if x.type == "pangsa teknologi":
            return ShareLimit(x.name, x.flow, list(x.techs), lo, hi)
        if x.type == "pangsa campuran":
            return MixLimit(x.name, x.techs[0], x.mix, x.flow, lo, hi)
        if x.type == "stok":
            return StockLimit(x.name, list(x.techs), lo, hi)
        if x.type == "pasokan":
            return SupplyLimit(x.name, x.flow, lo, hi)
        if x.type == "emisi":
            return EmissionLimit(x.name, hi, list(x.processes) or None, x.scope2, x.basis, x.gas)
        if x.type == BUDGET:
            total = next((v for v in hi.values() if v is not None), None) if isinstance(hi, dict) else hi
            return None if total is None else EmissionBudget(x.name, float(total), x.first, x.last, list(x.processes) or None, x.scope2, x.basis, x.gas)
        return RetrofitLimit(x.name, x.techs[0], x.techs[1], hi)

    # ---- Accounting -------------------------------------------------------

    def _plan(self, p):
        plan, years, mine = Plan(), p.years, lambda kind, name: self.book.planned(self.scenario, kind, name)
        for s in p.suppliers:
            if s.kind == "rec" and mine(SUPPLIER, s.name):
                got = self._get(Addr(SUPPLIER, s.name, "rencana pembelian"), {})
                plan.rec[s.name] = {y: got.get(y) or 0.0 for y in years}
        for f in p.flows:
            names = p.sellers(f.name)
            if len(names) > 1 and mine(FLOW, f.name):
                sh = self._shares(T("Pangsa pemasok {0}", f.name), {n: Addr(FLOW, f.name, "pangsa", n) for n in names}, years)
                if sh:
                    plan.shares[f.name] = sh
        for t in (t for t in p.techs if mine(TECH, t.name)):
            for m in t.mixes:
                if len(m.options) > 1:
                    sh = self._shares(T("Pangsa campuran {0}", m.name),
                                      {k: Addr(TECH, t.name, "pangsa campuran", m.name, k) for k in m.options}, years)
                    if sh:
                        plan.mixes[t.name, m.name] = sh
            got = self._get(Addr(TECH, t.name, "rencana pembangunan"), {})
            if any(got.get(y) for y in years):
                plan.builds[t.name] = {y: got[y] for y in years if got[y]}
            for src in self.items(TECH, t.name, "rencana retrofit"):
                got = self._get(Addr(TECH, t.name, "rencana retrofit", src), {})
                if all(r.source != src for r in t.retrofits):
                    self.report(WRONG, T("Retrofit dari '{0}' belum tersedia. Isi dulu biaya retrofitnya.", src),
                                Addr(TECH, t.name, "rencana retrofit", src))
                elif any(got.get(y) for y in years):
                    plan.retrofits[src, t.name] = {y: got[y] for y in years if got[y]}
            for var, way, into in (("rencana pensiun dini", "dini", plan.early), ("rencana perpanjangan", "perpanjang", plan.longer)):
                got = self._get(Addr(TECH, t.name, var), {}) if t.replace == way else {}
                if any(got.get(y) for y in years):
                    into[t.name] = {y: got[y] for y in years if got[y]}
        d = next((s.detail for n in self.chain if (s := self.book.scenario(n)) and s.detail), None)
        if d:
            self._detail(plan, d)
        return plan

    def _shares(self, label, addrs, years):
        """Pangsa setiap tahun sebagai angka; "sisanya" dihitung di sini supaya boleh berbeda antartahun."""
        got = {n: self._get(a) for n, a in addrs.items()}
        first = next(iter(addrs.values()))
        if any(p.level == WRONG and p.addr in addrs.values() for p in self.problems):
            return None
        if all(s is None for s in got.values()):
            self.report(WRONG, T("{0} belum diisi, padahal pilihannya lebih dari satu: {1}.", label, ', '.join(addrs)), first)
            return None
        out = {n: {} for n in addrs}
        for y in years:
            row = {n: (s[y] if s else None) for n, s in got.items()}
            rest = [n for n, x in row.items() if x == REST]
            total = sum(x for x in row.values() if isinstance(x, (int, float)))
            if all(x is None for x in row.values()):
                self.report(WRONG, T("{0} belum diisi untuk {1}. Tahun historis diisi di Data dasar.", label, y), first)
                return None
            if len(rest) > 1:
                self.report(WRONG, T("{0}, {1}: hanya satu yang boleh 'sisanya'.", label, y), addrs[rest[1]])
                return None
            if total > 1 + 1e-6 or (not rest and abs(total - 1) > 1e-6):
                hint = T("sudah {0}%", format(100 * total, ".4g")) if rest else T("berjumlah {0}%, harus 100%", format(100 * total, ".4g"))
                self.report(WRONG, T("{0}, {1}: {2}.", label, y, hint), first)
                return None
            for n, x in row.items():
                out[n][y] = max(0.0, 1.0 - total) if x == REST else (x or 0.0)
        return out

    @staticmethod
    def _detail(plan, d):
        """Rincian per angkatan dari salinan optimasi. Bagian yang sudah diubah pengguna tidak dipakai."""
        plan.vintages = {(t, y): {_unpack(r, 1): r[3] for r in rows} for t, y, rows in d["vintages"]}
        plan.state_mix = {(_unpack(r, 3), r[3], r[4]): dict(r[5]) for r in d["state_mix"]}
        for k, y, v in d["surplus"]:
            plan.surplus.setdefault(k, {})[y] = v
        for t, m, k, y, v in d["mixes"]:
            plan.copied_mixes.setdefault((t, m), {}).setdefault(k, {})[y] = v

        def spread(plans, key, y, rows, own):
            want, total = plans.get(key, {}).pop(y, 0.0), sum(r[3] for r in rows)
            for r in rows:
                if want > 0:
                    plans.setdefault(own(_unpack(r, 1)), {})[y] = r[3] if abs(want - total) <= 1e-12 * total else want * r[3] / total
        for a, b, y, rows in d["retrofits"]:
            spread(plan.retrofits, (a, b), y, rows, lambda s, b=b: (s, b))
        for plans, part in ((plan.early, "early"), (plan.longer, "longer")):
            for t, y, rows in d.get(part, ()):
                spread(plans, t, y, rows, lambda s: s)


def _guess(text) -> Addr | None:
    """Letak objek dari pesan mesin hitung, misalnya "Teknologi 'Kiln', hasil ..."."""
    for kind in (FLOW, TECH, LIMIT, SUPPLIER):
        if text.startswith(f"{kind} '"):
            return Addr(kind, text.split("'")[1], "")
    return None


def assumptions_used(book: Book, name: str) -> list:
    """Semua data yang rumusnya memakai sebuah asumsi."""
    return users(book, ASSUMPTION, name)


def users(book: Book, kind: str, name: str) -> list:
    """Semua data yang rumusnya menyebut sebuah cabang."""
    return [(s, a) for s, cells in book.cells.items() for a, v in cells.items()
            if v.way == "rumus" and name.casefold() in v.text.casefold() and any((kind, name) == x[:2] or name in x[3:] for x in references.used(book, a, v.text))]


__all__ = ["ACCOUNT", "BASE", "Book", "HORIZONS", "PERIOD", "YEARLY", "Currency", "FREE_DEMAND", "FREE_SUPPLY", "FlowInfo", "Fuel", "LimitInfo", "MODES", "OPTIMIZE", "Problem", "Scenario",
           "SupplierInfo", "TechInfo", "UserVar", "View", "assumptions_used", "compile_formula"]


from . import plants                     # di bawah karena plants memakai Book
