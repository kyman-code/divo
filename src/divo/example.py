"""Model kecil v0.1: pabrik semen ilustratif. SEMUA biaya, stok, dan permintaan adalah contoh, bukan data resmi.

Satuan dibuat saling cocok supaya tidak perlu konversi: ribu ton (kt), TJ, dan GWh. Dengan begitu
USD/ton x kt, USD/GJ x TJ, dan USD/MWh x GWh semuanya menghasilkan ribu USD, dan tCO2/GJ x TJ menghasilkan kt CO2.
"""
from .model import (PURCHASE, REST, BuildLimit, EmissionLimit, Flow, Mix, MixLimit, Project, Retrofit, ShareLimit,
                    StockLimit, Technology)
from .run import Plan, account, copy_to_plan, optimize

COAL, BIO, GRID, STONE, ADD = "Batu bara", "Biomassa", "Listrik", "Batu kapur", "Bahan tambahan"
HEAT, CLINKER, CEMENT = "Panas buang", "Klinker", "Semen"
OLD, NEW, CCS = "Kiln lama", "Kiln efisien", "Kiln dengan CCS"
HIGH, LOW, WHR = "Semen klinker tinggi", "Semen klinker rendah", "Pembangkit panas buang"


def small_cement(carbon=False, biomass=False, cap=None, ccs_max=None, name="Contoh semen kecil") -> Project:
    """`carbon`: harga karbon naik. `biomass`: batas biomassa dilonggarkan. `cap`: batas CO2 {tahun: kt}.
    `ccs_max`: kapasitas CCS paling banyak."""
    calcination = 0.52     # tCO2/t klinker, IPCC 2006 Vol 3 bab 2 (0,51 ditambah koreksi debu 2%)

    def kiln(name, heat, power, **kw):
        return Technology(name, "Kiln", CLINKER, {CLINKER: 1.0, HEAT: 0.45}, {STONE: 1.55, GRID: power},
                          mixes=[Mix("panas", heat, {COAL: 1.0, BIO: 1.0})], process_co2=calcination, life=30, **kw)

    flows = [
        Flow(CEMENT, "kt", "produk", demand={2025: 1000, 2050: 1600}),
        Flow(CLINKER, "kt", "antara"),
        Flow(COAL, "TJ", "energi", price={2025: 4.0, 2050: 4.5}, ef_fossil=0.0946),      # IPCC 2006
        Flow(BIO, "TJ", "energi", price={2025: 5.5, 2050: 6.0}, ef_bio=0.112),           # IPCC 2006
        Flow(GRID, "GWh", "energi", price={2025: 75, 2050: 85}, ef_scope2={2025: 0.80, 2050: 0.30}),
        Flow(STONE, "kt", price=5.0),
        Flow(ADD, "kt", price=18.0),
        Flow(HEAT, "TJ", "antara"),
    ]
    techs = [
        kiln(OLD, 3.9, 0.075, opex=6.0, existing={2000: 300, 2008: 350, 2015: 250}, buildable=False),
        kiln(NEW, {2025: 3.2, 2050: 3.0}, 0.060, opex=5.0, invest=160.0),
        kiln(CCS, {2025: 4.2, 2050: 3.9}, 0.190, opex=17.0, invest=330.0, capture=0.90,
             retrofits=[Retrofit(OLD, 210.0), Retrofit(NEW, 185.0)]),
        Technology(HIGH, "Penggilingan", CEMENT, {CEMENT: 1.0}, {CLINKER: 0.80, ADD: 0.20, GRID: 0.040},
                   opex=2.0, invest=30.0, life=25, existing={2005: 600, 2015: 600}),
        Technology(LOW, "Penggilingan", CEMENT, {CEMENT: 1.0}, {CLINKER: 0.62, ADD: 0.38, GRID: 0.046},
                   opex=3.0, invest=45.0, life=25),
        Technology(WHR, "Utilitas", GRID, {GRID: 1.0}, {HEAT: 12.0}, opex=8.0, invest=350.0, life=20),
    ]
    limits = [
        ShareLimit("Pangsa semen klinker rendah", CEMENT, [LOW], max={2025: 0.10, 2050: 0.60}),
        BuildLimit("Pembangunan kiln efisien", [NEW], max=400),
        BuildLimit("Pembangunan pembangkit panas buang", [WHR], max=8),
    ]
    top = {2025: 0.05, 2050: 0.30} if biomass else 0.05
    limits += [MixLimit(f"Biomassa di {k}", k, "panas", BIO, max=top) for k in (OLD, NEW, CCS)]
    if cap is not None:
        limits.append(EmissionLimit("Batas CO2 pabrik", cap))
    if ccs_max is not None:
        limits.append(StockLimit("Kapasitas CCS maksimum", [CCS], max=ccs_max))
    return Project(name, 2025, 2050, flows, techs, limits, currency="ribu USD", emission_unit="kt CO2",
                   carbon_price={2025: 0, 2030: 10, 2050: 110} if carbon else 0.0,
                   note="ILUSTRASI: biaya, stok, dan permintaan bukan data resmi.")


def manual_plan() -> Plan:
    """Contoh accounting: pangsa ditentukan analis, bukan solver."""
    return Plan(
        shares={CLINKER: {OLD: {2025: 1.0, 2030: 0.65, 2038: 0.25, 2045: 0.0}, NEW: REST, CCS: {2034: 0.0, 2050: 0.50}},
                CEMENT: {HIGH: REST, LOW: {2025: 0.05, 2050: 0.50}},
                GRID: {PURCHASE: REST, WHR: {2025: 0.0, 2035: 0.20}}},
        mixes={(k, "panas"): {COAL: REST, BIO: {2025: 0.02, 2050: 0.25}} for k in (OLD, NEW, CCS)},
        retrofits={(NEW, CCS): {2040: 150}},
    )


def example_results() -> dict:
    """Lima perhitungan yang dipakai untuk pemeriksaan v0.1."""
    price = dict(carbon=True, biomass=True)
    carbon = optimize(small_cement(**price), "Harga karbon")
    return {r.scenario: r for r in (
        optimize(small_cement(), "Acuan"),
        carbon,
        account(carbon.project, copy_to_plan(carbon), "Harga karbon (salinan)"),
        account(small_cement(**price), manual_plan(), "Rencana analis"),
        optimize(small_cement(**price, cap={2025: 900, 2035: 500, 2050: 100}, ccs_max=300), "Target terlalu ketat"),
    )}
