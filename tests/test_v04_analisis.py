"""v0.4: analisis di atas hasil. Setiap uji menyebut nomor kebutuhan di PRD.

Model "Kaca" sengaja kecil supaya semua angkanya bisa dihitung tangan. Per ton kaca:

    Tungku gas     7,5 GJ gas x 8 USD = 60;  operasi 10;  investasi 300;  7,5 x 56,1 kg = 0,42075 t CO2
    Tungku listrik 1,2 MWh x 70 USD  = 84;  operasi  5;  investasi 500;  1,2 x 0,1 t   = 0,12    t CO2

Permintaan 100 kt per tahun, 2025 sampai 2027, umur alat 20 tahun, tanpa stok awal.
"""
import json
import re
import struct
import threading
import zipfile
import zlib
from pathlib import Path
from xml.dom import minidom

import pytest
from openpyxl import load_workbook

from divo import analysis as an
from divo.__main__ import main
from divo.app import report, server, views
from divo.app.objects import EditError
from divo.app.server import Api
from divo.app.session import Session
from divo.book import BASE
from divo.store import FileError
from test_v03_layar import calc, data, folders, put, query  # noqa: F401

near = lambda x: pytest.approx(x, rel=1e-6, abs=1e-6)
crf = lambda r, n=20: r * (1 + r) ** n / ((1 + r) ** n - 1)
GAS_CO2, EL_CO2 = 7.5 * 0.0561, 0.12


@pytest.fixture
def api():
    a = Api(Session())
    yield a
    a.s.cancel()
    a.s.stopped.set()


@pytest.fixture
def kaca(api):
    api.new(name="Kaca")
    api.fuel_set("ipcc")                             # hitungan tangan uji ini memakai faktor IPCC
    api.branch("set", "proyek", prop="end_year", value="2027")
    for n, kind, unit, fuel in (("Kaca", "produk", "kt", ""), ("Gas", "energi", "TJ", "Gas alam"), ("Listrik", "energi", "GWh", "")):
        api.branch("add", what="Aliran", name=n, kind=kind, unit=unit, **(dict(fuel=fuel) if fuel else {}))
    for n, var, v in (("Kaca", "permintaan", "100"), ("Gas", "harga", "8"), ("Listrik", "harga", "70"), ("Listrik", "faktor emisi Scope 2", "0,1")):
        put(api, f"objek:Aliran/{n}", BASE, ("Aliran", n, var), "nilai", v)
    for n, use, amount, capex, opex in (("Tungku gas", "Gas", "7,5", "300", "10"), ("Tungku listrik", "Listrik", "1,2", "500", "5")):
        t = api.branch("add", what="Teknologi", name=n, process="Peleburan", output="Kaca")["key"]
        api.edit(t, BASE, [dict(id=api.add_item(t, BASE, "pemakaian", use)["row"], col="nilai", v=amount)])
        put(api, t, BASE, ("Teknologi", n, "investasi"), "nilai", capex)
        put(api, t, BASE, ("Teknologi", n, "biaya operasi"), "nilai", opex)
    api.scenario("tambah", "Karbon", parent="Acuan")
    put(api, "proyek", "Karbon", ("Proyek", "", "harga karbon"), "nilai", "250")
    calc(api)
    return api


@pytest.fixture(scope="module")
def contoh(tmp_path_factory):
    """Contoh semen yang sudah dihitung; hanya untuk uji yang tidak mengubahnya."""
    mp = pytest.MonkeyPatch()
    d = tmp_path_factory.mktemp("contoh")
    mp.setenv("DIVO_DATA", str(d / "data")), mp.setenv("DIVO_PROYEK", str(d)), mp.setenv("DIVO_TANPA_DIALOG", "1")
    a = Api(Session())
    a.example()
    calc(a)
    yield a
    a.s.stopped.set()
    mp.undo()


def view(api, what, **c):
    r = api.view(what, c)["result"]
    assert not r["empty"]
    return r


def models(api):
    return {r.scenario: an.model(r) for r in api.s._latest()}


def rows(t):
    names = [c[0] for c in t["cols"]]
    return [dict(zip(names, r)) for r in t["rows"]]


# ---- H-07: kurva biaya abatement --------------------------------------------

def test_kurva_abatement_hitungan_tangan(kaca):
    # Diskonto sosial 5%: cicilan 300 x 0,080243 = 24,073 dan 500 x 0,080243 = 40,121 USD/t
    # Selisih biaya = (40,121 + 5 + 84) - (24,073 + 10 + 60) = 35,049; CO2 turun 0,42075 - 0,12 = 0,30075 -> 116,54 USD/t CO2
    d = view(kaca, "abatement", scenario="Acuan", year=2025)["data"]
    [s] = d["langkah"]
    assert d["acuan"] == {"Kaca": "Tungku gas"} and (s["langkah"], s["acuan"], s["jenis"]) == ("Tungku listrik", "Tungku gas", "teknologi")
    assert s["biaya"] == near((200 * crf(.05) + 89 - 70) / (GAS_CO2 - EL_CO2)) and s["biaya"] == pytest.approx(116.54, abs=.01)
    assert s["potensi"] == near(100 * (GAS_CO2 - EL_CO2)) and (d["satuan"], d["satuan_potensi"]) == ("USD/t CO2", "kt CO2")


