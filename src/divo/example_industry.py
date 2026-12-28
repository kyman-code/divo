"""Contoh empat industri v1.2: pulp dan kertas, amonia dan pupuk, tekstil, serta makanan dan minuman.

SEMUA biaya, stok, dan permintaan adalah ilustrasi, bukan data resmi. Nama produknya sengaja sama dengan yang dipakai paket LCT,
jadi teknologi industrinya bisa langsung dipasang dari layar LCT.
"""
from .book import BASE, Book, Currency, FlowInfo, LimitInfo, TechInfo
from .example_book import DEMO
from .model import PURCHASE, REST
from .schema import ASSUMPTION, FLOW, LIMIT, PROJECT, TECH

POWER, STEAM, COAL, GAS, BIO = "Listrik", "Uap", "Batu bara", "Gas alam", "Biomassa"
B_COAL, B_GAS, B_BIO, HEATPUMP, CHP = "Boiler batu bara", "Boiler gas", "Boiler biomassa", "Pompa panas uap", "Kogenerasi gas"
PRICE, GOAL, WOOD = "Harga karbon Indonesia", "Target emisi pabrik", "Pasokan biomassa"
FUELS = {COAL: ("Batu bara bituminus", {2025: 4.0, 2050: 4.5}), GAS: ("Gas alam", {2025: 8.0, 2050: 9.0}), BIO: ("Kayu dan limbah kayu", {2025: 5.0, 2050: 6.0})}
# (investasi USD/kW, biaya tetap USD/kW, biaya operasi, umur, tingkat operasi %)
BOILERS = {B_COAL: (COAL, 80, 160, 6, 1.2, 25, 85), B_GAS: (GAS, 90, 80, 2, 0.6, 20, 85), B_BIO: (BIO, 78, 300, 10, 1.5, 25, 85), HEATPUMP: (POWER, 240, 750, 9, 0.8, 20, 85)}


