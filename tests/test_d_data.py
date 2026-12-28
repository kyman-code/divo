"""Uji data proyek v0.2: satuan, antartahun, tahun dasar, historis, bahan bakar, sumber, dan pemeriksaan (D-04..D-11)."""
import pytest

from divo.book import (BASE, DEFAULT, FUELS, LOOK, WRONG, Book, Currency, FlowInfo, LimitInfo, TechInfo, View)
from divo.example_book import cement_book
from divo.model import DataError
from divo.schema import ASSUMPTION, FLOW, LIMIT, PROJECT, TECH, Addr
from divo.series import SeriesError, parse_number
from divo.units import Slot, UnitError, factor

RATES = {"USD": 1, "IDR": 0.0000625}
KT, TJ, GWH = "kt", "TJ", "GWh"
COAL = ("massa", 25_800_000)            # 25,8 GJ/t dalam J/kg


def tiny(**kw) -> Book:
    """Satu ketel uap batu bara yang memenuhi permintaan uap."""
    b = Book("Uap", **kw)
    b.flows = [FlowInfo("Uap", "produk", "TJ"), FlowInfo("Batu bara", "energi", "kt", "Batu bara bituminus")]
    b.techs = [TechInfo("Ketel", "Utilitas", "Uap")]
    b.set((FLOW, "Uap", "permintaan"), 100, "TJ")
    b.set((FLOW, "Batu bara", "harga"), 100, "USD/t")
    b.set((TECH, "Ketel", "pemakaian", "Batu bara"), 1.25, "GJ/GJ")
    b.set((TECH, "Ketel", "kapasitas awal", b.base_year), 100, "TJ")
    b.set((TECH, "Ketel", "investasi"), 10, "USD/GJ")
    return b


def wrong(b, s=BASE):
    return [p for p in b.check(s) if p.level == WRONG]


# ---- D-04 Satuan ------------------------------------------------------------

@pytest.mark.parametrize("text, target, want", [
    ("USD/t", [Slot("ribu USD"), Slot(KT, -1)], 1),
    ("USD/GJ", [Slot("ribu USD"), Slot(TJ, -1)], 1),
    ("USD/MWh", [Slot("ribu USD"), Slot(GWH, -1)], 1),
    ("IDR/kWh", [Slot("ribu USD"), Slot(GWH, -1)], 0.0625),                 # 1.000 IDR/kWh = 62,5 USD/MWh
    ("juta IDR/t", [Slot("ribu USD"), Slot(KT, -1)], 62.5),
    ("USD/t", [Slot("ribu USD"), Slot(TJ, -1, "batu bara", COAL)], 1 / 25.8),   # lewat nilai kalor
    ("t CO2/GJ", [Slot(KT, 1, "co2"), Slot(TJ, -1)], 1),
    ("tCO2/GJ", [Slot(KT, 1, "co2"), Slot(TJ, -1)], 1),
    ("kg CO2/GJ", [Slot(KT, 1, "co2"), Slot(TJ, -1)], 0.001),
    ("t CO2/GJ", [Slot(KT, 1, "co2"), Slot(KT, -1, "batu bara", COAL)], 25.8),
    ("kWh/t", [Slot(GWH), Slot(KT, -1)], 0.001),
    ("kcal/kg", [Slot(TJ), Slot(KT, -1)], 0.0041868),
    ("Mtoe", [Slot("PJ")], 41.868),
    ("USD/(t/tahun)", [Slot("ribu USD"), Slot(KT, -1)], 1),
    ("%", [], 0.01), ("", [], 1), ("fraksi", [], 1), ("%/tahun", [], 0.01),
    ("%", [Slot(KT), Slot(KT, -1)], 0.01),
    ("t/t klinker", [Slot(KT), Slot(KT, -1, "klinker")], 1),
])
def test_d04_konversi_satuan(text, target, want):
    assert float(factor(text, target, RATES)) == pytest.approx(want, rel=1e-12)


@pytest.mark.parametrize("text, target, words", [
    ("USD/GJ", [Slot("ribu USD"), Slot(KT, -1)], "nilai kalor"),
    ("USD", [Slot("ribu USD"), Slot(KT, -1)], "ribu USD/kt"),
    ("", [Slot("ribu USD"), Slot(KT, -1)], "belum diisi"),
    ("t CO2/t", [Slot(KT), Slot(KT, -1)], "co2"),
    ("GJ/t semen", [Slot(TJ), Slot(KT, -1, "klinker")], "semen"),
    ("mt", [Slot(KT)], "tidak dikenal"),                                   # Mt atau ton? tidak ditebak
    ("EUR/t", [Slot("ribu USD"), Slot(KT, -1)], "EUR"),
    ("GJ", [], "persen"), ("%", [Slot(KT)], "kt"), ("USD/", [Slot("USD")], "tidak lengkap"),
])
def test_d04_satuan_salah_ditolak_dengan_penjelasan(text, target, words):
    with pytest.raises(UnitError, match=words):
        factor(text, target, RATES)


