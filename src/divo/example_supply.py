"""Contoh pasokan dan permintaan: satu pabrik makanan yang memilih sumber energi dan teknologi prosesnya sekaligus.

SEMUA biaya, stok, dan permintaan adalah ilustrasi, bukan data resmi. Skenarionya sengaja berpasangan: harga karbon yang sama
dihitung dengan hanya permintaan yang boleh berubah, hanya pasokan, lalu keduanya.
"""
from .book import BASE, FREE_DEMAND, FREE_SUPPLY, Book, Currency, FlowInfo, LimitInfo, SupplierInfo, TechInfo
from .example_book import DEMO
from .model import PURCHASE, REST
from .schema import ASSUMPTION, FLOW, LIMIT, PROJECT, SUPPLIER, TECH

FOOD, DRIED, RAW = "Makanan olahan", "Bahan kering", "Bahan baku"
POWER, STEAM, COAL, GAS, BIO = "Listrik", "Uap", "Batu bara", "Gas alam", "Biomassa"
DRY, DRY_HP = "Pengering uap", "Pengering pompa panas"
LINE, LINE_EFF = "Lini pengolahan lama", "Lini pengolahan hemat energi"
SOLAR, CHP = "PLTS atap", "Kogenerasi gas"
B_COAL, B_GAS, B_BIO, HEATPUMP = "Boiler batu bara", "Boiler gas", "Boiler biomassa", "Pompa panas uap"
PPA, REC = "Kontrak PLTS (PPA)", "REC"
GOAL, WOOD = "Target emisi pabrik", "Pasokan biomassa"


