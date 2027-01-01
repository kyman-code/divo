"""Banyak pabrik dalam satu proyek (v2.0, D6-1 sampai D6-4).

Pabrik pertama adalah dasar. Pabrik berikutnya hanya menyimpan isian yang berbeda, di lapisan `Book.cells[skenario SEP pabrik]`,
sehingga `Book.for_plant` menghasilkan proyek satu pabrik biasa. Tanpa batas gabungan setiap pabrik dihitung sendiri lewat jalur
yang sama dengan proyek satu pabrik. Dengan batas gabungan semuanya disusun menjadi satu model, nama-namanya diberi akhiran
"[pabrik]", lalu hasilnya dipecah kembali per pabrik.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

from .bahasa import J, T
from .book import ACCOUNT, BASE, SEP, WRONG, Book, Problem, View, family, layer, shared, unlayer
from .model import (PURCHASE, BuildLimit, DataError, EmissionBudget, EmissionLimit, MixLimit, Project, RetrofitLimit, ShareLimit,
                    State, StockLimit, SupplyLimit, at)
from .physics import evaluate
from .run import Plan, Result
from .schema import EMISSION_TYPES, LIMIT, PLANS
from .series import Value

KEYS = ("tahun", "dibangun", "kinerja", "sampai", "sisa_umur")         # angka yang menandai baris hasil, bukan dijumlahkan


# ---- Daftar pabrik ----------------------------------------------------------

def _name(b: Book, name, skip=None) -> str:
    name = " ".join(str(name or "").split())
    if not name:
        raise DataError([T("Nama pabrik belum diisi.")])
    if len(name) > 40 or any(c in name for c in ";[]"):
        raise DataError([T("Nama pabrik '{0}' tidak bisa dipakai. Paling banyak 40 huruf, tanpa titik koma dan kurung siku.", name)])
    if name.casefold() in {x.casefold() for x in b.plants if x != skip}:
        raise DataError([T("Pabrik '{0}' sudah ada.", name)])
    return name


def _need(b: Book, name):
    if name not in b.plants:
        raise DataError([T("Pabrik '{0}' tidak ada.", name)])


def enlist(b: Book, name):
    """Satu nama dari berkas, dengan pemeriksaan yang sama dengan menambah lewat layar."""
    b.plants.append(str(_name(b, name)))


def view(b: Book, key: str) -> View:
    """Pandangan atas satu kunci `Book.cells`: skenario biasa, atau isian satu pabrik di skenario itu."""
    scenario, plant = unlayer(key)
    return View(b.for_plant(plant) if plant else b, scenario)


def title(key: str) -> str:
    """Kunci `Book.cells` untuk dibaca orang."""
    scenario, plant = unlayer(key)
    return J(", ", [T(BASE) if scenario == BASE else scenario, plant]) if plant else scenario


def add(b: Book, name, first="") -> str:
    """Menambah pabrik yang mula-mula sama dengan pabrik pertama. Pada proyek satu pabrik, `first` menamai yang sudah ada."""
    if not b.plants:
        head = _name(b, first or T("Pabrik 1"))
        b.plants = [str(head)]
        try:
            name = _name(b, name)
        except DataError:
            b.plants = []
            raise
    else:
        name = _name(b, name)
    b.plants.append(str(name))
    return str(name)


def _details(b: Book, change):
    for s in b.scenarios:
        if s.detail and "pabrik" in s.detail:
            s.detail = s.detail | dict(pabrik=change(dict(s.detail["pabrik"])))


def rename(b: Book, old, new) -> str:
    _need(b, old)
    new = str(_name(b, new, old))
    b.plants[b.plants.index(old)] = new
    tail = SEP + old
    b.cells = {k[:-len(tail)] + SEP + new if k.endswith(tail) else k: v for k, v in b.cells.items()}
    _details(b, lambda d: {new if k == old else k: v for k, v in d.items()})
    return new


def remove(b: Book, name):
    """Membuang pabrik beserta isiannya. Bila tinggal satu, proyeknya kembali menjadi proyek satu pabrik biasa."""
    _need(b, name)
    if name == b.plants[0]:
        raise DataError([T("Pabrik pertama menjadi dasar pabrik lain, jadi tidak bisa dihapus.")])
    b.plants.remove(name)
    b.cells = {k: v for k, v in b.cells.items() if not k.endswith(SEP + name)}
    _details(b, lambda d: {k: v for k, v in d.items() if k != name})
    if len(b.plants) == 1:
        b.plants = []
        for x in b.limits:
            x.joint = False


def overrides(b: Book, scenario: str) -> dict:
    """{alamat: [pabrik]} isian yang berbeda dari pabrik pertama di rantai pewarisan `scenario`."""
    out = {}
    for name in b.plants[1:]:
        for a in dict.fromkeys(a for s in b.order(scenario) for a in b.cells.get(layer(s, name), {})):
            out.setdefault(a, []).append(name)
    return out


def follow(b: Book, scenario: str, plant: str, a):
    """Membuang isian khusus pabrik, sehingga kembali mengikuti pabrik pertama."""
    _need(b, plant)
    for s in b.order(scenario):
        mine = b.cells.get(layer(s, plant), {})
        gone = [x for x in mine if x == a or (family(a) and x[:3] == a[:3])]
        if gone:
            for x in gone:
                del mine[x]
            if not mine:
                del b.cells[layer(s, plant)]
            return
    raise DataError([T("Isian ini sudah sama dengan pabrik pertama.")])


# ---- Mengubah isian satu pabrik ----------------------------------------------

@contextmanager
def editing(b: Book, plant: str):
    """Isian pabrik `plant` diubah seperti proyek satu pabrik, lalu hanya bedanya yang disimpan di lapisannya.

    Dipakai untuk perubahan isian saja; menambah atau mengganti nama objek berlaku untuk semua pabrik."""
    if not b.plants or plant == b.plants[0] or plant not in b.plants:
        yield
        return
    seen = b.for_plant(plant).cells
    real = b.cells
    b.cells = {s: dict(v) for s, v in seen.items()}
    try:
        yield
    except BaseException:
        b.cells = real
        raise
    after, b.cells = b.cells, real
    for s, old in seen.items():
        _keep(b, s, plant, old, after.get(s, {}))


def _keep(b: Book, s, plant, old, new):
    changed = [a for a in dict.fromkeys([*old, *new]) if old.get(a) != new.get(a)]
    if not changed:
        return
    base = b.cells.setdefault(s, {})
    mine = b.cells.setdefault(layer(s, plant), {})
    groups = dict.fromkeys(a[:3] for a in changed if family(a) and not shared(b, a))
    for a in changed:
        if shared(b, a):                                   # berlaku untuk semua pabrik
            if a in new:
                base[a] = new[a]
            else:
                base.pop(a, None)
        elif a[:3] in groups:
            continue
        elif a in new:
            mine[a] = new[a]
        elif a in mine:
            del mine[a]                                    # kembali mengikuti pabrik pertama
        else:
            mine[a] = Value("kosong")
    for g in groups:                                       # isian menurut tahun pasang diganti sekeluarga
        want = {a: v for a, v in new.items() if a[:3] == g}
        gone = next((a for a in old if a[:3] == g), None)
        for a in [a for a in mine if a[:3] == g]:
            del mine[a]
        if want != {a: v for a, v in base.items() if a[:3] == g}:
            mine.update(want or ({gone: replace(old[gone], way="tetap", number=0.0, points={})} if gone else {}))
    if not mine:
        del b.cells[layer(s, plant)]


# ---- Menyusun dan menghitung -------------------------------------------------

def coupled(b: Book) -> bool:
    return any(x.joint and x.type in EMISSION_TYPES for x in b.limits)


def _build(b: Book, scenario):
    """[(pabrik, proyek satu pabrik, Project, Plan)] dan semua masalahnya, masing-masing diberi nama pabriknya."""
    parts, found = [], []
    for name in b.plants:
        one = b.for_plant(name)
        p, plan, problems = View(one, scenario).build()
        parts.append((name, one, p, plan))
        found += [(name, x) for x in problems]
    everywhere = {}
    for name, x in found:
        everywhere.setdefault((x.level, x.text, x.addr, x.scenario), set()).add(name)
    out, said = [], set()
    for name, x in found:
        key = (x.level, x.text, x.addr, x.scenario)
        if len(everywhere[key]) == len(b.plants):           # sama di semua pabrik: cukup disebut sekali, tanpa nama
            if key not in said:
                said.add(key)
                out.append(x)
        else:
            out.append(Problem(x.level, J("", [name, ": ", x.text]), x.scenario, x.addr))
    return parts, out + _overridden(b, scenario)


def _overridden(b: Book, scenario) -> list:
    """Pabrik punya isian sendiri, tetapi skenario yang mengisinya untuk semua pabrik yang menang."""
    out, chain = [], b.order(scenario)
    for name in b.plants[1:]:
        seen = set()
        for i, s in enumerate(chain):
            own = b.cells.get(layer(s, name), {})
            for a in b.cells.get(s, {}):
                if a in seen or a in own or s == BASE:
                    continue
                if any(a in b.cells.get(layer(t, name), {}) for t in chain[i + 1:]):
                    out.append(Problem("periksa", T("Pabrik '{0}' punya isian sendiri untuk {1} ({2}), tetapi skenario {3} mengisinya untuk semua pabrik; yang dipakai isian skenario.",
                                                     name, a.name, T(a.var), s), s, a))
                seen.add(a)
            seen |= set(own)
    return out


def check(b: Book, scenario) -> list:
    return _build(b, scenario)[1]


def total_model(b: Book, scenario: str) -> tuple:
    """(Project, Plan) untuk membaca hasil total: susunan pabrik pertama, dengan permintaan dijumlahkan."""
    parts, _ = _build(b, scenario)
    _, _, p, plan = parts[0]
    years = sorted({p.base_year, *p.years})

    def together(k):
        got = [next(f for f in other.flows if f.name == k).demand for _, _, other, _ in parts]
        return {y: sum(at(d, y) or 0.0 for d in got) for y in years}
    return replace(p, flows=[replace(f, demand=together(f.name)) for f in p.flows]), plan


def _tag(plant):
    return lambda x: f"{x} [{plant}]"


def _limit(x, n, p: Project):
    """Batas satu pabrik di dalam model gabungan."""
    new = replace(x, name=n(x.name))
    if isinstance(x, ShareLimit):
        return replace(new, flow=n(x.flow), techs=[t if t == PURCHASE else n(t) for t in x.techs])
    if isinstance(x, MixLimit):
        return replace(new, tech=n(x.tech), flow=n(x.flow))
    if isinstance(x, (BuildLimit, StockLimit)):
        return replace(new, techs=[n(t) for t in x.techs])
    if isinstance(x, SupplyLimit):
        return replace(new, flow=n(x.flow))
    if isinstance(x, RetrofitLimit):
        return replace(new, source=n(x.source), target=n(x.target))
    if isinstance(x, (EmissionLimit, EmissionBudget)):
        processes = x.processes if x.processes is not None else list(dict.fromkeys(t.process for t in p.techs))
        return replace(new, processes=[n(q) for q in processes], flows=[n(f.name) for f in p.flows])
    raise AssertionError(x)


def _project(b: Book, parts) -> Project:
    """Semua pabrik sebagai satu model. Harga, kurs, cakupan gas, dan tingkat diskonto mengikuti pabrik pertama."""
    joint = {x.name for x in b.limits if x.joint and x.type in EMISSION_TYPES}
    flows, techs, suppliers, limits, prices = [], [], [], [], {}
    head = parts[0][2]
    for i, (name, _, p, _) in enumerate(parts):
        n = _tag(name)
        flows += [replace(f, name=n(f.name)) for f in p.flows]
        techs += [replace(t, name=n(t.name), process=n(t.process), output=n(t.output),
                          outputs={n(k): v for k, v in t.outputs.items()}, inputs={n(k): v for k, v in t.inputs.items()},
                          feedstock={n(k): v for k, v in t.feedstock.items()},
                          mixes=[replace(m, options={n(k): v for k, v in m.options.items()}) for m in t.mixes],
                          ch4={n(k): v for k, v in t.ch4.items()}, n2o={n(k): v for k, v in t.n2o.items()},
                          retrofits=[replace(r, source=n(r.source)) for r in t.retrofits]) for t in p.techs]
        suppliers += [replace(s, name=n(s.name), flow=n(s.flow)) for s in p.suppliers]
        for x in p.limits:
            if x.name in joint:
                if i == 0:                                   # angkanya dari pabrik pertama, berlaku untuk jumlah semua pabrik
                    processes = None if x.processes is None else [_tag(m)(q) for m, _, other, _ in parts for q in x.processes
                                                                  if any(t.process == q for t in other.techs)]
                    limits.append(replace(x, processes=processes))
            else:
                limits.append(_limit(x, n, p))
        if p.carbon_price != head.carbon_price:
            prices |= {n(x.name): p.carbon_price for x in (*p.techs, *p.flows)}
    return replace(head, name=b.name, flows=flows, techs=techs, limits=limits, suppliers=suppliers, plant_prices=prices)


def _plan(parts) -> Plan:
    out = Plan()
    for name, _, _, plan in parts:
        n = _tag(name)
        seller = lambda x: x if x == PURCHASE else n(x)
        state = lambda s: s._replace(tech=n(s.tech)) if isinstance(s, State) else n(s)
        out.shares |= {n(k): {seller(x): v for x, v in sh.items()} for k, sh in plan.shares.items()}
        out.mixes |= {(n(t), m): {n(k): v for k, v in sh.items()} for (t, m), sh in plan.mixes.items()}
        out.builds |= {n(t): v for t, v in plan.builds.items()}
        out.retrofits |= {(state(src), n(dst)): v for (src, dst), v in plan.retrofits.items()}
        out.early |= {state(t): v for t, v in plan.early.items()}
        out.longer |= {state(t): v for t, v in plan.longer.items()}
        out.rec |= {n(k): v for k, v in plan.rec.items()}
        out.vintages |= {(n(t), y): {state(s): v for s, v in d.items()} for (t, y), d in plan.vintages.items()}
        out.state_mix |= {(state(s), m, y): {n(k): v for k, v in d.items()} for (s, m, y), d in plan.state_mix.items()}
        out.surplus |= {n(k): v for k, v in plan.surplus.items()}
        out.copied_mixes |= {(n(t), m): {n(k): v for k, v in d.items()} for (t, m), d in plan.copied_mixes.items()}
    return out


def _split(whole: Result, name: str, p: Project, plants: list) -> Result:
    """Bagian satu pabrik dari hasil model gabungan, dihitung ulang dari keputusannya dengan nama aslinya."""
    tail, tails = f" [{name}]", [f" [{x}]" for x in plants]

    def mine(x):
        if isinstance(x, str):
            return x.endswith(tail)
        if isinstance(x, State):
            return x.tech.endswith(tail)
        return any(map(mine, x))

    def back(x):
        if isinstance(x, str):
            return x.removesuffix(tail)
        if isinstance(x, State):
            return x._replace(tech=back(x.tech))
        return tuple(map(back, x))

    r = Result(p, whole.scenario, whole.mode, horizon=whole.horizon)
    assets = []
    for year in p.years:
        x = {back(k): v for k, v in whole.decisions[year].items() if mine(k)}
        stock = {back(s): v for s, v in whole.stocks[year].items() if mine(s)}
        lost = {back(s): v for s, v in whole.lost[year].items() if mine(s)}
        r.decisions[year], r.stocks[year], r.lost[year] = x, stock, lost
        for k, rows in evaluate(p, year, x, stock, assets, lost).items():
            r.tables[k] += rows
    said = lambda text: tail in str(text) or not any(x in str(text) for x in tails)       # milik pabrik ini, atau batas gabungan
    cut = lambda text: str(text).replace(tail, "")
    r.violations = [v | dict(batas=cut(v["batas"])) for v in whole.violations if said(v["batas"])]
    r.notes = [cut(n) for n in whole.notes if said(n)]
    r.conflicts = [c | dict(batas=[cut(x) for x in c["batas"] if said(x)]) for c in whole.conflicts if any(map(said, c["batas"]))]
    r.active = [a | dict(batas=cut(a["batas"])) for a in whole.active if said(a["batas"])]
    r.prices = [a | dict(aliran=cut(a["aliran"])) for a in whole.prices if said(a["aliran"])]
    return r


def total(b: Book, results: dict, whole: Result | None = None) -> Result:
    """Jumlah semua pabrik. Pelanggaran dan catatannya disebut dengan nama pabriknya."""
    first = next(iter(results.values()))
    one = lambda attr: list({x.name: x for r in reversed(results.values()) for x in getattr(r.project, attr)}.values())
    order = {attr: [x.name for x in getattr(b, attr)] for attr in ("flows", "techs", "suppliers")}
    flows, techs, suppliers = (sorted(one(a), key=lambda x, a=a: order[a].index(x.name)) for a in ("flows", "techs", "suppliers"))
    project = replace(first.project, flows=flows, techs=techs, suppliers=suppliers,
                      limits=list({x.name: x for r in results.values() for x in r.project.limits}.values()))
    out = Result(project, first.scenario, first.mode, horizon=first.horizon, plants=results)
    for table in out.tables:
        found = {}
        for r in results.values():
            for row in r.tables[table]:
                key = tuple((k, v) for k, v in row.items() if k in KEYS or isinstance(v, str))
                if key not in found:
                    found[key] = dict(row)
                else:
                    for k, v in row.items():
                        if k not in KEYS and not isinstance(v, str):
                            found[key][k] += v
        out.tables[table] = sorted(found.values(), key=lambda row: row["tahun"])
    if whole:
        out.violations, out.notes, out.conflicts, out.active, out.prices = whole.violations, whole.notes, whole.conflicts, whole.active, whole.prices
    else:
        label = lambda name, text: f"{text} [{name}]"
        out.violations = sorted((v | dict(batas=label(n, v["batas"])) for n, r in results.items() for v in r.violations), key=lambda v: v["tahun"])
        out.notes = [f"{n}: {x}" for n, r in results.items() for x in r.notes]
        out.conflicts = [c | dict(batas=[label(n, x) for x in c["batas"]]) for n, r in results.items() for c in r.conflicts]
        out.active = [a | dict(batas=label(n, a["batas"])) for n, r in results.items() for a in r.active]
        out.prices = [a | dict(aliran=label(n, a["aliran"])) for n, r in results.items() for a in r.prices]
    return out


def run(b: Book, scenario: str, tick=None, change=None) -> Result:
    """Seperti `Book.run`, untuk proyek banyak pabrik. Hasil per pabrik ada di `.plants`, tabelnya sendiri jumlah semuanya."""
    parts, problems = _build(b, scenario)
    wrong = [x for x in problems if x.level == WRONG]
    if wrong:
        e = DataError(map(str, wrong))
        e.details = wrong
        raise e
    if change:
        for _, _, p, _ in parts:
            change(p)
    if not coupled(b):
        return total(b, {name: one.solve(p, plan, scenario, tick) for name, one, p, plan in parts})
    whole = b.solve(_project(b, parts), _plan(parts) if b.planned(scenario) else None, scenario, tick,
                    base=lambda x: x[:x.rindex(" [")])
    return total(b, {name: _split(whole, name, p, b.plants) for name, _, p, _ in parts}, whole)


# ---- Menyalin hasil optimasi (S-04) ------------------------------------------

def copy(b: Book, r: Result, name: str, note=""):
    """Setiap pabrik mendapat rencananya sendiri di skenario accounting yang sama."""
    s = b.add_scenario(name, r.scenario, mode=ACCOUNT, note=note or T("Disalin dari hasil optimasi '{0}'", r.scenario))
    b.scenarios.remove(s)                                      # ditulis ulang lengkap di bawah
    b.cells.pop(name, None)
    made, cells = {}, {}
    for plant in b.plants:
        one = b.for_plant(plant)
        got = one.copy_result(r.plants[plant], name, note)
        made[plant], cells[plant] = got, one.cells[name]
    head = b.plants[0]
    s.detail = made[head].detail | dict(pabrik={p: made[p].detail for p in b.plants[1:]})
    b.scenarios.append(s)
    b.cells[name] = cells[head]
    for plant in b.plants[1:]:
        # Rencana pabrik pertama tidak boleh ikut terpakai di pabrik lain
        own = {a: v for a, v in cells[plant].items() if cells[head].get(a) != v}
        own |= {a: Value("kosong") for a in cells[head] if a not in cells[plant] and a.var in PLANS}
        if own:
            b.cells[layer(name, plant)] = own
    return s