def test_d04_satuan_berbeda_hasil_sama():
    """Data yang sama dalam satuan lain harus memberi biaya dan emisi yang sama."""
    a, b = tiny(), tiny()
    b.currencies.append(Currency("IDR", 0.0000625))
    b.set((FLOW, "Batu bara", "harga"), 1.6, "juta IDR/t")
    b.set((FLOW, "Uap", "permintaan"), 100 / 3.6, "GWh")
    b.set((TECH, "Ketel", "pemakaian", "Batu bara"), 1.25 * 3.6 / 25.8, "t/MWh")
    x, y = a.run(BASE), b.run(BASE)
    # hitungan tangan: 100 TJ x 1,25 = 125 TJ batu bara = 125/25,8 kt; x 100 USD/t; x 94,6 kg CO2/GJ
    assert x.series("biaya", "energi_bahan")[2030] == pytest.approx(125 / 25.8 * 100)
    assert x.series("emisi_total", "scope1")[2030] == pytest.approx(125 * 0.0946)
    for t, c in (("biaya", "tujuan"), ("emisi_total", "scope1")):
        assert list(y.series(t, c).values()) == pytest.approx(list(x.series(t, c).values()), rel=1e-9)


def test_d04_kapasitas_dalam_mw():
    b = Book("Listrik")
    b.flows = [FlowInfo("Listrik", "produk", "GWh"), FlowInfo("Gas", "energi", "TJ", "Gas alam")]
    b.techs = [TechInfo("PLTG", "Utilitas", "Listrik", "MW")]
    b.set((FLOW, "Listrik", "permintaan"), 700.8, "GWh")
    b.set((FLOW, "Gas", "harga"), 6, "USD/GJ")
    b.set((TECH, "PLTG", "pemakaian", "Gas"), 9, "GJ/MWh")
    b.set((TECH, "PLTG", "investasi"), 800, "USD/kW")
    b.set((TECH, "PLTG", "tingkat operasi"), 80, "%")
    r = b.run(BASE)
    # 700,8 GWh / (8.760 jam x 80%) = 100 MW, x 800 USD/kW = 80.000 ribu USD
    assert r.series("pembangunan", "kapasitas")[2025] == pytest.approx(100)
    assert r.series("biaya", "investasi")[2025] == pytest.approx(80_000)


# ---- D-05 Antartahun --------------------------------------------------------

def _demand(b, value, unit="TJ", way=None, scenario=BASE):
    v = b.set((FLOW, "Uap", "permintaan"), value, unit, way=way, scenario=scenario)
    return v, lambda s=scenario: View(b, s).series((FLOW, "Uap", "permintaan"))


def test_d05_interpolasi():
    b = tiny()
    _, get = _demand(b, {2025: 100, 2035: 200})
    s = get()
    assert (s[2020], s[2025], s[2030], s[2035], s[2050]) == (100, 100, 150, 200, 200)


def test_d05_pertumbuhan():
    b = tiny()
    v, get = _demand(b, {2020: 80, 2025: 100}, way="pertumbuhan")
    v.number = 5.0
    s = get()
    assert s[2022] == pytest.approx(88)
    assert s[2027] == pytest.approx(110.25)


def test_d05_rumus_dari_asumsi():
    b = tiny()
    b.set((ASSUMPTION, "PDB", "nilai"), {2025: 10, 2050: 35})
    b.set((ASSUMPTION, "Elastisitas", "nilai"), "[PDB] / 10")
    _, get = _demand(b, "100 * [Elastisitas] + max(0, tahun - 2049) * 2^3")
    s = get()
    assert s[2025] == 100 and s[2050] == pytest.approx(358)


def test_d05_rumus_untuk_pabrik_tua_memakai_tahun_data_pertama():
    b = tiny()
    b.set((TECH, "Ketel", "kapasitas awal", 1990), 5, "TJ")
    b.set((TECH, "Ketel", "pemakaian", "Batu bara"), "1.3 - (tahun - 2020) / 100", "GJ/GJ")
    s = View(b, BASE).series((TECH, "Ketel", "pemakaian", "Batu bara"))
    assert (s[1990], s[2020], s[2030]) == (pytest.approx(1.3 / 25.8), pytest.approx(1.3 / 25.8), pytest.approx(1.2 / 25.8))