class Pabrik:
    def __init__(self, name, about, fuels, grid=(0.80, 0.55)):
        self.b = b = Book(name, "Pabrik contoh", about, 2020, 2025, 2026, 2050, note="ILUSTRASI: biaya, stok, dan permintaan bukan data resmi.")
        b.currencies.append(Currency("IDR", 0.0000625, "Ilustrasi: 16.000 IDR per USD"))
        b.flows = [FlowInfo(POWER, "energi", "GWh"), *(FlowInfo(f, "energi", "TJ", FUELS[f][0]) for f in fuels)]
        self.put((FLOW, POWER, "harga"), {2025: 72, 2050: 85}, "USD/MWh")
        self.put((FLOW, POWER, "faktor emisi Scope 2"), {2025: grid[0], 2050: grid[1]}, "t CO2/MWh")
        for f in fuels:
            self.put((FLOW, f, "harga"), FUELS[f][1], "USD/GJ")

    def put(self, addr, value, unit="", source=DEMO, scenario=BASE):
        self.b.set(addr, value, unit, source, "", scenario)

    def aliran(self, name, kind, unit="kt", price=None, demand=None):
        self.b.flows.insert(len([f for f in self.b.flows if f.kind != "energi"]), FlowInfo(name, kind, unit))
        if price:
            self.put((FLOW, name, "harga"), price, f"USD/{'t' if unit == 'kt' else unit}")
        if demand:
            self.put((FLOW, name, "permintaan"), demand, unit)

    def proses(self, name, process, output, masukan, invest, run, life=25, stok=None, per="", extra=()):
        """Satu teknologi proses. `masukan`: {aliran: (jumlah, satuan per satuan produk)}."""
        self.b.techs.append(TechInfo(name, process, output))
        for flow, (n, unit) in masukan.items():
            self.put((TECH, name, "pemakaian", flow), n, f"{unit}{per}")
        satuan = "kL" if self.b.flow(output).unit == "kL" else "t"
        self.put((TECH, name, "investasi"), invest, f"USD/{satuan}")
        self.put((TECH, name, "biaya operasi"), run, f"USD/{satuan}")
        self.put((TECH, name, "umur"), life, "tahun")
        self.put((TECH, name, "tingkat diskonto"), 10, "%")
        for var, item, value, unit in extra:
            self.put((TECH, name, var, item) if item else (TECH, name, var), value, unit)
        for y, c in (stok or {}).items():
            self.put((TECH, name, "kapasitas awal", y), c, self.b.flow(output).unit)

    def uap(self, names, stok):
        """Ketel dan pompa panas pembuat uap; `stok`: {nama: {tahun pasang: MW}}."""
        if STEAM not in [f.name for f in self.b.flows]:
            self.b.flows.append(FlowInfo(STEAM, "energi", "TJ"))
        for n in names:
            fuel, eff, invest, fixed, run, life, rate = BOILERS[n]
            self.b.techs.append(TechInfo(n, "Pasokan Uap", STEAM, "MW", supply=True))
            self.put((TECH, n, "efisiensi", fuel), eff, "%")
            for var, value, unit in (("investasi", invest, "USD/kW"), ("biaya operasi tetap", fixed, "USD/kW"), ("biaya operasi", run, "USD/GJ"), ("umur", life, "tahun"),
                                     ("tingkat operasi", rate, "%"), ("tingkat diskonto", 10, "%")):
                self.put((TECH, n, var), value, unit)
            if n == HEATPUMP:
                self.put((TECH, n, "tahun tersedia"), 2028)
                self.put((TECH, n, "penurunan investasi"), 1.5, "%")
            for y, c in stok.get(n, {}).items():
                self.put((TECH, n, "kapasitas awal", y), c, "MW")

    def selesai(self, sekarang, target, co2e=False) -> Book:
        """Pangsa keadaan sekarang dan empat skenario yang sama untuk keempat contoh."""
        b = self.b
        for flow, tech in sekarang.items():
            self.put((FLOW, flow, "pangsa", tech), REST, source="")
        self.put((ASSUMPTION, PRICE, "nilai"), {2025: 0, 2030: 10, 2050: 110}, "USD/t CO2")
        if co2e:
            self.put((PROJECT, "", "cakupan gas"), "CO2e", source="")
        b.limits.append(LimitInfo(GOAL, "emisi", scope2=True, gas="co2e" if co2e else "co2"))
        b.add_scenario("Acuan", note="Tanpa harga karbon")
        b.add_scenario("Harga karbon", "Acuan", note="Harga karbon berlaku untuk Scope 1 dan 2")
        b.add_scenario("Jaringan bersih", "Harga karbon", note="Seperti Harga karbon, dengan listrik jaringan yang lebih cepat bersih")
        b.add_scenario("Target emisi", "Jaringan bersih", note="Seperti sebelumnya, ditambah batas emisi Scope 1 dan 2")
        self.put((PROJECT, "", "harga karbon"), f"[{PRICE}]", "USD/t CO2", scenario="Harga karbon")
        self.put((PROJECT, "", "harga karbon untuk Scope 2"), "ya", scenario="Harga karbon")
        self.put((FLOW, POWER, "faktor emisi Scope 2"), {2025: 0.80, 2050: 0.15}, "t CO2/MWh", scenario="Jaringan bersih")
        self.put((LIMIT, GOAL, "maksimum"), target, "kt CO2", scenario="Target emisi")
        return b


