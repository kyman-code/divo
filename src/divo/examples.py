"""Proyek contoh yang dibawa Divo. SEMUA biaya, stok, dan permintaan adalah ilustrasi, bukan data resmi.

Semen ada di `example_book`, pasokan dan permintaan di `example_supply`. Baja ditulis dengan mesin dan susunan data yang sama, untuk menunjukkan bahwa tidak ada
nama industri yang dikunci di dalam kode.
"""
import json
import re
from functools import lru_cache

from .bahasa import FILE, T, revive, say, source
from .book import ACCOUNT, BASE, Book, Currency, FlowInfo, LimitInfo, TechInfo
from .example_book import DEMO, IPCC, cement_book
from .example_pfd import cement_pfd
from .example_industry import ammonia_book, beverage_book, paper_book, textile_book
from .example_supply import supply_book
from .model import PURCHASE, REST
from .pfd import acuan
from .schema import ASSUMPTION, FLOW, LIMIT, PROJECT, TECH, Addr

STEEL, IRON, SPONGE, BFG = "Baja", "Besi cair", "Besi spons", "Gas tanur"
COAL, GAS, H2, GRID, ORE, SCRAP = "Batu bara kokas", "Gas alam", "Hidrogen", "Listrik", "Bijih besi", "Skrap"
BF, BFC, DRI = "Tanur tinggi", "Tanur tinggi dengan CCS", "Tanur reduksi langsung"
BOF, EAFS, EAFD, POWER = "Konverter oksigen", "Busur listrik skrap", "Busur listrik besi spons", "Pembangkit gas tanur"


