"""Tahap 2 v1.3: penurunan emisi dipecah menurut penyebab (LMDI). Angka model kecilnya dihitung tangan."""
from math import log

import pytest
from openpyxl import load_workbook

from divo import analysis as an
from divo.app import report, views
from divo.decomposition import EFFECTS, breakdown, compare, lmdi
from divo.examples import EXAMPLES
from divo.model import PURCHASE, Flow, Mix, Project, Technology
from divo.run import Plan, account
from divo.store import calculate
from test_v04_analisis import contoh  # noqa: F401  (contoh semen yang sudah dihitung)

KEYS = [k for k, _ in EFFECTS]


def mean(a, b):
    """Rata-rata logaritmik, bobot LMDI."""
    return (a - b) / log(a / b)


# ---- Satu suku ------------------------------------------------------------------------------------

def test_jumlah_pengaruh_sama_dengan_selisih_suku():
    got = lmdi(60.0, 60.0, (100, 3, 0.2), (120, 2.5, 0.2))
    assert got == pytest.approx((60 * log(1.2), 60 * log(2.5 / 3), 0.0))
    assert sum(got) == pytest.approx(0.0)


def test_bahan_baru_masuk_ke_pengaruh_yang_dari_nol():
    """Pangsa dari nol: seluruh emisinya milik ganti bahan bakar (Ang dan Liu, 2007)."""
    assert lmdi(0.0, 50.0, (100, 2, 0.0, 0.5), (100, 2, 0.5, 0.5)) == pytest.approx((0, 0, 50, 0))
    assert lmdi(50.0, 0.0, (100, 2, 0.5, 0.5), (120, 2, 0.0, 0.5)) == pytest.approx((0, 0, -50, 0))
    assert lmdi(0.0, 0.0, (100, 0), (120, 0)) == (0.0, 0.0)


# ---- Model kecil ----------------------------------------------------------------------------------

def small():
    flows = [Flow("P", "t", "produk", demand={2025: 100.0, 2026: 120.0}),
             Flow("Batu bara", "TJ", "energi", price=1.0, ef_fossil=0.1),
             Flow("Biomassa", "TJ", "energi", price=1.0, ef_bio=0.1),
             Flow("Listrik", "TJ", "energi", price=1.0, ef_scope2={2025: 0.2, 2026: 0.1})]

    def plant(name, capture, **kw):
        return Technology(name, "Kiln", "P", {"P": 1.0}, {"Listrik": 0.5}, mixes=[Mix("panas", 3.0, {"Batu bara": 1.0, "Biomassa": 1.0})],
                          process_co2=0.5, capture=capture, life=40, **kw)

    p = Project("kecil", 2025, 2026, flows, [plant("Tanur", 0.0, existing={2020: 100.0}), plant("Tanur CCS", 0.9)], emission_unit="kt CO2")
    coal = {"Batu bara": {2025: 1.0, 2026: 0.6}, "Biomassa": "sisanya"}
    plan = Plan(shares={"P": {"Tanur": {2025: 1.0, 2026: 0.5}, "Tanur CCS": "sisanya"}},
                mixes={("Tanur", "panas"): coal, ("Tanur CCS", "panas"): coal})
    r = account(p, plan)
    assert not r.violations
    return p, r


TJ = {"Batu bara": 1.0, "Biomassa": 1.0, "Listrik": 1.0}


def test_model_kecil_cocok_dengan_hitungan_tangan():
    p, r = small()
    a, b = (breakdown(p, r.tables, y, TJ) for y in (2025, 2026))
    x = compare(a, b)
    assert (x["before"], x["after"]) == pytest.approx((90.0, 44.4))
    coal, power = mean(21.6, 30.0), mean(6.0, 10.0)          # bobot batu bara dan listrik
    want = dict(produksi=(coal + power) * log(1.2) + 10.0,   # permintaan naik 100 ke 120; emisi proses ikut naik 10
                intensitas=0.0,                              # 3,5 TJ/t di kedua tahun
                bahan_bakar=coal * log(216 / 420 / (300 / 350)),
                faktor_listrik=power * log(0.1 / 0.2),
                proses=0.0,
                tangkap=-43.2)
    assert x["effects"] == pytest.approx(want, abs=1e-9)
    assert sum(x["effects"].values()) == pytest.approx(44.4 - 90.0)
    assert x["processes"] == pytest.approx({"Kiln": -45.6})


# ---- Semua contoh ---------------------------------------------------------------------------------

def total(r, year):
    t = next(t for t in r.result["tables"]["emisi_total"] if t["tahun"] == year)
    return t.get("scope1_co2e", t["scope1"]) + t["scope2_pasar" if an.model(r).p.basis == "pasar" else "scope2"]


@pytest.fixture(scope="module", params=list(EXAMPLES))
def solved(request):
    book = EXAMPLES[request.param][2]()
    names = [s.name for s in book.scenarios]
    return book, {n: calculate(book, n)[1] for n in names}


