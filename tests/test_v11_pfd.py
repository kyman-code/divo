"""v1.1 tahap 6: diagram yang bisa digeser, daftar alat, dan gambar pabrik beserta neracanya."""
import copy
import io
import json
import random
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import pytest

import manual_pfd
from divo import alat, pfd, sheet, store
from divo import analysis as an
from divo.app import gambar, objects
from divo.app.demo import Demo
from divo.examples import example

ROOT = Path(__file__).parents[1]


@lru_cache
def hitungan(nama, skenario):
    b = example(nama)
    r, run = store.calculate(b, skenario)
    return b, r, an.model(run)


def kalor_tangan(b):
    """Nilai kalor GJ/t dari daftar bahan bakar, dicari lewat nama bahan bakarnya."""
    daftar = {f.name: f.heat for f in b.fuels}
    return {f.name: daftar[f.fuel] for f in b.flows if f.fuel and daftar[f.fuel]}


# ---- Hitungan tangan ---------------------------------------------------------

def test_t28_neraca_dihitung_dengan_tangan():
    """Boiler: masuk 10 t/jam air dan 1 t/jam gas (48 GJ), keluar 10,9 t/jam uap dan 40 GJ. Kehilangan energi wajar 15%.

    Massa: 11 - 10,9 = 0,1, yaitu 0,909% dari 11, masih dalam batas 2%.
    Energi: 48 - 7,2 - 40 = 0,8 GJ, yaitu 1,667% dari 48. Tanpa kehilangan wajar: 8 GJ, 16,67%, di luar batas.
    """
    b = example("kosong") if "kosong" in __import__("divo.examples", fromlist=["x"]).EXAMPLES else example("semen")
    ketik = lambda v, u: dict(cara="ketik", nilai=v, satuan=u)
    s = pfd.lembar_baru("x", "Coba") | dict(alat=[dict(id=i, alat=i, nama=i, x=0, y=0, taut=None, rugi_energi=15.0) for i in ("air", "gas", "boiler", "uap")],
                                            garis=[dict(id="1", a="air", b="boiler", nama="", massa=ketik(10, "t/jam"), energi={}), dict(id="2", a="gas", b="boiler", nama="", massa=ketik(1000, "kg/jam"), energi=ketik(48 / 3.6, "MW")),
                                                   dict(id="3", a="boiler", b="uap", nama="", massa=ketik(87.2, "kt/tahun"), energi=ketik(320, "TJ/tahun"))])
    n = {x["id"]: x["neraca"] for x in pfd.hitung(b, s)["alat"]}["boiler"]
    assert n["massa"]["masuk"] == pytest.approx(11) and n["massa"]["keluar"] == pytest.approx(10.9) and n["massa"]["persen"] == pytest.approx(100 * .1 / 11) and n["massa"]["status"] == "seimbang"
    assert n["energi"]["rugi"] == pytest.approx(7.2) and n["energi"]["selisih"] == pytest.approx(.8) and n["energi"]["persen"] == pytest.approx(100 * .8 / 48) and n["energi"]["status"] == "seimbang"
    s["alat"][2]["rugi_energi"] = 0
    n = {x["id"]: x["neraca"] for x in pfd.hitung(b, s)["alat"]}["boiler"]["energi"]
    assert n["selisih"] == pytest.approx(8) and n["persen"] == pytest.approx(100 / 6) and n["status"] == "selisih"
    s["basis"] = "tahun"
    n = {x["id"]: x["neraca"] for x in pfd.hitung(b, s)["alat"]}["boiler"]["energi"]
    assert n["selisih"] == pytest.approx(64000) and n["persen"] == pytest.approx(100 / 6)


