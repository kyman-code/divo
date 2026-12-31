"""v1.2 tahap 2: gas rumah kaca selain CO2 dan hasil dalam CO2e."""
import sqlite3
from contextlib import closing
from dataclasses import replace

import pytest

from divo import analysis as an
from divo import gases, store, variables
from divo.app import objects, results, table
from divo.app.outcome import Outcome
from divo.app.report import compose
from divo.app.server import Api, Session
from divo.book import BASE, LOOK, WRONG, Book, FlowInfo, LimitInfo, TechInfo, UserVar, View
from divo.example_book import cement_book
from divo.fuels import Fuel, blend
from divo.model import EmissionLimit, Flow, Mix, Project, Technology
from divo.run import optimize
from divo.schema import FLOW, LIMIT, PROJECT, TECH
from divo.sheet import read_workbook, write_workbook
from divo.units import Slot, factor


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "proyek"))
    monkeypatch.setenv("DIVO_TANPA_DIALOG", "1")
    a = Api(Session())
    a.new(name="Uji")
    yield a
    a.s.cancel()
    a.s.stopped.set()


# ---- Gas dan GWP ------------------------------------------------------------

@pytest.mark.parametrize("edisi, ch4, n2o, sf6, cf4", [("AR4", 25, 298, 22800, 7390), ("AR5", 28, 265, 23500, 6630), ("AR6", 27.0, 273, 24300, 7380)])
def test_gwp_sama_dengan_tabel_ghg_protocol(edisi, ch4, n2o, sf6, cf4):
    g = gases.GWP[edisi]
    assert (g["CH4"], g["N2O"], g["SF6"], g["CF4"]) == (ch4, n2o, sf6, cf4)


def test_setiap_edisi_memuat_semua_gas_dan_setiap_gas_punya_kelompok():
    for edisi, nilai in gases.GWP.items():
        assert set(nilai) == set(gases.GASES), edisi
    assert set(gases.GROUP) == set(gases.GASES) and set(gases.GROUP.values()) == set(gases.GROUPS)
    assert gases.GWP["AR5"]["HFC-134a"] == 1300 and gases.GWP["AR6"]["C2F6"] == 12400


# ---- Mesin ------------------------------------------------------------------
# Ketel uap gas, 1000 GJ setahun. CO2 = 56,1 t; CH4 = 1 kg/TJ -> 1 kg; N2O = 0,1 kg/TJ -> 0,1 kg; N2O proses 20 kg.
# CO2e AR5 = 56,1 t + (1 x 28 + 20,1 x 265) kg = 61,4545 t = 0,0614545 kt.

CO2_KT, CO2E_KT = 0.0561, 0.0614545
SEMEN_1_1 = "09a5d271f86f213e7f6cb78bf6d6d067027eb73bca340683b84905e54f4d76bf"      # sidik jari proyek semen di Divo 1.1.0


def ketel(tech=None, gas=None, limits=(), bersih=None, **project):
    flows = [Flow("Uap", "GJ", "produk", demand=1000.0),
             Flow("Gas", "GJ", "energi", price=5.0, **(gas or dict(ef_fossil=0.0561e-3, ef_ch4=0.001, ef_n2o=0.0001)))]
    tech = dict(inputs={"Gas": 1.0}) | (dict(gases={"N2O": 0.02}) if tech is None else tech)
    techs = [Technology("Ketel", "Utilitas", "Uap", {"Uap": 1.0}, existing={2025: 1000.0}, **tech)]
    if bersih:                                       # pilihan lebih mahal tanpa emisi sama sekali
        techs.append(Technology("Ketel listrik", "Utilitas", "Uap", {"Uap": 1.0}, invest=float(bersih if bersih is not True else 100.0)))
    return Project("Ketel", 2025, 2026, flows, techs, list(limits), currency="ribu USD", emission_unit="kt CO2", **project)


def satu(r, table="emisi_total", column="scope1", **where):
    return r.series(table, column, **where)[2025]