def test_semua_contoh_tanpa_sisa(solved):
    """Antar dua skenario di tahun akhir, dan antara tahun dasar dan tahun akhir satu skenario."""
    book, runs = solved
    models = {n: an.model(r) for n, r in runs.items()}
    base = next(iter(runs))
    y0, y1 = book.base_year, book.end_year
    pairs = [((base, y1), (n, y1)) for n in runs] + [((n, y0), (n, y1)) for n in runs]
    for (s0, a), (s1, b) in pairs:
        m0, m1 = models[s0], models[s1]
        x = compare(breakdown(m0.p, m0.tables, a, m0.energy), breakdown(m1.p, m1.tables, b, m1.energy))
        diff = total(runs[s1], b) - total(runs[s0], a)
        scale = max(1.0, abs(x["before"]), abs(x["after"]))
        assert x["before"] == pytest.approx(total(runs[s0], a), abs=1e-7 * scale), (s0, a)
        assert sum(x["effects"].values()) == pytest.approx(diff, abs=1e-7 * scale), (s0, a, s1, b)
        assert sum(x["processes"].values()) + x["other"] == pytest.approx(diff, abs=1e-7 * scale)
        assert set(x["effects"]) == set(KEYS)
        if (s0, a) == (s1, b):
            assert all(abs(v) < 1e-7 * scale for v in x["effects"].values()), x["effects"]


# ---- Tampilan di layar, ekspor, dan laporan ---------------------------------------------------------

@pytest.fixture(scope="module")
def cement():
    book = EXAMPLES["semen"][2]()
    return book, [calculate(book, s.name)[1] for s in book.scenarios]


def test_tampilan_terhadap_acuan(cement):
    book, runs = cement
    v = views.build(runs, book, "penyebab", scenario="Harga karbon", year=2050)
    assert v["choice"] | dict(mode="acuan", reference="Acuan", year=2050, chart="wedge") == v["choice"]
    w = v["data"]["wedge"]
    assert len(w["tahun"]) == len(w["acuan"]) == len(w["skenario"]) == book.end_year - book.base_year + 1
    for i in range(len(w["tahun"])):             # lapisan mengisi tepat jarak antara kedua garis
        assert sum(layer["y"][i] for layer in w["lapisan"]) - w["naik"][i] == pytest.approx(w["acuan"][i] - w["skenario"][i], abs=1e-6)
        assert all(layer["y"][i] >= 0 for layer in w["lapisan"]) and w["naik"][i] >= 0
    bars = v["data"]["batang"]
    assert bars[0]["v"] + sum(b["v"] for b in bars[1:-1]) == pytest.approx(bars[-1]["v"])
    causes, per_process, per_year = v["tables"]
    assert [r[0] for r in causes["rows"][1:-1]] == [name for _, name in EFFECTS]
    assert per_process["rows"][-1][-1] == pytest.approx(bars[-1]["v"] - bars[0]["v"])
    assert per_year["rows"][-1][1] == pytest.approx(bars[0]["v"]) and per_year["rows"][-1][-1] == pytest.approx(bars[-1]["v"])


def test_tampilan_antar_tahun(cement):
    book, runs = cement
    v = views.build(runs, book, "penyebab", scenario="Harga karbon", mode="tahun", first=2025, last=2040)
    assert v["data"]["wedge"] is None and v["choice"]["chart"] == "sebab" and len(v["tables"]) == 2
    bars = v["data"]["batang"]
    assert (bars[0]["n"], bars[-1]["n"]) == ("2025", "2040")
    assert bars[0]["v"] + sum(b["v"] for b in bars[1:-1]) == pytest.approx(bars[-1]["v"])


def test_skenario_acuan_sendiri_dibandingkan_antar_tahun(cement):
    """Dibuka saat Acuan yang terpilih, yang tampil bukan deretan nol."""
    book, runs = cement
    assert views.build(runs, book, "penyebab", scenario="Acuan")["choice"]["mode"] == "tahun"
    same = views.build(runs, book, "penyebab", scenario="Acuan", mode="acuan")
    assert same["choice"]["mode"] == "acuan" and any("sama dengan acuan" in str(n) for n in same["notes"])
    assert views.build(runs[:1], book, "penyebab")["choice"]["mode"] == "tahun"


def test_masuk_ke_laporan(cement):
    book, runs = cement
    out = report.compose(book, runs, sections=["penyebab"])
    assert [x["text"] for x in out if x["t"] == "h1"] == ["Penyebab emisi"]
    pictures = [x for x in out if x["t"] == "gambar"]
    wedges = [x for x in pictures if x["view"]["data"]["chart"] == "wedge"]
    steps = [x for x in pictures if x["view"]["data"]["chart"] == "sebab"]
    others = [r.scenario for r in runs if r.scenario != "Acuan"]
    assert [x["view"]["choice"]["scenario"] for x in wedges] == [x["view"]["choice"]["scenario"] for x in steps] == others
    per_year = wedges[0]["tables"]
    assert str(wedges[0]["view"]["sub"]) == f"{others[0]} terhadap Acuan, 2025 sampai 2050"
    assert len(per_year) == 1 and [r[0] for r in per_year[0]["rows"]] == ["2025", "2030", "2035", "2040", "2045", "2050"]
    assert [str(t["title"]).split(" (")[0] for t in steps[0]["tables"]] == ["Penyebab selisih emisi", "Penyebab per proses"]
    alone = report.compose(book, runs, scenarios=["Acuan"], sections=["penyebab"])
    assert [x["view"]["choice"]["mode"] for x in alone if x["t"] == "gambar"] == ["tahun"]


def test_ekspor_excel_mencantumkan_acuan(contoh, tmp_path):
    path = contoh.save_view(str(tmp_path / "sebab.xlsx"), "penyebab", dict(scenario="Harga karbon", year=2050))["path"]
    wb = load_workbook(path)
    text = " ".join(str(c) for ws in wb for r in ws.iter_rows(values_only=True) for c in r if c is not None)
    for wanted in ("Acuan, Harga karbon", "Jumlah produksi", "Penangkapan CO2", "Penyebab per proses", "kelompok teknologi"):
        assert wanted in text, wanted