def paper_book() -> Book:
    p = Pabrik("Contoh pulp dan kertas", "Satu pabrik kertas terpadu: pulp, mesin kertas, dan ketel uapnya", (COAL, GAS, BIO))
    p.aliran("Kayu", "bahan", price=60)
    p.aliran("Pulp", "antara")
    p.aliran("Kertas", "produk", demand={2020: 180, 2025: 200, 2050: 320})
    digester = {"Kayu": (2.1, "t/t pulp"), STEAM: (10, "GJ/t pulp"), POWER: (0.6, "MWh/t pulp")}
    p.proses("Digester pulp", "Pembuatan pulp", "Pulp", digester, 1200, 25, stok={2008: 110, 2016: 80})
    p.proses("Digester hemat energi", "Pembuatan pulp", "Pulp", digester | {STEAM: (7.5, "GJ/t pulp"), POWER: (0.55, "MWh/t pulp")}, 1450, 25)
    for n, steam, power, invest, stok in (("Mesin kertas", 6.0, 0.55, 900, {2010: 130, 2018: 90}), ("Mesin kertas hemat energi", 4.4, 0.50, 1080, None)):
        p.proses(n, "Pembuatan kertas", "Kertas", {"Pulp": (0.9, "t/t kertas"), STEAM: (steam, "GJ/t kertas"), POWER: (power, "MWh/t kertas")}, invest, 30, stok=stok)
    p.uap((B_COAL, B_GAS, B_BIO, HEATPUMP), {B_COAL: {2008: 80, 2018: 70}})
    p.b.limits.append(LimitInfo(WOOD, "pasokan", flow=BIO))
    p.put((LIMIT, WOOD, "maksimum"), {2025: 800, 2050: 2400}, "TJ")
    return p.selesai({"Pulp": "Digester pulp", "Kertas": "Mesin kertas", STEAM: B_COAL}, {2025: 700, 2030: 480, 2040: 260, 2050: 130})


def ammonia_book() -> Book:
    p = Pabrik("Contoh amonia dan asam nitrat", "Satu pabrik pupuk: amonia untuk dijual dan untuk dibuat menjadi asam nitrat", (GAS,))
    green = "Listrik terbarukan"
    p.b.flows.append(FlowInfo(green, "energi", "GWh"))
    p.put((FLOW, green, "harga"), {2025: 75, 2035: 55, 2050: 45}, "USD/MWh")
    p.put((FLOW, green, "faktor emisi Scope 2"), 0, "t CO2/MWh")
    p.b.limits.append(LimitInfo("Pasokan listrik terbarukan", "pasokan", flow=green))
    p.put((LIMIT, "Pasokan listrik terbarukan", "maksimum"), {2025: 0, 2028: 100, 2050: 4000}, "GWh")
    p.aliran("Amonia", "produk", demand={2020: 250, 2025: 280, 2050: 380})
    p.aliran("Asam nitrat", "produk", demand={2020: 90, 2025: 100, 2050: 160})
    for n, gas, power, invest, run, stok, extra in (
            ("Pabrik amonia gas", 36, 0.10, 900, 20, {2009: 240, 2017: 110}, ()),
            ("Pabrik amonia hemat energi", 30, 0.12, 1150, 20, None, ()),
            ("Pabrik amonia dengan CCS", 32, 0.25, 1350, 45, None, (("tingkat penangkapan", "", 65, "%"), ("tahun tersedia", "", 2030, "")))):
        p.proses(n, "Sintesis amonia", "Amonia", {GAS: (gas, "GJ/t amonia"), POWER: (power, "MWh/t amonia")}, invest, run, 30, stok, extra=extra)
    p.proses("Pabrik amonia hidrogen hijau", "Sintesis amonia", "Amonia", {green: (10.5, "MWh/t amonia")}, 2100, 30, 25,
             extra=(("penurunan investasi", "", 2, "%"), ("tahun tersedia", "", 2030, "")))
    for n, n2o, invest, run, stok in (("Pabrik asam nitrat", 7.0, 420, 10, {2012: 130}), ("Pabrik asam nitrat dengan katalis N2O", 1.4, 432, 11, None)):
        p.proses(n, "Asam nitrat", "Asam nitrat", {"Amonia": (0.29, "t/t asam nitrat"), POWER: (0.01, "MWh/t asam nitrat")}, invest, run, 25, stok,
                 extra=(("gas proses", "N2O", n2o, "kg N2O/t"),))
    return p.selesai({"Amonia": "Pabrik amonia gas", "Asam nitrat": "Pabrik asam nitrat", POWER: PURCHASE}, {2025: 700, 2029: 630, 2030: 550, 2040: 290, 2050: 120}, co2e=True)


