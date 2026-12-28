"""V-02 pembanding, V-03 dua mode, V-04 neraca, V-05 penjelasan kegagalan."""
from collections import defaultdict

import pytest
from cases import random_case, to_divo
from manual_acuan import solve_manual

from divo import (BuildLimit, EmissionLimit, Flow, Project, ShareLimit, StockLimit, SupplyLimit, Technology, account,
                  copy_to_plan, optimize)
from divo.example import CCS, CEMENT, CLINKER, LOW, NEW, OLD, example_results, manual_plan, small_cement

SEEDS = range(40)
EXAMPLES = {
    "acuan": dict(), "karbon": dict(carbon=True, biomass=True),
    "batas": dict(carbon=True, biomass=True, cap={2025: 900, 2050: 50}),
}


# ---- V-02: selisih biaya total maksimal 0,01% per tahun ----

@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("vintage", [False, True], ids=["manual", "tahun-pasang"])
def test_v02_pembanding(seed, vintage):
    d = random_case(seed, vintage)
    ref, r = solve_manual(d, cohort=vintage), optimize(to_divo(d))
    broken = [c["tahun"] - 2025 for c in r.conflicts]
    feasible = ref if ref[-1] is not None else ref[:-1]
    if ref[-1] is None:                                 # keduanya harus gagal di tahun pertama yang sama
        assert broken and broken[0] == len(feasible)
    else:
        assert not broken
    for y, (cost, co2) in enumerate(feasible):
        assert r.tables["biaya"][y]["tujuan"] == pytest.approx(cost, rel=1e-4), f"biaya tahun ke-{y}"
        assert r.tables["emisi_total"][y]["scope1"] == pytest.approx(co2, rel=1e-3), f"emisi tahun ke-{y}"


def test_v02_kasus_acak_cukup_beragam():
    """Uji di atas hanya berarti bila datanya benar-benar memakai pilihan yang ada."""
    built, broken, moved = defaultdict(int), 0, 0
    for seed in SEEDS:
        r = optimize(to_divo(random_case(seed, True)))
        broken += bool(r.conflicts)
        moved += any(k[0] == "M" for x in r.decisions.values() for k in x)
        for t in {b["teknologi"] for b in r.tables["pembangunan"]}:
            built[t] += 1
    assert 3 <= broken <= 30 and moved >= 3
    assert all(built[t] >= 3 for t in ("K1", "K2", "G1", "G2", "GT"))


# ---- V-03: selisih energi dan emisi maksimal 0,1% ----

def compare_modes(r):
    a = account(r.project, copy_to_plan(r))
    assert a.mode == "accounting"
    for x, y in zip(r.tables["emisi_total"], a.tables["emisi_total"]):
        for k in ("scope1", "scope2", "co2_biogenik", "ditangkap"):
            assert y[k] == pytest.approx(x[k], rel=1e-3, abs=1e-6), (x["tahun"], k)
    for x, y in zip(r.tables["neraca"], a.tables["neraca"]):
        assert y["pakai"] == pytest.approx(x["pakai"], rel=1e-3, abs=1e-6), (x["tahun"], x["aliran"])
    for x, y in zip(r.tables["biaya"], a.tables["biaya"]):
        assert y["tujuan"] == pytest.approx(x["tujuan"], rel=1e-3)
    return a


@pytest.mark.parametrize("name", EXAMPLES)
def test_v03_contoh(name):
    assert compare_modes(optimize(small_cement(**EXAMPLES[name]))).feasible


@pytest.mark.parametrize("seed", SEEDS)
def test_v03_acak(seed):
    r = optimize(to_divo(random_case(seed, True)))
    if r.feasible:
        compare_modes(r)


def test_v03_kelebihan_produksi_ikut_disalin():
    """Kewajiban memakai 400 GJ (2 GJ per satuan dari B termurah) membuat produksi melebihi permintaan 100."""
    p = simple([SupplyLimit("Wajib pakai", "batu bara", min=400)], end=2026)
    p.techs = p.techs[1:]                               # hanya B: 400 / 2 = 200, kelebihan 100
    r = optimize(p)
    assert r.series("neraca", "kelebihan", aliran="produk")[2025] == pytest.approx(100)
    assert any("berlebih" in n for n in r.notes)
    assert compare_modes(r).series("neraca", "kelebihan", aliran="produk")[2025] == pytest.approx(100)

def test_v03_salinan_bisa_diubah():
    """Pangsa hasil salinan diubah analis: semen klinker rendah menjadi 0, klinker naik."""
    r = optimize(small_cement(carbon=True, biomass=True))
    plan = copy_to_plan(r)
    plan.shares[CEMENT] = {k: (0.0 if k == LOW else 1.0) for k in plan.shares[CEMENT]}
    a = account(r.project, plan)
    assert a.series("neraca", "produksi", aliran=CLINKER)[2050] == pytest.approx(1600 * 0.80)
    assert a.series("neraca", "produksi", aliran=CEMENT)[2050] == pytest.approx(1600)


# ---- V-04: neraca maksimal 0,0001% ----

def runs():
    for kw in EXAMPLES.values():
        r = optimize(small_cement(**kw))
        yield r
        yield account(r.project, copy_to_plan(r))
    yield account(small_cement(biomass=True), manual_plan())
    for seed in range(12):
        yield optimize(to_divo(random_case(seed, True)))


