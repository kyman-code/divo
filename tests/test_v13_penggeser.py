"""v1.3 tahap 3: penggeser parameter (D3-3, D3-4).

Memakai model "Kaca" dari test_v04_analisis. Skenario Acuan belum punya harga karbon, skenario Karbon 250 USD/t.
"""
import pytest

from divo.app.objects import EditError
from divo.examples import EXAMPLES
from divo.store import to_dict
from test_v03_layar import calc, folders  # noqa: F401
from test_v04_analisis import api, contoh, kaca  # noqa: F401

near = lambda x: pytest.approx(x, rel=1e-6, abs=1e-6)


def items(api, scenario="Acuan"):
    return {x["key"]: x for x in api.slide_items(scenario)["daftar"]}


def slide(api, values, scenario="Acuan", year=2027):
    return api.slide(scenario, values, year)


def test_daftar_angka_kunci(kaca):
    got = kaca.slide_items("Acuan")
    have = items(kaca)
    assert {"karbon_baru", "diskonto", "harga:Gas", "harga:Listrik", "produksi:Kaca", "investasi:Tungku gas"} <= set(have)
    assert "karbon" not in have and "karbon" in items(kaca, "Karbon") and "karbon_baru" not in items(kaca, "Karbon")
    assert got["paling_banyak"] == 6 and 1 <= len(got["bawaan"]) <= 6 and set(got["bawaan"]) <= set(have)
    assert have["harga:Gas"]["low"] < 0 < have["harga:Gas"]["high"] and have["karbon_baru"]["low"] == 0


def test_tanpa_digeser_sama_dengan_hasil_proyek(kaca):
    d = slide(kaca, {})
    assert d["angka"]["emisi"] == near(d["asal"]["emisi"]) and d["angka"]["biaya"] == near(d["asal"]["biaya"])
    assert d["tahun"] == [2024, 2025, 2026, 2027][-len(d["tahun"]):] and d["emisi"] == near(d["emisi_asal"]) and d["berubah"] == []


def test_produksi_naik_separuh(kaca):
    d = slide(kaca, {"produksi:Kaca": 50})
    assert d["emisi"][-1] == near(1.5 * d["emisi_asal"][-1]) and d["angka"]["biaya"] > d["asal"]["biaya"]
    assert d["kurva"]["data"]["cara"] == "urut" and d["kurva"]["data"]["emisi_awal"] == near(d["emisi"][-1])


def test_harga_karbon_baru_mengubah_pilihan(kaca):
    d = slide(kaca, {"karbon_baru": 200})
    assert "Tungku listrik" in d["berubah"] and d["emisi"][-1] < d["emisi_asal"][-1]


def test_menggeser_tidak_mengubah_proyek(kaca):
    before, undo = to_dict(kaca.s.book), len(kaca.s.undo_)
    slide(kaca, {"harga:Gas": 40, "produksi:Kaca": -10, "diskonto": 2, "karbon_baru": 100})
    assert to_dict(kaca.s.book) == before and len(kaca.s.undo_) == undo


@pytest.mark.parametrize("values,scenario", [
    ({"harga:Gas": 40, "produksi:Kaca": 10}, "Acuan"), ({"karbon_baru": 150, "diskonto": -3}, "Acuan"),
    ({"karbon": -40, "harga:Listrik": -25, "investasi:Tungku listrik": -30}, "Karbon")])
def test_disimpan_ke_skenario_hasilnya_sama_dengan_digeser(kaca, values, scenario):
    d = slide(kaca, values, scenario)
    kaca.slide_save(scenario, values)
    calc(kaca)
    after = slide(kaca, {}, scenario)
    for k in ("biaya", "emisi"):
        assert after["angka"][k] == near(d["angka"][k]), k
    assert after["emisi"] == near(d["emisi"])


def test_disimpan_hanya_ke_skenario_itu_dan_bisa_diurungkan(kaca):
    before = to_dict(kaca.s.book)
    said = kaca.slide_save("Karbon", {"harga:Gas": 40})
    assert said == dict(ditulis=1)                       # server menambahkan keadaan proyek ke jawaban berbentuk dict
    changed = {c[0] for c in to_dict(kaca.s.book)["cells"]} - set()
    assert [c for c in to_dict(kaca.s.book)["cells"] if c[0] != "Karbon"] == [c for c in before["cells"] if c[0] != "Karbon"]
    assert "Karbon" in changed
    kaca.undo()
    assert to_dict(kaca.s.book) == before


def test_isian_yang_salah_ditolak(kaca):
    for values, text in (({"harga:Gas": 500}, "di luar"), ({"tidak ada": 1}, "tidak ada"), ({"harga:Gas": "x"}, "angka")):
        with pytest.raises(EditError, match=text):
            slide(kaca, values)
    seven = ["harga:Gas", "harga:Listrik", "produksi:Kaca", "investasi:Tungku gas", "investasi:Tungku listrik", "diskonto", "karbon_baru"]
    with pytest.raises(EditError, match="6"):
        slide(kaca, dict.fromkeys(seven, 1))
    with pytest.raises(EditError):
        kaca.slide_save("Acuan", {})


@pytest.mark.parametrize("key", list(EXAMPLES))
def test_semua_contoh_setiap_penggeser_bisa_dipakai_dan_disimpan(api, key):
    """Setiap jenis penggeser di setiap contoh: hasil geser = hasil sesudah disimpan."""
    api.example(key)
    scenario = api.s.book.scenarios[0].name
    have = items(api, scenario)
    by_kind = {}
    for k, x in have.items():
        by_kind.setdefault(x["kind"], k)
    values = {k: (100 if x == "karbon_baru" else 2 if x == "diskonto" else 15) for x, k in list(by_kind.items())[:6]}
    d = slide(api, values, scenario, None)
    api.slide_save(scenario, values)
    after = slide(api, {}, scenario, None)
    assert after["emisi"] == pytest.approx(d["emisi"], rel=1e-6, abs=1e-3), values
    assert after["angka"]["biaya"] == pytest.approx(d["angka"]["biaya"], rel=1e-6, abs=1e-3), values
