"""v1.1 tahap 2: isian mengikuti mode (T7-1 sampai T7-4), layar Stok (T7-5 sampai T7-8), dan rincian biaya (T9)."""
from collections import defaultdict

import pytest

import divo
from divo import analysis, examples, sheet, store
from divo.app import outcome, problem, stock, table
from divo.app.results import MEASURES, query
from divo.app.server import Api
from divo.app.session import Session
from divo.bahasa import say
from divo.book import ACCOUNT, BASE
from divo.model import DataError
from divo.schema import Addr

KILN, LOW = "objek:Teknologi/Kiln lama", "objek:Teknologi/Semen klinker rendah"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "proyek"))
    a = Api(Session())
    yield a
    a.s.stopped.set()


def semen(**isi):
    """Contoh semen dengan tambahan isian di Data dasar: {(teknologi, data[, rincian]): (nilai, satuan)}."""
    b = examples.example("semen")
    for a, (v, unit) in isi.get("isi", {}).items():
        b.set(("Teknologi", *a), v, unit, scenario=isi.get("skenario", BASE))
    return b


def rows(t):
    return {str(r["name"]): r for r in t["rows"]}


def hitung(b, s):
    return divo.calculate(b, s)


FULL = {("Kiln lama", "investasi pemasangan"): (12, "USD/t"), ("Kiln lama", "biaya operasi tetap"): (4, "USD/t"), ("Kiln lama", "cara pergantian"): ("dini", ""),
        ("Kiln lama", "biaya pembongkaran"): (3, "USD/t"), ("Kiln lama", "nilai sisa"): (1, "USD/t"),
        ("Kiln efisien", "investasi pemasangan"): (15, "USD/t"), ("Kiln efisien", "investasi infrastruktur"): (5, "USD/t"), ("Kiln efisien", "penurunan investasi"): (1, "%"),
        ("Kiln efisien", "masa bangun"): (2, "tahun"), ("Kiln efisien", "biaya operasi tetap dari investasi"): (2, "%"), ("Kiln efisien", "penurunan kinerja"): (0.5, "%"),
        ("Kiln efisien", "faktor ketersediaan"): (92, "%"), ("Kiln dengan CCS", "tahun tersedia"): (2032, "tahun"), ("Kiln dengan CCS", "TRL"): (7, ""),
        ("Semen klinker tinggi", "cara pergantian"): ("perpanjang", ""), ("Semen klinker tinggi", "biaya perpanjangan"): (6, "USD/t"),
        ("Semen klinker tinggi", "lama perpanjangan"): (8, "tahun"), ("Semen klinker tinggi", "beban minimum"): (20, "%"), ("Semen klinker tinggi", "bentuk Weibull"): (3, "")}


@pytest.fixture(scope="module")
def lengkap():
    b = semen(isi=FULL)
    return b, {s: hitung(b, s) for s in ("Acuan", "Harga karbon")}


# ---- T7-1 dan T7-2: peran dan isian yang disembunyikan ---------------------------------

def test_t71_peran_mengikuti_mode():
    b = examples.example("semen")
    flow = "objek:Aliran/Klinker"
    solve, hand, base = (table.table(b, flow, s) for s in ("Harga karbon", "Rencana analis", BASE))
    assert b.mode("Harga karbon") != ACCOUNT == b.mode("Rencana analis")
    share = lambda t: [r for r in t["rows"] if r["name"].startswith("Pangsa: ")]
    assert {r["role"] for r in share(solve)} == {"hitung"} and all(r["calc"] for r in share(solve))
    assert {r["role"] for r in share(hand)} == {r["role"] for r in share(base)} == {"isi"}
    lim = "objek:Batas/Pangsa semen klinker rendah"
    assert rows(table.table(b, lim, "Harga karbon"))["Maksimum"]["role"] == "batas"
    assert rows(table.table(b, lim, "Rencana analis"))["Maksimum"]["role"] == "periksa"
    for t in (solve, hand, base):
        assert all(r["peran"] for r in t["rows"])


