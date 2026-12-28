"""Contoh semen v0.1 yang ditulis sebagai proyek v0.2, dengan skenario bertingkat dan gabungan.

SEMUA biaya, stok, dan permintaan adalah ilustrasi, bukan data resmi.
"""
from .book import ACCOUNT, BASE, Book, Currency, FlowInfo, LimitInfo, TechInfo
from .example import ADD, BIO, CCS, CEMENT, CLINKER, COAL, GRID, HEAT, HIGH, LOW, NEW, OLD, STONE, WHR
from .model import PURCHASE, REST
from .schema import ASSUMPTION, FLOW, LIMIT, PROJECT, TECH

DEMO = "Ilustrasi"
IPCC = "IPCC 2006"


def cement_book() -> Book:
    b = Book("Contoh semen kecil", "Pabrik contoh", "Satu pabrik semen: kiln, penggilingan, dan pembangkit panas buang",
             2020, 2025, 2026, 2050, note="ILUSTRASI: biaya, stok, dan permintaan bukan data resmi.")
    b.currencies.append(Currency("IDR", 0.0000625, "Ilustrasi: 16.000 IDR per USD"))
    b.flows = [FlowInfo(CEMENT, "produk", "kt"), FlowInfo(CLINKER, "antara", "kt"),
               FlowInfo(COAL, "energi", "TJ", "Batu bara bituminus"), FlowInfo(BIO, "energi", "TJ", "Kayu dan limbah kayu"),
               FlowInfo(GRID, "energi", "GWh"), FlowInfo(STONE, "bahan", "kt"), FlowInfo(ADD, "bahan", "kt"),
               FlowInfo(HEAT, "antara", "TJ")]
    b.techs = [TechInfo(OLD, "Kiln", CLINKER), TechInfo(NEW, "Kiln", CLINKER), TechInfo(CCS, "Kiln", CLINKER),
               TechInfo(HIGH, "Penggilingan", CEMENT), TechInfo(LOW, "Penggilingan", CEMENT), TechInfo(WHR, "Utilitas", GRID)]
    b.limits = [LimitInfo("Pangsa semen klinker rendah", "pangsa teknologi", [LOW], CEMENT),
                LimitInfo("Pembangunan kiln efisien", "pembangunan", [NEW]),
                LimitInfo("Pembangunan pembangkit panas buang", "pembangunan", [WHR]),
                *(LimitInfo(f"Biomassa di {k}", "pangsa campuran", [k], BIO, "panas") for k in (OLD, NEW, CCS)),
                LimitInfo("Batas CO2 pabrik", "emisi"), LimitInfo("Kapasitas CCS maksimum", "stok", [CCS])]

    def put(addr, value, unit="", source=DEMO, scenario=BASE, note="", way=None):
        b.set(addr, value, unit, source, note, scenario, way)

    put((ASSUMPTION, "Harga karbon Indonesia", "nilai"), {2025: 0, 2030: 10, 2050: 110}, "USD/t CO2")
    put((FLOW, CEMENT, "permintaan"), {2020: 900, 2025: 1000, 2050: 1600}, "kt")
    for k, v, u in ((COAL, {2025: 4.0, 2050: 4.5}, "USD/GJ"), (BIO, {2025: 5.5, 2050: 6.0}, "USD/GJ"),
                    (GRID, {2025: 75, 2050: 85}, "USD/MWh"), (STONE, 5.0, "USD/t"), (ADD, 18.0, "USD/t")):
        put((FLOW, k, "harga"), v, u)
    put((FLOW, GRID, "faktor emisi Scope 2"), {2025: 0.80, 2050: 0.30}, "t CO2/MWh")
    for n, heat, power, opex in ((OLD, 3.9, 0.075, 6.0), (NEW, {2025: 3.2, 2050: 3.0}, 0.060, 5.0), (CCS, {2025: 4.2, 2050: 3.9}, 0.190, 17.0)):
        put((TECH, n, "hasil", HEAT), 0.45, "GJ/t klinker")
        put((TECH, n, "pemakaian", STONE), 1.55, "t/t klinker")
        put((TECH, n, "pemakaian", GRID), power, "MWh/t klinker")
        put((TECH, n, "kebutuhan campuran", "panas"), heat, "GJ/t klinker")
        for k in (COAL, BIO):
            put((TECH, n, "pilihan campuran", "panas", k), 100, "%", "Anggapan: efisiensi sama")
        put((TECH, n, "CO2 proses"), 0.52, "t CO2/t klinker", IPCC + " Vol 3 bab 2")
        put((TECH, n, "biaya operasi"), opex, "USD/t")
        put((TECH, n, "umur"), 30, "tahun")
    for y, c in {2000: 300, 2008: 350, 2015: 250}.items():
        put((TECH, OLD, "kapasitas awal", y), c, "kt")
    put((TECH, OLD, "boleh dibangun"), "tidak", source="")
    put((TECH, NEW, "investasi"), 160, "USD/t")
    put((TECH, CCS, "investasi"), 330, "USD/t")
    put((TECH, CCS, "tingkat penangkapan"), 90, "%")
    put((TECH, CCS, "biaya retrofit", OLD), 210, "USD/t")
    put((TECH, CCS, "biaya retrofit", NEW), 185, "USD/t")
    for n, clinker, add, power, opex, invest in ((HIGH, 0.80, 0.20, 0.040, 2.0, 30.0), (LOW, 0.62, 0.38, 0.046, 3.0, 45.0)):
        put((TECH, n, "pemakaian", CLINKER), clinker, "t/t semen")
        put((TECH, n, "pemakaian", ADD), add, "t/t semen")
        put((TECH, n, "pemakaian", GRID), power, "MWh/t semen")
        put((TECH, n, "biaya operasi"), opex, "USD/t")
        put((TECH, n, "investasi"), invest, "USD/t")
        put((TECH, n, "umur"), 25, "tahun")
    for y in (2005, 2015):
        put((TECH, HIGH, "kapasitas awal", y), 600, "kt")
    put((TECH, WHR, "pemakaian", HEAT), 12, "GJ/MWh")
    put((TECH, WHR, "biaya operasi"), 8, "USD/MWh")
    put((TECH, WHR, "investasi"), 350, "USD/MWh")
    put((TECH, WHR, "umur"), 20, "tahun")
    for n in (OLD, NEW, CCS, HIGH, LOW, WHR):
        put((TECH, n, "tingkat diskonto"), 10, "%")
    put((LIMIT, "Pangsa semen klinker rendah", "maksimum"), {2025: 10, 2050: 60}, "%")
    put((LIMIT, "Pembangunan kiln efisien", "maksimum"), 400, "kt")
    put((LIMIT, "Pembangunan pembangkit panas buang", "maksimum"), 8, "GWh")
    for k in (OLD, NEW, CCS):
        put((LIMIT, f"Biomassa di {k}", "maksimum"), 5, "%")

    # Keputusan untuk mode accounting: keadaan 2025
    put((FLOW, CLINKER, "pangsa", OLD), REST, source="")
    put((FLOW, CEMENT, "pangsa", HIGH), REST, source="")
    put((FLOW, CEMENT, "pangsa", LOW), 5, "%")
    put((FLOW, GRID, "pangsa", PURCHASE), REST, source="")
    for k in (OLD, NEW, CCS):
        put((TECH, k, "pangsa campuran", "panas", COAL), REST, source="")
        put((TECH, k, "pangsa campuran", "panas", BIO), 2, "%")

    b.add_scenario("Acuan", note="Tanpa harga karbon")
    b.add_scenario("Harga karbon saja", "Acuan", note="Harga karbon diambil dari asumsi")
    b.set((PROJECT, "", "harga karbon"), "[Harga karbon Indonesia]", "USD/t CO2", DEMO, scenario="Harga karbon saja")
    b.add_scenario("Biomassa", "Acuan", note="Batas biomassa naik sampai 30%")
    for k in (OLD, NEW, CCS):
        put((LIMIT, f"Biomassa di {k}", "maksimum"), {2025: 5, 2050: 30}, "%", scenario="Biomassa")
    b.add_scenario("Harga karbon", "Acuan", ["Harga karbon saja", "Biomassa"], note="Gabungan dua skenario di atas")
    b.add_scenario("Rencana analis", "Harga karbon", mode=ACCOUNT, note="Pangsa ditentukan analis, bukan solver")

    def plan(addr, value, unit="%", way=None):
        put(addr, value, unit, scenario="Rencana analis", way=way)

    plan((FLOW, CLINKER, "pangsa", OLD), {2025: 100, 2030: 65, 2038: 25, 2045: 0})
    plan((FLOW, CLINKER, "pangsa", NEW), REST, "")
    plan((FLOW, CLINKER, "pangsa", CCS), {2034: 0, 2050: 50})
    plan((FLOW, CEMENT, "pangsa", LOW), {2025: 5, 2050: 50})
    plan((FLOW, GRID, "pangsa", WHR), {2025: 0, 2035: 20})
    for k in (OLD, NEW, CCS):
        plan((TECH, k, "pangsa campuran", "panas", BIO), {2025: 2, 2050: 25})
    plan((TECH, CCS, "rencana retrofit", NEW), {2040: 150}, "kt", "per tahun")
    b.add_scenario("Target terlalu ketat", "Harga karbon", note="Sengaja mustahil, untuk melihat penjelasannya")
    put((LIMIT, "Batas CO2 pabrik", "maksimum"), {2025: 900, 2035: 500, 2050: 100}, "kt CO2", scenario="Target terlalu ketat")
    put((LIMIT, "Kapasitas CCS maksimum", "maksimum"), 300, "kt", scenario="Target terlalu ketat")
    return b
