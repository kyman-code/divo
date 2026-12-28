"""v1.0 Final: setiap kesalahan yang ditemukan saat uji penuh, supaya tidak muncul lagi."""
import json
import os
import random
import re
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import replace

import pytest
from cases import random_case, to_divo

import divo
from divo import BuildLimit, EmissionLimit, StockLimit, SupplyLimit, calculate, optimize, sheet, store, units
from divo.__main__ import main
from divo.app import objects, server, session, views
from divo.app.objects import EditError
from divo.app.server import Api
from divo.app.session import ChangedError, Session
from divo.book import BASE
from divo.example import NEW, small_cement
from divo.examples import EXAMPLES
from divo.schema import FLOW, TECH
from divo.series import SeriesError, parse_number
from divo.sheet import SheetError
from divo.store import FileError
from test_v03_layar import calc, folders, put  # noqa: F401

COAL = (FLOW, "Batu bara", "harga")


@pytest.fixture
def api():
    a = Api(Session())
    a.example("semen")
    yield a
    a.s.cancel()
    a.s.stopped.set()


def price(api_or_book):
    b = getattr(getattr(api_or_book, "s", None), "book", api_or_book)
    return b.find(BASE, COAL)[0].number


def reprice(api, v):
    put(api, "objek:Aliran/Batu bara", BASE, COAL, "nilai", v)


# ---- Hasil tidak bergantung pada satuan yang dipilih ------------------------

def in_units(name, money, co2, mass, energy):
    b = EXAMPLES[name][2]()
    b.money, b.emission_unit = money, co2 + " CO2"
    for f in b.flows:
        for d, u in (("massa", mass), ("energi", energy)):
            if u and units.dimension(f.unit) == d:
                objects.set_property(b, "objek:Aliran/" + f.name, "unit", u)
    return b


def size(text):
    return float(units.parse(text)[0][0].factor)


COMMON = [("USD", "t", "t", "GJ"), ("juta USD", "Mt", "Mt", "GJ"), ("juta USD", "Mt", "t", "GJ"), ("miliar USD", "Mt", "kt", "PJ")]


@pytest.mark.parametrize("name", ["semen", "baja"])
@pytest.mark.parametrize("u", [*COMMON, ("miliar USD", "Gt", "kg", "MJ"), ("USD", "kg", "Mt", "MWh")], ids=lambda u: "-".join(u).replace(" ", "_"))
def test_satuan_hasil_tidak_mengubah_hasil(name, u):
    base, other = EXAMPLES[name][2](), in_units(name, *u)
    money = float(units.parse(u[0], other.rates())[0][0].factor / units.parse(base.money, base.rates())[0][0].factor)
    co2 = size(u[1]) / size(base.emission_unit.replace(" CO2", ""))
    for s in base.scenarios:
        a, b = calculate(base, s.name)[0], calculate(other, s.name)[0]
        assert a.feasible == b.feasible, s.name
        for x, y in zip(a.tables["biaya"], b.tables["biaya"]):
            assert y["tujuan"] * money == pytest.approx(x["tujuan"], rel=1e-6), (s.name, x["tahun"])
        for x, y in zip(a.tables["emisi_total"], b.tables["emisi_total"]):
            assert y["scope1"] * co2 == pytest.approx(x["scope1"], rel=1e-4), (s.name, x["tahun"])


def rescaled(p, g):
    """Proyek yang sama, tetapi setiap aliran, uang, dan emisi memakai satuan lain."""
    f, u, e = {x.name: 10.0 ** g.randint(-6, 6) for x in p.flows}, 10.0 ** g.randint(-6, 3), 10.0 ** g.randint(-6, 6)
    m = lambda v, k: None if v is None else {y: x * k for y, x in v.items()} if isinstance(v, dict) else v * k
    flows = [replace(x, price=m(x.price, u / f[x.name]), tax=m(x.tax, u / f[x.name]), ef_fossil=m(x.ef_fossil, e / f[x.name]), ef_bio=m(x.ef_bio, e / f[x.name]),
                     ef_scope2=m(x.ef_scope2, e / f[x.name]), demand=m(x.demand, f[x.name])) for x in p.flows]
    techs, limits, out = [], [], {t.name: f[t.output] for t in p.techs}
    for t in p.techs:
        o = f[t.output]
        techs.append(replace(t, outputs={k: m(v, f[k] / o) for k, v in t.outputs.items()}, inputs={k: m(v, f[k] / o) for k, v in t.inputs.items()},
                             process_co2=m(t.process_co2, e / o), invest=m(t.invest, u / o), opex=m(t.opex, u / o), existing=m(t.existing, o),
                             retrofits=[replace(r, invest=m(r.invest, u / o)) for r in t.retrofits]))
    for x in p.limits:
        if isinstance(x, (BuildLimit, StockLimit)):
            k = out[x.techs[0]]
            x = replace(x, min=m(x.min, k), max=m(x.max, k), **(dict(seed=x.seed * k) if isinstance(x, BuildLimit) else {}))
        elif isinstance(x, SupplyLimit):
            x = replace(x, min=m(x.min, f[x.flow]), max=m(x.max, f[x.flow]))
        elif isinstance(x, EmissionLimit):
            x = replace(x, max=m(x.max, e))
        limits.append(x)
    return replace(p, flows=flows, techs=techs, limits=limits, carbon_price=m(p.carbon_price, u / e)), u, e


