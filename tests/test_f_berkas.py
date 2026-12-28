"""Uji berkas v0.2: file proyek, Excel, CSV, pratinjau impor, dan catatan perhitungan (D-01, D-03, F-03, H-08)."""
import json
import random
import sqlite3

import pytest
from openpyxl import load_workbook

from divo.book import BASE, View
from divo.example_book import cement_book
from divo.schema import FLOW, LIMIT, SPEC, TECH, Addr
from divo.series import Value
from divo.sheet import (SheetError, changes, merge, read_csv, read_workbook, write_csv, write_workbook)
from divo.store import (FileError, calculate, clone, duplicate, fingerprint, load, load_runs, recompute, save, to_dict)
from test_d_data import tiny


def plain(b):
    """Isi proyek tanpa memandang urutan baris data."""
    d = to_dict(b)
    d["cells"] = sorted(json.dumps(c, sort_keys=True) for c in d["cells"])
    return d


def full():
    """Contoh semen ditambah salinan optimasi, supaya semua jenis isian ikut diuji."""
    b = cement_book()
    b.copy_result(b.run("Harga karbon"), "Salinan")
    b.set((FLOW, "Semen", "harga"), None)
    b.set((TECH, "Kiln lama", "penghematan operasi"), "max(0, min(0.1, (tahun - 2025) / 100))", "fraksi", note='kutip " dan ; koma, = tanda')
    return b


# ---- D-01 --------------------------------------------------------------------

def test_d01_simpan_dan_buka(tmp_path):
    b, f = full(), tmp_path / "semen.divo"
    save(b, f)
    assert to_dict(load(f)) == to_dict(b)
    assert [p.name for p in tmp_path.iterdir()] == ["semen.divo"]
    save(b, f)                                           # menimpa berkas sendiri
    f.rename(tmp_path / "pindah.divo")                   # tidak ada kunci tersisa di Windows
    assert load(tmp_path / "pindah.divo").name == b.name


def test_d01_gandakan(tmp_path):
    f, g = tmp_path / "a.divo", tmp_path / "b.divo"
    save(tiny(), f)
    c = duplicate(f, g)
    c.set((FLOW, "Uap", "permintaan"), 5, "TJ")
    save(c, g)
    assert load(f).cells[BASE][Addr(FLOW, "Uap", "permintaan")].number == 100
    with pytest.raises(FileError, match="sudah ada"):
        duplicate(f, g)


def test_d01_berkas_salah_ditolak(tmp_path):
    f = tmp_path / "x.divo"
    with pytest.raises(FileError, match="tidak ditemukan"):
        load(f)
    f.write_text("bukan proyek")
    with pytest.raises(FileError, match="bukan file proyek"):
        load(f)
    f.unlink()
    db = sqlite3.connect(f)
    db.execute("CREATE TABLE a (b)")
    db.commit()
    db.close()
    with pytest.raises(FileError, match="bukan file proyek"):
        load(f)
    save(tiny(), f)
    db = sqlite3.connect(f)
    db.execute("PRAGMA user_version = 99")
    db.commit()
    db.close()
    with pytest.raises(FileError, match="lebih baru"):
        load(f)


# ---- D-03 dan milestone v0.2 --------------------------------------------------

def test_d03_excel_bolak_balik_tanpa_perubahan(tmp_path):
    b, f = full(), tmp_path / "semen.xlsx"
    write_workbook(b, f)
    got = read_workbook(f)
    assert got.rejected == []
    assert got.rows == sum(map(len, b.cells.values()))
    assert plain(got.book) == plain(b)
    assert changes(b, got.book) == []
    for s in [BASE] + [s.name for s in b.scenarios]:     # angka hasil harus persis sama, bukan hampir sama
        x, y = b.run(s), got.book.run(s)
        assert x.tables == y.tables and x.violations == y.violations, s


@pytest.mark.parametrize("delimiter", [",", ";"])
def test_d03_csv_bolak_balik_tanpa_perubahan(tmp_path, delimiter):
    b, f = full(), tmp_path / "data.csv"
    write_csv(b, f, delimiter)
    empty = clone(b)
    empty.cells = {s: {} for s in b.cells}
    got = read_csv(f, empty)
    assert got.rejected == []
    assert plain(got.book) == plain(b)