def test_kurva_abatement_acuan_diskonto_dan_pilihan_langkah(kaca):
    v = view(kaca, "abatement", scenario="Acuan", year=2025, rate=.1)
    assert v["data"]["langkah"][0]["biaya"] == near((200 * crf(.1) + 19) / (GAS_CO2 - EL_CO2))
    assert any("bisa berubah bila beberapa langkah" in n for n in v["notes"])
    # Acuan dibalik: tungku gas menambah emisi, jadi tidak punya biaya abatement dan tidak digambar
    [s] = view(kaca, "abatement", scenario="Acuan", year=2025, refs={"Kaca": "Tungku listrik"})["data"]["langkah"]
    assert s["biaya"] is None and s["potensi"] == 0 and not s["dipakai"] and s["alasan"]
    [s] = view(kaca, "abatement", scenario="Acuan", year=2025, off=["Tungku listrik"])["data"]["langkah"]
    assert not s["dipakai"]


def test_setiap_langkah_lengkap_dan_berurutan(contoh):
    """Setiap langkah menampilkan biaya, potensi, dan teknologi acuannya."""
    for s in ("Acuan", "Harga karbon"):
        for y in (2025, 2030, 2040, 2050):
            v = view(contoh, "abatement", scenario=s, year=y)
            L = [x for x in v["data"]["langkah"] if x["dipakai"]]
            assert [x["biaya"] for x in L] == sorted(x["biaya"] for x in L)
            assert all(x["acuan"] and x["potensi"] > 0 for x in L) and len(v["tables"][0]["rows"]) == len(v["data"]["langkah"])
            assert [r[0] for r in v["tables"][0]["rows"]] == [str(i + 1) for i in range(len(v["data"]["langkah"]))]


# ---- R-08: biaya-manfaat ----------------------------------------------------

def test_biaya_manfaat_hitungan_tangan(kaca):
    # Di 2026 tungku gas yang sudah ada menelan 70 + 250 x 0,42075 = 175,2 USD/t, tungku listrik baru 500 x 0,11746 + 89 = 147,7 USD/t
    # (diskonto investor 10%), jadi listrik dibangun. Cicilan tungku gas tetap dibayar di kedua skenario.
    # Tambahan per tahun = 100 kt x (500 x crf 5% + 89 - 70); dinilai pada 2025: x (1/1,05 + 1/1,05^2)
    v = view(kaca, "manfaat", reference="Acuan", rate=.05)
    r = next(x for x in v["data"]["baris"] if x["skenario"] == "Karbon")
    now = 1 / 1.05 + 1 / 1.05 ** 2
    assert r["selisih"]["investasi"] == near(100 * 500 * crf(.05) * now)
    assert r["selisih"]["operasi"] == near(-500 * now) and r["selisih"]["energi_bahan"] == near(2400 * now)
    extra, avoided = 100 * (500 * crf(.05) + 19) * now, 2 * 100 * (GAS_CO2 - EL_CO2)
    assert r["tambahan"] == near(extra) and r["bersih"] == near(-extra) and r["dihindari"] == near(avoided) and r["per_ton"] == near(extra / avoided)
    assert v["data"]["satuan"] == "USD/t CO2"
    # Listrik tidak kena harga karbon Scope 2, jadi yang dibayar setelah pindah nol
    assert r["selisih"]["karbon"] == near(0)
    t = v["tables"][0]
    assert "5%" in t["title"] and "Acuan" in t["title"]
    assert [c[0].split(" (")[0] for c in t["cols"]] == ["Skenario", "Investasi", "Operasi", "Energi dan bahan", "Tambahan biaya", "Nilai kini bersih", "Emisi dihindari, kumulatif", "Biaya per ton"]


def test_biaya_manfaat_ikut_diskonto_dan_acuan(kaca):
    r = next(x for x in view(kaca, "manfaat", reference="Acuan", rate=0)["data"]["baris"] if x["skenario"] == "Karbon")
    assert r["tambahan"] == near(2 * 100 * (500 / 20 + 19))                 # tanpa diskonto, cicilan = investasi / umur
    back = next(x for x in view(kaca, "manfaat", reference="Karbon", rate=0)["data"]["baris"] if x["skenario"] == "Acuan")
    assert back["tambahan"] == near(-r["tambahan"]) and back["dihindari"] == near(-r["dihindari"]) and back["per_ton"] is None


