"""v0.5 Kandidat rilis. Setiap uji menyebut nomor kebutuhan di PRD (F-02, F-08, F-09, P-01 sampai P-04, non-fungsional)."""
import asyncio
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

import pytest

import divo
from divo import store
from divo.__main__ import main
from divo.app import server
from divo.app.demo import BLOCKED, Demo
from divo.app.objects import EditError
from divo.app.server import ALLOWED, Api
from divo.app.session import VERSIONS, Session
from divo.book import BASE
from divo.examples import EXAMPLES, steel_book
from divo.model import PURCHASE
from divo.schema import ASSUMPTION, FLOW, LIMIT, TECH
from test_v03_layar import calc, data, folders, put, query  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "src/divo/app/web"
sys.path.insert(0, str(ROOT / "tools"))
COAL = (FLOW, "Batu bara", "harga")
text = lambda p: Path(p).read_text("utf-8")


@pytest.fixture
def api():
    a = Api(Session())
    a.example("semen")
    yield a
    a.s.cancel()
    a.s.stopped.set()


def names(api):
    return [v["nama"] for v in api.versions()["versions"]]


def ids(api):
    return {v["nama"]: v["id"] for v in api.versions()["versions"]}


# ---- F-02: riwayat versi ------------------------------------------------------------

def test_f02_dua_versi_dibandingkan_lalu_yang_lama_dipulihkan(api):
    api.version("simpan", name="Awal")
    awal = data(api)
    put(api, "objek:Aliran/Batu bara", BASE, COAL, "nilai", "6")
    api.version("simpan", name="Batu bara naik")
    api.scenario("tambah", "Baru", parent="Acuan")
    id_ = ids(api)
    d = api.compare_versions(id_["Awal"], id_["Batu bara naik"])
    assert d["jumlah"] == 1 and "Batu bara" in str(d["perubahan"][0]) and "6" in str(d["perubahan"][0])
    assert api.compare_versions(id_["Awal"])["jumlah"] == 2                   # terhadap keadaan sekarang
    api.version("pulihkan", id_["Awal"])
    assert data(api) == awal and api.compare_versions(id_["Awal"])["jumlah"] == 0
    api.undo()                                                                # pemulihan bisa diurungkan
    assert api.s.book.scenario("Baru") and data(api) != awal


def test_f02_versi_ikut_berkas_dan_yang_otomatis_dibatasi(api, tmp_path):
    api.version("simpan", name="Bernama")
    p = tmp_path / "a.divo"
    for i in range(VERSIONS + 5):
        put(api, "objek:Aliran/Batu bara", BASE, COAL, "nilai", str(10 + i))
        api.save(str(p), overwrite=True)
    api.save(str(p), overwrite=True)                                          # isi sama: tidak ada versi baru
    lama = names(api)
    assert lama.count("Disimpan") == VERSIONS and "Bernama" in lama
    api.close()
    api.open(str(p))
    assert names(api) == lama
    api.version("pulihkan", ids(api)["Bernama"])
    assert api.s.book.flow("Batu bara") and api.compare_versions(ids(api)["Bernama"])["jumlah"] == 0


def test_f02_simpan_tanpa_perubahan_tidak_menambah_versi_dan_yang_dinamai_tidak_dibuang(api, tmp_path):
    p = str(tmp_path / "a.divo")
    api.save(p)
    api.save(p)
    assert names(api) == ["Disimpan"]
    api.version("nama", ids(api)["Disimpan"], "Dikirim ke direksi")            # versi otomatis yang diberi nama
    for i in range(VERSIONS + 1):
        put(api, "objek:Aliran/Batu bara", BASE, COAL, "nilai", str(10 + i))
        api.save(p)
    assert "Dikirim ke direksi" in names(api) and len(names(api)) == VERSIONS + 1


def test_layar_tahu_proyeknya_berganti_dan_berkas_yang_lebih_baru_ditolak(api, tmp_path):
    p = tmp_path / "a.divo"
    api.save(str(p))
    lama = api.s.state()["id"]
    api.scenario("tambah", "x", parent="Acuan")
    assert api.s.state()["id"] == lama
    api.open(str(p))
    assert api.s.state()["id"] != lama
    c = sqlite3.connect(p)
    with c:
        c.execute(f"PRAGMA user_version = {store.FORMAT_PLANTS + 1}")
    c.close()
    with pytest.raises(store.FileError, match="lebih baru"):
        api.open(str(p))