@pytest.mark.parametrize("seed", range(12))
def test_d03_angka_acak_tidak_berubah(tmp_path, seed):
    """Angka dengan semua digit, tahun di luar rentang, dan teks aneh lewat .divo, Excel, dan CSV."""
    g, b = random.Random(seed), tiny()
    for i in range(40):
        a = Addr(TECH, "Ketel", g.choice(["pemakaian", "hasil"]), g.choice(["Batu bara", "Uap"]))
        v = Value(g.choice(["tetap", "interpolasi"]), unit="GJ/GJ" if a.item == "Uap" else "t/GJ", source=g.choice(["", "=A1", "x;y", " spasi dalam", '"a"', "baris\ndua"]).strip())
        if v.way == "tetap":
            v.number = g.uniform(0, 1) * 10 ** g.randint(-9, 9)
        else:
            v.points = {g.randint(1990, 2080): g.random() / 3 for _ in range(g.randint(1, 9))}
        b.cells[BASE][a] = v
    write_workbook(b, tmp_path / "a.xlsx")
    write_csv(b, tmp_path / "a.csv", g.choice(",;"))
    save(b, tmp_path / "a.divo")
    empty = clone(b)
    empty.cells = {BASE: {}}
    x, c = read_workbook(tmp_path / "a.xlsx"), read_csv(tmp_path / "a.csv", empty)
    assert x.rejected == c.rejected == []
    assert plain(x.book) == plain(c.book) == plain(load(tmp_path / "a.divo")) == plain(b)


def edit(path, sheet, do):
    wb = load_workbook(path)
    do(wb[sheet], {c.value: c.column for c in wb[sheet][1]})
    wb.save(path)


def test_d03_urutan_baris_dan_kolom_bebas(tmp_path):
    b, f = cement_book(), tmp_path / "a.xlsx"
    write_workbook(b, f)

    def shuffle(ws, _):
        rows = [[c.value for c in r] for r in ws.iter_rows()]
        body, cols = rows[1:], list(range(len(rows[0])))
        random.Random(1).shuffle(body)
        cols.reverse()
        for r, row in enumerate([rows[0]] + body, 1):
            for c, i in enumerate(cols, 1):
                ws.cell(r, c).value = row[i]
    edit(f, "Data", shuffle)
    got = read_workbook(f)
    assert got.rejected == [] and plain(got.book) == plain(b)


# ---- F-03 --------------------------------------------------------------------

def test_f03_baris_salah_ditolak_dengan_alasan(tmp_path):
    f = tmp_path / "a.xlsx"
    write_workbook(tiny(), f)

    def add(ws, col):
        def row(**kw):
            r = ws.max_row + 1
            for k, v in kw.items():
                ws.cell(r, col[k.replace("_", " ")]).value = v
        ok = dict(Objek="Teknologi", Nama="Ketel")
        row(**ok, Variabel="biaya operasi", Nilai=3, Satuan="USD")                 # satuan
        row(**ok, Variabel="umur", Nilai="dua puluh", Satuan="tahun")              # bukan angka
        row(**ok, Variabel="harga", Nilai=1, Satuan="USD")                         # variabel tidak ada di sini
        row(Objek="Teknologi", Nama="Ketel baru", Variabel="umur", Nilai=20)       # objek belum ada
        row(**ok, Variabel="investasi", Nilai=11, Satuan="USD/GJ")                 # dobel
        row(**ok, Variabel="tingkat penangkapan", Skenario="Hijau", Nilai=1)       # skenario belum ada
        row(**ok, Variabel="subsidi investasi", Nilai="1.250", Satuan="%")         # ribuan atau desimal?
        row(**ok, Variabel="subsidi operasi", Nilai="=1/0", Satuan="%")            # rumus tanpa hasil
    edit(f, "Data", add)
    got = read_workbook(f)
    words = ["Contoh yang cocok", "bukan angka", "tidak ada untuk", "belum ada di daftar", "sudah diisi di baris",
             "belum ada di lembar Skenario", "ribuan", "belum punya hasil"]
    assert len(got.rejected) == len(words)
    for r, w in zip(got.rejected, words):
        assert w in r.text and r.sheet == "Data" and r.row > 5, (w, str(r))
    assert plain(got.book) == plain(tiny())              # baris yang benar tetap masuk, yang salah tidak


