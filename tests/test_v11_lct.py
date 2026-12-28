"""v1.1 tahap 3: basis data LCT (T3-1 sampai T3-9)."""
import copy
import json
import re
from pathlib import Path

import pytest
from openpyxl import load_workbook

import divo
from divo import lct, store, units
from divo.app import lct as layar
from divo.app.objects import EditError
from divo.app.server import Api
from divo.app.session import Session
from divo.book import ACCOUNT, BASE
from divo.examples import example
from divo.lct import LctError, Pilihan
from divo.schema import Addr

ROOT = Path(__file__).resolve().parents[1]
P = lct.bawaan()
TEKNO = P.data["teknologi"]
SEMEN = [t["id"] for t in TEKNO if {"semen", "utilitas umum"} & set(t["industri"])]
BAJA = [t["id"] for t in TEKNO if {"baja", "utilitas umum"} & set(t["industri"])]
KG_STON, MMBTU, CPI = 907.18474, 1.05505585262, {2008: 215.3, 2009: 214.5, 2025: 321.9}      # ton pendek, GJ per MMBTU, indeks harga AS
SEMEN_PER_KLINKER = 1 / 0.92


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "proyek"))
    a = Api(Session())
    yield a
    a.s.stopped.set()


def buka(tmp_path):
    return Api(Session())


def pilihan(t, **k):
    """Isian paling sedikit yang wajib: harga bila sumbernya tidak memberi, dan harga aliran yang belum ada di contoh."""
    if not lct.angka(t, "investasi"):
        k.setdefault("harga", 5.0)
    return Pilihan(**k)


def nilai(b, tech, var, item="", year=2025, scenario=BASE):
    return divo.book.View(b, scenario).series(Addr("Teknologi", tech, var, item))[year]


def lewat_layar(api, kunci, **isi):
    """Seperti pengguna: buka dialog, ganti beberapa isian, lalu Terapkan."""
    f = api.lct_formulir(kunci, isi)
    assert not f["kosong"] and not f["galat"], f.get("galat")
    return api.lct_terapkan(kunci, {x["id"]: x["nilai"] for x in f["isian"]})


# ---- Paket: semua angka punya sumber dan satuan (syarat terima), T3-8, T3-9 --------------------

def test_target_isi_paket():
    assert sum(lct.lengkap(t) for t in TEKNO) >= 80
    assert len({t["id"] for t in TEKNO}) == len(TEKNO) and P.versi and re.fullmatch(r"\d{4}-\d\d-\d\d", P.tanggal)
    assert {i for t in TEKNO for i in t["industri"]} == {"semen", "baja", "utilitas umum", "pulp dan kertas", "amonia dan pupuk", "tekstil", "makanan dan minuman"}


@pytest.mark.parametrize("t", TEKNO, ids=lambda t: t["id"])
def test_setiap_angka_punya_sumber_satuan_dan_bukti_cocok(t):
    kurang = {"umur", "investasi"} if not lct.lengkap(t) else set()          # delapan teknologi memang tidak lengkap di sumbernya, dan ditandai
    assert {j for j, *_ in lct.periksa(P, t)} <= kurang and not any(berat for *_, berat in lct.periksa(P, t)), "satuan, batas wajar, atau sumbernya bermasalah"
    assert t["nama"]["id"] and t["nama"]["en"] and t["kategori"] in lct.KATEGORI and t["pasang"] in lct.PASANG
    for x in t["angka"]:
        s = P.sumber(x["sumber"])
        assert s["judul"] and s["lisensi"] and s["tautan"].startswith("https://")
        assert x["satuan"] and x["hal"] and re.fullmatch(r"\d{4}-\d\d-\d\d", x["cek"]), "halaman dan tanggal pencocokan wajib ada"


def test_teks_paket_punya_padanan_inggris():
    for t in TEKNO:
        r = layar.rinci(example("semen"), layar.Pustaka(), f"divo:{t['id']}")
        assert str(r["nama"])
    from divo.bahasa import say
    b = example("semen", "en")
    isi = [say(x, "en") for t in TEKNO for r in [layar.rinci(b, layar.Pustaka(), f"divo:{t['id']}")] for x in (r["nama"], r["catatan"], *(y for z in r["fakta"] for y in z), *(a[k] for a in r["angka"] for k in ("hal", "sumber", "turunan", "peran"))) if x]
    import bahasa as alat
    assert alat.leftovers(isi) == []