# ---- R-06: alasan pilihan teknologi -----------------------------------------

def test_pilihan_teknologi_hitungan_tangan(kaca):
    d = view(kaca, "teknologi", scenario="Karbon", year=2026, product="Kaca")["data"]
    bars = {(b["teknologi"], b["pilihan"]): b for b in d["batang"]}
    gas, el = bars["Tungku gas", "Pabrik yang ada"], bars["Tungku listrik", "Pabrik baru"]
    assert gas["total"] == near(70 + 250 * GAS_CO2) and gas["bagian"]["Harga karbon"] == near(250 * GAS_CO2) and gas["bagian"]["Investasi"] == 0
    assert el["total"] == near(500 * crf(.1) + 89) and d["satuan"] == "USD/t"
    assert [k for k, b in bars.items() if b["dipakai"]] == [("Tungku listrik", "Pabrik baru")]
    why = {r["nama"]: r["alasan"] for r in d["baris"]}
    assert why["Tungku listrik"].startswith("Dibangun tahun ini") and why["Tungku gas"].startswith("Kapasitasnya ada tetapi tidak dijalankan")
    # Tahun berikutnya tungku listrik sudah berdiri
    d = view(kaca, "teknologi", scenario="Karbon", year=2027, product="Kaca")["data"]
    assert [(b["teknologi"], b["pilihan"]) for b in d["batang"] if b["dipakai"]] == [("Tungku listrik", "Pabrik yang ada")]


def test_jumlah_biaya_sama_dengan_bagiannya(contoh):
    """Termasuk hasil samping (panas buang), yang mengurangi biaya klinker."""
    credit = 0
    for s in ("Acuan", "Harga karbon"):
        for y in (2030, 2040, 2050):
            for k in ("Semen", "Klinker", "Listrik"):
                for b in view(contoh, "teknologi", scenario=s, year=y, product=k)["data"]["batang"]:
                    assert b["total"] == near(sum(b["bagian"].values())), (s, y, b["teknologi"])
                    credit += b["bagian"].get("Hasil samping", 0) < -1e-6
    assert credit


def test_tabel_tidak_pernah_menulis_nol_negatif():
    assert str(views.table("A", ["x"], [[-0.0]])["rows"][0][0]) == "0.0"


def test_batas_yang_aktif_terlihat(contoh):
    v = view(contoh, "teknologi", scenario="Harga karbon", year=2050, product="Semen")
    got = {r["nama"]: r for r in v["data"]["baris"]}["Semen klinker rendah"]
    assert [(b["nama"], b["arah"]) for b in got["batas"]] == [("Pangsa semen klinker rendah", "maksimum")]
    assert "Pangsa semen klinker rendah" in rows(v["tables"][0])[1]["Batas yang mentok"] and "Pangsa semen klinker rendah" in got["alasan"]


def test_biaya_rata_rata_dan_emisi_menjelaskan_seluruh_model(contoh):
    """Permintaan x biaya rata-rata = biaya sistem, dan permintaan x CO2 per produk = Scope 1 dan 2."""
    for s, m in models(contoh).items():
        for y in (2025, 2035, 2050):
            c = an.Costs(m, y, firm=False, rate=m.p.social_discount)
            need = next(r["permintaan"] for r in m.rows("neraca", y) if r["aliran"] == "Semen")
            b, e = m.rows("biaya", y)[0], m.rows("emisi_total", y)[0]
            assert need * c.cost["Semen"] == pytest.approx(b["cicilan_sosial"] + b["operasi"] + b["energi_bahan"], rel=1e-6), (s, y)
            assert need * c.co2["Semen"] == pytest.approx(e["scope1"] + e["scope2"], rel=1e-6, abs=1e-6), (s, y)


# ---- R-03 dan R-09: neraca dan Sankey ---------------------------------------

def test_neraca_hitungan_tangan(kaca):
    v = view(kaca, "neraca", scenario="Karbon", year=2026, group="energi", detail="proses")
    got = {r["Aliran"]: r for r in rows(v["tables"][0])}
    # 100 kt x 1,2 GWh/kt = 120 GWh = 432 TJ; gas tidak dipakai lagi
    assert got["Listrik"]["Satuan"] == "TJ" and got["Listrik"]["Total masuk"] == near(432) and got["Listrik"]["Total keluar"] == near(432)
    assert "Gas" not in got or got["Gas"]["Total masuk"] == near(0)