def supply_book() -> Book:
    b = Book("Contoh pasokan dan permintaan", "Pabrik contoh", "Satu pabrik makanan: pengeringan, pengolahan, serta pasokan listrik dan uapnya",
             2020, 2025, 2026, 2050, note="ILUSTRASI: biaya, stok, dan permintaan bukan data resmi.")
    b.currencies.append(Currency("IDR", 0.0000625, "Ilustrasi: 16.000 IDR per USD"))
    b.flows = [FlowInfo(FOOD, "produk", "kt"), FlowInfo(DRIED, "antara", "kt"), FlowInfo(RAW, "bahan", "kt"), FlowInfo(POWER, "energi", "GWh"), FlowInfo(STEAM, "energi", "TJ"),
               FlowInfo(COAL, "energi", "TJ", "Batu bara bituminus"), FlowInfo(GAS, "energi", "TJ", "Gas alam"), FlowInfo(BIO, "energi", "TJ", "Kayu dan limbah kayu")]
    b.techs = [TechInfo(DRY, "Pengeringan", DRIED), TechInfo(DRY_HP, "Pengeringan", DRIED), TechInfo(LINE, "Pengolahan", FOOD), TechInfo(LINE_EFF, "Pengolahan", FOOD),
               *(TechInfo(n, "Pasokan Listrik", POWER, "MW", supply=True) for n in (SOLAR, CHP)),
               *(TechInfo(n, "Pasokan Uap", STEAM, "MW", supply=True) for n in (B_COAL, B_GAS, B_BIO, HEATPUMP))]
    b.suppliers = [SupplierInfo(PPA, POWER, "kontrak"), SupplierInfo(REC, POWER, "rec")]
    b.limits = [LimitInfo(WOOD, "pasokan", flow=BIO), LimitInfo(GOAL, "emisi", scope2=True, basis="pasar")]

    def put(addr, value, unit="", source=DEMO, scenario=BASE):
        b.set(addr, value, unit, source, "", scenario)

    put((ASSUMPTION, "Harga karbon Indonesia", "nilai"), {2025: 0, 2030: 10, 2050: 110}, "USD/t CO2")
    put((FLOW, FOOD, "permintaan"), {2020: 90, 2025: 100, 2050: 170}, "kt")
    for k, v, u in ((RAW, 210, "USD/t"), (POWER, {2025: 72, 2050: 85}, "USD/MWh"), (COAL, {2025: 4.0, 2050: 4.5}, "USD/GJ"), (GAS, {2025: 8.0, 2050: 9.0}, "USD/GJ"), (BIO, {2025: 5.0, 2050: 6.0}, "USD/GJ")):
        put((FLOW, k, "harga"), v, u)
    put((LIMIT, WOOD, "maksimum"), 120, "TJ")

    # Listrik: jaringan dengan biaya beban, kontrak PLTS, sertifikat, dan pembangkit sendiri
    put((FLOW, POWER, "faktor emisi Scope 2"), {2025: 0.80, 2050: 0.30}, "t CO2/MWh")
    put((FLOW, POWER, "biaya beban"), 40000, "Rp/kVA/bulan")
    put((FLOW, POWER, "faktor beban"), 70, "%")
    put((FLOW, POWER, "daya tersambung"), 2.5, "MVA")
    put((SUPPLIER, PPA, "harga"), {2025: 74, 2035: 64, 2050: 58}, "USD/MWh")
    put((SUPPLIER, PPA, "faktor emisi Scope 2 pasar"), 0, "t CO2/MWh")
    put((SUPPLIER, PPA, "tahun mulai"), 2028)
    put((SUPPLIER, PPA, "volume maksimum"), {2025: 0, 2028: 5, 2050: 30}, "GWh")
    put((SUPPLIER, REC, "harga"), 3, "USD/MWh")
    put((SUPPLIER, REC, "volume maksimum"), {2025: 10, 2050: 40}, "GWh")
    put((TECH, SOLAR, "tingkat operasi"), 16, "%")
    put((TECH, SOLAR, "luas tersedia"), 48000, "m2")
    put((TECH, SOLAR, "kebutuhan luas"), 6, "m2/kW")
    put((TECH, SOLAR, "pangsa pasokan maksimum"), 25, "%")
    put((TECH, SOLAR, "penurunan investasi"), 2, "%")
    put((TECH, CHP, "pemakaian", GAS), 9.6, "GJ/MWh")
    put((TECH, CHP, "hasil", STEAM), 4.0, "GJ/MWh")

    # Uap: empat cara membuatnya
    for n, fuel, eff in ((B_COAL, COAL, 80), (B_GAS, GAS, 90), (B_BIO, BIO, 78), (HEATPUMP, POWER, 240)):
        put((TECH, n, "efisiensi", fuel), eff, "%")
    put((TECH, HEATPUMP, "tahun tersedia"), 2028)
    put((TECH, HEATPUMP, "penurunan investasi"), 1.5, "%")
    for n, rate, invest, fixed, run, life in ((SOLAR, None, 800, 10, 0, 25), (CHP, 88, 1150, 25, 6, 20), (B_COAL, 85, 160, 6, 1.2, 25), (B_GAS, 85, 80, 2, 0.6, 20),
                                              (B_BIO, 85, 300, 10, 1.5, 25), (HEATPUMP, 85, 750, 9, 0.8, 20)):
        if rate:
            put((TECH, n, "tingkat operasi"), rate, "%")
        put((TECH, n, "investasi"), invest, "USD/kW")
        put((TECH, n, "biaya operasi tetap"), fixed, "USD/kW")
        put((TECH, n, "biaya operasi"), run, "USD/MWh" if n in (SOLAR, CHP) else "USD/GJ")
        put((TECH, n, "umur"), life, "tahun")
        put((TECH, n, "tingkat diskonto"), 10, "%")
    for y, c in {2004: 6, 2014: 6}.items():
        put((TECH, B_COAL, "kapasitas awal", y), c, "MW")

    # Permintaan: teknologi proses
    for n, steam, power, invest, run, life in ((DRY, 2.6, 0.06, 90, 4, 20), (DRY_HP, 0, 0.30, 165, 5, 20)):
        if steam:
            put((TECH, n, "pemakaian", STEAM), steam, "GJ/t bahan kering")
        put((TECH, n, "pemakaian", POWER), power, "MWh/t bahan kering")
        put((TECH, n, "pemakaian", RAW), 1.3, "t/t bahan kering")
        put((TECH, n, "investasi"), invest, "USD/t")
        put((TECH, n, "biaya operasi"), run, "USD/t")
        put((TECH, n, "umur"), life, "tahun")
    for n, steam, power, invest, run, life in ((LINE, 1.2, 0.22, 160, 9, 25), (LINE_EFF, 0.8, 0.15, 205, 9, 25)):
        put((TECH, n, "pemakaian", DRIED), 0.6, "t/t makanan olahan")
        put((TECH, n, "pemakaian", RAW), 0.45, "t/t makanan olahan")
        put((TECH, n, "pemakaian", STEAM), steam, "GJ/t makanan olahan")
        put((TECH, n, "pemakaian", POWER), power, "MWh/t makanan olahan")
        put((TECH, n, "investasi"), invest, "USD/t")
        put((TECH, n, "biaya operasi"), run, "USD/t")
        put((TECH, n, "umur"), life, "tahun")
    for n in (DRY, DRY_HP, LINE, LINE_EFF):
        put((TECH, n, "tingkat diskonto"), 10, "%")
    for n, stock in ((DRY, {2010: 35, 2018: 30}), (LINE, {2008: 55, 2016: 50})):
        for y, c in stock.items():
            put((TECH, n, "kapasitas awal", y), c, "kt")

    # Keadaan sekarang, dipakai modul yang tidak dioptimasi
    for flow, now in ((DRIED, DRY), (FOOD, LINE), (POWER, PURCHASE), (STEAM, B_COAL)):
        put((FLOW, flow, "pangsa", now), REST, source="")

    b.add_scenario("Acuan", note="Pasokan dan permintaan dioptimasi, tanpa harga karbon")
    b.add_scenario("Permintaan saja", "Acuan", mode=FREE_DEMAND, note="Harga karbon berlaku. Hanya teknologi proses yang boleh berubah")
    b.add_scenario("Pasokan saja", "Acuan", mode=FREE_SUPPLY, note="Harga karbon berlaku. Hanya sumber energi yang boleh berubah")
    b.add_scenario("Pasokan dan permintaan", "Acuan", note="Harga karbon berlaku. Keduanya dioptimasi bersama")
    for s in ("Permintaan saja", "Pasokan saja", "Pasokan dan permintaan"):
        b.set((PROJECT, "", "harga karbon"), "[Harga karbon Indonesia]", "USD/t CO2", DEMO, scenario=s)
        b.set((PROJECT, "", "harga karbon untuk Scope 2"), "ya", source=DEMO, scenario=s)
        b.set((PROJECT, "", "basis Scope 2 untuk harga karbon"), "pasar", source=DEMO, scenario=s)
    b.add_scenario("Target emisi", "Pasokan dan permintaan", note="Seperti sebelumnya, ditambah batas emisi Scope 1 dan 2 berbasis pasar")
    put((LIMIT, GOAL, "maksimum"), {2025: 50, 2030: 30, 2040: 10, 2050: 1}, "kt CO2", scenario="Target emisi")
    return b