def test_co2e_sama_dengan_hitung_tangan():
    r = optimize(ketel(ghg="co2e"))
    assert satu(r) == pytest.approx(CO2_KT) and satu(r, column="scope1_co2e") == pytest.approx(CO2E_KT)
    assert satu(r, "emisi", "co2e") == pytest.approx(CO2E_KT)
    assert satu(r, "emisi_gas", "massa_t", gas="CH4") == pytest.approx(0.001)
    assert satu(r, "emisi_gas", "massa_t", gas="N2O") == pytest.approx(0.0201)
    assert satu(r, "emisi_gas", "co2e", gas="N2O") == pytest.approx(20.1 * 265 / 1e6)


def test_proyek_co2_saja_tidak_berubah():
    r = optimize(ketel())
    assert satu(r) == pytest.approx(CO2_KT) and not r.tables["emisi_gas"]
    assert all("co2e" not in row for row in r.tables["emisi"]) and all("scope1_co2e" not in row for row in r.tables["emisi_total"])
    polos = optimize(ketel(tech={}, gas=dict(ef_fossil=0.0561e-3)))
    assert r.tables["biaya"] == polos.tables["biaya"] and r.tables["emisi_total"] == polos.tables["emisi_total"]


@pytest.mark.parametrize("edisi, co2e", [("AR4", 56.1e-3 + (25 + 20.1 * 298) * 1e-6), ("AR6", 56.1e-3 + (27 + 20.1 * 273) * 1e-6)])
def test_edisi_gwp_bisa_diganti(edisi, co2e):
    assert satu(optimize(ketel(ghg="co2e", gwp=edisi)), column="scope1_co2e") == pytest.approx(co2e)


def test_faktor_per_teknologi_menggantikan_faktor_bahan_bakar():
    r = optimize(ketel(tech=dict(ch4={"Gas": 0.005}, n2o={"Gas": 0.0}), ghg="co2e"))
    assert satu(r, "emisi_gas", "massa_t", gas="CH4") == pytest.approx(0.005)
    assert satu(r, column="scope1_co2e") == pytest.approx(CO2_KT + 5 * 28e-6) and satu(r, "emisi_gas", "massa_t", gas="N2O") == 0.0


def test_biomassa_tetap_menghitung_ch4_dan_n2o():
    r = optimize(ketel(tech={}, gas=dict(ef_fossil=0.0, ef_bio=0.112e-3, ef_ch4=0.03, ef_n2o=0.004), ghg="co2e"))
    assert satu(r) == 0.0 and satu(r, column="co2_biogenik") == pytest.approx(0.112)
    assert satu(r, column="scope1_co2e") == pytest.approx((30 * 28 + 4 * 265) / 1e6)


def test_penangkapan_hanya_untuk_co2():
    r = optimize(ketel(tech=dict(capture=0.9, gases={"N2O": 0.02}), ghg="co2e"))
    assert satu(r) == pytest.approx(CO2_KT / 10) and satu(r, column="scope1_co2e") - satu(r) == pytest.approx(CO2E_KT - CO2_KT)


def test_bahan_bakar_campuran_ikut_dihitung():
    p = ketel(tech=dict(mixes=[Mix("panas", 1.0, {"Gas": 1.0})], inputs={}), ghg="co2e")
    assert satu(optimize(p), column="scope1_co2e") == pytest.approx(CO2E_KT - 20 * 265e-6)


@pytest.mark.parametrize("cakupan, listrik", [("co2", 0.0), ("co2e", 1.0 - 0.060 / CO2E_KT)])
def test_batas_emisi_memilih_co2_atau_co2e(cakupan, listrik):
    r = optimize(ketel(bersih=True, limits=[EmissionLimit("Batas", 0.060, gas=cakupan)], ghg="co2e"))
    assert satu(r, "aktivitas", "aktivitas", teknologi="Ketel listrik") == pytest.approx(1000 * listrik, abs=1e-4)


@pytest.mark.parametrize("cakupan, kena", [("co2", CO2_KT), ("co2e", CO2E_KT)])
def test_harga_karbon_memilih_co2_atau_co2e(cakupan, kena):
    r = optimize(ketel(carbon_price=10.0, carbon_gas=cakupan, ghg="co2e"))
    assert satu(r, "biaya", "pajak_karbon") == pytest.approx(10.0 * kena)