def test_f02_ganti_nama_hapus_dan_yang_salah(api):
    api.version("simpan", name="  Sebelum   rapat ")
    assert names(api) == ["Sebelum rapat"]
    api.version("nama", ids(api)["Sebelum rapat"], "Untuk direksi")
    assert names(api) == ["Untuk direksi"]
    with pytest.raises(EditError):
        api.version("nama", ids(api)["Untuk direksi"], " ")
    with pytest.raises(EditError):
        api.compare_versions(99)
    api.version("hapus", ids(api)["Untuk direksi"])
    assert names(api) == []


@pytest.mark.parametrize("format_", [1, 2, 3, 4])
def test_f02_berkas_versi_lama_masih_terbuka_dan_dapat_versi_pertama(api, tmp_path, format_):
    p = tmp_path / "lama.divo"
    api.save(str(p))
    c = sqlite3.connect(p)
    with c:
        if format_ < 4:
            c.execute("DROP TABLE versi")
        if format_ < 3:
            c.execute("DROP TABLE IF EXISTS riwayat")
        c.execute(f"PRAGMA user_version = {format_}")
    c.close()
    isi = data(api)
    api.open(str(p))
    assert data(api) == isi and names(api) == ["Sebelum diubah di versi ini" if format_ < 4 else "Disimpan"]


# ---- F-08: Python dan baris perintah ------------------------------------------------

@pytest.mark.parametrize("contoh", ["semen", "baja"])
def test_f08_hasil_aplikasi_python_dan_baris_perintah_sama(api, tmp_path, contoh, capsys):
    api.example(contoh)
    if contoh == "semen":
        put(api, "objek:Aliran/Batu bara", BASE, COAL, "2050", "9")           # bukan contoh yang apa adanya
    calc(api)
    p, q = tmp_path / "a.divo", tmp_path / "b.divo"
    api.save(str(p))
    layar = {s: api.s.result(s).result["tables"] for s in api.s.scenarios()}
    b = divo.open_project(p)
    assert {s.name: divo.calculate(b, s.name)[1].result["tables"] for s in b.scenarios} == layar
    q.write_bytes(p.read_bytes())
    main(["hitung", str(q)])
    capsys.readouterr()
    runs = store.load_runs(q)
    assert {s: next(r for r in reversed(runs) if r.scenario == s).result["tables"] for s in layar} == layar


def test_f08_menyimpan_dari_python_dan_perintah_tidak_membuang_versi_dan_hasil(api, tmp_path, capsys):
    p = tmp_path / "a.divo"
    api.version("simpan", name="Penting")
    calc(api)
    api.save(str(p))
    n, v = len(store.load_runs(p)), store.load_versions(p)
    b = divo.open_project(p)
    b.set(COAL, 7, "USD/GJ")
    divo.save_project(b, p)
    assert len(store.load_runs(p)) == n and store.load_versions(p) == v
    main(["hitung", str(p)])
    capsys.readouterr()
    assert [x["nama"] for x in store.load_versions(p)] == [x["nama"] for x in v] and len(store.load_runs(p)) >= n
    assert store.load(p).find("Acuan", COAL)[0].number == 7


def test_f08_contoh_kode_di_panduan_bisa_dijalankan(tmp_path):
    bagian = text(WEB / "panduan.md").split("## Memakai dari Python")[1].split("\n## ")[0]
    kode = next(k for bahasa, k in re.findall(r"```(\w*)\n(.*?)```", bagian, re.S) if "import" in k)
    api = Api(Session())
    api.example("semen")
    api.save(str(tmp_path / "proyek.divo"))
    api.s.stopped.set()
    kode = re.sub(r"""(["'])[^"'\n]*\.divo\1""", "'proyek.divo'", kode)
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", kode], cwd=tmp_path, env=os.environ | {"PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and r.stdout.strip(), r.stderr


# ---- F-09: bantuan ------------------------------------------------------------------

