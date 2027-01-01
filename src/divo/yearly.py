"""Model linear satu tahun: keputusan, biaya, dan semua batas.

Mode optimasi menyelesaikan model ini. Mode accounting memakai baris yang sama hanya untuk
memeriksa apakah hasilnya melanggar batas.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import highspy
import numpy as np

from .model import (PURCHASE, BuildLimit, EmissionBudget, EmissionLimit, MixLimit, Project, RetrofitLimit, ShareLimit, State,
                    StockLimit, SupplyLimit, at, values)
from .bahasa import T
from .gases import CO2E
from .physics import added, buys, coef, crf, early_cost, fixed_cost, net_co2, other_gases, pay_factor, unit_invest, years_left

INF = highspy.kHighsInf


@dataclass
class Row:
    name: str
    kind: str                  # permintaan | neraca | kapasitas | stok | batas
    terms: dict                # {kunci keputusan: koefisien}
    sense: str                 # ">=" atau "<="
    rhs: float
    elastic: bool = False      # boleh dilonggarkan saat mencari sebab kegagalan
    unit: str = ""
    share_of: dict | None = None    # penyebut, bila batasnya berupa pangsa
    priority: float = 10.0     # saat gagal, angka kecil dilonggarkan lebih dulu
    size: float = 0.0          # ukuran wajar batas ini; pelanggaran dan ketelitian diukur terhadapnya, jadi satuan tidak berpengaruh
    flow: str = ""             # diisi pada neraca satu aliran
    floor: float = 0.0         # ukuran yang diketahui sejak awal, misalnya batas emisi terbesar sepanjang simulasi
    # Dipakai optimasi seluruh periode, saat stok bawaan menjadi keputusan (horizon.py)
    stock: dict | None = None  # {kelompok: koefisien stok bawaannya bila dipindah ke ruas kiri}
    ending: State | None = None     # kelompok yang perpanjangan umurnya dibatasi baris ini
    growth: tuple | None = None     # (batas, "min" atau "max") untuk batas laju pembangunan

    def scale(self, x: dict) -> float:
        """Jumlah nyata terbesar di batas ini menurut keputusan `x`."""
        return max([abs(self.rhs), self.floor] + [abs(c) * x[k] for d in (self.terms, self.share_of or {}) for k, c in d.items() if k in x])

    def tolerance(self, x: dict, tol: float) -> float:
        return tol * max(self.scale(x), 1e-2 * self.size)

    def value(self, x: dict) -> float:
        return sum(c * x.get(k, 0.0) for k, c in self.terms.items())

    def violation(self, x: dict) -> float:
        v = self.value(x) - self.rhs
        return max(0.0, v if self.sense == "<=" else -v)


@dataclass
class YearModel:
    year: int
    cost: dict = field(default_factory=dict)       # {kunci: biaya}; urutannya jadi urutan kolom
    upper: dict = field(default_factory=dict)
    rows: list = field(default_factory=list)
    carry: dict = field(default_factory=dict)      # stok sebelum pembangunan dan retrofit
    states: list = field(default_factory=list)
    natural: dict = field(default_factory=dict)    # {kunci: ukuran wajar keputusan itu}
    level: dict = field(default_factory=dict)      # {aliran: ukuran wajar jumlahnya}
    usual: dict = field(default_factory=dict)      # {kunci: (aliran, jumlah keputusan itu per satuan aliran)}
    ties: dict = field(default_factory=dict)       # {kunci: (biaya, urutan)}: retrofit menurut umur pabrik, pensiun dini menurut sisa umurnya
    ending: dict = field(default_factory=dict)     # {kelompok yang umurnya habis tahun ini dan boleh diperpanjang: kapasitas}
    lost: dict = field(default_factory=dict)       # semua kapasitas yang umurnya habis tahun ini
    top: float = 1.0                               # biaya wajar terbesar di antara semua keputusan
    price: list | None = None                      # harga bayangan setiap baris; None bila modelnya tidak punya solusi
    cap_terms: dict = field(default_factory=dict)  # {kelompok: {keputusan: perubahan stoknya}}
    integers: set = field(default_factory=set)     # keputusan ya/tidak; hanya dipakai optimasi seluruh periode
    budget: dict = field(default_factory=dict)     # {nama anggaran karbon: {keputusan: emisinya tahun ini}}

    def settle(self, top: float):
        """Biaya retrofit sama untuk semua angkatan, jadi selisih sangat kecil ini mendahulukan pabrik termuda, dan pensiun
        dini mendahulukan yang sisa umurnya paling pendek. Pensiun dini yang tidak menghemat apa pun juga tidak terjadi.
        Biaya yang dilaporkan dihitung ulang di physics.evaluate tanpa selisih ini."""
        self.top = top or 1.0
        for k, (cost, age) in self.ties.items():
            self.cost[k] = cost + max(cost, 1e-3 * self.top / self.natural[k]) * 1e-7 * age

    def refit(self, x: dict, least=1e-7, wide=1e4) -> bool:
        """Mencocokkan ukuran wajar dengan jumlah yang benar-benar terpakai di `x`. True bila ada yang meleset jauh.

        Perkiraan awal bisa membengkak karena satu teknologi berangka ekstrem, walaupun teknologi itu tidak dipilih.
        `wide`: selisih yang masih dibiarkan pada batas; lebih ketat saat mencari pelanggaran terkecil.
        """
        used = {k: v for k, v in x.items() if v > least * self.natural[k]}
        sure = {k: v for k, v in x.items() if v > 1e-7 * self.natural[k]}
        real = {}
        for i, r in enumerate(self.rows):
            if r.flow or r.kind == "batas" and any(k in sure for k in r.terms):
                if (s := r.scale(used if r.flow else sure)) > 0:
                    real[i] = s
        top = max((abs(self.cost[k]) * v for k, v in used.items()), default=0.0)
        if self.top <= 1e4 * top or not top:
            if all(1e-3 <= self.rows[i].size / s <= (1e3 if self.rows[i].flow else wide) for i, s in real.items()):
                return False
        room = {}                                  # angka ekstrem tidak boleh melewati seribu kali batas yang memuatnya
        for i, s in real.items():
            if self.rows[i].flow:
                self.level[self.rows[i].flow] = s
            for k, c in self.rows[i].terms.items():
                if c:
                    room[k] = min(room.get(k, INF), 1e3 * s / abs(c))
        self.natural = {k: _round2(min(self.level[f] * ratio, room.get(k, INF))) for k, (f, ratio) in self.usual.items()}
        for i, r in enumerate(self.rows):
            r.size = min(r.scale(self.natural) or 1.0, (100 if r.flow else 1) * real.get(i, INF))
        self.settle(top)
        return True

    def stock_after(self, x: dict) -> dict:
        cap = {s: self.carry.get(s, 0.0) for s in self.states}
        for key, v in x.items():
            if key[0] == "R":
                cap[State(key[1], self.year, self.year)] += v
            elif key[0] == "M":
                cap[key[1]] -= v
                cap[State(key[2], key[1].built, self.year, key[1].until)] += v
            elif key[0] == "D":
                cap[key[1]] -= v
            elif key[0] == "E":
                cap[self.longer[key[1]]] += v
        return {s: max(c, 0.0) for s, c in cap.items()}


    @property
    def longer(self) -> dict:
        """{kelompok yang umurnya habis: kelompok setelah diperpanjang}."""
        return {s: s._replace(until=self.year + n) for s, (_, n) in self.ending.items()}


@dataclass
class Fixed:
    """Bagian model yang keputusannya diisi pengguna pada satu tahun, sedangkan sisanya dipilih solver (T10-6).

    `shares` = {aliran: {pemasok: pangsa}} dan `mixes` = {(teknologi, campuran): {aliran: pangsa}}. Untuk teknologi di `techs`,
    pembangunan paling sedikit sebesar rencananya; retrofit, pensiun dini, dan perpanjangan persis sebesar rencananya.
    """
    techs: set = field(default_factory=set)
    shares: dict = field(default_factory=dict)
    mixes: dict = field(default_factory=dict)
    builds: dict = field(default_factory=dict)
    amounts: list = field(default_factory=list)    # [(nama, {kunci keputusan}, jumlah)] untuk retrofit, pensiun dini, dan perpanjangan
    rec: dict | None = None                        # {REC: jumlah}


def build_year(p: Project, year: int, carry: dict, prev_builds: dict | None, lost: dict | None = None, plan=None) -> YearModel:
    """`prev_builds` = kapasitas baru tahun lalu per teknologi; None untuk tahun awal. `lost` = kapasitas yang umurnya habis tahun ini.
    `plan(model)` = `Fixed` untuk bagian yang tidak dioptimalkan, atau None."""
    m = YearModel(year, carry=carry, lost=lost or {})
    m.ending = {s: (v, p.tech[s.tech].extend_years) for s, v in sorted(m.lost.items()) if p.tech[s.tech].replace == "perpanjang" and not s.until}
    longer = m.longer
    tau = lambda name: at(p.plant_prices.get(name, p.carbon_price), year)         # harga karbon di teknologi atau aliran `name`
    new = {t.name: State(t.name, year, year) for t in p.techs}
    moves = [(s, t.name) for t in p.techs for r in t.retrofits for s in sorted(carry) if s.tech == r.source]
    after = {(s, t): State(t, s.built, year, s.until) for s, t in moves}
    m.states = sorted(set(carry) | set(new.values()) | set(after.values()) | set(longer.values()))
    # Pensiun dini baru mungkin sesudah tahun awal, karena stok tahun awal adalah data
    quit_ = [s for s in sorted(carry) if p.tech[s.tech].replace == "dini"] if prev_builds is not None else []
    fixed = {s: fixed_cost(p, s, year) for s in m.states}
    coefs = {s: coef(p, s, year) for s in m.states}
    m.level = _levels(p, year, carry, coefs)
    per = {}                                       # aktivitas setiap kelompok kapasitas per satuan aliran utamanya
    for s, c in coefs.items():
        k = p.tech[s.tech].output
        per[s] = 1 / (c.out[k] * at(p.flow[k].supply_rate, year))

    def var(key, cost, flow, ratio, upper=INF):
        m.cost[key], m.upper[key], m.usual[key], m.natural[key] = cost, upper, (flow, ratio), _round2(m.level[flow] * ratio)

    supply = {k: {} for k in p.flow}               # pasokan per aliran, termasuk pembelian
    use = {k: {} for k in p.flow}
    by_tech = {k: {} for k in p.flow}              # {aliran: {teknologi: {kunci: koefisien}}}
    co2 = {}                                       # {proses: {kunci: CO2 bersih}}
    wide = {}                                      # sama, ditambah CO2e gas lain
    taxed = 1.0 if p.carbon_gas == CO2E else 0.0
    fuel = {}                                      # {(teknologi, campuran): [(kunci X, kebutuhan, {aliran: kunci F})]}

    for t in p.techs:
        inv, sub, life, disc = unit_invest(p, t.name, year)
        var(("R", t.name), inv * (1 - sub) * pay_factor(t, life, disc) + fixed[new[t.name]], t.output, per[new[t.name]] / coefs[new[t.name]].rate,
            INF if t.can_build(year) else 0.0)
    for s, target in moves:
        inv, sub, life, disc = unit_invest(p, target, year, s.tech)
        var(("M", s, target), inv * (1 - sub) * crf(disc, life) + (fixed[after[s, target]] - fixed[s]), p.tech[target].output,
            per[new[target]] / coefs[new[target]].rate, INF if p.tech[target].open(year) else 0.0)
    for s in quit_:
        var(("D", s), early_cost(p, s, year), p.tech[s.tech].output, per[s] / coefs[s].rate)
    for s, to in longer.items():
        t = p.tech[s.tech]
        var(("E", s), at(t.extend_cost, year) * crf(t.discount, t.extend_years) + fixed[to], t.output, per[to] / coefs[to].rate)

    cap_terms = {s: {} for s in m.states}
    for t, s in new.items():
        cap_terms[s][("R", t)] = 1.0
    for s, target in moves:
        cap_terms[s][("M", s, target)] = -1.0
        cap_terms[after[s, target]][("M", s, target)] = 1.0
    for s in quit_:
        cap_terms[s][("D", s)] = -1.0
    for s, to in longer.items():
        cap_terms[to][("E", s)] = 1.0

    m.cap_terms = cap_terms

    def add(d, key, v):
        if v:
            d[key] = d.get(key, 0.0) + v

    for s in m.states:
        c, t, key = coefs[s], p.tech[s.tech], ("X", s)
        own, all_ = co2.setdefault(t.process, {}), wide.setdefault(t.process, {})
        extra = other_gases(p, c.gases) + sum(other_gases(p, added(u)) for u in c.inputs.values())
        fossil = c.process_co2 + sum(u.fossil for u in c.inputs.values())
        net = net_co2(c.capture, fossil, sum(u.bio for u in c.inputs.values()))
        var(key, c.opex * (1 - c.opex_subsidy) + tau(s.tech) * (net + taxed * extra), t.output, per[s])
        add(own, key, net)
        add(all_, key, net + extra)
        for k, q in c.out.items():
            q *= at(p.flow[k].supply_rate, year)
            add(supply[k], key, q)
            add(by_tech[k].setdefault(s.tech, {}), key, q)
        for k, u in c.inputs.items():
            add(use[k], key, u.qty)
        for name, (need, opts) in c.mixes.items():
            keys = {}
            for k, u in opts.items():
                fkey = keys[k] = ("F", s, name, k)
                net, extra = net_co2(c.capture, u.fossil, u.bio), other_gases(p, added(u))
                var(fkey, tau(s.tech) * (net + taxed * extra), t.output, per[s] * (need or 1.0))
                add(use[k], fkey, u.qty)
                add(own, fkey, net)
                add(all_, fkey, net + extra)
            fuel.setdefault((s.tech, name), []).append((key, need, keys))
            terms = {f: 1.0 for f in keys.values()}
            label = T("Campuran {0} di {1} ({2})", name, s.tech, s.built)
            m.rows.append(Row(label, "neraca", {**terms, key: -need}, ">=", 0.0))
            m.rows.append(Row(label, "neraca", {**terms, key: -need}, "<=", 0.0))
        # (7): aktivitas tidak melebihi stok x tingkat operasi
        m.rows.append(Row(T("Kapasitas {0} ({1})", s.tech, s.built), "kapasitas",
                          {key: 1.0, **{k: -c.rate * v for k, v in cap_terms[s].items()}}, "<=",
                          c.rate * carry.get(s, 0.0), stock={s: -c.rate}))
        if c.least:                                # boleh dilonggarkan, supaya terlihat bila ini yang membuat model buntu
            m.rows.append(Row(T("Beban minimum {0} ({1})", s.tech, s.built), "beban", {key: 1.0, **{k: -c.least * v for k, v in cap_terms[s].items()}},
                              ">=", c.least * carry.get(s, 0.0), elastic=True, unit=p.flow[t.output].unit, stock={s: -c.least}))
    for s in carry:                                # (27): retrofit paling banyak sebesar sisa stok
        out = {k: -v for k, v in cap_terms[s].items()}
        if out:
            m.rows.append(Row(T("Stok {0} ({1}) yang tersisa" if ("D", s) in out else "Stok {0} ({1}) yang bisa diretrofit", s.tech, s.built), "stok", out, "<=", carry[s], stock={s: -1.0}))
    for s, (v, _) in m.ending.items():
        m.rows.append(Row(T("Perpanjangan umur {0} ({1})", s.tech, s.built), "stok", {("E", s): 1.0}, "<=", v, ending=s))

    scope2 = {"lokasi": {}, "pasar": {}}
    offers, bought = buys(p, year), {k: {} for k in p.flow}       # semua pembelian setiap aliran
    for b in offers:
        if b.kind == "rec":
            continue
        var(b.key, b.price + b.tax + (tau(b.flow) * b.ef(p.basis) if p.carbon_price_scope2 else 0.0), b.flow, 1.0, INF if b.open else 0.0)
        supply[b.flow][b.key] = bought[b.flow][b.key] = 1.0
        by_tech[b.flow][b.name] = {b.key: 1.0}
        add(scope2["lokasi"], b.key, b.loc)
        add(scope2["pasar"], b.key, b.mkt)
        if b.load and b.charge and b.open:         # daya tersambung mengikuti pembelian, di atas yang tetap dibayar
            more = ("C", *b.key)
            var(more, b.charge, b.flow, 1 / b.load)
            m.rows.append(Row(T("Daya tersambung {0}", _seller(b)), "kapasitas", {b.key: 1.0, more: -b.load}, "<=", b.connected * b.load))
    buyer = {b.key: b.flow for b in offers}
    recs = _green(p, m, offers, var, tau, scope2["pasar"])
    for k, f in p.flow.items():
        need = at(f.demand, year)                  # (8), (9)
        terms = dict(supply[k])
        for key, v in use[k].items():
            terms[key] = terms.get(key, 0.0) - v
        name, kind = (T("Permintaan {0}", k), "permintaan") if need > 0 else (T("Neraca {0}", k), "neraca")
        m.rows.append(Row(name, kind, terms, ">=", need, elastic=need > 0, unit=f.unit, priority=1000.0, flow=k))

    def bound(limit, terms, lo, hi, unit="", share_of=None, tag="", **kw):
        for sense, s in ((">=", lo), ("<=", hi)):
            if s is not None:
                label = limit.name + (f" ({tag})" if tag else "")
                if "growth" in kw:
                    kw = {**kw, "growth": (limit, "min" if sense == ">=" else "max")}
                m.rows.append(Row(label, "batas", terms if share_of is None else
                                  _minus(terms, share_of, s), sense, 0.0 if share_of is not None else s,
                                  True, unit, share_of, **kw))

    val = lambda s: None if s is None else at(s, year)

    def emitted(x):
        """Emisi yang dihitung satu batas atau anggaran emisi."""
        parts = [v for k, v in (wide if x.gas == CO2E else co2).items() if x.processes is None or k in x.processes]
        market = scope2[x.basis]
        if x.flows is not None:                    # kunci ("G", REC, pembelian) mengikuti aliran pembeliannya
            market = {k: v for k, v in market.items() if buyer[k[2] if k[0] == "G" else k] in x.flows}
        return _sum(parts + ([market] if x.scope2 else []))

    for x in p.limits:
        if isinstance(x, ShareLimit):              # (10)-(13)
            chosen = _sum(by_tech[x.flow].get(n, {}) for n in x.techs)
            bound(x, chosen, val(x.min), val(x.max), "pangsa", supply[x.flow])
        elif isinstance(x, MixLimit):
            parts = fuel.get((x.tech, x.mix), [])
            total = {key: need for key, need, _ in parts}
            bound(x, {keys[x.flow]: 1.0 for _, _, keys in parts}, val(x.min), val(x.max), "pangsa", total)
        elif isinstance(x, BuildLimit):            # (16)-(19)
            r = {("R", n): 1.0 for n in x.techs}
            bound(x, r, val(x.min), val(x.max), "kapasitas")
            if prev_builds is not None:
                last = sum(prev_builds.get(n, 0.0) for n in x.techs)
                lo, hi = val(x.growth_min), val(x.growth_max)
                bound(x, r, None if lo is None else (1 + lo) * last,
                      None if hi is None else (1 + hi) * max(last, x.seed),
                      "kapasitas", tag="laju", growth=x)
        elif isinstance(x, StockLimit):            # (20), (21)
            own = [s for s in m.states if s.tech in x.techs]
            base = sum(carry.get(s, 0.0) for s in own)
            shift = lambda s: None if val(s) is None else val(s) - base
            bound(x, _sum(cap_terms[s] for s in own), shift(x.min), shift(x.max), "kapasitas", floor=base, stock=dict.fromkeys(own, 1.0))
        elif isinstance(x, SupplyLimit):           # (5), (6)
            unit = p.flow[x.flow].unit
            bound(x, use[x.flow], val(x.min), None, unit)
            bound(x, bought[x.flow], None, val(x.max), unit)
        elif isinstance(x, EmissionLimit):         # (4)
            # target emisi dilonggarkan paling dulu; ukurannya nilai terbesar sepanjang simulasi
            bound(x, emitted(x), None, val(x.max), p.emission_unit,
                  priority=1.0, floor=max((abs(v) for v in values(x.max)), default=0.0))
        elif isinstance(x, EmissionBudget):        # bukan batas tahunan: horizon.py menjumlahkannya antartahun
            if year in x.years(p):
                m.budget[x.name] = emitted(x)
        elif isinstance(x, RetrofitLimit):
            own = {("M", s, t): 1.0 for s, t in moves if s.tech == x.source and t == x.target}
            bound(x, own, None, val(x.max), "kapasitas")

    for b in offers:                               # volume kontrak dan batas daya setiap pemasok
        unit = p.flow[b.flow].unit
        if b.open:
            for name, terms, lo, hi in ((T("Volume {0}", _seller(b)), recs[b.name] if b.kind == "rec" else {b.key: 1.0}, b.lo, b.hi),
                                        (T("Batas daya {0}", _seller(b)), {b.key: 1.0}, None, b.power_max * b.load if b.power_max is not None and b.load else None)):
                for sense, s in ((">=", lo), ("<=", hi)):
                    if s is not None:
                        m.rows.append(Row(name, "batas", terms, sense, s, True, unit))
    if plan is not None:
        _follow(p, m, plan(m), by_tech, fuel, recs)

    m.ties = {("M", s, target): (m.cost["M", s, target], year - s.built) for s, target in moves}
    m.ties |= {("D", s): (m.cost["D", s], 1 + years_left(p.tech[s.tech], s, year)) for s in quit_}
    m.settle(max((abs(c) * m.natural[k] for k, c in m.cost.items()), default=0.0))
    for r in m.rows:
        r.size = r.scale(m.natural) or 1.0
    return m


def _seller(b) -> str:
    return T("Beli {0}", b.flow) if b.name == PURCHASE else b.name


def _green(p, m, offers, var, tau, market) -> dict:
    """REC: setiap satuan menutup satu satuan listrik yang dibeli, sehingga emisi berbasis pasarnya nol. Mengembalikan {REC: {kunci: 1}}."""
    out, cover = {}, {}
    for r in (b for b in offers if b.kind == "rec"):
        out[r.name] = {}
        for b in offers:
            if b.kind != "rec" and b.flow == r.flow and b.mkt > 0 and b.open:
                key = ("G", r.name, b.key)
                var(key, r.price - (tau(b.flow) * b.mkt if p.carbon_price_scope2 and p.basis == "pasar" else 0.0), r.flow, 1.0, INF if r.open else 0.0)
                out[r.name][key] = cover.setdefault(b.key, {})[key] = 1.0
                market[key] = -b.mkt
    for key, terms in cover.items():
        m.rows.append(Row(T("REC paling banyak sebesar pembelian"), "kapasitas", {**terms, key: -1.0}, "<=", 0.0))
    return out


def _follow(p, m, plan: Fixed, by_tech, fuel, recs) -> None:
    """Memaksa keputusan yang diisi pengguna. Barisnya boleh dilonggarkan, supaya terlihat bila rencananya yang membuat model buntu."""
    def equal(name, terms, amount, unit="", share_of=None, senses=("<=", ">=")):
        for sense in senses:
            m.rows.append(Row(name, "rencana", terms, sense, amount, True, unit, share_of, 100.0))

    for k, shares in plan.shares.items():
        total = _sum(by_tech[k].get(n, {}) for n in shares)
        for n in list(shares)[:-1]:                # yang terakhir mengikuti sisanya
            equal(T("Pangsa {0}: {1}", k, T("Beli dari luar") if n == PURCHASE else n), _minus(by_tech[k].get(n, {}), total, shares[n]), 0.0, "pangsa", total)
    for (tech, mix), shares in plan.mixes.items():
        for key, need, keys in fuel.get((tech, mix), ()):
            for k in list(shares)[:-1]:
                equal(T("Campuran {0} di {1}: {2}", mix, tech, k), {keys[k]: 1.0, key: -need * shares[k]}, 0.0, "pangsa", {key: need})
    given = {key for _, keys, _ in plan.amounts for key in keys}
    for key in m.upper:
        if key[0] == "R" and key[1] in plan.techs and (amount := plan.builds.get(key[1], 0.0)) > 0:
            more = m.upper[key] > 0                # yang tidak boleh dibangun tetap dibangun sebanyak rencananya, seperti mode accounting
            m.upper[key] = INF
            equal(T("Rencana pembangunan {0}", key[1]), {key: 1.0}, amount, "kapasitas", senses=(">=",) if more else ("<=", ">="))
        elif key[0] in "MDE" and (key[2] if key[0] == "M" else key[1].tech) in plan.techs:
            m.upper[key] = INF if key in given else 0.0
    for name, keys, amount in plan.amounts:
        equal(name, dict.fromkeys(keys, 1.0), amount, "kapasitas")
    for n, amount in (plan.rec or {}).items():
        equal(T("Pembelian REC {0}", n), recs[n], amount)


def _round2(x) -> float:
    """Pangkat dua terdekat, supaya membagi dengannya tidak mengubah satu digit pun."""
    return 2.0 ** round(math.log2(x)) if x > 0 else 1.0


def _levels(p: Project, year: int, carry: dict, coefs: dict) -> dict:
    """Perkiraan jumlah setiap aliran, dari permintaan ke hulu. Hanya untuk menentukan ketelitian, bukan hasil."""
    psi = {k: at(f.supply_rate, year) for k, f in p.flow.items()}
    level = {k: at(f.demand, year) / psi[k] for k, f in p.flow.items()}
    for x in p.limits:
        if isinstance(x, SupplyLimit) and x.min is not None:
            level[x.flow] = max(level[x.flow], at(x.min, year) or 0.0)
    for s in p.suppliers:
        if s.min is not None and s.open(year):
            level[s.flow] = max(level[s.flow], at(s.min, year) or 0.0)

    def spread():
        for _ in range(min(len(level), 12)):
            changed = False
            for s, c in coefs.items():
                k = p.tech[s.tech].output
                a = level[k] / (c.out[k] * psi[k])
                need = [(j, a * u.qty) for j, u in c.inputs.items()] + [(j, a * n * u.qty) for n, opts in c.mixes.values() for j, u in opts.items()]
                for j, v in need + [(j, a * q * psi[j]) for j, q in c.out.items()]:
                    if v > level[j] * (1 + 1e-9):
                        level[j], changed = v, True
            if not changed:
                break
    spread()
    for s, cap in carry.items():                   # yang belum dibutuhkan: menurut kapasitasnya
        k = p.tech[s.tech].output
        if level[k] == 0:
            level[k] = cap * coefs[s].rate * coefs[s].out[k] * psi[k]
    spread()
    return {k: v or 1.0 for k, v in level.items()}


def _sum(parts):
    out = {}
    for d in parts:
        for k, v in d.items():
            out[k] = out.get(k, 0.0) + v
    return out


def _minus(a, b, factor):
    return _sum([a, {k: -factor * v for k, v in b.items()}])


# ---- Penyelesaian ---------------------------------------------------------

class SolverError(RuntimeError):
    pass


def _run(cost, upper, rows, integers=()):
    """rows = [(indeks, koefisien, bawah, atas)]. Mengembalikan (status, x, harga bayangan setiap baris)."""
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = len(cost), len(rows)
    lp.col_cost_ = np.asarray(cost, float)
    lp.col_lower_, lp.col_upper_ = np.zeros(len(cost)), np.asarray(upper, float)
    lp.row_lower_ = np.array([r[2] for r in rows], float)
    lp.row_upper_ = np.array([r[3] for r in rows], float)
    lp.a_matrix_.format_ = highspy.MatrixFormat.kRowwise
    lp.a_matrix_.start_ = np.cumsum([0] + [len(r[0]) for r in rows]).astype(np.int32)
    lp.a_matrix_.index_ = np.array([i for r in rows for i in r[0]], np.int32)
    lp.a_matrix_.value_ = np.array([v for r in rows for v in r[1]], float)
    # Presolve kadang tidak membedakan dua kegagalan; dua cara terakhir untuk model yang angkanya sangat timpang
    for options in ({}, dict(presolve="off"), dict(presolve="off", simplex_scale_strategy=0), dict(solver="ipm")):
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("threads", 1)
        h.setOptionValue("primal_feasibility_tolerance", 1e-9)
        h.setOptionValue("dual_feasibility_tolerance", 1e-9)
        for name, value in options.items():
            h.setOptionValue(name, value)
        if integers:
            h.setOptionValue("mip_rel_gap", 1e-8)
            h.setOptionValue("mip_abs_gap", 0.0)
            V = highspy.HighsVarType
            lp.integrality_ = [V.kInteger if i in integers else V.kContinuous for i in range(len(cost))]
        h.passModel(lp)
        h.run()
        status = h.getModelStatus()
        S = highspy.HighsModelStatus
        if status == S.kOptimal:
            s = h.getSolution()
            return "optimal", np.array(s.col_value), list(s.row_dual)
        if status == S.kInfeasible:
            return "infeasible", None, None
        if status == S.kUnbounded:
            return "unbounded", None, None
    raise SolverError(T("Solver berhenti dengan status {0}.", h.modelStatusToString(status)))


def solve(m: YearModel, rows=None, relax=False):
    """Menyelesaikan model. `relax` mencari pelanggaran sekecil mungkin, lalu biaya terendah.

    Solver punya ambang tetap, misalnya mengabaikan koefisien di bawah 1e-9. Karena itu setiap keputusan, batas, dan
    biaya dibagi ukuran wajarnya dulu, sehingga hasilnya sama untuk satuan apa pun yang dipilih pengguna.
    """
    rows = m.rows if rows is None else rows
    col, usual = {k: i for i, k in enumerate(m.cost)}, list(m.natural.values())
    money = _round2(100 / m.top)
    n, cost = len(col), [min(c * u * money, 1e10) for c, u in zip(m.cost.values(), usual)]      # yang semahal itu tidak dipilih
    upper = list(m.upper.values())                 # hanya nol atau tak terbatas, jadi tidak perlu dibagi
    data, weight, by = [], [], [1.0 / _round2(r.size) for r in rows]
    for r, z in zip(rows, by):
        idx = [col[k] for k in r.terms]
        val, rhs = [c * usual[i] * z for i, c in zip(idx, r.terms.values())], r.rhs * z
        if relax and r.elastic:
            idx, val = idx + [n + len(weight)], val + [1.0 if r.sense == ">=" else -1.0]
            weight.append(r.priority)
        data.append((idx, val, rhs, INF) if r.sense == ">=" else (idx, val, -INF, rhs))
    k = len(weight)
    whole = {"integers": {col[k] for k in m.integers}} if m.integers else {}
    if relax:
        status, x, _ = _run([0.0] * n + weight, upper + [INF] * k, data, **whole)
        if status != "optimal":
            raise SolverError(T("Model tidak punya solusi walaupun semua batas dilonggarkan."))
        least = float(np.dot(weight, x[n:]))
        slack = list(range(n, n + k))
        data.append((slack, weight, -INF, least * (1 + 1e-8) + 1e-10))
        status, x2, _ = _run(cost + [0.0] * k, upper + [INF] * k, data, **whole)
        x = x2 if status == "optimal" else x
    else:
        status, x, price = _run(cost, upper, data, **whole)
        if rows is m.rows:
            m.price = None if price is None else [y * z / money if abs(y) > 1e-7 else 0.0 for y, z in zip(price, by)]
        if status != "optimal":
            return status, None
    return "optimal", {key: float(x[i] * usual[i]) for key, i in col.items() if x[i] > 1e-11}


def best(m: YearModel) -> tuple:
    """(status, x). Diselesaikan lagi selama ukuran wajarnya ternyata meleset. Bila bertentangan, `x` yang pelanggarannya terkecil."""
    for _ in range(10):
        status, x = solve(m)
        if status == "unbounded":
            break
        if status == "infeasible":
            _, x = solve(m, relax=True)
        if not m.refit(x, wide=10 if status == "infeasible" else 1e4):
            break
    return status, x


def conflict(m: YearModel) -> list:
    """Kumpulan batas terkecil yang saling bertentangan: bila satu dilepas, model punya solusi."""
    hard = [r for r in m.rows if not r.elastic]
    keep = [r for r in m.rows if r.elastic]
    for r in list(keep):
        rest = [q for q in keep if q is not r]
        if solve(m, hard + rest)[0] == "infeasible":
            keep = rest
    return keep


def active(m: YearModel, x: dict, tol=1e-6) -> list:
    """Batas yang sudah mentok (R-06). `harga`: penghematan biaya bila batasnya dilonggarkan satu satuan; None bila tidak diketahui."""
    out = []
    for i, r in enumerate(m.rows):
        if r.kind == "batas" and abs(r.value(x) - r.rhs) <= r.tolerance(x, tol):
            out.append(dict(tahun=m.year, batas=r.name, arah="minimum" if r.sense == ">=" else "maksimum",
                            harga=None if m.price is None else abs(float(m.price[i]))))
    return out


def flow_prices(m: YearModel) -> list:
    """Biaya satu satuan tambahan setiap aliran menurut optimasi (harga bayangan neracanya)."""
    if m.price is None:
        return []
    return [dict(tahun=m.year, aliran=r.flow, harga=float(m.price[i])) for i, r in enumerate(m.rows) if r.flow]


def violations(m: YearModel, x: dict, tol=1e-6) -> list:
    """Batas yang dilanggar oleh `x`, dengan besar pelanggaran dalam satuannya."""
    out = []
    for r in m.rows:
        v = r.violation(x)
        if v <= r.tolerance(x, tol):
            continue
        unit, amount = r.unit, v
        if r.share_of is not None:                 # ubah ke poin persentase
            total = sum(c * x.get(k, 0.0) for k, c in r.share_of.items())
            amount, unit = (100 * v / total if total else 0.0), T("poin persentase")
        out.append(dict(tahun=m.year, batas=r.name, jenis=r.kind, arah=T("kurang dari minimum") if r.sense == ">="
                        else T("melebihi maksimum"), besar=amount, satuan=unit))
    return out