def test_harga_karbon_co2e_mengubah_pilihan_teknologi():
    harga = 30000.0      # per kt; ketel listrik lebih murah hanya bila gas selain CO2 ikut dikenai
    pakai = {c: satu(optimize(ketel(bersih=57.5, carbon_price=harga, carbon_gas=c, ghg="co2e")), "aktivitas", "aktivitas", teknologi="Ketel listrik")
             for c in ("co2", "co2e")}
    assert pakai["co2"] == pytest.approx(0.0) and pakai["co2e"] == pytest.approx(1000.0)


# ---- Masukan, satuan, dan berkas ---------------------------------------------

def uap_gas(cakupan="CO2e", **fuel):
    """Ketel gas 1000 GJ lewat jalur masukan biasa; CH4 dan N2O turun dari daftar bahan bakar."""
    b = Book("Uap")
    b.fuels = [Fuel("Gas uji", 48.0, 0.0561, **({"ef_ch4": 1.0, "ef_n2o": 0.1} | fuel))]
    b.flows = [FlowInfo("Uap", "produk", "GJ"), FlowInfo("Gas", "energi", "GJ", "Gas uji")]
    b.techs = [TechInfo("Ketel", "Utilitas", "Uap")]
    b.set((FLOW, "Uap", "permintaan"), 1000, "GJ")
    b.set((FLOW, "Gas", "harga"), 5, "USD/GJ")
    b.set((TECH, "Ketel", "pemakaian", "Gas"), 1, "GJ/GJ")
    b.set((TECH, "Ketel", "kapasitas awal", b.base_year), 1000, "GJ")
    if cakupan:
        b.set((PROJECT, "", "cakupan gas"), cakupan)
    return b


def tahun(r, table, column, **where):
    return r.series(table, column, **where)[2030]


def pesan(b, level):
    return [str(p.text) for p in b.check(BASE) if p.level == level]


def test_faktor_turun_dari_daftar_bahan_bakar():
    r = uap_gas().run(BASE)
    assert tahun(r, "emisi_total", "scope1_co2e") == pytest.approx(0.0561 + (28 + 0.1 * 265) * 1e-6)


def test_tanpa_pilihan_co2e_hasil_tetap_co2():
    r = uap_gas(None).run(BASE)
    assert "scope1_co2e" not in r.tables["emisi_total"][0] and tahun(r, "emisi_total", "scope1") == pytest.approx(0.0561)


def test_isian_gas_proses_dan_faktor_per_teknologi():
    b = uap_gas()
    b.set((TECH, "Ketel", "gas proses", "N2O"), 0.02, "kg N2O/GJ")
    b.set((TECH, "Ketel", "gas proses", "HFC-134a"), 0.001, "kg/GJ")
    b.set((TECH, "Ketel", "faktor CH4 pembakaran", "Gas"), 5, "kg CH4/TJ")
    b.set((PROJECT, "", "edisi GWP"), "AR6")
    r = b.run(BASE)
    assert tahun(r, "emisi_gas", "massa_t", gas="N2O") == pytest.approx((0.1 + 20) / 1000)
    assert tahun(r, "emisi_gas", "massa_t", gas="HFC-134a") == pytest.approx(0.001)
    assert tahun(r, "emisi_gas", "co2e", gas="HFC-134a") == pytest.approx(1 * 1530 / 1e6)
    assert tahun(r, "emisi_gas", "co2e", gas="CH4") == pytest.approx(5 * 27.0 / 1e6)


@pytest.mark.parametrize("text", ["kg CH4/TJ", "kgCH4/TJ", "kg/TJ", "g CH4/GJ"])
def test_satuan_faktor_gas_diterima(text):
    b = uap_gas(ef_ch4=None)
    b.set((FLOW, "Gas", "faktor emisi CH4"), 1, text)
    assert tahun(b.run(BASE), "emisi_gas", "massa_t", gas="CH4") == pytest.approx(0.001)


