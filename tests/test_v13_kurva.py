"""v1.3 tahap 3: kurva abatement berurutan (D3-1, D3-2).

Model "Botol": botol dibuat dari kaca, jadi langkah di botol dan di kaca saling memengaruhi. Per ton, diskonto sosial 5%,
a = cicilan 20 tahun = 0,080243:

    Tungku gas      300a + 10 + 7,5 x 8 = 94,073 USD;    CO2 7,5 x 0,0561 = 0,42075 t
    Tungku listrik  500a +  5 + 1,2 x 70 = 129,121 USD;  CO2 1,2 x 0,1    = 0,12 t
    Cetak tebal      50a +  1 + 1,0 kaca
    Cetak tipis     400a +  2 + 0,8 kaca

Permintaan 100 kt botol. Sendiri-sendiri: listrik menurunkan 30,075 kt, cetak tipis 8,415 kt; jumlahnya 38,49 kt.
Diterapkan bersama: 100 x 0,8 x 0,12 = 9,6 kt tersisa dari 42,075 kt, jadi turun hanya 32,475 kt.
"""
import pytest

from divo import analysis as an
from divo.app import report, views
from divo.app.server import Api
from divo.app.session import Session
from divo.book import BASE
from divo.examples import EXAMPLES
from divo.store import calculate
from test_v03_layar import calc, cells, folders, put  # noqa: F401
from test_v04_analisis import contoh, kaca, rows, view  # noqa: F401

near = lambda x: pytest.approx(x, rel=1e-6, abs=1e-6)
a5 = .05 * 1.05 ** 20 / (1.05 ** 20 - 1)
GAS, EL = 7.5 * 0.0561, 0.12
GAS_COST, EL_COST = 300 * a5 + 10 + 60, 500 * a5 + 5 + 84
THIN_EXTRA = 400 * a5 + 2 - (50 * a5 + 1)          # selisih biaya cetak tipis di luar kaca


@pytest.fixture
def api():
    a = Api(Session())
    yield a
    a.s.cancel()
    a.s.stopped.set()


def tech(api, name, output, process, inputs, capex, opex):
    t = api.branch("add", what="Teknologi", name=name, process=process, output=output)["key"]
    for flow, amount in inputs:
        api.edit(t, BASE, [dict(id=api.add_item(t, BASE, "pemakaian", flow)["row"], col="nilai", v=amount)])
    put(api, t, BASE, ("Teknologi", name, "investasi"), "nilai", capex)
    put(api, t, BASE, ("Teknologi", name, "biaya operasi"), "nilai", opex)
    return t


def botol(api, extra=()):
    """Model kaca ditambah botol. `extra(api)` menambah isian sebelum dihitung."""
    api.new(name="Botol")
    api.fuel_set("ipcc")
    api.branch("set", "proyek", prop="end_year", value="2027")
    for n, kind, unit, fuel in (("Botol", "produk", "kt", ""), ("Kaca", "antara", "kt", ""), ("Gas", "energi", "TJ", "Gas alam"),
                                ("Listrik", "energi", "GWh", "")):
        api.branch("add", what="Aliran", name=n, kind=kind, unit=unit, **(dict(fuel=fuel) if fuel else {}))
    for n, var, v in (("Botol", "permintaan", "100"), ("Gas", "harga", "8"), ("Listrik", "harga", "70"), ("Listrik", "faktor emisi Scope 2", "0,1")):
        put(api, f"objek:Aliran/{n}", BASE, ("Aliran", n, var), "nilai", v)
    tech(api, "Tungku gas", "Kaca", "Peleburan", [("Gas", "7,5")], "300", "10")
    tech(api, "Tungku listrik", "Kaca", "Peleburan", [("Listrik", "1,2")], "500", "5")
    tech(api, "Cetak tebal", "Botol", "Pencetakan", [("Kaca", "1")], "50", "1")
    tech(api, "Cetak tipis", "Botol", "Pencetakan", [("Kaca", "0,8")], "400", "2")
    for step in extra:
        step(api)
    calc(api)
    return api


def curve(api, **c):
    return view(api, "abatement", scenario="Acuan", year=2025, **{"cara": "urut", **c})["data"]


def steps(d):
    return [s for s in d["langkah"] if s["dipakai"]]


def test_hitungan_tangan_langkah_berikutnya_dihitung_dari_keadaan_sesudahnya(api):
    d = curve(botol(api))
    first, second = steps(d)
    assert (first["langkah"], second["langkah"]) == ("Tungku listrik", "Cetak tipis")
    assert first["biaya"] == near((EL_COST - GAS_COST) / (GAS - EL)) and first["potensi"] == near(100 * (GAS - EL))
    # Sesudah tungku listrik, kaca yang dihemat cetak tipis sudah kaca listrik: lebih mahal dan jauh lebih bersih
    assert second["biaya"] == near((THIN_EXTRA - .2 * EL_COST) / (.2 * EL)) and second["potensi"] == near(100 * .2 * EL)
    assert d["emisi_awal"] == near(100 * GAS) and d["emisi_akhir"] == near(100 * .8 * EL)


