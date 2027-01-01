"""v2.0 tahap 6: banyak pabrik (D6-1 sampai D6-4).

Model kecil: 100 kt produk per pabrik, 3 GJ per ton. Kiln batu bara (sudah ada) melepas 28,5 kt CO2, kiln gas 16,8 kt.
Gas seharga 8 USD/GJ membuat penurunan emisinya mahal; di pabrik B yang gasnya 4 USD/GJ jauh lebih murah.
"""
import json

import pytest
from openpyxl import load_workbook

from divo import __main__ as cli
from divo import lct, plants, sheet, store
from divo.app import objects
from divo.app.server import Api
from divo.app.session import Session
from divo.book import BASE, PERIOD, Book, FlowInfo, LimitInfo, TechInfo, View
from divo.examples import EXAMPLES, example
from divo.model import DataError
from divo.review import write_review
from divo.run import TABLES
from divo.schema import FLOW, LIMIT, PROJECT, TECH, Addr

P, COAL, GAS, GRID = "Produk", "Batu bara", "Gas", "Listrik"
OLD, NEW = "Kiln batu bara", "Kiln gas"


def small(demand=100, gas=8):
    b = Book("Uji pabrik", first_year=2020, base_year=2025, start_year=2026, end_year=2028)
    b.flows = [FlowInfo(P, "produk", "kt"), FlowInfo(COAL, "energi", "TJ"), FlowInfo(GAS, "energi", "TJ")]
    b.techs = [TechInfo(OLD, "Pembakaran", P), TechInfo(NEW, "Pembakaran", P)]
    b.set((FLOW, P, "permintaan"), demand, "kt")
    b.set((FLOW, COAL, "harga"), 3, "USD/GJ")
    b.set((FLOW, GAS, "harga"), gas, "USD/GJ")
    b.set((FLOW, COAL, "faktor emisi fosil"), 0.095, "t CO2/GJ")
    b.set((FLOW, GAS, "faktor emisi fosil"), 0.056, "t CO2/GJ")
    b.set((TECH, OLD, "pemakaian", COAL), 3, "GJ/t")
    b.set((TECH, NEW, "pemakaian", GAS), 3, "GJ/t")
    b.set((TECH, NEW, "investasi"), 100, "USD/t")
    b.set((TECH, OLD, "kapasitas awal", "2020"), 150, "kt")
    return b


def two(**b_data):
    b = small()
    plants.add(b, "B", first="A")
    for var, value in b_data.items():
        if var == "gas":
            b.set((FLOW, GAS, "harga"), value, "USD/GJ", scenario=plants.layer(BASE, "B"))
        else:
            b.set((FLOW, P, "permintaan"), value, "kt", scenario=plants.layer(BASE, "B"))
    return b


def limit(b, value, joint, name="Batas CO2", kind="emisi", **kw):
    b.limits.append(LimitInfo(name, kind, joint=joint, **kw))
    b.set((LIMIT, name, "maksimum"), value if kind == "anggaran karbon" else {2025: 1000, 2026: value}, "kt CO2")
    return b


def emissions(r, year=2027):
    return r.series("emisi_total", "scope1")[year]


def sums(r):
    """{(tabel, kolom, tahun): jumlah} semua angka hasil."""
    out = {}
    for t in TABLES:
        for row in r.tables[t]:
            for k, v in row.items():
                if isinstance(v, float):
                    out[t, k, row["tahun"]] = out.get((t, k, row["tahun"]), 0.0) + v
    return out


# ---- Data -------------------------------------------------------------------

def test_proyek_satu_pabrik_tidak_berubah_bentuknya():
    b = small()
    assert "plants" not in store.to_dict(b)["info"] and store.format_needed(b) == store.FORMAT
    assert b.run(BASE).plants == {}


def test_pabrik_berikutnya_hanya_menyimpan_bedanya():
    b = two(demand=60)
    assert b.plants == ["A", "B"] and len(b.cells[plants.layer(BASE, "B")]) == 1
    one = b.for_plant("B")
    assert one.plants == [] and one.find(BASE, (FLOW, P, "permintaan"))[0].number == 60
    assert one.find(BASE, (FLOW, COAL, "harga"))[0].number == 3                # ikut pabrik pertama
    assert b.for_plant("A").find(BASE, (FLOW, P, "permintaan"))[0].number == 100
    assert b.find(BASE, (FLOW, P, "permintaan"))[0].number == 100


