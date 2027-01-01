"""v1.3 tahap 4: simulasi Monte Carlo (D4-1 sampai D4-5).

Syarat lolos di PRD: rentang nol memberi hasil yang sama dengan hitungan biasa, dan benih yang sama mengulang hasil yang sama.
"""
import json
from dataclasses import replace

import numpy as np
import openpyxl
import pytest

from divo import montecarlo as mc
from divo import sensitivity as sens
from divo import store
from divo.app.objects import EditError
from divo.book import BASE
from divo.examples import EXAMPLES, example
from divo.model import DataError
from divo.store import calculate
from test_v03_layar import folders  # noqa: F401
from test_v12_sensitivitas import ACUAN, SKENARIO, app, tunggu
from test_v13_kurva import api, botol  # noqa: F401

near = lambda x: pytest.approx(x, rel=1e-7, abs=1e-7)


@pytest.fixture(scope="module")
def semen():
    return example("semen", "id")


def chosen(b, scenario, **ranges):
    """[(angka, paling_mungkin)] dari {jenis atau kunci: (bawah, atas[, paling mungkin])}."""
    have = {i.key: i for i in sens.items(b, scenario)}
    out = []
    for key, r in ranges.items():
        x = have[key.replace("__", ":").replace("_", " ")]
        out.append((replace(x, low=r[0], high=r[1]), r[2] if len(r) > 2 else None))
    return out


def neutral(x):
    return x.middle if x.kind in ("hemat", "gas") else 0


# ---- Menarik angka (D4-1) ---------------------------------------------------

def test_sebaran_rata_dan_segitiga_hitungan_tangan():
    u = np.array([0.0, 0.25, 0.5, 0.875, 1.0])
    assert list(mc.quantile(u, -10, 10)) == [-10, -5, 0, 7.5, 10]
    # segitiga 0, 5, 10: separuh luas ada di kiri 5
    assert list(mc.quantile(u, 0, 10, 5)) == near([0, 12.5 ** .5, 5, 7.5, 10])
    assert list(mc.quantile(u, 0, 10, 0)) == near([10 - 10 * (1 - x) ** .5 for x in u])
    assert list(mc.quantile(u, 3, 3)) == [3] * 5 and list(mc.quantile(u, 3, 3, 3)) == [3] * 5


def test_benih_yang_sama_menarik_angka_yang_sama(semen):
    c = chosen(semen, SKENARIO, karbon=(-50, 50), diskonto=(-2, 2, 1))
    one, again, other = mc.draws(c, 40, 7), mc.draws(c, 40, 7), mc.draws(c, 40, 8)
    assert one.shape == (40, 2) and (one == again).all() and (one != other).any()
    assert (mc.draws(c, 60, 7)[:40] == one).all()                 # menambah hitungan tidak mengganti yang sudah ada
    assert (one[:, 0] >= -50).all() and (one[:, 0] <= 50).all() and (abs(one[:, 1]) <= 2).all()


# ---- Syarat lolos -----------------------------------------------------------

def test_rentang_nol_sama_dengan_hitungan_biasa(semen):
    c = [(replace(x, low=neutral(x), high=neutral(x)), None) for x in sens.items(semen, SKENARIO)]
    got = mc.simulate(semen, SKENARIO, ACUAN, c, runs=3, seed=1)
    plain = sens.tornado(semen, SKENARIO, ACUAN, [c[0][0]])["dasar"]
    for k in ("biaya", "emisi", "per_ton"):
        assert got["dasar"][k] == plain[k] and got["nilai"][k] == [plain[k]] * 3 and got["persentil"][k] == near([plain[k]] * 3)
    r, _ = calculate(semen, SKENARIO)
    year = {row["tahun"]: row.get("scope1_co2e", row["scope1"]) + row["scope2"] for row in r.tables["emisi_total"]}
    assert got["tahun"] == sorted(year)
    for k in ("dasar", "p10", "p50", "p90"):
        assert got["emisi_tahun"][k] == near([year[y] for y in got["tahun"]])


def test_benih_yang_sama_mengulang_hasil_dan_proyek_tidak_berubah(semen):
    before = json.dumps(store.to_dict(semen))
    c = chosen(semen, SKENARIO, karbon=(-50, 50), produksi__Semen=(-10, 10))
    one, again = (mc.simulate(semen, SKENARIO, ACUAN, c, runs=12, seed=5) for _ in range(2))
    assert one == again and one["benih"] == 5 and one["n"] == 12
    assert mc.simulate(semen, SKENARIO, ACUAN, c, runs=12, seed=6)["nilai"] != one["nilai"]
    assert json.dumps(store.to_dict(semen)) == before                          # D4-5
    assert json.loads(json.dumps(one)) == one                                  # bisa dikirim ke layar apa adanya


