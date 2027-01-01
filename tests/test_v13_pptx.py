"""v1.3 tahap 5: ekspor PowerPoint (D5-1) dan catatan tahun pada grafik (D5-2).

Syarat lolos di PRD: angka di PowerPoint sama dengan di layar, dan filenya terbuka di PowerPoint. Yang kedua diperiksa
dengan PowerPoint sungguhan di luar uji ini; di sini yang diperiksa susunan berkas dan setiap angkanya.
"""
import io
import posixpath
import re
import zipfile
from xml.etree import ElementTree as ET

import openpyxl
import pytest

from divo import store
from divo.app import pptx, report, views
from divo.app.objects import EditError
from divo.examples import EXAMPLES
from test_v03_layar import calc, folders  # noqa: F401
from test_v12_sensitivitas import app

N = dict(a="http://schemas.openxmlformats.org/drawingml/2006/main", p="http://schemas.openxmlformats.org/presentationml/2006/main",
         c="http://schemas.openxmlformats.org/drawingml/2006/chart", r="http://schemas.openxmlformats.org/officeDocument/2006/relationships")
ALL = ["ringkasan", "emisi", "energi", "teknologi", "biaya", "manfaat", "penyebab", "abatement", "aliran", "data", "catatan"]


def rels(z, part) -> dict:
    name = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    if name not in z.namelist():
        return {}
    return {x.get("Id"): posixpath.normpath(posixpath.join(posixpath.dirname(part), x.get("Target"))) for x in ET.fromstring(z.read(name))}


def text(node) -> list:
    """Satu teks per paragraf."""
    return [t for p in node.iter(f"{{{N['a']}}}p") if (t := "".join(x.text or "" for x in p.iter(f"{{{N['a']}}}t")))]


def chart(z, part) -> dict:
    root = ET.fromstring(z.read(part))
    plot = root.find("c:chart/c:plotArea", N)
    series = []
    for s in plot.iter(f"{{{N['c']}}}ser"):
        cached = lambda where: [p.findtext("c:v", namespaces=N) for p in s.find(where, N).iter(f"{{{N['c']}}}pt")]
        series.append(dict(name=cached("c:tx")[0], cats=cached("c:cat"), vals=[float(v) for v in cached("c:val")]))
    got = rels(z, part)
    sheet = next(x for x in got.values() if x.endswith(".xlsx"))
    shapes = [t for x in got.values() if "drawing" in x for t in text(ET.fromstring(z.read(x)))]
    w = openpyxl.load_workbook(io.BytesIO(z.read(sheet))).active
    return dict(kinds=[e.tag.split("}")[1] for e in plot if e.tag.endswith("Chart")], series=series, shapes=shapes,
                sheet=[[c.value for c in row] for row in w.iter_rows()])


def read(path) -> list:
    """Setiap salindia: {title, text, charts, tables}."""
    out = []
    with zipfile.ZipFile(path) as z:
        types = ET.fromstring(z.read("[Content_Types].xml"))
        known = {x.get("PartName", "").lstrip("/") for x in types} | {x.get("Extension") for x in types}
        for name in z.namelist():
            assert name in known or name.rsplit(".", 1)[-1] in known, name                # setiap bagian punya jenisnya
            if name.endswith((".xml", ".rels")):
                ET.fromstring(z.read(name))                                              # setiap XML utuh
            if "_rels" not in name:
                for target in rels(z, name).values():
                    assert target in z.namelist(), (name, target)                         # setiap rujukan ada tujuannya
        show = "ppt/presentation.xml"
        order = rels(z, show)
        for s in ET.fromstring(z.read(show)).iter(f"{{{N['p']}}}sldId"):
            part = order[s.get(f"{{{N['r']}}}id")]
            root, links = ET.fromstring(z.read(part)), rels(z, part)
            title = next((" ".join(text(sp)) for sp in root.iter(f"{{{N['p']}}}sp") if sp.find(".//p:ph[@type='title']", N) is not None), "")
            charts = [chart(z, links[c.get(f"{{{N['r']}}}id")]) for c in root.iter(f"{{{N['c']}}}chart")]
            tables = [[[" ".join(text(cell)) for cell in row.findall("a:tc", N)] for row in t.findall("a:tr", N)] for t in root.iter(f"{{{N['a']}}}tbl")]
            out.append(dict(title=title, text=text(root), charts=charts, tables=tables))
    return out


@pytest.fixture(scope="module")
def semen():
    a = app()
    calc(a)
    yield a
    a.s.stopped.set()


def view(a, what, **c):
    return views.build(a.s._latest(), a.s.book, what, a.s._order(), **c)


def export(a, tmp_path, name="s.pptx", **how):
    return read(a.pptx(str(tmp_path / name), **how)["path"])


