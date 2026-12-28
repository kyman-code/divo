"""v1.1 tahap 1: dua bahasa (T11), merek (T1), dan halaman awal."""
import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

import divo
from divo import examples, store
from divo.app import report
from divo.app.demo import Demo
from divo.app.server import Api
from divo.app.session import SETTINGS, Session
from divo.bahasa import PREFIX, RESULT, T, canon, english, formula, revive, rowname, say, walk
from divo.book import BASE
from divo.review import write_review
from divo.sheet import changes, read_csv, read_workbook, write_csv, write_workbook

ROOT = Path(__file__).parents[1]
WEB = ROOT / "src" / "divo" / "app" / "web"
sys.path.insert(0, str(ROOT / "tools"))
import bahasa as alat  # noqa: E402
import contoh_beranda  # noqa: E402
import demo as alat_demo  # noqa: E402

HOLES = re.compile(r"\{\d+\}")


def text(p):
    return Path(p).read_text("utf-8")


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "proyek"))
    monkeypatch.setenv("DIVO_BAHASA", "en")
    a = Api(Session())
    yield a
    a.s.stopped.set()


@pytest.fixture(scope="module")
def runs():
    """Semua skenario kedua contoh, dihitung dalam kedua bahasa."""
    out = {}
    for key in examples.EXAMPLES:
        for lang in ("id", "en"):
            b = examples.example(key, lang)
            out[key, lang] = b, [store.calculate(b, s.name) for s in b.scenarios]
    return out


# ---- T11-8: kamus lengkap ------------------------------------------------------------

def test_t118_setiap_teks_punya_padanan():
    ada = json.loads(text(WEB / "bahasa-en.json"))
    perlu = alat.keys()
    assert len(perlu) > 1500
    assert [k for k in perlu if english(k) is None] == []
    for k, v in ada.items():
        assert v.strip() and set(HOLES.findall(k)) == set(HOLES.findall(v)), k
        assert (k[0] == " ", k[-1] == " ", k.count("\n")) == (v[0] == " ", v[-1] == " ", v.count("\n")), k
    assert not alat.leftovers(ada.values())


def test_kata_indonesia_yang_tersisa_ketahuan():
    assert alat.leftovers(["Total cost", "Biaya sistem"]) == [("Biaya sistem", ["biaya", "sistem"])]


# ---- T11-3: hasil sama di kedua bahasa -------------------------------------------------

@pytest.mark.parametrize("key", list(examples.EXAMPLES))
def test_t113_hasil_contoh_sama_di_kedua_bahasa(runs, key):
    (a, ra), (b, rb) = runs[key, "id"], runs[key, "en"]
    assert len(a.scenarios) == len(b.scenarios) and not alat.leftovers([b.name, b.region, b.boundary, b.note, *(x.name for x in (*b.flows, *b.techs, *b.limits, *b.scenarios, *b.fuels))])
    nama = {i.name: j.name for part in ("flows", "techs", "limits", "scenarios", "suppliers") for i, j in zip(getattr(a, part), getattr(b, part))} | {i.process: j.process for i, j in zip(a.techs, b.techs)}

    def jumlah(rows, ganti):
        """Dijumlahkan menurut nama dan tahun. Pembagian antar-angkatan alat yang biayanya sama memang bebas dipilih solver, jadi tidak dibandingkan."""
        out = {}
        for r in rows:
            k = tuple(ganti.get(v, v) for c, v in r.items() if (isinstance(v, str) and c != "satuan") or c == "tahun")
            for c, v in r.items():
                if isinstance(v, float):
                    out[*k, c] = out.get((*k, c), 0.0) + v
        return {k: v for k, v in out.items() if abs(v) > 1e-6}
    for (x, _), (y, _) in zip(ra, rb):
        assert x.feasible == y.feasible and x.tables.keys() == y.tables.keys()
        for name, rows in x.tables.items():
            assert jumlah(rows, nama) == pytest.approx(jumlah(y.tables[name], {}), rel=1e-6, abs=1e-5), name


def test_tanda_ilustrasi_ada_di_kedua_bahasa(api):
    for key in examples.EXAMPLES:
        api.example(key)
        assert api.told(api.s.state())["label"] == "Illustrative numbers"


# ---- T11-1, T11-2, T11-7: mengganti bahasa ----------------------------------------------

def test_t111_mengganti_bahasa_tidak_menyentuh_proyek(api):
    api.example("semen")
    api.scenario("tambah", name="Coba", parent="Reference")
    was = store.whole(api.s.book), api.s.dirty(), api.s.state()["undo"]
    api.settings(bahasa="id")
    st = api.told(api.s.state())
    assert st["open"] and st["settings"]["bahasa"] == "id" and st["settings"]["desimal"] == ","
    assert (store.whole(api.s.book), api.s.dirty()) == was[:2] and str(api.s.state()["undo"]) == str(was[2])
    api.settings(bahasa="en")
    assert api.told(api.s.state())["settings"]["desimal"] == "."
    api.settings(desimal=",")
    assert api.told(api.s.state())["settings"]["desimal"] == ","
    assert Session().settings.lang == "en"                                   # diingat untuk pembukaan berikutnya