def test_t28_angka_dari_hasil_dan_rasio():
    """Batu bara kiln: TJ dari hasil dibagi 25,8 GJ/t. Rasio: 1,5 t untuk setiap t klinker."""
    b, r, m = hitungan("semen", "Acuan")
    y = m.years[-1]
    ambil = lambda arah, f: sum(x["jumlah"] for x in r.tables["aliran_teknologi"] if x["tahun"] == y and x["proses"] == "Kiln" and x["arah"] == arah and x["aliran"] == f)
    a = pfd.Angka(b, m, y)
    x = lambda arah, f: dict(dari="proses", nama="Kiln", arah=arah, aliran=f)
    s = pfd.lembar_baru("x", "")
    tj, kt = ambil("pakai", "Batu bara"), ambil("hasil", "Klinker")
    assert tj > 0 and kt > 0
    assert pfd.besar(a, s, dict(cara="hasil", aliran=x("pakai", "Batu bara"), bagian=60), "energi")[0] == pytest.approx(tj * 1000 * .6)
    assert pfd.besar(a, s, dict(cara="hasil", aliran=x("pakai", "Batu bara")), "massa")[0] == pytest.approx(tj * 1000 / 25.8)
    assert pfd.besar(a, s, dict(cara="rasio", aliran=x("hasil", "Klinker"), nilai=1.5), "massa")[0] == pytest.approx(kt * 1500)
    v, sebab = pfd.besar(a, s, dict(cara="hasil", aliran=x("pakai", "Listrik")), "massa")
    assert v is None and "Listrik" in str(sebab)


# ---- Ratusan gambar acak terhadap penghitung pembanding ------------------------

def gambar_acak(rng, b):
    A = pfd_acuan(b)
    n = rng.randint(2, 9)
    kunci = ["divo:kiln", "divo:boiler", "divo:sumber", "divo:unit"]
    s = pfd.lembar_baru("x", "Acak") | dict(basis=rng.choice(("jam", "tahun")), jam=rng.choice((8000.0, 7200.0, 8760.0)), toleransi=rng.choice((0.0, 2.0, 10.0)))
    s["alat"] = [dict(id=f"a{i}", alat=rng.choice(kunci), nama=f"A{i}", x=0, y=0, taut=None, rugi_massa=rng.choice((0, 0, 5.5)), rugi_energi=rng.choice((0, 12.0)), lewati=rng.choice(([], [], [], ["energi"]))) for i in range(n)]

    def isi(q):
        cara = rng.choice(("", "ketik", "ketik", "hasil", "hasil", "rasio"))
        if not cara:
            return {}
        if cara == "ketik":
            return dict(cara=cara, nilai=rng.choice((None, 0.0)) if rng.random() < .08 else round(rng.uniform(0, 400), 3), satuan=rng.choice(list(pfd.SATUAN[q])))
        x = rng.choice(A)
        return dict(cara=cara, aliran=x) | (dict(bagian=rng.choice((100.0, 37.5))) if cara == "hasil" else dict(nilai=round(rng.uniform(0, 3), 3)))
    for i in range(rng.randint(1, 3 * n)):
        a, c = rng.sample(range(n), 2)
        s["garis"].append(dict(id=f"g{i}", a=f"a{a}", b=f"a{c}", nama="", massa=isi("massa"), energi=isi("energi")))
    return s


def pfd_acuan(b):
    out = [dict(dari="pasar", nama="", arah=arah, aliran=f.name) for f in b.flows for arah in ("beli", "jual")]
    for dari, L in (("proses", {t.process for t in b.techs}), ("teknologi", {t.name for t in b.techs})):
        out += [dict(dari=dari, nama=n, arah=arah, aliran=f.name) for n in sorted(L) for f in b.flows for arah in ("pakai", "hasil")]
        out += [dict(dari=dari, nama=n, arah=arah, aliran="") for n in sorted(L) for arah in pfd.CO2]
    return out