def test_neraca_cocok_dan_sankey_sama_dengannya(contoh):
    """Total masuk = total keluar untuk setiap aliran; jumlah di Sankey sama dengan neraca; tidak ada yang hilang di simpul."""
    for s, m in models(contoh).items():
        for y in (2025, 2040, 2050):
            for group in an.groups(m):
                for detail in ("proses", "teknologi"):
                    B = an.balance(m, y, group, detail)
                    assert B and all(b.supply == pytest.approx(b.use, rel=1e-6, abs=1e-6) for b in B), (s, y, group)
                    S = an.sankey(m, y, group, detail)
                    # Semua yang masuk ke satu aliran digambar tepat sekali
                    for b in B:
                        k = 1.0 if b.unit == S["unit"] else m.to(b.flow, S["unit"])
                        if not k or b.flow in S["skipped"]:
                            continue
                        got = [x["v"] for x in S["links"] if x["flow"] == b.flow and x["b"] == f"aliran:{b.flow}"]
                        if got:
                            assert sum(got) == pytest.approx(k * b.supply, rel=1e-6, abs=1e-6), (s, y, b.flow)
                    # Setiap proses: masuk = keluar, sesudah yang hilang digambar
                    for n in S["nodes"]:
                        i, o = (sum(x["v"] for x in S["links"] if x[side] == n["id"]) for side in ("b", "a"))
                        if i and o:
                            assert i == pytest.approx(o, rel=1e-6, abs=1e-6), (s, y, n["id"])


def test_sankey_menunjukkan_yang_hilang_dan_menerima_tahun(contoh):
    a, b = (view(contoh, "sankey", scenario="Harga karbon", year=y) for y in (2025, 2050))
    assert a["choice"]["year"] == 2025 and b["choice"]["year"] == 2050 and a["data"]["links"] != b["data"]["links"]
    assert b["data"]["total"] <= b["data"]["peak"] * (1 + 1e-9)
    lost = rows(b["tables"][1])
    assert {"Kiln", "Penggilingan", "Utilitas"} <= {next(iter(r.values())) for r in lost}
    # Panas buang 498,24 TJ masuk, listrik 149,47 TJ keluar: sisanya hilang di utilitas
    want = next(x["v"] for x in b["data"]["links"] if x["b"] == "proses:Utilitas") - next(x["v"] for x in b["data"]["links"] if x["a"] == "proses:Utilitas" and x["flow"])
    assert next(list(r.values())[1] for r in lost if next(iter(r.values())) == "Utilitas") == near(want)


# ---- R-04 dan R-05: emisi dan biaya terpisah --------------------------------

def test_emisi_terpisah_menurut_jenisnya(contoh):
    q = query(contoh, measure="emisi_rinci", by="komponen", scenario="Harga karbon")
    got = {s["n"]: s["y"] for s in q["series"]}
    assert set(got) == {"Scope 1 bersih", "CO2 proses", "CO2 pembakaran fosil", "CO2 biogenik", "CO2 tertangkap", "Scope 2 (listrik dibeli)"}
    assert q["total"] is None or not q["total"]                             # jenis yang tumpang tindih tidak boleh dijumlahkan
    e = models(contoh)["Harga karbon"].tables["emisi_total"]
    for i, r in enumerate(e):
        assert got["Scope 1 bersih"][i] == near(r["scope1"]) and got["Scope 2 (listrik dibeli)"][i] == near(r["scope2"])
        assert got["CO2 tertangkap"][i] == near(r["ditangkap"]) and got["CO2 biogenik"][i] == near(r["co2_biogenik"])
        assert got["CO2 proses"][i] + got["CO2 pembakaran fosil"][i] - got["CO2 tertangkap"][i] == near(r["scope1"])


def test_biaya_terpisah_menurut_jenisnya(kaca):
    put(kaca, "objek:Teknologi/Tungku listrik", "Karbon", ("Teknologi", "Tungku listrik", "subsidi investasi"), "nilai", "20")
    put(kaca, "objek:Aliran/Listrik", "Karbon", ("Aliran", "Listrik", "pajak energi"), "nilai", "2")
    calc(kaca)
    q = query(kaca, measure="bayar", by="komponen", scenario="Karbon", first=2026, last=2026)
    got = {s["n"]: s["y"][0] for s in q["series"]}
    q = query(kaca, measure="biaya", by="komponen", scenario="Karbon", first=2026, last=2026)
    kinds = " ".join([*got, *(s["n"] for s in q["series"])]).lower()
    for word in ("investasi", "operasi", "energi", "pajak", "subsidi"):
        assert word in kinds
    # Pajak energi 120 GWh x 2 = 240 ribu USD
    assert next(v for n, v in got.items() if "pajak energi" in n.lower()) == near(240)


# ---- H-06: kalibrasi --------------------------------------------------------