def test_urutan_baca_skenario_dulu_baru_data_dasar_pabrik():
    """Di setiap skenario isian pabrik itu dulu, lalu pabrik pertama, baru skenario induknya."""
    b = two(demand=60)
    b.add_scenario("Naik")
    b.set((FLOW, P, "permintaan"), 120, "kt", scenario="Naik")
    assert b.for_plant("B").find("Naik", (FLOW, P, "permintaan"))[0].number == 120
    said = [str(p) for p in b.check("Naik") if p.level == "periksa"]
    assert any("'B'" in x and "Naik" in x for x in said), said
    b.set((FLOW, P, "permintaan"), 90, "kt", scenario=plants.layer("Naik", "B"))
    assert b.for_plant("B").find("Naik", (FLOW, P, "permintaan"))[0].number == 90


def test_kapasitas_awal_diganti_satu_keluarga():
    b = two()
    b.set((TECH, OLD, "kapasitas awal", "2018"), 110, "kt", scenario=plants.layer(BASE, "B"))
    got = [a.item for a in b.for_plant("B").cells[BASE] if a.var == "kapasitas awal"]
    assert got == ["2018"]


def test_ganti_nama_dan_hapus_teknologi_ikut_lapisan_pabrik():
    b = two()
    b.set((TECH, NEW, "investasi"), 50, "USD/t", scenario=plants.layer(BASE, "B"))
    objects.rename(b, objects.key("Teknologi", NEW), "Kiln bersih")
    assert [a.name for a in b.cells[plants.layer(BASE, "B")]] == ["Kiln bersih"]
    objects.delete(b, objects.key("Teknologi", "Kiln bersih"))
    assert not b.cells.get(plants.layer(BASE, "B"))


def test_skenario_diganti_nama_disalin_dan_dihapus_beserta_lapisannya():
    b = two()
    b.add_scenario("Acuan")
    b.set((FLOW, P, "permintaan"), 90, "kt", scenario=plants.layer("Acuan", "B"))
    objects.scenario(b, "nama", "Acuan", new="Dasar")
    assert plants.layer("Dasar", "B") in b.cells and plants.layer("Acuan", "B") not in b.cells
    copy = objects.scenario(b, "salin", "Dasar")
    assert b.cells[plants.layer(copy, "B")]
    objects.scenario(b, "hapus", copy)
    assert plants.layer(copy, "B") not in b.cells


def test_ganti_nama_dan_hapus_pabrik():
    b = two(demand=60)
    plants.add(b, "C")
    plants.rename(b, "B", "Tuban")
    assert b.plants == ["A", "Tuban", "C"] and plants.layer(BASE, "Tuban") in b.cells
    with pytest.raises(DataError, match="pertama"):
        plants.remove(b, "A")
    with pytest.raises(DataError, match="sudah ada"):
        plants.rename(b, "C", "a")
    plants.remove(b, "Tuban")
    assert b.plants == ["A", "C"] and plants.layer(BASE, "Tuban") not in b.cells
    plants.remove(b, "C")
    assert b.plants == [] and list(b.cells) == [BASE]


def test_disimpan_dengan_format_8_dan_salinan_asli(tmp_path):
    path = tmp_path / "p.divo"
    store.save(small(), path)
    b = two(demand=60)
    spare = store.save(b, path)
    assert store.format_of(path) == store.FORMAT_PLANTS == 8 and spare and store.format_of(spare) == 6
    assert store.same(store.load(path), b)


def test_sidik_jari_berubah_bila_data_pabrik_lain_berubah():
    b = two()
    before = store.fingerprint(b, BASE)
    b.set((FLOW, P, "permintaan"), 60, "kt", scenario=plants.layer(BASE, "B"))
    assert store.fingerprint(b, BASE) != before


# ---- Hitung -----------------------------------------------------------------

def test_dua_pabrik_kembar_tepat_dua_kali_satu_pabrik():
    one, both = small().run(BASE), two().run(BASE)
    assert sorted(both.plants) == ["A", "B"]
    for name in "AB":
        assert both.plants[name].tables == one.tables
    assert sums(both) == {k: 2 * v for k, v in sums(one).items()}


