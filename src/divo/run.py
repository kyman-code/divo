"""Dua mode hitung: optimasi biaya per tahun dan accounting berdasarkan pangsa pengguna."""
from __future__ import annotations

import math
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field

import numpy as np

from .bahasa import T
from .gases import CO2E
from .model import PURCHASE, REST, DataError, EmissionBudget, EmissionLimit, Project, State, at, validate, values
from .physics import buys, carry_over, coef, ended, evaluate, initial_stock
from .yearly import Fixed, active, best, build_year, conflict, flow_prices, violations

TABLES = ("aktivitas", "aliran_teknologi", "emisi", "neraca", "pembangunan", "biaya", "emisi_total", "pensiun", "perpanjangan", "pembelian", "emisi_gas")


@dataclass
class Result:
    project: Project
    scenario: str
    mode: str
    tables: dict = field(default_factory=lambda: {k: [] for k in TABLES})
    violations: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)   # [{tahun, batas: [nama]}]
    notes: list = field(default_factory=list)
    decisions: dict = field(default_factory=dict)   # {tahun: x}
    stocks: dict = field(default_factory=dict)      # {tahun: stok setelah pembangunan}
    active: list = field(default_factory=list)      # batas yang mentok, lihat yearly.active
    prices: list = field(default_factory=list)      # biaya satu satuan tambahan setiap aliran
    horizon: str = "tahunan"                        # "tahunan" | "seluruh" (horizon.py)
    lost: dict = field(default_factory=dict)        # {tahun: kapasitas yang umurnya habis}
    plants: dict = field(default_factory=dict)      # {pabrik: Result}; tabel di atas jumlah semuanya (plants.py)

    @property
    def feasible(self) -> bool:
        return not self.violations

    def series(self, table: str, column: str, **where) -> dict:
        """Jumlah satu kolom per tahun, misalnya series("neraca", "beli", aliran="Batu bara")."""
        out = {y: 0.0 for y in self.project.years}
        for r in self.tables[table]:
            if all(r[k] == v for k, v in where.items()):
                out[r["tahun"]] += r[column]
        return out

    def _store(self, year, x, stock, assets, m):
        self.active += active(m, x)
        self.prices += flow_prices(m)
        self.decisions[year], self.stocks[year], self.lost[year] = x, stock, m.lost
        for k, rows in evaluate(self.project, year, x, stock, assets, m.lost).items():
            self.tables[k] += rows
        for b in self.tables["neraca"][-len(self.project.flows):]:
            f = self.project.flow[b["aliran"]]
            main = any(t.output == f.name for t in self.project.techs)
            if main and b["kelebihan"] > 1e-6 * (b["produksi"] + b["beli"]):
                self.notes.append(T("{0}: produksi {1} berlebih {2} {3}.", year, f.name, format(b['kelebihan'], ".4g"), f.unit))


def emitted(r: Result, x: EmissionBudget) -> float:
    """Jumlah emisi yang dihitung anggaran `x` di sepanjang tahunnya."""
    years = x.years(r.project)
    col = "co2e" if x.gas == CO2E and r.project.ghg == CO2E else "bersih"
    total = sum(e[col] for e in r.tables["emisi"] if e["tahun"] in years and (x.processes is None or e["proses"] in x.processes))
    if x.scope2:
        col = "scope2_pasar" if x.basis == "pasar" else "scope2"
        if x.flows is None:
            total += sum(e[col] for e in r.tables["emisi_total"] if e["tahun"] in years)
        else:
            total += sum(e[col] for e in r.tables["pembelian"] if e["tahun"] in years and e["aliran"] in x.flows)
    return total


def check_budgets(r: Result) -> None:
    """Anggaran karbon diperiksa sesudah dihitung. Optimasi tahun demi tahun tidak memakainya, jadi cukup diberi tahu."""
    p = r.project
    for x in (x for x in p.limits if isinstance(x, EmissionBudget)):
        total = emitted(r, x)
        if r.mode != "accounting" and r.horizon != "seluruh":
            r.notes.append(T("Anggaran karbon '{0}' hanya diperhitungkan pada optimasi seluruh periode. Jumlah emisinya di sini {1} {2}, anggarannya {3} {2}.",
                             x.name, format(total, ".6g"), p.emission_unit, format(x.max, ".6g")))
        elif total - x.max > 1e-6 * max(abs(x.max), abs(total)):
            r.violations.append(dict(tahun=x.years(p)[-1], batas=x.name, jenis="batas", arah=T("melebihi maksimum"),
                                     besar=total - x.max, satuan=p.emission_unit))


