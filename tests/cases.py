"""Data acak dalam notasi manual, dan penerjemahnya menjadi proyek Divo."""
import random

from divo import (BuildLimit, EmissionLimit, Flow, Project, Retrofit, ShareLimit, StockLimit, Supplier, SupplyLimit, Technology)

YEAR0 = 2025


def random_case(seed: int, vintage: bool) -> dict:
    """`vintage`: konsumsi energi dan hasil alat baru berubah setiap tahun."""
    g = random.Random(seed)
    u = g.uniform
    slope = (lambda lo, hi: (u(lo, hi), -u(0.002, 0.015) * lo)) if vintage else u

    def tool(service, energy, stock=None, proses=("-",), f0=0.0, feed=None, B=(20, 120)):
        return dict(A={service: (1.0, u(0, 0.004)) if vintage else u(0.9, 1.1)}, E=energy, U=feed or {}, f0=f0,
                    B=u(*B), SC=u(0, 0.2), alpha=u(0.05, 0.3), T=g.randint(12, 30), beta=u(1.5, 3.5), g0=u(1, 6),
                    operasi=u(0.8, 1.0), xi=(0.0, u(0, 0.004)), stok=stock or {}, proses=list(proses))

    grow = u(0.5, 4)
    alat = {
        "K1": tool("klinker", {"batu bara": slope(3.6, 4.2), "listrik": slope(0.08, 0.11)},
                   {-g.randint(8, 14): u(20, 40), -g.randint(3, 7): u(20, 40), 0: u(5, 15)}, ("-", "ccs"), 0.52),
        "K2": tool("klinker", {"batu bara": slope(1.2, 1.8), "gas": slope(1.4, 1.8), "listrik": slope(0.06, 0.09)},
                   None, ("-", "ccs"), 0.52, {"gas": u(0, 0.3)}, (90, 200)),
        "G1": tool("semen", {"klinker": u(0.80, 0.90), "listrik": slope(0.03, 0.05)}, {-6: u(60, 90)}, B=(10, 30)),
        "G2": tool("semen", {"klinker": u(0.55, 0.70), "aditif": u(0.3, 0.4), "listrik": slope(0.03, 0.06)}, B=(15, 50)),
        "PLN": tool("listrik", {"jaringan": 1.0}, {0: 500.0}, B=(0.1, 0.2)),
        "GT": tool("listrik", {"gas": slope(8.0, 10.0)}, None, f0=0.0, B=(20, 200)),
    }
    alat["PLN"].update(A={"listrik": 1.0}, xi=0.0, g0=0.0)
    return dict(
        tahun=10, alat=alat,
        proses={"-": dict(d=0.0, e=0.0, b=0.0, g=0.0), "ccs": dict(d=u(0.8, 0.95), e=u(0.1, 0.4), b=u(5, 30), g=0.0 if vintage else u(0.5, 3))},
        energi={"batu bara": dict(g=(u(3, 5), 0.05), pajak=u(0, 0.3), f=0.0946), "gas": dict(g=(u(5, 9), 0.1), pajak=0.0, f=0.0561),
                "jaringan": dict(g=u(60, 90), pajak=0.0, f=u(0.4, 0.9)), "aditif": dict(g=u(10, 30), pajak=0.0, f=0.0),
                "listrik": dict(g=0.0, pajak=0.0, f=0.0), "klinker": dict(g=0.0, pajak=0.0, f=0.0)},
        permintaan={"semen": (u(70, 85), grow)}, internal=["klinker", "listrik"], psi={"listrik": u(0.9, 1.0)},
        pajak_emisi=(0.0, u(0, 14)),
        pangsa={("semen", ("G2",)): (0.0, u(0.2, 0.7)), ("klinker", ("K2",)): (None, u(0.4, 1.0)),
                ("listrik", ("GT",)): (None, u(0.2, 0.9))},
        bangun={"K2": (0.0, u(5, 20)), "G2": (u(0, 1), u(8, 40))}, laju={"GT": u(0.1, 1.0)},
        batas_stok={"GT": (0.0, u(1, 5))}, pasokan={"gas": (0.0, u(60, 200)), "aditif": (u(0, 2), 1e4)},
        batas_emisi=(u(60, 95), -u(0, 9)) if g.random() < 0.6 else None)


def _s(v, years):
    """Deret manual (nilai awal, perubahan) menjadi deret tahun Divo."""
    if isinstance(v, tuple):
        return {YEAR0 + y: v[0] + v[1] * y for y in years}
    return v


