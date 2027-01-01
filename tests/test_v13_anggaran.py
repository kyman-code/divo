"""Tahap 1 v1.3: anggaran karbon (batas emisi kumulatif). Angkanya dihitung tangan."""
import pytest

from divo.horizon import optimize_horizon
from divo.model import BuildLimit, EmissionBudget, Flow, Project, Technology
from divo.run import Plan, account, optimize
from divo.physics import crf

A = crf(0.1, 20)


def plant(name, co2, invest, opex, **kw):
    return Technology(name, "Proses", "P", {"P": 1.0}, {}, process_co2=co2, invest=invest, opex=opex, life=20, discount=0.1, **kw)


def pabrik(total, *limits, **kw):
    """Permintaan 100 selama tiga tahun; tanpa apa-apa emisinya 300."""
    return Project("anggaran", 2025, 2027, [Flow("P", "t", "produk", demand=100)],
                   [plant("Lama", 1.0, 0, 1.0, existing={2019: 100}, start=2100), plant("Bersih", 0.0, 10, 2.0)],
                   [EmissionBudget("Anggaran CO2", total, **kw), *limits], emission_unit="t CO2")


def emissions(r):
    return list(r.series("emisi_total", "scope1").values())


def test_anggaran_dipenuhi_dengan_biaya_termurah():
    """Memangkas 100 t: paling murah seluruhnya di tahun terakhir."""
    r = optimize_horizon(pabrik(200))
    assert not r.violations and not r.conflicts
    assert emissions(r) == pytest.approx([100, 100, 0])
    assert sum(emissions(r)) == pytest.approx(200)


def test_anggaran_melihat_batas_pembangunan():
    r = optimize_horizon(pabrik(150, BuildLimit("Bangun", ["Bersih"], max=50)))
    assert not r.violations and sum(emissions(r)) == pytest.approx(150)


def test_harga_anggaran_naik_menurut_diskonto():
    """Satu ton di 2027 dihargai (10 x cicilan + selisih operasi 1) pada tahun itu."""
    r = optimize_horizon(pabrik(200))
    worth = {a["tahun"]: a["harga"] for a in r.active if a["batas"] == "Anggaran CO2"}
    assert sorted(worth) == [2025, 2026, 2027]
    assert worth[2027] == pytest.approx(10 * A + 1)
    assert worth[2025] == pytest.approx((10 * A + 1) / 1.05 ** 2)


def test_anggaran_untuk_sebagian_tahun():
    r = optimize_horizon(pabrik(120, first=2026))
    assert not r.violations and sum(emissions(r)[1:]) == pytest.approx(120) and emissions(r)[0] == pytest.approx(100)


def test_anggaran_mustahil_dilaporkan():
    r = optimize_horizon(pabrik(100, BuildLimit("Bangun", ["Bersih"], max=10)))          # paling sedikit 240
    assert r.conflicts and any("Anggaran CO2" in c["batas"] for c in r.conflicts)
    assert any(v["batas"] == "Anggaran CO2" and v["tahun"] == 2027 and v["besar"] == pytest.approx(140) for v in r.violations)


def test_tahun_demi_tahun_tidak_memakai_anggaran_tetapi_mengatakannya():
    r = optimize(pabrik(200))
    assert emissions(r) == pytest.approx([100, 100, 100]) and not r.violations
    note = next(n for n in r.notes if "Anggaran CO2" in n)
    assert "300" in note and "200" in note


def test_accounting_melaporkan_anggaran_terlampaui():
    r = account(pabrik(200), Plan(shares={"P": {"Lama": 1.0, "Bersih": 0.0}}))
    over = [v for v in r.violations if v["batas"] == "Anggaran CO2"]
    assert len(over) == 1 and over[0]["tahun"] == 2027 and over[0]["besar"] == pytest.approx(100)


# ---- Lewat proyek (Book): isian, berkas, dan Excel --------------------------------------------------------

from divo import store  # noqa: E402
from divo.book import BASE, LimitInfo  # noqa: E402
from divo.examples import EXAMPLES  # noqa: E402
from divo.schema import LIMIT, Addr  # noqa: E402
from divo.sheet import read_workbook, write_workbook  # noqa: E402


def semen(**kw):
    book = EXAMPLES["semen"][2]()
    book.limits.append(LimitInfo("Anggaran", "anggaran karbon", **kw))
    book.set(Addr(LIMIT, "Anggaran", "maksimum"), 15000, "kt CO2")
    return book


def test_book_menyusun_anggaran_karbon():
    p = semen(first=2030)
    built = [x for x in p.run(BASE).project.limits if isinstance(x, EmissionBudget)]
    assert built == [EmissionBudget("Anggaran", 15000.0, first=2030)]


def test_book_menolak_anggaran_berupa_deret():
    book = semen()
    book.set(Addr(LIMIT, "Anggaran", "maksimum"), {2025: 1, 2050: 2}, "kt CO2")
    assert any("Anggaran" in str(x) for x in book.check(BASE))


def test_berkas_menyimpan_anggaran_dan_memakai_format_baru(tmp_path):
    path = tmp_path / "a.divo"
    store.save_project(semen(first=2030, last=2040), path)
    assert store.format_of(path) == 7
    back = store.open_project(path).limit("Anggaran")
    assert (back.type, back.first, back.last) == ("anggaran karbon", 2030, 2040)


def test_proyek_tanpa_fitur_baru_tetap_format_lama(tmp_path):
    """Divo 1.2.1 masih bisa membukanya."""
    path = tmp_path / "a.divo"
    store.save_project(EXAMPLES["semen"][2](), path)
    assert store.format_of(path) == 6
    text = path.read_bytes()
    assert b'"first"' not in text and b'"horizon"' not in text


def test_excel_menyimpan_tahun_anggaran(tmp_path):
    path = tmp_path / "a.xlsx"
    write_workbook(semen(first=2030, last=2040), path)
    back = read_workbook(path)
    x = back.book.limit("Anggaran")
    assert not back.rejected and (x.type, x.first, x.last) == ("anggaran karbon", 2030, 2040)