def _builds(x):
    out = defaultdict(float)
    for key, v in x.items():
        if key[0] == "R":
            out[key[1]] += v
    return out


def optimize(p: Project, scenario: str = "", tick=None, plan: Plan | None = None, fixed: tuple | None = None) -> Result:
    """Kombinasi teknologi berbiaya terendah, tahun demi tahun. `tick(tahun)` dipanggil sebelum setiap tahun dihitung.

    `plan` dan `fixed` = ({aliran}, {teknologi}): bagian yang pangsanya mengikuti rencana pengguna (T10-6). Sisanya tetap dioptimalkan.
    """
    validate(p)
    if plan is not None:
        suppliers = _check_plan(p, plan, *fixed)
    res = Result(p, scenario or p.name, "optimasi")
    stock, prev, assets = initial_stock(p), None, []
    for year in p.years:
        if tick:
            tick(year)
        carry = stock if prev is None else carry_over(p, stock, year)
        m = build_year(p, year, carry, prev, ended(p, stock, carry), None if plan is None else lambda m: _fixed_year(p, plan, suppliers, fixed, m, res))
        status, x = best(m)
        if status == "unbounded":
            raise DataError([T("Tahun {0}: biaya bisa turun tanpa batas. Periksa subsidi, harga karbon, dan teknologi beremisi negatif; tambahkan batas pembangunan atau batas pasokan.", year)])
        if status == "infeasible":
            res.conflicts.append(dict(tahun=year, batas=list(dict.fromkeys(r.name for r in conflict(m)))))
            res.violations += violations(m, x)
        stock = m.stock_after(x)
        res._store(year, x, stock, assets, m)
        prev = _builds(x)
    for x in p.limits:
        if isinstance(x, EmissionLimit) and len({round(v, 12) for v in values(x.max)}) > 1:
            res.notes.append(T("Batas '{0}' berubah antartahun. Optimasi per tahun tidak melihat tahun berikutnya, sehingga investasi untuk batas yang lebih ketat bisa datang terlambat.", x.name))
    if plan is None:                               # mode optimasi sebagian diperiksa sesudah modenya diberi nama, di book.run
        check_budgets(res)
    return res


# ---- Accounting -----------------------------------------------------------

@dataclass
class Plan:
    """Keputusan pengguna untuk mode accounting.

    shares   : {aliran: {teknologi atau "(beli)": pangsa atau "sisanya"}}
    mixes    : {(teknologi, campuran): {aliran: pangsa atau "sisanya"}}
    builds   : {teknologi: {tahun: kapasitas baru}}; kekurangannya dibangun otomatis
    retrofits: {(asal, tujuan): {tahun: kapasitas}}, atau asal berupa State untuk angkatan tertentu
    early    : {teknologi atau State: {tahun: kapasitas yang dipensiunkan dini}}; yang tertua lebih dulu
    longer   : {teknologi atau State: {tahun: kapasitas habis umur yang diperpanjang}}
    rec      : {REC: jumlah listrik yang ditutup per tahun}
    Tiga isian berikut biasanya berasal dari salinan hasil optimasi:
    vintages : {(teknologi, tahun): {State: porsi aktivitas}}
    state_mix: {(State, campuran, tahun): {aliran: porsi}}
    surplus  : {aliran: {tahun: kelebihan produksi}}
    copied_mixes: isi `mixes` saat disalin; `state_mix` hanya dipakai selama `mixes` belum diubah
    """
    shares: dict = field(default_factory=dict)
    mixes: dict = field(default_factory=dict)
    builds: dict = field(default_factory=dict)
    retrofits: dict = field(default_factory=dict)
    vintages: dict = field(default_factory=dict)
    state_mix: dict = field(default_factory=dict)
    surplus: dict = field(default_factory=dict)
    copied_mixes: dict = field(default_factory=dict)
    early: dict = field(default_factory=dict)
    longer: dict = field(default_factory=dict)
    rec: dict = field(default_factory=dict)