def test_kalibrasi_membuat_tahun_dasar_cocok(kaca):
    # Model 750 TJ, statistik 700 TJ: selisih +50 (7,14%), faktor 700/750 = 93,33%
    kaca.calibrate("statistik", "Gas", "700", "Acuan")
    kaca.calibrate("statistik", "Emisi Scope 1", "40", "Acuan")
    v = view(kaca, "kalibrasi", scenario="Acuan")
    got = {r["nama"]: r for r in v["data"]["baris"]}
    assert (got["Gas"]["model"], got["Gas"]["selisih"], got["Gas"]["persen"], got["Gas"]["usulan"]) == (near(750), near(50), near(100 * 50 / 700), near(700 / 750))
    assert got["Emisi Scope 1"]["selisih"] == near(100 * GAS_CO2 - 40) and "Kaca" not in got
    assert not v["stale"], "mengisi statistik tidak mengubah hasil"
    kaca.calibrate("terapkan", "Gas", scenario="Acuan")
    assert view(kaca, "kalibrasi", scenario="Acuan")["stale"]
    calc(kaca)
    got = {r["nama"]: r for r in view(kaca, "kalibrasi", scenario="Acuan")["data"]["baris"]}
    assert got["Gas"]["model"] == near(700) and got["Gas"]["selisih"] == near(0) and got["Gas"]["faktor"] == near(700 / 750)
    assert got["Gas"]["usulan"] == near(700 / 750), "faktor yang sudah tepat tidak diusulkan berubah lagi"
    kaca.calibrate("lepas", scenario="Acuan")
    calc(kaca)
    assert next(r for r in view(kaca, "kalibrasi", scenario="Acuan")["data"]["baris"] if r["nama"] == "Gas")["model"] == near(750)
    with pytest.raises(EditError):
        kaca.calibrate("lepas", scenario="Acuan")


# ---- U-07: variabel sendiri -------------------------------------------------

def test_variabel_sendiri_tampil_tanpa_memengaruhi_hitungan(kaca):
    kaca.variable("tambah", "Intensitas", formula="[Emisi Scope 1] / [Produksi Kaca]", unit="t CO2/t")
    assert not kaca.s.state()["stale"], "variabel sendiri tidak membuat hasil usang"
    q = query(kaca, measure="var:Intensitas", by="skenario")
    got = {s["n"]: s["y"] for s in q["series"]}
    assert got["Acuan"] == [near(GAS_CO2)] * 3 and got["Karbon"] == [near(GAS_CO2), near(0), near(0)] and q["unit"] == "t CO2/t"
    kaca.variable("tambah", "Persen", formula="100 * [Intensitas]", unit="%")
    x = kaca.extract(keys=["sendiri/Persen"], scenarios=["Acuan"], first=2025, last=2025)
    assert x["tables"][0]["rows"] == [["Acuan", "Variabel sendiri", "Persen", "", "", "%", near(100 * GAS_CO2)]]
    kaca.variable("ubah", "Intensitas", new="Intensitas emisi", formula="[Emisi Scope 1] / [Produksi Kaca]")
    assert next(v for v in kaca.s.book.variables if v.name == "Persen").formula == "100 * [Intensitas emisi]"
    kaca.branch("rename", "objek:Aliran/Kaca", name="Kaca lembaran")
    assert "[Produksi Kaca lembaran]" in kaca.s.book.variables[0].formula
    with pytest.raises(EditError, match="masih dipakai"):
        kaca.variable("hapus", "Intensitas emisi")


@pytest.mark.parametrize("formula", ["", "[Tidak ada]", "[Emisi Scope 1] /", "[A]", "__import__('os')", "[Emisi Scope 1].real"])
def test_rumus_variabel_yang_salah_ditolak_tanpa_bekas(kaca, formula):
    was = data(kaca)
    with pytest.raises(EditError):
        kaca.variable("tambah", "A", formula=formula)
    assert data(kaca) == was


def test_rumus_yang_berputar_ditolak(kaca):
    kaca.variable("tambah", "A", formula="1")
    kaca.variable("tambah", "B", formula="[A] + 1")
    with pytest.raises(EditError, match="dirinya sendiri"):
        kaca.variable("ubah", "A", formula="[B] * 2")
    assert kaca.s.book.variables[0].formula == "1"


def test_variabel_yang_dibagi_nol_diberi_tahu(kaca):
    kaca.variable("tambah", "Aneh", formula="1 / [Emisi Scope 1]")
    r = kaca.view("grafik", dict(measure="var:Aneh", by="skenario"))["result"]
    assert not any(isinstance(y, float) and y != y or y in (float("inf"),) for s in r["data"]["series"] for y in s["y"])
    json.dumps(r, allow_nan=False)


# ---- U-05: ukuran, pecahan, satuan ------------------------------------------