def test_tiap_pabrik_sama_dengan_proyek_satu_pabrik():
    got = two(demand=60).run(BASE)
    assert got.plants["B"].tables == small(demand=60).run(BASE).tables
    assert got.plants["A"].tables == small().run(BASE).tables
    assert emissions(got) == pytest.approx(28.5 + 0.6 * 28.5)
    assert got.series("neraca", "permintaan", aliran=P)[2027] == pytest.approx(160)


def test_batas_tiap_pabrik_berlaku_di_masing_masing():
    r = limit(two(gas=4), 24.5, joint=False).run(BASE)
    assert [emissions(r.plants[n]) for n in "AB"] == pytest.approx([24.5, 24.5])


def test_batas_gabungan_jatuh_ke_pabrik_yang_lebih_murah():
    r = limit(two(gas=4), 49, joint=True).run(BASE)
    assert not r.violations
    assert [emissions(r.plants[n]) for n in "AB"] == pytest.approx([28.5, 20.5])
    assert emissions(r) == pytest.approx(49)
    assert r.plants["B"].series("aktivitas", "aktivitas", teknologi=NEW)[2027] == pytest.approx(8 / 0.117, rel=1e-6)
    assert not r.plants["A"].series("aktivitas", "aktivitas", teknologi=NEW)[2027]


def test_anggaran_karbon_gabungan_di_optimasi_seluruh_periode():
    b = limit(two(gas=4), 4 * 57 - 24, joint=True, name="Anggaran", kind="anggaran karbon")        # 2025-2028, turun 24 kt
    b.add_scenario("S")
    b.scenario("S").horizon = PERIOD
    r = b.run("S")
    assert not r.violations
    assert sum(r.series("emisi_total", "scope1").values()) == pytest.approx(204)
    assert sum(r.plants["A"].series("emisi_total", "scope1").values()) == pytest.approx(4 * 28.5)


def test_batas_scope2_per_pabrik_di_dalam_model_gabungan():
    b = small()
    b.flows.append(FlowInfo(GRID, "energi", "GWh"))
    b.set((FLOW, GRID, "harga"), 50, "USD/MWh")
    b.set((FLOW, GRID, "faktor emisi Scope 2"), 0.8, "t CO2/MWh")
    for t in (OLD, NEW):
        b.set((TECH, t, "pemakaian", GRID), 0.1, "MWh/t")                  # 8 kt Scope 2 per pabrik
    plants.add(b, "B", first="A")
    limit(b, 1000, joint=True, name="Longgar")                              # memaksa satu model gabungan
    limit(b, 36.5 - 4, joint=False, scope2=True)
    r = b.run(BASE)
    assert not r.violations
    assert [emissions(r.plants[n]) for n in "AB"] == pytest.approx([24.5, 24.5])


def test_harga_karbon_per_pabrik():
    for joint in (False, True):
        b = two(gas=4)
        b.set((PROJECT, "", "harga karbon"), 200, "USD/t CO2", scenario=plants.layer(BASE, "B"))
        if joint:
            limit(b, 1000, joint=True)
        r = b.run(BASE)
        assert [emissions(r.plants[n]) for n in "AB"] == pytest.approx([28.5, 16.8]), joint
        assert r.plants["A"].series("biaya", "pajak_karbon")[2027] == 0
        assert r.plants["B"].series("biaya", "pajak_karbon")[2027] == pytest.approx(200 * 16.8)


def test_batas_gabungan_tidak_tercapai_disebut_dengan_nama_pabriknya():
    r = limit(two(), 10, joint=True).run(BASE)
    assert r.violations and any("Batas CO2" in v["batas"] for v in r.violations)


def test_masalah_data_menyebut_pabriknya():
    b = two()
    b.set((FLOW, GAS, "harga"), -1, "USD/GJ", scenario=plants.layer(BASE, "B"))
    wrong = [str(p) for p in b.check(BASE) if p.level == "salah"]
    assert wrong and all("B:" in x for x in wrong), wrong
    with pytest.raises(DataError, match="B:"):
        b.run(BASE)


def test_perubahan_uji_sensitivitas_kena_semua_pabrik():
    def double(p):
        next(f for f in p.flows if f.name == P).demand = 120.0
    r = two(demand=60).run(BASE, change=double)
    assert [r.plants[n].series("neraca", "permintaan", aliran=P)[2027] for n in "AB"] == [120, 120]


