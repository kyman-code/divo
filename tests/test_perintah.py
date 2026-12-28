"""Uji alur pengguna v0.2: template, lembar Masalah, hasil Excel, dan perintah `divo`."""
import pytest
from openpyxl import load_workbook

from divo.__main__ import main
from divo.book import BASE, View
from divo.example_book import cement_book
from divo.schema import FLOW, TECH, Addr
from divo.sheet import read_workbook, write_csv, write_workbook
from divo.store import load, load_runs, save
from test_d_data import tiny


def table(path, sheet):
    rows = list(load_workbook(path)[sheet].iter_rows(values_only=True))
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def add(path, sheet, *rows):
    wb = load_workbook(path)
    ws = wb[sheet]
    col = {c.value: c.column for c in ws[1]}
    r = max(i for i in range(1, ws.max_row + 1) if any(c.value not in (None, "") for c in ws[i]))
    for d in rows:
        r += 1
        for k, v in d.items():
            ws.cell(r, col[k]).value = v
    wb.save(path)


def test_dari_template_kosong_sampai_gabungan(tmp_path, capsys):
    """D-09 dan milestone v0.2, dengan industri di luar contoh."""
    f = tmp_path / "kaca.xlsx"
    assert main(["baru", str(f)]) == 0
    wb = load_workbook(f)                            # hitungan tangan uji ini memakai faktor gas IPCC
    gas = next(r for r in wb["Bahan bakar"].iter_rows(min_row=2) if r[0].value == "Gas alam")
    gas[1].value, gas[2].value = 48.0, 0.0561
    wb.save(f)
    add(f, "Aliran", dict(Nama="Kaca", Jenis="produk", Satuan="kt"),
        {"Nama": "Gas", "Jenis": "energi", "Satuan": "TJ", "Bahan bakar acuan": "Gas alam"}, dict(Nama="Listrik", Jenis="energi", Satuan="GWh"))
    add(f, "Teknologi", *({"Nama": n, "Proses": "Peleburan", "Produk utama": "Kaca"} for n in ("Tungku gas", "Tungku listrik")))
    add(f, "Data", {"Objek": "Aliran", "Nama": "Kaca", "Variabel": "permintaan", "Satuan": "kt", 2025: 100, 2050: 200},
        dict(Objek="Teknologi", Nama="Tungku gas", Variabel="pemakaian", Rincian="Gas", Nilai=6, Satuan="GJ/t"),
        dict(Objek="Teknologi", Nama="Tungku listrik", Variabel="pemakaian", Rincian="Listrik", Nilai=1, Satuan="MWh/t"),
        dict(Objek="Aliran", Nama="Listrik", Variabel="harga", Nilai=1600, Satuan="IDR/kWh"))
    assert main(["hitung", str(f)]) == 1
    fix = tmp_path / "kaca - perbaiki.xlsx"
    todo = table(fix, "Masalah")
    assert [(x["Tingkat"], x["Data"]) for x in todo if x["Tingkat"] != "periksa"] == [
        ("ditolak", "Aliran / Listrik / harga"), ("salah", "Aliran / Gas / harga")]      # tanpa keluhan ganda soal listrik
    assert "Mata uang" in todo[0]["Masalah"]
    assert not (tmp_path / "kaca.divo").exists()

    wb = load_workbook(fix)
    ws = wb["Data"]
    col = {c.value: c.column for c in ws[1]}
    row = next(r for r in range(2, ws.max_row + 1) if (ws.cell(r, col["Nama"]).value, ws.cell(r, col["Variabel"]).value) == ("Gas", "harga"))
    ws.cell(row, col["Nilai"]).value = 10
    assert ws.cell(row, col["Satuan"]).value == "USD/TJ" or "/TJ" in ws.cell(row, col["Satuan"]).value
    ws.cell(row, col["Satuan"]).value = "USD/GJ"
    wb.save(fix)
    add(fix, "Mata uang", {"Kode": "IDR", "Nilai dalam mata uang utama": 1 / 16000})
    add(fix, "Skenario", dict(Nama="Pajak"), dict(Nama="Listrik murah"), {"Nama": "Gabungan", "Gabungan dari": "Pajak; Listrik murah"})
    add(fix, "Data", {"Skenario": "Pajak", "Objek": "Proyek", "Variabel": "harga karbon", "Satuan": "USD/t CO2", 2030: 50},
        dict(Skenario="Listrik murah", Objek="Aliran", Nama="Listrik", Variabel="harga", Nilai=800, Satuan="IDR/kWh"))
    assert main(["hitung", str(fix)]) == 0
    b = load(tmp_path / "kaca.divo")
    assert [r.scenario for r in load_runs(tmp_path / "kaca.divo")] == ["Acuan", "Pajak", "Listrik murah", "Gabungan"]
    v = View(b, "Gabungan")
    assert v.series((FLOW, "Listrik", "harga"))[2030] == pytest.approx(50)               # 800 IDR/kWh = 50 ribu USD/GWh
    assert v.series(("Proyek", "", "harga karbon"))[2030] == pytest.approx(50)
    assert b.run("Acuan").series("emisi_total", "scope1")[2025] == pytest.approx(100 * 6 * 56.1 / 1000)
    assert (tmp_path / "kaca - hasil.xlsx").exists()
    assert "0 baris ditolak" in capsys.readouterr().out