def to_divo(d: dict) -> Project:
    span = range(-20, d["tahun"])
    ahead = range(d["tahun"])
    services = {j for a in d["alat"].values() for j in a["A"]}
    flows = []
    for k in list(d["energi"]) + [j for j in services if j not in d["energi"]]:
        e = d["energi"].get(k, dict(g=0.0, pajak=0.0, f=0.0))
        D = d["permintaan"].get(k, 0.0)
        flows.append(Flow(k, kind="energi", price=None if k in services else _s(e["g"], ahead), tax=e["pajak"],
                          ef_fossil=e["f"], demand=_s(D, ahead), supply_rate=d["psi"].get(k, 1.0)))
    techs, limits = [], []
    names = {}
    for l, a in d["alat"].items():
        total = lambda y: sum(e[0] + e[1] * y if isinstance(e, tuple) else e for e in a["E"].values())
        for p in a["proses"]:
            q = d["proses"][p]
            name = l if p == "-" else f"{l}+{p}"
            names.setdefault(l, []).append(name)
            E = {k: {YEAR0 + y: (1 + q["e"]) * (e[0] + e[1] * y if isinstance(e, tuple) else e) for y in span}
                 for k, e in a["E"].items()}
            techs.append(Technology(
                name, l, next(iter(a["A"])), {j: _s(v, span) for j, v in a["A"].items()}, E, dict(a["U"]),
                process_co2=a["f0"], capture=q["d"], subsidy=a["SC"], life=a["T"], discount=a["alpha"], rate=a["operasi"],
                invest={YEAR0 + y: a["B"] + q["b"] * total(y) for y in ahead},
                opex={YEAR0 + y: a["g0"] + q["g"] * total(y) for y in ahead},
                op_saving=_s(a["xi"], ahead), retirement="weibull", beta=a["beta"],
                existing={YEAR0 + h: v for h, v in a["stok"].items()} if p == "-" else {},
                retrofits=[Retrofit(l, {YEAR0 + y: q["b"] * total(y) for y in ahead})] if p != "-" else []))
    for i, ((j, ls), (lo, hi)) in enumerate(d["pangsa"].items()):
        limits.append(ShareLimit(f"Pangsa {i}", j, [n for l in ls for n in names[l]], lo, hi))
    for l, (lo, hi) in d["bangun"].items():
        limits.append(BuildLimit(f"Bangun {l}", names[l], lo, hi))
    for l, eta in d["laju"].items():
        limits.append(BuildLimit(f"Laju {l}", names[l], growth_max=eta))
    for l, (lo, hi) in d["batas_stok"].items():
        limits.append(StockLimit(f"Stok {l}", names[l], lo, hi))
    for k, (lo, hi) in d["pasokan"].items():
        limits.append(SupplyLimit(f"Pasokan {k}", k, lo, hi))
    if d["batas_emisi"] is not None:
        limits.append(EmissionLimit("Batas emisi", _s(d["batas_emisi"], ahead)))
    return Project("acak", YEAR0, YEAR0 + d["tahun"] - 1, flows, techs, limits,
                   carbon_price=_s(d["pajak_emisi"], ahead))


# ---- Umur aset dan rincian biaya (v1.1) --------------------------------------

def acak_aset(seed: int) -> dict:
    """Data acak untuk manual_aset.hitung. Tahun ditulis relatif terhadap tahun awal."""
    g = random.Random(10_000 + seed)
    u, maybe = g.uniform, lambda p, v, d=0.0: v if g.random() < p else d

    def alat(bahan, pakai, bangun, variabel, stok=None):
        umur = g.randint(8, 25)
        siap = maybe(0.6, u(0.7, 0.98), 1.0)
        return dict(bahan=bahan, pakai=pakai, bangun=(bangun, maybe(0.5, u(2, 20)), maybe(0.4, u(2, 15))), subsidi=maybe(0.3, u(0, 0.3)), umur=umur, bunga=u(0.04, 0.16),
                    masa=maybe(0.5, g.randint(1, 5), 0), turun=maybe(0.5, u(0.005, 0.04)), variabel=variabel, tetap=maybe(0.7, u(0.5, 9)), tetap_persen=maybe(0.4, u(0.005, 0.04)),
                    bongkar=maybe(0.5, u(1, 60)), sisa=maybe(0.4, u(1, 25)), siap=siap, minimum=maybe(0.3, u(0.1, 0.6) * siap), tua=maybe(0.6, u(0.002, 0.02)),
                    mulai=maybe(0.4, g.randint(1, 5), None), cara=g.choice(("alami", "dini", "dini", "perpanjang", "perpanjang")), biaya_tambah=u(0.5, 15), tambah=g.randint(2, 8),
                    stok={-y: u(10, 45) for y in g.sample(range(1, umur), g.randint(1, 3))} if stok else {})

    d = dict(tahun=10, alat={
        "Lama": alat("batu bara", u(3.0, 4.5), u(40, 90), u(2, 6), True), "Biasa": alat("batu bara", u(2.2, 3.2), u(50, 120), u(2, 6), g.random() < 0.6),
        "Gas": alat("gas", u(1.8, 2.8), u(40, 130), u(1, 5)), "Listrik": alat("listrik", u(1.2, 2.0), u(80, 200), u(1, 5))},
        harga={"batu bara": u(2, 5), "gas": u(5, 10), "listrik": u(12, 25)}, faktor={"batu bara": 0.0946, "gas": 0.0561, "listrik": 0.0}, pajak=maybe(0.7, u(5, 120)),
        minta=(u(50, 90), u(-4, 5)), pangsa={"Listrik": (None, u(0.3, 1.0)), "Gas": (None, u(0.3, 1.0))})
    d["alat"]["Biasa"]["mulai"] = None                   # selalu ada satu alat yang boleh dibangun
    return d