# ---- Penerapan ke contoh semen bisa dihitung tanpa perbaikan manual (syarat terima) --------------

@pytest.fixture(scope="module")
def dasar():
    b = example("semen")
    return {s.name: b.run(s.name) for s in b.scenarios}


@pytest.mark.parametrize("id_", SEMEN)
def test_setiap_lct_semen_langsung_bisa_dihitung(id_, dasar):
    b, t = example("semen"), P.teknologi[id_]
    f = layar.formulir(b, layar.Pustaka(), f"divo:{id_}", {}, ",", "id")             # isian bawaan dialog, tanpa diperbaiki
    assert not f["kosong"]
    isi = {x["id"]: x["nilai"] for x in f["isian"]}
    kosong = [k for k, v in isi.items() if v == "" and (k.endswith(".harga") or k in ("harga", "rasio", "kurs"))]
    assert all(k.endswith(".harga") or not lct.lengkap(t) for k in kosong), "hanya harga aliran baru dan LCT tanpa harga yang boleh meminta isian"
    h = lct.terapkan(b, P, id_, layar.baca_isian(isi | {k: "8" for k in kosong}, ",", "id"))
    for s in b.scenarios:
        r = b.run(s.name)
        assert len(r.tables["biaya"]) == len(dasar[s.name].tables["biaya"]), s.name
        if s.mode != ACCOUNT:                                    # pilihan tambahan tidak pernah memperburuk tahun pertama
            assert r.tables["biaya"][0]["tujuan"] <= dasar[s.name].tables["biaya"][0]["tujuan"] * (1 + 1e-7), s.name
        else:
            for x, y in zip(r.tables["biaya"], dasar[s.name].tables["biaya"]):
                assert x["tujuan"] == pytest.approx(y["tujuan"], rel=1e-9)
    assert b.lct[0]["teknologi"] == h.teknologi and b.lct[0]["versi"] == P.versi


@pytest.mark.parametrize("id_", BAJA)
def test_lct_baja_terpasang_atau_ditolak_dengan_alasan(id_):
    b, t = example("baja"), P.teknologi[id_]
    lama = store.clone(b)
    try:
        lct.terapkan(b, P, id_, pilihan(t))
    except LctError as e:
        assert str(e)
        return
    r = b.run(b.scenarios[0].name)
    assert r.tables["biaya"][0]["tujuan"] <= lama.run(b.scenarios[0].name).tables["biaya"][0]["tujuan"] * (1 + 1e-7)


def test_sasaran_bawaan_adalah_proses_yang_benar():
    """Penghematan bahan bakar kiln tidak boleh ditawarkan ke penggilingan semen, walau nama teknologinya memuat kata klinker."""
    for lang, kiln, giling in (("id", "Kiln lama", "Semen klinker tinggi"), ("en", "Old kiln", "High-clinker cement")):
        b = example("semen", lang)
        for t in TEKNO:
            if "semen" in t["industri"] and t["pasang"] == "retrofit":
                assert lct.sasaran(b, P, t)[0] == (kiln if t["tempat"] == "klinker" else giling), t["id"]
    b = example("baja")
    assert all(lct.sasaran(b, P, t)[0] == "Busur listrik skrap" for t in TEKNO if t["id"].startswith("eaf-") and t["pasang"] == "retrofit")


# ---- P-7: dihitung ulang dengan tangan dari angka sumbernya -----------------------------------

def test_hitungan_tangan_pendingin_klinker():
    """EPA 2010 hal. 22 per ton pendek semen, harga 2009: 8 USD, hemat 0,22 MMBTU, tambahan 3 kWh, operasi 0,17 USD."""
    b = example("semen")
    n = lct.terapkan(b, P, "semen-pendingin").teknologi
    per_ton = 1000 / KG_STON * SEMEN_PER_KLINKER                    # per t klinker
    assert nilai(b, n, "kebutuhan campuran", "panas") == pytest.approx(3.9 - 0.22 * MMBTU * per_ton, rel=1e-5)
    assert nilai(b, n, "pemakaian", "Listrik") == pytest.approx(0.075 + 3e-3 * per_ton, rel=1e-5)
    assert nilai(b, n, "biaya operasi") == pytest.approx(6 + 0.17 * CPI[2025] / CPI[2009] * per_ton, rel=1e-5)
    assert nilai(b, n, "biaya retrofit", "Kiln lama") == pytest.approx(8 * CPI[2025] / CPI[2009] * per_ton, rel=1e-5)