def test_perhitungan_tersimpan_bisa_dihitung_ulang():
    b = limit(two(gas=4), 49, joint=True)
    _, run = store.calculate(b, BASE)
    assert sorted(run.result["plants"]) == ["A", "B"]
    assert store.recompute(run)["sama"]


# ---- Contoh yang ada, dijadikan dua pabrik kembar ---------------------------

def kembar(key, joint):
    b = example(key)
    plants.add(b, "B", first="A")
    if joint:
        b.limits.append(LimitInfo("Gabungan longgar", "emisi", joint=True))
        b.set((LIMIT, "Gabungan longgar", "maksimum"), 1e9, "kt CO2")         # tidak pernah mengikat
    return b


@pytest.mark.parametrize("key", list(EXAMPLES))
def test_contoh_kembar_dua_kali_dihitung_sendiri_maupun_gabungan(key):
    """Model gabungan mengganti semua nama; hasil yang berbeda berarti ada nama yang tertinggal."""
    one = example(key)
    apart, together = kembar(key, False), kembar(key, True)
    for s in [BASE, *(x.name for x in one.scenarios)]:
        single = sums(one.run(s))
        twice = {k: pytest.approx(2 * v, rel=1e-6, abs=1e-5) for k, v in single.items() if k[0] in ("emisi_total", "biaya")}
        for b in (apart, together):
            got = sums(b.run(s))
            assert {k: got.get(k, 0.0) for k in twice} == twice, (key, s, b is together)


@pytest.mark.parametrize("joint", [False, True])
def test_salinan_hasil_optimasi_menghitung_sama_di_tiap_pabrik(joint):
    b = limit(two(gas=4), 49, joint=joint)
    r = b.run(BASE)
    b.copy_result(r, "Salinan")
    again = b.run("Salinan")
    assert not again.violations
    for n in "AB":
        assert again.plants[n].series("emisi_total", "scope1") == pytest.approx(r.plants[n].series("emisi_total", "scope1"))


# ---- Aplikasi ---------------------------------------------------------------

def app(contoh="semen", pabrik=True):
    api = Api(Session())
    api.s.settings.data["bahasa"] = "id"
    api.s.example(contoh)
    if pabrik:
        api.plant("tambah", "Tuban", first="Gresik")
    return api


def row(api, branch, var, scenario=BASE, item=""):
    want = [r for r in api.table(branch, scenario, var)["table"]["rows"] if json.loads(r["id"])[2] == var and (not item or item in r["id"])]
    return want[0]


def hitung(api):
    api.run()
    api.s.wait(90)


def test_isian_pabrik_kedua_tersimpan_sebagai_bedanya():
    api = app()
    klinker = "objek:Aliran/Semen"
    r = row(api, klinker, "permintaan")
    api.plant("pilih", "Tuban")
    assert api.s.state()["plant"] == "Tuban"
    api.edit(klinker, BASE, [dict(id=r["id"], col="2030", v="999")])
    b = api.s.book
    assert list(b.cells) and len(b.cells[plants.layer(BASE, "Tuban")]) == 1
    assert row(api, klinker, "permintaan")["c"]["2030"][0] == 999 and row(api, klinker, "permintaan")["khusus"]
    api.plant("pilih", "")
    head = row(api, klinker, "permintaan")
    assert head["c"]["2030"][0] == r["c"]["2030"][0] and head["beda"] == ["Tuban"]
    api.plant("pilih", "Tuban")
    api.plant("ikut", id=r["id"])
    assert plants.layer(BASE, "Tuban") not in api.s.book.cells
    api.undo()
    assert api.s.book.cells[plants.layer(BASE, "Tuban")]


