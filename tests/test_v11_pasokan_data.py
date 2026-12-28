"""v1.1 tahap 4: modul pasokan dari isian di layar sampai hasil, dalam satuan yang dipakai pabrik. Angka pembandingnya dihitung tangan di keterangan."""
import json
from pathlib import Path

import pytest

from divo import examples, sheet, store
from divo.app import board, objects, problem, res, table
from divo.app.objects import EditError
from divo.app.results import measures, own_series, query, warnings
from divo.app.server import Api
from divo.app.session import Session
from divo.analysis import balance, model
from divo.bahasa import say
from divo.book import ACCOUNT, BASE, FREE_DEMAND, FREE_SUPPLY, MODES, Book, Currency
from divo.model import PURCHASE
from divo.schema import Addr

S, HERE = "Proyek", Path(__file__).parent


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "proyek"))
    a = Api(Session())
    yield a
    a.s.stopped.set()


def pabrik(last=2026, beban=True) -> Book:
    """Produk 876 kt memakai 100 kWh/t, jadi 87,6 GWh listrik. PLN 1.100 Rp/kWh, 0,8 t CO2/MWh; biaya beban 40.000 Rp/kVA/bulan, faktor beban 80%.
    Batu bara 1.000.000 Rp/t, 24 GJ/t, 96 kg CO2/GJ."""
    b = Book("Pabrik", first_year=2024, base_year=2025, start_year=2026, end_year=last, money="juta IDR", currencies=[Currency("IDR", 1.0)])
    objects.add(b, "Aliran", "Produk", kind="produk", unit="kt")
    objects.add(b, "Aliran", "Listrik", kind="energi", unit="GWh")
    objects.add(b, "Aliran", "Batu bara", kind="energi", unit="kt")
    objects.add(b, "Teknologi", "Pabrik", process="Produksi", output="Produk")
    for a, v, u in ((("Aliran", "Produk", "permintaan"), 876, "kt"), (("Teknologi", "Pabrik", "pemakaian", "Listrik"), 100, "kWh/t"), (("Teknologi", "Pabrik", "kapasitas awal", "2025"), 876, "kt"),
                    (("Aliran", "Batu bara", "harga"), 1e6, "IDR/t"), (("Aliran", "Batu bara", "nilai kalor"), 24, "GJ/t"), (("Aliran", "Batu bara", "faktor emisi fosil"), 96, "kg CO2/GJ")):
        b.set(a, v, u)
    objects.offer(b, "jaringan", "Listrik", price="1100", unit="IDR/kWh")
    b.set(("Aliran", "Listrik", "faktor emisi Scope 2"), 0.8, "t CO2/MWh")
    if beban:
        b.set(("Aliran", "Listrik", "biaya beban"), 40000, "Rp/kVA/bulan")
        b.set(("Aliran", "Listrik", "faktor beban"), 80, "%")
    b.add_scenario(S)
    return b


def hitung(b, scenario=S, langgar=False):
    assert [str(p) for p in b.check(scenario) if p.level == "salah"] == []
    r, run = store.calculate(b, scenario)
    assert bool(r.conflicts) == langgar
    return r, run


def beli(r, name, col="jumlah", flow="Listrik"):
    return next(x[col] for x in r.tables["pembelian"] if x["pemasok"] == name and x["aliran"] == flow)


def total(r):
    return r.tables["emisi_total"][0], r.tables["biaya"][0]


# ---- Syarat terima: PLN, captive, PLTS, dan REC cocok dengan hitungan tangan ----

def test_pln_tarif_dan_biaya_beban():
    """87,6 GWh x 1.100 Rp/kWh = 96.360 juta. 87.600 MWh / (8.760 jam x 80%) = 12,5 MW; 12.500 kVA x 40.000 x 12 bulan = 6.000 juta."""
    r, _ = hitung(pabrik())
    e, b = total(r)
    assert (beli(r, PURCHASE), beli(r, PURCHASE, "daya")) == pytest.approx((87.6, 12.5))
    assert (beli(r, PURCHASE, "belanja"), b["beban_daya"], b["energi_bahan"]) == pytest.approx((96360, 6000, 102360))
    assert (e["scope1"], e["scope2"], e["scope2_pasar"]) == pytest.approx((0, 70.08, 70.08))