# ---- Hasil (D4-3, D4-4) -----------------------------------------------------

def test_setiap_hitungan_sama_dengan_uji_sensitivitas_di_angka_yang_sama(semen):
    c = chosen(semen, SKENARIO, karbon=(-50, 50))
    got = mc.simulate(semen, SKENARIO, ACUAN, c, runs=2, seed=3)
    v = [row[0] for row in got["tarikan"]]
    row = sens.tornado(semen, SKENARIO, ACUAN, [replace(c[0][0], low=v[0], high=v[1])])["baris"][0]
    for k in ("biaya", "emisi", "per_ton"):
        assert got["nilai"][k] == near([row["bawah"][k], row["atas"][k]])


def test_produksi_menskala_biaya_dan_emisi_seperti_hitungan_tangan(api):
    botol(api)
    b = api.s.book
    got = mc.simulate(b, "Acuan", "Acuan", chosen(b, "Acuan", produksi__Botol=(-10, 10)), runs=20, seed=2)
    f = [1 + row[0] / 100 for row in got["tarikan"]]
    base = got["dasar"]
    assert got["nilai"]["emisi"] == near([base["emisi"] * x for x in f]) and got["nilai"]["biaya"] == near([base["biaya"] * x for x in f])
    assert got["persentil"]["emisi"] == near(list(np.percentile([base["emisi"] * x for x in f], [10, 50, 90])))
    assert got["emisi_tahun"]["p50"][0] == near(100 * 7.5 * 0.0561 * float(np.median(f)))
    assert got["persentil"]["per_ton"] is None and got["nilai"]["per_ton"] == [None] * 20      # acuan sama dengan skenario


def test_seberapa_sering_teknologi_dipasang(api):
    botol(api)
    b = api.s.book
    got = mc.simulate(b, "Acuan", "Acuan", chosen(b, "Acuan", harga__Listrik=(-60, 0)), runs=40, seed=4)
    # Pemilihan teknologi memakai diskonto perusahaan 10% (b = cicilannya), bukan diskonto sosial.
    # Listrik dipakai bila 500b + 5 + 1,2 p < 300b + 10 + 60, yaitu p < (65 - 200b) / 1,2
    b10 = .1 * 1.1 ** 20 / (1.1 ** 20 - 1)
    limit = ((65 - 200 * b10) / 1.2 / 70 - 1) * 100
    cheap = sum(row[0] < limit for row in got["tarikan"])
    often = {t["nama"]: (t["kali"], t["dasar"]) for t in got["teknologi"]}
    assert 0 < cheap < 40 and often["Tungku listrik"] == (cheap, None) and often["Tungku gas"] == (40 - cheap, 2025)
    assert often["Cetak tipis"] == (0, None) and [t["kali"] for t in got["teknologi"]] == sorted((t["kali"] for t in got["teknologi"]), reverse=True)


def test_tahun_pertama_dipasang_dalam_P10_P50_P90(semen):
    got = mc.simulate(semen, SKENARIO, SKENARIO, chosen(semen, SKENARIO, karbon=(-50, 50)), runs=8, seed=2)
    plain, _ = calculate(semen, SKENARIO)
    first = {}
    for row in plain.tables["pembangunan"]:
        if row["kapasitas"] > 1e-6:
            first[row["teknologi"]] = min(row["tahun"], first.get(row["teknologi"], 9999))
    for t in got["teknologi"]:
        assert t["dasar"] == first.get(t["nama"])
        assert (t["tahun"] is None) == (t["kali"] == 0)
        if t["tahun"]:
            assert t["tahun"] == sorted(t["tahun"]) and all(isinstance(y, int) and 2025 <= y <= 2050 for y in t["tahun"])

    # satu nilai saja di rentang: ketiga tingkat sama dengan tahun di hitungan itu
    fixed = mc.simulate(semen, SKENARIO, SKENARIO, chosen(semen, SKENARIO, karbon=(0, 0)), runs=3, seed=2)
    assert {t["nama"]: t["tahun"] for t in fixed["teknologi"] if t["kali"]} == {n: [y] * 3 for n, y in first.items()}


def test_mode_accounting_tidak_menghitung_pilihan_teknologi(semen):
    got = mc.simulate(semen, "Rencana analis", ACUAN, chosen(semen, "Rencana analis", produksi__Semen=(-10, 10)), runs=2, seed=1)
    assert got["teknologi"] is None and len(got["nilai"]["biaya"]) == 2