def test_kurva_lama_tidak_berubah_dan_masih_jadi_pilihan(api):
    botol(api)
    old = view(api, "abatement", scenario="Acuan", year=2025)["data"]
    assert old["cara"] == "sendiri" and [s["langkah"] for s in steps(old)] == ["Tungku listrik", "Cetak tipis"]
    assert [s["potensi"] for s in steps(old)] == [near(100 * (GAS - EL)), near(100 * .2 * GAS)]
    assert steps(old)[1]["biaya"] == near((THIN_EXTRA - .2 * GAS_COST) / (.2 * GAS))
    assert view(api, "abatement", scenario="Acuan", year=2025, cara="sendiri")["data"]["langkah"] == old["langkah"]


def test_ujung_kurva_sama_dengan_semua_langkah_sekaligus(api):
    """Syarat lolos tahap 3, diperiksa dengan mesin hitung: model yang hanya punya teknologi baru."""
    d = curve(botol(api))
    for name in ("Tungku gas", "Cetak tebal"):
        api.branch("delete", f"objek:Teknologi/{name}")
    calc(api)
    total = an.model(api.s._latest()[0]).rows("emisi_total", 2025)[0]
    assert d["emisi_akhir"] == near(total["scope1"] + total["scope2"])


def test_langkah_yang_tidak_dicentang_mengubah_keadaan_berikutnya(api):
    d = curve(botol(api), off=["Tungku listrik"])
    [only] = steps(d)
    assert only["langkah"] == "Cetak tipis" and only["potensi"] == near(100 * .2 * GAS)
    skipped = next(s for s in d["langkah"] if s["langkah"] == "Tungku listrik")
    assert not skipped["dipakai"] and skipped["alasan"] == "Tidak dicentang"
    assert d["emisi_akhir"] == near(100 * .8 * GAS)


def limit(name, kind, techs, flow, value, mix=""):
    def add(api):
        api.branch("add", what="Batas", name=name, type=kind, techs=techs, flow=flow, mix=mix)
        put(api, f"objek:Batas/{name}", BASE, ("Batas", name, "maksimum"), "nilai", value)
    return add


def biomass(api):
    """Tungku gas boleh memakai biomassa (9 USD/GJ, tanpa CO2) sampai separuh kebutuhannya."""
    api.branch("add", what="Aliran", name="Biomassa", kind="energi", unit="TJ", fuel="Biomassa padat lain")
    put(api, "objek:Aliran/Biomassa", BASE, ("Aliran", "Biomassa", "harga"), "nilai", "9")
    t = "objek:Teknologi/Tungku gas"
    api.drop_items(t, BASE, [r for r in cells(api, t) if '"pemakaian", "Gas"' in r])
    api.add_item(t, BASE, "kebutuhan campuran", "Panas", options=["Gas", "Biomassa"])
    put(api, t, BASE, ("Teknologi", "Tungku gas", "kebutuhan campuran", "Panas"), "nilai", "7,5")


def test_ganti_bahan_bakar_lalu_ganti_teknologi(api):
    d = curve(botol(api, [biomass, limit("Jatah biomassa", "pangsa campuran", ["Tungku gas"], "Biomassa", "50", "Panas")]), off=["Cetak tipis"])
    fuel, switch = steps(d)
    assert fuel["jenis"] == "bahan bakar" and switch["langkah"] == "Tungku listrik"
    assert fuel["biaya"] == near(.5 * 7.5 / (.5 * GAS)) and fuel["potensi"] == near(100 * .5 * GAS)
    # Tungku yang digantikan sekarang setengah biomassa: biayanya naik 3,75 dan CO2-nya tinggal separuh
    assert switch["biaya"] == near((EL_COST - GAS_COST - .5 * 7.5) / (.5 * GAS - EL)) and switch["potensi"] == near(100 * (.5 * GAS - EL))
    assert d["emisi_akhir"] == near(100 * EL)