def test_satuan_dan_pecahan_bisa_dipilih(kaca):
    base = query(kaca, measure="energi", by="aliran", scenario="Acuan")
    other = query(kaca, measure="energi", by="aliran", scenario="Acuan", unit="GWh")
    assert base["unit"] == "TJ" and other["unit"] == "GWh" and other["series"][0]["y"][0] == near(750 / 3.6)
    o = kaca.view("grafik", dict(measure="energi"))["result"]["options"]
    assert "GWh" in [x if isinstance(x, str) else x[0] for x in o["unit"]] and {"aliran", "proses", "teknologi", "skenario"} <= {x[0] for x in o["by"]}


# ---- U-06: dasbor -----------------------------------------------------------

def test_dasbor_disusun_disimpan_dan_dibuka_lagi(kaca, api):
    for n, w in (("A", 1), ("B", 2), ("C", 3)):
        kaca.board("tambah", what="grafik", choice=dict(measure="energi", scenario="Acuan"), title=n, width=w, height=300)
    kaca.board("pindah", 2, to=0)
    kaca.board("ubah", 1, width=9, height=5, title="A baru")
    names = lambda: [(t["title"], t["width"], t["height"]) for t in api.s.state()["board"]]
    assert names() == [("C", 3, 300), ("A baru", 3, 160), ("B", 2, 300)]
    assert not api.s.state()["stale"], "menyusun dasbor tidak membuat hasil usang"
    path = kaca.save("dasbor")["path"]
    kaca.board("hapus", 0)
    kaca.undo()
    assert len(names()) == 3
    kaca.close(), kaca.open(path)
    assert names() == [("C", 3, 300), ("A baru", 3, 160), ("B", 2, 300)]
    assert view(api, "grafik", **api.s.state()["board"][0]["choice"])["data"]["series"]


def test_dasbor_ikut_berganti_nama_dan_lolos_lewat_excel(kaca):
    kaca.variable("tambah", "V", formula="[Emisi Scope 1]")
    kaca.board("tambah", what="abatement", choice=dict(scenario="Karbon", refs={"Kaca": "Tungku gas"}))
    kaca.board("tambah", what="grafik", choice=dict(measure="var:V", by="skenario", scenarios=["Acuan", "Karbon"], filters={}))
    kaca.board("tambah", what="teknologi", choice=dict(scenario="Acuan", product="Kaca"))
    kaca.scenario("nama", "Karbon", new="Pajak")
    kaca.branch("rename", "objek:Teknologi/Tungku gas", name="Tungku lama")
    kaca.branch("rename", "objek:Aliran/Kaca", name="Botol")
    kaca.variable("ubah", "V", new="W", formula="[Emisi Scope 1]")
    a, b, c = (t["choice"] for t in kaca.s.book.board)
    assert c == dict(scenario="Acuan", product="Botol")
    assert a["scenario"] == "Pajak" and a["refs"] == {"Botol": "Tungku lama"} and b["measure"] == "var:W" and b["scenarios"] == ["Acuan", "Pajak"]
    from divo.sheet import read_workbook, write_workbook
    f = Path(kaca.save("x")["path"]).with_suffix(".xlsx")
    write_workbook(kaca.s.book, f)
    got = read_workbook(f)
    got = got[0] if isinstance(got, tuple) else getattr(got, "book", got)
    assert got.board == kaca.s.book.board and got.variables == kaca.s.book.variables


# ---- D-08: diagram ----------------------------------------------------------

def test_diagram_menunjukkan_rantai_dan_membuka_data(contoh):
    d = contoh.diagram("Acuan")
    assert {p["n"] for p in d["procs"]} == {"Kiln", "Penggilingan", "Utilitas"}
    t = {t["n"]: t for p in d["procs"] for t in p["techs"]}
    assert set(t["Kiln lama"]["uses"]) == {"Batu bara", "Biomassa", "Listrik", "Batu kapur"} and set(t["Kiln lama"]["makes"]) == {"Klinker", "Panas buang"}
    assert t["Pembangkit panas buang"]["uses"] == ["Panas buang"] and t["Pembangkit panas buang"]["makes"] == ["Listrik"]
    for k in [x["k"] for x in t.values()] + [f["k"] for f in d["flows"]] + [p["k"] for p in d["procs"]]:
        assert contoh.table(k, "Acuan")["table"]["rows"], k


# ---- F-04: ekstrak data -----------------------------------------------------