def test_judul_bagian_dan_pilihan_skenario(semen, tmp_path):
    deck = export(semen, tmp_path, title="Rencana dekarbonisasi", author="Tim", scenarios=["Acuan", "Harga karbon"], sections=["ringkasan", "emisi"])
    assert deck[0]["title"] == "Rencana dekarbonisasi" and any("Tim" in t for t in deck[0]["text"]) and any("ilustrasi" in t.lower() for t in deck[0]["text"])
    titles = [s["title"] for s in deck[1:]]
    assert titles[0].startswith("Hasil setiap skenario") and any(s["charts"] for s in deck) and not any("abatement" in t.lower() for t in titles)


def test_angka_grafik_sama_dengan_di_layar(semen, tmp_path):
    deck = export(semen, tmp_path, scenarios=["Harga karbon"], sections=["emisi"])
    got = next(c for s in deck for c in s["charts"])
    v = view(semen, "grafik", scenario="Harga karbon", measure="emisi_rinci", by="komponen")
    assert got["kinds"] == ["lineChart"]
    assert got["series"][0]["cats"] == [str(y) for y in v["data"]["years"]]
    assert [x["vals"] for x in got["series"]] == [s["y"] for s in v["data"]["series"]]
    # lembar data yang dibuka PowerPoint saat grafik diedit berisi angka yang sama
    column = [list(r) for r in zip(*got["sheet"])][1]
    assert column[1:] == pytest.approx(got["series"][0]["vals"], rel=1e-14) and column[0] == got["series"][0]["name"]      # xlsx menyimpan 16 angka penting


def test_tabel_memakai_angka_seperti_di_layar(semen, tmp_path):
    deck = export(semen, tmp_path, scenarios=["Harga karbon"], sections=["abatement"])
    rows = [r for s in deck for t in s["tables"] for r in t]
    v = view(semen, "abatement", scenario="Harga karbon", year=2030, cara="urut")
    first = v["tables"][0]["rows"][0]
    want = [report.number(x, ",") for x in (first[4], first[5])]
    assert any(first[1] in r and want[0] in r and want[1] in r for r in rows)


def test_kurva_abatement_menjadi_grafik_area_selebar_potensinya(semen, tmp_path):
    deck = export(semen, tmp_path, scenarios=["Harga karbon"], sections=["abatement"])
    got = next(c for s in deck for c in s["charts"])
    v = view(semen, "abatement", scenario="Harga karbon", year=2030, cara="urut")
    used = [s for s in v["data"]["langkah"] if s["dipakai"]]
    assert got["kinds"] == ["areaChart"] and len(got["series"]) == len(used) >= 2
    x = [float(c) for c in got["series"][0]["cats"]]
    unit = sum(s["potensi"] for s in used) / x[-1]
    for i, (s, line) in enumerate(zip(used, got["series"])):
        assert (x[2 * i + 1] - x[2 * i]) * unit == pytest.approx(s["potensi"], abs=1.5 * unit)
        assert line["vals"][2 * i] == line["vals"][2 * i + 1] == s["biaya"] and sum(1 for y in line["vals"] if y) == 2
        assert line["name"] == f"{i + 1}. {s['langkah']}" and str(i + 1) in got["shapes"]


def test_bahasa_inggris(semen, tmp_path):
    deck = export(semen, tmp_path, scenarios=["Harga karbon"], sections=["abatement", "penyebab"], lang="en")
    joined = " ".join(t for s in deck for t in s["text"])
    assert "abatement" in joined.lower() and "Penyebab" not in joined and "Langkah" not in joined


def test_satu_tampilan_bisa_diekspor_sendiri(semen, tmp_path):
    v = view(semen, "grafik", scenario="Acuan", measure="energi", by="aliran")
    got = semen.pptx_view(str(tmp_path / "v.pptx"), "grafik", dict(v["choice"], kind="batang"), title="Energi pabrik")
    deck = read(got["path"])
    assert deck[0]["title"] == "Energi pabrik" and deck[0]["charts"][0]["kinds"] == ["barChart"] and deck[1]["tables"]


def test_berkas_yang_sudah_ada_tidak_ditimpa_tanpa_izin(semen, tmp_path):
    semen.pptx(str(tmp_path / "a.pptx"), sections=["ringkasan"])
    with pytest.raises(FileExistsError):
        semen.pptx(str(tmp_path / "a.pptx"), sections=["ringkasan"])


@pytest.mark.parametrize("key", list(EXAMPLES))
def test_semua_contoh_bisa_diekspor(key, tmp_path):
    a = app(key)
    calc(a)
    deck = export(a, tmp_path, sections=ALL, scenarios=[s.name for s in a.s.book.scenarios][:3])
    assert len(deck) > 8 and sum(len(s["charts"]) for s in deck) >= 5
    a.s.stopped.set()