@pytest.mark.parametrize("nama, skenario", [("semen", "Acuan"), ("semen", "Harga karbon"), ("baja", None)])
@pytest.mark.parametrize("awal", range(0, 200, 50))
def test_t28_neraca_acak_sama_dengan_pembanding(nama, skenario, awal):
    """600 gambar acak: masuk, keluar, selisih, dan keadaan setiap alat sama dengan penghitung yang ditulis terpisah."""
    skenario = skenario or example(nama).scenarios[0].name
    b, r, m = hitungan(nama, skenario)
    b.alat = {"divo:sumber": dict(jenis="batas")}
    satuan, kalor, dilihat = {f.name: f.unit for f in b.flows}, kalor_tangan(b), set()
    for seed in range(awal, awal + 50):
        rng = random.Random(f"{nama}{seed}")
        s, y = gambar_acak(rng, b), rng.choice(m.years)
        mine, ref = pfd.hitung(b, s, m, y), manual_pfd.neraca(s, r.tables, y, satuan, kalor, {"divo:sumber"})
        bagi = s["jam"] if s["basis"] == "jam" else 1
        for x in mine["alat"]:
            for q, got in x["neraca"].items():
                masuk, keluar, d, keadaan = ref[x["id"], q]
                dilihat.add(keadaan)
                assert got["status"] == keadaan, (seed, x["id"], q, got, ref[x["id"], q])
                for v, z in ((got["masuk"], masuk), (got["keluar"], keluar), (got["selisih"], d)):
                    assert (v is None) == (z is None), (seed, x["id"], q, got)
                    if v is not None:
                        assert abs(v * bagi - float(z)) <= 1e-6 * max(1.0, float(masuk or 0), float(keluar or 0)), (seed, x["id"], q, v * bagi, float(z))
    assert dilihat >= {"selisih", "sepihak", "kurang", "kosong"}


# ---- Contoh semen: neraca setiap alat terperiksa (syarat lolos) -----------------

SKENARIO = [s.name for s in example("semen").scenarios]


@pytest.mark.parametrize("skenario", SKENARIO)
def test_lolos_neraca_contoh_semen(skenario):
    b, r, m = hitungan("semen", skenario)
    b = example("semen")
    s, satuan, kalor = b.pfd[0], {f.name: f.unit for f in b.flows}, kalor_tangan(b)
    batas = {k for k, v in b.alat.items() if v.get("jenis") == "batas"}
    for y in m.years:
        got = pfd.hitung(b, s, m, y)
        assert not pfd.masalah(got), (y, pfd.masalah(got))
        ref = manual_pfd.neraca(s, r.tables, y, satuan, kalor, batas)
        assert {(x["id"], q): n["status"] for x in got["alat"] for q, n in x["neraca"].items()} == {k: v[3] for k, v in ref.items()}
        proses = [x for x in got["alat"] if not x["batas"]]
        assert all("seimbang" in {n["status"] for n in x["neraca"].values()} for x in proses), [x["id"] for x in proses if "seimbang" not in {n["status"] for n in x["neraca"].values()}]


def test_t28_alat_yang_tidak_seimbang_ditandai():
    b, _, m = hitungan("semen", "Acuan")
    s = copy.deepcopy(example("semen").pfd[0])
    g = next(g for g in s["garis"] if g["b"] == "pecah")
    g["massa"] = dict(cara="ketik", nilai=100.0, satuan="t/jam")
    b2 = example("semen")
    assert ("pecah", "massa") in pfd.masalah(pfd.hitung(b2, s, m))


# ---- Posisi bertahan setelah disimpan dan dibuka lagi (syarat lolos) -------------

LETAK = {"proses:semua": {"proses:Kiln": [120, 64], "f:Klinker": [400, 88]}, "res:proses": {"p:Kiln": [300, 40]}, "sankey:energi:proses": {"proses:Kiln": [.25, .5]}}


def berubah():
    b = example("semen")
    for k, v in LETAK.items():
        gambar.letak(b, k, v)
    b.pfd[0]["alat"][3] |= dict(x=1234, y=567)
    return b


def test_lolos_posisi_bertahan_di_berkas(tmp_path):
    b = berubah()
    store.save(b, tmp_path / "a.divo")
    c = store.load(tmp_path / "a.divo")
    assert c.layouts == LETAK and (c.pfd[0]["alat"][3]["x"], c.pfd[0]["alat"][3]["y"]) == (1234, 567) and c.pfd == b.pfd and c.alat == b.alat and store.same(b, c)


