"""Uji skenario v0.2: pewarisan, asal nilai, mode, salinan, perbedaan, dan gabungan (S-01..S-06)."""
import json
from pathlib import Path

import pytest

from divo.book import ACCOUNT, BASE, OPTIMIZE, View
from divo.example_book import cement_book
from divo.model import DataError
from divo.schema import ASSUMPTION, FLOW, LIMIT, PROJECT, TECH, Addr
from test_d_data import tiny

PRICE = Addr(FLOW, "Batu bara", "harga")
DEMAND = Addr(FLOW, "Uap", "permintaan")
CARBON = Addr(PROJECT, "", "harga karbon")


def family():
    b = tiny()
    for name, parent in (("Induk", BASE), ("Anak", "Induk"), ("Cucu", "Anak")):
        b.add_scenario(name, parent)
    return b


def value(b, s, addr=PRICE, year=2050):
    return View(b, s).series(addr)[year]


def test_s01_perubahan_induk_ikut_berubah_di_turunan():
    b = family()
    b.set(PRICE, 120, "USD/t", scenario="Induk")
    assert [value(b, s) for s in (BASE, "Induk", "Anak", "Cucu")] == [100, 120, 120, 120]
    b.set(PRICE, 150, "USD/t", scenario="Anak")
    b.set(PRICE, 130, "USD/t", scenario="Induk")
    assert [value(b, s) for s in (BASE, "Induk", "Anak", "Cucu")] == [100, 130, 150, 150]
    b.unset(PRICE, "Anak")                               # dikembalikan ke induknya
    assert value(b, "Cucu") == 130


def test_s01_nilai_bisa_dicabut():
    b = cement_book()
    b.add_scenario("Tanpa batas biomassa", "Harga karbon")
    a = Addr(LIMIT, "Biomassa di Kiln lama", "maksimum")
    b.set(a, None, scenario="Tanpa batas biomassa")
    s = View(b, "Tanpa batas biomassa").series(a)
    assert s[2025] == 0.05 and s[2026] is None           # historis tetap berlaku
    r = b.run("Tanpa batas biomassa")
    assert r.feasible


def test_s02_asal_setiap_nilai():
    b = family()
    b.set(PRICE, 120, "USD/t", scenario="Induk")
    assert b.find("Cucu", PRICE)[1] == "Induk"
    assert b.find("Cucu", DEMAND)[1] == BASE
    c = cement_book()
    assert c.find("Rencana analis", CARBON)[1] == "Harga karbon saja"
    assert c.find("Rencana analis", (LIMIT, "Biomassa di Kiln lama", "maksimum"))[1] == "Biomassa"


def test_s03_mode_diganti_tanpa_mengisi_ulang():
    b = cement_book()
    s = b.scenario("Harga karbon")
    before = json.dumps([str(x) for x in b.cells["Harga karbon"].items()])
    opt = b.run("Harga karbon")
    s.mode = ACCOUNT                                     # pangsa diambil dari Data dasar
    acc = b.run("Harga karbon")
    s.mode = OPTIMIZE
    again = b.run("Harga karbon")
    assert (opt.mode, acc.mode) == (OPTIMIZE, ACCOUNT)
    assert acc.series("emisi_total", "scope1") != opt.series("emisi_total", "scope1")
    assert again.tables == opt.tables
    assert before == json.dumps([str(x) for x in b.cells["Harga karbon"].items()])


# ---- S-04 Salinan hasil optimasi --------------------------------------------

@pytest.mark.parametrize("name", ["Acuan", "Harga karbon", "Target terlalu ketat"])
def test_s04_salinan_sama_dengan_optimasi(name):
    b = cement_book()
    r = b.run(name)
    b.copy_result(r, "Salinan")
    c = b.run("Salinan")
    assert c.mode == ACCOUNT
    for t, k in (("emisi_total", "scope1"), ("emisi_total", "scope2"), ("biaya", "tujuan"), ("biaya", "biaya_sistem")):
        assert list(c.series(t, k).values()) == pytest.approx(list(r.series(t, k).values()), rel=1e-7, abs=1e-6)