def test_hasil_total_per_pabrik_dan_pilihan_yang_butuh_satu_pabrik():
    api = app()
    hitung(api)
    total = api.view("grafik", dict(by="pabrik"))["result"]["data"]
    assert [s["n"] for s in total["series"]] == ["Gresik", "Tuban"]
    one = api.view("grafik", dict(by="total"))["result"]["data"]
    assert sum(s["y"][-1] for s in total["series"]) == pytest.approx(one["series"][0]["y"][-1])
    assert "pabrik" in [k for k, _ in total["options"]["by"]]
    for what in ("neraca", "sankey", "manfaat", "penyebab"):
        assert not api.view(what)["result"]["empty"], what
    for what in ("abatement", "teknologi", "kalibrasi"):
        assert api.view(what)["result"]["pilih"], what
    api.plant("pilih", "Tuban")
    mine = api.view("grafik", dict(by="total"))["result"]["data"]
    assert mine["series"][0]["y"][-1] == pytest.approx(one["series"][0]["y"][-1] / 2)
    assert "pabrik" not in [k for k, _ in mine["options"]["by"]]
    for what in ("abatement", "teknologi", "kalibrasi", "neraca"):
        assert not api.view(what)["result"]["empty"], what


def test_semua_layar_isian_terbuka_pada_dua_pabrik():
    api = app()
    hitung(api)
    s = api.s.state()["scenarios"][1]["name"]
    for plant in ("", "Tuban"):
        api.plant("pilih", plant)
        for branch in ("proyek", "bagian:produk", "objek:Aliran/Semen", "acuan"):
            assert api.table(branch, s)["table"]
        assert api.stock(s)["stock"] and api.problem(s)["problem"] and api.diagram(s, "res") and api.pfd(s)
        assert api.sens_items(s) and api.slide_items(s)["daftar"] and api.keuangan(s)
        assert api.options("objek:Teknologi/Kiln lama")["flows"]


def test_batas_gabungan_diatur_dari_sifat():
    api = app()
    name = next(x.name for x in api.s.book.limits if x.type == "emisi") if any(x.type == "emisi" for x in api.s.book.limits) else None
    if name is None:
        api.branch("add", what="Batas", name="Batas CO2", type="emisi")
        name = "Batas CO2"
    props = api.table(f"objek:Batas/{name}")["props"]
    assert any(p["key"] == "joint" and p["value"] == "tiap" for p in props)
    api.branch("set", f"objek:Batas/{name}", prop="joint", value="gabungan")
    assert api.s.book.limit(name).joint
    api.plant("hapus", "Tuban")
    assert not api.s.book.plants and not api.s.book.limit(name).joint
    assert not any(p["key"] == "joint" for p in api.table(f"objek:Batas/{name}")["props"])


def test_keterangan_hasil_disebut_dengan_nama_pabriknya():
    api = app(pabrik=False)
    api.s.book.limits.append(LimitInfo("Mustahil", "emisi"))
    api.s.book.set((LIMIT, "Mustahil", "maksimum"), {2025: 1e9, 2030: 1}, "kt CO2")
    api.plant("tambah", "Tuban", first="Gresik")
    api.plant("pilih", "Tuban")
    api.edit("objek:Batas/Mustahil", BASE, [dict(id=row(api, "objek:Batas/Mustahil", "maksimum")["id"], col="2030", v="1e9")])
    hitung(api)
    said = [str(m["text"]) for h in api.s.history for m in h["pesan"]]
    assert any(x.startswith("Gresik: ") and "Mustahil" in x for x in said), said[:4]
    assert not any(x.startswith("Tuban: ") and "Mustahil" in x for x in said)


def test_salin_hasil_dan_penggeser_pada_dua_pabrik():
    api = app()
    api.plant("pilih", "Tuban")
    flow = "objek:Aliran/Batu bara"
    api.edit(flow, BASE, [dict(id=row(api, flow, "harga")["id"], col="2030", v="9")])
    s = next(x.name for x in api.s.book.scenarios if api.s.book.mode(x.name) != "akuntansi")
    have = {x["key"] for x in api.slide_items(s)["daftar"]}
    key = "harga:Batu bara"
    assert key in have
    price = lambda n: View(api.s.book.for_plant(n), s).series(Addr(FLOW, "Batu bara", "harga"))[2030]
    before = {n: price(n) for n in api.s.book.plants}
    api.slide_save(s, {key: 10})
    assert {n: price(n) for n in before} == pytest.approx({n: 1.1 * v for n, v in before.items()})
    assert before["Tuban"] != before["Gresik"]
    assert api.copy_result(s, "Salinan")["name"] == "Salinan"
    hitung(api)
    assert api.s.result("Salinan").result["plants"]


# ---- Excel, CSV, dan daftar perubahan ---------------------------------------