def test_hitungan_tangan_penghematan_persen_dan_taraf():
    """Kendali kiln: hemat 2,5 sampai 5% bahan bakar."""
    for taraf, persen in (("tengah", 3.75), ("hati-hati", 2.5), ("optimis", 5)):
        b = example("semen")
        n = lct.terapkan(b, P, "semen-kiln-kendali", Pilihan(taraf=taraf)).teknologi
        assert nilai(b, n, "kebutuhan campuran", "panas") == pytest.approx(3.9 * (1 - persen / 100), rel=1e-9)


def test_hitungan_tangan_penangkapan_co2():
    """CO2 tambahan dari bahan bakar penangkapannya ikut ditangkap, jadi pemakaiannya dicari dengan mengulang."""
    b = example("semen")
    n = lct.terapkan(b, P, "ccs-semen-dea", Pilihan(simpan=30.0)).teknologi
    v = divo.book.View(b, BASE)
    ef = 0.98 * lct._ef(v, "Batu bara", 2025) + 0.02 * lct._ef(v, "Biomassa", 2025)
    ef *= float(units.factor(b.emission_unit, [units.Slot("t", 1, "co2")])) / float(units.factor("GJ", [units.Slot("TJ", 1, "energi")])) if ef < 1e-3 else 1
    panas = 3.9
    for _ in range(200):
        tangkap = 0.9 * (0.52 + panas * ef)
        panas = 3.9 + tangkap * 0.833 * 3.6 / 0.93
    assert 0.09 < ef < 0.1 and nilai(b, n, "kebutuhan campuran", "panas") == pytest.approx(panas, rel=1e-4)
    assert nilai(b, n, "pemakaian", "Listrik") == pytest.approx(0.075 + 0.125 * tangkap, rel=1e-4)
    assert nilai(b, n, "biaya operasi") == pytest.approx(6 + tangkap * (3.1433 * 1.13 + 30), rel=1e-4)
    assert nilai(b, n, "biaya retrofit", "Kiln lama") == pytest.approx(3520536.8832 * 1.13 / 8000 * tangkap, rel=1e-4)


def test_hasil_sama_dengan_retrofit_yang_diketik_sendiri():
    """Jalur kedua: angka yang sama diisi lewat perintah biasa, tanpa mesin LCT."""
    from divo.app import objects
    a, b = example("semen"), example("semen")
    n = lct.terapkan(a, P, "semen-pendingin").teknologi
    k = objects.copy(b, "objek:Teknologi/Kiln lama")
    m = objects.split_key(k)[2]
    per = 1000 / KG_STON * 1.086957
    for x in [x for x in b.cells[BASE] if x[:3] == ("Teknologi", m, "kapasitas awal")]:
        del b.cells[BASE][x]
    idx = CPI[2025] / CPI[2009]
    for var, item, x, u in (("kebutuhan campuran", "panas", 3.9 - 0.22 * MMBTU * per, "GJ/t"), ("pemakaian", "Listrik", 75 + 3 * per, "kWh/t"), ("biaya operasi", "", 6 + 0.17 * idx * per, "USD/t"),
                            ("biaya retrofit", "Kiln lama", 8 * idx * per, "USD/t"), ("umur cicilan retrofit", "Kiln lama", 20, "tahun")):
        b.set(("Teknologi", m, var, item) if item else ("Teknologi", m, var), x, u)
    b.set(("Teknologi", m, "boleh dibangun"), "tidak", "")
    for x, y in list(b.cells[BASE].items()):                        # yang sudah dipasangi tetap bisa menjadi kiln dengan CCS
        if x.item == "Kiln lama" and x.var in ("biaya retrofit", "umur cicilan retrofit") and x.name != m:
            b.cells[BASE][x._replace(item=m)] = copy.deepcopy(y)
    ada = {x.name for x in b.limits}
    assert any(n in x.techs for x in a.limits)
    if not any(m in x.techs for x in b.limits):
        c = next(x for x in a.limits if n in x.techs)
        b.limits.append(divo.book.LimitInfo("salinan", c.type, [m], c.flow, c.mix) if hasattr(c, "mix") else copy.deepcopy(c))
        b.set(("Batas", "salinan", "maksimum"), 5, "%")
        b.set(("Batas", "salinan", "maksimum"), {2025: 5, 2050: 30}, "%", scenario="Biomassa")      # batas yang sama dengan kiln asalnya
    dipakai = 0
    for s in ("Acuan", "Harga karbon"):
        x, y = a.run(s), b.run(s)
        for p, q in zip(x.tables["biaya"], y.tables["biaya"]):
            assert p["tujuan"] == pytest.approx(q["tujuan"], rel=1e-6), (s, p["tahun"])
        dipakai += max(r["kapasitas"] for r in x.tables["aktivitas"] if r["teknologi"] == n)
    assert dipakai > 0, "LCT-nya tidak pernah dipakai, jadi uji ini tidak membuktikan apa pun"
    assert ada


