"""v0.3: semua yang dilakukan layar, tanpa browser. Setiap bagian menyebut nomor kebutuhan di PRD.

Perintah dijalankan lewat `Api`, yaitu pintu yang sama dengan yang dipakai layar.
"""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from divo import store
from divo.app import objects, server, session, table
from divo.app.objects import EditError
from divo.app.server import Api
from divo.app.session import Session, Settings
from divo.book import BASE
from divo.example_book import cement_book
from divo.schema import LIMIT_TYPES, Addr
from divo.store import FileError

SRC = str(Path(server.__file__).parents[2])


@pytest.fixture(autouse=True)
def folders(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "proyek"))
    monkeypatch.setenv("DIVO_TANPA_DIALOG", "1")


@pytest.fixture
def api():
    a = Api(Session())
    yield a
    a.s.cancel()
    a.s.stopped.set()


@pytest.fixture
def semen(api):
    api.example()
    return api


def rid(*a):
    return table.row_id(Addr(*a))


def cells(api, branch, scenario=BASE, tab="Semua"):
    return {r["id"]: r["c"] for r in api.table(branch, scenario, tab)["table"]["rows"]}


def put(api, branch, scenario, addr, col, v):
    api.edit(branch, scenario, [dict(id=rid(*addr), col=col, v=v)])


def data(api):
    return json.dumps(store.to_dict(api.s.book), sort_keys=True)


def walk(rows, up=""):
    for r in rows:
        yield up, r["n"], r["k"]
        yield from walk(r.get("c") or [], r["n"])


def under(api, parent):
    return [n for up, n, _ in walk(api.s.state()["tree"]) if up == parent]


def calc(api, *a, **k):
    n = api.run(*a, **k)["jumlah"]
    api.s.wait(90)
    return n


def query(api, **choice):
    """Isi grafik di layar Hasil, beserta tanda usangnya."""
    r = api.view("grafik", choice)["result"]
    return r if r["empty"] else r["data"] | {k: r[k] for k in ("stale", "missing")}


def cost(book, s):
    """Jumlah biaya sistem semua tahun; berubah bila ada data yang berubah."""
    return sum(r["cicilan_semua"] + r["operasi"] + r["energi_bahan"] for r in book.run(s).tables["biaya"])


# ---- Milestone: model kecil dari kosong sampai ada hasil, tanpa kode ----------------

def test_model_kecil_dari_kosong(api):
    api.new(name="Kaca")
    api.fuel_set("ipcc")                             # hitungan tangan uji ini memakai faktor IPCC
    p = api.branch("add", what="Aliran", name="Kaca", kind="produk", unit="kt")["key"]
    put(api, p, BASE, ("Aliran", "Kaca", "permintaan"), "2025", "100")
    put(api, p, BASE, ("Aliran", "Kaca", "permintaan"), "2050", "160")
    g = api.branch("add", what="Aliran", name="Gas", kind="energi", unit="TJ", fuel="Gas alam")["key"]
    put(api, g, BASE, ("Aliran", "Gas", "harga"), "nilai", "8")
    e = api.branch("add", what="Aliran", name="Listrik", kind="energi", unit="GWh")["key"]
    put(api, e, BASE, ("Aliran", "Listrik", "harga"), "nilai", "70")
    for name, use, amount, capex in (("Tungku gas", "Gas", "7,5", "300"), ("Tungku listrik", "Listrik", "1,2", "500")):
        t = api.branch("add", what="Teknologi", name=name, process="Peleburan", output="Kaca")["key"]
        row = api.add_item(t, BASE, "pemakaian", use)["row"]
        api.edit(t, BASE, [dict(id=row, col="nilai", v=amount)])
        put(api, t, BASE, ("Teknologi", name, "investasi"), "nilai", capex)
    assert not [p for p in api.problems()["problems"] if p["level"] == "salah"]
    assert calc(api) == 1
    q = query(api, measure="energi", by="aliran", scenario="Acuan")
    gas = next(s for s in q["series"] if s["n"] == "Gas")["y"]
    # Tungku gas lebih murah di semua tahun: 100 kt x 7,5 TJ/kt = 750 TJ di 2025, 160 x 7,5 di 2050
    assert (gas[0], gas[-1]) == (pytest.approx(750), pytest.approx(1200)) and [s["n"] for s in q["series"]] == ["Gas"]
    em = query(api, measure="emisi", by="total", scenario="Acuan")
    assert em["series"][0]["y"][-1] == pytest.approx(1200 * 56.1 / 1000)
    assert all(s["done"] for s in api.table("proyek")["steps"])