@pytest.mark.parametrize("seed", range(5000, 5030))
def test_kasus_acak_dalam_satuan_acak(seed):
    p = to_divo(random_case(seed, True))
    q, u, e = rescaled(p, random.Random(seed))
    a, b = optimize(p), optimize(q)
    assert [c["tahun"] for c in a.conflicts][:1] == [c["tahun"] for c in b.conflicts][:1]
    last = a.conflicts[0]["tahun"] if a.conflicts else 9999             # sesudahnya ada beberapa jawaban yang sama baiknya
    for x, y in zip(a.tables["biaya"], b.tables["biaya"]):
        assert x["tahun"] >= last or x["tujuan"] * u == pytest.approx(y["tujuan"], rel=1e-6)
    for x, y in zip(a.tables["emisi_total"], b.tables["emisi_total"]):
        assert x["tahun"] >= last or x["scope1"] * e == pytest.approx(y["scope1"], rel=1e-4)


@pytest.mark.parametrize("huge", [1e6, 1e10, 1e14])
@pytest.mark.parametrize("what", ["pemakaian", "biaya", "emisi"])
def test_teknologi_ekstrem_yang_tidak_dipilih_tidak_mengganggu(huge, what):
    """Perkiraan ukuran wajar sempat membengkak, sehingga kekurangan batu bara tidak terlihat dan batas emisi dianggap terpenuhi."""
    p = small_cement(carbon=True, cap={2025: 900, 2050: 50})
    kiln = p.tech[NEW]
    extra = replace(kiln, name="Kiln khayal", existing={},
                    inputs={k: v * (huge if what == "pemakaian" else 1) for k, v in kiln.inputs.items()},
                    invest=kiln.invest if what != "biaya" else huge, process_co2=kiln.process_co2 if what != "emisi" else huge)
    a, b = optimize(p), optimize(replace(p, techs=[*p.techs, extra]))
    assert a.feasible == b.feasible
    for x, y in zip(a.tables["biaya"], b.tables["biaya"]):
        assert y["tujuan"] == pytest.approx(x["tujuan"], rel=1e-6), x["tahun"]
    for x, y in zip(a.tables["emisi_total"], b.tables["emisi_total"]):
        assert y["scope1"] == pytest.approx(x["scope1"], rel=1e-6), x["tahun"]
    for r in b.tables["neraca"]:
        assert r["kekurangan"] <= 1e-6 * max(r["pakai"], r["permintaan"]), (r["tahun"], r["aliran"])


def test_analisis_sama_dalam_satuan_lain():
    """Alasan pemilihan teknologi dan kurva abatement memakai ambang yang relatif."""
    seen = []
    for u in (("ribu USD", "kt", "", ""), COMMON[0], COMMON[3], ("miliar USD", "Gt", "kg", "MJ"), ("USD", "kg", "Mt", "MWh")):
        b = in_units("semen", *u)
        runs, got = [calculate(b, s)[1] for s in ("Harga karbon saja", "Rencana analis")], {}
        for r in runs:
            for y in (2025, 2050):
                v = views.build(runs, b, "abatement", scenario=r.scenario, year=y)
                got[r.scenario, y] = [(x["langkah"], x["alasan"]) for x in v["data"]["langkah"]]
                v = views.build(runs, b, "teknologi", scenario=r.scenario, year=y, product="Klinker")
                got[r.scenario, y, "alasan"] = [(x["nama"], re.sub(r"[\d.,]+ \S+/\S+", "#", x["alasan"])) for x in v["data"]["baris"]]
        seen.append(got)
    assert all(x == seen[0] for x in seen)


def test_salinan_optimasi_ikut_saat_satuan_aliran_diganti():
    b = EXAMPLES["semen"][2]()
    s = b.copy_result(b.run("Harga karbon"), "Salinan")
    flow = next(f for f in b.flows if units.dimension(f.unit) == "energi" and f.unit != "MJ")
    s.detail["surplus"] = [[flow.name, 2025, 2.0], ["Aliran lain", 2025, 3.0]]
    k = size(flow.unit) / size("MJ")
    objects.set_property(b, f"objek:Aliran/{flow.name}", "unit", "MJ")
    assert s.detail["surplus"] == [[flow.name, 2025, pytest.approx(2.0 * k)], ["Aliran lain", 2025, 3.0]]


