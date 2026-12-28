"""v1.1 tahap 2: rincian biaya, pensiun dini, dan perpanjangan umur di mesin hitung."""
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

from cases import YEAR0, acak_aset, aset_divo
from divo import optimize
from divo.model import DataError, Flow, Project, Technology
from divo.run import Plan, account, copy_to_plan
from manual_aset import hitung

# sum() membulatkan pecahan dengan cara lain sejak Python 3.12; lihat tools/sidik_solver.py
SIDIK = json.loads((Path(__file__).parent / ("sidik_v10.json" if sys.version_info >= (3, 12) else "sidik_v10_py311.json")).read_text("utf-8"))


@pytest.mark.parametrize("bagian", range(8))
def test_p2_persoalan_ke_solver_sama_dengan_v10(bagian):
    """Sidik setiap persoalan dibuat dengan kode v1.0.0 (tools/sidik_solver.py)."""
    sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
    from sidik_solver import fingerprints
    got = fingerprints(bagian=(bagian, 8))
    assert got and all(SIDIK[k] == v for k, v in got.items())


@pytest.mark.parametrize("awal", range(0, 400, 25))
def test_p7_sama_dengan_hitungan_pembanding(awal):
    """400 proyek acak, setiap tahun: biaya, rinciannya, kapasitas, pensiun, perpanjangan, dan emisi."""
    for seed in range(awal, awal + 25):
        d = acak_aset(seed)
        ref, r = hitung(d), optimize(aset_divo(d))
        for y, q in enumerate(ref):
            year = YEAR0 + y
            if q is None:
                assert r.conflicts[0]["tahun"] == year, seed
                break
            b, cap = r.tables["biaya"][y], Counter()
            for a in r.tables["aktivitas"]:
                if a["tahun"] == year:
                    cap[a["teknologi"]] += a["kapasitas"]
            gone = [x for x in r.tables["pensiun"] if x["tahun"] == year]
            of = lambda cara, n: sum(x["kapasitas"] for x in gone if x["cara"] == cara and x["teknologi"] == n)
            pairs = [("biaya", b["tujuan"], q["biaya"]), ("tetap", b["operasi_tetap"], q["tetap"]), ("bongkar", b["pembongkaran"], q["bongkar"]),
                     ("sisa", b["nilai_sisa"], q["sisa"]), ("nilai", sum(x["sisa_nilai"] for x in gone if x["cara"] == "dini"), q["nilai"]),
                     ("emisi", r.tables["emisi_total"][y]["scope1"], q["emisi"]),
                     ("panjang", sum(x["kapasitas"] for x in r.tables["perpanjangan"] if x["tahun"] == year), q["diperpanjang"])]
            for n in d["alat"]:
                pairs += [(n, cap[n], q["kapasitas"][n]), (f"{n} dini", of("dini", n), q["dini"][n]), (f"{n} habis", of("umur", n), q["habis"][n])]
            size = max(1.0, *(cap.values()))
            for name, a, z in pairs:
                assert abs(a - z) <= 1e-6 * max(size, abs(z)), (seed, year, name, a, z)


# ---- Hitungan tangan --------------------------------------------------------

def pabrik(replace="alami", **kw):
    """Satu pabrik tua 100 t (dipasang 2015, umur 20) dan satu pabrik baru yang boleh dibangun. Permintaan 100 t."""
    old = dict(existing={2015: 100.0}, life=20, opex=10.0, fixed=30.0, discount=0.0, buildable=False, replace=replace) | kw.pop("old", {})
    new = dict(invest=200.0, life=10, discount=0.0, opex=5.0) | kw.pop("new", {})
    return Project("tangan", 2025, 2027, [Flow("produk", "t", "produk", demand=100.0), Flow("bara", "GJ", "energi", price=2.0, ef_fossil=0.1)],
                   [Technology("Lama", "p", "produk", {"produk": 1.0}, {"bara": 5.0}, **old), Technology("Baru", "p", "produk", {"produk": 1.0}, {"bara": 3.0}, **new)], [], **kw)


def cap(r, year, tech):
    return sum(x["kapasitas"] for x in r.tables["aktivitas"] if x["tahun"] == year and x["teknologi"] == tech)