def test_ekstrak_masukan_dan_hasil(kaca, tmp_path):
    pick = dict(keys=["masukan/Aliran/harga", "hasil/energi"], scenarios=[BASE, "Karbon"], first=2025, last=2027)
    t = kaca.extract(**pick)["tables"][0]
    got = {(r[0], r[2], r[3]): r[6:] for r in t["rows"]}
    assert [c[0] for c in t["cols"]][-3:] == ["2025", "2026", "2027"]
    assert got[BASE, "Harga", "Gas"] == [8, 8, 8]
    assert [x or 0 for x in got["Karbon", "Pemakaian energi", "Tungku gas"]] == [near(750), near(0), near(0)]
    assert [x or 0 for x in got["Karbon", "Pemakaian energi", "Tungku listrik"]] == [near(0), near(432), near(432)]
    long = kaca.extract(**pick, layout="menurun")["tables"][0]
    assert [c[0] for c in long["cols"]][-2:] == ["Tahun", "Nilai"] and [BASE, "Masukan", "Harga", "Listrik", "", t["rows"][1][5], 2026, 70] in long["rows"]
    f = kaca.save_extract(str(tmp_path / "e.xlsx"), **pick)["path"]
    ws = load_workbook(f)["Data"]
    assert [c.value for c in ws[1]] == [c[0] for c in t["cols"]] and ws.max_row == len(t["rows"]) + 1
    f = kaca.save_extract(str(tmp_path / "e.csv"), **pick)["path"]
    text = open(f, encoding="utf-8-sig").read()
    assert "Karbon;Hasil;Pemakaian energi;Tungku listrik" in text
    with pytest.raises(FileExistsError):
        kaca.save_extract(str(tmp_path / "e.csv"), **pick)


def test_ekstrak_memakai_satuan_di_layar_dan_menyebut_rumus_yang_gagal(kaca):
    put(kaca, "objek:Teknologi/Tungku gas", BASE, ("Teknologi", "Tungku gas", "subsidi investasi"), "nilai", "20")
    x = kaca.extract(keys=["masukan/Teknologi/subsidi investasi"], scenarios=[BASE], first=2025, last=2025)
    assert x["tables"][0]["rows"] == [[BASE, "Masukan", "Subsidi investasi", "Tungku gas", "", "%", 20]]
    kaca.variable("tambah", "Gas saja", formula="[Pemakaian Gas]")
    kaca.s.book.variables[0].formula = "[Pemakaian Udara]"
    x = kaca.extract(keys=["sendiri/Gas saja"], scenarios=["Acuan"])
    assert any("Pemakaian Udara" in n for n in x["notes"])


def test_ekstrak_menyebut_skenario_yang_belum_dihitung(kaca):
    kaca.scenario("tambah", "Baru", parent="Acuan")
    x = kaca.extract(keys=["hasil/energi"], scenarios=["Baru"])
    assert x["rows"] == 0 and any("Baru belum dihitung" in n for n in x["notes"])


# ---- R-07: ekspor hasil -----------------------------------------------------

@pytest.mark.parametrize("what", ["grafik", "neraca", "sankey", "manfaat", "abatement", "teknologi", "kalibrasi"])
def test_setiap_tampilan_diekspor_dengan_nama_skenario(contoh, tmp_path, what):
    f = contoh.save_view(str(tmp_path / f"{what}.xlsx"), what, dict(scenario="Harga karbon", kind="batang"))["path"]
    wb = load_workbook(f)
    text = " ".join(str(c) for ws in wb for r in ws.iter_rows(values_only=True) for c in r if c is not None)
    assert "Harga karbon" in text and "Contoh semen kecil" in text and (len(wb.worksheets[0]._charts) == 1) == (what == "grafik")
    f = contoh.save_view(str(tmp_path / f"{what}.csv"), what, dict(scenario="Harga karbon"))["path"]
    assert "Harga karbon" in open(f, encoding="utf-8-sig").read()


def png(w=4, h=2):
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress((b"\0" + b"\x80" * 3 * w) * h)) + chunk(b"IEND", b"")


def test_gambar_disimpan_dan_yang_bukan_gambar_ditolak(kaca, tmp_path):
    import base64
    url = "data:image/png;base64," + base64.b64encode(png()).decode()
    f = kaca.save_image(str(tmp_path / "a.png"), url)["path"]
    assert open(f, "rb").read() == png()
    f = kaca.save_image(str(tmp_path / "a.svg"), "<svg xmlns='http://www.w3.org/2000/svg'/>")["path"]
    assert f.endswith("a.svg")
    for bad in ("halo", "data:image/png;base64,aGFsbw==", ""):
        with pytest.raises(EditError):
            kaca.save_image(str(tmp_path / "b.png"), bad)
    kaca.open_file(f)
    with pytest.raises(EditError):
        kaca.open_file(__file__)                                            # hanya berkas yang baru ditulis Divo


# ---- F-05: laporan ----------------------------------------------------------

def test_isi_laporan_lengkap(contoh):
    blocks = contoh.s.compose("Judul", "Penyusun", ["Acuan", "Harga karbon"], None)
    kinds = [b["t"] for b in blocks]
    heads = [b["text"] for b in blocks if b["t"] == "h1"]
    assert kinds.count("gambar") >= 8 and kinds.count("tabel") >= 3 and "Skenario dan sumber data" in heads
    sources = next(b["table"] for b in blocks if b["t"] == "tabel" and b["table"]["cols"][0][0] == "Sumber")
    assert any("IPCC" in r[0] for r in sources["rows"])
    json.dumps(blocks, allow_nan=False)