def test_f03_nilai_lama_dan_baru_terlihat_dulu(tmp_path):
    old, f = tiny(), tmp_path / "a.xlsx"
    new = clone(old)
    new.set((FLOW, "Batu bara", "harga"), 125, "USD/t")
    new.set((TECH, "Ketel", "umur"), 25, "tahun")
    write_workbook(new, f)
    got = read_workbook(f).book
    diff = {(c["jenis"], c["data"]): (c["lama"], c["baru"]) for c in changes(old, merge(old, got))}
    assert diff == {("ubah", "[Data dasar] Aliran / Batu bara / harga"): ("100 USD/t", "125 USD/t"),
                    ("tambah", "[Data dasar] Teknologi / Ketel / umur"): (None, "25 tahun")}
    assert old.cells[BASE][Addr(FLOW, "Batu bara", "harga")].number == 100      # pratinjau tidak mengubah apa pun


def test_f03_impor_tidak_menghapus_yang_tidak_disebut(tmp_path):
    b, f = cement_book(), tmp_path / "a.csv"
    f.write_text("Skenario;Objek;Nama;Variabel;Cara;Nilai;Satuan\nAcuan;Aliran;Batu kapur;harga;;5,5;USD/t\n"
                 "Acuan;Aliran;Batu kapur;pajak energi;;x;USD/t\n", "utf-8")
    got = read_csv(f, b)
    assert [r.row for r in got.rejected] == [3]
    assert [c["jenis"] for c in changes(b, got.book)] == ["tambah"]
    assert View(got.book, "Acuan").series((FLOW, "Batu kapur", "harga"))[2030] == 5.5


def test_f03_baris_ditolak_mempertahankan_nilai_lama(tmp_path):
    b, f = tiny(), tmp_path / "a.csv"
    f.write_text("Objek,Nama,Variabel,Nilai,Satuan\nAliran,Batu bara,harga,9,USD/kWh/t\n", "utf-8")
    got = read_csv(f, b)
    assert len(got.rejected) == 1 and plain(got.book) == plain(b)


def test_excel_isian_yang_lazim_diketik(tmp_path):
    """Sel berformat persen, huruf besar-kecil, rumus Excel yang sudah dihitung, dan kolom Cara yang kosong."""
    f = tmp_path / "a.xlsx"
    write_workbook(tiny(), f)

    def add(ws, col):
        for i, (var, x, unit, fmt) in enumerate([("Tingkat Penangkapan", 0.07, "%", "0%"), ("umur", "25", "", None),
                                                 ("subsidi operasi", "12,5%", "%", None), ("boleh dibangun", "Tidak", "", None),
                                                 ("tingkat diskonto", 0.1, "fraksi", "0%")]):
            r = ws.max_row + 1
            for k, v in (("Objek", "teknologi"), ("Nama", "KETEL"), ("Variabel", var), ("Nilai", x), ("Satuan", unit)):
                ws.cell(r, col[k]).value = v
            if fmt:
                ws.cell(r, col["Nilai"]).number_format = fmt
        r = ws.max_row + 1
        for k, v in (("Objek", "Teknologi"), ("Nama", "Ketel"), ("Variabel", "biaya operasi"), ("Satuan", "USD/GJ"), (2025, 1), (2035, 2)):
            ws.cell(r, col[k]).value = v
    edit(f, "Data", add)
    got = read_workbook(f)
    assert got.rejected == []
    v = View(got.book, BASE)
    A = lambda x: Addr(TECH, "Ketel", x)
    assert v.series(A("tingkat penangkapan"))[2030] == pytest.approx(0.07)
    assert v.series(A("subsidi operasi"))[2030] == pytest.approx(0.125)
    assert (v.scalar(A("umur")), v.scalar(A("boleh dibangun")), v.scalar(A("tingkat diskonto"))) == (25, "tidak", 0.1)
    assert v.series(A("biaya operasi"))[2030] == 1.5