def steel_book() -> Book:
    b = Book("Contoh baja kecil", "Pabrik contoh", "Satu pabrik baja terpadu: pembuatan besi, pembuatan baja, dan pembangkit gas tanur",
             2020, 2025, 2026, 2050, note="ILUSTRASI: biaya, stok, dan permintaan bukan data resmi.")
    b.currencies.append(Currency("IDR", 0.0000625, "Ilustrasi: 16.000 IDR per USD"))
    b.flows = [FlowInfo(STEEL, "produk", "kt"), FlowInfo(IRON, "antara", "kt"), FlowInfo(SPONGE, "antara", "kt"), FlowInfo(BFG, "antara", "TJ"),
               FlowInfo(COAL, "energi", "TJ", "Batu bara kokas"), FlowInfo(GAS, "energi", "TJ", "Gas alam"), FlowInfo(H2, "energi", "TJ"),
               FlowInfo(GRID, "energi", "GWh"), FlowInfo(ORE, "bahan", "kt"), FlowInfo(SCRAP, "bahan", "kt")]
    b.techs = [TechInfo(BF, "Pembuatan besi", IRON), TechInfo(BFC, "Pembuatan besi", IRON), TechInfo(DRI, "Pembuatan besi", SPONGE),
               TechInfo(BOF, "Pembuatan baja", STEEL), TechInfo(EAFS, "Pembuatan baja", STEEL), TechInfo(EAFD, "Pembuatan baja", STEEL),
               TechInfo(POWER, "Utilitas", GRID)]
    b.limits = [LimitInfo("Pasokan skrap", "pasokan", flow=SCRAP), LimitInfo("Pangsa hidrogen", "pangsa campuran", [DRI], H2, "pereduksi"),
                LimitInfo("Pembangunan tanur reduksi", "pembangunan", [DRI]), LimitInfo("Pembangunan pembangkit gas tanur", "pembangunan", [POWER]),
                LimitInfo("Kapasitas CCS maksimum", "stok", [BFC])]

    def put(addr, value, unit="", source=DEMO, scenario=BASE, way=None):
        b.set(addr, value, unit, source, "", scenario, way)

    put((ASSUMPTION, "Harga karbon Indonesia", "nilai"), {2025: 0, 2030: 10, 2050: 110}, "USD/t CO2")
    put((FLOW, STEEL, "permintaan"), {2020: 850, 2025: 1000, 2050: 1800}, "kt")
    for k, v, u in ((COAL, 7.0, "USD/GJ"), (GAS, {2025: 7.5, 2050: 8.5}, "USD/GJ"), (H2, {2025: 34, 2035: 20, 2050: 11}, "USD/GJ"),
                    (GRID, {2025: 75, 2050: 85}, "USD/MWh"), (ORE, 110.0, "USD/t"), (SCRAP, 280.0, "USD/t")):
        put((FLOW, k, "harga"), v, u)
    put((FLOW, H2, "faktor emisi fosil"), 0, "t CO2/GJ", "Anggapan: hidrogen hijau")
    put((FLOW, GRID, "faktor emisi Scope 2"), {2025: 0.80, 2050: 0.30}, "t CO2/MWh")

    # Seluruh karbon batu bara dihitung di tanur tinggi, jadi gas tanurnya tidak membawa CO2 lagi.
    for n, heat, power in ((BF, 18.0, 0.10), (BFC, 18.6, 0.32)):
        put((TECH, n, "pemakaian", COAL), heat, "GJ/t besi cair")
        put((TECH, n, "pemakaian", GRID), power, "MWh/t besi cair")
        put((TECH, n, "pemakaian", ORE), 1.6, "t/t besi cair")
        put((TECH, n, "hasil", BFG), 3.0, "GJ/t besi cair", "Ilustrasi: sisa setelah dipakai di tanur")
        put((TECH, n, "CO2 proses"), 0.11, "t CO2/t besi cair", IPCC + ", batu kapur 0,25 t/t")
    put((TECH, BFC, "tingkat penangkapan"), 65, "%")
    put((TECH, DRI, "kebutuhan campuran", "pereduksi"), {2025: 10.5, 2050: 9.8}, "GJ/t besi spons")
    put((TECH, DRI, "pilihan campuran", "pereduksi", GAS), 100, "%")
    put((TECH, DRI, "pilihan campuran", "pereduksi", H2), 87, "%", "Anggapan: kebutuhan hidrogen 13% lebih sedikit")
    put((TECH, DRI, "pemakaian", GRID), 0.12, "MWh/t besi spons")
    put((TECH, DRI, "pemakaian", ORE), 1.45, "t/t besi spons")
    put((TECH, BOF, "pemakaian", IRON), 0.94, "t/t baja")
    put((TECH, BOF, "pemakaian", SCRAP), 0.15, "t/t baja")
    put((TECH, BOF, "pemakaian", GRID), 0.10, "MWh/t baja")
    put((TECH, EAFS, "pemakaian", SCRAP), 1.08, "t/t baja")
    put((TECH, EAFS, "pemakaian", GRID), {2025: 0.50, 2050: 0.44}, "MWh/t baja")
    put((TECH, EAFD, "pemakaian", SPONGE), 1.05, "t/t baja")
    put((TECH, EAFD, "pemakaian", SCRAP), 0.12, "t/t baja")
    put((TECH, EAFD, "pemakaian", GRID), {2025: 0.62, 2050: 0.55}, "MWh/t baja")
    for n in (EAFS, EAFD):
        put((TECH, n, "CO2 proses"), 0.08, "t CO2/t baja", IPCC + " Vol 3 bab 4")
    put((TECH, POWER, "pemakaian", BFG), 10.5, "GJ/MWh")
    for n, life, opex, invest, unit in ((BF, 40, 28, 380, "USD/t"), (BFC, 40, 62, 690, "USD/t"), (DRI, 30, 18, 330, "USD/t"), (BOF, 40, 22, 140, "USD/t"),
                                        (EAFS, 30, 34, 190, "USD/t"), (EAFD, 30, 36, 200, "USD/t"), (POWER, 25, 9, 320, "USD/MWh")):
        put((TECH, n, "umur"), life, "tahun")
        put((TECH, n, "biaya operasi"), opex, unit)
        put((TECH, n, "investasi"), invest, unit)
        put((TECH, n, "tingkat diskonto"), 10, "%")
    put((TECH, BFC, "biaya retrofit", BF), 300, "USD/t")
    for n, stock in ((BF, {1994: 380, 2012: 420}), (BOF, {1994: 400, 2012: 450}), (EAFS, {2008: 200}), (POWER, {2012: 180})):
        for y, c in stock.items():
            put((TECH, n, "kapasitas awal", y), c, "GWh" if n == POWER else "kt")
    put((LIMIT, "Pasokan skrap", "maksimum"), {2025: 360, 2050: 700}, "kt")
    put((LIMIT, "Pangsa hidrogen", "maksimum"), {2025: 0, 2035: 5, 2050: 20}, "%")
    put((LIMIT, "Pembangunan tanur reduksi", "maksimum"), 300, "kt")
    put((LIMIT, "Pembangunan pembangkit gas tanur", "maksimum"), 60, "GWh")
    put((LIMIT, "Kapasitas CCS maksimum", "maksimum"), {2025: 0, 2032: 0, 2040: 800}, "kt")

    # Keputusan untuk mode accounting: keadaan 2025
    put((FLOW, IRON, "pangsa", BF), REST, source="")
    put((FLOW, SPONGE, "pangsa", DRI), REST, source="")
    put((FLOW, STEEL, "pangsa", BOF), REST, source="")
    put((FLOW, STEEL, "pangsa", EAFS), 18, "%")
    put((FLOW, GRID, "pangsa", PURCHASE), REST, source="")
    put((TECH, DRI, "pangsa campuran", "pereduksi", GAS), REST, source="")
    put((TECH, DRI, "pangsa campuran", "pereduksi", H2), 0, "%")

    b.add_scenario("Acuan", note="Tanpa harga karbon")
    b.add_scenario("Harga karbon saja", "Acuan", note="Harga karbon diambil dari asumsi")
    b.set((PROJECT, "", "harga karbon"), "[Harga karbon Indonesia]", "USD/t CO2", DEMO, scenario="Harga karbon saja")
    b.add_scenario("Hidrogen dan skrap", "Acuan", note="Hidrogen boleh sampai 100% dan pasokan skrap lebih banyak")
    put((LIMIT, "Pangsa hidrogen", "maksimum"), {2025: 0, 2035: 30, 2050: 100}, "%", scenario="Hidrogen dan skrap")
    put((LIMIT, "Pasokan skrap", "maksimum"), {2025: 360, 2050: 1200}, "kt", scenario="Hidrogen dan skrap")
    b.add_scenario("Baja rendah karbon", "Acuan", ["Harga karbon saja", "Hidrogen dan skrap"], note="Gabungan dua skenario di atas")
    b.add_scenario("Rencana analis", "Baja rendah karbon", mode=ACCOUNT, note="Pangsa ditentukan analis, bukan solver")

    def plan(addr, value, unit="%"):
        put(addr, value, unit, scenario="Rencana analis")

    plan((FLOW, STEEL, "pangsa", EAFS), {2025: 18, 2050: 40})
    plan((FLOW, STEEL, "pangsa", EAFD), {2028: 0, 2050: 40})
    plan((TECH, DRI, "pangsa campuran", "pereduksi", H2), {2030: 0, 2050: 80})
    return b