def test_angka_bulat_tidak_berakhiran_titik_dan_nilai_tangga_ada_di_namanya(semen, tmp_path):
    path = semen.pptx(str(tmp_path / "s.pptx"), scenarios=["Acuan", "Harga karbon"], sections=["emisi", "penyebab"])["path"]
    with zipfile.ZipFile(path) as z:
        codes = {x for n in z.namelist() if n.startswith("ppt/charts/chart") and n.endswith(".xml") for x in re.findall(r'formatCode="([^"]*)"', z.read(n).decode())}
    assert codes and not any(".#" in c for c in codes), codes                    # "#,##0.###" ditulis PowerPoint sebagai "600."
    steps = next(c for s in read(path) for c in s["charts"] if c["kinds"] == ["barChart"])
    v = view(semen, "penyebab", scenario="Harga karbon", mode="acuan", reference="Acuan", year=2050, chart="sebab")
    for bar, name in zip(v["data"]["batang"], steps["series"][0]["cats"]):
        assert name.startswith(str(bar["n"])) and name.endswith(("+" if bar["jenis"] == "sebab" and bar["v"] > 0 else "") + report.number(bar["v"], ","))


def test_kolom_tabel_cukup_untuk_kata_terpanjangnya():
    t = views.table("x", [("Aliran", "text"), "Dipakai Penggilingan", "Perubahan", "Jumlah", *[f"Kolom nomor {i}" for i in range(7)]], [])
    size, widths, top, heights = pptx._sizes(t, [["Batu bara", "0", "125,31", "5", *["1.234.567,8"] * 7]], pptx.FULL)
    for (name, _), width in zip(t["cols"], widths):
        assert width >= max(len(w) for w in name.split()) * size * 0.6 / 72 * pptx.EMU, name
    assert sum(widths) <= pptx.FULL and top >= 2 * size * 1.2 / 72 * pptx.EMU


# ---- Catatan tahun (D5-2) ---------------------------------------------------

def test_catatan_tahun_tersimpan_tampil_dan_ikut_diekspor(tmp_path):
    a = app()
    calc(a)
    plain = store.fingerprint(a.s.book, "Harga karbon")
    assert a.year_notes() == dict(catatan=[]) and store.format_needed(a.s.book) == store.FORMAT
    a.year_notes([[2035, "  Target NDC "], [2030, "Harga karbon mulai"]])
    want = [dict(tahun=2030, teks="Harga karbon mulai"), dict(tahun=2035, teks="Target NDC")]
    assert a.year_notes() == dict(catatan=want) and store.format_needed(a.s.book) == store.FORMAT_PERIOD == 7
    assert store.fingerprint(a.s.book, "Harga karbon") == plain                       # hasil tidak jadi usang

    path = tmp_path / "p.divo"
    store.save(a.s.book, path)
    assert store.format_of(path) == 7 and store.load(path).year_notes == want

    v = view(a, "grafik", scenario="Harga karbon", measure="emisi")
    assert v["data"]["catatan"] == [[2030, "Harga karbon mulai"], [2035, "Target NDC"]]
    assert "Catatan tahun: 2030 Harga karbon mulai; 2035 Target NDC." in v["notes"]
    assert view(a, "penyebab", scenario="Harga karbon")["data"]["catatan"] == v["data"]["catatan"]
    deck = export(a, tmp_path, scenarios=["Harga karbon"], sections=["emisi"])
    shapes = next(c for s in deck for c in s["charts"])["shapes"]
    assert "2030 Harga karbon mulai" in shapes and "2035 Target NDC" in shapes

    a.undo()
    assert a.year_notes() == dict(catatan=[]) and "catatan" not in view(a, "grafik", scenario="Acuan", measure="emisi")["data"]
    a.s.stopped.set()


@pytest.mark.parametrize("bad", [[[1990, "x"]], [[2090, "x"]], [[2030, "  "]], [["2030", "x"]], [[2030, "x" * 81]], [[2030, "x"]] * 13, [[2030]]])
def test_catatan_tahun_yang_tidak_masuk_akal_ditolak(semen, bad):
    with pytest.raises(EditError):
        semen.year_notes(bad)
    assert semen.year_notes() == dict(catatan=[])


def test_sifat_yang_dikirim_ke_cabang_tanpa_sifat_itu_ditolak_dengan_pesan(semen):
    """Ditemukan klik acak: panel lama mengirim sifat daftar teknologi ke cabang Mata uang."""
    with pytest.raises(EditError):
        semen.branch("set", key="uang", prop="techs", value=["Kiln lama"])


@pytest.mark.parametrize("do, more", [("copy", {}), ("delete", {}), ("rename", dict(name="Baru")), ("move", dict(target="objek:Teknologi/Kiln lama")), ("switch", dict(to="pasokan")), ("set", dict(prop="name", value="Baru"))])
def test_cabang_yang_sudah_tidak_ada_dijawab_dengan_pesan(semen, do, more):
    """Ditemukan klik acak: menyalin teknologi yang namanya baru saja diganti lewat Cari dan ganti."""
    before = store.to_dict(semen.s.book)
    with pytest.raises(EditError, match="sudah tidak ada"):
        semen.branch(do, key="objek:Teknologi/Pompa yang sudah diganti", **more)
    assert store.to_dict(semen.s.book) == before