def dua_berisi():
    """Dua pabrik dengan isian berbeda, batas gabungan, dan satu kapasitas awal yang diganti."""
    b = two(gas=4, demand=50)
    limit(b, 30, joint=True)
    b.add_scenario("S")
    b.set((FLOW, GAS, "harga"), 5, "USD/GJ", scenario=plants.layer("S", "B"))
    b.set((TECH, OLD, "kapasitas awal", "2015"), 80, "kt", scenario=plants.layer(BASE, "B"))
    return b


def isi(b):
    return {s: dict(cells) for s, cells in b.cells.items() if cells}


@pytest.mark.parametrize("lang", ["id", "en"])
def test_excel_dua_pabrik_bolak_balik(tmp_path, lang):
    b = dua_berisi()
    sheet.write_workbook(b, tmp_path / "x.xlsx", lang=lang)
    got = sheet.read_workbook(tmp_path / "x.xlsx")
    assert not got.rejected, [str(r) for r in got.rejected]
    assert got.book.plants == ["A", "B"] and got.book.limit("Batas CO2").joint
    assert isi(got.book) == isi(b)


def test_excel_satu_pabrik_tidak_bertambah_kolom(tmp_path):
    sheet.write_workbook(limit(small(), 30, joint=False), tmp_path / "x.xlsx")
    wb = load_workbook(tmp_path / "x.xlsx")
    assert "Pabrik" not in wb.sheetnames
    assert "Pabrik" not in [c.value for c in wb["Data"][1]] and "Gabungan semua pabrik" not in [c.value for c in wb["Batas"][1]]


def test_csv_dua_pabrik_bolak_balik(tmp_path):
    b = dua_berisi()
    sheet.write_csv(b, tmp_path / "x.csv", ";")
    text = (tmp_path / "x.csv").read_text("utf-8-sig")
    assert "Pabrik" in text.splitlines()[0] and "\x1f" not in text
    kosong = store.clone(b)
    kosong.cells = {s: {} for s in kosong.cells if plants.unlayer(s)[1] == ""}
    got = sheet.read_csv(tmp_path / "x.csv", kosong)
    assert not got.rejected, [str(r) for r in got.rejected]
    assert isi(got.book) == isi(b)


def test_data_bersama_tidak_bisa_diisi_per_pabrik_lewat_berkas(tmp_path):
    b = two()
    head = "Skenario;Pabrik;Objek;Nama;Variabel;Nilai;Satuan\n"
    (tmp_path / "x.csv").write_text(head + "Data dasar;B;Proyek;;diskonto sosial;5;%\nData dasar;C;Aliran;Gas;harga;4;USD/GJ\n", "utf-8")
    got = sheet.read_csv(tmp_path / "x.csv", b)
    assert got.rows == 0 and len(got.rejected) == 2
    assert "semua pabrik" in str(got.rejected[0]) and "C" in str(got.rejected[1])


def test_daftar_perubahan_dan_tinjauan_menyebut_nama_pabrik(tmp_path):
    b = dua_berisi()
    told = json.dumps(sheet.changes(two(), b), default=str, ensure_ascii=False)
    assert "\\u001f" not in told and "Gas" in told and "[Data dasar, B]" in told
    write_review(b, [], tmp_path / "t.xlsx")
    rows = [[c.value for c in r] for r in load_workbook(tmp_path / "t.xlsx")["Tanpa sumber"].iter_rows(min_row=2)]
    assert any(r[0] == "Data dasar, B" for r in rows)


def test_gabung_impor_menambah_pabrik():
    got = sheet.merge(small(), dua_berisi())
    assert got.plants == ["A", "B"] and isi(got)[plants.layer("S", "B")]


def test_salinan_hasil_dua_pabrik_bolak_balik_excel(tmp_path):
    b = two(gas=4)
    limit(b, 30, joint=True)
    b.add_scenario("Optimasi")
    b.copy_result(store.calculate(b, "Optimasi")[0], "Salinan")
    sheet.write_workbook(b, tmp_path / "x.xlsx")
    got = sheet.read_workbook(tmp_path / "x.xlsx")
    assert not got.rejected, [str(r) for r in got.rejected]
    assert got.book.scenario("Salinan").detail == b.scenario("Salinan").detail
    assert emissions(got.book.run("Salinan")) == pytest.approx(emissions(b.run("Salinan")))