@lru_cache(None)
def names() -> dict:
    """Nama dan catatan di proyek contoh dan daftar bahan bakar. Terpisah dari teks layar, supaya nama buatan pengguna yang kebetulan sama tidak ikut diterjemahkan."""
    return json.loads(FILE.with_name("contoh-en.json").read_text("utf-8"))


def _english(text: str) -> str:
    if text in names():
        return names()[text]
    head, dot, rest = text.partition(".")
    if dot and dot + rest in names():                    # catatan bahan bakar: nama IPCC-nya sudah berbahasa Inggris
        return head + names()[dot + rest]
    return say(source(text) if source(text) is not text else revive(text), "en")


def english_fuel(f):
    """Satu bahan bakar bawaan dalam bahasa Inggris."""
    f.name, f.source, f.note, f.ghg_source = _english(f.name), _english(f.source), _english(f.note), _english(f.ghg_source)
    return f


def english_fuels(b: Book) -> None:
    """Daftar bahan bakar dan mata uang bawaan dengan nama Inggris, untuk proyek yang dibuat dalam bahasa Inggris."""
    for f in b.fuels:
        english_fuel(f)
    for c in b.currencies:
        c.source = _english(c.source)


def _pfd_english(b: Book) -> None:
    """Nama di gambar pabrik, beserta acuannya ke model."""
    for s in b.pfd:
        s["nama"] = _english(s["nama"])
        for x in (*s["alat"], *s["garis"]):
            x["nama"] = _english(x["nama"])
    for x in acuan(b):
        for k in ("nama", "aliran"):
            if x.get(k):
                x[k] = _english(x[k])