def test_v04_neraca():
    count = 0
    for r in runs():
        if not r.feasible and r.mode == "optimasi":
            continue
        made, used = defaultdict(float), defaultdict(float)
        for u in r.tables["aliran_teknologi"]:
            (made if u["arah"] == "hasil" else used)[u["tahun"], u["aliran"]] += u["jumlah"]
        for b in r.tables["neraca"]:
            key, f = (b["tahun"], b["aliran"]), r.project.flow[b["aliran"]]
            supply = made[key] * f.supply_rate + b["beli"]
            total = max(supply, 1e-3)
            assert supply - used[key] - b["permintaan"] >= -1e-6 * total, key
            if f.price is not None:                     # yang dibeli tidak boleh berlebih
                assert abs(supply - used[key] - b["permintaan"]) <= 1e-6 * total, key
            count += 1
    assert count > 2000


def test_v04_aktivitas_tidak_melebihi_kapasitas():
    for r in runs():
        assert not [v for v in r.violations if v["jenis"] in ("kapasitas", "stok", "neraca")]
        for a in r.tables["aktivitas"]:
            limit = a["kapasitas"] * r.project.tech[a["teknologi"]].rate
            assert a["aktivitas"] <= limit * (1 + 1e-6) + 1e-6, a


# ---- V-05: batas dan tahun yang benar ----

def simple(limits, demand=100, end=2027, **kw):
    flows = [Flow("produk", "ton", demand=demand), Flow("batu bara", "GJ", "energi", price=4, ef_fossil=0.1)]
    techs = [Technology(n, "proses", "produk", {"produk": 1}, {"batu bara": e}, invest=10, existing={2025: 100}, life=50, **kw)
             for n, e in (("A", 3), ("B", 2))]
    return Project("uji", 2025, end, flows, techs, limits, emission_unit="ton CO2")


def report(p):
    r = optimize(p)
    return r, [(c["tahun"], set(c["batas"])) for c in r.conflicts], {(v["tahun"], v["batas"]): round(v["besar"], 6) for v in r.violations}


def test_v05_batas_emisi_terlalu_ketat():
    # Terendah: semua B, 2 GJ x 0,1 x 100 = 20. Batas 2027 = 15 -> lewat 5
    r, conf, vio = report(simple([EmissionLimit("Batas CO2", {2025: 40, 2026: 25, 2027: 15}),
                                  ShareLimit("Tidak terkait", "produk", ["A"], max=0.9)]))
    assert conf == [(2027, {"Batas CO2", "Permintaan produk"})]
    assert vio == {(2027, "Batas CO2"): 5.0}


def test_v05_pangsa_minimum_melebihi_100_persen():
    r, conf, vio = report(simple([ShareLimit("Min A", "produk", ["A"], min={2025: 0.5, 2026: 0.6, 2027: 0.6}),
                                  ShareLimit("Min B", "produk", ["B"], min=0.5)]))
    assert [c[0] for c in conf] == [2026, 2027]
    assert conf[0][1] == {"Min A", "Min B", "Permintaan produk"}
    assert sum(v for (y, _), v in vio.items() if y == 2026) == pytest.approx(10)


def test_v05_pembangunan_dan_permintaan():
    # Stok 200. B lebih hemat (4 per satuan) daripada cicilannya (sekitar 1), jadi 10 dibangun di 2025 -> 210.
    # Permintaan 2026 = 240, pembangunan maksimal 10 -> kurang 20
    r, conf, vio = report(simple([BuildLimit("Pembangunan maksimum", ["A", "B"], max=10)],
                                 demand={2025: 190, 2026: 240, 2027: 240}))
    assert conf[0] == (2026, {"Pembangunan maksimum", "Permintaan produk"})
    assert vio[2026, "Pembangunan maksimum"] == pytest.approx(20, abs=1e-4)


def test_v05_pasokan_dan_stok():
    r, conf, vio = report(simple([SupplyLimit("Pasokan batu bara", "batu bara", max=150)], end=2025))
    assert conf == [(2025, {"Pasokan batu bara", "Permintaan produk"})] and vio == {(2025, "Pasokan batu bara"): 50}
    r, conf, vio = report(simple([StockLimit("Stok maksimum", ["A"], max=60)], end=2025))
    assert conf == [(2025, {"Stok maksimum"})] and vio == {(2025, "Stok maksimum"): 40}


def test_v05_target_emisi_dilonggarkan_sebelum_batas_lain():
    r = example_results()["Target terlalu ketat"]
    assert r.conflicts[0]["tahun"] == 2036
    assert {v["batas"] for v in r.violations} == {"Batas CO2 pabrik"}
    assert {"Batas CO2 pabrik", "Kapasitas CCS maksimum", "Permintaan Semen"} <= set(r.conflicts[0]["batas"])


def test_v05_contoh_semen():
    p = small_cement(carbon=True, biomass=True, cap={2025: 900, 2029: 700, 2030: 100})
    p.limits.append(BuildLimit("Pembangunan CCS", [CCS], max=50))
    p.techs[2].retrofits = []
    r = optimize(p)
    first = r.conflicts[0]
    assert first["tahun"] == 2030 and "Batas CO2 pabrik" in first["batas"]
    assert {OLD, NEW} & {t.name for t in p.techs} and r.series("neraca", "produksi", aliran=CEMENT)[2030] == pytest.approx(1120)