def test_f09_setiap_layar_punya_bantuan_dan_tidak_ada_tautan_putus():
    slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    guide = text(WEB / "panduan.md")
    top, sub, up = {}, {}, None
    for mark, name in re.findall(r"^(##|###) (.+)$", guide, re.M):
        if mark == "##":
            up = name
            top[name] = 1
        else:
            sub[name] = up
    views = re.search(r"const VIEWS = \{(.+?)\}", text(WEB / "app.js"))[1]
    layar = re.findall(r"'([^']+)'", views)
    analisis = re.findall(r"'([^']+)'", re.search(r"const WHAT = \{(.+?)\}", text(WEB / "analisis.js"))[1])
    assert len(layar) == 9 and len(analisis) >= 7          # v1.2 menambah layar Keuangan
    assert {*layar, "Halaman awal"} <= top.keys() and all(sub.get(n) == "Hasil" for n in analisis)
    for n in (*layar, "Halaman awal", *analisis):                                  # bukan judul kosong
        isi = re.split(r"^#{2,3} ", guide.split(f"# {n}\n", 1)[1], maxsplit=1, flags=re.M)[0]
        assert len(isi) > 100, n
    semua = {slug(n) for n in (*top, *sub)}
    for f in ("panduan.md", "tutorial.md"):
        assert {m for m in re.findall(r"\]\((?:panduan\.md)?#([^)]+)\)", text(WEB / f))} <= semua


def test_f09_bantuan_tidak_mengambil_apa_pun_dari_luar():
    for p in WEB.iterdir():
        if p.suffix in (".js", ".css", ".html", ".md") and not p.name.startswith("demo"):
            luar = [u for u in re.findall(r"https?://[^\s'\"`)<>]+", text(p)) if not u.startswith(("http://www.w3.org", "http://localhost", "http://127.0.0.1"))]
            assert not luar, (p.name, luar)


# ---- Tutorial: angka yang dijanjikan sama dengan yang keluar --------------------------

class Coba:
    """Demo dijalankan seperti di browser, supaya tutorial dan P-01 diuji lewat jalan yang sama."""

    def __init__(self, contoh="semen"):
        self.d = Demo(contoh)

    def __call__(self, perintah, **args):
        r = json.loads(self.d.call(perintah, json.dumps(args)))
        assert r["status"] == 200, r
        return r["data"]

    def hitung(self):
        async def kerja():
            self("run")
            while self("ping")["job"]["aktif"]:
                await asyncio.sleep(0.01)
        asyncio.run(kerja())

    def emisi(self, skenario, tahun):
        return next(r for r in self.d.session.result(skenario).result["tables"]["emisi_total"] if r["tahun"] == tahun)["scope1"]

    def isi(self, addr, kolom, nilai, skenario=BASE, cabang=""):
        put(self.d.api, cabang or f"objek:{addr[0]}/{addr[1]}", skenario, addr, kolom, nilai)


def janji(angka):
    assert f"{angka:.10g}".replace(".", ",") in text(WEB / "tutorial.md")
    return pytest.approx(angka, abs=0.05 if angka > 60 else 0.005)


def test_tutorial_semen():
    t = Coba()
    t.hitung()
    assert t.emisi("Acuan", 2050) == janji(925.5) and t.emisi("Harga karbon saja", 2050) == pytest.approx(75.0, abs=0.05) and "75,0" in text(WEB / "tutorial.md")
    assert t.emisi("Rencana analis", 2050) == janji(409.8)
    karbon = (ASSUMPTION, "Harga karbon Indonesia", "nilai")
    t.isi(karbon, "2050", "60")
    t.hitung()
    assert t.emisi("Harga karbon saja", 2050) == janji(883.7)
    t("undo")
    t("scenario", do="tambah", name="Batu bara mahal", parent="Acuan")
    t.isi(COAL, "2050", "12", "Batu bara mahal")
    t.isi((FLOW, "Klinker", "pangsa", "Kiln dengan CCS"), "2050", "80", "Rencana analis")
    t.hitung()
    assert t.emisi("Batu bara mahal", 2050) == janji(883.7) and t.emisi("Rencana analis", 2050) == janji(150.4)
    kurva = t("view", what="abatement", choice=dict(scenario="Acuan", year=2050))["result"]
    assert "51.3" in json.dumps(kurva) and "51,3" in text(WEB / "tutorial.md")