def test_pln_daya_tersambung_dan_batas_daya():
    """Tersambung 15 MVA dibayar penuh: 15.000 x 40.000 x 12 = 7.200 juta. Batas 10 MW memberi 70,08 GWh, kurang 17,52."""
    b = pabrik()
    b.set(("Aliran", "Listrik", "daya tersambung"), 15, "MVA")
    assert total(hitung(b)[0])[1]["beban_daya"] == pytest.approx(7200)
    b = pabrik()
    b.set(("Aliran", "Listrik", "batas daya"), 10000, "kW")
    r, run = hitung(b, langgar=True)
    assert r.violations[0]["besar"] == pytest.approx(17.52)


def test_captive():
    """5 MW x 8.760 jam x 80% = 35,04 GWh. Efisiensi 36%: 126.144 GJ / 0,36 / 24 GJ/t = 14.600 t batu bara = 14.600 juta dan 33,6384 kt CO2.
    Investasi 20.000 juta/MW, 20 tahun tanpa bunga: 5.000 juta setahun. PLN tinggal 52,56 GWh dan 7,5 MW, bebannya 3.600 juta."""
    b = pabrik()
    k = objects.offer(b, "captive", "Listrik", "PLTU", "Batu bara", efficiency="36", scale="MW", process="Pasokan Listrik")
    assert k == "objek:Teknologi/PLTU" and b.tech("PLTU").supply
    for v, x, u in (("investasi", 2e4, "juta IDR/MW"), ("umur", 20, "tahun"), ("tingkat diskonto", 0, "%"), ("tingkat operasi", 80, "%"), ("kapasitas maksimum", 5000, "kW")):
        b.set(("Teknologi", "PLTU", v), x, u)
    r, _ = hitung(b)
    e, c = total(r)
    assert beli(r, PURCHASE) == pytest.approx(52.56) and beli(r, PURCHASE, flow="Batu bara") == pytest.approx(14.6)
    assert (c["investasi"], c["cicilan_semua"], c["beban_daya"], c["energi_bahan"]) == pytest.approx((1e5, 5000, 3600, 14600 + 52.56 * 1100 + 3600))
    assert (e["scope1"], e["scope2"]) == pytest.approx((33.6384, 42.048))


def test_plts_atap_dari_luas_dan_batas_serapan():
    """20.000 m2 / 5 m2 per kW = 4 MW; 16% x 8.760 jam = 5,6064 GWh. Serapan 5% hanya memberi 4,38 GWh, yaitu 3,125 MW."""
    b = pabrik(beban=False)
    objects.offer(b, "plts", "Listrik", "PLTS atap", scale="MW", factor="16", share="", process="Pasokan Listrik")
    for v, x, u in (("investasi", 1.2e7, "IDR/kW"), ("umur", 25, "tahun"), ("tingkat diskonto", 0, "%"), ("luas tersedia", 2, "ha"), ("kebutuhan luas", 5, "m2/kW")):
        b.set(("Teknologi", "PLTS atap", v), x, u)
    r, _ = hitung(b)
    assert beli(r, PURCHASE) == pytest.approx(87.6 - 5.6064) and total(r)[1]["investasi"] == pytest.approx(4000 * 12)
    b.set(("Teknologi", "PLTS atap", "pangsa pasokan maksimum"), 5, "%")
    r, _ = hitung(b)
    assert beli(r, PURCHASE) == pytest.approx(83.22) and total(r)[1]["investasi"] == pytest.approx(3125 * 12)
    assert total(r)[0]["scope2"] == pytest.approx(83.22 * 0.8)