# ---- T3-2, T3-3: asumsi terlihat, nilai sumber utuh, proyek lama tidak berubah --------------------

def test_t32_faktor_lokasi_mengubah_harga_tanpa_menyentuh_angka_sumber():
    b = example("semen")
    n = lct.terapkan(b, P, "semen-pendingin").teknologi
    lama = nilai(b, n, "biaya retrofit", "Kiln lama")
    isi = copy.deepcopy(b.lct[0]["isi"])
    b.set(("Asumsi", "Faktor lokasi LCT", "nilai"), 1.4, "")
    assert nilai(b, n, "biaya retrofit", "Kiln lama") == pytest.approx(1.4 * lama) and b.lct[0]["isi"] == isi == P.teknologi["semen-pendingin"]


def test_p2_paket_tidak_mengubah_proyek_yang_tidak_memakainya():
    b = example("semen")
    assert b.lct == [] and "lct" in store.LOOKS


def test_t33_paket_baru_hanya_memberi_tahu(api, tmp_path):
    api.example("semen")
    n = lewat_layar(api, "divo:semen-pendingin")["teknologi"]
    sebelum = nilai(api.s.book, n, "biaya retrofit", "Kiln lama")
    assert api.s.state()["lct"] == dict(jumlah=1, baru=0)
    d = copy.deepcopy(P.data)
    d["versi"] = "1.1.1"
    next(x for x in next(t for t in d["teknologi"] if t["id"] == "semen-pendingin")["angka"] if x["jenis"] == "investasi")["nilai"] = 9.5
    got = api._lct_berkas(json.dumps(d).encode(), "baru.json")
    assert got["versi"] == "1.1.1" and len(got["ubah"]) == 1 and not got["tambah"] and not got["hilang"] and not got["salah"]
    assert api.s.pustaka.paket.versi == P.versi, "belum disetujui, jadi belum boleh berlaku"
    api.lct_pasang()
    assert api.s.state()["lct"] == dict(jumlah=1, baru=1) and nilai(api.s.book, n, "biaya retrofit", "Kiln lama") == sebelum
    r = api.lct()["proyek"][0]
    assert r["versi"] == P.versi and [(str(x["lama"][0]), str(x["baru"][0])) for x in r["beda"]] == [("8", "9.5")]
    with pytest.raises(EditError):                               # versi yang sama atau lebih lama ditolak
        api._lct_berkas(json.dumps(d).encode(), "baru.json")
    lain = Session()                                             # tetap terpasang setelah aplikasi dibuka lagi
    assert lain.pustaka.paket.versi == "1.1.1"
    lain.stopped.set()
    api.lct_lepas()
    assert api.s.pustaka.paket.versi == P.versi and (tmp_path / "data" / "lct" / "paket-dilepas.json").exists()


@pytest.mark.parametrize("isi", [b"", b"{", b"[]", b'{"paket":"lain"}', b'{"paket":"divo-lct","format":99,"versi":"2","teknologi":[]}', b"\xff\xfe\x00", b"PK\x03\x04"])
def test_berkas_paket_yang_rusak_ditolak(api, isi):
    api.example("semen")
    with pytest.raises((EditError, LctError)):
        api._lct_berkas(isi, "x.json")
    assert api.s.pustaka.tunggu is None and api.s.pustaka.paket.versi == P.versi


