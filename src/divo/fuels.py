"""Daftar bahan bakar awal (D-11): nilai kalor bersih dan faktor emisi CO2 dari pedoman IPCC 2006.

Angkanya diambil dari Tabel 1 Lampiran VI Peraturan (EU) 2018/2066, yang mengutip IPCC 2006. Tabel itu
tidak memuat faktor CO2 biogenik; hanya kayu yang diisi dari sumber lain, sisanya dibiarkan kosong.
"""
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


def _f(name, english, heat, ef):
    return Fuel(name, heat, None if ef is None else round(ef / 1000, 7), note=english)


def _b(name, english, heat, ef_bio=None, source=EU):
    note = english + ("" if ef_bio is not None else ". Faktor CO2 biogenik belum ada; isi bila CO2-nya ditangkap atau dilaporkan")
    return Fuel(name, heat, 0.0, ef_bio, source, note)


def ipcc_fuels() -> list:
    return [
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
    ]