def aset_divo(d: dict) -> Project:
    flows = [Flow("produk", "t", "produk", demand={YEAR0 + y: d["minta"][0] + d["minta"][1] * y for y in range(d["tahun"])})]
    flows += [Flow(k, "GJ", "energi", price=v, ef_fossil=d["faktor"][k]) for k, v in d["harga"].items()]
    techs = [Technology(n, "proses", "produk", {"produk": 1.0}, {a["bahan"]: a["pakai"]}, invest=a["bangun"][0], install=a["bangun"][1], infra=a["bangun"][2], subsidy=a["subsidi"],
                        opex=a["variabel"], fixed=a["tetap"], fixed_share=a["tetap_persen"], life=a["umur"], discount=a["bunga"], lead=a["masa"], learning=a["turun"],
                        dismantle=a["bongkar"], salvage=a["sisa"], available=a["siap"], least=a["minimum"], aging=a["tua"], start=None if a["mulai"] is None else YEAR0 + a["mulai"],
                        replace=a["cara"], extend_cost=a["biaya_tambah"], extend_years=a["tambah"], existing={YEAR0 + y: q for y, q in a["stok"].items()})
             for n, a in d["alat"].items()]
    limits = [ShareLimit(f"Pangsa {n}", "produk", [n], None, hi) for n, (_, hi) in d["pangsa"].items()]
    return Project("aset", YEAR0, YEAR0 + d["tahun"] - 1, flows, techs, limits, carbon_price=d["pajak"])


# ---- Pasokan energi (v1.1) ---------------------------------------------------

def acak_pasokan(seed: int) -> dict:
    """Data acak untuk manual_pasokan.hitung: PLN, penjual lain, kontrak, REC, captive, PLTS, boiler, pompa panas, dua pemasok batu bara."""
    g = random.Random(20_000 + seed)
    u, maybe = g.uniform, lambda p, v, d=0.0: v if g.random() < p else d
    tahun, minta = 8, u(80, 120)

    def penjual(harga, ef, **kw):
        jam = maybe(0.6, u(3000, 8000) / 1000, None)            # GWh per MW setahun
        s = dict(harga=(harga, u(-1, 2)), lokasi=ef, pasar=maybe(0.5, u(0, 1.1), ef), min=0.0, maks=None, mulai=0, akhir=99, jam=jam,
                 beban=u(5, 60) if jam else 0.0, tetap=maybe(0.4, u(1, 8)) if jam else 0.0, daya=maybe(0.4, u(5, 25), None) if jam else None)
        return s | kw

    def alat(hasil, bara, listrik, investasi, stok=(), kap=None):
        umur = g.randint(8, 25)
        return dict(hasil=hasil, bara=bara, listrik=listrik, investasi=investasi, operasi=u(0.5, 6), umur=umur, bunga=u(0.04, 0.15), kap=kap,
                    stok={-h: u(8, 40) for h in g.sample(range(1, umur), len(stok))})

    d = dict(tahun=tahun, produk=minta, listrik=u(0.6, 1.2), uap=u(0.3, 0.8), serap=u(0.05, 0.4), pajak=maybe(0.6, u(5, 90)), kena=g.choice(("", "lokasi", "pasar", "pasar")),
             penjual={"Beli": penjual(u(60, 90), u(0.5, 1.0)), "Lain": penjual(u(60, 95), u(0.2, 1.0))}, rec={}, batas=None)
    d["ef bara"] = 0.095
    if g.random() < 0.7:
        mulai, isi = g.randint(0, 4), u(5, 40)
        d["penjual"]["Kontrak"] = penjual(u(55, 100), u(0, 0.3), min=isi * maybe(0.6, u(0.2, 1)), maks=isi, mulai=mulai, akhir=mulai + g.randint(1, 6))
    for n in ("REC", "REC lama")[:g.choice((0, 1, 1, 2))]:
        d["rec"][n] = dict(harga=u(0.5, 30), maks=maybe(0.7, u(5, 80), None), mulai=maybe(0.3, g.randint(1, 4), 0), akhir=maybe(0.3, g.randint(4, 7), 99))
    d["bahan bakar"] = {"Dekat": dict(harga=u(2, 4), maks=u(50, 400)), "Jauh": dict(harga=u(4, 8), maks=None)}
    d["pembangkit"] = {"Captive": alat("listrik", u(8, 12), 0.0, u(100, 400), range(g.randint(0, 2))), "PLTS": alat("listrik", 0.0, 0.0, u(150, 700), kap=maybe(0.6, u(5, 30), None)),
                       "Boiler": alat("uap", u(3.8, 5), u(0, 0.05), u(10, 60), range(g.randint(0, 2))), "Pompa panas": alat("uap", 0.0, u(0.25, 0.5), u(50, 200))}
    if g.random() < 0.5:
        d["batas"] = (g.choice(("lokasi", "pasar")), (minta * d["listrik"] * u(0.4, 1.2) + 40, -u(0, 5)))
    return d


