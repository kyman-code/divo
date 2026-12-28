"""Gas rumah kaca selain CO2 (v1.2) dan nilai pemanasan globalnya.

GWP 100 tahun dari GHG Protocol, "IPCC Global Warming Potential Values" versi 2.0 (7 Agustus 2024), yang mengutip
IPCC AR4, AR5, dan AR6. CH4 memakai nilai non-fosil untuk pembakaran maupun proses, sama dengan inventarisasi
GRK Indonesia yang memakai AR5 (CH4 = 28).
"""
CO2, CO2E = "co2", "co2e"           # cakupan gas: proyek, batas emisi, dan harga karbon
SCOPES = {"CO2": CO2, "CO2e": CO2E}
GWP_SOURCE = "GHG Protocol, IPCC Global Warming Potential Values, versi 2.0 (Agustus 2024)"
DEFAULT_GWP = "AR5"

# gas: (kelompok, AR4, AR5, AR6)
_TABLE = {
    "CH4": ("CH4", 25, 28, 27.0), "N2O": ("N2O", 298, 265, 273), "SF6": ("SF6", 22800, 23500, 24300),
    "HFC-23": ("HFC", 14800, 12400, 14600), "HFC-32": ("HFC", 675, 677, 771), "HFC-125": ("HFC", 3500, 3170, 3740),
    "HFC-134a": ("HFC", 1430, 1300, 1530), "HFC-143a": ("HFC", 4470, 4800, 5810), "HFC-152a": ("HFC", 124, 138, 164),
    "HFC-227ea": ("HFC", 3220, 3350, 3600),
    "CF4": ("PFC", 7390, 6630, 7380), "C2F6": ("PFC", 12200, 11100, 12400), "C3F8": ("PFC", 8830, 8900, 9290),
}
GASES = tuple(_TABLE)
GROUPS = ("CH4", "N2O", "HFC", "PFC", "SF6")
GROUP = {g: row[0] for g, row in _TABLE.items()}
GWP = {edition: {g: row[i] for g, row in _TABLE.items()} for i, edition in enumerate(("AR4", "AR5", "AR6"), 1)}
LABEL = {g.casefold(): g for g in GASES}        # label satuan ("kg CH4/TJ") ke nama gas


def co2e_unit(unit: str) -> str:
    """Satuan emisi proyek ditulis sebagai setara CO2: "kt CO2" menjadi "kt CO2e"."""
    return unit + "e" if unit.endswith("CO2") else unit


def co2e(masses: dict, edition: str) -> float:
    """Massa setiap gas menjadi CO2e, dalam satuan massa yang sama."""
    table = GWP[edition]
    return sum(m * table[g] for g, m in masses.items())