def test_perbaikan_pengguna_tidak_tertimpa(tmp_path):
    f, b = tmp_path / "a.xlsx", tiny()
    del b.cells[BASE][Addr(FLOW, "Batu bara", "harga")]
    write_workbook(b, f)
    main(["hitung", str(f)])
    fix = tmp_path / "a - perbaiki.xlsx"
    add(fix, "Skenario", dict(Nama="Isian saya"))
    before = fix.read_bytes()
    main(["hitung", str(f)])
    main(["hitung", str(fix)])
    assert fix.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a - perbaiki 2.xlsx", "a - perbaiki 3.xlsx", "a - perbaiki.xlsx", "a.xlsx"]


def test_proyek_lama_disimpan_bila_ada_yang_hilang(tmp_path):
    f, p = tmp_path / "a.xlsx", tmp_path / "a.divo"
    write_workbook(tiny(), f)
    main(["hitung", str(f)])
    main(["hitung", str(f)])
    assert not (tmp_path / "a - sebelumnya.divo").exists()
    b = load(p)
    b.add_scenario("Hanya di proyek")
    save(b, p, load_runs(p))
    main(["hitung", str(f)])
    assert load(tmp_path / "a - sebelumnya.divo").scenario("Hanya di proyek")
    assert load(p).scenario("Hanya di proyek") is None and len(load_runs(p)) == 3


@pytest.fixture(scope="module")
def cement(tmp_path_factory):
    d = tmp_path_factory.mktemp("semen")
    assert main(["baru", str(d / "s.xlsx"), "--contoh"]) == 0 and main(["hitung", str(d / "s.xlsx")]) == 0
    return d


def test_hasil_excel_sama_dengan_perhitungan(cement):
    b, f = cement_book(), cement / "s - hasil.xlsx"
    ws = load_workbook(f)["Ringkasan"]
    rows = [[c.value for c in r] for r in ws.iter_rows()]
    at = next(i for i, r in enumerate(rows) if r[0] == "Emisi bersih Scope 1 (kt CO2)")
    for i, s in enumerate(b.scenarios, 1):
        want = list(b.run(s.name).series("emisi_total", "scope1").values())
        assert rows[at + i][0] == s.name and rows[at + i][1:1 + len(want)] == pytest.approx(want)
    late = [x for x in table(f, "Pelanggaran batas") if x["Skenario"] == "Target terlalu ketat"]
    assert late and all(x["Batas yang saling bertentangan"] for x in late)


