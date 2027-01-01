"""Tahap 1 v1.3: optimasi seluruh periode. Angka model kecilnya dihitung tangan."""
import pytest

from cases import random_case, to_divo
from divo.examples import EXAMPLES
from divo.horizon import optimize_horizon, total_cost
from divo.model import BuildLimit, EmissionLimit, Flow, Project, Technology, at
from divo.run import optimize
from divo.book import View
from divo.physics import crf
from test_v11_aset import acak_aset, aset_divo

A = crf(0.1, 20)            # cicilan per satuan investasi: diskonto 10%, umur 20 tahun


def plant(name, co2, invest, opex, **kw):
    return Technology(name, "Proses", "P", {"P": 1.0}, {}, process_co2=co2, invest=invest, opex=opex, life=20, discount=0.1, **kw)


def project(techs, years, limits=(), price=0.0, demand=100.0):
    return Project("kecil", years[0], years[-1], [Flow("P", "t", "produk", demand=demand)], list(techs), list(limits),
                   carbon_price=price, emission_unit="t CO2")


def builds(r, tech):
    return list(r.series("pembangunan", "kapasitas", teknologi=tech).values())


def emissions(r):
    return list(r.series("emisi_total", "scope1").values())


def discounted(costs, rate=0.05):
    return sum(c / (1 + rate) ** i for i, c in enumerate(costs))


# ---- Melihat tahun berikutnya --------------------------------------------------------------------------------

def bertahap():
    """Batas emisi turun tajam di tahun ketiga, sedangkan pabrik bersih hanya bisa dibangun 40 per tahun."""
    return project([plant("Lama", 1.0, 0, 1.0, existing={2019: 100}, start=2100), plant("Bersih", 0.0, 10, 2.0)],
                   (2025, 2027), [BuildLimit("Bangun bersih", ["Bersih"], max=40),
                                  EmissionLimit("Batas CO2", max={2025: 100, 2026: 100, 2027: 20})])


def test_tahun_demi_tahun_terlambat_membangun():
    r = optimize(bertahap())
    assert [c["tahun"] for c in r.conflicts] == [2027]


def test_seluruh_periode_membangun_lebih_awal():
    r = optimize_horizon(bertahap())
    assert not r.conflicts and not r.violations
    assert builds(r, "Bersih") == pytest.approx([0, 40, 40])
    assert emissions(r) == pytest.approx([100, 100, 20])


def test_biaya_terdiskonto_sama_dengan_hitungan_tangan():
    """Cicilan hanya dihitung untuk tahun di dalam periode, jadi investasi menjelang akhir tidak dirugikan."""
    a = 10 * A
    assert total_cost(optimize_horizon(bertahap())) == pytest.approx(discounted([100, 100 + 40 * a, 20 + 160 + 80 * a]))


def terkunci():
    """Harga karbon naik sedikit sesudah tahun pertama: cukup untuk membuat pabrik bersih lebih murah sepanjang umur,
    tetapi tidak cukup untuk mengganti pabrik yang sudah terlanjur dibangun."""
    return project([plant("Kotor", 1.0, 1, 1.0), plant("Bersih", 0.0, 10, 1.0)], (2025, 2034), price={2025: 0.5, 2026: 1.15, 2034: 1.15})


def test_seluruh_periode_tidak_terkunci_pada_pabrik_kotor():
    once, whole = optimize(terkunci()), optimize_horizon(terkunci())
    assert builds(once, "Kotor")[0] == pytest.approx(100) and sum(builds(once, "Bersih")) == pytest.approx(0)
    assert builds(whole, "Bersih")[0] == pytest.approx(100) and sum(builds(whole, "Kotor")) == pytest.approx(0)
    assert total_cost(whole) == pytest.approx(discounted([100 * (10 * A + 1)] * 10))
    assert total_cost(whole) < total_cost(once)