@pytest.mark.parametrize("contoh", examples.EXAMPLES)
def test_t71_setiap_baris_setiap_cabang_punya_peran_yang_benar(contoh):
    b = examples.example(contoh)
    for s in (BASE, *(x.name for x in b.scenarios)):
        for k in ["proyek", *(f"objek:Teknologi/{t.name}" for t in b.techs), *(f"objek:Aliran/{f.name}" for f in b.flows), *(f"objek:Batas/{x.name}" for x in b.limits), "bagian:Proses", "bagian:energi"]:
            for r in table.table(b, k, s, "*")["rows"]:
                assert r["calc"] == (r["role"] in ("hitung", "hasil")), (s, k, r["name"])
                if s == BASE:
                    assert r["role"] in ("isi", "batas"), (s, k, r["name"])


def test_t72_nilai_yang_disembunyikan_tetap_tersimpan(api):
    api.example("semen")
    s, id_ = "Rencana analis", table.row_id(("Teknologi", "Kiln efisien", "rencana pembangunan", "", ""))
    branch = "objek:Teknologi/Kiln efisien"
    api.edit(branch, s, [dict(id=id_, col="2030", v=250)])
    seen = lambda: {r["id"]: r for r in api.table(branch, s, "")["table"]["rows"]}
    assert seen()[id_]["c"]["2030"][0] == 250
    api.scenario("mode", s, mode="optimasi")
    t = api.table(branch, s, "")["table"]
    assert id_ not in {r["id"] for r in t["rows"]} and t["simpan"] >= 1
    api.scenario("mode", s, mode="accounting")
    assert seen()[id_]["c"]["2030"][0] == 250


def test_t72_isian_cara_pergantian_hanya_muncul_bila_dipakai():
    b = examples.example("semen")
    names = lambda s="Rencana analis": set(rows(table.table(b, KILN, s)))
    assert not {"Biaya perpanjangan", "Rencana pensiun dini"} & names()
    b.set(("Teknologi", "Kiln lama", "cara pergantian"), "dini")
    assert "Rencana pensiun dini" in names() and "Biaya perpanjangan" not in names()
    b.set(("Teknologi", "Kiln lama", "cara pergantian"), "perpanjang")
    assert {"Biaya perpanjangan", "Lama perpanjangan", "Rencana perpanjangan"} <= names() and "Rencana pensiun dini" not in names()


def test_baris_hasil_tidak_bisa_diubah(api):
    api.example("semen")
    r = next(r for r in api.table("objek:Aliran/Klinker", "Harga karbon", "")["table"]["rows"] if r["calc"])
    before = api.s.book.cells["Harga karbon"].copy()
    with pytest.raises(Exception, match="dihitung optimasi"):
        api.edit("objek:Aliran/Klinker", "Harga karbon", [dict(id=r["id"], col="2030", v=10)])
    assert api.s.book.cells["Harga karbon"] == before


# ---- T7-4: hasil di sebelah batas -----------------------------------------------------

@pytest.mark.parametrize("contoh", examples.EXAMPLES)
def test_t74_pangsa_hasil_sama_dengan_tabel_aktivitas(contoh):
    """Cara kedua: dihitung lagi langsung dari tabel aktivitas dan neraca."""
    b = examples.example(contoh)
    s = b.scenarios[-1].name if b.mode(b.scenarios[-1].name) != ACCOUNT else b.scenarios[0].name
    r, run = hitung(b, s)
    done = 0
    for f in b.flows:
        makers = [t.name for t in b.techs if t.output == f.name]
        if len(makers) < 2:
            continue
        act = defaultdict(float)
        for x in r.tables["aktivitas"]:
            act[x["tahun"], x["teknologi"]] += x["aktivitas"]
        t = rows(table.table(b, f"objek:Aliran/{f.name}", s, step=1, out=outcome.Outcome(run)))
        for n in makers:
            for y in range(b.base_year, b.end_year + 1):
                all_ = sum(act[y, m] for m in makers) + sum(x["beli"] for x in r.tables["neraca"] if x["tahun"] == y and x["aliran"] == f.name)
                shown = t[f"Pangsa: {n}"]["c"][str(y)][0]
                if all_:
                    assert shown == pytest.approx(100 * act[y, n] / all_, abs=1e-3), (f.name, n, y)
                    done += 1
    assert done > 20