def test_d05_s02_semua_nilai_tahunan_dan_asalnya(cement):
    b, rows = cement_book(), table(cement / "s - hasil.xlsx", "Nilai tahunan")
    got = {(r["Skenario"], r["Data"]): r for r in rows}
    want = {(s, str(a)) for s in [BASE] + [x.name for x in b.scenarios] for n in View(b, s).chain for a in b.cells.get(n, {})}
    assert want <= set(got)
    a = "Batas / Biomassa di Kiln lama / maksimum"
    assert got["Harga karbon", a]["Asal nilai"] == "Biomassa" and got["Acuan", a]["Asal nilai"] == BASE
    assert got["Harga karbon", a]["Satuan"] == "%" and got["Harga karbon", a][2050] == pytest.approx(30)
    price = View(b, "Harga karbon").series(("Proyek", "", "harga karbon"))
    assert [got["Harga karbon", "Proyek / harga karbon"][y] for y in range(2020, 2051)] == pytest.approx([price[y] for y in range(2020, 2051)])


def test_s05_s06_d06_di_hasil(cement):
    b, f = cement_book(), cement / "s - hasil.xlsx"
    diff = {(r["Skenario"], r["Data"]) for r in table(f, "Perbedaan")}
    assert diff == {(s.name, str(d["addr"])) for s in b.scenarios for d in b.diff(s.parent, s.name)}
    assert len(table(f, "Tanpa sumber")) == max(1, len(b.without_source()))


def test_s06_data_yang_diubah_dua_skenario_ditandai(tmp_path):
    b, f = tiny(), tmp_path / "a.xlsx"
    for s, x in (("A", 80), ("B", 60)):
        b.add_scenario(s)
        b.set((FLOW, "Batu bara", "harga"), x, "USD/t", scenario=s)
    b.add_scenario("AB", sources=["A", "B"])
    write_workbook(b, f)
    assert main(["hitung", str(f)]) == 0
    row, = table(tmp_path / "a - hasil.xlsx", "Gabungan")
    assert (row["Data"], row["Diubah oleh"], row["Yang dipakai"]) == ("Aliran / Batu bara / harga", "A; B", "A")
    assert "berbeda" in row["Isinya"] and "80" in row["Isinya"] and "60" in row["Isinya"]


def test_f03_pratinjau_tidak_menulis_sebelum_disetujui(tmp_path, capsys):
    p, c = tmp_path / "a.divo", tmp_path / "a.csv"
    b = tiny()
    save(b, p)
    b.set((TECH, "Ketel", "umur"), 33, "tahun")
    write_csv(b, c)
    before = p.read_bytes()
    assert main(["impor", str(c), str(p)]) == 0
    out = capsys.readouterr().out
    assert "TAMBAH" in out and "33 tahun" in out and "Belum diterapkan" in out and p.read_bytes() == before
    main(["impor", str(c), str(p), "--terapkan"])
    assert load(p).cells[BASE][Addr(TECH, "Ketel", "umur")].number == 33


def test_salin_ekspor_ulang_dan_gandakan(tmp_path, cement, capsys):
    p, q = cement / "s.divo", tmp_path / "s.divo"
    assert main(["gandakan", str(p), str(q)]) == 0
    assert main(["salin", str(q), "Harga karbon", "Salinan"]) == 0 and main(["salin", str(q), "Rencana analis", "X"]) == 2
    assert main(["ekspor", str(q), str(tmp_path / "e.xlsx")]) == 0
    assert read_workbook(tmp_path / "e.xlsx").book.scenario("Salinan").detail
    capsys.readouterr()
    assert main(["ulang", str(q)]) == 0
    out = capsys.readouterr().out
    assert "sama" in out and "BERBEDA" not in out


def test_daftar_pilihan_memakai_nama_rentang(tmp_path):
    """Rujukan langsung ke lembar lain akan hilang setelah berkas disimpan Excel.

    Jumlahnya 11 sampai tahap 3; tahap 4 menambah empat: basis Scope 2, tanda modul Pasokan, serta aliran dan jenis di lembar Pemasok.
    v1.2 menambah satu: gas pada batas emisi."""
    write_workbook(tiny(), tmp_path / "a.xlsx")
    wb = load_workbook(tmp_path / "a.xlsx")
    names = [v.formula1 for ws in wb for v in ws.data_validations.dataValidation]
    assert len(names) == 16 and all(n in wb.defined_names for n in names)