def test_tutorial_lct_dan_gambar_pabrik():
    t = Coba()
    kunci = "divo:semen-isolasi"
    isi = {q["id"]: q["nilai"] for q in t("lct_formulir", kunci=kunci)["isian"]} | {"sasaran": "Kiln efisien"}
    t("lct_terapkan", kunci=kunci, isi=isi)
    t.hitung()
    assert t.emisi("Acuan", 2050) == janji(897.1)
    t("undo")
    t.hitung()
    assert t.emisi("Acuan", 2050) == janji(925.5)
    p = t("pfd", scenario="Acuan", id=t.d.session.book.pfd[0]["id"], year=2050)
    n = next(x for x in p["hitung"]["alat"] if x["id"] == "kiln")["neraca"]["massa"]
    assert f"{n['masuk']:.1f} {n['keluar']:.1f}" == "216.1 217.8" and 0.5 < abs(n["persen"]) < 1
    assert "216,1 t/jam" in text(WEB / "tutorial.md") and "217,8 t/jam" in text(WEB / "tutorial.md")


def test_tutorial_pasokan_dan_permintaan():
    t = Coba("pasokan")
    t.hitung()
    assert t.emisi("Permintaan saja", 2050) == janji(16.08) and t.emisi("Pasokan saja", 2050) == janji(2.13)
    assert t.emisi("Pasokan dan permintaan", 2050) == pytest.approx(0, abs=1e-6)

    def beli():
        rows = t.d.session.result("Pasokan dan permintaan").result["tables"]["pembelian"]
        return [next(r["jumlah"] for r in rows if r["tahun"] == 2050 and r["aliran"] == "Listrik" and r["pemasok"] == p) for p in (PURCHASE, "REC")]

    assert beli() == [janji(22.49)] * 2
    t.isi(("Pemasok", "REC", "harga"), "nilai", "40")
    t.hitung()
    assert beli() == pytest.approx([0, 0], abs=1e-6)


# ---- P-01, P-02: demo web -------------------------------------------------------------

def test_p01_demo_memuat_semua_contoh_bisa_diubah_dan_dihitung():
    for k, (nama, _, buat) in EXAMPLES.items():
        t = Coba(k)
        assert t("state")["state"]["name"] == buat().name and t("state")["state"]["demo"]
        t.hitung()
        assert not t("state")["state"]["missing"]
        s = t.d.session.scenarios()[0]
        lama = t.emisi(s, 2050)
        t("example", name=k)
        permintaan = next(a for a in t.d.session.book.cells[BASE] if a[2] == "permintaan")
        angka = t.d.session.book.cells[BASE][permintaan].points
        t.isi(tuple(x for x in permintaan if x), "2050", str(int(angka[2050] / 3)))       # sepertiganya, karena permintaan tiap contoh berbeda jauh
        t.hitung()
        assert t.emisi(s, 2050) < lama


def test_p01_demo_dan_aplikasi_memberi_angka_yang_sama(api):
    t = Coba()
    t.hitung()
    calc(api)
    assert all(t.d.session.result(s).result["tables"] == api.s.result(s).result["tables"] for s in api.s.scenarios())