def test_alat_biaya_mengubah_data_semua_pabrik():
    b = two(gas=4)
    lct.tambah_biaya(b, Addr(FLOW, GAS, "harga"), "1", "USD/GJ", "uji")
    for plant, want in (("A", 9), ("B", 5)):
        assert View(b.for_plant(plant), BASE).series(Addr(FLOW, GAS, "harga"))[2026] == pytest.approx(want)


# ---- Laporan dan ekstrak ----------------------------------------------------

def test_ekstrak_menyebut_pabrik_tiap_baris():
    api = app()
    api.plant("pilih", "Tuban")
    flow = "objek:Aliran/Batu bara"
    api.edit(flow, BASE, [dict(id=row(api, flow, "harga")["id"], col="2030", v="9")])
    hitung(api)
    s = api.s.book.scenarios[0].name
    pick = dict(keys=["masukan/Aliran/harga", "hasil/emisi"], scenarios=[BASE, s], first=2030, last=2030)
    for plant, inputs, results_ in (("", {"Gresik", "Tuban"}, {"Semua pabrik"}), ("Tuban", {"Tuban"}, {"Tuban"})):
        api.plant("pilih", plant)
        t = api.s.extract(**pick)["tables"][0]
        head = [str(c[0]) for c in t["cols"]]
        at, group = head.index("Pabrik"), head.index("Kelompok")
        assert {str(r[at]) for r in t["rows"] if str(r[group]) == "Masukan"} == inputs
        assert {str(r[at]) for r in t["rows"] if str(r[group]) == "Hasil"} == results_


@pytest.mark.parametrize("plant", ["", "Tuban"])
def test_laporan_dua_pabrik(tmp_path, plant):
    api = app()
    hitung(api)
    api.plant("pilih", plant)
    blocks = api.s.compose()
    pictures = [b["view"] for b in blocks if b["t"] == "gambar"]
    assert pictures and not any(v.get("empty") for v in pictures)
    per_plant = [v for v in pictures if v["what"] == "grafik" and v["choice"]["by"] == "pabrik"]
    assert bool(per_plant) == (not plant)
    subs = [str(v["sub"]) for v in pictures if v["what"] == "abatement"]
    assert subs and (all("Tuban" in x for x in subs) if plant else {x.split(",")[0] for x in subs} == {"Gresik", "Tuban"})
    assert str(blocks[0]["sub"]).count(plant or "Semua pabrik")
    assert api.pptx(str(tmp_path / "l.pptx"))["path"]


def test_ikuti_beberapa_baris_sekaligus_dan_hitungan_isian_di_layar_skenario(tmp_path):
    api = app()
    flow = "objek:Aliran/Batu bara"
    own = lambda: next(x["own"] for x in api.s.state()["scenarios"] if x["name"] == BASE)
    before = own()
    api.plant("pilih", "Tuban")
    ids = [row(api, flow, var)["id"] for var in ("harga", "faktor emisi fosil")]
    api.edit(flow, BASE, [dict(id=i, col=c, v="9") for i, c in zip(ids, ("2030", "nilai"))])
    assert own() == before + 2
    api.plant("ikut", ids=ids)
    assert own() == before
    api.undo()
    assert own() == before + 2


def test_ekspor_tampilan_satu_pabrik_saat_semua_dipilih_menyebut_sebabnya(tmp_path):
    api = app()
    hitung(api)
    with pytest.raises(objects.EditError, match="satu pabrik"):
        api.s.save_view(str(tmp_path / "a.xlsx"), True, "abatement", {})
    with pytest.raises(objects.EditError, match="satu pabrik"):
        api.pptx_view(str(tmp_path / "a.pptx"), "abatement")


def test_hitung_dari_baris_perintah_dua_pabrik(tmp_path, capsys):
    b = dua_berisi()
    sheet.write_workbook(b, tmp_path / "pabrik.xlsx")
    assert cli.main(["hitung", str(tmp_path / "pabrik.xlsx")]) == 0, capsys.readouterr().out
    assert (tmp_path / "pabrik - hasil.xlsx").is_file()
    got = store.load(tmp_path / "pabrik.divo")
    assert got.plants == ["A", "B"] and got.limit("Batas CO2").joint