def test_t74_hasil_tepat_di_bawah_batas_dan_tidak_melampauinya():
    b = examples.example("semen")
    _, run = hitung(b, "Harga karbon")
    t = table.table(b, "objek:Batas/Pangsa semen klinker rendah", "Harga karbon", out=outcome.Outcome(run))
    names = [r["name"] for r in t["rows"]]
    assert names.index("Hasil optimasi") == names.index("Maksimum") + 1
    top, got = rows(t)["Maksimum"]["c"], rows(t)["Hasil optimasi"]["c"]
    years = [k for k in top if k.isdigit() and int(k) >= b.base_year]
    assert years and all(got[y][0] <= top[y][0] + 1e-6 for y in years) and any(got[y][0] == pytest.approx(top[y][0]) for y in years)


# ---- T7-3: ringkasan persoalan ----------------------------------------------------------

def test_t73_ringkasan_mengikuti_mode_dan_hasil():
    b = examples.example("semen")
    s = "Target terlalu ketat"
    before = problem.summary(b, s)
    assert not before["hand"] and {x["status"] for x in before["batas"]} == {"belum"}
    names = {str(x["nama"]) for x in before["keputusan"]}
    assert {"Kapasitas baru", "Retrofit", "Campuran bahan bakar"} <= names and "Pensiun dini" not in names
    r, run = hitung(b, s)
    after = {str(x["nama"]): x for x in problem.summary(b, s, run)["batas"]}
    broken = {v["batas"] for v in run.result["violations"]}
    assert broken and all(after[n]["status"] == "langgar" for n in broken if n in after) and set(broken) & set(after)
    b.set(("Teknologi", "Kiln lama", "cara pergantian"), "dini")
    assert "Pensiun dini" in {str(x["nama"]) for x in problem.summary(b, s)["keputusan"]}
    hand = problem.summary(b, "Rencana analis")
    assert hand["hand"] and "Tidak ada yang diminimalkan" in hand["aim"] and not hand["ukuran"]
    assert problem.summary(b, BASE)["empty"]
    b.set(("Teknologi", "Kiln lama", "umur"), -5, "tahun")
    assert "masih ada data yang salah" in problem.summary(b, s)["empty"]


def test_rentang_tahun():
    assert problem.spans([2032, 2030, 2031, 2040, 2030]) == "2030–2032, 2040" and problem.spans([]) == ""


# ---- T7-5, T7-6: layar Stok --------------------------------------------------------------

def test_stok_cocok_dengan_hasil(lengkap):
    b, runs = lengkap
    for s, (r, run) in runs.items():
        for key, _ in stock.picks(b):
            kind, _, name = key.partition(":")
            techs = {t.name for t in b.techs if (t.output if kind == "aliran" else t.name) == name}
            for year in (b.base_year, 2031, b.end_year):
                d = stock.build(b, s, run, key, year)
                want = sum(x["kapasitas"] for x in r.tables["aktivitas"] if x["tahun"] == year and x["teknologi"] in techs)
                i = d["years"].index(year)
                cols = [str(c[0]) for c in d["angkatan"]["cols"]]
                spot = next(j for j, c in enumerate(cols) if c.startswith("Kapasitas"))
                tol = 1e-6 * max(1, want)
                assert abs(sum(x["y"][i] for x in d["chart"]["series"]) - want) <= tol
                assert abs(sum(x[spot] for x in d["angkatan"]["rows"]) - want) <= tol and abs(d["total"] - want) <= tol
                assert d["chart"]["need"][i] <= want + tol                                         # yang dibutuhkan tidak pernah di atas yang berdiri
            y = [dict(zip([str(c[0]) for c in d["tahunan"]["cols"]], x)) for x in d["tahunan"]["rows"]]
            for q in ("umur", "dini"):
                shown = sum(x["Umurnya habis" if q == "umur" else "Dipensiunkan dini"] for x in y)
                assert shown == pytest.approx(sum(x["kapasitas"] for x in r.tables["pensiun"] if x["cara"] == q and x["teknologi"] in techs), abs=1e-6)
            assert len(d["chart"]["series"]) <= stock.GROUPS + 1