def test_p02_demo_menolak_berkas_dan_tidak_menulis_apa_pun(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    t = Coba()
    for n in BLOCKED:
        r = json.loads(t.d.call(n, json.dumps(dict(path=str(tmp_path / "a.divo")))))
        assert r["status"] == 400 and "tidak membuka atau menyimpan" in r["data"]["error"], n
    assert json.loads(t.d.call("_forget", "{}"))["status"] == 404
    # Semua perintah yang menerima jalur berkas harus ada di daftar terlarang
    import inspect
    jalur = {n for n in ALLOWED if {"path", "folder"} & set(inspect.signature(getattr(Api, n)).parameters)}
    assert jalur <= BLOCKED, jalur - BLOCKED
    t.hitung()
    t("version", do="simpan", name="x")
    t("settings", tema="gelap")
    t.d.session.dirty_since = time.monotonic() - 99
    assert t.d.session.autosave() is False and t.d.session.recoverable() == []
    assert not list(tmp_path.rglob("*"))


def test_p01_p02_folder_demo(tmp_path):
    import demo
    out = demo.build(tmp_path / "demo")
    page, js, kerja = text(out / "index.html"), text(out / "demo.js"), text(out / "demo-kerja.js")
    assert 'type="file"' not in page and 'data-demo="1"' in page
    assert "Jangan masukkan data perusahaan" in js and "ilustrasi" in js
    # Satu-satunya alamat luar: Pyodide
    for p in out.iterdir():
        if p.suffix in (".js", ".css", ".html", ".md"):
            assert not [u for u in re.findall(r"https?://[^\s'\"`)<>]+", text(p)) if not re.match(r"http://(www\.w3\.org|localhost|127)|https://cdn\.jsdelivr\.net/pyodide/", u)], p.name
    # Isian pengunjung tidak ditaruh di penyimpanan browser yang bertahan
    semua = "".join(text(p) for p in out.glob("*.js"))
    assert "localStorage" not in semua and "indexedDB" not in semua and "sendBeacon" not in js + kerja
    kode = json.loads(text(out / "kode.json"))
    assert kode["divo/model.py"] == text(ROOT / "src/divo/model.py")          # kode yang sama dengan aplikasi


# ---- P-03, P-04: paket ----------------------------------------------------------------

def test_p04_nomor_versi_sama_di_semua_tempat():
    v = divo.__version__
    assert f'version = "{v}"' in text(ROOT / "pyproject.toml") and f"v{v[:3]}" in text(ROOT / "README.md")


@pytest.mark.skipif(sys.platform != "win32", reason="khusus Windows")
def test_p03_p04_bagian_paket(tmp_path):
    import paket
    paket.icon(tmp_path / "divo.ico")
    assert (tmp_path / "divo.ico").read_bytes()[:6] == b"\0\0\1\0\6\0"
    paket.licences(tmp_path / "lisensi")
    isi = " ".join(p.name for p in (tmp_path / "lisensi").iterdir())
    assert all(n in isi for n in ("Divo", "Python", "highspy", "numpy", "openpyxl", "et_xmlfile", "Daftar"))
    paket.source(tmp_path / "s.zip", "divo-x")
    with zipfile.ZipFile(tmp_path / "s.zip") as z:
        berkas = set(z.namelist())
        assert {"divo-x/src/divo/model.py", "divo-x/tests/test_v05_rilis.py", "divo-x/LICENSE", "divo-x/tools/windows/Pasang.cs", "divo-x/pyproject.toml"} <= berkas
        assert not [n for n in berkas if "__pycache__" in n or "/rilis/" in n]
        assert hashlib.sha256(z.read("divo-x/src/divo/model.py")).digest() == hashlib.sha256((ROOT / "src/divo/model.py").read_bytes()).digest()
    if paket.CSC.exists():
        with zipfile.ZipFile(tmp_path / "isi.zip", "w") as z:
            z.writestr("a.txt", "a")
        paket.compile_cs(tmp_path / "Divo.exe", ["Buka.cs", "Umum.cs"], divo.__version__, tmp_path / "divo.ico", tmp_path)
        paket.compile_cs(tmp_path / "Lepas Divo.exe", ["Lepas.cs", "Umum.cs"], divo.__version__, tmp_path / "divo.ico", tmp_path)
        paket.compile_cs(tmp_path / "Pasang.exe", ["Pasang.cs", "Umum.cs"], divo.__version__, tmp_path / "divo.ico", tmp_path, f"/resource:{tmp_path / 'isi.zip'},isi.zip")
        assert (tmp_path / "Pasang.exe").stat().st_size > 10_000


@pytest.fixture
def jalan():
    app = server.App(0)
    threading.Thread(target=app.serve_forever, daemon=True).start()
    yield app
    app.session.stopped.set()
    app.shutdown()
    app.server_close()


def test_p03_berkas_yang_diklik_ganda_dibuka_di_divo_yang_sudah_jalan(jalan, tmp_path):
    a = Api(jalan.session)
    a.example("semen")
    a.save(str(tmp_path / "semen.divo"))
    store.save(steel_book(), tmp_path / "baja.divo")
    server._hand_over(jalan.url, tmp_path / "baja.divo")
    assert jalan.session.state()["name"] == "Contoh baja kecil"
    a.scenario("tambah", "Belum disimpan", parent="Acuan")
    server._hand_over(jalan.url, tmp_path / "semen.divo")
    s = jalan.session.state()
    assert s["name"] == "Contoh baja kecil" and "belum disimpan" in s["notice"] and jalan.session.book.scenario("Belum disimpan")
    a.save(str(tmp_path / "baja.divo"), overwrite=True)
    (tmp_path / "rusak.divo").write_text("bukan proyek")
    server._hand_over(jalan.url, tmp_path / "rusak.divo")
    assert "rusak.divo" in jalan.session.state()["notice"]


# ---- Non-fungsional -------------------------------------------------------------------

def test_nf_satu_skenario_di_bawah_60_detik_dan_satu_sel_di_bawah_1_detik(api):
    t = time.perf_counter()
    divo.calculate(divo.cement_book(), "Harga karbon")
    assert time.perf_counter() - t < 60
    t = time.perf_counter()
    put(api, "objek:Aliran/Batu bara", BASE, COAL, "2050", "9")
    api.s.state()
    assert time.perf_counter() - t < 1


@pytest.mark.parametrize("contoh", list(EXAMPLES))
def test_nf_data_sama_biaya_sama(contoh):
    a, b = EXAMPLES[contoh][2](), EXAMPLES[contoh][2]()
    for s in a.scenarios:
        assert a.run(s.name).tables["biaya"] == b.run(s.name).tables["biaya"]


def test_nf_tidak_ada_sambungan_ke_luar(tmp_path):
    kode = """
import sys
def awas(e, a):
    if e in ('socket.connect', 'socket.getaddrinfo', 'socket.sendto'):
        host = a[0] if e == 'socket.getaddrinfo' else a[1][0]
        if host not in ('127.0.0.1', 'localhost'): sys.stderr.write(f'LUAR {e} {host}'); import os; os._exit(9)
sys.addaudithook(awas)
import json, threading
from urllib.request import Request, urlopen
from divo.app import server
app = server.App(0); threading.Thread(target=app.serve_forever, daemon=True).start()
def ask(n, **k): return json.loads(urlopen(Request(app.url.split('?')[0] + 'api/' + n, json.dumps(k).encode(), {'X-Divo': app.token}), timeout=60).read())
ask('example', name='baja'); ask('run'); app.session.wait(90)
ask('save', path='uji.divo'); ask('view', what='grafik', choice={}); ask('version', do='simpan', name='a')
print('beres', len(app.session.runs)); app.session.stopped.set(); app.shutdown()
"""
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", kode], env=os.environ | {"PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0 and "beres 5" in r.stdout, r.stderr


def test_contoh_baja_lengkap_sumbernya_dan_bertanda_ilustrasi():
    b = steel_book()
    assert not b.without_source() and "ILUSTRASI" in b.note
    assert not [p for p in b.check_all() if getattr(p, "level", "") == "salah"]
    for s in b.scenarios:
        assert not b.run(s.name).violations
    e = {s.name: next(r for r in b.run(s.name).tables["emisi_total"] if r["tahun"] == 2050)["scope1"] for s in b.scenarios}
    assert e["Baja rendah karbon"] < e["Harga karbon saja"] < e["Acuan"]


@pytest.mark.parametrize("skenario", ["Rencana analis", "Baja rendah karbon", "Harga karbon saja", "Acuan"])
def test_baja_neraca_karbon_dan_besi_dihitung_tangan(skenario):
    """Tahun 2050: besi, kokas, dan emisi dihitung ulang dari aktivitas setiap teknologi."""
    b = steel_book()
    r = b.run(skenario).tables
    akt = {}
    for x in r["aktivitas"]:
        if x["tahun"] == 2050:
            akt[x["teknologi"]] = akt.get(x["teknologi"], 0) + x["aktivitas"]
    pakai = lambda n: sum(x["jumlah"] for x in r["aliran_teknologi"] if x["tahun"] == 2050 and x["aliran"] == n and x["arah"] == "pakai")
    # besi cair yang dipakai konverter = 0,94 t per t baja; baja semua jalur = permintaan 1.800 kt
    assert pakai("Besi cair") == pytest.approx(0.94 * akt["Konverter oksigen"])
    assert akt["Konverter oksigen"] + akt["Busur listrik skrap"] + akt["Busur listrik besi spons"] == pytest.approx(1800)
    kokas = 18.0 * akt["Tanur tinggi"] + 18.6 * akt["Tanur tinggi dengan CCS"]
    assert pakai("Batu bara kokas") == pytest.approx(kokas)
    # Scope 1: kokas 94,6 dan gas 56,1 kg CO2/GJ (IPCC), batu kapur 0,11 t/t besi cair, busur listrik 0,08 t/t; CCS menangkap 65%
    ccs = akt["Tanur tinggi dengan CCS"] * (18.6 * 0.0946 + 0.11)
    satu = akt["Tanur tinggi"] * (18 * 0.0946 + 0.11) + 0.35 * ccs + pakai("Gas alam") * 0.0561 + 0.08 * (akt["Busur listrik skrap"] + akt["Busur listrik besi spons"])
    assert skenario != "Harga karbon saja" or ccs > 0
    assert next(x for x in r["emisi_total"] if x["tahun"] == 2050)["scope1"] == pytest.approx(satu)