def test_semua_jenis_objek_dan_semua_cabang_terbuka(semen):
    b = semen.branch
    b("add", what="Asumsi", name="Harga gas", unit="USD/GJ")
    b("add", what="Proses", name="Pengemasan")
    b("add", what="kelompok", name="Impor", section="energi")
    b("add", what="Aliran", name="Udara", kind="antara", unit="kt")
    mix = objects.mixes(semen.s.book, "Kiln lama")[0]
    for t, (_, needs, _kinds) in LIMIT_TYPES.items():
        techs = {"retrofit": ["Kiln lama", "Kiln efisien"]}.get(t, ["Kiln lama"] if "teknologi" in needs else [])
        flow = ("Biomassa" if t == "pangsa campuran" else "Klinker") if "aliran" in needs else ""
        b("add", what="Batas", name=f"Batas {t}", type=t, techs=techs, flow=flow, mix=mix if t == "pangsa campuran" else "")
    b("row", key="uang", name="EUR")
    b("row", key="acuan", name="Hidrogen")
    for _, _, k in walk(semen.s.state()["tree"]):
        for s in (BASE, "Acuan", "Harga karbon"):
            got = semen.table(k, s)
            assert got["branch"] == k and got["props"] is not None
            for t in got["table"]["tabs"]:
                semen.table(k, s, t["k"])
        assert semen.options(k)["flows"]


@pytest.mark.parametrize("var,item,options", [
    ("pemakaian", "Biomassa", []), ("hasil", "Panas buang", []), ("kebutuhan campuran", "uap", ["Batu bara", "Listrik"]),
    ("kapasitas awal", "2011", []), ("biaya retrofit", "Semen klinker rendah", [])])
def test_tambah_dan_hapus_semua_jenis_baris(semen, var, item, options):
    k = "objek:Teknologi/Semen klinker tinggi"
    before = set(cells(semen, k))
    row = semen.add_item(k, BASE, var, item, options=options)["row"]
    assert row in cells(semen, k)
    with pytest.raises(EditError, match="sudah ada"):
        semen.add_item(k, BASE, var, item)
    assert len([r for r in cells(semen, k) if '"pilihan campuran", "uap"' in r]) == len(options)
    semen.drop_items(k, BASE, [row])
    assert set(cells(semen, k)) == before


def test_baris_yang_tidak_masuk_akal_ditolak(semen):
    before = data(semen)
    for a in (("pemakaian", "Tidak ada"), ("pemakaian", ""), ("biaya retrofit", "Kiln lama"), ("kapasitas awal", "abc"), ("kapasitas awal", "2049"), ("investasi", "x")):
        with pytest.raises(EditError):
            semen.add_item("objek:Teknologi/Kiln lama", BASE, *a)
    assert data(semen) == before and not semen.s.undo_


# ---- U-01: pohon -----------------------------------------------------------------

@pytest.mark.parametrize("k,new", [
    ("objek:Teknologi/Kiln efisien", "Kiln baru"), ("objek:Aliran/Biomassa", "Sekam"), ("objek:Asumsi/Harga karbon Indonesia", "Pajak karbon"),
    ("proses:Kiln", "Tanur"), ("objek:Aliran/Klinker", "Terak"), ("objek:Batas/Biomassa di Kiln lama", "Batas sekam")])
def test_ganti_nama_membawa_data_di_semua_skenario(semen, k, new):
    old, count = cost(semen.s.book, "Harga karbon"), {s: len(c) for s, c in semen.s.book.cells.items()}
    key = semen.branch("rename", k, name=new)["key"]
    b = semen.s.book
    assert objects.exists(b, key) and not objects.exists(b, k)
    assert {s: len(c) for s, c in b.cells.items()} == count
    assert cost(b, "Harga karbon") == pytest.approx(old, rel=1e-9)


def test_nama_produk_di_dalam_satuan_ikut_berganti(semen):
    use = lambda t: semen.s.book.cells[BASE][Addr("Teknologi", t, "pemakaian", "Listrik")].unit
    assert use("Kiln lama") == "MWh/t klinker"
    semen.branch("rename", "objek:Aliran/Klinker", name="Terak")
    assert use("Kiln lama") == "MWh/t terak"
    semen.branch("rename", "objek:Aliran/Terak", name="Terak (kering)")   # tanda kurung tidak bisa ditulis di satuan
    assert use("Kiln lama") == "MWh/t"
    assert not [p for p in semen.problems()["problems"] if p["level"] == "salah"]