def _fill(where, shares, year):
    """Mengisi "sisanya" dan memastikan jumlahnya 100%."""
    rest = [k for k, s in shares.items() if s == REST]
    out = {k: at(s, year) for k, s in shares.items() if s != REST}
    total = sum(out.values())
    if len(rest) > 1:
        raise DataError([T("{0}: hanya satu isian yang boleh '{1}'.", where, REST)])
    if any(v < -1e-9 for v in out.values()):
        raise DataError([T("{0}, {1}: pangsa tidak boleh negatif.", where, year)])
    if rest:
        if total > 1 + 1e-9:
            raise DataError([T("{0}, {1}: pangsa sudah {2}%, tidak ada tempat untuk '{3}'.", where, year, format(100 * total, ".4g"), rest[0])])
        out[rest[0]] = max(0.0, 1 - total)
    elif abs(total - 1) > 1e-6:
        raise DataError([T("{0}, {1}: pangsa berjumlah {2}%, harus 100%.", where, year, format(100 * total, ".4g"))])
    return out


def _check_plan(p: Project, plan: Plan, flows=None, techs=None) -> dict:
    """Pemasok utama setiap aliran, sekaligus pemeriksaan isian. `flows` dan `techs`: hanya bagian itu yang harus lengkap."""
    bad, suppliers = [], {k: p.sellers(k) for k in p.flow}
    for k, sh in plan.shares.items():
        if k not in p.flow:
            bad.append(T("Pangsa: aliran '{0}' belum ada.", k))
            continue
        bad += [T("Pangsa {0}: '{1}' bukan pemasok utama aliran ini.", k, n) for n in sh if n not in suppliers[k]]
    for k, names in suppliers.items():
        if len(names) > 1 and k not in plan.shares and (flows is None or k in flows):
            bad.append(T("Pangsa {0}: belum diisi, padahal pemasoknya lebih dari satu ({1}).", k, ', '.join(names)))
    for (tech, mix), sh in plan.mixes.items():
        m = next((m for m in p.tech[tech].mixes if m.name == mix), None) if tech in p.tech else None
        if m is None:
            bad.append(T("Campuran '{0}' di '{1}' belum ada.", mix, tech))
        else:
            bad += [T("Campuran {0} di {1}: '{2}' bukan pilihannya.", mix, tech, k) for k in sh if k not in m.options]
    for t in (t for t in p.techs if techs is None or t.name in techs):
        bad += [T("Campuran {0} di {1}: pangsa belum diisi.", m.name, t.name) for m in t.mixes
                if len(m.options) > 1 and (t.name, m.name) not in plan.mixes]
    for tech in plan.builds:
        if tech not in p.tech:
            bad.append(T("Rencana pembangunan: teknologi '{0}' belum ada.", tech))
    for (src, dst) in plan.retrofits:
        name = src.tech if isinstance(src, State) else src
        if dst not in p.tech or all(r.source != name for r in p.tech[dst].retrofits):
            bad.append(T("Rencana retrofit: '{0}' ke '{1}' tidak tersedia.", name, dst))
    for plans, way, label in ((plan.early, "dini", T("Rencana pensiun dini")), (plan.longer, "perpanjang", T("Rencana perpanjangan"))):
        for src in plans:
            name = src.tech if isinstance(src, State) else src
            if name not in p.tech or p.tech[name].replace != way:
                bad.append(T("{0}: cara pergantian '{1}' harus '{2}'.", label, name, T(way)))
    bad += [T("Pembelian REC: '{0}' belum ada.", n) for n in plan.rec if n not in p.supplier or p.supplier[n].kind != "rec"]
    if bad:
        raise DataError(bad)
    return suppliers


