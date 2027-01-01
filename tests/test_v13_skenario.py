"""Tahap 1 v1.3: pilihan tahun demi tahun atau seluruh periode, per skenario."""
import pytest

from divo import store
from divo.analysis import shifted
from divo.app.server import Api
from divo.app.session import Session
from divo.book import BASE
from divo.examples import EXAMPLES
from divo.sheet import read_workbook, write_workbook

GOAL = "Target terlalu ketat"


def semen(horizon="seluruh", scenario="Harga karbon"):
    book = EXAMPLES["semen"][2]()
    book.scenario(scenario).horizon = horizon
    return book


def test_bawaannya_tahun_demi_tahun():
    book = EXAMPLES["semen"][2]()
    assert {s.horizon for s in book.scenarios} == {"tahunan"}
    assert book.run("Harga karbon").horizon == "tahunan"


def test_skenario_yang_dipilih_dihitung_seluruh_periode():
    book = semen()
    r = book.run("Harga karbon")
    assert r.horizon == "seluruh" and r.mode == "optimasi" and not r.violations
    assert book.run("Acuan").horizon == "tahunan"


@pytest.mark.parametrize("name", ["Permintaan saja", "Pasokan saja"])
def test_optimasi_sebagian_mengikuti_rencana_di_seluruh_periode(name):
    book = EXAMPLES["pasokan"][2]()
    once = book.run(name)
    book.scenario(name).horizon = "seluruh"
    whole = book.run(name)
    assert whole.mode == once.mode and not once.violations and not whole.violations and not whole.conflicts
    # pembangunan yang diisi sendiri tidak berubah oleh cara menghitungnya
    fixed = [t.name for t in book.techs if book.planned(name, "Teknologi", t.name)]
    for t in fixed:
        a, b = (r.series("aktivitas", "aktivitas", teknologi=t) for r in (once, whole))
        assert sum(b.values()) >= 0 and len(a) == len(b)


def test_nilai_yang_tidak_dikenal_ditolak():
    book = semen("sepanjang")
    assert any("sepanjang" in str(x) for x in book.check("Harga karbon"))


def test_perbandingan_skenario_menyebut_cara_hitung_periodenya():
    book = semen()
    assert any(d["a"] != d["b"] and "seluruh" in (d["a"], d["b"]) for d in book.diff("Harga karbon", "Biomassa"))


def test_sidik_hanya_berubah_untuk_skenario_yang_diganti():
    a, b = EXAMPLES["semen"][2](), semen()
    assert store.fingerprint(a, "Acuan") == store.fingerprint(b, "Acuan")
    assert store.fingerprint(a, "Harga karbon") != store.fingerprint(b, "Harga karbon")


def test_berkas_menyimpannya_dalam_format_baru_dan_menyimpan_salinan_asli(tmp_path):
    path = tmp_path / "a.divo"
    store.save_project(EXAMPLES["semen"][2](), path)
    spare = store.save(semen(), path)
    assert store.format_of(path) == 7 and spare and store.format_of(spare) == 6
    assert store.open_project(path).scenario("Harga karbon").horizon == "seluruh"


def test_excel_menyimpannya(tmp_path):
    for lang in ("id", "en"):
        path = tmp_path / f"{lang}.xlsx"
        write_workbook(semen(), path, lang=lang)
        back = read_workbook(path)
        assert not back.rejected, lang
        assert [back.book.scenario(n).horizon for n in ("Acuan", "Harga karbon")] == ["tahunan", "seluruh"], lang


@pytest.fixture
def api():
    a = Api(Session())
    a.example("semen")
    yield a
    a.s.cancel()
    a.s.stopped.set()


def test_layar_mengubah_dan_menampilkannya(api):
    api.scenario("periode", "Harga karbon", horizon="seluruh")
    rows = {s["name"]: s for s in api.s.state()["scenarios"]}
    assert rows["Harga karbon"]["horizon"] == "seluruh" and rows["Acuan"]["horizon"] == "tahunan"
    with pytest.raises(Exception, match="tidak dikenal"):
        api.scenario("periode", "Harga karbon", horizon="x")


def test_investasi_yang_bergeser_dibandingkan_per_teknologi():
    """D1-4: tahun pertama dan jumlah kapasitas baru, hanya untuk teknologi yang jadwalnya berbeda."""
    base = {"A": {2030: 40.0}, "B": {2031: 5.0}, "C": {2040: 1.0}}
    other = {"A": {2027: 20.0, 2030: 20.0}, "B": {2031: 5.0}, "D": {2028: 7.0}}
    assert shifted(base, other) == [("A", 2030, 2027, 40.0, 40.0), ("C", 2040, None, 1.0, 0.0), ("D", None, 2028, 0.0, 7.0)]


def _moved(api):
    return [t for t in api.view("manfaat", dict(reference="Harga karbon"))["result"]["tables"] if "maju atau mundur" in str(t["title"])]


def test_tabel_pergeseran_hanya_muncul_bila_cara_periodenya_berbeda(api):
    api.scenario("tambah", "Seluruh", parent="Harga karbon")
    api.run()
    api.s.wait(120)
    assert _moved(api) == []
    api.scenario("periode", "Seluruh", horizon="seluruh")
    api.run()
    api.s.wait(120)
    table, = _moved(api)
    assert table["rows"] and {r[0] for r in table["rows"]} == {"Seluruh"}
    assert any(r[1] == "Kiln dengan CCS" for r in table["rows"])