def test_tangan_pensiun_dini_karena_biaya_tetap():
    """Lama: jalan 10 + 5 x 2 = 20, tetap 30, jadi 50 per t. Baru: cicilan 200 / 10 = 20, jalan 5 + 3 x 2 = 11, jadi 31 per t."""
    r = optimize(pabrik("dini"))
    assert cap(r, 2025, "Lama") == pytest.approx(100) and cap(r, 2026, "Lama") == 0 and cap(r, 2026, "Baru") == pytest.approx(100)
    # 2025 adalah tahun awal: stoknya data, jadi Lama tetap berdiri (30) dan pilihan termurah menjalankannya (20), bukan membangun (31)
    # `tujuan` hanya memuat cicilan yang diputuskan tahun itu, jadi 2027 tinggal biaya jalan 11; cicilan 20-nya tetap dibayar
    assert [round(x["tujuan"], 6) for x in r.tables["biaya"]] == [5000, 3100, 1100]
    assert [round(x["cicilan_semua"], 6) for x in r.tables["biaya"]] == [0, 2000, 2000]
    (x,) = r.tables["pensiun"]
    assert (x["tahun"], x["teknologi"], x["cara"], x["sisa_umur"]) == (2026, "Lama", "dini", 9) and x["kapasitas"] == pytest.approx(100)


def test_tangan_pensiun_alami_menunggu_umurnya():
    """Tanpa izin pensiun dini, biaya tetap 30 tetap dibayar, sehingga Baru (31) kalah dari biaya jalan Lama (20)."""
    r = optimize(pabrik("alami"))
    assert [round(x["tujuan"], 6) for x in r.tables["biaya"]] == [5000, 5000, 5000] and not r.tables["pensiun"]


def test_tangan_bunga_pembongkaran_menahan_pensiun_dini():
    """Membongkar 9 tahun lebih awal memajukan 1.000 per t. Dengan bunga 10% setahun itu 100, di atas penghematan 50 - 31 = 19."""
    r = optimize(pabrik("dini", old=dict(dismantle=1000.0, discount=0.1)))
    assert not r.tables["pensiun"] and cap(r, 2027, "Lama") == pytest.approx(100)
    r = optimize(pabrik("dini", old=dict(dismantle=100.0, discount=0.1)))      # bunganya 10, di bawah 19
    assert sum(x["pembongkaran"] for x in r.tables["pensiun"]) == pytest.approx(100 * 100)


def test_tangan_sisa_nilai_garis_lurus():
    """Investasi 400 per t, umur 20, dipasang 2015: pada 2026 sisa umurnya 9, jadi sisa nilainya 400 x 9/20 = 180 per t."""
    r = optimize(pabrik("dini", old=dict(invest=400.0)))
    assert sum(x["sisa_nilai"] for x in r.tables["pensiun"]) == pytest.approx(180 * 100)


@pytest.mark.parametrize("biaya, pilih", [(50.0, "Lama"), (200.0, "Baru")])
def test_tangan_perpanjangan_umur(biaya, pilih):
    """Umurnya habis 2026. Diperpanjang 5 tahun: 50/5 + 50 = 60 kalah dari 31, kecuali biaya tetapnya nol: 10 + 20 = 30 menang; 200/5 + 20 = 60 kalah."""
    r = optimize(pabrik("perpanjang", old=dict(existing={2006: 100.0}, fixed=0.0, extend_cost=biaya, extend_years=5)))
    assert cap(r, 2026, pilih) == pytest.approx(100) and cap(r, 2027, pilih) == pytest.approx(100)
    if pilih == "Lama":
        (x,) = r.tables["perpanjangan"]
        assert (x["tahun"], x["sampai"]) == (2026, 2031) and x["investasi"] == pytest.approx(5000)
        assert r.tables["biaya"][1]["cicilan_perpanjangan"] == pytest.approx(1000)
    else:
        assert not r.tables["perpanjangan"] and r.tables["pensiun"][0]["cara"] == "umur"


def test_tangan_rincian_investasi_masa_bangun_dan_penurunan():
    """Alat 200, pemasangan 60, infrastruktur 40; masa bangun 2 tahun, bunga 10%; turun 10% per tahun."""
    new = dict(invest=200.0, install=60.0, infra=40.0, lead=2, discount=0.1, life=10, learning=0.1)
    r = optimize(pabrik("alami", old=dict(existing={2006: 100.0}), new=new))
    b = r.tables["biaya"][1]                             # dibangun 2026, satu tahun sesudah tahun dasar: 300 x 0,9 = 270 per t
    bayar = 0.1 / (1 - 1.1 ** -10)
    muka = (1.1 ** 0.5 + 1.1 ** 1.5) / 2
    assert b["investasi"] == pytest.approx(27000)
    assert [b[f"cicilan_{k}"] for k in ("alat", "pemasangan", "infrastruktur")] == pytest.approx([18000 * bayar, 5400 * bayar, 3600 * bayar])
    assert b["cicilan_bunga"] == pytest.approx(27000 * bayar * (muka - 1))
    assert b["cicilan_semua"] == pytest.approx(27000 * bayar * muka)