def test_s04_salinan_bisa_diubah():
    """Mengubah pangsa bahan bakar di salinan harus mengubah hasil (cacat v0.1: perubahannya diabaikan)."""
    b = cement_book()
    b.copy_result(b.run("Harga karbon"), "Salinan")
    b.add_scenario("Salinan diubah", "Salinan", mode=ACCOUNT)
    for k in ("Kiln lama", "Kiln efisien", "Kiln dengan CCS"):
        for fuel, share in (("Batu bara", 100), ("Biomassa", 0)):
            b.set((TECH, k, "pangsa campuran", "panas", fuel), share, "%", scenario="Salinan diubah")
    r = b.run("Salinan diubah")
    bio, before = (list(x.series("neraca", "pakai", aliran="Biomassa").values()) for x in (r, b.run("Salinan")))
    assert max(bio[1:]) == 0
    assert bio[0] == before[0]                           # tahun dasar tetap seperti salinannya, bukan Data dasar
    assert max(before) > 100


def test_s04_retrofit_di_salinan_bisa_dikurangi():
    b = cement_book()
    b.copy_result(b.run("Harga karbon"), "Salinan")
    a = next(a for a in b.cells["Salinan"] if a.var == "rencana retrofit")
    v = b.cells["Salinan"][a]
    b.add_scenario("Setengah", "Salinan", mode=ACCOUNT)
    b.set(a, {y: x / 2 for y, x in v.points.items()}, v.unit, scenario="Setengah", way="per tahun")
    full, half = b.run("Salinan"), b.run("Setengah")
    moved = lambda r: sum(x["kapasitas"] for x in r.tables["pembangunan"] if x["teknologi"] == a.name and x["asal"] == a.item)
    assert moved(half) == pytest.approx(moved(full) / 2)


# ---- S-05 Perbedaan ----------------------------------------------------------

def test_s05_semua_perbedaan_muncul():
    b = cement_book()
    got = {(str(d["addr"]), d["sebab"]) for d in b.diff("Acuan", "Harga karbon")}
    assert got == {("Proyek / harga karbon", "diisi")} | {
        (f"Batas / Biomassa di {k} / maksimum", "diisi") for k in ("Kiln lama", "Kiln efisien", "Kiln dengan CCS")}
    assert b.diff("Acuan", "Acuan") == []
    modes = [d for d in b.diff("Harga karbon", "Rencana analis") if d["addr"].var == "mode hitung"]
    assert (modes[0]["a"], modes[0]["b"]) == (OPTIMIZE, ACCOUNT)


def test_s05_perubahan_lewat_asumsi_ikut_terlihat():
    b = tiny()
    b.set((ASSUMPTION, "Harga dunia", "nilai"), 100, "USD/t")
    b.set(PRICE, "[Harga dunia] * 1.1", "USD/t")
    b.add_scenario("Mahal")
    b.set((ASSUMPTION, "Harga dunia", "nilai"), 200, "USD/t", scenario="Mahal")
    got = {d["addr"].var: d["sebab"] for d in b.diff(BASE, "Mahal")}
    assert got == {"nilai": "diisi", "harga": "ikut asumsi"}
    assert (value(b, BASE), value(b, "Mahal")) == (pytest.approx(110), pytest.approx(220))
    assert value(b, "Mahal", year=2025) == pytest.approx(110)       # historis tidak ikut berubah


# ---- S-06 Gabungan -----------------------------------------------------------

def merged(sources=("Efisiensi", "Harga")):
    b = tiny()
    b.add_scenario("Acuan")
    b.set(PRICE, 110, "USD/t", scenario="Acuan")
    b.add_scenario("Efisiensi", "Acuan")
    b.set((TECH, "Ketel", "pemakaian", "Batu bara"), 1.1, "GJ/GJ", scenario="Efisiensi")
    b.add_scenario("Harga", "Acuan")
    b.set(PRICE, 180, "USD/t", scenario="Harga")
    b.add_scenario("Gabungan", "Acuan", sources)
    return b