def test_stok_tanpa_hasil_dan_tanpa_teknologi():
    b = examples.example("semen")
    d = stock.build(b, "Acuan")
    assert not d["hasil"] and d["chart"]["need"] is None and d["empty"] == "" and d["total"] > 0
    assert d["tahunan"]["rows"][0][4] is None                                                      # yang belum dihitung kosong, bukan nol
    assert stock.build(divo.Book(name="kosong"), BASE)["empty"]
    b.set(("Teknologi", "Kiln lama", "umur"), -5, "tahun")
    assert "belum lengkap" in stock.build(b, "Acuan", None, "teknologi:Kiln lama")["empty"]


def test_stok_mengubah_cara_pergantian_lewat_server(api):
    api.example("semen")
    d = api.stock("Acuan", "teknologi:Kiln lama")["stock"]
    c = d["cara"][0]
    assert c["way"] == "alami" and not c["own"]
    api.edit(c["branch"], "Acuan", [dict(id=c["id"], col="nilai", v="dini")])
    c = api.stock("Acuan", "teknologi:Kiln lama")["stock"]["cara"][0]
    assert c["way"] == "dini" and c["own"] and not c["rencana"]
    assert api.stock("Harga karbon", "teknologi:Kiln lama")["stock"]["cara"][0]["way"] == ("dini" if api.s.book.scenario("Harga karbon").parent == "Acuan" else "alami")
    assert api.problem("Acuan")["problem"]["keputusan"]


def test_pilihan_boleh_diketik_dalam_bahasa_inggris(api):
    api.example("semen")
    id_ = table.row_id(("Teknologi", "Kiln lama", "cara pergantian", "", ""))
    api.edit(KILN, "Acuan", [dict(id=id_, col="nilai", v="early")])
    assert api.s.book.find("Acuan", ("Teknologi", "Kiln lama", "cara pergantian"))[0].text == "dini"


# ---- T7-8 dan T9: hasil baru dan rincian biaya --------------------------------------------

def test_t9_rincian_biaya_berjumlah_sama_dengan_total(lengkap):
    b, runs = lengkap
    for s, (r, run) in runs.items():
        for x in r.tables["biaya"]:
            parts = sum(x[f"cicilan_{k}"] for k in ("alat", "pemasangan", "infrastruktur", "bunga", "retrofit", "perpanjangan"))
            assert parts == pytest.approx(x["cicilan_semua"], rel=1e-9, abs=1e-9)
        d = query([run], measure="biaya", by="komponen", scenario=s)
        assert d["total"] == pytest.approx([x["biaya_sistem"] for x in r.tables["biaya"]], rel=1e-9)
        names = {str(q["n"]) for q in d["series"]}
        assert {"Cicilan alat", "Cicilan pemasangan", "Cicilan infrastruktur", "Bunga selama pembangunan", "Operasi tetap", "Operasi variabel"} <= names


def test_t78_ukuran_baru(lengkap):
    b, runs = lengkap
    r, run = runs["Harga karbon"]
    get = lambda m, **k: query([run], measure=m, scenario="Harga karbon", **k)
    y = get("pensiun", by="teknologi", filters={"aliran": "Klinker"})
    want = defaultdict(float)
    for x in r.tables["pensiun"]:
        if x["teknologi"].startswith("Kiln"):
            want[x["tahun"]] += x["kapasitas"]
    assert y["total"] == pytest.approx([want[k] for k in y["years"]]) and sum(want.values()) > 0
    age = get("umur", by="total", filters={"aliran": "Klinker"})["series"][0]["y"]
    for year, v in zip(y["years"], age):
        cap = [(x["kapasitas"], year - x["dibangun"]) for x in r.tables["aktivitas"] if x["tahun"] == year and x["teknologi"].startswith("Kiln")]
        assert v == pytest.approx(sum(c * a for c, a in cap) / sum(c for c, _ in cap))
    left = get("sisa_nilai", by="total")["series"][0]["y"]
    assert sum(left) == pytest.approx(sum(x["sisa_nilai"] for x in r.tables["pensiun"] if x["cara"] == "dini"))
    assert {"pensiun", "umur", "sisa_nilai"} <= set(MEASURES)