def test_tangan_ketersediaan_beban_minimum_dan_penuaan():
    """Ketersediaan 80%: untuk 100 t perlu 125 t. Penurunan kinerja 2%: pemakaian 5 x 1,02^11 pada umur 11."""
    r = optimize(pabrik("alami", old=dict(existing={2006: 100.0}), new=dict(available=0.8)))
    assert cap(r, 2026, "Baru") == pytest.approx(125)
    r = optimize(pabrik("alami", old=dict(aging=0.02)))
    assert r.series("neraca", "pakai", aliran="bara")[2026] == pytest.approx(500 * 1.02 ** 11)
    r = optimize(pabrik("alami", old=dict(least=0.4, fixed=0.0, opex=100.0)))      # Lama mahal, tetapi wajib jalan 40%
    assert {x["teknologi"]: x["aktivitas"] for x in r.tables["aktivitas"] if x["tahun"] == 2026 and x["aktivitas"]} == pytest.approx({"Lama": 40, "Baru": 60})


def test_beban_minimum_yang_buntu_disebut_namanya():
    """Permintaan 50 t bisa dibuat Baru dengan 15 t CO2, tetapi Lama wajib jalan 90 t, yaitu 45 t CO2. Batasnya 20."""
    p = pabrik("alami", old=dict(least=0.9))
    p.flows[0].demand = 50.0
    p.flows[0].price = None
    from divo.model import EmissionLimit
    p.limits.append(EmissionLimit("Batas CO2", 20.0))
    r = optimize(p)
    assert r.conflicts and any("Beban minimum Lama" in str(x) for x in r.conflicts[0]["batas"]) and "Batas CO2" in r.conflicts[0]["batas"]


def test_tahun_mulai_tersedia():
    r = optimize(pabrik("dini", new=dict(start=2027)))
    assert cap(r, 2026, "Baru") == 0 and cap(r, 2027, "Baru") == pytest.approx(100)


@pytest.mark.parametrize("seed", range(60))
def test_s04_salinan_accounting_sama_termasuk_pensiun_dan_perpanjangan(seed):
    r = optimize(aset_divo(acak_aset(seed)))
    if r.conflicts:
        return
    again = account(r.project, copy_to_plan(r))
    for table, cols in (("biaya", ("tujuan", "biaya_sistem", "operasi_tetap", "pembongkaran")), ("emisi_total", ("scope1",))):
        for a, b in zip(r.tables[table], again.tables[table]):
            assert [b[c] for c in cols] == pytest.approx([a[c] for c in cols], rel=1e-6, abs=1e-6)
    for table in ("pensiun", "perpanjangan"):
        total = lambda x: sum(q["kapasitas"] for q in x.tables[table])
        assert total(again) == pytest.approx(total(r), rel=1e-6, abs=1e-6)


def test_accounting_yang_tertua_lebih_dulu():
    p = pabrik("dini", old=dict(existing={2015: 60.0, 2020: 40.0}))
    r = account(p, Plan(shares={"produk": {"Lama": 0.3, "Baru": "sisanya"}}, early={"Lama": {2026: 70.0}}))
    assert {x["dibangun"]: x["kapasitas"] for x in r.tables["pensiun"]} == pytest.approx({2015: 60, 2020: 10})
    r = account(p, Plan(shares={"produk": {"Lama": 0.0, "Baru": "sisanya"}}, early={"Lama": {2026: 500.0}}))
    assert sum(x["kapasitas"] for x in r.tables["pensiun"]) == pytest.approx(100) and any("diminta 500" in str(n) for n in r.notes)


@pytest.mark.parametrize("isi, kata", [(dict(replace="entah"), "ergantian"), (dict(least=0.9, available=0.5), "minimum"), (dict(lead=1.5), "angun"), (dict(replace="perpanjang", extend_years=0), "erpanjang")])
def test_isian_yang_salah_dijelaskan(isi, kata):
    with pytest.raises(DataError) as e:
        optimize(pabrik("alami", new=isi))
    assert kata in str(e.value)