def test_ganti_produk_utama_dan_salin_aliran(semen):
    semen.branch("add", what="Aliran", name="Klinker putih", kind="produk", unit="kt")
    put(semen, "objek:Aliran/Klinker putih", BASE, ("Aliran", "Klinker putih", "permintaan"), "nilai", "5")
    semen.branch("set", "objek:Teknologi/Kiln dengan CCS", prop="output", value="Klinker putih")
    semen.branch("copy", "objek:Aliran/Klinker")
    assert not [p["text"] for p in semen.problems()["problems"] if p["level"] == "salah" and "menyebut" in p["text"]]
    r = semen.s.book.run("Acuan")
    assert next(x["produksi"] for x in r.tables["neraca"] if x["aliran"] == "Klinker putih") == pytest.approx(5)
    assert not [x for x in r.tables["aliran_teknologi"] if x["teknologi"] == "Kiln dengan CCS" and x["aliran"] == "Klinker"]


def test_nama_ganda_dan_kosong_ditolak(semen):
    for new in ("Kiln lama", "kiln LAMA", "", "   "):
        with pytest.raises(EditError):
            semen.branch("rename", "objek:Teknologi/Kiln efisien", name=new)


def test_salin_cabang_beserta_datanya(semen):
    name = objects.split_key(semen.branch("copy", "objek:Teknologi/Kiln lama")["key"])[2]
    for s, c in semen.s.book.cells.items():
        one, two = ({a[2:]: (v.way, v.number, v.points, v.text, v.unit) for a, v in c.items() if a[:2] == ("Teknologi", n)} for n in ("Kiln lama", name))
        assert one == two, s
    n = len(semen.s.book.techs)
    p = semen.branch("copy", "proses:Penggilingan")["key"]
    assert len(semen.s.book.techs) == n + 2 and len(objects.inside(semen.s.book, p)) == 2


def test_hapus_proses_lalu_urungkan(semen):
    before = data(semen)
    said = semen.branch("delete", "proses:Kiln")["said"]
    b = semen.s.book
    assert {t.name for t in b.techs} == {"Semen klinker tinggi", "Semen klinker rendah", "Pembangkit panas buang"}
    assert not [a for c in b.cells.values() for a in c if a.kind == "Teknologi" and a.name.startswith("Kiln")]
    assert said and all(isinstance(x, str) for x in said)                    # batas yang ikut berubah disebutkan
    semen.undo()
    assert data(semen) == before


def test_pindah_urutan_kelompok_dan_proses(semen):
    b = semen.branch
    b("move", "objek:Teknologi/Kiln dengan CCS", target="objek:Teknologi/Kiln lama", where="sebelum")
    assert under(semen, "Kiln")[0] == "Kiln dengan CCS"
    mine = lambda: {a[2:]: v.number for a, v in semen.s.book.cells[BASE].items() if a.name == "Kiln lama"}
    before = mine()
    b("move", "objek:Teknologi/Kiln lama", target="proses:Utilitas", where="dalam")
    assert "Kiln lama" in under(semen, "Utilitas") and mine() == before
    g = b("add", what="kelompok", name="Bahan bakar padat", section="energi")["key"]
    b("move", "objek:Aliran/Batu bara", target=g, where="dalam")
    b("move", "objek:Aliran/Biomassa", target="objek:Aliran/Batu bara", where="sebelum")
    assert under(semen, "Bahan bakar padat") == ["Biomassa", "Batu bara"]
    b("rename", g, name="Padat")
    assert under(semen, "Padat") == ["Biomassa", "Batu bara"]
    b("move", "proses:Utilitas", target="proses:Kiln", where="sebelum")
    assert under(semen, "Proses dan teknologi")[0] == "Utilitas"
    with pytest.raises(EditError):
        b("move", "objek:Teknologi/Kiln lama", target="bagian:energi", where="dalam")