def test_biaya_manfaat_memuat_semua_bagian_biaya(lengkap):
    """Cara kedua: selisih biaya sebelum pajak dihitung ulang dari tabel biaya, dengan cicilan menurut tingkat diskonto sosial."""
    b, runs = lengkap
    a, z = (analysis.model(runs[s][1]) for s in ("Acuan", "Harga karbon"))
    d = analysis.cost_benefit([a, z], "Acuan")
    rate, row = d["diskonto"], next(x for x in d["baris"] if x["skenario"] == "Harga karbon")
    pay = [analysis.annuities(m, rate) for m in (a, z)]
    want = 0.0
    for i, year in enumerate(range(b.base_year, b.end_year + 1)):
        cost = [m.rows("biaya", year)[0] for m in (a, z)]
        run_ = [q["operasi"] + q["operasi_tetap"] + q["pembongkaran"] - q["nilai_sisa"] + q["energi_bahan"] for q in cost]
        want += (sum(pay[1][year].values()) - sum(pay[0][year].values()) + run_[1] - run_[0]) / (1 + rate) ** i
    assert row["tambahan"] == pytest.approx(want, rel=1e-9)


def test_kalimat_pilihan_teknologi_menulis_satuan_dengan_benar(lengkap):
    """v1.1 tahap 1 menulis Unit(invest='USD/t', ...) di kalimatnya karena dua hal bernama sama."""
    b, runs = lengkap
    for _, run in runs.values():
        m = analysis.model(run)
        for year in (b.base_year, 2030, 2040, b.end_year):
            for product in analysis.products(m):
                for x in analysis.explain(m, year, product)["baris"]:
                    for text in (v for v in x.values() if isinstance(v, str)):
                        for lang in ("id", "en"):
                            assert "invest=" not in str(say(text, lang)), text


# ---- Isian baru di buku, berkas, dan Excel --------------------------------------------------

def test_p2_nilai_netral_yang_ditulis_tidak_mengubah_hasil():
    a, b = examples.example("semen"), semen(isi={("Kiln efisien", k): v for k, v in {
        "investasi pemasangan": (0, "USD/t"), "investasi infrastruktur": (0, "USD/t"), "penurunan investasi": (0, "%"), "masa bangun": (0, "tahun"), "biaya operasi tetap": (0, "USD/t"),
        "biaya operasi tetap dari investasi": (0, "%"), "faktor ketersediaan": (100, "%"), "beban minimum": (0, "%"), "penurunan kinerja": (0, "%"),
        "cara pergantian": ("alami", ""), "biaya pembongkaran": (0, "USD/t"), "nilai sisa": (0, "USD/t"), "TRL": (9, "")}.items()})
    for s in ("Acuan", "Harga karbon"):
        assert hitung(a, s)[0].tables == hitung(b, s)[0].tables


def test_trl_hanya_menyaring(api):
    b = semen(isi=FULL)
    t = table.table(b, "bagian:Proses", "Acuan", "investasi", trl=6)
    assert t["trl_ada"] and {r["name"].split(":")[0] for r in t["rows"]} == {"Kiln dengan CCS"} and t["trl_buang"] == len(b.techs) - 1
    assert len(table.table(b, "bagian:Proses", "Acuan", "investasi")["rows"]) == len(b.techs)


