"""v1.2 tahap 1: faktor bahan bakar Indonesia, campuran biodiesel, dan pindah set."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

import divo

from divo.book import BASE
from divo.fuels import Fuel, blend, esdm_fuels, ipcc_fuels, switch
from divo.lct import cocok
from divo.sheet import read_workbook, write_workbook

# Disalin dari tabel ESDM (tabel 1, 3, 5): nama, nilai kalor GJ/t, t CO2/TJ
ESDM = [("Bensin RON 98", 44.62, 68.91), ("Bensin RON 92", 44.61, 69.04), ("Bensin RON 90", 44.61, 69.29), ("Bensin RON 88", 44.61, 69.67),
        ("Avtur", 43.81, 72.36), ("Minyak tanah", 43.75, 72.43), ("Solar CN 53", 43.55, 72.85), ("Solar CN 51", 43.43, 72.93),
        ("Solar CN 48", 43.27, 73.28), ("Minyak diesel", 42.63, 74.52), ("Minyak bakar", 40.79, 77.90),
        ("LPG", 46.12, 65.41), ("LGV", 46.29, 64.89), ("Gas alam", 45.22, 57.64), ("LNG", 47.12, 57.27),
        ("Batu bara Indonesia kalori rendah", 14.8, 106.476), ("Batu bara Indonesia kalori sedang", 18.7, 100.575),
        ("Batu bara Indonesia kalori tinggi", 24.1, 94.715), ("Batu bara Indonesia kalori sangat tinggi", 28.5, 95.062),
        ("Batu bara Indonesia rata-rata", 19.8, 99.718)]


def per_nama(daftar):
    return {f.name: f for f in daftar}


@pytest.mark.parametrize("nama, kalor, ef", ESDM)
def test_angka_sama_dengan_tabel_esdm(nama, kalor, ef):
    f = per_nama(esdm_fuels())[nama]
    assert (f.heat, f.ef_fossil) == (kalor, pytest.approx(ef / 1000, abs=1e-9)) and "ESDM" in f.source


def test_set_indonesia_lengkap_tanpa_nama_ganda():
    daftar = esdm_fuels()
    nama = [f.name for f in daftar]
    assert len(nama) == len(set(nama)) and all(f.source for f in daftar)
    assert not {"Bensin", "Solar"} & set(nama)                       # digantikan jenis per RON dan CN
    assert {"Antrasit", "Kokas", "Arang", "Cangkang sawit", "Sekam padi", "Serbuk gergaji", "RDF", "Ban bekas", "Lumpur"} <= set(nama)


@pytest.mark.parametrize("nama, kalor, bio", [
    ("Kayu dan limbah kayu", 15.6, 112), ("Serbuk gergaji", 15.6, 112), ("Biomassa padat lain", 11.6, 100),
    ("Cangkang sawit", 11.6, 100), ("Sekam padi", 11.6, 100), ("Biodiesel", 27.0, 70.8), ("Biogas", 50.4, 54.6)])
def test_co2_biogenik_dari_pedoman_esdm(nama, kalor, bio):
    f = per_nama(esdm_fuels())[nama]
    assert (f.heat, f.ef_fossil, f.ef_bio) == (kalor, 0.0, pytest.approx(bio / 1000, abs=1e-9))


@pytest.mark.parametrize("nama", ["RDF", "Ban bekas", "Lumpur"])
def test_tanpa_sumber_dibiarkan_kosong(nama):
    f = per_nama(esdm_fuels())[nama]
    assert (f.heat, f.ef_fossil, f.ef_bio) == (None, None, None) and f.source


def test_set_ipcc_tidak_berubah():
    f = per_nama(ipcc_fuels())
    assert len(f) == 31 and (f["Solar"].heat, f["Solar"].ef_fossil) == (43.0, 0.0741)


# ---- Campuran biodiesel -----------------------------------------------------

def solar48():
    return per_nama(esdm_fuels())["Solar CN 48"]


def test_b40_cocok_dengan_hitungan_tangan():
    b = blend(40, solar48())
    porsi = 0.4 * 119550 / (0.4 * 119550 + 0.6 * 128488)             # porsi energi biodiesel
    assert porsi == pytest.approx(0.382827, abs=1e-6)
    assert b.name == "Biosolar B40"
    assert b.ef_fossil == 0.04523 == pytest.approx((1 - porsi) * 0.07328, abs=5e-6)
    assert b.ef_bio == 0.0271 == pytest.approx(porsi * 0.0708, abs=5e-6)
    solar_per_m3 = 43.27 * 0.8375
    assert b.heat == 41.42 == pytest.approx(solar_per_m3 * (0.6 + 0.4 * 119550 / 128488) / (0.6 * 0.8375 + 0.4 * 0.870), abs=5e-3)
    assert "B40" in b.name and "SNI" in b.source


def test_b100_memakai_massa_jenis_biodiesel_dan_tanpa_co2_fosil():
    b = blend(100, solar48())
    assert b.ef_fossil == 0 and b.ef_bio == pytest.approx(0.0708)


def test_persen_pecahan_masuk_nama():
    assert blend(7.5, solar48()).name == "Biosolar B7.5"


@pytest.mark.parametrize("persen", [0, -5, 101, float("nan"), float("inf")])
def test_persen_di_luar_batas_ditolak(persen):
    with pytest.raises(ValueError):
        blend(persen, solar48())


def test_dasar_tanpa_angka_ditolak():
    with pytest.raises(ValueError):
        blend(40, Fuel("Kosong", None, None, None, ""))


# ---- Pindah set -------------------------------------------------------------

def test_pindah_set_mempertahankan_yang_dipakai_diubah_dan_buatan_sendiri():
    lama = ipcc_fuels()
    per_nama(lama)["Antrasit"].ef_fossil = 0.1                       # diubah pengguna
    per_nama(lama)["Gas alam"].heat = 47.0                           # diubah pengguna, ada juga di set ESDM
    lama.append(Fuel("Gas sendiri", 40.0, 0.05, None, "hasil uji lab"))
    baru = per_nama(switch(lama, "esdm", {"Solar"}))
    assert baru["Solar"].ef_fossil == 0.0741                         # masih dipakai aliran
    assert baru["Antrasit"].ef_fossil == 0.1 and baru["Gas alam"].heat == 47.0
    assert "Gas sendiri" in baru and "Solar CN 48" in baru
    assert "Bensin" not in baru                                      # bawaan lama yang tidak dipakai


def test_pindah_set_bolak_balik_tidak_menggandakan():
    daftar = switch(switch(switch(ipcc_fuels(), "esdm", set()), "ipcc", set()), "esdm", set())
    assert [f.name for f in daftar] == [f.name for f in esdm_fuels()]
    assert per_nama(daftar)["Gas alam"].ef_fossil == pytest.approx(0.05764)


def test_pindah_set_tidak_dikenal_ditolak():
    with pytest.raises(KeyError):
        switch(ipcc_fuels(), "lain", set())


# ---- Lewat aplikasi ---------------------------------------------------------

from divo.app.objects import EditError          # noqa: E402
from divo.app.server import Api                 # noqa: E402
from divo.app.session import Session            # noqa: E402
from test_d_data import tiny                   # noqa: E402


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "proyek"))
    monkeypatch.setenv("DIVO_TANPA_DIALOG", "1")
    a = Api(Session())
    yield a
    a.s.cancel()
    a.s.stopped.set()


def bahan(api):
    return per_nama(api.s.book.fuels)


def test_proyek_baru_memakai_set_indonesia(api):
    api.new(name="Uji")
    assert "Solar CN 48" in bahan(api) and "Solar" not in bahan(api)


def test_contoh_bawaan_tetap_ipcc(api):
    api.example()
    assert "Solar" in bahan(api) and "Solar CN 48" not in bahan(api)


def test_pindah_set_dan_urungkan(api):
    api.example()
    api.fuel_set("esdm")
    assert "Solar CN 48" in bahan(api)
    api.undo()
    assert "Solar CN 48" not in bahan(api)


def test_tambah_campuran_lewat_aplikasi(api):
    api.new(name="Uji")
    assert api.fuel_blend("40", "Solar CN 48")["name"] == "Biosolar B40"
    assert bahan(api)["Biosolar B40"].ef_bio == 0.0271


@pytest.mark.parametrize("persen", ["", "nol", "0", "140"])
def test_persen_salah_ditolak_dengan_pesan(api, persen):
    api.new(name="Uji")
    with pytest.raises(EditError):
        api.fuel_blend(persen, "Solar CN 48")


def test_campuran_dua_kali_dan_dasar_salah_ditolak(api):
    api.new(name="Uji")
    api.fuel_blend("35", "Solar CN 48")
    with pytest.raises(EditError):
        api.fuel_blend("35", "Solar CN 48")
    with pytest.raises(EditError):
        api.fuel_blend("35", "Antrasit tidak ada")
    with pytest.raises(EditError):
        api.fuel_set("lain")


def test_proyek_english_tetap_english(api):
    api.s.settings.data["bahasa"] = "en"
    api.new(name="Test")
    nama = bahan(api)
    assert "Natural gas" in nama and "Gas oil CN 48" in nama and "Gas alam" not in nama
    assert "national" in nama["Natural gas"].source
    api.fuel_set("ipcc")
    assert "Gas alam" not in bahan(api) and bahan(api)["Natural gas"].ef_fossil == pytest.approx(0.0561)
    api.fuel_set("esdm")
    assert len(api.s.book.fuels) == len(esdm_fuels())
    assert api.fuel_blend("40", "Gas oil CN 48")["name"] == "Biodiesel blend B40"


def test_bahan_bakar_tanpa_angka_diperingatkan():
    b = tiny()
    b.fuels = esdm_fuels()
    next(f for f in b.flows if f.name == "Batu bara").fuel = "RDF"
    assert any(p.addr and p.addr.name == "Batu bara" and "Faktor emisi belum diisi" in str(p.text) for p in b.check(BASE))


# ---- Excel dan baris perintah -----------------------------------------------

def test_daftar_indonesia_bolak_balik_excel(api, tmp_path):
    api.new(name="Uji")
    api.fuel_blend("35", "Solar CN 48")
    write_workbook(api.s.book, tmp_path / "a.xlsx")
    got = {f.name: f for f in read_workbook(tmp_path / "a.xlsx").book.fuels}
    assert got.keys() == bahan(api).keys()
    assert got["Biosolar B35"].ef_fossil == pytest.approx(bahan(api)["Biosolar B35"].ef_fossil) and got["RDF"].ef_fossil is None


@pytest.mark.parametrize("lang, nama", [("id", "Solar CN 48"), ("en", "Gas oil CN 48")])
def test_proyek_baru_dari_baris_perintah_memakai_set_indonesia(tmp_path, lang, nama):
    path = tmp_path / "baru.xlsx"
    env = os.environ | dict(PYTHONPATH=str(Path(divo.__file__).parents[1]), PYTHONIOENCODING="utf-8", DIVO_DATA=str(tmp_path / "data"))
    subprocess.run([sys.executable, "-m", "divo", "--bahasa", lang, "baru", str(path)], env=env, check=True, capture_output=True)
    assert nama in {f.name for f in read_workbook(path).book.fuels}


@pytest.mark.parametrize("peran, nama", [("gas", "Gas alam"), ("biomassa", "Kayu dan limbah kayu")])
def test_lct_tetap_memilih_bahan_bakar_yang_wajar(peran, nama):
    assert next(f.name for f in esdm_fuels() if cocok(peran, f.name)) == nama