def _fixed_year(p, plan, suppliers, fixed, m, res) -> Fixed:
    """Rencana pengguna untuk satu tahun, dalam bentuk yang dipakai `build_year`."""
    flows, techs = fixed
    year, out = m.year, Fixed(techs=set(techs))
    out.shares = {k: _fill(T("Pangsa {0}", k), plan.shares[k], year) for k in p.flow if k in flows and len(suppliers[k]) > 1}
    for t in p.techs:
        if t.name in techs:
            out.mixes |= {(t.name, x.name): {k: v.get(k, 0.0) for k in x.options} for x in t.mixes if len(x.options) > 1
                          for v in (_fill(T("Campuran {0} di {1}", x.name, t.name), plan.mixes[t.name, x.name], year),)}
            out.builds[t.name] = plan.builds.get(t.name, {}).get(year, 0.0)
    pick = lambda pool, src: [s for s in pool if (s == src if isinstance(src, State) else s.tech == src)]
    for (src, dst), amounts in plan.retrofits.items():
        if dst in techs and amounts.get(year, 0.0) > 0:
            pool = pick(m.carry, src)
            out.amounts.append((T("Rencana retrofit {0}", dst), [("M", s, dst) for s in pool], min(amounts[year], sum(m.carry[s] for s in pool))))
    for plans, pool_of, key, name in ((plan.early, {} if year == p.base_year else m.carry, "D", T("Rencana pensiun dini")), (plan.longer, {s: v for s, (v, _) in m.ending.items()}, "E", T("Rencana perpanjangan"))):
        for src, amounts in plans.items():
            tech = src.tech if isinstance(src, State) else src
            if tech in techs and amounts.get(year, 0.0) > 0 and (pool := pick(pool_of, src)):
                out.amounts.append((T("{0} {1}", name, tech), [(key, s) for s in pool], min(amounts[year], sum(pool_of[s] for s in pool))))
    if any(s.kind == "rec" and s.flow in flows for s in p.suppliers):
        out.rec = {s.name: at(plan.rec.get(s.name, 0.0), year) for s in p.suppliers if s.kind == "rec" and s.flow in flows}
    return out


def account(p: Project, plan: Plan, scenario: str = "", tick=None) -> Result:
    """Menghitung mundur dari permintaan memakai pangsa yang diisi pengguna."""
    validate(p)
    suppliers = _check_plan(p, plan)
    res = Result(p, scenario or p.name, "accounting")
    stock, prev, assets = initial_stock(p), None, []
    for year in p.years:
        if tick:
            tick(year)
        carry = stock if prev is None else carry_over(p, stock, year)
        m = build_year(p, year, carry, prev, ended(p, stock, carry))
        x = _account_year(p, plan, suppliers, m, res)
        for _ in range(10):
            if not m.refit(x, 0.0):
                break
        res.violations += violations(m, x)
        stock = m.stock_after(x)
        res._store(year, x, stock, assets, m)
        prev = _builds(x)
    check_budgets(res)
    return res