def test_satuan_gas_yang_salah_ditolak():
    b = uap_gas()
    b.set((FLOW, "Gas", "faktor emisi CH4"), 1, "kg CO2/TJ")
    assert any("CO2" in t and "CH4" in t for t in pesan(b, WRONG))


def test_nama_gas_tidak_dikenal_ditolak():
    b = uap_gas()
    b.set((TECH, "Ketel", "gas proses", "CH 4"), 1, "kg/GJ")
    assert any("CH 4" in t and "HFC-134a" in t for t in pesan(b, WRONG))


def test_bahan_bakar_tanpa_faktor_diperingatkan_dan_dihitung_nol():
    b = uap_gas(ef_ch4=None, ef_n2o=None)
    assert not pesan(b, WRONG) and any("CH4" in t for t in pesan(b, LOOK))
    assert tahun(b.run(BASE), "emisi_total", "scope1_co2e") == pytest.approx(0.0561)
    assert not any("CH4" in t for t in pesan(uap_gas(), LOOK))


def test_pilihan_co2e_tanpa_cakupan_co2e_diperingatkan():
    b = uap_gas(None)
    b.set((PROJECT, "", "gas untuk harga karbon"), "CO2e")
    b.limits = [LimitInfo("Batas", "emisi", gas="co2e")]
    b.set((LIMIT, "Batas", "maksimum"), 1.0, "kt CO2")
    b.set((TECH, "Ketel", "gas proses", "N2O"), 1, "kg/GJ")
    text = " ".join(pesan(b, LOOK)).casefold()
    assert "batas batas" in text and "harga karbon" in text and "gas proses" in text and not pesan(b, WRONG)


def test_simpan_dan_buka_mempertahankan_isian_gas(tmp_path):
    b = uap_gas()
    b.set((TECH, "Ketel", "gas proses", "N2O"), 0.02, "kg/GJ")
    b.limits = [LimitInfo("Batas", "emisi", gas="co2e")]
    store.save(b, tmp_path / "uap.divo")
    c = store.load(tmp_path / "uap.divo")
    assert (c.fuels[0].ef_ch4, c.fuels[0].ef_n2o, c.limits[0].gas) == (1.0, 0.1, "co2e")
    assert store.FORMAT == 6 and store.fingerprint(b, BASE) == store.fingerprint(c, BASE)


def test_berkas_format_lama_disalin_sebelum_ditulis(tmp_path):
    p = tmp_path / "lama.divo"
    store.save(uap_gas(None), p)
    with closing(sqlite3.connect(p)) as db:
        db.execute("PRAGMA user_version = 5")
        db.commit()
    spare = store.save(store.load(p), p)
    assert spare and store.format_of(spare) == 5 and store.format_of(p) == 6


def test_sidik_jari_proyek_tanpa_gas_tidak_berubah():
    """Hasil yang disimpan Divo 1.1 tidak boleh mendadak dianggap usang."""
    b = cement_book()
    assert store.fingerprint(b, BASE) == SEMEN_1_1
    b.limits[0].gas = "co2e"
    assert store.fingerprint(b, BASE) != SEMEN_1_1


@pytest.mark.parametrize("lang", ["id", "en"])
def test_excel_bolak_balik(tmp_path, lang):
    b = uap_gas()
    b.fuels[0].ghg_source = "Sumber uji"
    b.set((TECH, "Ketel", "gas proses", "N2O"), 0.02, "kg/GJ")
    b.limits = [LimitInfo("Batas", "emisi", gas="co2e")]
    b.set((LIMIT, "Batas", "maksimum"), 1.0, "kt CO2")
    write_workbook(b, tmp_path / "uap.xlsx", lang=lang)
    got = read_workbook(tmp_path / "uap.xlsx")
    assert not got.rejected, got.rejected
    f = got.book.fuels[0]
    assert (f.ef_ch4, f.ef_n2o, f.ghg_source, got.book.limits[0].gas) == (1.0, 0.1, "Sumber uji", "co2e")
    assert tahun(got.book.run(BASE), "emisi_total", "scope1_co2e") == pytest.approx(tahun(b.run(BASE), "emisi_total", "scope1_co2e"))