def test_t111_pesan_galat_mengikuti_bahasa(api):
    api.example("semen")
    for lang, kata in (("en", "is not a year"), ("id", "bukan tahun")):
        api.settings(bahasa=lang)
        with pytest.raises(Exception) as e:
            api.branch("set", "proyek", prop="base_year", value="abc")
        assert kata in api.told(dict(error=str(e.value)))["error"]


# ---- T11-4: rumus ------------------------------------------------------------------------

def test_t114_rumus_diterima_dan_tampil_dalam_kedua_bahasa(api):
    api.example("semen")
    api.variable("tambah", "Intensity", new="Intensity", formula="[Scope 1 emissions] / [Production of Cement] * (year - 2000)", unit="t/t")
    v = api.s.book.variables[0]
    assert v.formula == "[Emisi Scope 1] / [Produksi Cement] * (tahun - 2000)"
    assert formula(v.formula, "en", {"Intensity"}) == "[Scope 1 emissions] / [Production of Cement] * (year - 2000)"
    names = [n for n, _ in api.names()["names"]]
    assert "Scope 1 emissions" in names and "Production of Cement" in names and not alat.leftovers(names)
    assert set(RESULT.values()) & set(names) and all(any(n.startswith(p) for n in names) for a, p in PREFIX.items() if a != "Pembelian dari")
    assert not any(n.startswith("Purchase from") for n in names)         # sejak tahap 4: pembelian per pemasok baru muncul setelah modul Pasokan dipakai (P-5)


# ---- T11-5: Excel dan CSV --------------------------------------------------------------------

def _texts(path):
    wb = load_workbook(path)
    for ws in wb:
        yield ws.title
        gambar = ws.title in ("Gambar", "Drawings")            # tahap 6: dua kolom terakhirnya kode dan JSON, bukan kata untuk dibaca
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            yield from (x for x in (row[:1] if gambar and i else row) if isinstance(x, str) and not x.startswith(("=", "{", "[{")))
        for dv in ws.data_validations.dataValidation:
            yield from (x for x in (dv.prompt, dv.error, dv.promptTitle, dv.errorTitle) if x)


@pytest.mark.parametrize("key", list(examples.EXAMPLES))
def test_t115_excel_dan_csv_dua_bahasa_terbaca_sama(tmp_path, key):
    for isi in ("id", "en"):
        b = examples.example(key, isi)
        for lang in ("id", "en"):
            f = tmp_path / f"{isi}-{lang}.xlsx"
            write_workbook(b, f, lang=lang)
            got = read_workbook(f)
            assert not got.rejected and changes(b, got.book) == [], (isi, lang)
            c = f.with_suffix(".csv")
            write_csv(b, c, lang=lang)
            got = read_csv(c, store.clone(b))
            assert not got.rejected and changes(b, got.book) == [], (isi, lang)
    assert alat.leftovers(_texts(tmp_path / "en-en.xlsx")) == []
    assert alat.leftovers(re.split(r"[\n,]", text(tmp_path / "en-en.csv"))) == []


def test_t115_template_kosong_berbahasa_inggris(api, tmp_path):
    api.new(name="Plant")
    api.export(str(tmp_path / "kosong.xlsx"))
    assert alat.leftovers(_texts(tmp_path / "kosong.xlsx")) == []


def test_ringkasan_excel_berbahasa_inggris(runs, tmp_path):
    for key in examples.EXAMPLES:
        b, r = runs[key, "en"]
        write_review(b, r, tmp_path / "r.xlsx", b.check_all(), "en")
        assert alat.leftovers(_texts(tmp_path / "r.xlsx")) == []


# ---- T11-6: laporan dan ekspor ------------------------------------------------------------------

def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("t", "what", "kind", "key", "choice", "aksi", "id", "by", "type", "jenis"):
                yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)


def _run(api):
    api.run()
    api.s.wait(120)


