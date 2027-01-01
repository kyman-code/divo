"""Objek data Divo: aliran, teknologi, batas, dan proyek.

Setiap angka boleh berupa satu nilai tetap atau kamus {tahun: nilai}. Nilai di antara
dua tahun diinterpolasi lurus; di luar rentang dipakai nilai terdekat.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple, Union
from . import units
from .bahasa import T
from .gases import CO2, DEFAULT_GWP, GASES

PURCHASE = "(beli)"   # pasokan dari luar batas model
REST = "sisanya"      # pangsa pengisi sampai 100%
BASES = ("lokasi", "pasar")     # dua cara melaporkan Scope 2 menurut GHG Protocol

Series = Union[float, int, dict]


class DataError(ValueError):
    """Data proyek salah. `problems` memuat semua masalah, bukan hanya yang pertama."""

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("\n".join(self.problems))


def at(series: Series, year: int) -> float | None:
    """Nilai di `year`. None di dalam kamus berarti belum berlaku; hanya dipakai untuk batas."""
    if not isinstance(series, dict):
        return float(series)
    if year in series:
        return None if series[year] is None else float(series[year])
    years = sorted(series)
    if year <= years[0]:
        return float(series[years[0]])
    if year >= years[-1]:
        return float(series[years[-1]])
    hi = next(y for y in years if y > year)
    lo = max(y for y in years if y < year)
    return series[lo] + (series[hi] - series[lo]) * (year - lo) / (hi - lo)


def values(series: Series):
    return [v for v in series.values() if v is not None] if isinstance(series, dict) else [series]


@dataclass
class Flow:
    """Energi, bahan, produk antara, atau produk akhir."""
    name: str
    unit: str = ""
    kind: str = "bahan"               # energi | bahan | antara | produk
    price: Series | None = None       # None = tidak bisa dibeli dari luar
    tax: Series = 0.0                 # pajak energi per satuan
    ef_fossil: Series = 0.0           # CO2 fosil per satuan yang dibakar
    ef_bio: Series = 0.0              # CO2 biogenik per satuan yang dibakar
    ef_scope2: Series = 0.0           # CO2 per satuan yang dibeli (listrik jaringan)
    demand: Series = 0.0              # permintaan akhir
    supply_rate: Series = 1.0         # bagian produksi yang sampai ke pemakai (1 + psi)
    # Rincian pemasok "Beli" (v1.1). Tanpa diisi, pembeliannya sama persis dengan v1.0
    ef_market: Series | None = None   # CO2 per satuan berbasis pasar; None = sama dengan `ef_scope2`
    charge: Series = 0.0              # biaya beban per MW per tahun
    connected: Series = 0.0           # daya tersambung yang tetap dibayar, MW
    power_max: Series | None = None   # daya tersambung paling besar, MW
    load: Series | None = None        # jumlah aliran per MW per tahun; None = tidak memakai daya
    ef_ch4: Series = 0.0              # kg CH4 per satuan yang dibakar (v1.2); hanya dihitung bila cakupan CO2e
    ef_n2o: Series = 0.0              # kg N2O per satuan yang dibakar


@dataclass
class Supplier:
    """Pemasok tambahan suatu aliran, di samping "Beli" yang datanya ada di `Flow`."""
    name: str
    flow: str
    kind: str = "beli"                # beli | kontrak | rec
    price: Series = 0.0
    tax: Series = 0.0
    ef_scope2: Series | None = None   # berbasis lokasi; None = faktor alirannya
    ef_market: Series | None = None   # berbasis pasar; None = sama dengan yang berbasis lokasi
    min: Series | None = None         # volume per tahun
    max: Series | None = None
    start: int | None = None          # tahun pertama dan terakhir bisa dipakai
    end: int | None = None
    charge: Series = 0.0
    connected: Series = 0.0
    power_max: Series | None = None
    load: Series | None = None

    def open(self, year: int) -> bool:
        return (self.start is None or year >= self.start) and (self.end is None or year <= self.end)


@dataclass
class Mix:
    """Kebutuhan yang boleh dipenuhi campuran beberapa aliran, misalnya panas kiln."""
    name: str
    need: Series                      # kebutuhan per satuan aktivitas
    options: dict                     # {aliran: satuan aliran per satuan kebutuhan}


@dataclass
class Retrofit:
    """Mengubah stok teknologi `source` menjadi teknologi yang memuat objek ini."""
    source: str
    invest: Series
    subsidy: Series = 0.0
    life: int | None = None           # umur cicilan; None = umur teknologi tujuan


@dataclass
class Technology:
    name: str
    process: str
    output: str                       # produk utama; pangsa dihitung dari aliran ini
    outputs: dict                     # {aliran: hasil per satuan aktivitas}
    inputs: dict = field(default_factory=dict)      # {aliran: pemakaian per aktivitas}
    feedstock: dict = field(default_factory=dict)   # {aliran: porsi yang tidak dibakar}
    mixes: list = field(default_factory=list)
    process_co2: Series = 0.0         # CO2 bukan pembakaran per aktivitas
    capture: Series = 0.0             # bagian CO2 yang ditangkap
    invest: Series = 0.0              # investasi per satuan kapasitas
    subsidy: Series = 0.0
    opex: Series = 0.0                # biaya operasi di luar energi dan bahan
    opex_subsidy: Series = 0.0
    life: int = 20
    discount: float = 0.10
    rate: Series = 1.0                # aktivitas maksimum per satuan kapasitas
    op_saving: Series = 0.0           # penghematan energi dari perbaikan operasi
    existing: dict = field(default_factory=dict)    # {tahun pasang: kapasitas di tahun awal}
    buildable: bool = True
    retrofits: list = field(default_factory=list)
    retirement: str = "umur"          # umur | rata | weibull
    beta: float = 3.0                 # bentuk kurva Weibull
    # Rincian biaya dan teknologi (v1.1). Semua bawaannya netral: tanpa diisi, persoalannya sama persis dengan v1.0
    install: Series = 0.0             # pemasangan dan infrastruktur, ditambahkan ke `invest`
    infra: Series = 0.0
    fixed: Series = 0.0               # biaya operasi tetap per satuan kapasitas per tahun
    fixed_share: Series = 0.0         # biaya operasi tetap sebagai bagian dari investasi per tahun
    lead: int = 0                     # masa bangun, tahun; menambah bunga selama pembangunan
    learning: float = 0.0             # penurunan investasi per tahun sesudah tahun awal
    dismantle: Series = 0.0           # biaya pembongkaran per satuan kapasitas yang pensiun
    salvage: Series = 0.0             # nilai sisa per satuan kapasitas yang pensiun
    available: Series = 1.0           # bagian tahun saat alat bisa dipakai; mengalikan `rate`
    least: Series = 0.0               # beban minimum, bagian dari kapasitas x `rate`
    aging: float = 0.0                # tambahan pemakaian energi per tahun umur
    start: int | None = None          # tahun pertama boleh dibangun
    replace: str = "alami"            # alami | dini | perpanjang
    extend_cost: Series = 0.0         # biaya perpanjangan umur per satuan kapasitas
    extend_years: int = 10
    # GRK selain CO2 (v1.2), dalam kg. Hanya dihitung bila cakupan proyek CO2e
    ch4: dict = field(default_factory=dict)         # {aliran: kg CH4 per satuan dibakar}, menggantikan angka aliran
    n2o: dict = field(default_factory=dict)
    gases: dict = field(default_factory=dict)       # {gas: kg gas proses per aktivitas}

    def can_build(self, year: int) -> bool:
        return self.buildable and self.open(year)

    def open(self, year: int) -> bool:
        """Teknologinya sudah tersedia di `year`."""
        return self.start is None or year >= self.start


# ---- Batas ----------------------------------------------------------------

@dataclass
class ShareLimit:
    """Pangsa satu atau beberapa teknologi terhadap seluruh pasokan suatu aliran."""
    name: str
    flow: str
    techs: list
    min: Series | None = None
    max: Series | None = None


@dataclass
class MixLimit:
    """Pangsa satu aliran dalam campuran bahan bakar suatu teknologi."""
    name: str
    tech: str
    mix: str
    flow: str
    min: Series | None = None
    max: Series | None = None


@dataclass
class BuildLimit:
    """Kapasitas baru per tahun dari satu atau beberapa teknologi; `growth_*` terhadap tahun sebelumnya."""
    name: str
    techs: list
    min: Series | None = None
    max: Series | None = None
    growth_min: Series | None = None
    growth_max: Series | None = None
    seed: float = 0.0                 # dasar minimum untuk laju pertumbuhan


@dataclass
class StockLimit:
    name: str
    techs: list
    min: Series | None = None
    max: Series | None = None


@dataclass
class SupplyLimit:
    """`max` membatasi pembelian dari luar; `min` mewajibkan pemakaian."""
    name: str
    flow: str
    min: Series | None = None
    max: Series | None = None


@dataclass
class EmissionLimit:
    """Batas CO2 bersih. `processes` None berarti seluruh model."""
    name: str
    max: Series
    processes: list | None = None
    scope2: bool = False
    basis: str = "lokasi"             # Scope 2 yang dihitung: lokasi | pasar
    gas: str = CO2                    # co2 | co2e; co2e hanya berlaku bila cakupan proyek co2e
    flows: list | None = None         # Scope 2 hanya dari pembelian aliran ini: batas satu pabrik di model gabungan


@dataclass
class EmissionBudget:
    """Anggaran karbon: jumlah CO2 bersih dari `first` sampai `last` (0 = tahun dasar dan tahun akhir).

    Hanya optimasi seluruh periode yang memakainya saat memilih teknologi; cara lain cukup melaporkannya."""
    name: str
    max: float
    first: int = 0
    last: int = 0
    processes: list | None = None
    scope2: bool = False
    basis: str = "lokasi"
    gas: str = CO2
    flows: list | None = None

    def years(self, p) -> range:
        return range(max(self.first or p.base_year, p.base_year), min(self.last or p.end_year, p.end_year) + 1)


@dataclass
class RetrofitLimit:
    name: str
    source: str
    target: str
    max: Series


@dataclass
class Project:
    name: str
    base_year: int
    end_year: int
    flows: list
    techs: list
    limits: list = field(default_factory=list)
    carbon_price: Series = 0.0
    carbon_price_scope2: bool = False
    social_discount: float = 0.05
    currency: str = ""
    emission_unit: str = ""
    note: str = ""
    suppliers: list = field(default_factory=list)
    basis: str = "lokasi"             # Scope 2 yang dikenai harga karbon: lokasi | pasar
    ghg: str = CO2                    # co2 | co2e: apakah gas selain CO2 dihitung (v1.2)
    gwp: str = DEFAULT_GWP            # edisi IPCC untuk CO2e
    carbon_gas: str = CO2             # yang dikenai harga karbon: co2 | co2e
    plant_prices: dict = field(default_factory=dict)   # harga karbon teknologi atau aliran yang berbeda antarpabrik, di model gabungan

    def __post_init__(self):
        self.index()

    def index(self):
        self.flow = {f.name: f for f in self.flows}
        self.tech = {t.name: t for t in self.techs}
        self.supplier = {s.name: s for s in self.suppliers}
        mass = self.emission_unit.replace("CO2", "").strip() or "t"
        self.per_kg = float(units.factor("kg", [units.Slot(mass, 1)]))        # satuan emisi per kg gas

    def sellers(self, flow: str) -> list:
        """Nama semua pemasok utama satu aliran: teknologinya, "Beli", lalu pemasok tambahan. REC tidak memasok aliran."""
        return [t.name for t in self.techs if t.output == flow] + ([PURCHASE] if self.flow[flow].price is not None else []) + \
            [s.name for s in self.suppliers if s.flow == flow and s.kind != "rec"]

    @property
    def years(self):
        return range(self.base_year, self.end_year + 1)


class State(NamedTuple):
    """Kelompok kapasitas: teknologi, tahun pabrik dibangun, tahun kinerjanya.

    Dua tahun itu hanya berbeda setelah retrofit: umur mengikuti pabrik asal,
    sedangkan efisiensi mengikuti tahun retrofit. `until` hanya terisi setelah umurnya diperpanjang:
    tahun pensiunnya yang baru.
    """
    tech: str
    built: int
    perf: int
    until: int = 0


def validate(p: Project) -> None:
    """Menolak data yang salah dengan menyebut letaknya."""
    bad = []
    p.index()
    if p.end_year < p.base_year:
        bad.append(T("Proyek: tahun akhir {0} mendahului tahun awal {1}.", p.end_year, p.base_year))
    for kind, items, idx in ((T("Aliran"), p.flows, p.flow), (T("Teknologi"), p.techs, p.tech)):
        if len(items) != len(idx):
            bad.append(T("{0}: ada nama yang dipakai dua kali.", kind))

    def known(where, name):
        if name not in p.flow:
            bad.append(T("{0}: aliran '{1}' belum ada.", where, name))

    def within(where, series, lo=0.0, hi=float("inf")):
        if series is None:
            return
        for v in values(series):
            if not (lo <= v <= hi):
                span = T("{0} sampai {1}", format(lo, "g"), format(hi, "g")) if hi < float("inf") else T("minimal {0}", format(lo, "g"))
                bad.append(T("{0}: nilai {1} harus {2}.", where, format(v, "g"), span))
                break

    for f in p.flows:
        w = T("Aliran '{0}'", f.name)
        for label, s in (("harga", f.price), ("pajak", f.tax), (T("faktor emisi fosil"), f.ef_fossil),
                         (T("faktor emisi biogenik"), f.ef_bio), (T("faktor emisi listrik"), f.ef_scope2),
                         ("permintaan", f.demand)):
            within(T("{0}, {1}", w, T(label)), s)
        within(T("{0}, tingkat pasokan", w), f.supply_rate, 1e-9)
        supplied = f.price is not None or any(f.name in t.outputs for t in p.techs) or any(s.flow == f.name and s.kind != "rec" for s in p.suppliers)
        if not supplied:
            bad.append(T("{0}: tidak punya pemasok. Isi harga beli atau tambahkan teknologi yang menghasilkannya.", w))

        _validate_power(w, f, within, bad)

    names = [s.name for s in p.suppliers]
    for n in sorted({n for n in names if names.count(n) > 1 or n in p.tech or n == PURCHASE}):
        bad.append(T("Pemasok '{0}': namanya sudah dipakai pemasok atau teknologi lain.", n))
    for s in p.suppliers:
        w = T("Pemasok '{0}'", s.name)
        known(w, s.flow)
        if s.kind not in ("beli", "kontrak", "rec"):
            bad.append(T("{0}: jenis '{1}' tidak dikenal.", w, s.kind))
        for label, x in (("harga", s.price), ("pajak", s.tax), (T("faktor emisi Scope 2"), s.ef_scope2), (T("faktor emisi Scope 2 pasar"), s.ef_market),
                         (T("minimum"), s.min), (T("maksimum"), s.max)):
            within(T("{0}, {1}", w, T(label)), x)
        if s.start is not None and s.end is not None and s.start > s.end:
            bad.append(T("{0}: tahun selesai {1} mendahului tahun mulai {2}.", w, s.end, s.start))
        if s.min is not None and s.max is not None and (y := next((y for y in p.years if s.open(y) and at(s.min, y) is not None and at(s.max, y) is not None
                                                                   and at(s.min, y) > at(s.max, y) * (1 + 1e-9)), None)) is not None:
            bad.append(T("{0}: volume minimum di atas volume maksimum di {1}.", w, y))
        _validate_power(w, s, within, bad)

    for t in p.techs:
        w = T("Teknologi '{0}'", t.name)
        if t.output not in t.outputs:
            bad.append(T("{0}: produk utama '{1}' tidak ada di daftar hasil.", w, t.output))
        for k, s in t.outputs.items():
            known(w, k)
            within(T("{0}, hasil {1}", w, k), s, 1e-12 if k == t.output else 0.0)
        for k, s in t.inputs.items():
            known(w, k)
            within(T("{0}, pemakaian {1}", w, k), s)
        for k, s in t.feedstock.items():
            known(w, k)
            within(T("{0}, porsi bahan baku {1}", w, k), s, 0, 1)
        for m in t.mixes:
            within(T("{0}, campuran {1}", w, m.name), m.need)
            if not m.options:
                bad.append(T("{0}, campuran {1}: belum ada pilihan aliran.", w, m.name))
            for k, s in m.options.items():
                known(T("{0}, campuran {1}", w, m.name), k)
                within(T("{0}, campuran {1}, {2}", w, m.name, k), s, 1e-12)
        for label, s, hi in ((T("tingkat penangkapan"), t.capture, 1), ("subsidi", t.subsidy, 1),
                             (T("subsidi operasi"), t.opex_subsidy, 1), (T("penghematan operasi"), t.op_saving, 1),
                             ("CO2 proses", t.process_co2, float("inf")), ("investasi", t.invest, float("inf")),
                             (T("biaya operasi"), t.opex, float("inf")), (T("kapasitas awal"), dict(t.existing) or 0, float("inf")),
                             ("investasi pemasangan", t.install, float("inf")), ("investasi infrastruktur", t.infra, float("inf")),
                             ("biaya operasi tetap", t.fixed, float("inf")), ("biaya operasi tetap dari investasi", t.fixed_share, float("inf")),
                             ("biaya pembongkaran", t.dismantle, float("inf")), ("nilai sisa", t.salvage, float("inf")),
                             ("beban minimum", t.least, 1), ("penurunan investasi", t.learning, 1), ("penurunan kinerja", t.aging, 1),
                             ("biaya perpanjangan", t.extend_cost, float("inf"))):
            within(T("{0}, {1}", w, T(label)), s, 0, hi)
        within(T("{0}, {1}", w, T("faktor ketersediaan")), t.available, 1e-9, 1)
        if (y := next((y for y in p.years if at(t.least, y) > at(t.available, y) * (1 + 1e-9)), None)) is not None:
            bad.append(T("{0}: beban minimum {1}% di atas faktor ketersediaan {2}% di {3}, jadi tidak mungkin dipenuhi.", w, format(100 * at(t.least, y), ".4g"),
                         format(100 * at(t.available, y), ".4g"), y))
        if not (isinstance(t.lead, int) and t.lead >= 0):
            bad.append(T("{0}: masa bangun harus bilangan bulat, minimal 0 tahun.", w))
        if t.replace not in ("alami", "dini", "perpanjang"):
            bad.append(T("{0}: cara pergantian '{1}' tidak dikenal.", w, t.replace))
        if t.replace == "perpanjang":
            if t.retirement != "umur":
                bad.append(T("{0}: umur hanya bisa diperpanjang bila cara pensiunnya 'umur', karena pada cara lain kapasitasnya berkurang sedikit demi sedikit.", w))
            if not (isinstance(t.extend_years, int) and t.extend_years >= 1):
                bad.append(T("{0}: lama perpanjangan harus bilangan bulat minimal 1 tahun.", w))
        within(T("{0}, tingkat operasi", w), t.rate, 1e-9)
        if not (isinstance(t.life, int) and t.life >= 1):
            bad.append(T("{0}: umur harus bilangan bulat minimal 1 tahun.", w))
        if t.discount < 0:
            bad.append(T("{0}: tingkat diskonto tidak boleh negatif.", w))
        if t.retirement not in ("umur", "rata", "weibull"):
            bad.append(T("{0}: cara pensiun '{1}' tidak dikenal.", w, t.retirement))
        for y in t.existing:
            if y > p.base_year:
                bad.append(T("{0}: kapasitas awal bertahun pasang {1}, sesudah tahun awal {2}.", w, y, p.base_year))
        for r in t.retrofits:
            if r.source not in p.tech or r.source == t.name:
                bad.append(T("{0}: teknologi asal retrofit '{1}' tidak sah.", w, r.source))
            within(T("{0}, biaya retrofit dari {1}", w, r.source), r.invest)
            within(T("{0}, subsidi retrofit dari {1}", w, r.source), r.subsidy, 0, 1)

    names = [x.name for x in p.limits]
    for n in sorted({n for n in names if names.count(n) > 1}):
        bad.append(T("Batas '{0}': nama dipakai dua kali.", n))
    for x in p.limits:
        w = T("Batas '{0}'", x.name)
        for attr in ("tech", "source", "target"):
            if hasattr(x, attr) and getattr(x, attr) not in p.tech:
                bad.append(T("{0}: teknologi '{1}' belum ada.", w, getattr(x, attr)))
        for n in getattr(x, "techs", []):
            if n != PURCHASE and n not in p.tech and not (isinstance(x, ShareLimit) and n in p.supplier):
                bad.append(T("{0}: teknologi '{1}' belum ada.", w, n))
        if hasattr(x, "flow"):
            known(w, x.flow)
        top = 1 if isinstance(x, (ShareLimit, MixLimit)) else float("inf")
        within(T("{0}, minimum", w), getattr(x, "min", None), 0, top)
        if not isinstance(x, (EmissionLimit, EmissionBudget)):          # batas emisi boleh negatif
            within(T("{0}, maksimum", w), x.max, 0, top)
        if isinstance(x, MixLimit) and x.tech in p.tech:
            m = next((m for m in p.tech[x.tech].mixes if m.name == x.mix), None)
            if m is None or x.flow not in m.options:
                bad.append(T("{0}: campuran '{1}' dengan '{2}' tidak ada di '{3}'.", w, x.mix, x.flow, x.tech))
        if isinstance(x, RetrofitLimit) and x.target in p.tech and \
                all(r.source != x.source for r in p.tech[x.target].retrofits):
            bad.append(T("{0}: retrofit dari '{1}' ke '{2}' tidak tersedia.", w, x.source, x.target))
        if isinstance(x, (EmissionLimit, EmissionBudget)) and x.processes is not None:
            for n in x.processes:
                if n not in {t.process for t in p.techs}:
                    bad.append(T("{0}: proses '{1}' belum ada.", w, n))
            if x.scope2 and x.flows is None:
                bad.append(T("{0}: Scope 2 hanya bisa dibatasi untuk seluruh model.", w))
        if isinstance(x, (EmissionLimit, EmissionBudget)) and x.basis not in BASES:
            bad.append(T("{0}: basis Scope 2 '{1}' tidak dikenal.", w, x.basis))
        if isinstance(x, EmissionBudget) and not x.years(p):
            bad.append(T("{0}: tidak ada tahun yang dicakup; periksa tahun awal dan akhirnya.", w))
    if p.basis not in BASES:
        bad.append(T("Proyek: basis Scope 2 '{0}' tidak dikenal.", p.basis))
    if bad:
        raise DataError(bad)


def _validate_power(where, x, within, bad):
    """Biaya beban dan daya tersambung sebuah pemasok, atau pemasok "Beli" yang datanya ada di alirannya."""
    for label, s in ((T("faktor emisi Scope 2 pasar"), getattr(x, "ef_market", None)), (T("biaya beban"), x.charge), (T("daya tersambung"), x.connected), (T("batas daya"), x.power_max)):
        within(T("{0}, {1}", where, label), s)
    within(T("{0}, {1}", where, T("faktor beban")), x.load, 1e-12)
    if x.load is None and (any(values(x.charge)) or any(values(x.connected)) or x.power_max is not None):
        bad.append(T("{0}: biaya beban dan batas daya hanya berlaku untuk aliran bersatuan energi.", where))