def test_paket_rusak_di_folder_data_tidak_menghalangi_aplikasi(tmp_path):
    d = tmp_path / "lct"
    d.mkdir()
    (d / "paket.json").write_text("{rusak", "utf-8")
    (d / "tambahan.json").write_text('{"teknologi": 3}', "utf-8")
    x = layar.Pustaka(d)
    assert x.paket.versi == P.versi and x.isi == [] and len(x.pesan) == 2


# ---- T3-1: pratinjau, urungkan, simpan ---------------------------------------------------------

def test_t31_pratinjau_tidak_mengubah_dan_sama_dengan_hasilnya(api):
    api.example("semen")
    b = store.clone(api.s.book)
    f = api.lct_formulir("divo:semen-pendingin", {})
    assert api.s.book.cells == b.cells and [t.name for t in api.s.book.techs] == [t.name for t in b.techs]
    n = api.lct_terapkan("divo:semen-pendingin", {x["id"]: x["nilai"] for x in f["isian"]})["teknologi"]
    for r in f["pratinjau"]["baris"]:
        if str(r["apa"]) == "Hemat bahan bakar":
            assert (r["asli"], str(r["satuan_asli"])) == (0.22, "MMBTU/ston") and r["sebelum"] == 3.9
            assert r["nilai"] == pytest.approx(nilai(api.s.book, n, "kebutuhan campuran", "panas"))
            break
    else:
        pytest.fail("penghematannya tidak ada di pratinjau")
    api.undo()
    assert api.s.book.cells == b.cells and api.s.book.lct == [] and len(api.s.book.techs) == len(b.techs)
    api.redo()
    assert api.s.book.lct[0]["teknologi"] == n


def test_simpan_ganti_nama_salin_hapus(api, tmp_path):
    api.example("semen")
    n = lewat_layar(api, "divo:semen-pendingin")
    api.save(str(tmp_path / "a.divo"))
    lagi = store.load(tmp_path / "a.divo")
    assert lagi.lct == api.s.book.lct and lagi.cells == api.s.book.cells
    k = api.branch("rename", n["kunci"], name="Kiln pendingin baru")["key"]
    assert api.s.book.lct[0]["teknologi"] == "Kiln pendingin baru"
    api.branch("delete", k)
    assert api.s.book.lct == []


def test_skenario_tertentu_saja():
    b = example("semen")
    n = lct.terapkan(b, P, "semen-pendingin", Pilihan(skenario="Harga karbon")).teknologi
    dipakai = lambda s: max(r["kapasitas"] for r in b.run(s).tables["aktivitas"] if r["teknologi"] == n)
    assert dipakai("Acuan") == 0 and dipakai("Harga karbon") > 0


def test_tanpa_harga_harus_diisi():
    t = P.teknologi["eaf-refraktori"]
    assert not lct.lengkap(t)
    with pytest.raises(LctError, match="tanpa harga"):
        lct.terapkan(example("baja"), P, t["id"])
    b = example("baja")
    n = lct.terapkan(b, P, t["id"], Pilihan(harga=2.0)).teknologi
    assert nilai(b, n, "biaya retrofit", "Busur listrik skrap") > 0


def test_tambahan_bahan_bakar_tidak_hilang():
    """Tungku Fuchs memakai gas tambahan 0,7 GJ/t. Tanpa itu, hasilnya terlalu bagus."""
    b = example("baja")
    n = lct.terapkan(b, P, "eaf-fuchs").teknologi
    assert nilai(b, n, "pemakaian", "Gas alam") == pytest.approx(0.7 * next(x for x in P.teknologi["eaf-fuchs"]["angka"] if x["jenis"] == "hemat" and x["peran"] == "bahan bakar")["nilai"] / -0.7)
    h = lct.terapkan(example("baja"), P, "eaf-fuchs", Pilihan(pakai={"bahan bakar": "-"}))
    assert any("dilewati" in str(m) for m in h.pesan)


