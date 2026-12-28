"""Rumus yang dipakai kedua mode: stok, koefisien teknologi, energi, emisi, dan biaya.

Nomor persamaan mengacu ke Hanaoka dkk. (2015), bagian I.2.1; lihat docs/id/sources.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .gases import CO2E, GWP, co2e
from .model import PURCHASE, Project, State, Technology, at


def survival(t: Technology, age: int) -> float:
    """Bagian stok yang bertahan dari tahun lalu ke tahun ini, saat umurnya `age`."""
    if t.retirement == "umur":                     # utuh sampai umur habis
        return 1.0 if age < t.life else 0.0
    if t.retirement == "rata":                     # cara lama: 1/T pensiun tiap tahun
        return 1.0 - 1.0 / t.life
    return max(0.0, 1.0 - t.beta * age ** (t.beta - 1) / t.life ** t.beta)       # (26)


def standing(t: Technology, s: State, year: int) -> float:
    """Seperti `survival`, untuk satu kelompok kapasitas: yang umurnya diperpanjang utuh sampai `until`."""
    if s.until:
        return 1.0 if year < s.until else 0.0
    return survival(t, year - s.built)


def years_left(t: Technology, s: State, year: int) -> int:
    """Sisa umur di awal `year`. Untuk pensiun bertahap: umur acuan dikurangi umur sekarang."""
    return max(0, (s.until or s.built + t.life) - year)


def crf(rate: float, life: int) -> float:
    """Faktor pengubah investasi menjadi cicilan tahunan (33)."""
    if rate == 0:
        return 1.0 / life
    g = (1 + rate) ** life
    return rate * g / (g - 1)


def building(rate: float, lead: int) -> float:
    """Pengali bunga selama pembangunan. Dananya keluar merata, rata-rata di tengah setiap tahun masa bangun."""
    if not lead or not rate:
        return 1.0
    return sum((1 + rate) ** (i + 0.5) for i in range(lead)) / lead


def carry_over(p: Project, stock: dict, year: int) -> dict:
    """Stok tahun lalu yang masih ada di `year` (23)."""
    out, top = {}, {}
    for s, cap in stock.items():
        top[s.tech] = max(top.get(s.tech, 0.0), cap)
    for s, cap in stock.items():
        left = cap * standing(p.tech[s.tech], s, year)
        if left > 1e-12 * top[s.tech]:                   # sisa yang tidak berarti dibuang
            out[s] = left
    return out


def ended(p: Project, stock: dict, carry: dict) -> dict:
    """Kapasitas tahun lalu yang umurnya habis, yaitu yang tidak ada lagi di `carry`."""
    out = {s: cap - carry.get(s, 0.0) for s, cap in stock.items()}
    return {s: v for s, v in out.items() if v > 1e-9 * stock[s]}


def initial_stock(p: Project) -> dict:
    return {State(t.name, y, y): float(c) for t in p.techs for y, c in t.existing.items() if c > 0}


@dataclass
class Use:
    """Pemakaian satu aliran per satuan aktivitas beserta CO2-nya, dan kg CH4 serta N2O bila dihitung."""
    qty: float
    fossil: float
    bio: float
    ch4: float = 0.0
    n2o: float = 0.0


@dataclass
class Coef:
    """Koefisien satu kelompok kapasitas pada satu tahun, per satuan aktivitas."""
    out: dict
    inputs: dict            # {aliran: Use}
    mixes: dict             # {campuran: (kebutuhan, {aliran: Use per satuan kebutuhan})}
    process_co2: float
    capture: float
    opex: float
    opex_subsidy: float
    rate: float             # aktivitas paling tinggi per satuan kapasitas, sesudah faktor ketersediaan
    least: float = 0.0      # aktivitas paling rendah per satuan kapasitas
    gases: dict = field(default_factory=dict)       # {gas: kg gas proses}


def coef(p: Project, s: State, year: int) -> Coef:
    t = p.tech[s.tech]
    save = 1.0 - at(t.op_saving, year)             # (1 - xi)
    save *= (1.0 + t.aging) ** max(0, year - s.perf)       # kinerja turun karena umur, sejak dibangun atau diretrofit

    def use(flow, qty):
        f = p.flow[flow]
        burned = qty * (1.0 - at(t.feedstock.get(flow, 0.0), s.perf))            # (1 - U)
        u = Use(qty, burned * at(f.ef_fossil, year), burned * at(f.ef_bio, year))
        if wide:                                       # faktor teknologi ikut tahun kinerja; faktor aliran ikut tahun hitung
            u.ch4 = burned * (at(t.ch4[flow], s.perf) if flow in t.ch4 else at(f.ef_ch4, year))
            u.n2o = burned * (at(t.n2o[flow], s.perf) if flow in t.n2o else at(f.ef_n2o, year))
        return u

    wide = p.ghg == CO2E

    inputs = {k: use(k, at(q, s.perf) * (save if p.flow[k].kind == "energi" else 1.0))
              for k, q in t.inputs.items()}
    mixes = {m.name: (at(m.need, s.perf) * save, {k: use(k, at(c, s.perf)) for k, c in m.options.items()})
             for m in t.mixes}
    return Coef(out={k: at(q, s.perf) for k, q in t.outputs.items()}, inputs=inputs, mixes=mixes,
                process_co2=at(t.process_co2, s.perf), capture=at(t.capture, s.perf),
                opex=at(t.opex, year), opex_subsidy=at(t.opex_subsidy, year), rate=at(t.rate, year) * at(t.available, year),
                least=at(t.rate, year) * at(t.least, year), gases={g: at(v, s.perf) for g, v in t.gases.items()} if wide else {})


def other_gases(p: Project, masses: dict) -> float:
    """CO2e dari gas selain CO2 (kg), dalam satuan emisi proyek. Tidak ikut ditangkap."""
    return co2e(masses, p.gwp) * p.per_kg


def added(u: Use) -> dict:
    return {"CH4": u.ch4, "N2O": u.n2o}


def net_co2(capture: float, fossil: float, bio: float) -> float:
    """CO2 bersih: sisa fosil dan proses, dikurangi CO2 biogenik yang ditangkap."""
    return (1.0 - capture) * fossil - capture * bio


@dataclass
class Buy:
    """Satu pemasok dari luar pada satu tahun: pemasok "Beli" suatu aliran, pemasok tambahan, atau REC."""
    key: tuple                      # ("P", aliran) untuk "Beli", ("S", nama) untuk yang lain
    name: str
    flow: str
    kind: str
    price: float
    tax: float
    loc: float                      # CO2 per satuan, berbasis lokasi dan berbasis pasar
    mkt: float
    lo: float | None = None
    hi: float | None = None
    open: bool = True
    charge: float = 0.0
    connected: float = 0.0
    power_max: float | None = None
    load: float | None = None

    def power(self, amount: float) -> float:
        """Daya tersambung yang dibayar untuk membeli sebanyak `amount` setahun."""
        return max(self.connected, amount / self.load) if self.load else 0.0

    def ef(self, basis: str) -> float:
        return self.mkt if basis == "pasar" else self.loc


def buys(p: Project, year: int) -> list:
    """Semua pemasok dari luar di `year`, urut menurut aliran; "Beli" selalu lebih dulu dan REC paling belakang."""
    val, out = lambda s: None if s is None else at(s, year), []
    for k, f in p.flow.items():
        loc = at(f.ef_scope2, year)
        if f.price is not None:
            out.append(Buy(("P", k), PURCHASE, k, "beli", at(f.price, year), at(f.tax, year), loc, loc if f.ef_market is None else at(f.ef_market, year),
                           charge=at(f.charge, year), connected=at(f.connected, year), power_max=val(f.power_max), load=val(f.load)))
        for s in p.suppliers:
            if s.flow == k and s.kind != "rec":
                mine = loc if s.ef_scope2 is None else at(s.ef_scope2, year)
                out.append(Buy(("S", s.name), s.name, k, s.kind, at(s.price, year), at(s.tax, year), mine, mine if s.ef_market is None else at(s.ef_market, year), val(s.min), val(s.max),
                               s.open(year), at(s.charge, year), at(s.connected, year), val(s.power_max), val(s.load)))
    return out + [Buy(("S", s.name), s.name, s.flow, "rec", at(s.price, year), 0.0, 0.0, 0.0, val(s.min), val(s.max), s.open(year)) for s in p.suppliers if s.kind == "rec"]


@dataclass
class Asset:
    """Investasi yang masih dicicil."""
    year: int
    cost: float
    subsidy: float
    life: int
    discount: float
    lead: int = 0
    parts: dict = field(default_factory=dict)      # {bagian: biaya}, jumlahnya `cost`

    def annuity(self, year: int, discount: float | None = None) -> tuple:
        if not self.year <= year < self.year + self.life:
            return 0.0, 0.0
        rate = self.discount if discount is None else discount
        c = crf(rate, self.life) * building(rate, self.lead)
        return self.cost * c, self.subsidy * c

    def split(self, year: int) -> dict:
        """Cicilan tahun ini menurut bagian investasinya, dengan bunga selama pembangunan terpisah."""
        if not self.year <= year < self.year + self.life:
            return {}
        c = crf(self.discount, self.life)
        return {k: v * c for k, v in self.parts.items()} | {"bunga": self.cost * c * (building(self.discount, self.lead) - 1.0)}


PARTS = ("alat", "pemasangan", "infrastruktur")
SPLIT = (*PARTS, "bunga", "retrofit", "perpanjangan")      # bagian cicilan investasi di tabel biaya


def build_cost(p: Project, t: Technology, year: int) -> tuple:
    """(alat, pemasangan, infrastruktur) per satuan kapasitas yang dipasang di `year`, sesudah penurunan biaya."""
    k = (1.0 - t.learning) ** max(0, year - p.base_year)
    return at(t.invest, year) * k, at(t.install, year) * k, at(t.infra, year) * k


def fixed_cost(p: Project, s: State, year: int) -> float:
    """Biaya operasi tetap per satuan kapasitas di `year`, dibayar selama asetnya berdiri."""
    t = p.tech[s.tech]
    return at(t.fixed, year) + at(t.fixed_share, year) * sum(build_cost(p, t, s.perf))


def closing(p: Project, tech: str, year: int) -> tuple:
    """(biaya pembongkaran, nilai sisa) per satuan kapasitas yang pensiun di `year`."""
    t = p.tech[tech]
    return at(t.dismantle, year), at(t.salvage, year)


def early_cost(p: Project, s: State, year: int) -> float:
    """Biaya memensiunkan satu satuan kapasitas lebih awal, menurut penghematan tahun ini saja.

    Pembongkaran dan nilai sisa tetap datang saat umurnya habis; pensiun dini hanya memajukannya. Yang ditimbang karena itu
    bunganya setahun, dikurangi biaya operasi tetap yang tidak perlu dibayar lagi. Cicilan yang tersisa tetap harus dibayar.
    """
    out, back = closing(p, s.tech, year)
    return p.tech[s.tech].discount * (out - back) - fixed_cost(p, s, year)


def pay_factor(t: Technology, life: int, rate: float, source: str | None = None) -> float:
    """Cicilan tahunan per satuan investasi, termasuk bunga selama pembangunan untuk pabrik baru."""
    return crf(rate, life) * building(rate, 0 if source else t.lead)


def unit_invest(p: Project, tech: str, year: int, source: str | None = None):
    """(investasi, bagian subsidi, umur cicilan, diskonto) per satuan kapasitas."""
    t = p.tech[tech]
    if source is None:
        return sum(build_cost(p, t, year)), at(t.subsidy, year), t.life, t.discount
    r = next(r for r in t.retrofits if r.source == source)
    return at(r.invest, year), at(r.subsidy, year), r.life or t.life, t.discount


def evaluate(p: Project, year: int, x: dict, stock: dict, assets: list, lost: dict | None = None) -> dict:
    """Menghitung energi, emisi, dan biaya satu tahun dari keputusan `x`.

    `x` memakai kunci ("X", s), ("F", s, campuran, aliran), ("P", aliran) untuk "Beli", ("S", nama) untuk pemasok lain,
    ("G", REC, kunci pembelian) untuk pembelian yang ditutup REC, ("R", teknologi),
    ("M", s asal, teknologi tujuan), ("D", s) untuk pensiun dini, dan ("E", s) untuk perpanjangan umur. Fungsi ini
    dipakai mode optimasi dan accounting. `assets` ditambah dengan investasi tahun ini. `lost`: kapasitas yang umurnya habis.
    """
    made = {k: 0.0 for k in p.flow}                # produksi yang sampai ke pemakai
    used = {k: 0.0 for k in p.flow}
    activity, uses, emissions, by_gas = [], [], [], []
    opex = opex_subsidy = scope1 = fixed = more = 0.0
    wide = p.ghg == CO2E
    for s in sorted(stock):
        a, c, t = x.get(("X", s), 0.0), coef(p, s, year), p.tech[s.tech]
        activity.append(dict(tahun=year, proses=t.process, teknologi=s.tech, dibangun=s.built,
                             kinerja=s.perf, sampai=s.until, kapasitas=stock[s], aktivitas=a))
        fixed += stock[s] * fixed_cost(p, s, year)
        for k, q in c.out.items():
            made[k] += q * a * at(p.flow[k].supply_rate, year)
            uses.append(dict(tahun=year, proses=t.process, teknologi=s.tech, dibangun=s.built,
                             aliran=k, arah="hasil", jumlah=q * a))
        fossil = bio = 0.0
        masses = {g: m * a for g, m in c.gases.items()}
        took = [(k, u, a) for k, u in c.inputs.items()]
        took += [(k, u, x.get(("F", s, m, k), 0.0)) for m, (_, opts) in c.mixes.items() for k, u in opts.items()]
        for k, u, level in took:
            used[k] += u.qty * level
            fossil += u.fossil * level
            bio += u.bio * level
            if wide:
                for g, m in added(u).items():
                    masses[g] = masses.get(g, 0.0) + m * level
            uses.append(dict(tahun=year, proses=t.process, teknologi=s.tech, dibangun=s.built,
                             aliran=k, arah="pakai", jumlah=u.qty * level))
        proc = c.process_co2 * a
        net = net_co2(c.capture, proc + fossil, bio)                              # (1), (2)
        scope1 += net
        emissions.append(dict(tahun=year, proses=t.process, teknologi=s.tech, dibangun=s.built, co2_proses=proc,
                              co2_energi=fossil, co2_biogenik=bio, ditangkap=c.capture * (proc + fossil + bio),
                              bersih=net))
        if wide:
            extra = other_gases(p, masses)
            more += extra
            emissions[-1]["co2e"] = net + extra
            by_gas += [dict(tahun=year, proses=t.process, teknologi=s.tech, dibangun=s.built, gas=g, massa_t=m / 1000.0,
                            co2e=m * GWP[p.gwp][g] * p.per_kg) for g, m in masses.items() if m]
        opex += c.opex * a
        opex_subsidy += c.opex * c.opex_subsidy * a

    balance, bought, got = [], [], {k: 0.0 for k in p.flow}
    offers = buys(p, year)
    by_key, certs, cut = {b.key: b for b in offers}, {}, {}
    for key, v in x.items():
        if key[0] == "G":
            src = by_key[key[2]]
            certs[key[1]] = certs.get(key[1], 0.0) + v
            cut.setdefault(src.flow, [0.0, 0.0])
            cut[src.flow][0] += v
            cut[src.flow][1] += v * src.mkt
    for b in offers:
        if b.kind == "rec":                      # beberapa REC bisa saling ditukar, jadi pengurangannya dibagi menurut jumlah sertifikat
            amount, (many, less) = certs.get(b.name, 0.0), cut.get(b.flow, (0.0, 0.0))
            green = less * amount / many if many else 0.0
        else:
            amount, green = x.get(b.key, 0.0), 0.0
            got[b.flow] += amount
        power = b.power(amount) if b.open else 0.0
        bought.append(dict(tahun=year, pemasok=b.name, aliran=b.flow, jenis=b.kind, jumlah=amount, belanja=amount * b.price, pajak=amount * b.tax, daya=power,
                           biaya_beban=power * b.charge, scope2=amount * b.loc, scope2_pasar=amount * b.mkt - green))
    total = lambda col, *kinds: sum(r[col] for r in bought if not kinds or r["jenis"] in kinds)
    load, rec, tax, scope2, market = total("biaya_beban"), total("belanja", "rec"), total("pajak"), total("scope2"), total("scope2_pasar")
    energy = total("belanja", "beli", "kontrak") + load + rec
    for k, f in p.flow.items():
        buy, need = got[k], at(f.demand, year)
        gap = made[k] + buy - used[k] - need
        balance.append(dict(tahun=year, aliran=k, satuan=f.unit, produksi=made[k], beli=buy, pakai=used[k],
                            permintaan=need, kelebihan=max(gap, 0.0), kekurangan=max(-gap, 0.0)))

    builds, annual_new = [], 0.0
    extended, retired, early = [], [], 0.0
    for key, cap in x.items():
        if key[0] == "E" and cap > 0:
            s, t = key[1], p.tech[key[1].tech]
            cost = at(t.extend_cost, year)
            assets.append(Asset(year, cost * cap, 0.0, t.extend_years, t.discount, parts={"perpanjangan": cost * cap}))
            annual_new += cost * cap * crf(t.discount, t.extend_years)
            extended.append(dict(tahun=year, teknologi=s.tech, dibangun=s.built, sampai=year + t.extend_years, kapasitas=cap, investasi=cost * cap))
        if key[0] not in "RM" or cap <= 0:
            continue
        source = key[1] if key[0] == "M" else None
        tech = key[2] if source else key[1]
        cost, sub, life, disc = unit_invest(p, tech, year, source.tech if source else None)
        t = p.tech[tech]
        parts = {"retrofit": cost * cap} if source else {k: v * cap for k, v in zip(PARTS, build_cost(p, t, year))}
        assets.append(Asset(year, cost * cap, cost * cap * sub, life, disc, 0 if source else t.lead, parts))
        annual_new += cost * cap * (1 - sub) * pay_factor(t, life, disc, source)  # (32), (34)
        builds.append(dict(tahun=year, teknologi=tech, asal=source.tech if source else "baru",
                           dibangun=source.built if source else year, kapasitas=cap, investasi=cost * cap,
                           **{k: parts.get(k, 0.0) for k in PARTS}))
    gone = [(s, v - x.get(("E", s), 0.0), "umur") for s, v in (lost or {}).items()] + [(k[1], v, "dini") for k, v in x.items() if k[0] == "D"]
    for s, cap, how in gone:
        if cap <= 1e-9 * (lost or {}).get(s, 0.0) or cap <= 0:
            continue
        t, (out, back), left = p.tech[s.tech], closing(p, s.tech, year), years_left(p.tech[s.tech], s, year) if how == "dini" else 0
        early += cap * t.discount * (out - back) if how == "dini" else 0.0
        retired.append(dict(tahun=year, teknologi=s.tech, dibangun=s.built, kinerja=s.perf, cara=how, kapasitas=cap, sisa_umur=left,
                            sisa_nilai=cap * sum(build_cost(p, t, s.built)) * min(1.0, left / t.life), pembongkaran=cap * out, nilai_sisa=cap * back))
    taxed = scope1 + ((market if p.basis == "pasar" else scope2) if p.carbon_price_scope2 else 0.0) + (more if p.carbon_gas == CO2E else 0.0)
    carbon = at(p.carbon_price, year) * taxed
    pay = [z.annuity(year) for z in assets]
    social = [z.annuity(year, p.social_discount) for z in assets]
    split = [z.split(year) for z in assets]
    cost = dict(tahun=year, tujuan=annual_new + opex - opex_subsidy + energy + tax + carbon + fixed + early,     # (39)
                cicilan_baru=annual_new, investasi=sum(b["investasi"] for b in builds),
                cicilan_semua=sum(a for a, _ in pay), subsidi_investasi=sum(b for _, b in pay),
                cicilan_sosial=sum(a for a, _ in social), operasi=opex, subsidi_operasi=opex_subsidy,
                energi_bahan=energy, beban_daya=load, rec=rec, pajak_energi=tax, pajak_karbon=carbon, operasi_tetap=fixed,
                pembongkaran=sum(r["pembongkaran"] for r in retired), nilai_sisa=sum(r["nilai_sisa"] for r in retired),
                **{f"cicilan_{k}": sum(z.get(k, 0.0) for z in split) for k in SPLIT})
    cost["investasi"] += sum(r["investasi"] for r in extended)
    cost["biaya_sistem"] = cost["cicilan_semua"] + opex + energy + fixed + cost["pembongkaran"] - cost["nilai_sisa"]       # sebelum pajak dan subsidi
    total = dict(tahun=year, scope1=scope1, scope2=scope2, scope2_pasar=market,
                 **{k: sum(e[k] for e in emissions) for k in ("co2_proses", "co2_energi", "co2_biogenik", "ditangkap")})
    if wide:
        total["scope1_co2e"] = scope1 + more
    return dict(aktivitas=activity, aliran_teknologi=uses, emisi=emissions, neraca=balance,
                pembangunan=builds, biaya=[cost], emisi_total=[total], pensiun=retired, perpanjangan=extended, pembelian=bought,
                emisi_gas=by_gas)
