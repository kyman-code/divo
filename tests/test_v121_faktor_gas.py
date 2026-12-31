"""v1.2.1: faktor CH4 dan N2O pembakaran bawaan, dari IPCC 2006 Jilid 2 Bab 2 Tabel 2.3.

Angka di bawah diketik ulang dari tabel itu (industri manufaktur dan konstruksi, kg per TJ, nilai kalor bersih).
"""
from dataclasses import replace

import pytest

from divo import store
from divo.bahasa import source
from divo.book import BASE, Book, FlowInfo
from divo.examples import english_fuel
from divo.fuels import GRK, blend, esdm_fuels, ipcc_fuels, switch
from divo.schema import FLOW, PROJECT

CAIR, GAS, BATU_BARA, LIMBAH, ARANG, GAMBUT = (3, 0.6), (1, 0.1), (10, 1.5), (30, 4), (200, 4), (2, 1.5)
IPCC = {
    "Antrasit": BATU_BARA, "Batu bara kokas": BATU_BARA, "Batu bara bituminus": BATU_BARA, "Batu bara subbituminus": BATU_BARA,
    "Lignit": BATU_BARA, "Briket batu bara": BATU_BARA, "Kokas": BATU_BARA, "Ter batu bara": BATU_BARA, "Gambut": GAMBUT,
    "Gas oven kokas": GAS, "Gas tanur tinggi": GAS, "Gas tanur oksigen": GAS, "Gas alam": GAS, "Gas kilang": GAS, "LPG": GAS, "Etana": GAS,
    "Minyak mentah": CAIR, "Bensin": CAIR, "Minyak tanah": CAIR, "Solar": CAIR, "Minyak bakar": CAIR, "Nafta": CAIR, "Kokas minyak bumi": CAIR,
    "Minyak bekas": LIMBAH, "Limbah industri": LIMBAH, "Kayu dan limbah kayu": LIMBAH, "Biomassa padat lain": LIMBAH, "Arang": ARANG,
    "Biodiesel": CAIR, "Bioetanol": CAIR, "Biogas": GAS}
INDONESIA = {
    **{n: CAIR for n in ("Bensin RON 98", "Bensin RON 92", "Bensin RON 90", "Bensin RON 88", "Avtur", "Minyak tanah", "Solar CN 53", "Solar CN 51",
                         "Solar CN 48", "Minyak diesel", "Minyak bakar")},
    **{n: GAS for n in ("LPG", "LGV", "Gas alam", "LNG")},
    **{f"Batu bara Indonesia {n}": BATU_BARA for n in ("kalori rendah", "kalori sedang", "kalori tinggi", "kalori sangat tinggi", "rata-rata")},
    **{n: LIMBAH for n in ("Cangkang sawit", "Sekam padi", "Serbuk gergaji", "RDF", "Ban bekas", "Lumpur")}}


@pytest.mark.parametrize("set_, expected", [(ipcc_fuels, IPCC), (esdm_fuels, IPCC | INDONESIA)])
def test_setiap_bahan_bakar_bawaan_memuat_ch4_dan_n2o_tabel_2_3(set_, expected):
    fuels = set_()
    assert {f.name: (f.ef_ch4, f.ef_n2o) for f in fuels} == {f.name: expected[f.name] for f in fuels}
    assert all("Tabel 2.3" in f.ghg_source for f in fuels)


def test_angka_co2_dan_sumbernya_tidak_ikut_berubah():
    solar = next(f for f in esdm_fuels() if f.name == "Solar CN 48")
    assert (solar.heat, solar.ef_fossil, solar.ef_bio) == (43.27, 0.07328, None) and "ESDM" in solar.source


def test_cabang_aliran_mengambil_faktor_dan_sumber_dari_daftar():
    b = Book()
    b.fuels = esdm_fuels()
    b.flows = [FlowInfo("Uap", "GJ", "energi", "Gas alam")]
    for var, value in (("faktor emisi CH4", 1), ("faktor emisi N2O", 0.1)):
        v, origin = b.find(BASE, (FLOW, "Uap", var))
        assert v.number == value and "Tabel 2.3" in v.source and origin != "Nilai bawaan"


def test_biosolar_otomatis_memuat_ch4_dan_n2o():
    by = {f.name: f for f in esdm_fuels()}
    b40 = blend(40, by["Solar CN 48"], by["Biodiesel"])
    assert (b40.ef_ch4, b40.ef_n2o) == (3.0, 0.6) and "Tabel 2.3" in b40.ghg_source


def lama(name):
    """Bahan bakar seperti tersimpan di proyek v1.2.0: belum ada CH4 dan N2O."""
    return [replace(f, ef_ch4=None, ef_n2o=None, ghg_source="") for f in {"esdm": esdm_fuels, "ipcc": ipcc_fuels}[name]()]


def test_pindah_set_memberi_faktor_ke_proyek_lama():
    baru = {f.name: f for f in switch(lama("esdm"), "esdm", {"Gas alam"})}
    assert (baru["Gas alam"].ef_ch4, baru["Gas alam"].ef_n2o) == (1, 0.1)
    assert len(baru) == len(esdm_fuels())


@pytest.mark.parametrize("sebelum", [lama("esdm"), esdm_fuels()])
def test_ch4_isian_sendiri_bertahan_saat_pindah_set(sebelum):
    gas = next(f for f in sebelum if f.name == "Gas alam")
    gas.ef_ch4, gas.ghg_source = 7.5, "Hasil uji pabrik"
    for name in ("esdm", "ipcc"):
        f = next(f for f in switch(sebelum, name, {"Gas alam"}) if f.name == "Gas alam")
        assert (f.ef_ch4, f.ghg_source) == (7.5, "Hasil uji pabrik")


def test_proyek_bahasa_inggris_menulis_sumbernya_dalam_bahasa_inggris():
    gas = english_fuel(next(f for f in esdm_fuels() if f.name == "Gas alam"))
    assert gas.ghg_source == "IPCC 2006 Vol. 2 Ch. 2 Table 2.3 (manufacturing industries and construction)"
    assert source(gas.ghg_source) == GRK


def test_ch4_bawaan_dalam_bahasa_inggris_bukan_isian_pengguna():
    baru = switch([english_fuel(f) for f in esdm_fuels()], "esdm", set(), english_fuel)
    assert len(baru) == len(esdm_fuels())


@pytest.mark.parametrize("bahasa", [lambda f: f, english_fuel])
def test_ch4_bawaan_hanya_membuat_hasil_usang_bila_cakupan_co2e(bahasa):
    """Proyek CO2 saja: faktor gas tidak memengaruhi hasil, jadi mendapatkannya tidak boleh mengubah sidik jari."""
    for co2e in (False, True):
        b = Book()
        b.fuels = [bahasa(f) for f in lama("esdm")]
        gas = next(f.name for f in b.fuels if (f.ef_fossil, f.heat) == (0.05764, 45.22))
        b.flows = [FlowInfo("Uap", "GJ", "energi", gas)]
        if co2e:
            b.set((PROJECT, "", "cakupan gas"), "CO2e")
        sebelum = store.fingerprint(b, BASE)
        b.fuels = switch(b.fuels, "esdm", {gas}, bahasa)
        assert b.fuels and any(f.ef_ch4 == 1 for f in b.fuels)
        assert (store.fingerprint(b, BASE) != sebelum) == co2e
