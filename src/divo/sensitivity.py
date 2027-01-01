"""Uji sensitivitas (v1.2, D4): angka mana yang paling menentukan hasil.

Setiap uji menyusun model dari proyek, mengubah satu atau dua angkanya, lalu menghitung ulang dengan mesin yang sama.
Proyeknya sendiri tidak disentuh. Hasilnya sama dengan mengubah angka itu di Data lalu menghitung ulang, kecuali
rumus lain yang merujuk angka itu tidak ikut berubah.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from types import SimpleNamespace

from . import analysis, lct
from .bahasa import T
from .book import BASE, View
from .gases import CO2E, co2e_unit
from .model import at, values
from .schema import TECH, Addr

BIAYA, EMISI, PER_TON = "biaya", "emisi", "per_ton"
METRICS = {BIAYA: T("Biaya total"), EMISI: T("Emisi kumulatif"), PER_TON: T("Biaya per ton")}
KINDS = {"harga": T("Harga"), "investasi": T("Investasi"), "pemakaian": T("Pemakaian energi"), "produksi": T("Produksi"),
         "karbon": T("Harga karbon"), "kurs": T("Kurs"), "diskonto": T("Tingkat diskonto"), "hemat": T("Penghematan energi"), "gas": T("Pengurangan gas")}
# Rentang bawaan. Ini pilihan uji, bukan data: pengguna mengubahnya sesuai keyakinannya
RANGE = {"harga": 20, "investasi": 20, "karbon": 20, "kurs": 20, "pemakaian": 10, "produksi": 10, "diskonto": 2}
SHIFT = 0.01          # porsi teknologi, bahan bakar, atau pemasok yang bergeser lebih dari ini berarti pilihannya berubah
MOST = 21             # langkah paling banyak di tabel dua arah


class SensError(ValueError):
    """Susunan uji tidak bisa dijalankan."""


@dataclass
class Item:
    key: str
    kind: str
    target: str
    label: str
    low: float
    high: float
    unit: str = "%"                  # "%" perubahan, "poin" diskonto, atau satuan sumber untuk penghematan
    middle: float | None = None      # nilai yang dipakai sekarang, untuk penghematan dari LCT
    sourced: bool = False            # rentangnya dari sumber di paket LCT
    source: str = ""                 # teknologi asal retrofit

    def to_dict(self) -> dict:
        return asdict(self)


def _positive(*series) -> bool:
    return any(x is not None and x > 0 for s in series if s is not None for x in values(s))


def _built(b, scenario):
    view = View(b, scenario)
    p, _, problems = view.build()
    if p is None:
        wrong = [x for x in problems if x.level == "salah"] or problems
        raise SensError(T("Data skenario '{0}' belum bisa dihitung: {1}", scenario, wrong[0].text))
    return view, p


def _shares(view, p) -> dict:
    """{teknologi: porsi investasinya yang dibayar menurut harga luar negeri}."""
    return {t.name: x for t in p.techs if (x := view.scalar(Addr(TECH, t.name, "porsi valuta asing")))}


def items(b, scenario) -> list:
    """Angka yang bisa diuji di satu skenario, dengan rentang awalnya (D4-1, D4-2)."""
    if b.plants:                                         # angka yang ada di pabrik mana pun; diubah di semua pabrik
        found = {}
        for name in b.plants:
            for x in items(b.for_plant(name), scenario):
                found.setdefault(x.key, x)
        return list(found.values())
    view, p = _built(b, scenario)
    out = []

    def add(kind, target, label, **kw):
        r = RANGE.get(kind, 0)
        out.append(Item(f"{kind}:{target}" if target else kind, kind, target, label, **(dict(low=-r, high=r) | kw)))

    for f in p.flows:
        if _positive(f.price, *(s.price for s in p.suppliers if s.flow == f.name)):
            add("harga", f.name, T("Harga {0}", f.name))
    ranged = _from_pack(b, p)
    for t in p.techs:
        if _positive(t.invest, t.install, t.infra, *(r.invest for r in t.retrofits)):
            kw = ranged.pop(("investasi", t.name), {})
            add("investasi", t.name, T("Investasi {0}", t.name), **kw)
        if any(p.flow[k].kind == "energi" and _positive(x) for k, x in t.inputs.items()) or any(_positive(m.need) for m in t.mixes):
            add("pemakaian", t.name, T("Pemakaian energi {0}", t.name))
    for (kind, name, *gas), kw in ranged.items():
        if kind == "hemat":
            add("hemat", name, T("Penghematan energi {0}", name), **kw)
        elif kind == "gas":
            add("gas", name, T("Pengurangan {0} di {1}", gas[0], name), **kw)
    for f in p.flows:
        if _positive(f.demand):
            add("produksi", f.name, T("Produksi {0}", f.name))
    if _positive(p.carbon_price):
        add("karbon", "", T("Harga karbon"))
    share = _shares(view, p)
    if any(t.name in share and _positive(t.invest, t.install, t.infra, *(r.invest for r in t.retrofits)) for t in p.techs):
        add("kurs", "", T("Kurs valuta asing"))
    add("diskonto", "", T("Tingkat diskonto"), unit="poin")
    return out


def _from_pack(b, p) -> dict:
    """Rentang dari sumber untuk LCT yang sudah diterapkan sebagai retrofit (D4-2)."""
    out = {}
    for r in b.lct:
        name, source = r.get("teknologi"), r.get("asal")
        if name not in p.tech or source not in p.tech or name == source:
            continue
        level = r.get("taraf") or "tengah"
        for x in r.get("isi", {}).get("angka", ()):
            lo, hi = x.get("rendah"), x.get("tinggi")
            if lo is None or hi is None:
                continue
            if x["jenis"] == "investasi":
                used = lct.pakai(x, level)
                if used:
                    out["investasi", name] = dict(low=round(100 * (lo / used - 1), 2), high=round(100 * (hi / used - 1), 2), sourced=True)
                continue
            used = lct.pakai(x, level, True)
            if not used or used < 0:
                continue
            kw = dict(low=lo, high=hi, unit=x["satuan"], middle=used, sourced=True, source=source)
            if x["jenis"] == "hemat" and _saved(p.tech[source], p.tech[name]):
                out["hemat", name] = kw
            elif x["jenis"] == "kurangi gas" and x.get("peran", "N2O") in p.tech[name].gases:
                out["gas", name, x.get("peran", "N2O")] = kw
    return out


def _saved(old, new) -> bool:
    """Apakah teknologi hasil retrofit memang memakai lebih sedikit daripada asalnya."""
    less = lambda a, b: any((at(a, y) or 0) > (at(b, y) or 0) + 1e-12 for y in _years(a, b))
    mixes = {m.name: m.need for m in old.mixes}
    return any(less(x, new.inputs.get(k, 0.0)) for k, x in old.inputs.items()) or any(m.name in mixes and less(mixes[m.name], m.need) for m in new.mixes)


# ---- Mengubah model yang sudah disusun -------------------------------------

def _years(*series) -> list:
    return sorted({y for s in series if isinstance(s, dict) for y in s}) or [0]


def _times(s, f):
    if isinstance(s, dict):
        return {y: None if x is None else x * f for y, x in s.items()}
    return None if s is None else s * f


def _part(old, new, f):
    """Penghematan `old - new` dikalikan `f`."""
    if not isinstance(old, dict) and not isinstance(new, dict):
        return old - (old - new) * f if old > new else new
    out = {}
    for y in _years(old, new):
        a, b = at(old, y), at(new, y)
        out[y] = None if a is None or b is None else a - (a - b) * f if a > b else b
    return out


def _investment(t, f):
    t.invest, t.install, t.infra = _times(t.invest, f), _times(t.install, f), _times(t.infra, f)
    for r in t.retrofits:
        r.invest = _times(r.invest, f)


def _apply(p, x: Item, v: float, share: dict):
    f = 1 + v / 100
    if x.kind == "harga":
        flow = p.flow[x.target]                          # tarif berubah utuh: harga per satuan dan biaya beban per MW
        flow.price, flow.charge = _times(flow.price, f), _times(flow.charge, f)
        for s in p.suppliers:
            if s.flow == x.target:
                s.price, s.charge = _times(s.price, f), _times(s.charge, f)
    elif x.kind == "investasi":
        _investment(p.tech[x.target], f)
    elif x.kind == "pemakaian":
        t = p.tech[x.target]
        t.inputs = {k: _times(s, f) if p.flow[k].kind == "energi" else s for k, s in t.inputs.items()}
        for m in t.mixes:
            m.need = _times(m.need, f)
    elif x.kind == "produksi":
        flow = p.flow[x.target]
        flow.demand = _times(flow.demand, f)
    elif x.kind == "karbon":
        p.carbon_price = _times(p.carbon_price, f)
    elif x.kind == "kurs":
        for t in p.techs:
            if t.name in share:
                _investment(t, 1 + share[t.name] * v / 100)
    elif x.kind == "diskonto":
        for t in p.techs:
            t.discount = max(0.0, t.discount + v / 100)
        p.social_discount = max(0.0, p.social_discount + v / 100)
    elif x.kind == "hemat":
        t, old = p.tech[x.target], p.tech[x.source]
        ratio = v / x.middle
        t.inputs = {k: _part(old.inputs[k], s, ratio) if k in old.inputs else s for k, s in t.inputs.items()}
        need = {m.name: m.need for m in old.mixes}
        for m in t.mixes:
            if m.name in need:
                m.need = _part(need[m.name], m.need, ratio)
    elif x.kind == "gas":
        t, old = p.tech[x.target], p.tech[x.source]
        ratio = v / x.middle
        t.gases = {g: _part(old.gases[g], s, ratio) if g in old.gases else s for g, s in t.gases.items()}


# ---- Menghitung ------------------------------------------------------------

def _choices(r) -> dict:
    """Porsi setiap teknologi, bahan bakar campuran, dan pemasok per tahun."""
    out, total = defaultdict(float), defaultdict(float)

    def add(group, name, amount):
        out[group, name] += amount
        total[group] += amount

    for row in r.tables["aktivitas"]:
        add(("teknologi", row["tahun"], r.project.tech[row["teknologi"]].output), row["teknologi"], row["aktivitas"])
    for year, x in r.decisions.items():
        for key, level in x.items():
            if key[0] == "F":
                add(("campuran", year, key[1].tech, key[2]), f"{key[1].tech}: {key[3]}", level)
    many = {f for f in r.project.flow if sum(s.flow == f for s in r.project.suppliers)}
    for row in r.tables["pembelian"]:
        if row["aliran"] in many:
            add(("pemasok", row["tahun"], row["aliran"]), f"{row['aliran']}: {row['pemasok']}", row["jumlah"])
    return {k: v / total[k[0]] for k, v in out.items() if total[k[0]] > 1e-9}


def _changed(a: dict, b: dict) -> list:
    groups = {g for g, _ in a} & {g for g, _ in b}      # produksi yang hilang sama sekali bukan pergantian pilihan
    return sorted({n for g, n in {*a, *b} if g in groups and abs(a.get((g, n), 0.0) - b.get((g, n), 0.0)) > SHIFT})


class _Lab:
    """Satu skenario dan acuannya, yang dihitung berulang dengan angka yang diubah."""

    def __init__(self, b, scenario, ref, total):
        self.b, self.scenario, self.ref = b, scenario, ref
        self.names = list(dict.fromkeys((ref, scenario)))
        built = {n: _built(b, n) for n in self.names}
        self.share = {n: _shares(*built[n]) for n in self.names}
        co2e = built[scenario][1].ghg == CO2E
        money = analysis._money(b)[0]
        self.units = dict(uang=b.money, emisi=co2e_unit(b.emission_unit) if co2e else b.emission_unit, per_ton=f"{money}/t {'CO2e' if co2e else 'CO2'}")
        self.done, self.total = 0, total * len(self.names)
        self.base_choices = None

    def head(self) -> dict:
        return dict(skenario=self.scenario, acuan=self.ref, satuan=self.units)

    def run(self, changes=()):
        """Generator: memberi tahu (ke, dari) sebelum setiap hitungan, dan mengembalikan ukurannya."""
        return self.measure((yield from self.solve(changes)))

    def solve(self, changes=()):
        """Generator seperti `run`, mengembalikan hasil mesin untuk skenario dan acuannya."""
        got = {}
        for name in self.names:
            self.done += 1
            yield self.done, self.total
            share = self.share[name]
            got[name] = self.b.run(name, change=lambda p: [_apply(p, x, v, share) for x, v in changes])
        return got

    def measure(self, got) -> dict:
        mine, base = got[self.scenario], got[self.ref]
        rate = base.project.social_discount
        model = lambda r: SimpleNamespace(tables=r.tables, p=r.project, years=[row["tahun"] for row in r.tables["biaya"]])
        t, zero = (analysis.sums(model(r), rate) for r in (mine, base))
        total = lambda s: s["investasi"] + s["operasi"] + s["energi_bahan"] + s["karbon"] + s["pajak_energi"] - s["subsidi"]
        emitted = lambda s: s["scope1"] + s["scope2"]
        per_ton = None
        if self.scenario != self.ref:
            extra, avoided = sum(t[k] - zero[k] for k in analysis.PARTS), emitted(zero) - emitted(t)
            floor = 1e-9 * (abs(zero["scope1"]) + abs(zero["scope2"]) + abs(t["scope1"]) + abs(t["scope2"]))
            if avoided > floor:
                per_ton = analysis.per_ton_factor(self.b) * extra / avoided
        now = _choices(mine)
        if self.base_choices is None:
            self.base_choices = now
        return {BIAYA: total(t), EMISI: emitted(t), PER_TON: per_ton, "berubah": _changed(self.base_choices, now), "melanggar": bool(mine.violations)}


def _check(x: Item):
    name = x.label
    for v in (x.low, x.high):
        if not isinstance(v, (int, float)) or v != v or abs(v) > 1e6:
            raise SensError(T("{0}: batas bawah dan atas harus angka.", name))
        if x.kind in ("hemat", "gas"):
            if v < 0 or (x.unit == "%" and v > 100):
                raise SensError(T("{0}: penghematan harus antara nol dan seluruh pemakaiannya.", name))
        elif x.kind != "diskonto" and v < -100:
            raise SensError(T("{0}: perubahan tidak boleh di bawah -100%.", name))


def _known(b, scenario, ref):
    for n in (scenario, ref):
        if n != BASE and b.scenario(n) is None:
            raise SensError(T("Skenario '{0}' tidak ada.", n))


def _drive(steps, tick):
    while True:
        try:
            done, total = next(steps)
        except StopIteration as e:
            return e.value
        if tick:
            tick(done, total)


def tornado(b, scenario, ref, chosen, tick=None) -> dict:
    """Setiap angka diuji sendiri di batas bawah dan atasnya. `tick(ke, dari)` dipanggil sebelum setiap hitungan."""
    return _drive(tornado_steps(b, scenario, ref, chosen), tick)


def tornado_steps(b, scenario, ref, chosen):
    """Seperti `tornado`, tetapi satu hitungan setiap langkah, supaya bisa dihentikan di tengah jalan."""
    _known(b, scenario, ref)
    if not chosen:
        raise SensError(T("Pilih minimal satu angka untuk diuji."))
    for x in chosen:
        _check(x)
    lab = _Lab(b, scenario, ref, 2 * len(chosen) + 1)
    base = yield from lab.run()
    rows = []
    for x in chosen:
        row = dict(angka=x.to_dict())
        for side, v in (("bawah", x.low), ("atas", x.high)):
            row[side] = dict(nilai=v) | (yield from lab.run([(x, v)]))
        rows.append(row)
    return lab.head() | dict(jenis="tornado", dasar=base, baris=rows)


def steps(x: Item, n: int) -> list:
    """`n` nilai yang berjarak sama dari batas bawah ke batas atas."""
    out = [round(x.low + (x.high - x.low) * i / (n - 1), 6) for i in range(n)]
    return [int(v) if v == int(v) else v for v in out]


def two_way(b, scenario, ref, x: Item, y: Item, nx: int = 5, ny: int = 5, tick=None) -> dict:
    """Tabel dua arah: `sel[j][i]` dihitung dengan x = `x[i]` dan y = `y[j]`."""
    return _drive(two_way_steps(b, scenario, ref, x, y, nx, ny), tick)


def two_way_steps(b, scenario, ref, x: Item, y: Item, nx: int = 5, ny: int = 5):
    _known(b, scenario, ref)
    if x.key == y.key:
        raise SensError(T("Pilih dua angka yang berbeda."))
    if not all(isinstance(n, int) and 2 <= n <= MOST for n in (nx, ny)):
        raise SensError(T("Jumlah langkah harus 2 sampai {0}.", MOST))
    for item in (x, y):
        _check(item)
    xs, ys = steps(x, nx), steps(y, ny)
    lab = _Lab(b, scenario, ref, nx * ny + 1)
    base = yield from lab.run()
    cells = []
    for w in ys:
        row = []
        for v in xs:
            row.append((yield from lab.run([(x, v), (y, w)])))
        cells.append(row)
    return lab.head() | dict(jenis="dua", dasar=base, angka_x=x.to_dict(), angka_y=y.to_dict(), x=xs, y=ys, sel=cells)