def pasokan_divo(d: dict) -> Project:
    ys = range(d["tahun"])
    P, batu = d["penjual"], d["bahan bakar"]
    beli = P["Beli"]
    flows = [Flow("produk", "t", "produk", demand=d["produk"]),
             Flow("listrik", "GWh", "energi", price={YEAR0 + y: beli["harga"][0] + beli["harga"][1] * y for y in ys}, ef_scope2=beli["lokasi"], ef_market=beli["pasar"],
                  charge=beli["beban"], connected=beli["tetap"], power_max=beli["daya"], load=beli["jam"]),
             Flow("uap", "GWh", "energi"), Flow("batu bara", "GJ", "energi", price=batu["Jauh"]["harga"], ef_fossil=d["ef bara"])]
    suppliers = [Supplier("Dekat", "batu bara", "kontrak", batu["Dekat"]["harga"], max=batu["Dekat"]["maks"])]
    for n, s in P.items():
        if n != "Beli":
            suppliers.append(Supplier(n, "listrik", "kontrak" if n == "Kontrak" else "beli", {YEAR0 + y: s["harga"][0] + s["harga"][1] * y for y in ys}, 0.0, s["lokasi"], s["pasar"],
                                      s["min"] or None, s["maks"], YEAR0 + s["mulai"], YEAR0 + s["akhir"], s["beban"], s["tetap"], s["daya"], s["jam"]))
    suppliers += [Supplier(n, "listrik", "rec", r["harga"], max=r["maks"], start=YEAR0 + r["mulai"], end=YEAR0 + r["akhir"]) for n, r in d["rec"].items()]
    techs = [Technology("Pabrik", "proses", "produk", {"produk": 1.0}, {"listrik": d["listrik"], "uap": d["uap"]}, existing={YEAR0: 1000.0}, life=30)]
    limits = [ShareLimit("Serapan PLTS", "listrik", ["PLTS"], None, d["serap"])]
    for n, a in d["pembangkit"].items():
        techs.append(Technology(n, "Pasokan", a["hasil"], {a["hasil"]: 1.0}, {"batu bara": a["bara"], "listrik": a["listrik"]}, invest=a["investasi"], opex=a["operasi"], life=a["umur"],
                                discount=a["bunga"], existing={YEAR0 + h: q for h, q in a["stok"].items()}))
        if a["kap"] is not None:
            limits.append(StockLimit(f"Kapasitas {n}", [n], None, a["kap"]))
    if d["batas"]:
        basis, (awal, ubah) = d["batas"]
        limits.append(EmissionLimit("Emisi", {YEAR0 + y: awal + ubah * y for y in ys}, scope2=True, basis=basis))
    return Project("pasokan", YEAR0, YEAR0 + d["tahun"] - 1, flows, techs, limits, carbon_price=d["pajak"], carbon_price_scope2=bool(d["kena"]), basis=d["kena"] or "lokasi", suppliers=suppliers)