def test_dua_langkah_yang_menggantikan_acuan_yang_sama_tidak_terhitung_ganda(api):
    botol(api, [lambda a: tech(a, "Tungku hibrida", "Kaca", "Peleburan", [("Listrik", "1")], "900", "5")])
    d = curve(api)
    hybrid = next(s for s in d["langkah"] if s["langkah"] == "Tungku hibrida")
    assert [s["langkah"] for s in steps(d)] == ["Tungku listrik", "Cetak tipis"]
    assert not hybrid["dipakai"] and hybrid["potensi"] == 0 and hybrid["alasan"] == "Tidak tersisa sesudah langkah sebelumnya"
    assert sum(s["potensi"] for s in steps(d)) == near(d["emisi_awal"] - d["emisi_akhir"])


def test_batas_pangsa_menyisakan_bagian_untuk_langkah_berikutnya(api):
    cap = limit("Jatah listrik", "pangsa teknologi", ["Tungku listrik"], "Kaca", "60")
    botol(api, [lambda a: tech(a, "Tungku hibrida", "Kaca", "Peleburan", [("Listrik", "1")], "900", "5"), cap])
    d = curve(api, off=["Cetak tipis"])
    first, second = steps(d)
    assert (first["langkah"], first["potensi"]) == ("Tungku listrik", near(60 * (GAS - EL)))
    assert (second["langkah"], second["potensi"]) == ("Tungku hibrida", near(40 * (GAS - .1)))
    assert d["emisi_akhir"] == near(60 * EL + 40 * .1)


def every(api, scenarios, years):
    for s in scenarios:
        for y in years:
            yield s, y, view(api, "abatement", scenario=s, year=y, cara="urut")["data"], view(api, "abatement", scenario=s, year=y)["data"]


def test_contoh_semen_neracanya_tertutup(contoh):
    for s, y, d, old in every(contoh, ("Acuan", "Harga karbon"), (2025, 2030, 2040, 2050)):
        m = next(an.model(r) for r in contoh.s._latest() if r.scenario == s)
        total = m.rows("emisi_total", y)[0]
        assert d["emisi_awal"] == near(total.get("scope1_co2e", total["scope1"]) + total["scope2"]), (s, y)
        used = steps(d)
        assert sum(x["potensi"] for x in used) == near(d["emisi_awal"] - d["emisi_akhir"]), (s, y)
        assert all(x["potensi"] > 0 and x["biaya"] is not None for x in used)
        # Langkah pertama belum dipengaruhi apa pun, jadi sama dengan yang termurah di kurva lama
        cheapest = steps(old)[0]
        assert used[0]["langkah"] == cheapest["langkah"] and used[0]["biaya"] == near(cheapest["biaya"]) and used[0]["potensi"] == near(cheapest["potensi"]), (s, y)
        assert sorted(x["langkah"] for x in d["langkah"]) == sorted(x["langkah"] for x in old["langkah"])


def test_tampilan_urut_bercerita_dan_bertabel(api):
    v = view(botol(api), "abatement", scenario="Acuan", year=2025, cara="urut")
    assert any("Langkah termurah diterapkan dulu" in n for n in v["notes"]) and any("turun dari" in n for n in v["notes"])
    assert not any("bisa berubah bila beberapa langkah" in n for n in v["notes"])
    assert [r[1] for r in v["tables"][0]["rows"]] == ["Tungku listrik", "Cetak tipis"] and v["choice"]["cara"] == "urut"


@pytest.mark.parametrize("key", list(EXAMPLES))
def test_semua_contoh_neracanya_tertutup(key):
    """Emisi awal kurva = emisi hasil hitung, dan jumlah potensinya = turunnya. Berlaku juga untuk listrik sendiri, uap, dan hasil samping."""
    b = EXAMPLES[key][2]()
    for scenario in (x.name for x in b.scenarios):
        m = an.model(calculate(b, scenario)[1])
        for y in (m.years[1], m.years[len(m.years) // 2], m.years[-1]):
            d = an.sequential(m, y)
            total = m.rows("emisi_total", y)[0]
            assert d["emisi_awal"] == pytest.approx(total.get("scope1_co2e", total["scope1"]) + total["scope2"], rel=1e-6, abs=1e-3), (scenario, y)
            used = [s for s in d["langkah"] if s["dipakai"]]
            assert sum(s["potensi"] for s in used) == pytest.approx(d["emisi_awal"] - d["emisi_akhir"], rel=1e-6, abs=1e-3), (scenario, y)
            assert d["emisi_akhir"] >= -1e-3 and all(s["potensi"] > 0 and s["biaya"] is not None and s["jumlah"] > 0 for s in used)


def test_laporan_memuat_kurva_berurutan_dan_kurva_satu_per_satu(contoh):
    runs = contoh.s._latest()
    doc = report.compose(contoh.s.book, runs, sections=["abatement"])
    titles = [x["view"]["title"] for x in doc if x["t"] == "gambar"]
    assert titles == ["Kurva biaya abatement berurutan 2030", "Kurva biaya abatement 2030"]