@pytest.mark.parametrize("text, words", [
    ("[Tidak ada] * 2", "Tidak ada"), ("PDB * 2", "kurung siku"), ("0,5 * 2", "titik"), ("1 / (tahun - tahun)", "nol"),
    ("__import__('os').getcwd()", "tidak didukung"), ("(1).__class__", "tidak didukung"), ("2 +", "tidak bisa dibaca"),
    ("[A]", "dirinya sendiri"), ("9^9^9^9", "terlalu besar"), ("(0-1)^0.5", "tidak menghasilkan angka"),
])
def test_d05_rumus_salah_dijelaskan(text, words):
    b = tiny()
    b.set((ASSUMPTION, "A", "nilai"), "[B]")
    b.set((ASSUMPTION, "B", "nilai"), "[A]")
    _demand(b, text)
    assert any(words in p.text and p.addr.var in ("permintaan", "nilai") for p in wrong(b)), wrong(b)


def test_d05_sisanya_mengisi_sampai_100_persen():
    b = cement_book()
    p, plan, _ = View(b, "Rencana analis").build()
    for y in p.years:
        for sh in (*plan.shares.values(), *plan.mixes.values()):
            assert sum(s[y] for s in sh.values()) == pytest.approx(1, abs=1e-12)
    assert plan.shares["Klinker"]["Kiln efisien"][2050] == pytest.approx(0.5)


@pytest.mark.parametrize("text, decimal, want", [
    ("0,52", None, 0.52), ("0.125", None, 0.125), ("1.234,5", None, 1234.5), ("1,234.5", None, 1234.5), ("12,5", None, 12.5),
    ("1.234", ".", 1.234), ("1,234", ",", 1.234), ("-3", None, -3), ("1e-3", ".", 0.001), ("1234", ",", 1234),
    ("1.234", None, None), ("1,234", None, None), ("1.234", ",", None), ("abc", None, None), ("1,5", ".", None),
])
def test_angka_teks_tidak_ditebak(text, decimal, want):
    if want is None:
        with pytest.raises(SeriesError):
            parse_number(text, decimal)
    else:
        assert parse_number(text, decimal) == want


# ---- D-06, D-07 Sumber dan pemeriksaan ---------------------------------------

def test_d06_daftar_data_tanpa_sumber():
    b = tiny()
    n = len(b.without_source())
    assert n == 5
    b.set((FLOW, "Uap", "permintaan"), 100, "TJ", source="Catatan produksi")
    assert len(b.without_source()) == n - 1
    assert cement_book().without_source() == []


def test_d07_setiap_masalah_menunjuk_letaknya():
    b = tiny()
    b.set((FLOW, "Uap", "permintaan"), 100, "USD")
    b.set((TECH, "Ketel", "tingkat penangkapan"), 120, "%")
    b.set((TECH, "Ketel", "umur"), 12.5, "tahun")
    b.set((TECH, "Ketel", "boleh dibangun"), "mungkin")
    del b.cells[BASE][Addr(FLOW, "Batu bara", "harga")]
    got = {p.addr.var for p in wrong(b)}
    assert got >= {"permintaan", "tingkat penangkapan", "umur", "boleh dibangun", "harga"}
    assert all(p.addr for p in b.check(BASE))
    with pytest.raises(DataError) as e:
        b.run(BASE)
    assert e.value.details


def test_d07_nilai_bawaan_diberitahukan():
    looks = {(p.addr.name, p.addr.var) for p in tiny().check(BASE) if p.level == LOOK}
    assert {("Ketel", "biaya operasi"), ("Ketel", "umur")} <= looks


def test_d07_pangsa_tidak_100_persen():
    b = cement_book()
    b.set((FLOW, "Semen", "pangsa", "Semen klinker tinggi"), 80, "%")
    bad = wrong(b, "Rencana analis")
    assert any("harus 100%" in p.text and p.addr.var == "pangsa" for p in bad)


def test_d07_letak_salah_disebut():
    b = tiny()
    for a, words in (((TECH, "Kettle", "umur"), "belum ada"), ((TECH, "Ketel", "umurr"), "tidak ada untuk"),
                     ((TECH, "Ketel", "pemakaian"), "Rincian"), ((FLOW, "Uap", "pangsa", "Batu bara"), "bukan pemasok"),
                     ((TECH, "Ketel", "kapasitas awal", 2030), "sesudah tahun dasar")):
        c = tiny()
        c.set(a, 1, "tahun")
        assert any(words in p.text for p in wrong(c)), (a, wrong(c))
    assert not wrong(b)


# ---- D-09, D-10 Tahun --------------------------------------------------------