def test_rec_dan_batas_emisi_menyebut_basisnya():
    """Batas 30,08 kt berbasis pasar: 70,08 - 30,08 = 40 kt, yaitu 50.000 MWh REC x 30.000 Rp = 1.500 juta. Basis lokasi tetap 70,08 kt."""
    b = pabrik(beban=False)
    objects.offer(b, "rec", "Listrik", "REC", price="30000", unit="IDR/MWh")
    k = objects.add(b, "Batas", "Target", type="emisi")
    objects.set_property(b, k, "scope2", True)
    b.set(("Batas", "Target", "maksimum"), 30.08, "kt CO2")
    r, run = hitung(b, langgar=True)
    assert "Target (Scope 1 dan 2, berbasis lokasi)" in " ".join(str(x["text"]) for x in warnings(run))
    assert r.violations[0]["besar"] == pytest.approx(40) and beli(r, "REC") == pytest.approx(0, abs=1e-9)
    objects.set_property(b, k, "basis", "pasar")
    r, run = hitung(b)
    e, c = total(r)
    assert beli(r, "REC") == pytest.approx(50) and c["rec"] == pytest.approx(1500) and (e["scope2"], e["scope2_pasar"]) == pytest.approx((70.08, 30.08))
    q = problem.summary(b, S, run)
    assert [str(x["jenis"]) for x in q["batas"]] == ["Emisi (Scope 1 dan 2, berbasis pasar)"]
    got = query([run], measure="scope2", by="komponen", scenario=S)
    assert {str(x["n"]): x["y"][0] for x in got["series"]} == pytest.approx({"Scope 2 berbasis lokasi": 70.08, "Scope 2 berbasis pasar": 30.08})


def test_kontrak_listrik():
    """PPA 900 Rp/kWh, 20 GWh wajib dan 30 GWh paling banyak, terbarukan. Lebih murah dari PLN, jadi 30 GWh: 27.000 + 57,6 x 1.100 = 90.360 juta."""
    b = pabrik(beban=False)
    objects.offer(b, "kontrak", "Listrik", "PPA surya", price="900", unit="IDR/kWh", green="1", note="Listrik terbarukan")
    b.set(("Pemasok", "PPA surya", "volume minimum"), 20000, "MWh")
    b.set(("Pemasok", "PPA surya", "volume maksimum"), 30000, "MWh")
    r, _ = hitung(b)
    e, c = total(r)
    assert beli(r, "PPA surya") == pytest.approx(30) and c["energi_bahan"] == pytest.approx(90360)
    assert (e["scope2"], e["scope2_pasar"]) == pytest.approx((70.08, 57.6 * 0.8))      # berbasis lokasi tetap mengikuti jaringan


def test_t103_kedua_basis_selalu_dilaporkan_tanpa_modul_pasokan():
    r, run = hitung(pabrik())
    assert total(r)[0]["scope2"] == total(r)[0]["scope2_pasar"]


# ---- T10-1 dan T10-2 -------------------------------------------------------------

def test_t101_proyek_lama_punya_satu_pemasok_bernama_beli_dan_hasilnya_sama():
    """Contoh v1.0 yang tersimpan: semua yang dibeli lewat pemasok Beli, dan hitung ulangnya sama dengan hasil lama."""
    for name in ("semen", "baja"):
        b, runs = store.load(HERE / f"proyek_v10_{name}.divo"), store.load_runs(HERE / f"proyek_v10_{name}.divo")
        assert not b.suppliers and not b.supply_used() and {x.mode for x in b.scenarios} <= {"optimasi", ACCOUNT} and runs
        for run in runs:
            assert store.recompute(run)["sama"]
        r, _ = store.calculate(b, runs[0].scenario)
        assert {x["pemasok"] for x in r.tables["pembelian"]} == {PURCHASE}
        assert not {"pembelian", "biaya_pemasok", "daya", "scope2"} & set(measures(runs))


def test_t102_pindah_modul_satu_perintah_dan_hasilnya_tidak_berubah(api):
    api.example("semen")
    b = api.s.book
    s = b.scenarios[0].name
    r0, _ = store.calculate(b, s)
    before = json.dumps([t.name for t in b.techs])
    assert not any(t.supply for t in b.techs)            # Divo tidak memindahkannya sendiri
    k = api.branch("switch", "objek:Teknologi/Pembangkit panas buang", to="pasokan")["key"]
    assert k == "objek:Teknologi/Pembangkit panas buang" and api.s.book.tech("Pembangkit panas buang").supply
    r1, _ = store.calculate(api.s.book, s)
    assert r1.tables == r0.tables
    api.undo()
    assert not api.s.book.tech("Pembangkit panas buang").supply
    api.branch("switch", "proses:Utilitas", to="pasokan")
    assert api.s.book.tech("Pembangkit panas buang").supply
    api.branch("switch", "pasok:Listrik", to="permintaan")
    assert not any(t.supply for t in api.s.book.techs) and json.dumps([t.name for t in api.s.book.techs]) == before
    with pytest.raises(EditError, match="berisi energi"):
        api.branch("switch", "objek:Teknologi/Kiln lama", to="pasokan")