def test_t116_laporan_dan_ekstrak_punya_bahasa_sendiri(api, tmp_path):
    api.example("semen")
    _run(api)
    blocks = api.s.compose("Report", "")
    tampil = [b for b in walk(blocks, "en", ".") if b["t"] != "gambar"]
    kode = {"text", "num", "ya", "tidak"}
    assert alat.leftovers(s for s in _strings(tampil) if s not in kode) == []
    f = tmp_path / "a.docx"
    report.docx(f, [b for b in walk(blocks, "id", ",") if b["t"] != "gambar" and "gambar" not in b], {}, ",", "", "id")
    import zipfile
    isi = zipfile.ZipFile(f).read("word/document.xml").decode()
    report.docx(tmp_path / "b.docx", [], {}, ".", "", "en")
    kaki = zipfile.ZipFile(tmp_path / "b.docx").read("word/footer1.xml").decode()
    assert "> of <" in kaki and "dari" not in kaki
    assert "Ringkasan" in isi and "Reference" in isi                           # nama milik pengguna tidak ikut diterjemahkan
    cat = api.catalog()
    keys = [k for g in cat["groups"] for k, _ in g["items"]]
    for lang, kata in (("en", "Scenario"), ("id", "Skenario")):
        c = tmp_path / f"{lang}.csv"
        api.save_extract(str(c), keys=keys, scenarios=api.s.scenarios(), lang=lang)
        assert kata in text(c)
    assert alat.leftovers(re.split(r"[\n;,]", text(tmp_path / "en.csv"))) == []


# ---- Pesan lama dan nama batasan -------------------------------------------------------------------

def test_pesan_tersimpan_v10_tampil_dalam_bahasa_inggris():
    lama = "Batas 'Kuota' berubah antartahun. Optimasi per tahun tidak melihat tahun berikutnya, sehingga investasi untuk batas yang lebih ketat bisa datang terlambat."
    assert say(revive(lama), "en").startswith("Limit 'Kuota' changes between years.") and str(revive(lama)) == lama
    assert say(revive("Semen buatan saya"), "en") == "Semen buatan saya"
    assert say(rowname("Permintaan Bata"), "en") == "Demand for Bata"
    assert say(rowname("Kuota (laju)"), "en") == "Kuota (rate)"
    assert say(rowname("Permintaan Bata", {"Permintaan Bata"}), "en") == "Permintaan Bata"
    assert canon("remainder", [T("sisanya")]) == "sisanya" == canon("Sisanya", [T("sisanya")])


def test_pilihan_teknologi_kedua_contoh_tanpa_sisa_indonesia(api):
    for key in examples.EXAMPLES:
        api.example(key)
        _run(api)
        for what in ("teknologi", "abatement", "manfaat", "neraca", "sankey", "kalibrasi"):
            for s in api.s.scenarios():
                x = api.told(api.view(what, dict(scenario=s, year=2045)))
                tables = [t for t in (x.get("result") or {}).get("tables", [])]
                assert alat.leftovers([*(str(c) for t in tables for r in t["rows"] for c in r if isinstance(c, str)), *(str(c[0]) for t in tables for c in t["cols"]), *x.get("notes", [])]) == [], (what, s)
        assert alat.leftovers(p["text"] for p in api.told(api.problems())["problems"]) == []


# ---- Panduan dan tutorial ---------------------------------------------------------------------------

def _heads(f):
    return re.findall(r"^(##|###) (.+)$", text(WEB / f), re.M)


def test_panduan_inggris_sejajar_dengan_panduan_indonesia():
    slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    for a, b in (("panduan.md", "panduan-en.md"), ("tutorial.md", "tutorial-en.md")):
        x, y = _heads(a), _heads(b)
        assert [m for m, _ in x] == [m for m, _ in y]
        assert alat.leftovers([re.sub(r"`[^`]*`|```.*?```", "", text(WEB / b), flags=re.S)]) == []
    layar = re.findall(r"'([^']+)'", re.search(r"const VIEWS = \{(.+?)\}", text(WEB / "app.js"))[1]) + ["Halaman awal"]
    analisis = re.findall(r"'([^']+)'", re.search(r"const WHAT = \{(.+?)\}", text(WEB / "analisis.js"))[1])
    id_, en = [n for _, n in _heads("panduan.md")], [n for _, n in _heads("panduan-en.md")]
    for n in (*layar, *analisis):
        assert english(n) == en[id_.index(n)], n
    ada = {slug(n) for n in en}
    for f in ("panduan-en.md", "tutorial-en.md"):
        assert set(re.findall(r"\]\((?:panduan-en\.md)?#([^)]+)\)", text(WEB / f))) <= ada


def test_kata_tebal_di_panduan_memang_ada_di_layar():
    """Setiap nama tombol yang dicetak tebal harus persis seperti di layar."""
    nama = set(json.loads(text(WEB / "contoh-en.json")).values()) | {"ID", "EN", "⋯", "Carbon price", "Brick", "New project"}
    layar = {HOLES.sub("", v).strip(" :.…").casefold() for v in json.loads(text(WEB / "bahasa-en.json")).values()}
    for f in ("panduan-en.md", "tutorial-en.md"):
        for w in re.findall(r"\*\*([^*]+)\*\*", text(WEB / f)):
            if w.endswith(".") or w in nama or w.isdigit():
                continue
            assert w.casefold().strip(" :.…") in layar or w.startswith("Share: "), (f, w)