def test_batas_laju_dengan_dasar_minimum_dipatuhi_persis():
    """R(t) <= 1,2 x max(R(t-1), 10) mulai tahun kedua. Dengan tahun awal paling banyak 12, hasilnya paling banyak
    12 + 14,4 + 17,28 + 20,74 = 64,4 dalam empat tahun."""
    def laju(cap):
        return project([plant("Lama", 1.0, 0, 1.0, existing={2019: 100}, start=2100), plant("Bersih", 0.0, 10, 2.0)], (2025, 2028),
                       [BuildLimit("Laju bersih", ["Bersih"], growth_max=0.2, seed=10), BuildLimit("Awal", ["Bersih"], max={2025: 12, 2026: 1000}),
                        EmissionLimit("Batas CO2", max={2025: 100, 2027: 100, 2028: cap})])

    r = optimize_horizon(laju(36))
    assert not r.conflicts and not r.violations and emissions(r)[-1] == pytest.approx(36)
    last = 0.0
    for new in builds(r, "Bersih"):
        assert new <= 1.2 * max(last, 10) + 1e-6
        last = new
    tight = optimize_horizon(laju(30))                  # butuh 70, di atas 64,4
    assert [c["tahun"] for c in tight.conflicts] == [2028] and tight.violations


def test_batas_yang_mustahil_dilaporkan():
    p = bertahap()
    p.limits[0] = BuildLimit("Bangun bersih", ["Bersih"], max=30)          # tiga tahun hanya cukup untuk 90 dari 100
    p.limits[1] = EmissionLimit("Batas CO2", max={2025: 100, 2026: 100, 2027: 0})
    r = optimize_horizon(p)
    assert r.conflicts and any("Batas CO2" in c["batas"] or "Bangun bersih" in c["batas"] for c in r.conflicts)
    assert [v["tahun"] for v in r.violations] and len(r.decisions) == 3


def test_harga_dan_batas_mentok_dilaporkan():
    r = optimize_horizon(bertahap())
    assert any(a["batas"] == "Batas CO2" and a["tahun"] == 2027 and a["harga"] > 0 for a in r.active)
    assert {x["tahun"] for x in r.prices} == {2025, 2026, 2027}


# ---- Tidak pernah lebih mahal daripada tahun demi tahun ------------------------------------------------------

def never_worse(p):
    once = optimize(p)
    if once.conflicts:
        return False
    whole = optimize_horizon(p)
    assert not whole.conflicts and not whole.violations, p.name
    assert total_cost(whole) <= total_cost(once) * (1 + 1e-6) + 1e-6, p.name
    return True


@pytest.mark.parametrize("awal", range(0, 80, 20))
def test_tidak_lebih_mahal_pada_proyek_acak(awal):
    compared = sum(never_worse(to_divo(random_case(seed, vintage=seed % 2 == 1))) for seed in range(awal, awal + 20))
    assert compared > 0


@pytest.mark.parametrize("awal", range(0, 80, 20))
def test_tidak_lebih_mahal_dengan_pensiun_dini_dan_perpanjangan(awal):
    compared = sum(never_worse(aset_divo(acak_aset(seed))) for seed in range(awal, awal + 20))
    assert compared > 0


@pytest.mark.parametrize("name", sorted(EXAMPLES))
def test_tidak_lebih_mahal_pada_contoh(name):
    book = EXAMPLES[name][2]()
    for s in book.scenarios:
        if s.mode == "optimasi":
            never_worse(View(book, s.name).build()[0])


def with_growth(p, seed):
    """Batas laju dengan dasar minimum pada satu teknologi, supaya jalur pilihan ya/tidak ikut diuji."""
    tech = p.techs[seed % len(p.techs)].name
    size = max(at(p.flow[p.tech[tech].output].demand, p.base_year), 1.0)
    p.limits.append(BuildLimit("Laju uji", [tech], growth_max=0.3, seed=0.5 * size))
    return p


@pytest.mark.parametrize("awal", range(0, 60, 15))
def test_tidak_lebih_mahal_dengan_batas_laju(awal):
    compared = sum(never_worse(with_growth(to_divo(random_case(seed, vintage=False)), seed)) for seed in range(awal, awal + 15))
    assert compared > 0