def test_susunan_pohon_tidak_membuat_hasil_usang(semen):
    calc(semen, ["Acuan"])
    g = semen.branch("add", what="kelompok", name="Padat", section="energi")["key"]
    semen.branch("move", "objek:Aliran/Batu bara", target=g, where="dalam")
    semen.branch("move", "objek:Teknologi/Kiln dengan CCS", target="objek:Teknologi/Kiln lama", where="sebelum")
    assert semen.s.status("Acuan") == "terkini"


# ---- D-02 dan U-03: tabel -------------------------------------------------------

K = "objek:Teknologi/Kiln efisien"
INV = ("Teknologi", "Kiln efisien", "investasi")


def test_asal_nilai_dan_kembali_ke_induk(semen):
    child, i = next(s.name for s in semen.s.book.scenarios if s.parent == "Acuan"), rid(*INV)
    assert cells(semen, K, child)[i]["nilai"] == [160.0, "i"]                # hitam: mengikuti induk
    put(semen, K, child, INV, "nilai", "200")
    now = cells(semen, K, child)[i]
    assert now["nilai"] == [200.0, "ey"] and "y" in now["2030"][1]            # biru, berlatar kuning
    assert cells(semen, K, "Acuan")[i]["nilai"] == [160.0, "i"]
    put(semen, K, child, INV, "cara", None)
    assert cells(semen, K, child)[i]["nilai"] == [160.0, "i"]


def test_mengetik_di_kolom_tahun(semen):
    put(semen, K, BASE, INV, "2040", "100")
    c = cells(semen, K)[rid(*INV)]
    assert c["cara"][0] == "interpolasi" and c["2025"][0] == 160 and c["2040"] == [100.0, "e"]
    assert c["2030"] == [140.0, "c"]                                        # garis lurus dari 160 (2025) ke 100 (2040)


@pytest.mark.parametrize("raw,cara,y2030", [("tumbuh 10%", "pertumbuhan", 160 * 1.1 ** 5), ("=2*100", "rumus", 200), ("1.234,5", "tetap", 1234.5)])
def test_isi_kolom_nilai(semen, raw, cara, y2030):
    put(semen, K, BASE, INV, "nilai", raw)
    c = cells(semen, K)[rid(*INV)]
    assert c["cara"][0] == cara and c["2030"][0] == pytest.approx(y2030)


def test_tanda_desimal_mengikuti_pengaturan(semen):
    semen.settings(desimal=".")
    put(semen, K, BASE, INV, "nilai", "1,234.5")
    assert semen.s.book.cells[BASE][Addr(*INV)].number == 1234.5
    with pytest.raises(EditError):
        put(semen, K, BASE, INV, "nilai", "12,5")


def test_isian_salah_dijelaskan_dan_tidak_merusak(semen):
    before = data(semen)
    for col, v in (("nilai", "abc"), ("2030", "dua"), ("satuan", "meter persegi"), ("nilai", "=[Tidak"), ("cara", "entah")):
        with pytest.raises(EditError, match="Kiln efisien"):
            put(semen, K, BASE, INV, col, v)
    with pytest.raises(EditError, match="Data dasar"):
        put(semen, K, "Acuan", INV, "2020", "5")
    assert data(semen) == before


# ---- F-06: tempel blok, isi, cari dan ganti ---------------------------------------

def test_tempel_blok_semua_atau_tidak_sama_sekali(semen):
    k, before = "bagian:energi", data(semen)
    block = [dict(id=rid("Aliran", f, "harga"), col=str(y), v=str(10 * i + j)) for i, f in enumerate(("Batu bara", "Biomassa", "Listrik")) for j, y in enumerate((2030, 2035, 2040))]
    semen.edit(k, BASE, block)
    row = cells(semen, k, tab="harga")[rid("Aliran", "Biomassa", "harga")]
    assert [row[y][0] for y in ("2030", "2035", "2040")] == [10, 11, 12]
    semen.undo()                                                            # satu tempelan = satu langkah
    assert data(semen) == before
    with pytest.raises(EditError):
        semen.edit(k, BASE, [*block[:-1], block[-1] | dict(v="salah")])
    assert data(semen) == before