@pytest.mark.parametrize("isi", [dict(lokasi="0"), dict(lokasi="abc"), dict(jam="-1"), dict(rasio="0"), dict(nama="Kiln lama"), dict(sasaran="Tidak ada"), dict(skenario="Tidak ada"), dict(taraf="x")])
def test_isian_salah_tidak_merusak_proyek(api, isi):
    api.example("semen")
    f = api.lct_formulir("divo:ccs-semen-dea" if "jam" in isi else "divo:semen-pendingin", {})
    b = store.clone(api.s.book)
    try:
        api.lct_terapkan(f and ("divo:ccs-semen-dea" if "jam" in isi else "divo:semen-pendingin"), {x["id"]: x["nilai"] for x in f["isian"]} | isi)
    except (EditError, LctError) as e:
        assert e.args[0]
        assert api.s.book.cells == b.cells and api.s.book.lct == []
    else:
        assert isi.keys() == {"nama"}, "isian ini seharusnya ditolak"
        assert len({t.name for t in api.s.book.techs}) == len(api.s.book.techs)


# ---- T3-4: bandingkan --------------------------------------------------------------------------

def test_t34_bandingkan_dalam_satuan_dan_harga_yang_sama(api):
    api.example("semen")
    r = api.lct_banding(["divo:semen-pendingin", "divo:semen-kiln-kendali", "divo:ccs-semen-dea"])
    assert len(r["kolom"]) == 3 and r["tahun"] == 2025 and all(len(x["v"]) == 3 for x in r["baris"])
    inv = next(x for x in r["baris"] if str(x["nama"]) == "Investasi" and str(x["satuan"]) == "USD/(t/tahun)")
    assert inv["v"][0]["nilai"] == pytest.approx(8 * CPI[2025] / CPI[2009] * 1000 / KG_STON, rel=1e-5) and inv["v"][2] is None


# ---- T3-5, T3-7: tambahan sendiri lewat formulir dan Excel ----------------------------------------

ISI = dict(nama="Isolasi pabrik saya", nama_en="", kategori="efisiensi energi", industri=["semen"], proses="kiln", pasang="retrofit", dasar="klinker", uang="USD", tahun_harga="2025", wilayah="Indonesia", kepercayaan="rendah", catatan="",
           angka=[dict(jenis="investasi", nilai="1,5", rendah="", tinggi="", satuan="USD/(t/tahun)", sumber="Penawaran A", hal="hal. 1", tautan=""), dict(jenis="umur", nilai="15", satuan="tahun", sumber="Penawaran A", hal=""),
                  dict(jenis="hemat", peran="bahan bakar", nilai="0,05", satuan="GJ/t", sumber="Audit", hal="", tautan="")])


def ubah(**k):
    x = copy.deepcopy(ISI)
    for a, v in k.pop("angka", {}).items():
        x["angka"][0][a] = v
    return x | k


def test_tambahan_lewat_formulir(api):
    api.example("semen")
    k = api.lct_simpan(ISI)["kunci"]
    assert k.startswith("tambahan:") and next(r for r in api.lct()["rows"] if r["kunci"] == k)["milik"] == "tambahan"
    n = lewat_layar(api, k)["teknologi"]
    assert nilai(api.s.book, n, "kebutuhan campuran", "panas") == pytest.approx(3.85)
    assert api.lct_simpan(ubah(nama="Nama baru"), k)["kunci"] == k and len(api.s.pustaka.isi) == 1
    api.lct_hapus(k)
    assert api.s.pustaka.isi == [] and not api.lct()["proyek"][0]["ada"] and api.s.book.tech(n)


@pytest.mark.parametrize("isi", [ubah(nama=""), ubah(angka=dict(sumber="")), ubah(angka=dict(satuan="kg")), ubah(angka=dict(satuan="")), ubah(angka=dict(nilai="abc")), ubah(angka=dict(nilai="")), ubah(tahun_harga=""), ubah(kategori="lain"),
                                 ubah(angka=dict(tautan="javascript:alert(1)")), ubah(uang="XX"), ubah(angka=dict(nilai="-5"))])
def test_tambahan_yang_salah_ditolak(api, isi):
    api.example("semen")
    with pytest.raises((EditError, LctError)) as e:
        api.lct_simpan(isi)
    assert e.value.args[0] and api.s.pustaka.isi == []