# ---- T10-6: optimasi di satu modul, pangsa sendiri di modul lain -----------------

def campur() -> Book:
    b = pabrik(beban=False)
    objects.offer(b, "kontrak", "Listrik", "PPA", price="900", unit="IDR/kWh")
    objects.add(b, "Teknologi", "Hemat", process="Produksi", output="Produk")
    b.set(("Teknologi", "Hemat", "pemakaian", "Listrik"), 50, "kWh/t")
    b.set(("Teknologi", "Hemat", "investasi"), 1e6, "IDR/t")
    return b


def test_t106_pasokan_dioptimalkan_permintaan_ditetapkan():
    """Hemat 30%: 262,8 kt x 50 + 613,2 kt x 100 kWh/t = 74,46 GWh, semuanya dari PPA yang termurah."""
    b = campur()
    b.scenario(S).mode = FREE_SUPPLY
    b.set(("Aliran", "Produk", "pangsa", "Hemat"), 30, "%")
    b.set(("Aliran", "Produk", "pangsa", "Pabrik"), "sisanya")
    r, _ = hitung(b)
    assert (beli(r, "PPA"), beli(r, PURCHASE)) == pytest.approx((74.46, 0), abs=1e-9)
    # Sebaliknya: pasokan 25% PPA, permintaan memilih Pabrik karena Hemat mahal
    b.scenario(S).mode = FREE_DEMAND
    b.set(("Aliran", "Listrik", "pangsa", "PPA"), 25, "%")
    b.set(("Aliran", "Listrik", "pangsa", PURCHASE), "sisanya")
    r, _ = hitung(b)
    assert (beli(r, "PPA"), beli(r, PURCHASE)) == pytest.approx((21.9, 65.7))
    assert b.planned(S, "Pemasok", "PPA") and not b.planned(S, "Teknologi", "Hemat")


# ---- Layar -----------------------------------------------------------------------

def penuh() -> Book:
    """Semua bentuk pemasok sekaligus."""
    b = pabrik()
    objects.offer(b, "kontrak", "Listrik", "PPA surya", price="950", unit="IDR/kWh", green="1")
    b.set(("Pemasok", "PPA surya", "volume maksimum"), 10, "GWh")
    objects.offer(b, "rec", "Listrik", "REC", price="30000", unit="IDR/MWh")
    objects.offer(b, "plts", "Listrik", "PLTS atap", scale="MW", factor="16", most="4", process="Pasokan Listrik")
    objects.offer(b, "captive", "Listrik", "PLTU", "Batu bara", efficiency="36", scale="MW", process="Pasokan Listrik")
    b.set(("Teknologi", "PLTU", "kapasitas maksimum"), 3, "MW")
    objects.offer(b, "beli", "Batu bara", "Tambang dekat", price="900000", unit="IDR/t")
    b.set(("Pemasok", "Tambang dekat", "volume maksimum"), 5, "kt")
    return b


def flat(nodes):
    for x in nodes:
        yield x
        yield from flat(x.get("c", ()))


def test_variabel_sendiri_dari_modul_pasokan(api):
    api.s.book, api.s.name = penuh(), "x"
    assert {"Pembelian dari PPA surya", "Biaya REC", "Biaya beban", "Emisi Scope 2 berbasis pasar"} <= {n for n, _ in api.names()["names"]}
    api.variable("tambah", "Porsi", new="Porsi", formula="[Pembelian dari PPA surya] / 87.6", unit="")
    r, run = hitung(api.s.book)
    assert own_series(run, api.s.book.variables, "Porsi")[0][2025] == pytest.approx(10 / 87.6)


