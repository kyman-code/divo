"""Analisis dari hasil yang tersimpan: neraca (R-03), Sankey (R-09), biaya-manfaat (R-08), alasan pilihan
teknologi (R-06), kurva biaya abatement (H-07), dan kalibrasi (H-06).

Semua fungsi menerima `Model`, yaitu satu hasil beserta salinan datanya, sehingga hasil lama tetap terbaca
walaupun proyeknya sudah berubah. Tidak ada yang mengubah hasil atau data. Rumusnya di docs/id/analysis.md.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from types import SimpleNamespace

import numpy as np

from .bahasa import J, Num, T, rowname
from .bahasa import Unit as UnitName      # `Unit` di bawah adalah biaya per satuan, bukan nama satuan
from . import plants, units
from .book import ACCOUNT, BASE, View
from .gases import CO2E, co2e_unit
from .model import PURCHASE, DataError, EmissionBudget, EmissionLimit, MixLimit, ShareLimit, State, StockLimit, at
from .physics import added, buys, coef, crf, fixed_cost, net_co2, other_gases, pay_factor, unit_invest
from .schema import EMISSION_TYPES, FLOW, PROJECT, SUPPLIER, TECH
from .store import Run, from_dict

ENERGY, MASS = "TJ", "kt"
TINY = 1e-9


# ---- Satu hasil beserta datanya --------------------------------------------

class _Key:
    """Pembungkus supaya satu hasil bisa menjadi kunci ingatan sementara."""
    def __init__(self, run):
        self.run, self.id = run, (run.data_hash, run.time, run.scenario, run.id, run.plant)

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, o):
        return self.id == o.id


@lru_cache(maxsize=32)
def _model(key):
    return Model(key.run)


def model(run: Run) -> T("Model"):
    return _model(_Key(run))


def _money(book) -> tuple:
    (m,), _ = units.parse(book.money, book.rates())
    return m.text, m.factor / next((r for c, r in book.rates().items() if c.casefold() == m.text.casefold()), 1)


def _co2(book):
    (e,), _ = units.parse(book.emission_unit)
    return e.factor / 1000


def per_ton_factor(book) -> float:
    """Pengali dari (uang proyek per satuan emisi proyek) ke uang per ton."""
    return float(_money(book)[1] / _co2(book))


class Model:
    def __init__(self, run: Run):
        self.run, self.scenario, self.tables = run, run.scenario, run.result["tables"]
        self.book = from_dict(run.snapshot)
        if run.plant:
            self.book = self.book.for_plant(run.plant)
        self.years = [r["tahun"] for r in self.tables["biaya"]]
        self._p = self._plan = None
        self._rows, self._peak = {}, None

    @property
    def p(self):
        if self._p is None:
            if self.book.plants:                          # hasil total: permintaan semua pabrik dijumlahkan
                (self._p, self._plan), problems = plants.total_model(self.book, self.scenario), []
            else:
                self._p, self._plan, problems = View(self.book, self.scenario).build()
            if self._p is None:
                raise DataError([T("Data hasil '{0}' tidak bisa dibaca lagi. Hitung ulang skenario ini.", self.scenario)] + problems[:3])
        return self._p

    @property
    def plan(self):
        return self.p and self._plan

    @property
    def accounting(self) -> bool:
        return self.run.mode == ACCOUNT

    def rows(self, table, year) -> list:
        if table not in self._rows:
            by = self._rows[table] = defaultdict(list)
            for r in self.tables[table]:
                by[r["tahun"]].append(r)
        return self._rows[table][year]

    def purchases(self, year, flow=None) -> list:
        """Pembelian dari setiap pemasok. Hasil sebelum v1.1 hanya mengenal satu pemasok untuk setiap aliran."""
        if "pembelian" in self.tables:
            return [r for r in self.rows("pembelian", year) if flow in (None, r["aliran"])]
        out = []
        for r in self.rows("neraca", year):
            f = self.p.flow.get(r["aliran"])
            if flow in (None, r["aliran"]) and f and f.price is not None:
                loc = r["beli"] * at(f.ef_scope2, year)
                out.append(dict(tahun=year, pemasok=PURCHASE, aliran=f.name, jenis="beli", jumlah=r["beli"], belanja=r["beli"] * at(f.price, year), pajak=r["beli"] * at(f.tax, year),
                                daya=0.0, biaya_beban=0.0, scope2=loc, scope2_pasar=loc))
        return out

    def year(self, year) -> int:
        """Tahun yang ada di hasil ini dan paling dekat dengan yang diminta."""
        want = year if isinstance(year, (int, float)) and year else self.years[-1]
        return min(self.years, key=lambda y: abs(y - want))

    def to(self, flow, unit) -> float | None:
        """Pengali satuan aliran ke `unit`; memakai nilai kalor untuk mengubah massa menjadi energi."""
        try:
            return float(units.factor(self.book.flow(flow).unit, [units.Slot(unit, 1, flow.casefold(), self.book.heat(flow))]))
        except units.UnitError:
            return None

    def trace(self, flow) -> float:
        """Jumlah yang dianggap sisa pembulatan: sepermiliar pasokan terbesar aliran ini. Tidak bergantung pada satuan."""
        if self._peak is None:
            self._peak = defaultdict(float)
            for r in self.tables["neraca"]:
                self._peak[r["aliran"]] = max(self._peak[r["aliran"]], r["produksi"] + r["beli"], r["pakai"], r["permintaan"])
        return TINY * self._peak[flow]

    def dim(self, flow) -> str:
        return units.dimension(self.book.flow(flow).unit)

    @property
    def energy(self) -> dict:
        """{aliran: pengali ke TJ} untuk aliran yang satuannya bisa diubah menjadi energi."""
        return {f.name: k for f in self.book.flows if (k := self.to(f.name, ENERGY)) is not None}

    # ---- Satuan yang enak dibaca: USD/t, t CO2/t, USD/t CO2

    def _money(self) -> tuple:
        return _money(self.book)

    def _co2(self):
        return _co2(self.book)

    def _nice(self, flow) -> tuple:
        """(satuan kecil, pengali dari satuan model)."""
        (f,), _ = units.parse(self.book.flow(flow).unit)
        nice = {"massa": "t", "volume": "m3", "jumlah": "unit", "daya": "MW"}.get(f.dim) or ("MWh" if f.text.endswith("Wh") else "GJ")
        return nice, f.factor / units.UNITS[nice][1]

    def gas_word(self) -> str:
        return "CO2e" if self.p.ghg == CO2E else "CO2"

    def emission_unit(self) -> str:
        return co2e_unit(self.book.emission_unit) if self.p.ghg == CO2E else self.book.emission_unit

    def per_ton(self) -> tuple:
        """(pengali, satuan) untuk biaya per ton CO2."""
        text, m = self._money()
        return float(m / self._co2()), f"{text}/t {self.gas_word()}"

    def per_unit(self, flow) -> tuple:
        """(pengali, satuan) untuk biaya per satuan produk."""
        (text, m), (nice, f) = self._money(), self._nice(flow)
        return float(m / f), f"{text}/{nice}"

    def co2_per_unit(self, flow) -> tuple:
        nice, f = self._nice(flow)
        return float(self._co2() / f), f"t {self.gas_word()}/{nice}"


# ---- R-03: neraca -----------------------------------------------------------

@dataclass
class Balance:
    """Satu aliran di satu tahun. Total masuk selalu sama dengan total keluar."""
    flow: str
    unit: str
    factor: float
    bought: float = 0.0
    sellers: dict = field(default_factory=dict)     # {pemasok: jumlah}, jumlahnya sama dengan `bought`
    made: dict = field(default_factory=dict)        # {proses: hasil sebelum hilang di penyaluran}
    short: float = 0.0
    used: dict = field(default_factory=dict)        # {proses: pemakaian}
    lost: float = 0.0
    demand: float = 0.0
    surplus: float = 0.0

    @property
    def supply(self):
        return self.bought + sum(self.made.values()) + self.short

    @property
    def use(self):
        return sum(self.used.values()) + self.lost + self.demand + self.surplus


def groups(m: Model) -> dict:
    """{"energi": [...], "bahan": [...]}: aliran bersatuan energi atau berjenis energi, dan sisanya."""
    out = {"energi": [], "bahan": []}
    for f in m.book.flows:
        out["energi" if f.kind == "energi" or m.dim(f.name) == "energi" else "bahan"].append(f.name)
    return out


def balance(m: Model, year: int, group="energi", detail="proses") -> list:
    """Neraca setiap aliran. Energi dalam TJ bila bisa diubah; bahan dalam satuannya sendiri."""
    unit = {}
    for k in groups(m)[group]:
        f = m.to(k, ENERGY) if group == "energi" else None
        unit[k] = (m.book.flow(k).unit, 1.0) if f is None else (ENERGY, f)
    out = {r["aliran"]: Balance(r["aliran"], *unit[r["aliran"]]) for r in m.rows("neraca", year) if r["aliran"] in unit}
    for r in m.rows("aliran_teknologi", year):
        if r["aliran"] in out and r["jumlah"]:
            b = out[r["aliran"]]
            side = b.made if r["arah"] == "hasil" else b.used
            side[r[detail]] = side.get(r[detail], 0.0) + r["jumlah"] * b.factor
    for r in m.rows("neraca", year):
        if r["aliran"] in out:
            b = out[r["aliran"]]
            tidy = lambda v: v if abs(v) > m.trace(r["aliran"]) else 0.0      # sisa pembulatan solver
            b.bought, b.short, b.demand, b.surplus = (tidy(r[c]) * b.factor for c in ("beli", "kekurangan", "permintaan", "kelebihan"))
            b.sellers = {x["pemasok"]: tidy(x["jumlah"]) * b.factor for x in m.purchases(year, r["aliran"]) if x["jenis"] != "rec" and tidy(x["jumlah"])}
            b.lost = tidy(sum(b.made.values()) / b.factor - r["produksi"]) * b.factor       # hilang di penyaluran, dari tingkat pasokan
    return [b for b in out.values() if max(b.supply, b.use) > m.trace(b.flow) * b.factor]


# ---- R-09: Sankey -----------------------------------------------------------

LOST = {"energi": T("Terpakai dan hilang di proses"), "bahan": T("Hilang di proses")}


def sankey(m: Model, year: int, group="energi", detail="proses") -> dict:
    """Simpul dan aliran untuk diagram Sankey. Jumlahnya diambil langsung dari `balance`."""
    want, nodes, links, skipped = ENERGY if group == "energi" else MASS, {}, [], []

    def node(key, name, kind):
        nodes.setdefault(key, dict(id=key, name=name, kind=kind))
        return key

    def link(a, b, v, flow):
        if v > 0:
            links.append(dict(a=a, b=b, v=v, flow=flow))

    into, out = defaultdict(float), defaultdict(float)
    for x in balance(m, year, group, detail):
        k = 1.0 if x.unit == want else m.to(x.flow, want)
        if k is None or (group == "bahan" and m.dim(x.flow) != "massa"):
            skipped.append(x.flow)
            continue
        kind = m.book.flow(x.flow).kind
        me = node(f"aliran:{x.flow}", x.flow, kind)
        others = {n: v for n, v in x.sellers.items() if n != PURCHASE}
        if (x.made or others) and x.bought - sum(others.values()) > TINY * x.bought:
            link(node(f"beli:{x.flow}", T("{0} dibeli", x.flow), "beli"), me, (x.bought - sum(others.values())) * k, x.flow)
        for n, v in others.items():
            link(node(f"pemasok:{n}", n, "beli"), me, v * k, x.flow)
        for p, v in x.made.items():
            link(node(f"proses:{p}", p, "proses"), me, v * k, x.flow)
            out[p] += v * k
        if x.short:
            link(node("kurang", T("Kekurangan"), "kurang"), me, x.short * k, x.flow)
        for p, v in x.used.items():
            link(me, node(f"proses:{p}", p, "proses"), v * k, x.flow)
            into[p] += v * k
        if x.lost:
            link(me, node("salur", T("Hilang di penyaluran"), "hilang"), x.lost * k, x.flow)
        if x.demand and (x.used or x.lost or x.surplus):     # produk yang hanya dijual cukup menjadi ujung diagram
            link(me, node(f"minta:{x.flow}", T("{0} terjual", x.flow), "produk"), x.demand * k, x.flow)
        if x.surplus:
            link(me, node("lebih", T("Kelebihan"), "hilang"), x.surplus * k, x.flow)
    loss = {}
    fed = {r["teknologi"] for r in m.rows("aliran_teknologi", year) if r["arah"] == "pakai"}
    idle = {t.name for t in m.book.techs if t.supply and t.name not in fed}      # PLTS dan sejenisnya: hasilnya bukan dari masukan yang dicatat
    for p in dict.fromkeys([*into, *out]):
        gap = into[p] - out[p]
        if gap > TINY * into[p]:
            loss[p] = gap
            link(f"proses:{p}", node("hilang", LOST[group], "hilang"), gap, "")
        elif gap < -TINY * out[p]:                  # misalnya udara atau air yang tidak dicatat sebagai masukan
            free = [t for t in m.book.techs if (t.process or T("(tanpa proses)")) == p and t.name in idle]
            name = T("Energi alam (surya, angin, air)") if free and all(t.supply for t in free) else T("Masukan yang tidak dicatat")
            link(node("alam" if free else "lain", name, "kurang"), f"proses:{p}", -gap, "")
    for n in nodes.values():
        a, b = (sum(x["v"] for x in links if x[side] == n["id"]) for side in "ba")
        n["v"] = max(a, b)
    return dict(year=year, unit=want, nodes=list(nodes.values()), links=links, loss=loss, skipped=skipped)


# ---- Cicilan investasi ------------------------------------------------------

def annuities(m: Model, rate: float | None) -> dict:
    """{tahun: {teknologi: cicilan}} semua aset yang dibangun selama simulasi. `rate` None: tingkat diskonto teknologinya, sesudah subsidi."""
    out = defaultdict(lambda: defaultdict(float))
    for r in m.tables["pembangunan"]:
        src = None if r["asal"] == "baru" else r["asal"]
        _, sub, life, disc = unit_invest(m.p, r["teknologi"], r["tahun"], src)
        pay = r["investasi"] * pay_factor(m.p.tech[r["teknologi"]], life, disc if rate is None else rate, src) * (1 - sub if rate is None else 1)
        for y in range(r["tahun"], min(r["tahun"] + life, m.years[-1] + 1)):
            out[y][r["teknologi"]] += pay
    for r in m.tables.get("perpanjangan", ()):           # hasil sebelum v1.1 belum punya tabel ini
        t = m.p.tech[r["teknologi"]]
        for y in range(r["tahun"], min(r["sampai"], m.years[-1] + 1)):
            out[y][r["teknologi"]] += r["investasi"] * crf(t.discount if rate is None else rate, r["sampai"] - r["tahun"])
    return out


# ---- Biaya dan emisi per satuan ---------------------------------------------

@dataclass
class Unit:
    """Biaya dan emisi satu teknologi per satuan hasil utamanya, dalam satuan model."""
    invest: float = 0.0
    fixed: float = 0.0                  # biaya operasi tetap, dibayar walaupun tidak jalan
    opex: float = 0.0
    inputs: float = 0.0                 # energi, bahan, dan produk antara
    carbon: float = 0.0                 # harga karbon atas emisi langsungnya
    cap: float = 0.0                    # nilai batas emisi yang mentok, menurut optimasi
    credit: float = 0.0                 # nilai hasil samping
    direct: float = 0.0                 # CO2 bersih dari teknologinya sendiri
    upstream: float = 0.0               # CO2 dari listrik dan produk antara yang dipakai
    uses: dict = field(default_factory=dict)        # {aliran: pemakaian}

    @property
    def running(self):
        return self.opex + self.inputs + self.carbon + self.cap - self.credit

    @property
    def total(self):
        return self.invest + self.fixed + self.running

    @property
    def co2(self):
        return self.direct + self.upstream


class Costs:
    """Biaya dan CO2 satu satuan setiap aliran di satu tahun, lalu biaya setiap teknologi yang memakainya.

    `firm` True: yang dibayar perusahaan (diskonto teknologi, subsidi, pajak, harga karbon). False: biaya sistem
    (diskonto `rate`, tanpa subsidi dan pajak). Biaya aliran adalah rata-rata semua pasokannya. Dengan `marginal`,
    dipakai biaya satu satuan tambahan menurut optimasi, yaitu angka yang benar-benar dipertimbangkan solver.
    """

    def __init__(self, m: Model, year: int, firm=True, rate=None, marginal=False):
        self.m, self.year, self.firm, self.p = m, year, firm, m.p
        p = m.p
        self.rate = p.social_discount if rate is None else rate
        self.tau = at(p.carbon_price, year) if firm else 0.0
        self.psi = {k: at(f.supply_rate, year) for k, f in p.flow.items()}
        taxed = self.tau if p.carbon_price_scope2 else 0.0
        self.offers = defaultdict(list)                       # {aliran: [(Buy, biaya per satuan)]}, tanpa REC
        for b in buys(p, year):
            if b.kind != "rec":
                self.offers[b.flow].append((b, b.price + (b.charge / b.load if b.load else 0.0) + (b.tax + taxed * b.ef(p.basis) if firm else 0.0)))
        self.buy, self.buy_co2 = self._purchase(taxed)
        self.states = defaultdict(list)                       # {teknologi: [(State, aktivitas, Coef)]}
        self.capacity = defaultdict(float)
        self.room = defaultdict(float)
        self.fixed = defaultdict(float)                       # biaya operasi tetap setiap teknologi
        for r in m.rows("aktivitas", year):
            s = State(r["teknologi"], r["dibangun"], r["kinerja"], r.get("sampai", 0))
            c = coef(p, s, year)
            self.fixed[s.tech] += r["kapasitas"] * fixed_cost(p, s, year)
            self.capacity[s.tech] += r["kapasitas"]
            self.room[s.tech] += r["kapasitas"] * c.rate
            if r["aktivitas"] > 0:
                self.states[s.tech].append((s, r["aktivitas"], c))
        self.taken = defaultdict(float)
        for r in m.rows("aliran_teknologi", year):
            if r["arah"] == "pakai":
                self.taken[r["teknologi"], r["aliran"]] += r["jumlah"]
        self.balance = {r["aliran"]: r for r in m.rows("neraca", year)}
        self.supplied = {k: self.balance[k]["produksi"] + self.balance[k]["beli"] for k in p.flow}
        self.known = {k for k in p.flow if self.supplied[k] > m.trace(k)}
        self._average()
        self.marginal, self.caps, self.caps_e = False, defaultdict(float), defaultdict(float)     # batas CO2 dan batas CO2e
        if marginal and not m.accounting:
            price = {r["aliran"]: r["harga"] for r in m.run.result.get("prices", []) if r["tahun"] == year}
            if price:
                self.marginal = True
                self.cost |= {k: v for k, v in price.items() if k in self.known}
                self._emission_caps()
        self._fill()

    def _purchase(self, taxed) -> tuple:
        """Biaya dan CO2 satu satuan yang dibeli: rata-rata yang benar-benar dibeli tahun itu, atau pemasok termurah yang buka. CO2 berbasis lokasi."""
        cost, co2 = {}, {}
        for k, f in self.p.flow.items():
            mine = self.offers[k]
            open_ = [x for x in mine if x[0].open] or mine
            cheap = min(open_, key=lambda x: x[1], default=None)
            cost[k], co2[k] = (None, at(f.ef_scope2, self.year)) if cheap is None else (cheap[1], cheap[0].loc)
            rows = self.m.purchases(self.year, k)
            got = sum(r["jumlah"] for r in rows if r["jenis"] != "rec")
            if got > self.m.trace(k) and (len(rows) > 1 or any(r["biaya_beban"] for r in rows)):
                emitted = sum(r["scope2_pasar" if self.p.basis == "pasar" else "scope2"] for r in rows)
                cost[k] = sum(r["belanja"] + r["biaya_beban"] + (r["pajak"] if self.firm else 0.0) for r in rows) / got + (taxed * emitted / got if self.firm else 0.0)
                co2[k] = sum(r["scope2"] for r in rows) / got
        return cost, co2

    def _emission_caps(self):
        """Batas emisi yang mentok bekerja seperti harga karbon tambahan bagi proses yang dibatasinya."""
        worth = {r["batas"]: r["harga"] or 0.0 for r in self.m.run.result.get("active", []) if r["tahun"] == self.year}
        for x in self.p.limits:
            if isinstance(x, (EmissionLimit, EmissionBudget)) and worth.get(x.name):
                for t in self.p.techs:
                    if x.processes is None or t.process in x.processes:
                        (self.caps_e if x.gas == CO2E and self.p.ghg == CO2E else self.caps)[t.name] += worth[x.name]

    def _burden(self, tech, net, total) -> tuple:
        """(harga karbon, nilai batas) atas CO2 bersih `net`; `total` sudah ditambah CO2e gas lain."""
        taxed = total if self.p.carbon_gas == CO2E else net
        return self.tau * taxed, self.caps[tech] * net + self.caps_e[tech] * total

    def _average(self):
        """Biaya rata-rata pasokan; rantai yang berputar diselesaikan sebagai sistem persamaan."""
        p, flows = self.p, [k for k in self.p.flow if k in self.known]
        pos, n = {k: i for i, k in enumerate(flows)}, len(flows)
        a, cost, co2 = np.eye(n), np.zeros(n), np.zeros(n)
        paid = annuities(self.m, None if self.firm else self.rate)[self.year]
        for t in p.techs:
            i = pos.get(t.output)
            if i is None:
                continue
            cost[i] += paid.get(t.name, 0.0) + self.fixed[t.name]
            for _, x, c in self.states[t.name]:
                cost[i] += x * c.opex * (1 - (c.opex_subsidy if self.firm else 0.0))
            for k in p.flow:
                if (used := self.taken.get((t.name, k), 0.0)) and k in pos:
                    a[i, pos[k]] -= used / self.supplied[t.output]
        for r in self.m.rows("emisi", self.year):
            i = pos.get(p.tech[r["teknologi"]].output)
            if i is not None:
                total = r.get("co2e", r["bersih"])
                cost[i] += self.tau * (total if p.carbon_gas == CO2E else r["bersih"])
                co2[i] += total
        for k, i in pos.items():
            if self.balance[k]["beli"]:
                cost[i] += self.balance[k]["beli"] * self.buy[k]
                co2[i] += self.balance[k]["beli"] * self.buy_co2[k]
        s = np.array([self.supplied[k] for k in flows])
        both = np.linalg.solve(a, np.column_stack([cost, co2]) / s[:, None]) if n else np.zeros((0, 2))
        self.cost = {k: float(both[i, 0]) for k, i in pos.items()}
        self.co2 = {k: float(both[i, 1]) for k, i in pos.items()}

    def _fill(self):
        """Aliran yang belum dipakai tahun itu: harga belinya, atau membangun teknologi termurah yang membuatnya."""
        p, left = self.p, [k for k in self.p.flow if k not in self.known]
        for k in list(left):
            if self.buy[k] is not None:
                self.cost[k], self.co2[k] = self.buy[k], self.buy_co2[k]
        for _ in range(len(left) + 1):
            changed = False
            for k in left:
                for t in p.techs:
                    if t.output == k and t.buildable and all(j in self.cost for j in self._needs(t)):
                        u = self.unit(t.name)
                        if k not in self.cost or u.total < self.cost[k] - 1e-9 * abs(self.cost[k]):
                            self.cost[k], self.co2[k], changed = u.total, u.co2, True
            if not changed:
                break

    def _needs(self, t):
        return [*t.inputs, *(k for m in t.mixes for k in m.options)]

    def mix(self, s: State, c, name) -> dict:
        """Pangsa bahan bakar: yang benar-benar dipakai, rencana analis, atau yang termurah menurut batasnya."""
        _, opts = c.mixes[name]
        if len(opts) == 1:
            return {k: 1.0 for k in opts}
        got = {}
        for k, u in opts.items():
            other = sum(x * z.inputs[k].qty for _, x, z in self.states[s.tech] if k in z.inputs)
            got[k] = max(0.0, self.taken.get((s.tech, k), 0.0) - other) / u.qty
        if sum(got.values()) > TINY * sum(self.taken.get((s.tech, k), 0.0) / u.qty for k, u in opts.items()):
            return {k: v / sum(got.values()) for k, v in got.items()}
        plan = self.m.plan.mixes.get((s.tech, name)) if self.m.plan else None
        if plan:
            return {k: at(plan[k], self.year) if k in plan else 0.0 for k in opts}
        limit = lambda k, side: next((v for x in self.p.limits if isinstance(x, MixLimit) and (x.tech, x.mix, x.flow) == (s.tech, name, k)
                                      and getattr(x, side) is not None and (v := at(getattr(x, side), self.year)) is not None), None)
        out = {k: limit(k, "min") or 0.0 for k in opts}
        def rank(k):
            net = net_co2(c.capture, opts[k].fossil, opts[k].bio)
            return opts[k].qty * self.cost.get(k, float("inf")) + sum(self._burden(s.tech, net, net + other_gases(self.p, added(opts[k]))))
        for k in sorted(opts, key=rank):
            top = limit(k, "max")
            out[k] += max(0.0, min(1.0 - sum(out.values()), (1.0 if top is None else top) - out[k]))
        return out

    def unit(self, tech: str, new=True, source=None, swap=None) -> Unit:
        """Biaya per satuan hasil utama. `new`: pabrik baru tahun ini; False: rata-rata pabrik yang sedang jalan.

        `source`: retrofit dari teknologi itu. `swap` = {campuran: pangsa} untuk mencoba bahan bakar lain.
        """
        p, t, y = self.p, self.p.tech[tech], self.year
        rows = self.states[tech] if not new else []
        if not rows:
            s = State(tech, y, y)
            rows = [(s, 1.0, coef(p, s, y))]
        out, u = 0.0, Unit()
        for s, x, c in rows:
            out += x * c.out[t.output] * self.psi[t.output]
            u.opex += x * c.opex * (1 - (c.opex_subsidy if self.firm else 0.0))
            fossil, bio, uses = c.process_co2, 0.0, [(k, z, 1.0) for k, z in c.inputs.items()]
            other = other_gases(p, c.gases)
            for n, (need, opts) in c.mixes.items():
                share = (swap or {}).get(n) or self.mix(s, c, n)
                uses += [(k, z, need * share.get(k, 0.0)) for k, z in opts.items()]
            for k, z, level in uses:
                if level:
                    u.uses[k] = u.uses.get(k, 0.0) + x * level * z.qty
                    u.inputs += x * level * z.qty * self.cost.get(k, 0.0)
                    u.upstream += x * level * z.qty * self.co2.get(k, 0.0)
                    fossil += level * z.fossil
                    bio += level * z.bio
                    other += level * other_gases(p, added(z))
            net = net_co2(c.capture, fossil, bio)
            carbon, cap_value = self._burden(tech, net, net + other)
            u.direct += x * (net + other)
            u.carbon += x * carbon
            u.cap += x * cap_value
            if self.marginal:
                u.credit += x * sum(q * self.psi[k] * self.cost.get(k, 0.0) for k, q in c.out.items() if k != t.output)
        for f in ("opex", "inputs", "carbon", "cap", "credit", "direct", "upstream"):
            setattr(u, f, getattr(u, f) / out)
        u.uses = {k: v / out for k, v in u.uses.items()}
        if new:
            inv, sub, life, disc = unit_invest(p, tech, y, source)
            s, _, c = rows[0]
            made = c.rate * c.out[t.output] * self.psi[t.output]
            u.invest = inv * ((1 - sub) * pay_factor(t, life, disc, source) if self.firm else pay_factor(t, life, self.rate, source)) / made
            u.fixed = fixed_cost(p, s, y) / made
        elif self.states[tech]:
            u.fixed = self.fixed[tech] / out
        return u


# ---- R-06: mengapa teknologi ini yang dipakai -------------------------------

def limits_of(m: Model, tech: str) -> list:
    """Batas yang bisa menahan atau memaksa satu teknologi."""
    t, out = m.p.tech[tech], []
    uses = {*t.inputs, *(k for x in t.mixes for k in x.options)}
    for x in m.book.limits:
        if tech in x.techs or (x.type == "pasokan" and x.flow in uses) or (x.type in EMISSION_TYPES and (not x.processes or t.process in x.processes)):
            out.append(x.name)
    return out


def own_limits(m: Model, name: str) -> dict:
    """{nama batas: jenis} yang dibuat Divo dari isian teknologi atau pemasoknya sendiri (Batas pasokan, volume, dan daya)."""
    names = {x.name for x in m.book.limits}
    return {k: kind for k, kind in ((f"Kapasitas maksimum {name}", "stok"), (f"Pangsa pasokan {name}", "pangsa teknologi"), (f"Volume {name}", "stok"), (f"Batas daya {name}", "stok")) if k not in names}


HOLDS = ("pangsa teknologi", "pembangunan", "stok", "retrofit")       # batas yang langsung menahan banyaknya satu teknologi


def number(x: float, digits=3) -> str:
    """Angka dalam kalimat, dengan tanda desimal koma."""
    if x == 0:
        return "0"
    size = max(0, digits - 1 - int(np.floor(np.log10(abs(x))))) if abs(x) < 10 ** digits else 0
    text = f"{x:,.{size}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return Num(text)


def products(m: Model) -> list:
    """Aliran yang punya teknologi pembuat, produk akhir lebih dulu."""
    made = {t.output for t in m.p.techs}
    rank = {"produk": 0, "antara": 1}
    return sorted((f.name for f in m.book.flows if f.name in made), key=lambda k: rank.get(m.book.flow(k).kind, 2))


def explain(m: Model, year: int, product: str) -> dict:
    """Biaya per satuan setiap teknologi pembuat `product`, batas yang mentok, dan alasannya dalam kalimat."""
    c, p = Costs(m, year, firm=True, marginal=True), m.p
    k, unit = m.per_unit(product)
    now, supply = [r for r in m.run.result.get("active", []) if r["tahun"] == year], c.supplied[product]
    lam = c.cost.get(product, 0.0)
    built = defaultdict(float)
    for r in m.rows("pembangunan", year):
        built[r["teknologi"]] += r["kapasitas"]
    rows, eps, tiny = [], 1e-6 * abs(lam), m.trace(product)
    word = T("biaya satu satuan tambahan") if c.marginal else T("biaya rata-rata pasokannya")
    for t in [t for t in p.techs if t.output == product]:
        made = sum(x * z.out[product] for _, x, z in c.states[t.name]) * c.psi[product]
        run, new = c.unit(t.name, new=False), c.unit(t.name)
        moves = [(r.source, c.unit(t.name, source=r.source)) for r in t.retrofits]
        extra = own_limits(m, t.name)
        mine = [r for r in now if r["batas"].removesuffix(" (laju)") in limits_of(m, t.name) or r["batas"] in extra]
        kind = {x.name: x.type for x in m.book.limits} | extra
        amount = [r for r in mine if kind[r["batas"].removesuffix(" (laju)")] in HOLDS]
        holds = [r["batas"].removesuffix(" (laju)") for r in amount if r["arah"] == "maksimum" and (r["harga"] is None or r["harga"] > 0)]
        text = _reason(m, t, c, made, built[t.name], run, new, moves, lam, eps, k, unit, amount, holds, word, tiny)
        gone = sum(r["kapasitas"] for r in m.rows("pensiun", year) if r["teknologi"] == t.name and r["cara"] == "dini") if "pensiun" in m.tables else 0.0
        if gone > tiny:
            info = m.book.tech(t.name)
            text = T("{0} {1}", text, T("Sebanyak {0} {1} dipensiunkan dini tahun ini.", number(gone), UnitName(info.capacity_unit or m.book.flow(t.output).unit)))
        rows.append(dict(teknologi=t.name, produksi=made, pangsa=made / supply if supply > tiny else 0.0, kapasitas=c.capacity[t.name],
                         terpakai=sum(x for _, x, _ in c.states[t.name]) / c.room[t.name] if c.room[t.name] > tiny else None, dibangun=built[t.name],
                         lama=run if made > 0 or c.capacity[t.name] > tiny else None, baru=new if t.buildable else None, retrofit=moves, alasan=text,
                         batas=[dict(nama=r["batas"], arah=r["arah"], menahan=r["harga"] is None or r["harga"] > 0) for r in mine]))
    several, amounts = len(c.offers[product]) > 1, {r["pemasok"]: r["jumlah"] for r in m.purchases(year, product)}
    for b, cost in c.offers[product]:
        bought = amounts.get(b.name, 0.0)
        if bought <= tiny and not several:
            continue                                     # satu-satunya pembelian yang tidak dipakai: seperti di v1.0
        extra = own_limits(m, b.name if b.name != PURCHASE else f"Beli {product}")
        mine = [r for r in now if r["batas"] in extra]
        price = cost if several or b.load is None else c.buy[product]
        rows.append(dict(teknologi=b.name, produksi=bought, pangsa=bought / supply if supply > tiny else 0.0, kapasitas=None, terpakai=None, dibangun=0.0, retrofit=[],
                         lama=Unit(inputs=price), baru=None, alasan=_seller_reason(m, b, bought, price, lam, eps, k, unit, mine, word, tiny),
                         batas=[dict(nama=r["batas"], arah=r["arah"], menahan=r["harga"] is None or r["harga"] > 0) for r in mine]))
    return dict(tahun=year, aliran=product, satuan=unit, pengali=k, patokan=lam, marginal=c.marginal, baris=rows, tercatat="active" in m.run.result)


def _seller_reason(m, b, bought, cost, lam, eps, k, unit, mine, word, tiny) -> str:
    n = lambda x: T("{0} {1}", number(k * x), UnitName(unit))
    if not b.open:
        return T("Belum atau tidak lagi berlaku tahun ini.")
    held = [rowname(r["batas"]) for r in mine if r["arah"] == "maksimum" and (r["harga"] is None or r["harga"] > 0)]
    forced = [rowname(r["batas"]) for r in mine if r["arah"] == "minimum" and (r["harga"] or 0) > 0]
    if bought > tiny:
        out = T("Dibeli dari luar seharga {0} {1}.", number(k * cost), UnitName(unit))
        if forced:
            return out + T(" Dibeli karena diwajibkan batas {0}.", J(", ", forced))
        return out + (T(" Tidak lebih banyak lagi karena tertahan {0}.", J(", ", held)) if held else "")
    if m.book.planned(m.scenario, FLOW if b.name == PURCHASE else SUPPLIER, b.flow if b.name == PURCHASE else b.name):
        return T("Tidak dipakai, karena pangsanya nol di rencana analis.")
    if cost > lam + eps:
        return T("Belum dipilih, karena biayanya {0}, lebih mahal {1} daripada {2}.", n(cost), n(cost - lam), word)
    return T("Biayanya {0}, sama dengan pilihan lain, sehingga tidak ada keuntungan memilihnya.", n(cost))


def _reason(m, t, c, made, built, run, new, moves, lam, eps, k, unit, mine, holds, word, tiny) -> str:
    n = lambda x: T("{0} {1}", number(k * x), UnitName(unit))
    limits = ", ".join(dict.fromkeys(f"'{h}'" for h in holds))
    if m.book.planned(m.scenario, TECH, t.name):
        if made <= 0:
            return T("Tidak dipakai, karena pangsanya nol di rencana analis.")
        return T("Dipakai sesuai pangsa di rencana analis.") + (T(" Kapasitas baru dibangun karena stoknya kurang.") if built > tiny else "")
    if built > tiny:
        best = min([(T("membangun baru"), new.total)] + [(T("retrofit dari {0}", s), u.total) for s, u in moves], key=lambda x: x[1])
        forced = [r["batas"] for r in mine if r["arah"] == "minimum" and (r["harga"] or 0) > 0]
        if best[1] <= lam + eps:
            out = T("Dibangun tahun ini, karena {0} menelan {1}, tidak lebih mahal daripada {2} ({3}).", best[0], n(best[1]), word, n(lam))
        elif forced:
            out = T("Dibangun tahun ini karena diwajibkan batas {0}.", J(", ", [J("", ["'", rowname(x), "'"]) for x in forced]))
        else:
            out = T("Dibangun tahun ini untuk memenuhi kebutuhan, dengan biaya {0}.", n(best[1]))
        return out + (T(" Tidak lebih banyak lagi karena tertahan {0}.", limits) if limits and best[1] < lam - eps else "")
    if made > 0:
        out = T("Memakai kapasitas yang sudah ada. Biaya jalannya {0}", n(run.running))
        return out + (T(", sedangkan membangun baru {0}.", n(new.total)) if t.buildable else T("; pabrik baru tidak boleh dibangun."))
    if c.capacity[t.name] > tiny:
        why = T("karena biaya jalannya {0}, di atas {1} ({2})", n(run.running), word, n(lam)) if run.running > lam + eps else T("karena tertahan {0}", limits) if limits else \
            T("karena pilihan lain berbiaya sama atau lebih rendah (biaya jalannya {0})", n(run.running))
        return T("Kapasitasnya ada tetapi tidak dijalankan, {0}.", why)
    choices = ([new.total] if t.buildable else []) + [u.total for _, u in moves]
    if not choices:
        return T("Tidak ada kapasitas yang tersisa, dan pabrik baru tidak boleh dibangun.")
    if min(choices) > lam + eps:
        return T("Belum dipilih, karena biayanya {0}, lebih mahal {1} daripada {2}.", n(min(choices)), n(min(choices) - lam), word)
    return T("Biayanya cukup rendah ({0}), tetapi tertahan {1}.", n(min(choices)), limits) if limits else \
        T("Biayanya {0}, sama dengan pilihan lain, sehingga tidak ada keuntungan memilihnya.", n(min(choices)))


# ---- H-07: kurva biaya abatement --------------------------------------------

def reference(m: Model, year: int, product: str) -> str | None:
    """Acuan bawaan: teknologi yang paling banyak membuat `product` di tahun itu, atau pembelian dari luar."""
    made = defaultdict(float)
    for r in m.rows("aliran_teknologi", year):
        if r["arah"] == "hasil" and r["aliran"] == product and m.p.tech[r["teknologi"]].output == product:
            made[r["teknologi"]] += r["jumlah"]
    made[PURCHASE] = next((r["beli"] for r in m.rows("neraca", year) if r["aliran"] == product), 0.0)
    made = {t: v for t, v in made.items() if v > m.trace(product)}
    top = max(made.values(), default=0.0)
    return next((t for t, v in made.items() if v >= top * (1 - 1e-6)), None)       # bila sama banyak: yang lebih dulu di daftar


def macc(m: Model, year: int, refs: dict | None = None, rate: float | None = None) -> dict:
    """Setiap langkah dibandingkan satu per satu dengan teknologi acuannya, memakai biaya sistem.

    Biaya abatement = selisih biaya / penurunan CO2, keduanya per satuan produk. CO2 mencakup Scope 1, listrik,
    dan produk antara yang dipakai.
    """
    c, p, steps, used = Costs(m, year, firm=False, rate=rate), m.p, [], {}
    k_cost, unit = m.per_ton()

    def add(kind, product, ref, name, base, new, amount, tech=None, **more):
        less = base.co2 - new.co2
        steps.append(dict(jenis=kind, aliran=product, acuan=ref, langkah=name, teknologi=tech, biaya_acuan=base.total, biaya_langkah=new.total,
                          co2_acuan=base.co2, co2_langkah=new.co2, turun=less, jumlah=amount, potensi=max(0.0, less * amount),
                          biaya=k_cost * (new.total - base.total) / less if less > 1e-9 * max(abs(base.co2), abs(new.co2)) else None, **more))

    for product in products(m):
        makers = [t for t in p.techs if t.output == product]
        ref = (refs or {}).get(product)
        ref = ref if (ref in p.tech and p.tech[ref].output == product) or (ref == PURCHASE and c.buy[product] is not None) else reference(m, year, product)
        if ref is None:
            continue
        used[product] = ref
        if ref == PURCHASE:
            base = Unit(inputs=c.buy[product], upstream=c.buy_co2[product])
            for t in makers:
                if t.buildable:
                    add("teknologi", product, T("Beli dari luar"), t.name, base, c.unit(t.name), min(c.balance[product]["beli"], _room(m, c, product, t.name)), t.name)
            continue
        t0 = p.tech[ref]
        made = sum(x * z.out[product] for _, x, z in c.states[ref]) * c.psi[product]
        run = c.unit(ref, new=not c.states[ref])
        base = Unit(**vars(run)) if not t0.buildable else Unit(**(vars(run) | dict(invest=c.unit(ref).invest)))
        old = Unit(**(vars(run) | dict(invest=0.0)))              # untuk retrofit: pabriknya sudah berdiri
        for t in makers:
            if t is not t0 and t.buildable:
                add("teknologi", product, ref, t.name, base, c.unit(t.name), min(made, _room(m, c, product, t.name)), t.name)
            for r in t.retrofits:
                if r.source == ref and at(r.invest, year) is not None:
                    add("retrofit", product, ref, T("{0}, retrofit {1}", t.name, ref), old, c.unit(t.name, source=ref), min(made, _room(m, c, product, t.name)), t.name)
        for x in t0.mixes:
            _fuels(c, t0, x, product, ref, made, run, add)
    steps.sort(key=lambda s: (s["biaya"] is None, s["biaya"] if s["biaya"] is not None else 0.0, s["langkah"]))
    return dict(tahun=year, satuan=unit, satuan_potensi=m.emission_unit(), langkah=steps, acuan=used, diskonto=c.rate,
                pilihan={k: [t.name for t in p.techs if t.output == k] + ([PURCHASE] if c.buy[k] is not None else []) for k in used})


def _room(m, c, product, tech, supplied=None, moves=(), spent=None) -> float:
    """Produksi yang masih boleh dipindahkan ke `tech` menurut batas pangsanya, dan menurut sisa hasil samping yang dibutuhkannya.

    Untuk kurva berurutan: `supplied` pasokan produk sekarang, `moves` [(produk, asal, tujuan, porsi)] langkah yang
    sudah diterapkan, dan `spent` hasil samping yang sudah dipakai langkah itu.
    """
    supplied = c.supplied[product] if supplied is None else supplied
    room, t = float("inf"), m.p.tech[tech]
    z = coef(m.p, State(tech, c.year, c.year), c.year)
    for k, u in z.inputs.items():
        if c.buy[k] is None and u.qty > 0 and all(x.output != k for x in m.p.techs):        # misalnya panas buang: tidak bisa ditambah
            room = min(room, max(0.0, c.balance[k]["kelebihan"] - (spent or {}).get(k, 0.0)) / u.qty * z.out[product] * c.psi[product])
    for x in m.p.limits:
        if isinstance(x, StockLimit) and x.name == f"Kapasitas maksimum {tech}" and (top := at(x.max, c.year)) is not None:
            into = sum(f * supplied for q, _, to, f in moves if q == product and to == tech)
            room = min(room, max(0.0, max(0.0, top - c.capacity[tech]) * z.rate * z.out[product] * c.psi[product] - into))
        if isinstance(x, ShareLimit) and x.flow == product and tech in x.techs and x.max is not None and (top := at(x.max, c.year)) is not None:
            now = sum(sum(a * z.out[product] for _, a, z in c.states[n]) * c.psi[product] for n in x.techs if n != PURCHASE)
            if supplied != c.supplied[product]:
                now *= supplied / c.supplied[product]
            now += sum(f * supplied * ((to in x.techs) - (src in x.techs)) for q, src, to, f in moves if q == product)
            room = min(room, max(0.0, top * supplied - now))
    return room


def _fuels(c, t, mix, product, ref, made, run, add):
    """Langkah ganti bahan bakar di teknologi acuan: bahan bakar utamanya diganti sampai batas pangsa pilihan lain."""
    s, _, z = (c.states[ref] or [(State(ref, c.year, c.year), 1.0, coef(c.p, State(ref, c.year, c.year), c.year))])[0]
    share = c.mix(s, z, mix.name)
    main = max(share, key=share.get)
    for k in mix.options:
        if k == main:
            continue
        top = next((at(x.max, c.year) for x in c.p.limits if isinstance(x, MixLimit) and (x.tech, x.mix, x.flow) == (ref, mix.name, k)
                    and x.max is not None and at(x.max, c.year) is not None), 1.0)
        move = min(share[main], max(0.0, top - share[k]))
        if move <= 1e-9:
            continue
        new = c.unit(ref, new=not c.states[ref], swap={mix.name: share | {main: share[main] - move, k: share[k] + move}})
        a, b = (Unit(**(vars(u) | dict(invest=0.0))) for u in (run, new))
        add("bahan bakar", product, ref, T("{0} menggantikan {1} di {2}", k, main, ref), a, b, made, campuran=mix.name, bahan=k, utama=main)


# ---- D3-1: kurva abatement berurutan ---------------------------------------

class _State:
    """Neraca pabrik di satu tahun yang bisa diubah langkah demi langkah.

    Tiap aliran per satuan pasokan: pemakaian aliran lain `a`, emisi sendiri `g`, dan biaya sendiri `h`. Biaya dan CO2
    satu satuan aliran = sendiri + yang terbawa dari pemakaiannya. Emisi seluruhnya = pasokan x emisi sendiri.
    Keadaan awalnya sama persis dengan biaya dan CO2 rata-rata hasil perhitungan.
    """

    def __init__(self, m: Model, c: Costs, refs: dict):
        self.m, self.c, p = m, c, m.p
        self.flows = list(c.cost)
        self.pos = {k: i for i, k in enumerate(self.flows)}
        n = len(self.flows)
        self.a = np.zeros((n, n))
        for t in p.techs:
            if t.output in c.known and t.output in self.pos:
                for k in p.flow:
                    if (used := c.taken.get((t.name, k), 0.0)) and k in self.pos:
                        self.a[self.pos[t.output], self.pos[k]] += used / c.supplied[t.output]
        co2, cost = (np.array([side[k] for k in self.flows]) for side in (c.co2, c.cost))
        self.g, self.h = co2 - self.a @ co2, cost - self.a @ cost
        supply = np.array([c.supplied[k] for k in self.flows])
        self.final = supply - self.a.T @ supply                     # permintaan dari luar; tidak berubah oleh langkah
        self.supply, self.co2, self.cost = supply, co2, cost
        self.refs, self.share = refs, {}                            # porsi pasokan yang masih dibuat acuan
        for product, ref in refs.items():
            made = c.balance[product]["beli"] if ref == PURCHASE else sum(x * z.out[product] for _, x, z in c.states[ref]) * c.psi[product]
            self.share[product] = made / c.supplied[product] if product in c.known else 0.0
        self.mixes = defaultdict(dict)                              # {acuan: {campuran: pangsa}} sesudah ganti bahan bakar
        self.moves, self.spent = [], defaultdict(float)

    def emitted(self) -> float:
        return float(self.g @ self.supply)

    def try_(self, step):
        """Akibat satu langkah terhadap keadaan sekarang, tanpa menerapkannya. None bila tidak ada yang bisa dipindahkan."""
        m, c = self.m, self.c
        product = step["aliran"]
        ref = self.refs[product]                            # "beli" di sini tetap tanda PURCHASE, bukan teksnya
        if product not in self.pos:
            return None
        i = self.pos[product]
        pool = self.share[product] * self.supply[i]
        c.cost = {k: float(self.cost[j]) for k, j in self.pos.items()}
        c.co2 = {k: float(self.co2[j]) for k, j in self.pos.items()}
        still = lambda u: Unit(**(vars(u) | dict(invest=0.0)))
        tried = SimpleNamespace(step=step, mix=None)
        if step["jenis"] == "bahan bakar":
            name, k, main, have = step["campuran"], step["bahan"], step["utama"], c.states[ref]
            swapped = self.mixes.get(ref) or None
            s, _, z = (have or [(State(ref, c.year, c.year), 1.0, coef(c.p, State(ref, c.year, c.year), c.year))])[0]
            share = (swapped or {}).get(name) or c.mix(s, z, name)
            top = next((at(x.max, c.year) for x in c.p.limits if isinstance(x, MixLimit) and (x.tech, x.mix, x.flow) == (ref, name, k)
                        and x.max is not None and at(x.max, c.year) is not None), 1.0)
            move = min(share.get(main, 0.0), max(0.0, top - share.get(k, 0.0)))
            if move <= 1e-9 or pool <= m.trace(product):
                return None
            tried.mix = (ref, name, share | {main: share[main] - move, k: share.get(k, 0.0) + move})
            base = still(c.unit(ref, new=not have, swap=swapped))
            new = still(c.unit(ref, new=not have, swap=(swapped or {}) | {name: tried.mix[2]}))
            amount = pool
        else:
            tech = step["teknologi"]
            amount = min(pool, _room(m, c, product, tech, self.supply[i], self.moves, self.spent))
            if amount <= m.trace(product):
                return None
            if ref == PURCHASE:
                base = Unit(inputs=c.buy[product], upstream=c.buy_co2[product])
                new = c.unit(tech)
            else:
                run = c.unit(ref, new=not c.states[ref], swap=self.mixes.get(ref) or None)
                if step["jenis"] == "retrofit":
                    base, new = still(run), c.unit(tech, source=ref)
                else:
                    base = run if not m.p.tech[ref].buildable else Unit(**(vars(run) | dict(invest=c.unit(ref).invest)))
                    new = c.unit(tech)
        # Pembelian dari luar tidak punya pemakaian: emisi dan biayanya milik aliran itu sendiri
        bought = step["jenis"] != "bahan bakar" and ref == PURCHASE
        own = lambda u: (u.upstream, u.inputs) if bought and u is base else (u.direct, u.total - u.inputs)
        f = amount / self.supply[i]
        a, g, h = self.a.copy(), self.g.copy(), self.h.copy()
        for k, j in self.pos.items():
            a[i, j] += f * (new.uses.get(k, 0.0) - base.uses.get(k, 0.0))
        g[i] += f * (own(new)[0] - own(base)[0])
        h[i] += f * (own(new)[1] - own(base)[1])
        one = np.eye(len(self.flows))
        co2, cost = np.linalg.solve(one - a, np.column_stack([g, h])).T
        supply = np.linalg.solve(one - a.T, self.final)
        tried.__dict__.update(a=a, g=g, h=h, co2=co2, cost=cost, supply=supply, base=base, new=new, amount=amount, f=f,
                              less=self.emitted() - float(g @ supply), extra=float(h @ supply - self.h @ self.supply))
        return tried

    def apply(self, tried):
        step, product = tried.step, tried.step["aliran"]
        if tried.mix:
            ref, name, share = tried.mix
            self.mixes[ref][name] = share
        else:
            self.share[product] -= tried.f
            self.moves.append((product, self.refs[product], step["teknologi"], tried.f))
            for k, q in tried.new.uses.items():
                if self.c.buy[k] is None and all(t.output != k for t in self.m.p.techs):
                    self.spent[k] += q * tried.amount
        for name in ("a", "g", "h", "co2", "cost", "supply"):
            setattr(self, name, getattr(tried, name))


def sequential(m: Model, year: int, refs: dict | None = None, rate: float | None = None, off=()) -> dict:
    """Langkah yang sama dengan `macc`, tetapi diterapkan satu per satu: yang termurah dulu, lalu yang berikutnya
    dihitung dari keadaan sesudahnya, sehingga potensinya tidak terhitung ganda (D3-1).

    Setiap langkah dipakai sebanyak yang bisa. `langkah` diurutkan menurut penerapannya; yang tidak diterapkan di belakang.
    """
    x = macc(m, year, refs, rate)
    c = Costs(m, year, firm=False, rate=rate)
    state = _State(m, c, x["acuan"])
    k_cost, _ = m.per_ton()
    start = state.emitted()
    least = 1e-6 * abs(start)                                # di bawah ini hanya sisa pembulatan solver

    def filled(tried) -> dict:
        base, new, less = tried.base, tried.new, tried.less
        return dict(tried.step, biaya_acuan=base.total, biaya_langkah=new.total, co2_acuan=base.co2, co2_langkah=new.co2,
                    turun=base.co2 - new.co2, jumlah=float(tried.amount), potensi=max(0.0, less),
                    biaya=float(k_cost * tried.extra / less) if less > least else None)

    done, rest = [], [s for s in x["langkah"] if s["langkah"] not in off]
    while rest:
        tries = [t for s in rest if (t := state.try_(s)) and t.less > least]
        if not tries:
            break
        best = min(tries, key=lambda t: (t.extra / t.less, t.step["langkah"]))
        done.append(filled(best) | dict(dipakai=True, alasan=""))
        state.apply(best)
        rest = [s for s in rest if s is not best.step]

    taken = {s["langkah"] for s in done}
    for s in x["langkah"]:
        if s["langkah"] in taken:
            continue
        tried = state.try_(s)
        if s["langkah"] in off:
            why, got = T("Tidak dicentang"), filled(tried) if tried else s | dict(potensi=0.0, biaya=None)
        else:
            why = T("Tidak menurunkan emisi") if s["biaya"] is None else T("Sudah dipakai sampai batasnya") if s["potensi"] <= least \
                else T("Tidak tersisa sesudah langkah sebelumnya") if not tried else T("Tidak menurunkan emisi lagi sesudah langkah sebelumnya")
            got = s | dict(potensi=0.0, biaya=None)
        done.append(got | dict(dipakai=False, alasan=why))
    return x | dict(langkah=done, emisi_awal=start, emisi_akhir=state.emitted())


# ---- R-08: biaya-manfaat terhadap skenario acuan ----------------------------

PARTS = ("investasi", "operasi", "energi_bahan")


def sums(m, rate: float) -> dict:
    """Nilai kini semua biaya satu hasil, dan emisi kumulatifnya. Dipakai biaya-manfaat dan uji sensitivitas."""
    pay, now = annuities(m, rate), lambda y: (1 + rate) ** (m.years[0] - y)
    t = dict.fromkeys((*PARTS, "karbon", "pajak_energi", "subsidi"), 0.0)
    for r in m.tables["biaya"]:
        y = r["tahun"]
        t["investasi"] += now(y) * sum(pay[y].values())
        t["operasi"] += now(y) * (r["operasi"] + r.get("operasi_tetap", 0.0) + r.get("pembongkaran", 0.0) - r.get("nilai_sisa", 0.0))
        t["energi_bahan"] += now(y) * r["energi_bahan"]
        t["karbon"] += now(y) * r["pajak_karbon"]
        t["pajak_energi"] += now(y) * r["pajak_energi"]
        t["subsidi"] += now(y) * (r["subsidi_investasi"] + r["subsidi_operasi"])
    t["scope1"] = sum(r.get("scope1_co2e", r["scope1"]) for r in m.tables["emisi_total"])
    t["scope2"] = sum(r["scope2"] for r in m.tables["emisi_total"])
    t["scope2_pasar"] = sum(r.get("scope2_pasar", r["scope2"]) for r in m.tables["emisi_total"])
    return t


def new_builds(m) -> dict:
    """{teknologi: {tahun: kapasitas baru}} dari hasil satu skenario."""
    out = defaultdict(dict)
    for r in m.run.result["tables"]["pembangunan"]:
        if r["asal"] == "baru" and r["kapasitas"] > 1e-6:
            out[r["teknologi"]][r["tahun"]] = out[r["teknologi"]].get(r["tahun"], 0.0) + r["kapasitas"]
    return dict(out)


def shifted(base: dict, other: dict) -> list:
    """Teknologi yang jadwal pembangunannya berbeda: (teknologi, tahun pertama di `base`, di `other`, jumlah di `base`, di `other`)."""
    out = []
    for name in sorted(base.keys() | other.keys()):
        a, b = base.get(name, {}), other.get(name, {})
        if any(abs(a.get(y, 0.0) - b.get(y, 0.0)) > 1e-6 * max(a.get(y, 0.0), b.get(y, 0.0), 1.0) for y in a.keys() | b.keys()):
            out.append((name, min(a, default=None), min(b, default=None), sum(a.values()), sum(b.values())))
    return out


def cost_benefit(models: list, ref: str, rate: float | None = None) -> dict:
    """Selisih setiap skenario terhadap `ref`: nilai kini biaya dan emisi kumulatif.

    Biaya sistem: cicilan investasi dengan tingkat diskonto yang sama, operasi, serta energi dan bahan. Pajak dan
    subsidi hanya memindahkan uang, jadi disebut terpisah.
    """
    base = next(m for m in models if m.scenario == ref)
    rate = base.p.social_discount if rate is None else rate
    text, per = base.per_ton()[1], base.per_ton()[0]
    rows, skipped = [], []
    totals = {}
    for m in [base] + [m for m in models if m is not base]:
        if (m.years, m.book.money, m.book.emission_unit) != (base.years, base.book.money, base.book.emission_unit):
            skipped.append(m.scenario)
            continue
        t = totals[m.scenario] = sums(m, rate)
        zero = totals[ref]
        d = {k: t[k] - zero[k] for k in t}
        extra, avoided = sum(d[k] for k in PARTS), -(d["scope1"] + d["scope2"])
        floor = 1e-9 * (abs(zero["scope1"]) + abs(zero["scope2"]) + abs(t["scope1"]) + abs(t["scope2"]))
        rows.append(dict(skenario=m.scenario, acuan=m is base, jumlah=t, selisih=d, tambahan=extra, bersih=-extra, dihindari=avoided,
                         per_ton=per * extra / avoided if avoided > floor else None, melanggar=bool(m.run.result["violations"])))
    return dict(acuan=ref, diskonto=rate, sosial=base.p.social_discount, uang=base.book.money, emisi=base.emission_unit(), satuan=text, tahun=base.years, baris=rows,
                dilewati=skipped)


# ---- H-06: kalibrasi tahun awal ---------------------------------------------

def calibration(m: Model, book=None) -> dict:
    """Hasil tahun dasar dibandingkan dengan statistik. Statistik dan faktornya dibaca dari `book` yang sekarang."""
    b, y = book or m.book, m.years[0]
    now, old = View(b, BASE), View(m.book, BASE)
    rows, bal = [], {r["aliran"]: r for r in m.rows("neraca", y)}
    for f in b.flows:
        r, stat = bal.get(f.name), now.scalar((FLOW, f.name, "statistik pemakaian"))
        if r is None or (f.kind != "energi" and stat is None):
            continue
        bought = bool(m.purchases(y, f.name))
        got, used = (r["beli"] if bought else r["pakai"]), r["pakai"]
        k_now, k_run = now.scalar((FLOW, f.name, "faktor kalibrasi")) or 1.0, old.scalar((FLOW, f.name, "faktor kalibrasi")) or 1.0
        # Produksi sendiri dan penjualan tidak ikut dikalikan, jadi yang disesuaikan hanya bagian yang dipakai proses.
        want = None if stat is None or used <= m.trace(f.name) else (stat - got + used) / used * k_run
        rows.append(dict(jenis="aliran", nama=f.name, satuan=f.unit, model=got, statistik=stat, faktor=k_now, faktor_hasil=k_run,
                         usulan=want if want is None or want > 0 else None, **_gap(got, stat)))
    e = m.rows("emisi_total", y)[0]
    for n in (1, 2):
        stat = now.scalar((PROJECT, "", f"statistik emisi Scope {n}"))
        rows.append(dict(jenis="emisi", nama=T("Emisi Scope {0}", n), satuan=b.emission_unit, model=e[f"scope{n}"], statistik=stat, **_gap(e[f"scope{n}"], stat)))
    return dict(tahun=y, baris=rows)


def _gap(got, stat) -> dict:
    return dict(selisih=None if stat is None else got - stat, persen=None if not stat else 100 * (got - stat) / stat)
