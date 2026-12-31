"""Daftar bahan bakar bawaan (D-11): nilai kalor bersih dan faktor emisi CO2.

Dua set. `ipcc_fuels` mengambil Tabel 1 Lampiran VI Peraturan (EU) 2018/2066, yang mengutip IPCC 2006. Tabel itu
tidak memuat faktor CO2 biogenik; hanya kayu yang diisi dari sumber lain, sisanya dibiarkan kosong.
`esdm_fuels` memakai faktor nasional Kementerian ESDM untuk BBM, gas, dan batu bara; sisanya dari IPCC, dengan
CO2 biogenik dari lampiran IPCC di pedoman ESDM. Angka tanpa sumber dibiarkan kosong.

CH4 dan N2O pembakaran (v1.2.1) untuk kedua set memakai IPCC 2006 Jilid 2 Bab 2 Tabel 2.3, yaitu pembakaran
stasioner di industri manufaktur dan konstruksi. Tabel ESDM hanya memuat CO2.
"""
import math
from copy import copy
from dataclasses import dataclass

EU = "IPCC 2006, dikutip di Lampiran VI Tabel 1 Peraturan (EU) 2018/2066"
WOOD = EU + "; CO2 biogenik: IPCC 2006, dikutip di Chatham House (2017), Woody Biomass for Power and Heat"


@dataclass
class Fuel:
    name: str
    heat: float | None              # GJ/t, nilai kalor bersih (NCV)
    ef_fossil: float | None         # t CO2/GJ
    ef_bio: float | None = None     # t CO2/GJ
    source: str = EU
    note: str = ""
    # CH4 dan N2O dari pembakaran (v1.2), kg per TJ. None = belum ada
    ef_ch4: float | None = None
    ef_n2o: float | None = None
    ghg_source: str = ""            # sumber dua angka itu; kosong berarti sama dengan `source`


def _f(name, english, heat, ef):
    return Fuel(name, heat, None if ef is None else round(ef / 1000, 7), note=english)


def _b(name, english, heat, ef_bio=None, source=EU):
    note = english + ("" if ef_bio is not None else ". Faktor CO2 biogenik belum ada; isi bila CO2-nya ditangkap atau dilaporkan")
    return Fuel(name, heat, 0.0, ef_bio, source, note)


# ---- CH4 dan N2O (v1.2.1) ----------------------------------------------------

GRK = "IPCC 2006 Jilid 2 Bab 2 Tabel 2.3 (industri manufaktur dan konstruksi)"
# (kg CH4, kg N2O) per TJ. Kunci: nama bahan bakar di kedua set
_CH4_N2O = {nama: angka for angka, daftar in (
    ((3.0, 0.6), ("Minyak mentah", "Bensin", "Minyak tanah", "Solar", "Minyak bakar", "Nafta", "Kokas minyak bumi", "Biodiesel", "Bioetanol",
                  "Bensin RON 98", "Bensin RON 92", "Bensin RON 90", "Bensin RON 88", "Avtur", "Solar CN 53", "Solar CN 51", "Solar CN 48", "Minyak diesel")),
    ((1.0, 0.1), ("Gas alam", "LNG", "LPG", "LGV", "Etana", "Gas kilang", "Gas oven kokas", "Gas tanur tinggi", "Gas tanur oksigen", "Biogas")),
    ((10.0, 1.5), ("Antrasit", "Batu bara kokas", "Batu bara bituminus", "Batu bara subbituminus", "Lignit", "Briket batu bara", "Kokas", "Ter batu bara",
                   "Batu bara Indonesia kalori rendah", "Batu bara Indonesia kalori sedang", "Batu bara Indonesia kalori tinggi",
                   "Batu bara Indonesia kalori sangat tinggi", "Batu bara Indonesia rata-rata")),
    ((2.0, 1.5), ("Gambut",)),
    ((30.0, 4.0), ("Minyak bekas", "Limbah industri", "Kayu dan limbah kayu", "Biomassa padat lain",
                   "Cangkang sawit", "Sekam padi", "Serbuk gergaji", "RDF", "Ban bekas", "Lumpur")),
    ((200.0, 4.0), ("Arang",)),
) for nama in daftar}


def _gas(fuels: list) -> list:
    for f in fuels:
        f.ef_ch4, f.ef_n2o = _CH4_N2O[f.name]
        f.ghg_source = GRK
    return fuels