@pytest.mark.parametrize("lang", ["id", "en"])
def test_posisi_bertahan_lewat_excel(tmp_path, lang):
    b = berubah()
    b.alat["tambahan:besar"] = dict(nama=dict(id="Besar", en=""), jenis="alat", ikon='<svg viewBox="0 0 9 9"><path d="' + "M0 0 " * 9000 + '"/></svg>', masuk=[], keluar=[])
    b.pfd[0]["alat"].append(dict(id="besar", alat="tambahan:besar", nama="=1+1", x=1, y=2, taut=None))
    sheet.write_workbook(b, tmp_path / "a.xlsx", lang=lang)
    got = sheet.read_workbook(tmp_path / "a.xlsx")
    assert not got.rejected and got.book.pfd == b.pfd and got.book.layouts == b.layouts and got.book.alat == b.alat
    assert store.same(sheet.merge(b, got.book), b)


def test_nama_baru_diikuti_gambar_dan_letaknya():
    b = berubah()
    objects.rename(b, "proses:Kiln", "Tungku")
    objects.rename(b, "objek:Aliran/Klinker", "Terak")
    assert b.layouts["proses:semua"] == {"proses:Tungku": [120, 64], "f:Terak": [400, 88]} and b.layouts["res:proses"] == {"p:Tungku": [300, 40]}
    assert not [x for x in pfd.acuan(b) if x.get("nama") == "Kiln" or x.get("aliran") == "Klinker"] and [x for x in pfd.acuan(b) if x.get("nama") == "Tungku"]
    a = pfd.Angka(b)
    assert all(a.ada(x) for x in pfd.acuan(b) if "arah" in x)


def test_gambar_yang_rusak_dibersihkan_bukan_menggagalkan_proyek():
    b = example("semen")
    d = store.to_dict(b)
    rusak = json.loads(json.dumps(d))
    key = next(k for k in ("info",) if k in rusak)
    rusak[key]["pfd"] = [None, 5, dict(id=1), dict(rusak[key]["pfd"][0], garis=[dict(id="z", a="tidak ada", b="kiln"), "x", *rusak[key]["pfd"][0]["garis"]], alat=[dict(id="q"), None, *rusak[key]["pfd"][0]["alat"]], jam="x", basis="bulan")]
    rusak[key]["layouts"] = {"proses:semua": {"a": [1, "x"], "b": [1, 2]}, "res:proses": 7}
    c = store.from_dict(rusak)
    s = next(s for s in c.pfd if s["nama"] == b.pfd[0]["nama"])
    assert s["basis"] in ("jam", "tahun") and s["jam"] > 0 and {g["id"] for g in s["garis"]} == {g["id"] for g in b.pfd[0]["garis"]} and c.layouts.get("proses:semua") == {"b": [1, 2]}
    pfd.hitung(c, s)


# ---- Gambar tidak pernah memengaruhi hasil (T2-9) -------------------------------

def test_t29_gambar_tidak_mengubah_persoalan():
    b, polos = berubah(), example("semen")
    polos.pfd, polos.layouts, polos.alat = [], {}, {}
    b.pfd[0]["garis"][0]["massa"] = dict(cara="ketik", nilai=1e6, satuan="t/jam")
    for s in SKENARIO:
        assert store.fingerprint(b, s) == store.fingerprint(polos, s)
    x, y = b.run("Acuan"), polos.run("Acuan")
    assert x.tables == y.tables


def test_p5_gambar_tidak_muncul_di_berkas_sebelum_dipakai():
    b = example("baja")
    d = store.to_dict(b)
    assert not b.pfd and not {"pfd", "layouts", "alat"} & {k for v in d.values() if isinstance(v, dict) for k in v}


# ---- Perintah dari layar ---------------------------------------------------------

@pytest.fixture
def demo():
    d = Demo("semen")

    def ask(name, status=200, **a):
        r = json.loads(d.call(name, json.dumps(a)))
        assert r["status"] == status, (name, a, r)
        return r["data"]
    return ask