def test_biosolar_mencampur_ch4_dan_n2o_menurut_energi():
    solar = Fuel("Solar", 43.0, 0.0741, ef_ch4=3.0, ef_n2o=0.6)
    bio = Fuel("Biodiesel", 27.0, 0.0, 0.0708, ef_ch4=3.0, ef_n2o=0.6)
    campur = blend(40, solar, bio)
    assert (campur.ef_ch4, campur.ef_n2o) == (3.0, 0.6)
    assert blend(40, solar, None).ef_ch4 is None and blend(40, Fuel("Solar", 43.0, 0.0741), bio).ef_ch4 is None


# ---- Layar -------------------------------------------------------------------

def baris(b, kind, name):
    return {a.var for a in table.addresses(b, View(b, BASE), kind, name)}


def test_isian_gas_hanya_tampil_saat_co2e():
    mati, nyala = uap_gas(None), uap_gas()
    assert "cakupan gas" in baris(mati, PROJECT, "")
    assert not {"edisi GWP", "gas untuk harga karbon"} & baris(mati, PROJECT, "") and not {"faktor emisi CH4", "faktor emisi N2O"} & baris(mati, FLOW, "Gas")
    assert {"edisi GWP", "gas untuk harga karbon"} <= baris(nyala, PROJECT, "") and {"faktor emisi CH4", "faktor emisi N2O"} <= baris(nyala, FLOW, "Gas")


def test_daftar_acuan_memuat_ch4_dan_n2o():
    b = uap_gas()
    t = table._list_table(b, "acuan")
    assert {"ef_ch4", "ef_n2o", "ghg_source"} <= {c["k"] for c in t["cols"]}
    table.put_list(b, "acuan", "Gas uji", "ef_ch4", "3,5")
    table.put_list(b, "acuan", "Gas uji", "ghg_source", "Sumber saya")
    assert (b.fuels[0].ef_ch4, b.fuels[0].ghg_source) == (3.5, "Sumber saya")


def test_gas_proses_dan_faktor_bisa_ditambah_dari_layar(api):
    api.s.book = uap_gas()
    tech = f"objek:{TECH}/Ketel"
    o = api.options(tech)
    assert o["co2e"] and o["gases"] == list(gases.GASES) and o["burned"] == ["Gas"]
    api.add_item(tech, BASE, "gas proses", "N2O")
    api.add_item(tech, BASE, "faktor CH4 pembakaran", "Gas")
    assert {"gas proses", "faktor CH4 pembakaran"} <= baris(api.s.book, TECH, "Ketel")


def test_batas_emisi_bisa_memilih_co2e(api):
    api.s.book = uap_gas()
    api.s.book.limits = [LimitInfo("Batas", "emisi")]
    key = f"objek:{LIMIT}/Batas"
    assert [p for p in objects.properties(api.s.book, key) if p["key"] == "gas"]
    objects.set_property(api.s.book, key, "gas", "co2e")
    assert api.s.book.limits[0].gas == "co2e"
    with pytest.raises(objects.EditError):
        objects.set_property(api.s.book, key, "gas", "nox")
    mati = uap_gas(None)
    mati.limits = [LimitInfo("Batas", "emisi")]
    assert not [p for p in objects.properties(mati, key) if p["key"] == "gas"]


@pytest.mark.parametrize("text, target", [("kt CO2e", [Slot("kt", 1, "co2")]), ("tCO2e", [Slot("t", 1, "co2")])])
def test_satuan_co2e_diterima(text, target):
    assert factor(text, target) == 1


# ---- Hasil, laporan, dan analisis --------------------------------------------

def hasil(b):
    return store.calculate(b, BASE)[1]


def dengan_hfc(cakupan="CO2e"):
    b = uap_gas(cakupan)
    if cakupan:
        b.set((TECH, "Ketel", "gas proses", "HFC-134a"), 0.001, "kg/GJ")
    return b


HFC_KT = 1 * 1300 / 1e6                                   # 1 kg HFC-134a setahun
TOTAL_KT = 0.0561 + (28 + 0.1 * 265) * 1e-6 + HFC_KT