def ipcc_fuels() -> list:
    return _gas([
        _f("Antrasit", "Anthracite", 26.7, 98.3),
        _f("Batu bara kokas", "Coking coal", 28.2, 94.6),
        _f("Batu bara bituminus", "Other bituminous coal", 25.8, 94.6),
        _f("Batu bara subbituminus", "Sub-bituminous coal", 18.9, 96.1),
        _f("Lignit", "Lignite", 11.9, 101.0),
        _f("Briket batu bara", "Patent fuel", 20.7, 97.5),
        _f("Kokas", "Coke oven coke and lignite coke", 28.2, 107.0),
        _f("Ter batu bara", "Coal tar", 28.0, 80.7),
        _f("Gambut", "Peat", 9.76, 106.0),
        _f("Gas oven kokas", "Coke oven gas", 38.7, 44.4),
        _f("Gas tanur tinggi", "Blast furnace gas", 2.47, 260.0),
        _f("Gas tanur oksigen", "Oxygen steel furnace gas", 7.06, 182.0),
        _f("Gas alam", "Natural gas", 48.0, 56.1),
        _f("Minyak mentah", "Crude oil", 42.3, 73.3),
        _f("Bensin", "Motor gasoline", 44.3, 69.3),
        _f("Minyak tanah", "Kerosene (other than jet kerosene)", 43.8, 71.9),
        _f("Solar", "Gas/Diesel oil", 43.0, 74.1),
        _f("Minyak bakar", "Residual fuel oil", 40.4, 77.4),
        _f("LPG", "Liquefied petroleum gases", 47.3, 63.1),
        _f("Etana", "Ethane", 46.4, 61.6),
        _f("Nafta", "Naphtha", 44.5, 73.3),
        _f("Kokas minyak bumi", "Petroleum coke", 32.5, 97.5),
        _f("Gas kilang", "Refinery gas", 49.5, 57.6),
        _f("Minyak bekas", "Waste oils", 40.2, 73.3),
        _f("Limbah industri", "Industrial wastes. Nilai kalor tidak tersedia di sumber", None, 143.0),
        _b("Kayu dan limbah kayu", "Wood/wood waste", 15.6, 0.112, WOOD),
        _b("Biomassa padat lain", "Other primary solid biomass", 11.6),
        _b("Arang", "Charcoal", 29.5),
        _b("Biodiesel", "Biodiesels", 27.0),
        _b("Bioetanol", "Biogasoline", 27.0),
        _b("Biogas", "Other biogas", 50.4),
    ])


# ---- Set Indonesia (v1.2) ----------------------------------------------------

VERSI, TANGGAL = "1.1.0", "2026-12-31"

TABEL = "ESDM, tabel faktor emisi CO2 dan nilai kalor netto bahan bakar nasional"
PEDOMAN = "IPCC 2006, dikutip di Pedoman GRK Sub Bidang Ketenagalistrikan ESDM (2019), lampiran 3"
TANPA = "Belum ada sumber resmi; isi dari hasil uji"
CAMPURAN = "Dihitung Divo: campuran per volume; energi per liter dari US DOE AFDC, massa jenis dari Lemigas dan SNI 04-7182-2006"

# Nama, nama Inggris, nilai kalor (GJ/t), t CO2/TJ. Tabel 1 (BBM), 3 (gas), dan 5 (batu bara)
_NASIONAL = (
    ("Bensin RON 98", "Gasoline RON 98", 44.62, 68.91), ("Bensin RON 92", "Gasoline RON 92", 44.61, 69.04),
    ("Bensin RON 90", "Gasoline RON 90", 44.61, 69.29), ("Bensin RON 88", "Gasoline RON 88", 44.61, 69.67),
    ("Avtur", "Aviation turbine fuel", 43.81, 72.36), ("Minyak tanah", "Kerosene", 43.75, 72.43),
    ("Solar CN 53", "Gas oil CN 53", 43.55, 72.85), ("Solar CN 51", "Gas oil CN 51", 43.43, 72.93), ("Solar CN 48", "Gas oil CN 48", 43.27, 73.28),
    ("Minyak diesel", "Industrial diesel oil", 42.63, 74.52), ("Minyak bakar", "Residual fuel oil", 40.79, 77.90),
    ("LPG", "Liquefied petroleum gases", 46.12, 65.41), ("LGV", "Liquefied gas for vehicles", 46.29, 64.89),
    ("Gas alam", "Natural gas", 45.22, 57.64), ("LNG", "Liquefied natural gas", 47.12, 57.27),
    ("Batu bara Indonesia kalori rendah", "Indonesian coal, low rank (below 5100 kcal/kg)", 14.8, 106.476),
    ("Batu bara Indonesia kalori sedang", "Indonesian coal, medium rank (5100-6100 kcal/kg)", 18.7, 100.575),
    ("Batu bara Indonesia kalori tinggi", "Indonesian coal, high rank (6100-7100 kcal/kg)", 24.1, 94.715),
    ("Batu bara Indonesia kalori sangat tinggi", "Indonesian coal, very high rank (above 7100 kcal/kg)", 28.5, 95.062),
    ("Batu bara Indonesia rata-rata", "Indonesian coal, national average", 19.8, 99.718))