def test_pohon_dan_tabel_setiap_cabang():
    b = penuh()
    tree = {x["k"]: x for x in flat(objects.tree(b))}
    assert {"modul:permintaan", "bagian:energi", "beli:Listrik", "objek:Pemasok/PPA surya", "objek:Pemasok/REC", "pasok:Listrik", "objek:Teknologi/PLTS atap", "beli:Batu bara", "objek:Pemasok/Tambang dekat"} <= set(tree)
    assert "proses:Pasokan Listrik" not in tree
    api = Api(Session())
    api.s.book, api.s.name = b, "x"
    for k in tree:
        t = api.table(k, S)["table"] if "table" in api.table(k, S) else api.table(k, S)
        assert isinstance(t, dict), k


def test_res_memuat_semua_pemasok_dan_tebalnya_dari_hasil():
    b = penuh()
    kosong = res.build(b, S, board.connections(b, S))
    assert kosong["year"] is None and all(x["amount"] is None for x in kosong["links"])
    r, run = hitung(b)
    d = res.build(b, S, board.connections(b, S), run)
    n = {x["id"]: x for x in d["nodes"]}
    assert {"beli:Listrik", "s:PPA surya", "s:REC", "s:Tambang dekat", "beli:Batu bara", "t:PLTS atap", "t:PLTU", "p:Produksi", "f:Produk", "f:Listrik"} <= set(n)
    masuk = sum(x["amount"] for x in d["links"] if x["b"] == "f:Listrik" and not x["dash"])
    assert masuk == pytest.approx(87.6) and n["f:Listrik"]["amount"] == pytest.approx(87.6)
    assert next(x for x in d["links"] if x["b"] == "p:Produksi")["v"] == pytest.approx(87.6 * 3.6)
    assert [x["dash"] for x in d["links"] if x["a"] == "s:REC"] == [True] and d["rec"]
    assert all(x["a"] in n and x["b"] in n for x in d["links"])
    assert n["p:Produksi"]["side"] == "permintaan" and n["t:PLTU"]["side"] == "pasokan" and n["t:PLTU"]["free"]
    b.scenario(S).mode = FREE_DEMAND
    n = {x["id"]: x for x in res.build(b, S, board.connections(b, S))["nodes"]}
    assert not n["t:PLTU"]["free"] and n["p:Produksi"]["free"]


def test_res_dari_kedua_contoh_dan_proyek_kosong():
    for name in ("semen", "baja"):
        b = examples.example(name)
        for detail in ("proses", "teknologi"):
            d = res.build(b, b.scenarios[0].name, board.connections(b, b.scenarios[0].name), detail=detail)
            ids = {x["id"] for x in d["nodes"]}
            assert d["nodes"] and all(x["a"] in ids and x["b"] in ids for x in d["links"])
    assert res.build(Book("k"), BASE, ({}, {}))["nodes"] == []


def test_neraca_setiap_aliran_seimbang_dengan_banyak_pemasok():
    r, run = hitung(penuh())
    for f in ("Listrik", "Batu bara"):
        x = next(x for g in ("energi", "bahan") for x in balance(model(run), 2025, g) if x.flow == f)
        assert x.supply == pytest.approx(x.use) and sum(x.sellers.values()) == pytest.approx(x.bought)
        assert x.sellers == pytest.approx({y["pemasok"]: y["jumlah"] * x.factor for y in r.tables["pembelian"] if y["tahun"] == 2025 and y["aliran"] == f and y["jenis"] != "rec" and y["jumlah"] > 1e-9})


def test_hasil_per_pemasok_dan_pohon_biaya():
    b = penuh()
    r, run = hitung(b)
    for k in ("pembelian", "biaya_pemasok", "daya", "scope2"):
        assert k in measures([run])
        q = query([run], measure=k, by="pemasok" if k != "scope2" else "komponen", scenario=S)
        assert q["series"], k


# ---- Penolakan yang jelas --------------------------------------------------------