def test_tutorial_inggris_menjanjikan_angka_yang_benar(monkeypatch):
    monkeypatch.setenv("DIVO_BAHASA", "en")
    d, isi = Demo("semen"), text(WEB / "tutorial-en.md")

    def perintah(n, **a):
        r = json.loads(d.call(n, json.dumps(a)))
        assert r["status"] == 200, r
        return r["data"]

    def hitung():
        async def kerja():
            perintah("run")
            while perintah("ping")["job"]["aktif"]:
                await asyncio.sleep(0.01)
        asyncio.run(kerja())

    def emisi(s, y):
        return next(r for r in d.session.result(s).result["tables"]["emisi_total"] if r["tahun"] == y)["scope1"]

    def isi_(cabang, sel, kolom, nilai, skenario):
        t = perintah("table", branch=cabang, scenario=skenario)["table"]
        r = next(r for r in t["rows"] if r["name"].casefold() == sel)
        perintah("edit", branch=cabang, scenario=skenario, changes=[dict(id=r["id"], col=kolom, v=nilai)])

    def janji(x):
        assert f"{x:.10g}" in isi
        return pytest.approx(x, abs=0.05 if x > 60 else 0.005)
    hitung()
    assert emisi("Reference", 2050) == janji(925.5) and emisi("Analyst's plan", 2050) == janji(409.8)
    isi_("objek:Asumsi/Indonesian carbon price", "value", "2050", "60", BASE)
    hitung()
    assert emisi("Carbon price only", 2050) == janji(883.7)
    perintah("undo")
    perintah("scenario", do="tambah", name="Expensive coal", parent="Reference")
    isi_("objek:Aliran/Coal", "price", "2050", "12", "Expensive coal")
    hitung()
    assert emisi("Expensive coal", 2050) == janji(883.7)


# ---- T1: merek, dan halaman awal -----------------------------------------------------------------------

def test_t1_merek():
    tema = text(WEB / "tema.css").upper()
    assert "#374151" in tema and "#A3E635" in tema and "#4D7C0F" in tema
    for f in ("logo.svg", "logo-terang.svg"):          # ikonnya divo.png, gambar dari pemilik produk sejak tahap 5
        assert set(re.findall(r"#[0-9A-F]{6}", text(WEB / f).upper())) <= {"#374151", "#A3E635", "#FFFFFF"}, f
    for f in ("app.css", "laporan.css"):
        assert not re.findall(r"#[0-9a-fA-F]{3,8}\b(?![^{]*\{)", re.sub(r"url\([^)]*\)", "", text(WEB / f))), f          # semua warna ditulis di tema.css (T1-6)
    assert divo.TAGLINE == "Industrial Decarbonization Modeling Platform" and english(divo.TAGLINE) is None                      # slogan tidak diterjemahkan


def test_halaman_awal_memakai_hasil_hitung_divo():
    assert json.loads(text(WEB / "contoh.json")) == json.loads(json.dumps(contoh_beranda.build(), ensure_ascii=False))
    assert SETTINGS["bilah"] == "pita" and all(f"'{b}'" in text(WEB / "app.js") for b in ("pita", "samping", "klasik"))


# ---- Demo web dan perintah terminal ----------------------------------------------------------------------

def test_demo_web_jalan_hanya_dari_berkas_yang_dipaketkan(tmp_path):
    """Kode demo dijalankan dari isi kode.json saja, seperti di browser pengunjung. Berkas yang lupa dipaketkan ketahuan di sini."""
    out = alat_demo.build(tmp_path / "demo")
    for n, isi in json.loads(text(out / "kode.json")).items():
        f = tmp_path / "app" / n
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(isi, "utf-8")
    coba = ("import os, json; os.environ['DIVO_BAHASA'] = 'en'; from divo.app.demo import Demo; import divo; d = Demo('baja'); "
            "d.session.settings.set(bahasa='en'); print(divo.__file__); print(d.call('table', json.dumps(dict(branch='proyek', scenario='Data dasar')))[:200])")
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", coba], cwd=tmp_path / "app", env=dict(__import__("os").environ, PYTHONPATH=str(tmp_path / "app")), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and str(tmp_path) in r.stdout and '"status": 200' in r.stdout, r.stderr[-900:]


def test_perintah_terminal_berbahasa_inggris(tmp_path, monkeypatch, capsys):
    from divo.__main__ import main
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("divo.__main__.LANG", "id")
    assert main(["--bahasa", "en", "baru", "a.xlsx", "--contoh"]) == 0
    assert main(["--bahasa", "en", "hitung", "a.xlsx"]) == 0
    assert (tmp_path / "a - results.xlsx").exists() and (tmp_path / "a.divo").exists()
    assert alat.leftovers(capsys.readouterr().out.splitlines()) == []