def test_t26_susun_gambar_lalu_urungkan(demo):
    i = demo("pfd_ubah", do="lembar baru", nama="Uap", industri="semen")["hasil"]
    a, b = (demo("pfd_ubah", id=i, do="tambah", alat=k, x=24, y=y)["hasil"] for k, y in (("divo:sumber", 24), ("divo:boiler", 200)))
    g = demo("pfd_ubah", id=i, do="sambung", dari=a, ke=b)["hasil"]
    demo("pfd_ubah", id=i, do="garis", i=g, massa=dict(cara="ketik", nilai="12.5", satuan="t/jam"))
    demo("pfd_ubah", id=i, do="geser", letak={b: [300, 40]})
    s = demo("pfd", scenario="Acuan", id=i)["isi"]
    assert (s["alat"][1]["x"], s["alat"][1]["y"]) == (300, 40) and s["garis"][0]["massa"]["nilai"] == 12.5
    demo("undo")
    assert demo("pfd", scenario="Acuan", id=i)["isi"]["alat"][1]["y"] == 200
    demo("pfd_ubah", id=i, do="hapus", ids=[a])
    s = demo("pfd", scenario="Acuan", id=i)["isi"]
    assert len(s["alat"]) == 1 and not s["garis"]
    demo("pfd_ubah", status=400, id=i, do="sambung", dari=b, ke=b)
    demo("pfd_ubah", status=400, id="tidak ada", do="tambah", alat="divo:boiler", x=0, y=0)


def test_t27_alat_tertaut_menampilkan_hasil():
    b, r, m = hitungan("semen", "Acuan")
    s = example("semen").pfd[0]
    y = m.years[-1]
    h = next(x for x in pfd.hitung(example("semen"), s, m, y)["alat"] if x["id"] == "kiln")["hasil"]
    klinker = sum(x["jumlah"] for x in r.tables["aliran_teknologi"] if x["tahun"] == y and x["proses"] == "Kiln" and x["arah"] == "hasil" and x["aliran"] == "Klinker")
    assert h["hasil"][0]["aliran"] == "Klinker" and h["hasil"][0]["jumlah"] == pytest.approx(klinker)


def test_t82_letak_bisa_diurungkan_dan_pemeriksaan_tetap_berlaku(demo):
    demo("letak", tampilan="proses:semua", isi={"proses:Kiln": [10, 20.6]})
    assert demo("diagram", scenario="Acuan")["letak"]["semua"] == {"proses:Kiln": [10, 21]}
    masalah = demo("problems")["problems"]
    demo("letak", tampilan="proses:semua")
    assert not demo("diagram", scenario="Acuan")["letak"].get("semua") and demo("problems")["problems"] == masalah
    demo("undo")
    assert demo("diagram", scenario="Acuan")["letak"]["semua"] == {"proses:Kiln": [10, 21]}
    for isi in ({"a": [float("1e9"), 0]}, {"a": ["x", 0]}):
        demo("letak", status=400, tampilan="proses:semua", isi=isi)
    demo("letak", status=400, tampilan="../x", isi={})


# ---- Paket alat -------------------------------------------------------------------

def test_t21_t22_paket_pertama():
    p = alat.bawaan()
    L = p.data["alat"]
    assert {i for a in L for i in a["industri"]} == {"umum", "semen", "baja"} and len(L) >= 60
    for a in L:
        assert a["nama"]["id"] and a["nama"]["en"] and a["fungsi"]["id"] and a["fungsi"]["en"] and a["ikon"] in p.data["ikon"], a["id"]
        if a.get("jenis", "alat") == "alat":
            assert a["masuk"] and a["keluar"], a["id"]
        for e in a.get("energi", ()):
            assert e.get("sumber") and e.get("satuan"), a["id"]           # rentang hanya bila ada sumbernya
    assert {"boiler", "pompa", "motor", "kiln"} <= {a["id"] for a in L}


def test_t23_ikon_digambar_dengan_satu_gaya():
    """Semua ikon hanya memakai bentuk dasar dan enam kelas warna milik Divo; tidak ada gambar, tulisan, atau tautan."""
    for nama, svg in alat.bawaan().data["ikon"].items():
        root = ET.fromstring(f"<g>{svg}</g>")
        for e in root.iter():
            assert e.tag in {"g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon"}, (nama, e.tag)
            assert set(e.get("class", "").split()) <= set("hpbdok"), nama
            assert not {"style", "fill", "stroke", "href"} & set(e.attrib), nama