_DIGANTI = {"Bensin", "Solar", "Minyak tanah", "Minyak bakar", "LPG", "Gas alam"}        # jenis IPCC yang ada versi nasionalnya
# Nama: (nilai kalor, t CO2 biogenik per TJ), lampiran 3
_BIOGENIK = {"Kayu dan limbah kayu": (15.6, 112), "Biomassa padat lain": (11.6, 100), "Biodiesel": (27.0, 70.8), "Biogas": (50.4, 54.6)}
_ALTERNATIF = (
    ("Cangkang sawit", "Palm kernel shell. Nilai umum biomassa padat; ganti dengan hasil uji", 11.6, 100),
    ("Sekam padi", "Rice husk. Nilai umum biomassa padat; ganti dengan hasil uji", 11.6, 100),
    ("Serbuk gergaji", "Sawdust. Nilai umum limbah kayu; ganti dengan hasil uji", 15.6, 112),
    ("RDF", "Refuse-derived fuel. Porsi fosil dan nilai kalor dari hasil uji", None, None),
    ("Ban bekas", "Waste tyres. Porsi fosil dan nilai kalor dari hasil uji", None, None),
    ("Lumpur", "Sludge. Porsi fosil dan nilai kalor dari hasil uji", None, None))


def esdm_fuels() -> list:
    nasional = [Fuel(n, heat, round(ef / 1000, 9), None, TABEL, en) for n, en, heat, ef in _NASIONAL]
    lain = [f for f in ipcc_fuels() if f.name not in _DIGANTI]
    for f in lain:
        if f.name in _BIOGENIK:
            f.heat, bio = _BIOGENIK[f.name]
            f.ef_bio, f.source, f.note = round(bio / 1000, 9), PEDOMAN, f.note.split(".")[0]
    tambah = [Fuel(n, heat, None, None, TANPA, en) if bio is None else Fuel(n, heat, 0.0, round(bio / 1000, 9), PEDOMAN, en)
              for n, en, heat, bio in _ALTERNATIF]
    return _gas(nasional + lain + tambah)


SETS = {"esdm": esdm_fuels, "ipcc": ipcc_fuels}


# ---- Campuran biodiesel ------------------------------------------------------

ENERGI_PER_LITER = 119_550 / 128_488        # biodiesel dibanding solar, nilai kalor bawah (US DOE AFDC)
RHO_SOLAR, RHO_BIODIESEL = 0.8375, 0.870    # t/m3: Lemigas 2011; tengah rentang SNI 04-7182-2006 (850-890)
BIO_BIODIESEL = 0.0708                      # t CO2/GJ


def blend(persen: float, dasar: Fuel, bio: Fuel | None = None) -> Fuel:
    """Campuran biodiesel `persen` % volume di dalam solar `dasar`. CO2 fosil dan biogenik dibagi menurut porsi energi."""
    if not (math.isfinite(persen) and 0 < persen <= 100):
        raise ValueError("persen")
    if dasar.heat is None or dasar.ef_fossil is None:
        raise ValueError("dasar")
    v = persen / 100
    energi = 1 - v + v * ENERGI_PER_LITER                # dibanding satu m3 solar murni
    porsi = v * ENERGI_PER_LITER / energi
    heat = dasar.heat * RHO_SOLAR * energi / ((1 - v) * RHO_SOLAR + v * RHO_BIODIESEL)
    ef_bio = bio.ef_bio if bio is not None and bio.ef_bio is not None else BIO_BIODIESEL
    # ketelitian setara angka asalnya: GJ/t dua desimal, kg CO2/GJ dua desimal
    mix = lambda a, b: None if a is None or b is None else round((1 - porsi) * a + porsi * b, 3)
    gas = {k: mix(getattr(dasar, k), getattr(bio, k, None)) for k in ("ef_ch4", "ef_n2o")}
    source = (bio.ghg_source or bio.source) if bio is not None and any(v is not None for v in gas.values()) else ""
    return Fuel(f"Biosolar B{persen:g}", round(heat, 2), round((1 - porsi) * dasar.ef_fossil, 5), round(porsi * ef_bio, 5), CAMPURAN, dasar.name,
                ghg_source=source, **gas)


# ---- Pindah set --------------------------------------------------------------

def switch(current: list, name: str, used: set, translate=lambda f: f) -> list:
    """Daftar baru dari set `name`. Bahan bakar yang diubah pengguna, buatannya, atau masih dipakai aliran tidak hilang.

    `translate` menerjemahkan satu bahan bakar bawaan ke bahasa proyek.
    """
    baru = [translate(f) for f in SETS[name]()]
    bawaan = {}
    for make in SETS.values():
        for f in make():
            for x in (f, translate(copy(f))):
                bawaan.setdefault(x.name, []).append(((x.heat, x.ef_fossil, x.ef_bio), (x.ef_ch4, x.ef_n2o)))

    def asli(f):
        """Masih angka bawaan. CH4 dan N2O yang kosong (proyek sebelum v1.2.1) bukan isian pengguna."""
        return any((f.heat, f.ef_fossil, f.ef_bio) == co2 and all(a is None or a == b for a, b in zip((f.ef_ch4, f.ef_n2o), gas))
                   for co2, gas in bawaan.get(f.name, []))
    milik = {f.name: f for f in current if not asli(f)}
    nama = {f.name for f in baru}
    return [milik.get(f.name, f) for f in baru] + [f for f in current if f.name not in nama and (f.name in used or f.name in milik)]