def _account_year(p, plan, suppliers, m, res):
    year, x = m.year, {}
    # 1. Retrofit dan pembangunan yang direncanakan
    left = dict(m.carry)
    for (src, dst), amounts in plan.retrofits.items():
        want = amounts.get(year, 0.0)
        if want <= 0:
            continue
        pool = [s for s in m.carry if (s == src if isinstance(src, State) else s.tech == src)]
        have = sum(left[s] for s in pool)
        if want > have + 1e-9 * max(want, sum(m.carry[s] for s in pool)):
            name = src.tech if isinstance(src, State) else src
            res.notes.append(T("{0}: retrofit {1} ke {2} diminta {3}, stok yang tersisa hanya {4}.", year, name, dst, format(want, ".4g"), format(have, ".4g")))
        for s in pool:
            move = min(want, have) * left[s] / have if have else 0.0
            if move > 0:
                x[("M", s, dst)] = x.get(("M", s, dst), 0.0) + move
        for s in pool:
            left[s] -= min(want, have) * left[s] / have if have else 0.0
    def take(plans, pool_of, key, what):
        """Pensiun dini dan perpanjangan: yang tertua lebih dulu, paling banyak sebesar yang tersisa."""
        for src, amounts in plans.items():
            want = amounts.get(year, 0.0)
            if want <= 0:
                continue
            name = src.tech if isinstance(src, State) else src
            pool = sorted((s for s in pool_of if (s == src if isinstance(src, State) else s.tech == src)), key=lambda s: (s.built, s))
            have, rest = sum(pool_of[s] for s in pool), want
            if want > have + 1e-9 * want:
                res.notes.append(T("{0}: {1} {2} diminta {3}, yang tersedia hanya {4}.", year, what, name, format(want, ".4g"), format(have, ".4g")))
            for s in pool:
                part = min(rest, pool_of[s])
                if part > 0:
                    x[(key, s)] = x.get((key, s), 0.0) + part
                    pool_of[s] -= part
                    rest -= part

    first = year == p.base_year                    # stok tahun awal adalah data, jadi belum bisa dipensiunkan
    take(plan.early, {} if first else left, "D", T("pensiun dini"))
    take(plan.longer, {s: v for s, (v, _) in m.ending.items()}, "E", T("perpanjangan umur"))
    for tech, amounts in plan.builds.items():
        if amounts.get(year, 0.0) > 0:
            x[("R", tech)] = amounts[year]
            if not p.tech[tech].open(year):
                res.notes.append(T("{0}: {1} direncanakan dibangun, padahal baru tersedia mulai {2}.", year, tech, p.tech[tech].start))

    coefs = {s: coef(p, s, year) for s in m.states}
    own = {t.name: [s for s in m.states if s.tech == t.name] for t in p.techs}
    fuels = {s: {n: _mix_shares(p, plan, s, n, opts, year) for n, (_, opts) in c.mixes.items()} for s, c in coefs.items()}
    share = {k: _fill(T("Pangsa {0}", k), plan.shares.get(k) or {names[0]: 1.0}, year) if names else {}
             for k, names in suppliers.items()}
    flows = list(p.flow)
    pos = {k: i for i, k in enumerate(flows)}
    psi = {k: at(f.supply_rate, year) for k, f in p.flow.items()}
    want = np.array([at(p.flow[k].demand, year) + plan.surplus.get(k, {}).get(year, 0.0) for k in flows])

    # 2. Pembagian antarangkatan bergantung pada kapasitas baru, jadi dihitung berulang sampai tetap
    weights = {t: _weights(own[t], plan.vintages.get((t, year)), m.stock_after(x), coefs, m) for t in own}
    planned = {t: x.get(("R", t), 0.0) for t in own}
    for _ in range(500):
        level = _solve_chain(p, flows, pos, psi, want, share, own, coefs, fuels, weights, year)
        stock, change = m.stock_after(x), 0.0
        for t, states in own.items():
            new = State(t, year, year)
            rate = coefs[new].rate
            room = {s: stock[s] * coefs[s].rate for s in states}
            room[new] -= rate * x.get(("R", t), 0.0)              # tanpa pembangunan otomatis
            room[new] += rate * planned[t]
            split = _allocate(level[t], weights[t], room, new)
            extra = max(0.0, split[new] - room[new]) / rate if p.tech[t].can_build(year) else 0.0
            build = planned[t] + extra
            change = max(change, abs(build - x.get(("R", t), 0.0)) / (max(build, level[t] / rate, sum(room.values()) / rate) or 1.0))
            x[("R", t)] = build
            if level[t] > 0:
                fresh = {s: v / level[t] for s, v in split.items()}
                change = max([change] + [abs(fresh[s] - weights[t].get(s, 0.0)) for s in states])
                weights[t] = fresh
        if change < 1e-12:
            break
    else:
        raise RuntimeError(T("Tahun {0}: pembagian kapasitas tidak mencapai titik tetap.", year))

    # 3. Susun keputusan lengkap
    for t, states in own.items():
        for s in states:
            a = weights[t].get(s, 0.0) * level[t]
            if a > 0:
                x[("X", s)] = a
                for n, (need, _) in coefs[s].mixes.items():
                    for k, v in fuels[s][n].items():
                        x[("F", s, n, k)] = need * a * v
    offers = buys(p, year)
    for b in offers:
        if b.kind != "rec":
            x[b.key] = level[("beli", b.flow, b.name)]
            if b.load and b.charge:
                x[("C", *b.key)] = max(0.0, x[b.key] / b.load - b.connected)
            if not b.open and x[b.key] > 0:
                res.notes.append(T("{0}: {1} dipakai di luar masa kontraknya.", year, b.name))
    _cover(plan, offers, x, year, res)
    return {k: v for k, v in x.items() if v > 0}