def test_t25_boiler_menunjukkan_lct_yang_cocok(demo):
    nama = " ".join(x["nama"] for x in demo("alat_rinci", kunci="divo:boiler")["lct"]).lower()
    assert "listrik" in nama and "biomassa" in nama and "pompa panas" in nama


BERBAHAYA = ['<script>alert(1)</script>', '<image href="http://x.y/a.png"/>', '<foreignObject><p xmlns="http://www.w3.org/1999/xhtml">x</p></foreignObject>', '<style>@import url(http://x.y)</style>', '<a href="javascript:x()"><path d="M0 0h1"/></a>',
             '<path d="M0 0h1" onclick="x()"/>', '<path d="M0 0h1" style="fill:url(http://x.y)"/>', '<use href="http://x.y#a"/>', '<animate attributeName="href" to="javascript:x()"/>', '<path d="M0 0h1" fill="url(http://x.y#z)"/>']


@pytest.mark.parametrize("isi", BERBAHAYA)
def test_t24_ikon_svg_sendiri_dibersihkan(isi):
    out = alat.bersihkan(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect width="4" height="4" fill="#a3e635"/>{isi}</svg>')
    assert not re.search(r"script|javascript|onclick|https?://(?!www\.w3\.org/2000/svg)|@import|foreignObject|<image|<use[^>]*http|<animate", out) and "<rect" in out and "#a3e635" in out


@pytest.mark.parametrize("isi", ["", "bukan svg", "<svg", '<!DOCTYPE svg [<!ENTITY a "aaaa">]><svg viewBox="0 0 1 1"><text>&a;</text></svg>', '<html><body/></html>', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"></svg>'])
def test_t24_ikon_yang_salah_ditolak(isi):
    with pytest.raises(alat.AlatError):
        alat.bersihkan(isi)


def test_t24_alat_sendiri_ditambah_dipakai_lalu_dihapus(demo):
    isi = dict(nama="Tungku uji", industri=["semen"], kelompok="pembakaran dan tungku", ikon='<svg viewBox="0 0 9 9"><path d="M0 0h4"/></svg>', masuk="gas, udara", keluar="panas")
    k = demo("alat_simpan", isi=isi)["kunci"]
    assert next(a for a in demo("alat")["alat"] if a["kunci"] == k)["nama"] == "Tungku uji"
    n = demo("pfd_ubah", id="l1", do="tambah", alat=k, x=0, y=0)["hasil"]
    demo("alat_hapus", kunci=k)
    d = demo("pfd", scenario="Acuan", id="l1")
    assert not [a for a in demo("alat")["alat"] if a["kunci"] == k] and next(x for x in d["isi"]["alat"] if x["id"] == n)["alat"] == k and "<path" in d["bentuk"][k]["ikon"]
    demo("alat_simpan", status=400, isi=isi | dict(nama=" "))
    demo("alat_hapus", status=400, kunci="divo:boiler")


def test_t24_paket_diperiksa_sebelum_dipasang():
    p = json.loads(json.dumps(alat.bawaan().data))
    assert alat.baca(io.BytesIO(json.dumps(p).encode()).read()).data["alat"]
    for rusak in (b"", b"[]", b"{}", json.dumps(p | dict(alat=[dict(id="x")])).encode(), json.dumps(p | dict(alat=[p["alat"][0] | dict(ikon="tidak ada")])).encode()):
        with pytest.raises(alat.AlatError):
            alat.baca(rusak)


# ---- Gambar tidak pernah menyebut warna atau aset milik perangkat lunak lain -------

def test_layar_pfd_tidak_memanggil_alamat_luar():
    for f in ("pfd.js", "kanvas.js", "jalur.js", "diagram.js"):
        t = (ROOT / "src/divo/app/web" / f).read_text("utf-8")
        assert not re.search(r"https?://(?!www\.w3\.org)", t), f