def in_english(b: Book) -> Book:
    """Contoh yang sama dengan nama dan catatan Inggris. Angka, satuan, dan susunannya tidak berubah."""
    e, flows = _english, [f.name for f in b.flows]
    word = {n.lower(): e(n).lower() for n in flows}

    def unit(u):
        tail = next((w for w in word if u.endswith(" " + w)), "")
        return u[:len(u) - len(tail)] + word[tail] if tail else u
    for x in ("name", "region", "boundary", "note"):
        setattr(b, x, e(getattr(b, x)))
    english_fuels(b)
    for f in b.flows:
        f.name, f.fuel, f.note = e(f.name), e(f.fuel), e(f.note)
    for t in b.techs:
        t.name, t.process, t.output, t.note = e(t.name), e(t.process), e(t.output), e(t.note)
    for x in b.limits:
        x.name, x.flow, x.mix, x.note = e(x.name), e(x.flow), e(x.mix), e(x.note)
        x.techs, x.processes = [e(t) for t in x.techs], [e(p) for p in x.processes]
    for x in b.suppliers:
        x.name, x.flow, x.note = e(x.name), e(x.flow), e(x.note)
    own = lambda n: n if n in (PURCHASE, BASE) else e(n)
    for s in b.scenarios:
        s.name, s.parent, s.sources, s.note = e(s.name), own(s.parent), [e(n) for n in s.sources], e(s.note)
    cells = {}
    for s, got in b.cells.items():
        to = cells.setdefault(own(s), {})
        for a, v in got.items():
            v.unit, v.source, v.note = unit(v.unit), e(v.source), e(v.note)
            if v.way == "rumus":
                v.text = re.sub(r"\[([^\]]+)\]", lambda m: f"[{e(m[1])}]", v.text)
            to[Addr(a.kind, e(a.name), a.var, own(a.item), own(a.sub))] = v
    b.cells = cells
    _pfd_english(b)
    return b


def example(key: str, lang: str = "id") -> Book:
    b = EXAMPLES[key][2]()
    return in_english(b) if lang == "en" else b


EXAMPLES = {
    "semen": (T("Semen kecil"), T("Tiga kiln, dua cara penggilingan, pembangkit panas buang, dan enam skenario. Angkanya ilustrasi."), lambda: cement_pfd(cement_book())),
    "baja": (T("Baja kecil"), T("Tanur tinggi, tanur reduksi langsung, busur listrik, dan lima skenario. Angkanya ilustrasi."), steel_book),
    "pasokan": (T("Pasokan dan permintaan"), T("Pabrik makanan yang memilih listrik (PLN, PLTS atap, PPA, REC, kogenerasi), sumber uap, dan teknologi prosesnya sekaligus. Angkanya ilustrasi."), supply_book),
    "kertas": (T("Pulp dan kertas"), T("Pabrik kertas terpadu dengan digester, mesin kertas, dan ketel batu bara, gas, biomassa, atau pompa panas. Angkanya ilustrasi."), paper_book),
    "amonia": (T("Amonia dan pupuk"), T("Amonia dari gas, CCS, atau hidrogen hijau, dan asam nitrat dengan atau tanpa katalis N2O. Emisinya CO2e. Angkanya ilustrasi."), ammonia_book),
    "tekstil": (T("Tekstil"), T("Pemintalan, pencelupan, dan ketel uap batu bara, gas, biomassa, atau pompa panas. Angkanya ilustrasi."), textile_book),
    "minuman": (T("Makanan dan minuman"), T("Pabrik minuman dengan uap dari gas, biomassa, atau pompa panas, dan kogenerasi gas. Angkanya ilustrasi."), beverage_book),
}