def test_word_sah_dan_aman_dari_nama_aneh(tmp_path):
    t = views.table("A & <B>", [("Nama", "text"), "Nilai"], [["x < y & \"z\"\x0b", -0.0], ["b", 1234.5]], bold=[1])
    blocks = [dict(t="judul", text="J & K", sub=["a"]), dict(t="h1", text="H"), dict(t="p", text="<p>"), dict(t="tabel", table=t),
              dict(t="gambar", view=dict(title="G", sub="S & T"), tables=[t], notes=["n"])]
    f = tmp_path / "a.docx"
    report.docx(f, blocks, {4: png()}, ",", "kaki & <kaki>")
    with zipfile.ZipFile(f) as z:
        assert z.testzip() is None
        for n in z.namelist():
            if n.endswith((".xml", ".rels")):
                minidom.parseString(z.read(n))
        doc = z.read("word/document.xml").decode()
        assert z.read("word/media/gambar1.png") == png()
    assert "1.234,5" in doc and "x &lt; y &amp;" in doc and "<w:t xml:space=\"preserve\">0</w:t>" in doc and doc.count("<w:tbl>") == 2
    assert sum(map(int, re.findall(r'<w:gridCol w:w="(\d+)"', doc))) == pytest.approx(2 * report.PAGE, abs=4)


@pytest.fixture
def app():
    a = server.App()
    threading.Thread(target=a.serve_forever, kwargs=dict(poll_interval=0.05), daemon=True).start()
    yield a
    a.finish()
    a.server_close()


needs_browser = pytest.mark.skipif(not report.browsers(), reason="Edge atau Chrome tidak ada")


@needs_browser
def test_satu_perintah_menghasilkan_pdf_dan_word(app, tmp_path, capsys):
    app.api.example()
    calc(app.api, ["Acuan", "Harga karbon"])
    app.api.board("tambah", what="sankey", choice=dict(scenario="Harga karbon", year=2040), title="Sankey saya", width=3)
    out = app.api.report(str(tmp_path / "l.pdf"), title="Laporan uji", scenarios=["Acuan", "Harga karbon"])
    pdf = open(out["pdf"], "rb").read()
    assert pdf.startswith(b"%PDF") and pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page/") + len(re.findall(rb"/Type\s*/Page\b", pdf)) >= 5
    with zipfile.ZipFile(out["word"]) as z:
        pics = [n for n in z.namelist() if n.startswith("word/media/")]
        doc = z.read("word/document.xml").decode()
        assert len(pics) >= 8 and all(len(z.read(n)) > 3000 for n in pics)      # gambarnya berisi, bukan kosong
    assert "Sankey saya" in doc and "Laporan uji" in doc
    assert not app.api._reports, "alamat laporan hanya berlaku sekali"
    with pytest.raises(FileExistsError):
        app.api.report(str(tmp_path / "l.pdf"))


@needs_browser
def test_laporan_dari_terminal(kaca, tmp_path, capsys):
    path = kaca.save(str(tmp_path / "kaca.divo"))["path"]
    assert main(["laporan", path]) == 0
    assert "kaca.pdf dan kaca.docx" in capsys.readouterr().out and (tmp_path / "kaca.docx").stat().st_size > 10000
    assert main(["laporan", path]) == 2 and "--timpa" in capsys.readouterr().err
    assert main(["laporan", path, "--timpa"]) == 0


def test_laporan_tanpa_hasil_ditolak(api, tmp_path):
    api.new(name="Kosong")
    with pytest.raises((EditError, FileError)):
        api.report(str(tmp_path / "k.pdf"))
    assert not (tmp_path / "k.pdf").exists()


# ---- Semua tampilan ---------------------------------------------------------

@pytest.mark.parametrize("what", list(views.NAMES))
def test_semua_tampilan_aman(contoh, what):
    """Pilihan yang tidak dikenal, skenario yang hilang, dan semua tahun tidak pernah membuat layar gagal."""
    for s in ("Acuan", "Rencana analis", "Target terlalu ketat", "Tidak ada"):
        for y in (2025, 2037, 2050, 1900, "abc", None):
            r = contoh.view(what, dict(scenario=s, year=y, group="salah", product="salah", refs={"x": "y"}, off=["z"], filters={"proses": "zzz"}))["result"]
            json.dumps(r, allow_nan=False)
            assert r["tables"] or r["empty"]


@pytest.mark.parametrize("what", list(views.NAMES))
def test_tampilan_tanpa_hasil(api, what):
    api.new(name="Kosong")
    assert api.view(what)["result"]["empty"]