def test_batas_yang_dilanggar_dan_hitungan_gagal_dilaporkan(semen, monkeypatch):
    c = chosen(semen, "Target terlalu ketat", karbon=(-10, 10)) if any(x.kind == "karbon" for x in sens.items(semen, "Target terlalu ketat")) else chosen(semen, "Target terlalu ketat", diskonto=(-1, 1))
    got = mc.simulate(semen, "Target terlalu ketat", "Target terlalu ketat", c, runs=3, seed=1)
    assert got["melanggar"] == 3 and got["gagal"] == 0

    real, calls = store.Book.run, []

    def flaky(self, name, tick=None, change=None):
        calls.append(name)
        if len(calls) == 3:                                  # hitungan kedua sesudah hitungan tanpa perubahan
            raise DataError(["angka tidak masuk akal"])
        return real(self, name, tick, change=change) if change else real(self, name, tick)

    monkeypatch.setattr(store.Book, "run", flaky)
    got = mc.simulate(semen, SKENARIO, SKENARIO, chosen(semen, SKENARIO, karbon=(-10, 10)), runs=4, seed=1)
    assert got["gagal"] == 1 and got["n"] == 4 and len(got["nilai"]["biaya"]) == 3 == len(got["tarikan"])


@pytest.mark.parametrize("bad", [dict(low=10, high=-10), dict(low=0, high=10, likely=20), dict(low=-200, high=0), dict(low=None, high=1),
                                 dict(runs=1), dict(runs=10001), dict(runs=2.5), dict(seed=-1), dict(seed=1.5), dict(none=True)])
def test_isian_yang_tidak_masuk_akal_ditolak(semen, bad):
    have = {i.key: i for i in sens.items(semen, SKENARIO)}
    c = [] if bad.get("none") else [(replace(have["karbon"], low=bad.get("low", -1), high=bad.get("high", 1)), bad.get("likely"))]
    with pytest.raises(sens.SensError):
        mc.simulate(semen, SKENARIO, ACUAN, c, runs=bad.get("runs", 3), seed=bad.get("seed", 1))


@pytest.mark.parametrize("key", list(EXAMPLES))
def test_semua_contoh_bisa_disimulasikan(key):
    b = example(key, "id")
    sc = b.scenarios[-1].name
    c = [(x, None) for x in sens.items(b, sc)]
    got = mc.simulate(b, sc, b.scenarios[0].name, c, runs=3, seed=1)
    assert got["gagal"] == 0 and len(got["nilai"]["biaya"]) == 3 and len(got["emisi_tahun"]["p50"]) == len(got["tahun"])


# ---- Di aplikasi ------------------------------------------------------------

ITEMS = [dict(key="karbon", low=-50, high=50), dict(key="diskonto", low=-2, high=2, likely=0)]


def test_simulasi_di_aplikasi_sama_dengan_mesinnya_dan_bisa_diekspor(tmp_path):
    a = app()
    before = json.dumps(store.to_dict(a.s.book))
    assert a.sens_start(scenario=SKENARIO, reference=ACUAN, mode="mc", items=ITEMS, runs=6, seed=9)["dari"] == 2 * 7
    got = tunggu(a)
    assert not got["galat"] and not got["batal"] and got["hasil"]["jenis"] == "mc"
    c = chosen(a.s.book, SKENARIO, karbon=(-50, 50), diskonto=(-2, 2, 0))
    assert got["hasil"] == mc.simulate(a.s.book, SKENARIO, ACUAN, c, runs=6, seed=9)
    assert json.dumps(store.to_dict(a.s.book)) == before

    path = a.sens_save(str(tmp_path / "mc.xlsx"))["path"]
    w = openpyxl.load_workbook(path)
    text = [[c.value for c in row] for ws in w for row in ws.iter_rows()]
    flat = [v for row in text for v in row if v is not None]
    h = got["hasil"]
    assert any(row[0] == "Biaya total" and pytest.approx(h["persentil"]["biaya"]) == row[3:6] for row in text)
    assert any("benih acak 9" in str(v) for v in flat) and "Seberapa sering teknologi dipasang" in flat
    assert sum(1 for row in text if row[0] in range(1, 7) and isinstance(row[1], float)) >= 6        # semua hitungan ikut


def test_simulasi_bisa_dibatalkan():
    a = app()
    a.sens_start(scenario=SKENARIO, reference=ACUAN, mode="mc", items=ITEMS, runs=5000, seed=1)
    assert a.sens_stop()["ok"]
    got = tunggu(a)
    assert got["batal"] and got["hasil"] is None


def test_bawaan_500_hitungan_dan_salah_isian_ditolak_sebelum_mulai():
    a = app()
    assert a.sens_start(scenario=SKENARIO, reference=ACUAN, mode="mc", items=ITEMS)["dari"] == 2 * 501
    a.sens_stop()
    tunggu(a)
    with pytest.raises(EditError):
        a.sens_start(scenario=SKENARIO, reference=ACUAN, mode="mc", items=ITEMS, runs=0)