def textile_book() -> Book:
    p = Pabrik("Contoh tekstil", "Satu pabrik tekstil: pemintalan, pencelupan, dan ketel uapnya", (COAL, GAS, BIO))
    p.aliran("Serat", "bahan", price=1800)
    p.aliran("Benang", "antara")
    p.aliran("Kain", "produk", demand={2020: 36, 2025: 40, 2050: 65})
    for n, power, invest, stok in (("Pemintalan", 3.2, 1500, {2011: 24, 2019: 20}), ("Pemintalan efisien", 2.7, 1750, None)):
        p.proses(n, "Pemintalan", "Benang", {"Serat": (1.1, "t/t benang"), POWER: (power, "MWh/t benang")}, invest, 60, 20, stok)
    for n, steam, power, invest, stok in (("Pencelupan dan penyelesaian", 25, 1.0, 1200, {2010: 22, 2018: 20}), ("Pencelupan hemat air", 18, 0.95, 1550, None)):
        p.proses(n, "Pencelupan", "Kain", {"Benang": (1.02, "t/t kain"), STEAM: (steam, "GJ/t kain"), POWER: (power, "MWh/t kain")}, invest, 90, 20, stok)
    p.uap((B_COAL, B_GAS, B_BIO, HEATPUMP), {B_COAL: {2009: 28, 2019: 22}})
    p.b.limits.append(LimitInfo(WOOD, "pasokan", flow=BIO))
    p.put((LIMIT, WOOD, "maksimum"), {2025: 300, 2050: 900}, "TJ")
    return p.selesai({"Benang": "Pemintalan", "Kain": "Pencelupan dan penyelesaian", STEAM: B_COAL}, {2025: 320, 2030: 200, 2040: 110, 2050: 48})


def beverage_book() -> Book:
    p = Pabrik("Contoh makanan dan minuman", "Satu pabrik minuman: pengolahan, ketel uap, dan kogenerasi", (GAS, BIO))
    p.aliran("Minuman", "produk", "kL", demand={2020: 250000, 2025: 300000, 2050: 500000})
    for n, steam, power, invest, stok in (("Pengolahan minuman", 1.6, 90, 250, {2012: 200000, 2019: 140000}), ("Pengolahan minuman hemat energi", 1.1, 80, 310, None)):
        p.proses(n, "Pengolahan", "Minuman", {STEAM: (steam, "GJ/kL"), POWER: (power, "kWh/kL")}, invest, 30, 25, stok)
    p.b.techs.append(TechInfo(CHP, "Pasokan Listrik", POWER, "MW", supply=True))
    p.put((TECH, CHP, "pemakaian", GAS), 9.6, "GJ/MWh")
    p.uap((B_GAS, B_BIO, HEATPUMP), {B_GAS: {2012: 18, 2020: 8}})
    p.put((TECH, CHP, "hasil", STEAM), 4.0, "GJ/MWh")
    for var, value, unit in (("investasi", 1150, "USD/kW"), ("biaya operasi tetap", 25, "USD/kW"), ("biaya operasi", 6, "USD/MWh"), ("umur", 20, "tahun"),
                             ("tingkat operasi", 80, "%"), ("tingkat diskonto", 10, "%")):
        p.put((TECH, CHP, var), value, unit)
    p.b.limits.append(LimitInfo(WOOD, "pasokan", flow=BIO))
    p.put((LIMIT, WOOD, "maksimum"), {2025: 150, 2050: 600}, "TJ")
    return p.selesai({"Minuman": "Pengolahan minuman", STEAM: B_GAS, POWER: PURCHASE}, {2025: 40, 2030: 29, 2040: 20, 2050: 10})