def _cover(plan, offers, x, year, res) -> None:
    """Membagi REC ke pembelian yang emisinya paling tinggi lebih dulu, paling banyak sebesar pembeliannya."""
    left = {b.key: x[b.key] for b in offers if b.kind != "rec" and b.mkt > 0}
    order = sorted((b for b in offers if b.key in left), key=lambda b: -b.mkt)
    for r in (b for b in offers if b.kind == "rec"):
        want = rest = at(plan.rec.get(r.name, 0.0), year) if r.open else 0.0
        for b in order:
            part = min(rest, left[b.key]) if b.flow == r.flow else 0.0
            if part > 0:
                x[("G", r.name, b.key)] = part
                left[b.key] -= part
                rest -= part
        if rest > 1e-9 * want:
            res.notes.append(T("{0}: {1} direncanakan {2}, tetapi yang bisa ditutup hanya {3}.", year, r.name, format(want, ".4g"), format(want - rest, ".4g")))


def _mix_shares(p, plan, s, name, options, year):
    given = plan.mixes.get((s.tech, name)) or {next(iter(options)): 1.0}
    share = _fill(T("Campuran {0} di {1}", name, s.tech), given, year)
    copied = plan.state_mix.get((s, name, year))
    if copied:                                     # rincian per angkatan gugur bila pangsanya diubah pengguna
        before = plan.copied_mixes.get((s.tech, name), given)
        if all(abs(at(before[k], year) - share.get(k, 0.0)) <= 1e-9 for k in before if before[k] != REST):
            return copied
    return share


def _weights(states, copied, stock, coefs, m):
    """Porsi awal tiap angkatan: dari salinan, atau sebanding dengan kapasitas."""
    if copied:
        return {s: copied.get(s, 0.0) for s in states}
    room = {s: stock[s] * coefs[s].rate for s in states}
    total = sum(room.values())
    if total > 0:
        return {s: v / total for s, v in room.items()}
    return {s: 1.0 if s.built == m.year == s.perf else 0.0 for s in states}


def _allocate(total, weights, room, new):
    """Membagi aktivitas menurut `weights`; yang melebihi kapasitas pindah ke sisa ruang, lalu ke pabrik baru."""
    split = {s: total * weights.get(s, 0.0) for s in room}
    over = 0.0
    for s in room:
        if s != new and split[s] > room[s]:
            over += split[s] - room[s]
            split[s] = room[s]
    spare = {s: max(0.0, room[s] - split[s]) for s in room}
    free = sum(spare.values())
    excess_new = max(0.0, split[new] - room[new])
    if excess_new:                                 # isi dulu kapasitas lama yang menganggur
        split[new] -= excess_new
        over += excess_new
    fill = min(over, free)
    if free > 0:
        for s in room:
            split[s] += fill * spare[s] / free
    split[new] += over - fill
    return split


def _solve_chain(p, flows, pos, psi, want, share, own, coefs, fuels, weights, year):
    """Kebutuhan setiap aliran dari produk akhir ke hulu, termasuk aliran yang berputar."""
    n = len(flows)
    use, by, main = {}, {}, {}
    for t, states in own.items():
        w, u, b = weights[t], np.zeros(n), np.zeros(n)
        for s in states:
            c, v = coefs[s], w.get(s, 0.0)
            if not v:
                continue
            for k, q in c.inputs.items():
                u[pos[k]] += v * q.qty
            for name, (need, opts) in c.mixes.items():
                for k, part in fuels[s][name].items():
                    u[pos[k]] += v * need * part * opts[k].qty
            for k, q in c.out.items():
                b[pos[k]] += v * q * psi[k]
        i = pos[p.tech[t].output]
        main[t], b[i] = float(b[i]), 0.0
        use[t], by[t] = u, b
    link = np.zeros((n, n))                        # kebutuhan setiap aliran per satuan aliran lain
    for t in own:
        k = p.tech[t].output
        if sh := share[k].get(t, 0.0):
            link[:, pos[k]] += sh / main[t] * (use[t] + by[t])
    usual = want.copy()                            # ukuran wajar, supaya ketelitian tidak bergantung pada satuan
    for _ in range(min(n, 12)):
        usual = np.maximum(usual, (link * usual).max(axis=1))
    usual = np.array([2.0 ** round(math.log2(v)) if v > 0 else 1.0 for v in usual])
    active = np.ones(n, bool)
    for _ in range(n + 1):
        a = np.eye(n)
        for t in own:
            k = p.tech[t].output
            sh = share[k].get(t, 0.0)
            if sh and active[pos[k]]:
                a[:, pos[k]] -= sh / main[t] * (use[t] - by[t])
        off = ~active
        a[off] = np.eye(n)[off]
        need = np.linalg.solve(a * usual / usual[:, None], np.where(active, want, 0.0) / usual) * usual
        neg = active & (need < -1e-9 * usual)
        if not neg.any():
            break
        for i in np.flatnonzero(neg):              # produk samping sudah mencukupi, sisanya jadi kelebihan
            if not any(by[t][i] > 0 for t in own):
                raise DataError([T("Tahun {0}: rantai {1} memakai produknya sendiri lebih banyak daripada yang dihasilkan.", year, flows[i])])
        active &= ~neg
    need = [float(v) for v in np.where(need > 1e-12 * usual, need, 0.0)]
    level = {t: share[p.tech[t].output].get(t, 0.0) * need[pos[p.tech[t].output]] / main[t] for t in own}
    for k in flows:
        for n in share[k]:
            if n == PURCHASE or n in p.supplier:
                level[("beli", k, n)] = share[k][n] * need[pos[k]]
    return level