def test_cari_dan_ganti(semen):
    n = semen.find("160", "skenario", BASE)
    assert any(h["addr"][:3] == list(INV) for h in n["hits"])
    assert semen.replace("160", "165", "skenario", BASE)["count"] == n["count"]
    assert semen.s.book.cells[BASE][Addr(*INV)].number == 165 and semen.find("160", "skenario", BASE)["count"] == 0
    semen.undo()
    assert semen.s.book.cells[BASE][Addr(*INV)].number == 160
    assert semen.find("160", "tabel", BASE, [rid(*INV)])["count"] == 1
    put(semen, K, BASE, INV, "2040", "123")                                 # angka di kolom tahun juga ikut
    assert semen.replace("123", "124", "tabel", BASE, [rid(*INV)])["count"] == 1 and cells(semen, K)[rid(*INV)]["2040"][0] == 124
    semen.undo(), semen.undo()
    assert semen.find("harga karbon indonesia", "semua", BASE)["count"] >= 1  # di dalam rumus


# ---- U-02: urungkan ---------------------------------------------------------------

def test_urungkan_lebih_dari_50_langkah(semen):
    snaps = [data(semen)]
    for i in range(60):
        if i % 20 == 7:
            semen.branch("delete", "objek:Teknologi/" + ("Kiln dengan CCS", "Kiln efisien", "Pembangkit panas buang")[i // 20])
        elif i == 34:
            semen.scenario("hapus", "Target terlalu ketat")
        elif i == 35:
            semen.branch("rename", "objek:Aliran/Biomassa", name="Sekam")
        else:
            put(semen, "objek:Aliran/Listrik", BASE, ("Aliran", "Listrik", "harga"), "nilai", str(5000 + i))
        snaps.append(data(semen))
    assert len(semen.s.undo_) == 60
    for want in reversed(snaps[:-1]):
        semen.undo()
        assert data(semen) == want
    for want in snaps[1:]:
        semen.redo()
        assert data(semen) == want
    with pytest.raises(EditError):
        semen.redo()
    semen.undo()
    put(semen, K, BASE, INV, "nilai", "1") if objects.exists(semen.s.book, K) else semen.branch("rename", "proyek", name="Lain")
    with pytest.raises(EditError):                                           # perubahan baru menghapus langkah yang bisa diulangi
        semen.redo()


# ---- S-01 sampai S-06: skenario -----------------------------------------------------

def test_kelola_skenario(semen):
    s = semen.scenario
    s("tambah", "Baru", parent="Acuan", mode="accounting")
    s("nama", "Baru", new="Baru sekali")
    s("catatan", "Baru sekali", note="percobaan")
    s("induk", "Baru sekali", parent="Biomassa")
    s("gabungan", "Baru sekali", sources=["Harga karbon saja"])
    two = s("salin", "Baru sekali")["name"]
    for n in ("Baru sekali", two):
        x = semen.s.book.scenario(n)
        assert (x.parent, x.mode, x.note, x.sources) == ("Biomassa", "accounting", "percobaan", ["Harga karbon saja"])
    with pytest.raises(EditError):
        s("induk", "Biomassa", parent="Baru sekali")                         # melingkar
    s("hapus", "Baru sekali")
    assert semen.s.book.scenario("Baru sekali") is None


def test_salin_hasil_dan_bandingkan(semen):
    semen.copy_result("Acuan", "Rencana")
    assert cost(semen.s.book, "Rencana") == pytest.approx(cost(semen.s.book, "Acuan"), rel=1e-6)
    d = semen.compare("Acuan", "Rencana")
    assert any(r["place"] == "Mode hitung" for r in d["rows"])
    pct = [v for r in d["rows"] if r["unit"] == "%" for v in (r["b"].values() if isinstance(r["b"], dict) else [r["b"]]) if isinstance(v, (int, float))]
    assert pct and 1 < max(pct) <= 100.0001                                 # persen, bukan pecahan
    assert semen.compare("Acuan", "Acuan")["rows"] == []


# ---- H-01, H-09, F-07: menghitung ---------------------------------------------------

def test_hanya_skenario_terpengaruh_yang_usang(semen):
    s = semen.s
    assert calc(semen) == 6 and {s.status(x) for x in s.scenarios()} == {"terkini"}
    assert calc(semen) == 0
    put(semen, "objek:Aliran/Biomassa", "Biomassa", ("Aliran", "Biomassa", "harga"), "nilai", "3")
    stale = {x for x in s.scenarios() if s.status(x) == "usang"}
    assert stale == {"Biomassa", "Harga karbon", "Rencana analis", "Target terlalu ketat"}      # yang menggabungkannya, dan anaknya
    assert {r["name"] for r in s.state()["scenarios"] if r["status"] == "usang"} == stale
    assert query(semen, measure="emisi")["stale"] and calc(semen) == 4
    semen.undo()                                                            # data lama kembali, jadi hasil lamanya cocok lagi
    assert {s.status(x) for x in s.scenarios()} == {"terkini"}


def test_hasil_di_layar_sama_dengan_mesin(semen):
    calc(semen, ["Harga karbon"])
    want = [r["scope1"] for r in semen.s.book.run("Harga karbon").tables["emisi_total"]]
    for by in ("total", "komponen", "proses", "teknologi"):
        q = query(semen, measure="emisi", by=by, scenario="Harga karbon")
        assert [sum(s["y"][i] or 0 for s in q["series"]) for i in range(len(q["years"]))] == pytest.approx(want), by


def test_semua_ukuran_bisa_dipecah_dan_dibandingkan(semen):
    calc(semen, ["Acuan", "Harga karbon"])
    both = dict(scenario="Harga karbon", reference="Acuan", scenarios=["Acuan", "Harga karbon"])
    for m, _ in query(semen)["options"]["measure"]:
        for by, _ in query(semen, measure=m)["options"]["by"]:
            for value in (("mutlak", "selisih", "selisih%") if by == "skenario" else ("mutlak", "persen")):
                r = query(semen, measure=m, by=by, value=value, **both)
                want = value if value != "persen" or r["total"] else "mutlak"      # persen hanya berlaku bila ada jumlahnya
                assert r["value"] == want and r["series"] and all(len(s["y"]) == len(r["years"]) for s in r["series"]), (m, by, value)
    y = {s["n"]: s["y"] for s in query(semen, measure="emisi", by="skenario", **both)["series"]}
    diff = {s["n"]: s["y"] for s in query(semen, measure="emisi", by="skenario", value="selisih", **both)["series"]}
    assert diff["Harga karbon"] == pytest.approx([p - q for p, q in zip(y["Harga karbon"], y["Acuan"])]) and any(diff["Harga karbon"]) and not any(diff["Acuan"])
    f = query(semen, measure="energi", by="aliran", scenario="Acuan", filters=dict(proses="Kiln"), first=2030, last=2040, step=5)
    assert f["years"] == [2030, 2035, 2040] and f["filters"] == dict(proses="Kiln")


def test_riwayat_mencatat_yang_berhasil_dan_yang_gagal(semen):
    calc(semen)
    h = semen.problems()["history"]
    assert len(h) == 6 and all(x["waktu"] and x["detik"] >= 0 and x["status"] for x in h)
    bad = next(x for x in h if x["skenario"] == "Target terlalu ketat")
    assert bad["status"] == "melanggar batas" and any(m["addr"] and m["addr"][0] == "Batas" for m in bad["pesan"])
    assert {r["name"] for r in semen.s.state()["scenarios"] if r.get("bad")} == {"Target terlalu ketat"}
    put(semen, "objek:Teknologi/Kiln lama", BASE, ("Teknologi", "Kiln lama", "umur"), "nilai", "-5")
    calc(semen, ["Acuan"], True)
    last = semen.problems()["history"][-1]
    assert last["status"] == "data salah" and any(m["addr"] and m["addr"][1] == "Kiln lama" for m in last["pesan"])
    assert semen.s.status("Acuan") == "usang"                               # hasil lama tetap ada, dan ditandai


def test_hentikan_dan_aplikasi_tetap_bisa_dipakai(semen):
    semen.branch("set", "proyek", prop="end_year", value="2150")             # cukup lama untuk sempat dihentikan
    semen.run(None, True)
    with pytest.raises(EditError):
        semen.run(None, True)
    end = time.monotonic() + 20
    while not any(s["status"] == "berjalan" for s in semen.s.progress()["skenario"]) and time.monotonic() < end:
        time.sleep(0.01)
    t = time.perf_counter()
    put(semen, K, BASE, INV, "nilai", "170")
    semen.table(K)
    assert time.perf_counter() - t < 1 and semen.s.progress()["aktif"]
    assert semen.cancel()["ok"]
    semen.s.wait(10)
    j = semen.s.progress()
    assert not j["aktif"] and "dibatalkan" in {s["status"] for s in j["skenario"]}
    assert semen.problems()["history"][-1]["status"] == "dibatalkan"


def test_satu_perubahan_terlihat_di_bawah_satu_detik(semen):
    t = time.perf_counter()
    put(semen, K, BASE, INV, "nilai", "171")
    semen.s.state(), semen.table(K), semen.problems()
    assert time.perf_counter() - t < 1


# ---- U-04: tampilan ----------------------------------------------------------------

def test_pengaturan_bertahan(api):
    panel = dict(kiri=["pesan"], kanan=["model"], bawah=["grafik", "properti"], tutup=["pesan"])
    api.settings(tema="gelap", aksen="hijau", kepadatan="rapat", desimal=".", panel=panel, ukuran=dict(kiri=200, kanan=300, bawah=150), entah=1, tahun="x")
    s = Settings().data
    assert (s["tema"], s["aksen"], s["kepadatan"], s["desimal"], s["panel"], s["ukuran"]["kanan"]) == ("gelap", "hijau", "rapat", ".", panel, 300)
    assert "entah" not in s and s["tahun"] == 5
    (session.home() / "pengaturan.json").write_text("{rusak", "utf-8")
    assert Settings().data["tema"] == "terang"


# ---- F-01: berkas dan pemulihan -----------------------------------------------------

def test_simpan_buka_dan_jangan_menimpa(semen):
    calc(semen, ["Acuan"])
    p = semen.save("Semen saya")["path"]
    assert Path(p).name == "Semen saya.divo" and not semen.s.dirty()
    book = data(semen)
    semen.new(name="Lain")
    with pytest.raises(FileExistsError):
        semen.save("Semen saya")
    semen.open(p)
    assert data(semen) == book and semen.s.status("Acuan") == "terkini" and len(semen.s.history) == 1
    semen.close()
    assert semen.s.state()["recent"][0]["path"] == p and semen.files()["files"][0]["name"] == "Semen saya"
    assert not list((session.home() / "pemulihan").iterdir())
    with pytest.raises(FileError):
        semen.open(p + "x")


def test_simpan_otomatis_dalam_satu_menit(semen):
    assert session.AUTOSAVE_MAX < 60
    put(semen, K, BASE, INV, "nilai", "172")
    end = time.monotonic() + 15
    while semen.s.dirty_since and time.monotonic() < end:
        time.sleep(0.1)
    semen.s._saving.acquire(), semen.s._saving.release()                     # tunggu penulisannya selesai
    assert store.load(semen.s._file()).cells[BASE][Addr(*INV)].number == 172


def test_tutup_paksa_lalu_pulihkan():
    code = """
import time
from divo.app.session import Session
from divo.app.server import Api
from divo.app import table
from divo.schema import Addr
a = Api(Session()); a.example()
a.edit("objek:Teknologi/Kiln efisien", "Data dasar", [dict(id=table.row_id(Addr("Teknologi", "Kiln efisien", "investasi")), col="nilai", v="173")])
while not a.s.autosaved: time.sleep(0.05)
print("siap", flush=True); time.sleep(60)
"""
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", code], stdout=subprocess.PIPE, text=True, env=os.environ | dict(PYTHONPATH=SRC))
    try:
        assert p.stdout.readline().strip() == "siap"
        s = Session()
        assert s.recoverable() == []                                        # masih terbuka di sana, jadi tidak ditawarkan
    finally:
        p.kill()                                                            # sama dengan 'End task' di Windows
        p.wait()
    found = s.recoverable()
    assert [x["nama"] for x in found] == [cement_book().name]
    s.recover(found[0]["id"])
    assert s.book.cells[BASE][Addr(*INV)].number == 173 and s.dirty()
    s.close()
    assert s.recoverable() == []
    s.stopped.set()


def test_nomor_proses_yang_dipakai_ulang(semen):
    assert session._alive(os.getpid(), session._now())
    assert not session._alive(os.getpid(), "2020-01-01T00:00:00+07:00")      # proses ini mulai jauh sesudahnya, jadi bukan penulisnya


def test_impor_dan_ekspor(semen):
    p = semen.export("semen.xlsx")["path"]
    with pytest.raises(FileExistsError):
        semen.export("semen.xlsx")
    assert (got := semen.s.read_import(p, "semen.xlsx"))["jumlah"] == 0 and not got["ditolak"]
    put(semen, K, BASE, INV, "nilai", "180")
    assert semen.s.read_import(p, "semen.xlsx")["jumlah"] == 1
    semen.apply_import()
    assert semen.s.book.cells[BASE][Addr(*INV)].number == 160
    semen.undo()
    assert semen.s.book.cells[BASE][Addr(*INV)].number == 180
    semen.s.read_import(p, "semen.xlsx")
    semen.apply_import(as_new=True)
    assert semen.s.book.cells[BASE][Addr(*INV)].number == 160 and not semen.s.undo_


# ---- Server: hanya untuk layarnya sendiri ---------------------------------------------

@pytest.fixture
def app():
    a = server.App()
    threading.Thread(target=a.serve_forever, kwargs=dict(poll_interval=0.05), daemon=True).start()
    yield a
    a.finish()
    a.server_close()


def call(app, path, body=b"{}", **headers):
    head = {"X-Divo": app.token} | {k.replace("_", "-"): v for k, v in headers.items()}
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{app.server_address[1]}{path}", body, head), timeout=20) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def test_server_menolak_yang_bukan_layarnya(app):
    assert call(app, "/api/state")[0] == 200
    assert call(app, "/api/state", X_Divo="salah")[0] == 403
    assert call(app, "/api/state", Host="situs-lain.com")[0] == 403
    assert call(app, "/?k=salah", None)[0] == 403
    assert call(app, f"/?k={app.token}", None)[0] == 200
    assert app.server_address[0] == "127.0.0.1"
    up = "%2e%2e"
    for p in (f"/{up}/server.py", f"/{up}%5cserver.py", f"/{up}/web/app.js", "/index.html", "/tidak-ada.js"):
        assert call(app, p, None)[0] == 404
    for name in ("s", "__init__", "_steps", "dec", "entah"):
        assert call(app, f"/api/{name}")[0] == 404
    assert "default-src 'self'" in call(app, "/app.js", None)[2]["Content-Security-Policy"]


def test_layar_tidak_memuat_apa_pun_dari_internet():
    for p in server.WEB.iterdir():
        text = p.read_bytes().decode("utf-8", "ignore").replace("http://www.w3.org/2000/svg", "")
        assert "http://" not in text and "https://" not in text, p.name


def test_pesan_kesalahan_server(app):
    said = lambda r: json.loads(r[1])["error"]
    r = call(app, "/api/table", b'{"branch":"proyek"}')
    assert r[0] == 400 and "Belum ada proyek" in said(r)
    for path, body in (("example", b"{}"), ("save", b'{"path":"a"}'), ("example", b"{}")):
        assert call(app, "/api/" + path, body)[0] == 200
    r = call(app, "/api/save", b'{"path":"a"}')
    assert r[0] == 409 and "a.divo" in said(r)
    r = call(app, "/api/edit", b'{"branch":1}')
    assert r[0] == 500 and "aman" in said(r) and (session.home() / "kesalahan.txt").is_file()


def test_impor_lewat_server(app):
    call(app, "/api/example")
    p = json.loads(call(app, "/api/export", b'{"path":"x.xlsx"}')[1])["path"]
    code, body, _ = call(app, "/api/import", Path(p).read_bytes(), X_Nama="x.xlsx")
    assert code == 200 and json.loads(body)["preview"]["jumlah"] == 0
    code, body, _ = call(app, "/api/import", b"bukan excel", X_Nama="x.xlsx")
    assert code == 400 and json.loads(body)["error"]
    csv = "Skenario;Objek;Nama;Variabel;Cara;Nilai;Satuan\nData dasar;Teknologi;Kiln hantu;investasi;tetap;1;USD/t"
    code, body, _ = call(app, "/api/import", csv.encode(), X_Nama="data%20saya.csv")
    assert code == 200 and "data saya.csv baris 2" in json.loads(body)["preview"]["ditolak"][0]


def test_menutup_diri_dan_tidak_berjalan_dua_kali():
    env, run = os.environ | dict(PYTHONPATH=SRC), [sys.executable, "-X", "utf8", "-m", "divo", "buka", "--tanpa-jendela"]
    p = subprocess.Popen(run, stdout=subprocess.PIPE, text=True, env=env)
    try:
        url = p.stdout.readline().strip()
        assert url.startswith("http://127.0.0.1:")
        assert "sudah terbuka" in subprocess.run(run, capture_output=True, text=True, env=env, timeout=30).stdout
        base, key = url.split("?k=")
        urllib.request.urlopen(urllib.request.Request(base + "tutup", key.encode()), timeout=5)
        assert p.wait(20) == 0 and not (session.home() / "berjalan.json").exists()
    finally:
        if p.poll() is None:
            p.kill()
