"""Contoh ketiga: sisi pasokan (PLN, PLTS atap, PPA, REC, kogenerasi) dan sisi permintaan dioptimasi bersama."""
import pytest

from divo import store
from divo.examples import example

ACUAN, PERMINTAAN, PASOKAN, KEDUANYA, TARGET = "Acuan", "Permintaan saja", "Pasokan saja", "Pasokan dan permintaan", "Target emisi"


@pytest.fixture(scope="module")
def hasil():
    b = example("pasokan")
    assert [p for s in b.scenarios for p in b.check(s.name)] == []
    out = {s.name: store.calculate(b, s.name)[0] for s in b.scenarios}
    assert list(out) == [ACUAN, PERMINTAAN, PASOKAN, KEDUANYA, TARGET] and not any(r.conflicts for r in out.values())
    return b, out


def ongkos(r):
    return sum(c["tujuan"] for c in r.tables["biaya"])


def emisi(r):
    return sum(e["scope1"] + e["scope2_pasar"] for e in r.tables["emisi_total"])


def test_mengoptimasi_keduanya_paling_murah(hasil):
    """Dengan harga karbon yang sama, pilihan yang lebih luas tidak boleh lebih mahal."""
    _, r = hasil
    assert ongkos(r[KEDUANYA]) < min(ongkos(r[PASOKAN]), ongkos(r[PERMINTAAN]))
    assert emisi(r[TARGET]) < emisi(r[KEDUANYA]) < emisi(r[ACUAN])


def test_kedua_sisi_memang_berubah(hasil):
    b, r = hasil
    akhir = lambda n: {x["pemasok"] for x in r[n].tables["pembelian"] if x["tahun"] == b.end_year and x["jumlah"] > 1e-6}
    jalan = lambda n: {x["teknologi"] for x in r[n].tables["aktivitas"] if x["tahun"] == b.end_year and x["aktivitas"] > 1e-6}
    assert len(akhir(KEDUANYA)) >= 2
    assert any("PLTS" in t for t in jalan(KEDUANYA))
    assert jalan(KEDUANYA) != jalan(ACUAN)
    assert any(x["rec"] > 0 for x in r[TARGET].tables["biaya"]), "REC harus dipakai saat emisi dibatasi"


def test_contoh_inggris_memberi_angka_yang_sama(hasil):
    b, r = hasil
    e = example("pasokan", "en")
    for a, z in zip(b.scenarios, e.scenarios):
        x = store.calculate(e, z.name)[0]
        assert [c["tujuan"] for c in x.tables["biaya"]] == pytest.approx([c["tujuan"] for c in r[a.name].tables["biaya"]], rel=1e-9), z.name