@pytest.mark.parametrize("lang", ["id", "en"])
def test_excel_bolak_balik_dua_bahasa(api, tmp_path, lang):
    api.example("semen")
    api.lct_simpan(ISI)
    api.lct_simpan(ubah(nama="Kedua", catatan="=1+1"))
    p = api.lct_excel(str(tmp_path / f"usul-{lang}.xlsx"), lang=lang)["path"]
    lama = copy.deepcopy(api.s.pustaka.isi)
    for t in lama:
        api.lct_hapus(f"tambahan:{t['id']}")
    got = api._lct_berkas(Path(p).read_bytes(), "x.xlsx")
    assert got["salah"] == [] and len(got["tambah"]) == 2
    api.lct_pasang()
    bersih = lambda ts: [{k: v for k, v in t.items() if v not in ("", [])} for t in ts]
    assert bersih(api.s.pustaka.isi) == bersih(lama)
    wb = load_workbook(p)
    assert wb.sheetnames[0] == ("Teknologi" if lang == "id" else "Technology")
    assert all(c.data_type != "f" for ws in wb for r in ws.iter_rows() for c in r), "teks pengguna tidak boleh menjadi rumus"


@pytest.mark.parametrize("lang", ["id", "en"])
def test_contoh_isian_excel_bisa_langsung_diimpor(api, tmp_path, lang):
    api.example("semen")
    p = Path(api.lct_excel(str(tmp_path / "contoh.xlsx"), contoh=True, lang=lang)["path"])
    got = api._lct_berkas(p.read_bytes(), "contoh.xlsx")
    assert len(got["tambah"]) == 1 and got["salah"] == []
    wb = load_workbook(p)
    wb.worksheets[1].cell(2, 7).value = "kg"                       # satuan salah: ditolak dengan nama barisnya
    wb.save(p)
    got = api._lct_berkas(p.read_bytes(), "contoh.xlsx")
    assert got["tambah"] == [] and len(got["salah"]) == 1 and "2" in str(got["salah"][0])
    with pytest.raises(EditError):
        api.lct_pasang()


def test_excel_lain_ditolak(api, tmp_path):
    api.example("semen")
    api.export_excel(str(tmp_path / "p.xlsx")) if hasattr(api, "export_excel") else (tmp_path / "p.xlsx").write_bytes(b"bukan excel")
    with pytest.raises(EditError):
        api._lct_berkas((tmp_path / "p.xlsx").read_bytes(), "p.xlsx")


def test_salinan_milik_pengguna_tetap_tahu_tempatnya(api, tmp_path):
    api.example("semen")
    for kunci in ("semen-pendingin", "semen-konveyor"):
        k = api.lct_simpan(api.lct_rinci(f"divo:{kunci}")["salinan"] | dict(nama=f"Salinan {kunci}"))["kunci"]
        assert next(x for x in api.lct_formulir(k, {})["isian"] if x["id"] == "sasaran")["nilai"] == "Kiln lama"
    p = Path(api.lct_excel(str(tmp_path / "u.xlsx"))["path"])
    api._lct_berkas(p.read_bytes(), "u.xlsx")
    assert [t["tempat"] for t in api.s.pustaka.tunggu[1]] == ["klinker", "klinker"]
    t = copy.deepcopy(P.teknologi["semen-pendingin"])              # tanpa petunjuk pun tidak pernah ke teknologi tanpa bahan bakar
    t.pop("tempat")
    assert lct.sasaran(api.s.book, P, t)[0] == "Kiln lama"


def test_satuan_di_pesan_dan_isian_mengikuti_bahasa(api):
    from divo.bahasa import say
    api.example("semen")
    with pytest.raises(EditError) as e:
        api.lct_simpan(ubah(angka=dict(satuan="kg")))
    assert "USD/(t/year)" in say(e.value.args[0], "en") and "tahun" not in say(e.value.args[0], "en")


# ---- Semua LCT lewat layar, kedua bahasa ------------------------------------------------------

@pytest.mark.parametrize("lang", ["id", "en"])
@pytest.mark.parametrize("contoh", ["semen", "baja"])
def test_semua_layar_lct_bisa_dibuka(api, contoh, lang):
    api.example(contoh)
    api.settings(bahasa=lang)
    for r in api.lct()["rows"]:
        d = api.lct_rinci(r["kunci"])
        assert d["angka"] and all(x["tautan"].startswith("https://") for x in d["angka"])
        f = api.lct_formulir(r["kunci"], {})
        assert f["kosong"] or f["galat"] or f["pratinjau"]["baris"]


def test_satuan_ton_pendek():
    assert float(units.factor("ston", [units.Slot("t", 1, "massa")])) == pytest.approx(0.90718474)