def test_efisiensi_sama_dengan_pemakaian():
    """Ketel berefisiensi 80% sama dengan ketel yang memakai 1,25 GJ gas per GJ uap."""
    name = "Pembangkit panas buang"
    b = examples.example("semen")
    key = next(a for a in b.cells[BASE] if a.name == name and a.var == "pemakaian")
    old = b.cells[BASE].pop(key)
    b.set(key._replace(var="efisiensi"), 80, "%")
    r, _ = hitung(b, "Harga karbon")
    out, into = b.energy(b.tech(name).output), b.energy(key.item)
    use = r.project.tech[name].inputs[key.item]
    assert float(out) / (float(use if not isinstance(use, dict) else next(iter(use.values()))) * float(into)) == pytest.approx(0.8, rel=1e-9)
    b.cells[BASE][key] = old
    with pytest.raises(DataError, match="Pakai salah satu"):
        hitung(b, "Harga karbon")


def test_isian_baru_lewat_excel_dan_divo(lengkap, tmp_path):
    b, runs = lengkap
    divo.save_project(b, tmp_path / "a.divo", [runs["Acuan"][1]])
    c = divo.open_project(tmp_path / "a.divo")
    assert c.cells == b.cells
    for lang in ("id", "en"):
        f = tmp_path / f"{lang}.xlsx"
        sheet.write_workbook(b, f, lang=lang)
        got = sheet.read_workbook(f)
        assert not got.rejected
        d = got.book
        assert {k: {a: (v.way, v.number, v.text, v.points) for a, v in x.items()} for k, x in d.cells.items() if x} == {k: {a: (v.way, v.number, v.text, v.points) for a, v in x.items()} for k, x in b.cells.items() if x}
        assert hitung(d, "Acuan")[0].tables == runs["Acuan"][0].tables


def test_hasil_tersimpan_dengan_perpanjangan_dan_pensiun(lengkap, api, tmp_path):
    b, runs = lengkap
    r = runs["Harga karbon"][0]
    assert r.tables["perpanjangan"] and r.tables["pensiun"]
    divo.save_project(b, tmp_path / "x.divo", [z[1] for z in runs.values()])
    api.open(str(tmp_path / "x.divo"))
    assert api.s.status("Harga karbon") == "terkini"
    d = api.stock("Harga karbon", "aliran:Semen", 2035)["stock"]
    assert d["hasil"] and any("diperpanjang" in str(x[-1]) for x in d["angkatan"]["rows"])


def test_salinan_accounting_dari_layar_membawa_pensiun_dan_perpanjangan(lengkap):
    b, runs = lengkap
    c, (r, _) = store.clone(b), runs["Harga karbon"]
    c.copy_result(r, "Salinan")
    assert {"rencana pensiun dini", "rencana perpanjangan"} & {a.var for a in c.cells["Salinan"]}
    q, _ = hitung(c, "Salinan")
    for x, y in zip(r.tables["biaya"], q.tables["biaya"]):
        assert y["biaya_sistem"] == pytest.approx(x["biaya_sistem"], rel=1e-6)


# ---- P-4: hasil dari versi sebelumnya -------------------------------------------------------

@pytest.mark.parametrize("berkas", ["proyek_v10_semen", "proyek_v10_baja", "proyek_v11u1_semen"])
def test_p4_layar_baru_membaca_hasil_versi_lama(api, tmp_path, berkas):
    """Hasil lama belum punya rincian biaya, umur aset, atau pensiun. Semua layar tetap terbuka dan angkanya tidak berubah."""
    import shutil
    from pathlib import Path
    p = Path(shutil.copy2(Path(__file__).parent / f"{berkas}.divo", tmp_path / "lama.divo"))
    api.open(str(p))
    runs = [api.s.result(s) for s in api.s.scenarios()]
    assert {api.s.status(s) for s in api.s.scenarios()} == {"terkini"}
    for run in runs:
        assert api.problem(run.scenario)["problem"]["batas"]
        d = api.stock(run.scenario)["stock"]
        assert d["hasil"] and d["total"] > 0
        for m in MEASURES:
            q = query([run], measure=m, scenario=run.scenario)
            if m in ("pensiun", "sisa_nilai"):           # yang belum dicatat disebut, bukan ditulis nol
                assert not q["series"] and "Hitung ulang" in q["notes"][0]
                assert query([run], measure=m, by="skenario")["series"][0]["y"] == [None] * len(q["years"])
            else:
                assert q["series"], m
        assert d["tahunan"]["rows"][3][5:7] == [None, None]
        assert query([run], measure="biaya", by="komponen", scenario=run.scenario)["total"] == pytest.approx([x["biaya_sistem"] for x in run.result["tables"]["biaya"]])
        fresh, _ = hitung(api.s.book, run.scenario)
        for a, z in zip(run.result["tables"]["biaya"], fresh.tables["biaya"]):
            assert all(z[k] == pytest.approx(v, rel=1e-6, abs=1e-9) for k, v in a.items())