def copy_to_plan(r: Result) -> Plan:
    """Menyalin hasil optimasi menjadi rencana accounting (S-04)."""
    p, plan = r.project, Plan()
    shares = defaultdict(lambda: defaultdict(dict))
    for year in p.years:
        x, stock = r.decisions[year], r.stocks[year]
        coefs = {s: coef(p, s, year) for s in stock}
        for t in p.techs:
            acts = {s: x.get(("X", s), 0.0) for s in stock if s.tech == t.name}
            total = sum(acts.values())
            if total > 0:
                plan.vintages[(t.name, year)] = {s: a / total for s, a in acts.items() if a > 0}
            for s, a in acts.items():
                for n, (need, opts) in coefs[s].mixes.items():
                    got = {k: x.get(("F", s, n, k), 0.0) for k in opts}
                    if a > 0 and sum(got.values()) > 0:
                        plan.state_mix[(s, n, year)] = {k: v / sum(got.values()) for k, v in got.items()}
                        cell = plan.mixes.setdefault((t.name, n), {k: {} for k in opts})
                        for k, v in got.items():
                            cell[k][year] = cell[k].get(year, 0.0) + v
        bal = {b["aliran"]: b for b in r.tables["neraca"] if b["tahun"] == year}
        offers = buys(p, year)
        for b in offers:
            if b.kind == "rec":
                plan.rec.setdefault(b.name, {})[year] = sum(v for key, v in x.items() if key[0] == "G" and key[1] == b.name)
        for k, f in p.flow.items():
            parts = {t.name: at(f.supply_rate, year) * sum(coefs[s].out[k] * x.get(("X", s), 0.0)
                                                           for s in stock if s.tech == t.name)
                     for t in p.techs if t.output == k}
            parts |= {b.name: x.get(b.key, 0.0) for b in offers if b.flow == k and b.kind != "rec"}
            total = sum(parts.values())
            names = list(parts)
            for n in names:
                shares[k][n][year] = parts[n] / total if total > 0 else float(n == names[0])
            if total > 0 and bal[k]["kelebihan"] > 0:
                plan.surplus.setdefault(k, {})[year] = bal[k]["kelebihan"]
        for key, v in x.items():
            if key[0] == "R":
                plan.builds.setdefault(key[1], {})[year] = v
            elif key[0] == "M":
                plan.retrofits.setdefault((key[1], key[2]), {})[year] = v
            elif key[0] in "DE":
                (plan.early if key[0] == "D" else plan.longer).setdefault(key[1], {})[year] = v
    plan.shares = {k: dict(v) for k, v in shares.items() if v}
    for t in p.techs:                              # pangsa campuran per teknologi, supaya mudah diubah
        for m in t.mixes:
            cell = plan.mixes.setdefault((t.name, m.name), {k: {} for k in m.options})
            filled = sorted({y for v in cell.values() for y in v})
            for y in filled:
                s = sum(cell[k].get(y, 0.0) for k in cell)
                for k in cell:
                    cell[k][y] = cell[k].get(y, 0.0) / s
            if not filled:
                for i, k in enumerate(cell):
                    cell[k][p.base_year] = float(i == 0)
    plan.copied_mixes = deepcopy(plan.mixes)
    return plan
