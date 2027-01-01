"""Optimasi seluruh periode: semua tahun diselesaikan dalam satu model.

Model setiap tahun tetap disusun oleh `yearly.build_year`, dengan stok bawaan yang belum diketahui. Stok itu menjadi
keputusan ("K", kelompok) yang disambung ke tahun sebelumnya. Sesudah diselesaikan, hasilnya dilaporkan tahun demi
tahun lewat jalur yang sama dengan optimasi biasa, sehingga tabel hasil, batas yang mentok, dan pemeriksaan
pelanggarannya sama.

Yang diminimalkan: jumlah biaya tahunan yang dilaporkan, didiskonto ke tahun awal dengan tingkat diskonto proyek.
Investasi masuk sebagai cicilan hanya untuk tahun yang ada di dalam periode.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .bahasa import T
from .model import DataError, EmissionBudget, Project, State, at, validate
from .physics import carry_over, coef, crf, ended, fixed_cost, initial_stock, pay_factor, standing, unit_invest
from .run import Plan, Result, _builds, _check_plan, _fixed_year, check_budgets
from .yearly import INF, Row, YearModel, _round2, best, build_year, solve, violations


def total_cost(r: Result) -> float:
    """Biaya seluruh periode, didiskonto ke tahun awal: biaya tahunan dengan semua cicilan yang masih berjalan."""
    p = r.project
    return sum((c["tujuan"] - c["cicilan_baru"] + c["cicilan_semua"] - c["subsidi_investasi"]) * _discount(p, c["tahun"])
               for c in r.tables["biaya"])


def _discount(p: Project, year: int) -> float:
    return (1.0 + p.social_discount) ** (p.base_year - year)


def _annuity(p: Project, year: int, key) -> tuple:
    """(cicilan per satuan keputusan, lama cicilan) yang sudah ada di dalam biaya keputusan investasi; (0, 0) untuk yang lain."""
    if key[0] == "R":
        t = p.tech[key[1]]
        cost, sub, life, rate = unit_invest(p, t.name, year)
        return cost * (1 - sub) * pay_factor(t, life, rate), life
    if key[0] == "M":
        cost, sub, life, rate = unit_invest(p, key[2], year, key[1].tech)
        return cost * (1 - sub) * crf(rate, life), life
    if key[0] == "E":
        t = p.tech[key[1].tech]
        return at(t.extend_cost, year) * crf(t.discount, t.extend_years), t.extend_years
    return 0.0, 0


def _reachable(m: YearModel, year: int) -> set:
    """Kelompok kapasitas yang bisa berisi sesudah tahun ini."""
    out = set(m.carry) | set(m.longer.values())
    for key, upper in m.upper.items():
        if upper > 0 and key[0] == "R":
            out.add(State(key[1], year, year))
        elif upper > 0 and key[0] == "M":
            out.add(State(key[2], key[1].built, year, key[1].until))
    return out


@dataclass
class _Pool:
    """Bagian `YearModel` yang dibaca `_fixed_year`: stok menurut rencana saja, untuk membatasi isian yang melebihi stok."""
    year: int
    carry: dict
    ending: dict


class _Planned:
    """Stok menurut rencana pengguna, tahun demi tahun, untuk teknologi yang diisi sendiri (mode optimasi sebagian)."""

    def __init__(self, p, plan, suppliers, fixed, res):
        self.p, self.plan, self.suppliers, self.fixed, self.res = p, plan, suppliers, fixed, res
        self.stock = initial_stock(p)

    def year(self, year: int, carried: set, lost: set):
        p = self.p
        have = self.stock if year == p.base_year else carry_over(p, self.stock, year)
        gone = ended(p, self.stock, have)
        pool = _Pool(year, {s: have.get(s, 0.0) for s in carried},
                     {s: (gone.get(s, 0.0), p.tech[s.tech].extend_years) for s in sorted(lost)
                      if p.tech[s.tech].replace == "perpanjang" and not s.until})
        out = _fixed_year(p, self.plan, self.suppliers, self.fixed, pool, self.res)
        after = dict(have)
        for tech, amount in out.builds.items():
            if amount > 0:
                after[State(tech, year, year)] = after.get(State(tech, year, year), 0.0) + amount
        for _, keys, amount in out.amounts:
            sizes = [(pool.ending[k[1]][0] if k[0] == "E" else pool.carry[k[1]]) for k in keys]
            total = sum(sizes)
            for key, size in zip(keys, sizes):
                part = amount * size / total if total else 0.0
                s = key[1]
                if key[0] == "E":
                    to = s._replace(until=year + p.tech[s.tech].extend_years)
                    after[to] = after.get(to, 0.0) + part
                    continue
                after[s] = after.get(s, 0.0) - part
                if key[0] == "M":
                    to = State(key[2], s.built, year, s.until)
                    after[to] = after.get(to, 0.0) + part
        self.stock = {s: v for s, v in after.items() if v > 0}
        return out


def _symbolic(p, tick, planned):
    """Model setiap tahun dengan stok bawaan nol (kecuali tahun awal), beserta isian rencana tiap tahun."""
    models, given, first = [], {}, initial_stock(p)
    for year in p.years:
        if tick:
            tick(year)
        if not models:
            carry, lost, prev = first, {}, None
        else:
            pool = _reachable(models[-1], year - 1)
            left = {s: standing(p.tech[s.tech], s, year) for s in pool}
            carry = {s: 0.0 for s in sorted(pool) if left[s] > 0}
            lost = {s: 0.0 for s in sorted(pool) if left[s] < 1}
            prev = {}
        hook = None
        if planned:
            given[year] = planned.year(year, set(carry), set(lost))
            hook = lambda m, f=given[year]: f
        models.append(build_year(p, year, carry, prev, lost, hook))
    return models, given


def _combine(p: Project, models: list) -> tuple:
    """(satu model untuk semua tahun, [(baris laju, tahun)], [(anggaran karbon, barisnya)]). Kuncinya (tahun, keputusan)."""
    whole = YearModel(p.base_year)
    years, growth, first = list(p.years), [], initial_stock(p)
    before = None                                  # model tahun sebelumnya

    def after(i, s):
        """Stok `s` sesudah keputusan tahun ke-i: ({kunci: koefisien}, tetapan)."""
        m, year = models[i], years[i]
        terms = {(year, k): v for k, v in m.cap_terms.get(s, {}).items()}
        if i == 0:
            return terms, first.get(s, 0.0)
        if s in m.carry:
            terms[year, ("K", s)] = 1.0
        return terms, 0.0

    for i, (year, m) in enumerate(zip(years, models)):
        df = _discount(p, year)
        for key, cost in m.cost.items():
            g = (year, key)
            if key in m.ties:
                cost = m.ties[key][0]
            yearly_part, life = _annuity(p, year, key)
            share = sum(_discount(p, t) for t in range(year, min(year + life, p.end_year + 1)))
            whole.cost[g] = cost * df + (yearly_part * (share - df) if life else 0.0)
            if key in m.ties:
                whole.ties[g] = (whole.cost[g], m.ties[key][1])
            flow, ratio = m.usual[key]
            whole.upper[g], whole.natural[g], whole.usual[g] = m.upper[key], m.natural[key], ((year, flow), ratio)
        whole.level |= {(year, f): v for f, v in m.level.items()}
        if i:
            for s in m.carry:                      # stok bawaan: keputusan yang sama persis dengan sisa stok tahun lalu
                c, k = coef(p, s, year), p.tech[s.tech].output
                g, ratio = (year, ("K", s)), 1 / (c.out[k] * at(p.flow[k].supply_rate, year)) / c.rate
                whole.cost[g], whole.upper[g] = fixed_cost(p, s, year) * df, INF
                whole.usual[g], whole.natural[g] = ((year, k), ratio), _round2(m.level[k] * ratio)
                left = standing(p.tech[s.tech], s, year)
                terms, amount = after(i - 1, s)
                link = {g: 1.0, **{key: -left * v for key, v in terms.items()}}
                for sense in (">=", "<="):
                    whole.rows.append(Row("", "stok", link, sense, left * amount))
        for r in m.rows:
            if r.growth:
                growth.append((r, year, models[i - 1]))
                continue
            terms = {(year, k): v for k, v in r.terms.items()}
            rhs = r.rhs
            if i and r.stock:
                for s, v in r.stock.items():
                    if s in m.carry:
                        terms[year, ("K", s)] = terms.get((year, ("K", s)), 0.0) + v
            if i and r.ending:
                s = r.ending
                gone = 1.0 - standing(p.tech[s.tech], s, year)
                past, amount = after(i - 1, s)
                for key, v in past.items():
                    terms[key] = terms.get(key, 0.0) - gone * v
                rhs = gone * amount
            whole.rows.append(replace(r, terms=terms, rhs=rhs, flow=(year, r.flow) if r.flow else "",
                                      share_of=None if r.share_of is None else {(year, k): v for k, v in r.share_of.items()}))
    budgets = []
    for x in _budgets(p):
        terms = {(year, k): v for year, m in zip(years, models) for k, v in m.budget.get(x.name, {}).items()}
        budgets.append((x, Row(x.name, "batas", terms, "<=", x.max, True, p.emission_unit, priority=1.0, floor=abs(x.max))))
        whole.rows.append(budgets[-1][1])
    return whole, growth, budgets


def _budgets(p: Project) -> list:
    return [x for x in p.limits if isinstance(x, EmissionBudget)]


def _growth_rows(whole: YearModel, growth: list) -> list:
    """Menambahkan batas laju pembangunan. Mengembalikan pilihan ya/tidak untuk batas yang punya dasar minimum.

    Batasnya R(t) <= (1 + laju) x max(R(t-1), dasar). "Yang lebih besar dari dua" tidak bisa ditulis sebagai satu batas
    linear, jadi ada satu pilihan per batas per tahun: memakai pembangunan tahun lalu (0) atau dasar minimum (1).
    """
    choices = []
    for r, year, _ in growth:
        limit, side = r.growth
        rate = at(limit.growth_min if side == "min" else limit.growth_max, year)
        now = {(year, k): v for k, v in r.terms.items()}
        past = {(year - 1, ("R", n)): -(1 + rate) for n in limit.techs}
        row = lambda terms, rhs: Row(r.name, "batas", terms, r.sense, rhs, True, r.unit)
        if side == "min" or limit.seed <= 0:
            whole.rows.append(row({**now, **past}, 0.0))
            continue
        z, floor = (year, ("Z", len(choices))), (1 + rate) * limit.seed
        big = max(1e3 * max(whole.natural[k] for k in now), 10 * floor)
        choices.append((z, row({**now, **past}, 0.0), row(now, floor), big))
    return choices


def _choose(whole: YearModel, choices: list) -> list:
    """Menambahkan baris laju yang terpilih ke `whole`. Pilihannya dicari dengan model ya/tidak (MILP)."""
    mixed = replace(whole, cost=dict(whole.cost), upper=dict(whole.upper), natural=dict(whole.natural),
                    usual=dict(whole.usual), rows=list(whole.rows), integers={z for z, *_ in choices})
    for z, from_last, from_floor, big in choices:
        mixed.cost[z], mixed.upper[z], mixed.natural[z], mixed.usual[z] = 0.0, 1.0, 1.0, (z, 1.0)
        mixed.rows.append(replace(from_last, terms={**from_last.terms, z: -big}))
        mixed.rows.append(replace(from_floor, terms={**from_floor.terms, z: big}, rhs=from_floor.rhs + big))
    for r in mixed.rows:
        r.size = r.scale(mixed.natural) or 1.0
    status, x = solve(mixed)
    if status == "infeasible":
        _, x = solve(mixed, relax=True)
    elif status != "optimal":
        x = {}
    return [from_floor if x.get(z, 0.0) > 0.5 else from_last for z, from_last, from_floor, _ in choices]


def _finish(whole: YearModel) -> None:
    whole.settle(max((abs(c) * whole.natural[k] for k, c in whole.cost.items()), default=0.0))
    for r in whole.rows:
        r.size = r.scale(whole.natural) or 1.0


def _conflicting(m: YearModel, again=lambda: None) -> set:
    """Nama batas yang bersama-sama membuat model buntu. Satu batas dilepas untuk semua tahunnya sekaligus."""
    hard = [r for r in m.rows if not r.elastic]
    keep = [r for r in m.rows if r.elastic]
    for name in dict.fromkeys(r.name for r in keep):
        again()
        rest = [r for r in keep if r.name != name]
        if solve(m, hard + rest)[0] == "infeasible":
            keep = rest
    return {r.name for r in keep}


def _prices(p: Project, whole: YearModel, m: YearModel, year: int) -> list | None:
    """Harga bayangan model satu tahun, diambil dari model seluruh periode dan dikembalikan ke nilai tahun itu."""
    if whole.price is None:
        return None
    found, seen = {}, {}
    for r, price in zip(whole.rows, whole.price):
        if r.flow and r.flow[0] == year:
            found[r.flow[1]] = price
        elif r.kind == "batas" and r.terms and next(iter(r.terms))[0] == year:
            n = seen[r.name, r.sense] = seen.get((r.name, r.sense), -1) + 1
            found[r.name, r.sense, n] = price
    out, seen = [], {}
    for r in m.rows:
        key = r.flow
        if not r.flow and r.kind == "batas":
            key = (r.name, r.sense, seen.setdefault((r.name, r.sense), 0))
            seen[r.name, r.sense] += 1
        out.append(found.get(key, 0.0) / _discount(p, year) if key else 0.0)
    return out


def optimize_horizon(p: Project, scenario: str = "", tick=None, plan: Plan | None = None, fixed: tuple | None = None) -> Result:
    """Seperti `run.optimize`, tetapi semua tahun dipertimbangkan sekaligus. `tick(tahun)` dipanggil saat model disusun."""
    validate(p)
    res = Result(p, scenario or p.name, "optimasi", horizon="seluruh")
    planned = None if plan is None else _Planned(p, plan, _check_plan(p, plan, *fixed), fixed, res)
    models, given = _symbolic(p, tick, planned)
    again = (lambda: tick(p.end_year)) if tick else (lambda: None)      # supaya bisa dibatalkan di antara penyelesaian
    whole, growth, budgets = _combine(p, models)
    choices = _growth_rows(whole, growth)
    base = len(whole.rows)
    x = None
    for _ in range(3 if choices else 1):           # sekali lagi bila ukuran wajar yang lebih baik mengubah pilihannya
        again()
        del whole.rows[base:]
        _finish(whole)
        picked = _choose(whole, choices) if choices else []
        if x is not None and [r.terms for r in picked] == [r.terms for r in last]:
            whole.rows += last
            break
        whole.rows += picked
        _finish(whole)
        status, x = best(whole)
        last = picked
    if status == "unbounded":
        raise DataError([T("Optimasi seluruh periode: biaya bisa turun tanpa batas. Periksa subsidi, harga karbon, dan teknologi beremisi negatif; tambahkan batas pembangunan atau batas pasokan.")])
    bad = _conflicting(whole, again) if status == "infeasible" else set()
    price = _budget_prices(p, whole, budgets, x)
    _report(p, res, whole, x, given)
    for name, year, value in price:
        res.active.append(dict(tahun=year, batas=name, arah="maksimum", harga=None if value is None else value / _discount(p, year)))
    check_budgets(res)
    if status == "infeasible":
        for year in dict.fromkeys(v["tahun"] for v in res.violations):
            names = [r.name for r in whole.rows if r.name in bad and r.terms and next(iter(r.terms))[0] == year]
            names += [b.name for b in _budgets(p) if b.name in bad and b.years(p)[-1] == year]
            res.conflicts.append(dict(tahun=year, batas=list(dict.fromkeys(names)) or sorted(bad)))
    return res


def _budget_prices(p: Project, whole: YearModel, budgets: list, x: dict) -> list:
    """[(anggaran, tahun, harga bayangan dalam nilai tahun awal)] untuk anggaran yang habis terpakai, sekali per tahun cakupannya."""
    out = []
    for budget, row in budgets:
        if abs(row.value(x) - row.rhs) <= row.tolerance(x, 1e-6):
            n = next(i for i, r in enumerate(whole.rows) if r is row)
            value = None if whole.price is None else abs(float(whole.price[n]))
            out += [(budget.name, year, value) for year in budget.years(p)]
    return out


def _report(p, res, whole, x, given) -> None:
    """Menyusun hasil tahun demi tahun dari keputusan model seluruh periode."""
    by_year = {year: {} for year in p.years}
    for (year, key), v in x.items():
        by_year[year][key] = v
    stock, prev, assets = initial_stock(p), None, []
    for year in p.years:
        carry = stock if prev is None else carry_over(p, stock, year)
        m = build_year(p, year, carry, prev, ended(p, stock, carry), (lambda _, f=given[year]: f) if year in given else None)
        mine = {k: v for k, v in by_year[year].items() if k in m.cost}
        for _ in range(10):
            if not m.refit(mine, 0.0):
                break
        m.price = _prices(p, whole, m, year)
        res.violations += violations(m, mine)
        stock = m.stock_after(mine)
        res._store(year, mine, stock, assets, m)
        prev = _builds(mine)