def test_grafik_emisi_dipecah_per_gas():
    q = results.query([hasil(dengan_hfc())], "emisi")
    assert {"CO2 pembakaran", "CH4", "N2O", "HFC"} <= {str(s["n"]) for s in q["series"]}
    assert str(q["unit"]) == "kt CO2e" and "CO2e" in str(q["title"]) and any("AR5" in str(n) for n in q["notes"])
    assert q["total"][-1] == pytest.approx(TOTAL_KT)
    assert "t CO2e" in [str(u) for u in q["options"]["unit"]] and "t CO2" not in [str(u) for u in q["options"]["unit"]]


def test_grafik_scope_memuat_gas_selain_co2():
    q = results.query([hasil(dengan_hfc())], "emisi_total")
    assert q["total"][-1] == pytest.approx(TOTAL_KT) and str(q["unit"]) == "kt CO2e"


def test_grafik_massa_gas_tidak_pernah_dijumlahkan():
    q = results.query([hasil(dengan_hfc())], "emisi_gas")
    assert str(q["unit"]) == "t" and q["total"] is None and {str(s["n"]) for s in q["series"]} == {"CH4", "N2O", "HFC-134a"}


def test_grafik_proyek_co2_tetap_seperti_dulu():
    q = results.query([hasil(uap_gas(None))], "emisi")
    assert str(q["unit"]) == "kt CO2" and "CO2e" not in str(q["title"]) and not {"CH4", "N2O"} & {str(s["n"]) for s in q["series"]}
    assert "emisi_gas" not in [k for k, _ in q["options"]["measure"]]


def test_batas_co2e_dinilai_dengan_co2e():
    b = dengan_hfc()
    b.limits = [LimitInfo("Batas", "emisi", gas="co2e"), LimitInfo("Batas CO2", "emisi")]
    for name in ("Batas", "Batas CO2"):
        b.set((LIMIT, name, "maksimum"), 1.0, "kt CO2")
    out = Outcome(hasil(b))
    assert out._limit(b.limits[0])[2030] == pytest.approx(TOTAL_KT) and out._limit(b.limits[1])[2030] == pytest.approx(0.0561)


def test_laporan_menyebut_edisi_gwp_dan_co2e():
    b = dengan_hfc()
    text = str(compose(b, [hasil(b)]))
    assert "AR5" in text and "CO2e" in text
    b = uap_gas(None)
    assert "CO2e" not in str(compose(b, [hasil(b)]))


def test_perbandingan_dan_abatement_memakai_co2e():
    m = an.model(hasil(dengan_hfc()))
    row = an.cost_benefit([m], BASE)["baris"][0]["jumlah"]
    assert row["scope1"] == pytest.approx(TOTAL_KT * len(m.years))
    unit = an.Costs(m, 2030).unit("Ketel", new=False)
    assert unit.co2 == pytest.approx(TOTAL_KT / 1000)


def test_variabel_buatan_sendiri_bisa_membaca_co2e():
    b = dengan_hfc()
    assert "Emisi Scope 1 CO2e" in variables.names(b) and "Emisi Scope 1 CO2e" not in variables.names(uap_gas(None))
    b.variables = [UserVar("Total", "[Emisi Scope 1 CO2e]", "kt CO2")]
    assert variables.Reader(an.model(hasil(b)), b.variables).series("Total")[2030] == pytest.approx(TOTAL_KT)


def test_listrik_dan_bahan_tanpa_emisi_tidak_diminta_faktor_ch4():
    def named(b):
        b.set((PROJECT, "", "cakupan gas"), "CO2e")
        return {x.addr.name for x in View(b, BASE).build()[2] if x.addr and x.addr.var.startswith("faktor emisi ")}

    b = cement_book()                                    # seperti proyek sebelum v1.2.1: belum ada faktor bawaan
    b.fuels = [replace(f, ef_ch4=None, ef_n2o=None) for f in b.fuels]
    assert named(b) == {"Batu bara", "Biomassa"}
    assert named(cement_book()) == set()