# ---- Menyimpan dan mengimpor tidak menghilangkan perubahan --------------------

def two_windows(api):
    path = api.save("bersama")["path"]
    other = Api(Session())
    other.open(path)
    return path, other


def test_berkas_yang_diubah_di_tempat_lain_tidak_ditimpa_diam_diam(api):
    path, other = two_windows(api)
    reprice(other, "111")
    other.save()
    reprice(api, "222")
    with pytest.raises(ChangedError, match="sudah diubah di tempat lain"):
        api.save(None, True)
    assert price(store.load(path)) == 111 and price(api) == 222         # dua-duanya masih utuh
    api.save("milik saya")                                              # jalan pertama: berkas lain
    assert price(store.load(path)) == 111
    api.open(path)
    reprice(api, "333")
    api.save()                                                          # sesudah dibuka lagi, biasa saja
    reprice(other, "444")
    other.save(None, True, force=True)                                  # jalan kedua: sengaja menimpa
    assert price(store.load(path)) == 444
    reprice(other, "445")
    other.save()
    other.s.cancel(), other.s.stopped.set()


def test_pemulihan_tetap_tahu_berkasnya_sudah_berubah(api):
    path, other = two_windows(api)
    reprice(api, "222")
    api.s.autosave()
    reprice(other, "111")
    other.save()
    after = Session()
    after.recover(after.recoverable()[0]["id"])
    with pytest.raises(ChangedError):
        after.save()
    other.s.cancel(), other.s.stopped.set()


def test_impor_hanya_untuk_keadaan_yang_dibaca(api, tmp_path):
    file = tmp_path / "data.xlsx"
    sheet.write_workbook(api.s.book, file)
    api.s.read_import(file)
    reprice(api, "222")
    with pytest.raises(EditError, match="berubah sejak"):
        api.s.apply_import()
    assert price(api) == 222
    api.s.read_import(file)
    api.example("baja")
    with pytest.raises(EditError):
        api.s.apply_import()
    assert api.s.book.flow("Baja cair") or not api.s.book.flow("Klinker")


# ---- Berkas jaringan dan berkas yang rusak -------------------------------------

def test_alamat_folder_jaringan():
    class P:
        def __init__(self, uri): self.uri = uri
        def resolve(self): return self
        def as_uri(self): return self.uri
    assert store._uri(P("file://server/bagian/a%20b.divo")) == "file:////server/bagian/a%20b.divo"
    assert store._uri(P("file:///C:/a.divo")) == "file:///C:/a.divo"


def spoil(path, sql, *a):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(sql, a)


@pytest.mark.parametrize("sql", ["DROP TABLE data", "UPDATE info SET isi = '{'", "UPDATE objek SET isi = '[1'", "UPDATE data SET nilai = x'00'"])
def test_data_yang_rusak_dijelaskan(tmp_path, sql):
    path = tmp_path / "a.divo"
    store.save(EXAMPLES["semen"][2](), path)
    spoil(path, sql)
    with pytest.raises(FileError):
        store.load(path)


def test_hasil_yang_rusak_tidak_menghalangi_datanya(api, tmp_path):
    b = EXAMPLES["semen"][2]()
    path = tmp_path / "a.divo"
    store.save(b, path, [calculate(b, "Acuan")[1]])
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DROP TABLE perhitungan")
    with pytest.raises(FileError):
        store.load_runs(path)
    api.open(str(path))
    assert store.fingerprint(api.s.book, "Acuan") == store.fingerprint(b, "Acuan")
    assert "hasil perhitungan" in api.s.notice


# ---- Angka di luar batas --------------------------------------------------------

@pytest.mark.parametrize("text", ["1e400", "-1e400", "1e300", "1e-300", "inf", "nan"])
def test_angka_di_luar_batas_ditolak(api, text):
    with pytest.raises(SeriesError):
        parse_number(text)
    old = price(api)
    with pytest.raises(EditError):
        reprice(api, text)
    assert price(api) == old
    json.dumps(store.to_dict(api.s.book), allow_nan=False)              # tidak ada Infinity yang tersimpan


def test_angka_terlalu_besar_dijelaskan_di_datanya():
    b = EXAMPLES["semen"][2]()
    b.set(COAL, 1e20, "USD/t")
    assert any(x.level == "salah" and tuple(x.addr or ())[:3] == COAL and "terlalu besar" in x.text for x in b.check("Acuan"))
    b.set(COAL, {2025: 1.0, 2026: 1e20}, "USD/t")
    assert any(x.level == "salah" and tuple(x.addr or ())[:3] == COAL and "terlalu besar" in x.text for x in b.check("Acuan"))