def test_s06_gabungan_mengambil_semua_perubahan():
    b = merged()
    use = Addr(TECH, "Ketel", "pemakaian", "Batu bara")
    assert value(b, "Gabungan") == 180                   # dari Harga, bukan nilai Acuan lewat Efisiensi
    assert value(b, "Gabungan", use) == value(b, "Efisiensi", use) < value(b, "Acuan", use)
    b.set(PRICE, 190, "USD/t", scenario="Harga")         # perubahan di skenario kecil ikut
    assert value(b, "Gabungan") == 190
    assert b.overlaps("Gabungan") == []


def test_s06_data_yang_diubah_dua_skenario_ditandai():
    b = merged()
    b.set(PRICE, 140, "USD/t", scenario="Efisiensi")
    (x,) = b.overlaps("Gabungan")
    assert (x["addr"], x["sumber"], x["dipakai"], x["sama"]) == (PRICE, ["Efisiensi", "Harga"], "Efisiensi", False)
    assert value(b, "Gabungan") == 140                   # yang disebut lebih dulu menang
    b.scenario("Gabungan").sources = ["Harga", "Efisiensi"]
    assert value(b, "Gabungan") == 180
    b.set(PRICE, 160, "USD/t", scenario="Gabungan")      # isian sendiri selalu menang
    assert value(b, "Gabungan") == 160


def test_s06_gabungan_bertingkat():
    b = merged()
    b.add_scenario("Permintaan tinggi", "Acuan")
    b.set(DEMAND, {2050: 300}, "TJ", scenario="Permintaan tinggi")
    b.add_scenario("Semua", "Acuan", ["Gabungan", "Permintaan tinggi"])
    assert (value(b, "Semua"), value(b, "Semua", DEMAND)) == (180, 300)
    assert b.order("Semua")[-2:] == ["Acuan", BASE]
    assert set(b.changes("Semua")) == {PRICE, DEMAND, Addr(TECH, "Ketel", "pemakaian", "Batu bara")}


def test_s06_gabungan_semen_sama_dengan_skenario_v01():
    want = json.loads(Path(__file__).with_name("acuan_v08.json").read_text("utf-8"))["hasil"]
    b = cement_book()
    for name in ("Acuan", "Harga karbon", "Rencana analis", "Target terlalu ketat"):
        r = b.run(name)
        for k, col in want[name].items():
            t, _, c = k.partition(".")
            if t in ("emisi_total", "biaya"):
                assert list(r.series(t, c).values()) == pytest.approx(col, rel=1e-6, abs=1e-4), (name, k)
        assert [x["tahun"] for x in r.conflicts] == want[name]["tahun_bertentangan"]


def test_skenario_berputar_ditolak():
    b = family()
    b.scenario("Induk").parent = "Cucu"
    with pytest.raises(DataError, match="berputar"):
        b.order("Anak")
    with pytest.raises(DataError, match="belum ada"):
        b.add_scenario("X", "Tidak ada")
    assert b.scenario("X") is None


def test_s06_sumber_didahulukan_dari_induk_yang_bukan_leluhurnya():
    b = tiny()
    for s, x in (("Induk lain", 70), ("Sumber", 50)):
        b.add_scenario(s)
        b.set((FLOW, "Batu bara", "harga"), x, "USD/t", scenario=s)
    b.add_scenario("Gabung", "Induk lain", ["Sumber"])
    assert b.order("Gabung") == ["Gabung", "Sumber", "Induk lain", BASE]
    assert b.find("Gabung", (FLOW, "Batu bara", "harga"))[1] == "Sumber"


def test_d06_rumus_tanpa_sumber_ikut_terdaftar():
    b = tiny()
    b.set((TECH, "Ketel", "biaya operasi"), "1 + 1", "USD/GJ")
    b.set((TECH, "Ketel", "investasi"), 10, "USD/GJ", source="Vendor")
    left = {a.var for _, a in b.without_source()}
    assert "biaya operasi" in left and "investasi" not in left