def test_t75_tahun_pensiun_mengikuti_hasil():
    """Dilihat dari tahun dasar, tahun pensiun sudah memuat pensiun dini dan perpanjangan yang dihitung sesudahnya."""
    def baris(way, var, v, tech, s="Acuan"):
        b = examples.example("semen")
        b.set(("Teknologi", tech, "cara pergantian"), way, scenario=s)
        b.set(("Teknologi", tech, var), v, "USD/t", scenario=s)
        r, run = hitung(b, s)
        d = stock.build(b, s, run, "teknologi:" + tech, 2025)
        return r, {x[0]: (x[5], str(x[6])) for x in d["angkatan"]["rows"]}
    r, got = baris("perpanjang", "biaya perpanjangan", 6, "Semen klinker tinggi")
    assert [x["kapasitas"] for x in r.tables["perpanjangan"] if x["dibangun"] == 2005] == [pytest.approx(520)]
    assert got[2005][0] == 2030 and "520 kt diperpanjang tahun 2030 sampai 2040" in got[2005][1]             # 80 dari 600 kt tetap pensiun 2030
    r, got = baris("perpanjang", "biaya perpanjangan", 6, "Semen klinker tinggi", "Harga karbon")
    assert {x["dibangun"]: x["sampai"] for x in r.tables["perpanjangan"]} == {2005: 2040, 2015: 2050}
    assert got[2005][0] == 2030 and got[2015][0] == 2050 and "600 kt diperpanjang tahun 2040 sampai 2050" in got[2015][1]
    r, got = baris("dini", "biaya operasi tetap", 45, "Kiln lama")
    assert got[2000][0] == 2026 and "dipensiunkan dini tahun 2026" in got[2000][1]
    for v, (end, _) in got.items():
        assert end == max(x["tahun"] for x in r.tables["pensiun"] if x["dibangun"] == v)


# ---- Laporan pengguna 2026-12-27: layar kosong setelah panel Model ditutup ------------------

def test_isi_panel_model_tidak_dicari_di_dokumen():
    """Panel yang ditutup lepas dari dokumen, sehingga `$('#nodes')` kosong dan seluruh layar berhenti digambar. Uji lewat layarnya ada di tools/uji_acak.py."""
    import re
    from divo.app import server
    text = (server.WEB / "app.js").read_text("utf-8")
    assert not re.findall(r"\$\('#(?:nodes|tb|ren)'\)", text) and not re.findall(r"\$\('#q'\)(?!\?)", text)
    assert 'id="pohon"' in (server.WEB / "index.html").read_text("utf-8")


def test_grafik_mengabaikan_objek_yang_sudah_dihapus(api):
    api.example()
    ids = [table.row_id(Addr("Teknologi", n, "investasi")) for n in ("Tidak ada", "Kiln efisien")]
    ids += [table.CALC + table.row_id(Addr("Batas", "Tidak ada", "maksimum")), table.row_id(Addr("Aliran", "Tidak ada", "harga"))]
    assert len(api.chart("Acuan", ids)["chart"]["series"]) == 2                   # Kiln efisien dan induknya
    assert api.chart("Acuan", ids[:1])["chart"]["series"] == []


def test_kesalahan_layar_dicatat(api):
    from divo.app.session import home
    api.trouble("data proyek\nTypeError: contoh")
    assert "Layar: data proyek" in (home() / "kesalahan.txt").read_text("utf-8")