# ---- Label ilustrasi di layar dan di setiap ekspor --------------------------------

def test_label_ilustrasi_ikut_ke_semua_keluaran(api, tmp_path):
    from openpyxl import load_workbook
    calc(api, ["Acuan"])
    assert api.s.state()["label"] == "Angka ilustrasi"
    says = lambda p: "ilustrasi" in (" ".join(str(c) for ws in load_workbook(p).worksheets for r in ws.iter_rows(values_only=True) for c in r if c)
                                     if p.endswith("x") else open(p, encoding="utf-8-sig").read()).casefold()
    for ext in ("xlsx", "csv"):
        assert says(api.export(str(tmp_path / f"proyek.{ext}"))["path"])
        assert says(api.save_view(str(tmp_path / f"tabel.{ext}"), "neraca")["path"])
        assert says(api.save_extract(str(tmp_path / f"ekstrak.{ext}"), keys=["hasil/energi"], scenarios=["Acuan"])["path"])
    assert "ilustrasi" in str(api.s.compose("Laporan", "", ["Acuan"], None)[:4]).casefold()
    web = open(server.__file__.replace("server.py", "web/analisis.js"), encoding="utf-8").read()
    assert "S().label" in web                                           # kaki gambar PNG dan SVG
    api.s.book.note = "Data pabrik"
    assert api.s.state()["label"] == ""


def test_sisa_pembulatan_bukan_peringatan():
    # Listrik yang seluruhnya dibeli pernah dilaporkan "berlebih 5,7e-14 GWh"
    for _, _, make in EXAMPLES.values():
        b = make()
        for sc in [x.name for x in b.scenarios]:
            for note in b.run(sc).notes:
                assert not re.search(r"e-1\d", note), (sc, note)


@pytest.mark.skipif(sys.platform != "win32", reason="diukur lewat Windows")
def test_memori_setiap_proses_kecil():
    # numpy bawaan memesan ratusan MB, sehingga Divo gagal terbuka di komputer yang memorinya hampir habis
    code = """
import ctypes, divo
from ctypes import wintypes as w
class C(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("pf", w.DWORD)] + [(n, ctypes.c_size_t) for n in "a b c d e f g h i".split()]
c = C(cb=ctypes.sizeof(C))
now = ctypes.WinDLL("kernel32").GetCurrentProcess
now.restype = w.HANDLE
assert ctypes.WinDLL("psapi").GetProcessMemoryInfo(w.HANDLE(now()), ctypes.byref(c), c.cb)
print(c.i >> 20)
"""
    env = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"} | {"PYTHONPATH": os.path.dirname(os.path.dirname(divo.__file__))}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
    assert out.returncode == 0, out.stderr
    assert 5 < int(out.stdout) < 150


# ---- CSV dan terminal ------------------------------------------------------------

def test_csv_yang_tidak_terbaca_dijelaskan(tmp_path):
    bad, b = tmp_path / "a.csv", EXAMPLES["semen"][2]()
    bad.write_bytes(b"Lembar;x\n\x81\x8d\x8f\x90\x9d;1\n")
    with pytest.raises(SheetError, match="tidak terbaca"):
        sheet.read_csv(bad, b)
    bad.write_text("a,b\n" + "x" * 200_000 + ",1\n", "utf-8")
    with pytest.raises(SheetError):
        sheet.read_csv(bad, b)


def test_ekspor_tidak_menimpa_dan_berkas_terkunci_dijelaskan(tmp_path, capsys):
    path, out = tmp_path / "a.divo", tmp_path / "a.xlsx"
    store.save(EXAMPLES["semen"][2](), path)
    out.write_text("milik orang", "utf-8")
    assert main(["ekspor", str(path), str(out)]) == 2
    assert out.read_text("utf-8") == "milik orang" and "--timpa" in capsys.readouterr().err
    assert main(["ekspor", str(path), str(out), "--timpa"]) == 0 and out.read_bytes()[:2] == b"PK"
    (tmp_path / "folder.xlsx").mkdir()
    assert main(["ekspor", str(path), str(tmp_path / "folder.xlsx"), "--timpa"]) == 2
    assert "Gagal" in capsys.readouterr().err


def test_galat_windows_dijelaskan_di_terminal(monkeypatch, capsys):
    def locked(*a):
        raise PermissionError(13, "Permission denied", "hasil.xlsx")
    monkeypatch.setattr("divo.__main__.load", locked)
    assert main(["ekspor", "a.divo", "hasil.xlsx"]) == 2
    err = capsys.readouterr().err
    assert "hasil.xlsx" in err and "tutup dulu" in err and "Traceback" not in err