def test_excel_salah_bentuk_ditolak(tmp_path):
    f = tmp_path / "a.xlsx"
    f.write_text("bukan excel")
    with pytest.raises(SheetError, match="bukan berkas Excel"):
        read_workbook(f)
    write_workbook(tiny(), f)
    edit(f, "Data", lambda ws, col: ws.cell(1, col["Satuan"]).__setattr__("value", "Ukuran"))       # v1.1: "Unit" kini judul kolom yang sah dalam bahasa Inggris
    with pytest.raises(SheetError, match="Satuan"):
        read_workbook(f)


def test_d07_masalah_bertautan_ke_barisnya(tmp_path):
    b, f = tiny(), tmp_path / "a.xlsx"
    b.set((TECH, "Ketel", "tingkat penangkapan"), 120, "%")
    del b.cells[BASE][Addr(FLOW, "Batu bara", "harga")]
    write_workbook(b, f, problems=b.check(BASE))
    wb = load_workbook(f)
    ws, data = wb["Masalah"], wb["Data"]
    spots = {}
    for r in range(2, ws.max_row + 1):
        link = ws.cell(r, 5).hyperlink
        row = int(link.location.split("!A")[1] if link.location else link.target.split("!A")[1])
        spots[ws.cell(r, 3).value] = [data.cell(row, c).value for c in (2, 3, 4)]
    assert spots["Teknologi / Ketel / tingkat penangkapan"] == ["Teknologi", "Ketel", "tingkat penangkapan"]
    assert spots["Aliran / Batu bara / harga"] == ["Aliran", "Batu bara", "harga"]      # baris kuning yang disiapkan
    back = read_workbook(f)
    assert back.rejected == [] and plain(back.book) == plain(b)                         # baris kuning kosong diabaikan


# ---- H-08 --------------------------------------------------------------------

def test_h08_hasil_lama_bisa_dihitung_ulang(tmp_path):
    b, f = full(), tmp_path / "a.divo"
    runs = [calculate(b, s)[1] for s in ("Harga karbon", "Rencana analis", "Salinan", "Target terlalu ketat")]
    save(b, f, runs)
    b.set((FLOW, "Batu bara", "harga"), 99, "USD/GJ")    # data proyek berubah sesudahnya
    save(b, f, load_runs(f))
    for run in load_runs(f):
        got = recompute(run)
        assert got["sama"] and got["selisih"] == 0 and got["angka"] > 1000 and got["versi_berbeda"] == {}
        assert set(run.versions) == {"divo", "highs", "python", "numpy"} and run.time
    assert load_runs(f)[0].data_hash != fingerprint(load(f), "Harga karbon")


def test_h08_sidik_data_hanya_berubah_bila_skenarionya_terdampak():
    b = cement_book()
    mark = {s: fingerprint(b, s) for s in ("Acuan", "Harga karbon", "Rencana analis")}
    b.set((LIMIT, "Biomassa di Kiln lama", "maksimum"), 10, "%", scenario="Biomassa")
    assert fingerprint(b, "Acuan") == mark["Acuan"]
    assert fingerprint(b, "Harga karbon") != mark["Harga karbon"]
    assert fingerprint(b, "Rencana analis") != mark["Rencana analis"]
    b.cells[BASE][Addr(FLOW, "Batu kapur", "harga")].source = "Sumber baru"
    assert fingerprint(b, "Acuan") == mark["Acuan"]


def test_semua_variabel_punya_satuan_yang_bisa_dihitung():
    b = full()
    seen = set()
    for s, cells in b.cells.items():
        for a, v in cells.items():
            seen.add((a.kind, a.var))
            b.target(a)
    assert len(seen) > 20 and seen <= set(SPEC)