@pytest.mark.parametrize("base, end", [(2015, 2030), (2025, 2026), (2030, 2070)])
def test_d09_tahun_dasar_bebas_dan_industri_bebas(base, end):
    b = tiny(first_year=base - 3, base_year=base, start_year=base + 1, end_year=end)
    r = b.run(BASE)
    assert list(r.series("emisi_total", "scope1")) == list(range(base, end + 1))


def test_d09_urutan_tahun_salah_ditolak():
    assert "Urutan tahun" in wrong(tiny(first_year=2026, base_year=2025))[0].text
    assert "mulai skenario" in wrong(tiny(start_year=2025))[0].text


def test_d10_semua_skenario_memakai_historis_yang_sama():
    b = tiny()
    b.start_year = 2027
    _demand(b, {2020: 70, 2024: 90, 2026: 110, 2050: 150})
    b.add_scenario("Tinggi")
    _demand(b, {2020: 1, 2030: 200}, scenario="Tinggi")
    base, high = (View(b, s).series((FLOW, "Uap", "permintaan")) for s in (BASE, "Tinggi"))
    assert [base[y] for y in range(2020, 2027)] == [high[y] for y in range(2020, 2027)]
    assert high[2024] == 90 and high[2030] == 200
    assert b.run("Tinggi").series("neraca", "permintaan", aliran="Uap")[2026] == 110


def test_d10_skenario_melanjutkan_nilai_historis_terakhir():
    b = tiny()
    b.start_year = 2027
    _demand(b, {2020: 70, 2026: 100})
    b.add_scenario("Naik")
    _demand(b, {2036: 200}, scenario="Naik")
    s = View(b, "Naik").series((FLOW, "Uap", "permintaan"))
    assert (s[2026], s[2027], s[2031], s[2036]) == (100, 110, 150, 200)
    v, get = _demand(b, {}, scenario="Naik", way="pertumbuhan")
    v.number = 10.0
    assert get()[2028] == pytest.approx(121)


def test_d10_batas_hanya_berlaku_sejak_skenario_mulai():
    b = tiny()
    b.limits = [LimitInfo("Batas CO2", "emisi")]
    b.add_scenario("Ketat")
    b.set((LIMIT, "Batas CO2", "maksimum"), 5, "kt CO2", scenario="Ketat")
    assert b.run(BASE).feasible
    bad = b.run("Ketat").violations
    assert min(v["tahun"] for v in bad) == 2026


def test_d10_data_yang_hanya_ada_di_skenario_diminta_di_data_dasar():
    b = tiny()
    b.flows.append(FlowInfo("Hidrogen", "energi", "TJ"))
    b.set((TECH, "Ketel", "pemakaian", "Hidrogen"), 0.1, "GJ/GJ")
    b.add_scenario("H2")
    b.set((FLOW, "Hidrogen", "harga"), 30, "USD/GJ", scenario="H2")
    assert any("Data dasar" in p.text for p in wrong(b, "H2"))


# ---- D-11 Bahan bakar -------------------------------------------------------

def test_d11_proyek_kosong_sudah_berisi_bahan_bakar():
    b = Book()
    assert len(b.fuels) > 25
    coal = next(f for f in b.fuels if f.name == "Batu bara bituminus")
    assert (coal.heat, coal.ef_fossil) == (25.8, 0.0946) and "IPCC 2006" in coal.source
    assert all(f.source for f in b.fuels)


def test_d11_bahan_bakar_bisa_diubah():
    b = tiny()
    a = (FLOW, "Batu bara", "faktor emisi fosil")
    assert b.find(BASE, a)[1] == FUELS
    assert b.run(BASE).series("emisi_total", "scope1")[2025] == pytest.approx(125 * 0.0946)
    next(f for f in b.fuels if f.name == "Batu bara bituminus").ef_fossil = 0.1
    assert b.run(BASE).series("emisi_total", "scope1")[2025] == pytest.approx(12.5)
    b.set(a, 0.09, "t CO2/GJ")
    assert b.find(BASE, a)[1] == BASE
    assert b.run(BASE).series("emisi_total", "scope1")[2025] == pytest.approx(11.25)


def test_d11_faktor_yang_tidak_ada_di_sumber_diberitahukan():
    b = tiny()
    b.flows[1].fuel = "Arang"
    assert any("biogenik belum ada" in p.text for p in b.check(BASE))


def test_nilai_bawaan_berasal_dari_nilai_bawaan():
    b = tiny()
    assert b.find(BASE, (TECH, "Ketel", "umur"))[1] == DEFAULT
    assert b.find(BASE, (PROJECT, "", "harga karbon"))[1] == DEFAULT
