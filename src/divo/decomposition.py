"""Selisih emisi dipecah menurut penyebab, dengan LMDI aditif (Ang, 2005). Nol ditangani menurut Ang dan Liu (2007).

Emisi yang dipecah adalah Scope 1 bersih ditambah Scope 2 pada basis proyek. Untuk satu proses p dan satu bahan atau listrik j:

    emisi = produksi (D) x energi per produk (E_p / D) x pangsa (q_pj / E_p) x faktor emisi

Emisi proses dan CO2 yang ditangkap (bertanda negatif) masing-masing D x jumlah per produk. Karena setiap suku tepat
sebesar hasil kalinya, jumlah semua pengaruh sama dengan selisih emisinya, tanpa sisa.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import log, prod

from .bahasa import T
from .gases import CO2E
from .model import Project, at, values
from .physics import other_gases

EFFECTS = (("produksi", T("Jumlah produksi")), ("intensitas", T("Pemakaian energi per produk")), ("bahan_bakar", T("Ganti bahan bakar")),
           ("faktor_listrik", T("Faktor listrik")), ("proses", T("Emisi proses")), ("tangkap", T("Penangkapan CO2")))
KEYS = tuple(k for k, _ in EFFECTS)
TRACE = 1e-9             # di bawah bagian ini dari nilai terbesarnya dianggap sisa pembulatan


def lmdi(v0: float, v1: float, f0: tuple, f1: tuple) -> tuple:
    """Pengaruh tiap faktor pada selisih `v1 - v0`, dengan v = hasil kali faktornya."""
    delta = v1 - v0
    if not v0 and not v1:
        return (0.0,) * len(f0)
    if v0 * v1 > 0:
        weight = v0 if abs(delta) <= TRACE * abs(v0) else delta / log(v1 / v0)
        return tuple(weight * log(b / a) for a, b in zip(f0, f1))
    # Salah satu sisinya nol: seluruh selisih milik faktor yang menjadi atau berasal dari nol
    zero = [i for i, (a, b) in enumerate(zip(f0, f1)) if a * b <= 0] or list(range(len(f0)))
    return tuple(delta / len(zero) if i in zero else 0.0 for i in range(len(f0)))


@dataclass
class Breakdown:
    """Isi emisi satu skenario pada satu tahun."""
    year: int
    demand: float               # jumlah produksi (D)
    used: dict                  # {(proses, aliran): pemakaian}; dalam satuan energi bila alirannya bisa diubah
    burned: dict                # {(proses, aliran): emisi pembakaran}
    bought: dict                # {aliran: Scope 2}
    process: dict               # {proses: emisi proses}
    captured: dict              # {proses: CO2 ditangkap}
    energy: set                 # aliran yang dihitung dalam satuan energi

    @property
    def total(self) -> float:
        return sum(self.burned.values()) + sum(self.bought.values()) + sum(self.process.values()) - sum(self.captured.values())


def _products(p: Project) -> list:
    wanted = [f for f in p.flows if any(v > 0 for v in values(f.demand))]
    return [f for f in wanted if f.kind == "produk"] or wanted


def _demand(p: Project, tables: dict, year: int) -> float:
    """Jumlah produksi. Produk yang satuannya berbeda dijumlahkan sebagai indeks terhadap tahun dasar."""
    got = {r["aliran"]: r["permintaan"] for r in tables["neraca"] if r["tahun"] == year}
    products = _products(p)
    same = len({f.unit for f in products}) <= 1
    return sum(got.get(f.name, 0.0) / (1.0 if same else at(f.demand, p.base_year) or 1.0) for f in products) or 1.0


def _purchases(p: Project, tables: dict, year: int) -> dict:
    """{aliran: Scope 2} pada basis proyek."""
    out = defaultdict(float)
    if "pembelian" in tables:
        column = "scope2_pasar" if p.basis == "pasar" else "scope2"
        for r in tables["pembelian"]:
            if r["tahun"] == year:
                out[r["aliran"]] += r[column]
    else:                       # hasil sebelum v1.1 hanya mengenal satu pemasok untuk setiap aliran
        for r in tables["neraca"]:
            f = p.flow.get(r["aliran"])
            if r["tahun"] == year and f and f.price is not None:
                out[f.name] += r["beli"] * at(f.ef_scope2, year)
    return dict(out)


def _counted(p: Project, k: str, bought: dict) -> bool:
    """Aliran yang ikut dihitung: berfaktor emisi, atau energi yang dibeli dari luar. Uap buatan sendiri tidak,
    karena bahan bakarnya sudah dihitung di proses yang membuatnya."""
    f = p.flow[k]
    if bought.get(k) or any(v for s in (f.ef_fossil, f.ef_bio, f.ef_ch4, f.ef_n2o, f.ef_scope2) for v in values(s)):
        return True
    return f.kind == "energi" and (f.price is not None or any(s.flow == k and s.kind != "rec" for s in p.suppliers))


def breakdown(p: Project, tables: dict, year: int, energy: dict) -> Breakdown:
    """`energy`: {aliran: pengali ke satuan energi}. Aliran yang tidak ada di situ dihitung dalam satuannya sendiri."""
    here = lambda name: (r for r in tables[name] if r["tahun"] == year)
    bought = _purchases(p, tables, year)
    perf = {(r["teknologi"], r["dibangun"]): r["kinerja"] for r in here("aktivitas")}
    wide = p.ghg == CO2E
    used, fossil, extra = defaultdict(float), defaultdict(float), defaultdict(float)
    for r in here("aliran_teknologi"):
        k = r["aliran"]
        if r["arah"] != "pakai" or not _counted(p, k, bought):
            continue
        t, f, key = p.tech[r["teknologi"]], p.flow[k], (r["proses"], k)
        since = perf.get((r["teknologi"], r["dibangun"]), r["dibangun"])
        burned = r["jumlah"] * (1.0 - at(t.feedstock.get(k, 0.0), since))
        used[key] += r["jumlah"] * energy.get(k, 1.0)
        fossil[key] += burned * at(f.ef_fossil, year)
        if wide:
            extra[key] += other_gases(p, {"CH4": burned * (at(t.ch4[k], since) if k in t.ch4 else at(f.ef_ch4, year)),
                                          "N2O": burned * (at(t.n2o[k], since) if k in t.n2o else at(f.ef_n2o, year))})

    energy_co2, process, captured, more = (defaultdict(float) for _ in range(4))
    for r in here("emisi"):
        energy_co2[r["proses"]] += r["co2_energi"]
        process[r["proses"]] += r["co2_proses"]
        captured[r["proses"]] += r["ditangkap"]
        more[r["proses"]] += r.get("co2e", r["bersih"]) - r["bersih"]
    burned = {}
    for proc in energy_co2:          # angka tabel hasil yang dipegang; hitungan per bahan hanya membaginya
        keys = [k for k in used if k[0] == proc]
        mine = sum(fossil[k] for k in keys)
        for k in keys:
            burned[k] = fossil[k] * (energy_co2[proc] / mine if mine else 0.0) + extra[k]
        process[proc] += more[proc] - sum(extra[k] for k in keys) + (0.0 if mine else energy_co2[proc])

    def clean(d):
        top = max((abs(v) for v in d.values()), default=0.0)
        return {k: v for k, v in d.items() if abs(v) > TRACE * top}

    used = clean(used)
    return Breakdown(year, _demand(p, tables, year), used, clean({k: v for k, v in burned.items() if k in used}),
                     clean(bought), clean(process), clean(captured), {k for k in energy if k in p.flow})


def compare(a: Breakdown, b: Breakdown) -> dict:
    """Pengaruh tiap penyebab atas selisih emisi `b - a`, juga dipecah menurut proses."""
    energy = a.energy | b.energy
    sides = (a, b)
    per_process, amounts = [defaultdict(float), defaultdict(float)], [defaultdict(float), defaultdict(float)]
    for i, x in enumerate(sides):
        for (proc, k), v in x.used.items():
            amounts[i]["proses", proc] += v if k in energy else 0.0
            amounts[i]["aliran", k] += v
    effects = {k: dict() for k in KEYS}
    processes = defaultdict(float)

    def add(proc, names, parts):
        """Satu suku: `parts` berisi faktor di kedua sisi; None berarti tidak terdefinisi dan diisi dari sisi lain."""
        f0, f1 = (tuple(z if z is not None else (w if w is not None else 0.0) for z, w in zip(parts[i], parts[1 - i])) for i in (0, 1))
        sign = -1.0 if "tangkap" in names else 1.0
        v0, v1 = prod(f0), prod(f1)
        for name, value in zip(names, lmdi(v0, v1, f0, f1)):
            effects[name][proc] = effects[name].get(proc, 0.0) + sign * value
        processes[proc] += sign * (v1 - v0)

    ratio = lambda top, bottom: top / bottom if bottom else None
    pairs = dict.fromkeys([*a.used, *b.used])
    for key in pairs:
        proc, k = key
        heads = []
        for i, x in enumerate(sides):
            q, total = x.used.get(key, 0.0), amounts[i]["proses", proc]
            heads.append(([x.demand, total / x.demand, ratio(q, total)] if k in energy else [x.demand, q / x.demand],
                          ratio(x.burned.get(key, 0.0), q), ratio(x.bought.get(k, 0.0), amounts[i]["aliran", k])))
        names = ("produksi", "intensitas", "bahan_bakar") if k in energy else ("produksi", "intensitas")
        add(proc, (*names, "bahan_bakar"), [[*h, fuel] for h, fuel, _ in heads])
        add(proc, (*names, "faktor_listrik"), [[*h, power] for h, _, power in heads])
    for proc in dict.fromkeys([*a.process, *b.process]):
        add(proc, ("produksi", "proses"), [[x.demand, x.process.get(proc, 0.0) / x.demand] for x in sides])
    for proc in dict.fromkeys([*a.captured, *b.captured]):
        add(proc, ("produksi", "tangkap"), [[x.demand, x.captured.get(proc, 0.0) / x.demand] for x in sides])
    for k in dict.fromkeys([*a.bought, *b.bought]):          # dibeli tetapi tidak dipakai teknologi mana pun
        add("", ("produksi", "faktor_listrik"),
            [[x.demand, 0.0 if amounts[i]["aliran", k] else x.bought.get(k, 0.0) / x.demand] for i, x in enumerate(sides)])

    return dict(before=a.total, after=b.total, effects={k: sum(v.values()) for k, v in effects.items()},
                detail={k: {p: v for p, v in d.items() if p} for k, d in effects.items()},
                processes={p: v for p, v in processes.items() if p}, other=processes.get("", 0.0))