@pytest.mark.parametrize("isi, kata", [
    (dict(what="captive", flow="Listrik", name="X", fuel="Batu bara", efficiency=""), "efisiensi"), (dict(what="captive", flow="Listrik", name="X", fuel="Listrik", efficiency="30"), "dipakainya"),
    (dict(what="plts", flow="Listrik", name="X"), "faktor kapasitas"), (dict(what="jaringan", flow="Listrik", price="1"), "sudah punya"), (dict(what="beli", flow="", name="X"), "dipasok"),
    (dict(what="kontrak", flow="Listrik", name=""), "Nama"), (dict(what="kontrak", flow="Listrik", name="Pabrik"), "sudah"), (dict(what="sewa", flow="Listrik"), "dikenal"), (dict(what="kontrak", flow="Listrik", name="X", price="abc"), "abc"),
    (dict(what="rec", flow="Produk", name="X"), "energi")])
def test_dialog_pemasok_menolak_isian_salah_tanpa_mengubah_proyek(api, isi, kata):
    api.s.book, api.s.name = pabrik(), "x"
    before = store.to_dict(api.s.book)
    with pytest.raises(ValueError, match=kata):
        api.branch("offer", "", **isi)
    assert store.to_dict(api.s.book) == before


# ---- Berkas ----------------------------------------------------------------------

@pytest.mark.parametrize("lang", ["id", "en"])
def test_excel_bolak_balik_dengan_pemasok(tmp_path, lang):
    b = penuh()
    b.add_scenario("Campur", mode=FREE_SUPPLY)
    sheet.write_workbook(b, tmp_path / "a.xlsx", lang=lang)
    got = sheet.read_workbook(tmp_path / "a.xlsx")
    assert not got.rejected
    assert [vars(x) for x in got.book.suppliers] == [vars(x) for x in b.suppliers] and [t.supply for t in got.book.techs] == [t.supply for t in b.techs]
    assert got.book.scenario("Campur").mode == FREE_SUPPLY


def test_divo_bolak_balik_dengan_pemasok(tmp_path):
    b = penuh()
    r, run = hitung(b)
    store.save(b, tmp_path / "a.divo", [run])
    assert store.to_dict(store.load(tmp_path / "a.divo")) == store.to_dict(b) and store.recompute(store.load_runs(tmp_path / "a.divo")[0])["sama"]


def test_hapus_dan_ganti_nama_ikut_ke_semua_tempat():
    b = penuh()
    b.set(("Aliran", "Listrik", "pangsa", "PPA surya"), 25, "%")
    objects.rename(b, "objek:Pemasok/PPA surya", "PPA angin")
    assert Addr("Aliran", "Listrik", "pangsa", "PPA angin") in b.cells[BASE] and not [a for a in b.cells[BASE] if "PPA surya" in a]
    objects.delete(b, "objek:Pemasok/PPA angin")
    assert not [a for a in b.cells[BASE] if "PPA angin" in a]
    said = objects.delete(b, "objek:Aliran/Batu bara")
    assert not b.supplier("Tambang dekat") and b.supplier("REC")


def test_semua_mode_punya_nama_dalam_dua_bahasa():
    for m in MODES:
        assert say(problem.T(m), "en") != m or m == ACCOUNT


def test_tingkat_operasi_di_atas_100_persen_diperingatkan(api):
    """Kapasitas dalam MW paling banyak berjalan 8.760 jam. Dialog menolaknya; di tabel cukup peringatan, supaya proyek lama tetap bisa dihitung."""
    b, kata = pabrik(), "lebih dari 100%"
    with pytest.raises(EditError, match=kata):
        objects.offer(b, "plts", "Listrik", "PLTS terlalu besar", scale="MW", factor="150")
    b = pabrik()
    n = objects.offer(b, "plts", "Listrik", "PLTS", scale="MW", factor="100").partition("/")[2]
    addr = Addr("Teknologi", n, "tingkat operasi")
    seen = lambda: [p.level for p in b.check(S) if p.addr == addr and kata in p.text]
    assert seen() == []
    b.set(addr, 150, "%")
    assert seen() == ["periksa"]
    b.set(("Teknologi", "Pabrik", "tingkat operasi"), 105, "%")      # kt per tahun boleh melebihi kapasitas rancangannya, seperti sejak v1.0
    assert not [p for p in b.check(S) if p.addr == Addr("Teknologi", "Pabrik", "tingkat operasi")]
