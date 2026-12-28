"""v1.2 tahap 5: mode Keuangan di aplikasi, dan lembar Excel berumus (D5-7, D5-8)."""
from copy import deepcopy

import openpyxl
import pytest

from divo import finance as fin
from divo import store
from divo.app import objects
from divo.app.objects import EditError
from divo.app.server import Api
from divo.app.session import Session
from divo.bahasa import walk
from divo.lembar import kolom
from divo.schema import SUPPLIER, TECH, Addr
from rumus_excel import Buku, Salah

SKENARIO, ACUAN = "Harga karbon", "Acuan"


def app(contoh="semen", lang="id", hitung=(ACUAN, SKENARIO)):
    a = Api(Session())
    a.s.settings.data["bahasa"] = lang                   # tanpa menulis berkas pengaturan, yang dipakai bersama oleh uji paralel
    a.s.example(contoh)
    if hitung:
        a.s.run(list(hitung))
        a.s.wait(120)
        assert all(a.s.status(s) == "terkini" for s in hitung)
    return a


def isian(a, **lain):
    """Dua paket dengan semua jenis skema, atas teknologi yang memang bertambah investasinya."""
    techs = [t["nama"] for t in a.keuangan(skenario=SKENARIO, acuan=ACUAN)["teknologi"]]
    assert len(techs) >= 2
    kredit = dict(porsi=50, bunga=10, tenor=8, tenggang=2)
    paket = [dict(nama="Satu", teknologi=techs[:1], skema=dict(kredit=kredit, hibah=dict(porsi=10), leasing=dict(porsi=20, cicilan=18, tenor=7, opsi_beli=5)),
                  jaminan=dict(jaminan=80, biaya=100, kontrak=10), tanggung=dict(investasi="esco")),
             dict(nama="Dua", teknologi=techs[1:], skema=dict(esco_bagi=dict(porsi=60, bagi=70, kontrak=12), kredit=dict(porsi=30, bunga=9, tenor=10, tenggang=0)))]
    return dict(skenario=SKENARIO, acuan=ACUAN, inflasi=3, pajak=dict(aktif=True, tarif=22), imbal=dict(pabrik=15, bank=9, esco=18), paket=paket) | lain


def test_tanpa_hasil_hitung_diminta_menghitung():
    a = app(hitung=())
    got = a.keuangan()
    assert got["hasil"] is None and "Hitung" in got["galat"] and got["skenario"] and got["acuan"] == ACUAN
    assert [s["status"] for s in got["daftar"] if s["nama"] == SKENARIO] == ["belum"]


def test_bawaan_tanpa_paket():
    a = app()
    got = a.keuangan(skenario=SKENARIO, acuan=ACUAN)
    assert not got["galat"] and not got["usang"]
    d = fin.data(a.s.result(SKENARIO), a.s.result(ACUAN))
    out = fin.evaluate(d, fin.config(d, {}))
    assert got["hasil"]["tahun"] == out.years
    pabrik = next(p for p in got["hasil"]["pihak"] if p["kunci"] == "pabrik")
    assert pabrik["arus"] == out.flows["pabrik"]
    assert [p["kunci"] for p in got["hasil"]["pihak"]] == ["pabrik"]        # pihak lain tidak ikut campur
    assert [t["nama"] for t in got["teknologi"]] == d.techs
    assert "keuangan" not in store.to_dict(a.s.book)["info"]                # hanya melihat tidak mengubah proyek


def test_simpan_bisa_diurungkan_dan_tidak_membuat_hasil_usang():
    a = app()
    isi = isian(a)
    undo = len(a.s.undo_)
    a.keu_simpan(isi)
    assert len(a.s.undo_) == undo + 1 and a.s.status(SKENARIO) == "terkini"
    a.keu_simpan(isi)                                                       # sama saja: tidak ada langkah baru
    assert len(a.s.undo_) == undo + 1
    got = a.keuangan()
    assert not got["galat"] and got["skenario"] == SKENARIO and [p["nama"] for p in got["isi"]["paket"]] == ["Satu", "Dua"]
    d = fin.data(a.s.result(SKENARIO), a.s.result(ACUAN))
    cfg = fin.config(d, isi | dict(tanggung=dict(Satu=dict(investasi="esco"))))
    out = fin.evaluate(d, cfg)
    for p in got["hasil"]["pihak"]:
        assert p["arus"] == out.flows[p["kunci"]], p["kunci"]
        assert p["npv"] == pytest.approx(fin.indicators(out, cfg)["pihak"][p["kunci"]]["npv"])
    assert [x["skema"] for x in got["hasil"]["paket"][0]["banding"]][:2] == ["campuran", "modal"]
    assert got["hasil"]["risiko"] == fin.risks(d, cfg)["baris"]
    a.undo()
    assert "keuangan" not in store.to_dict(a.s.book)["info"]


def test_isian_belum_lengkap_tetap_tersimpan_dan_dijelaskan():
    a = app()
    isi = isian(a)
    del isi["paket"][0]["skema"]["kredit"]["bunga"]
    a.keu_simpan(isi)
    got = a.keuangan()
    assert got["hasil"] is None and "Satu" in got["galat"] and "bunga" in got["galat"]
    assert got["isi"]["paket"][0]["skema"]["kredit"]["tenor"] == 8


def test_isian_yang_bukan_bentuknya_dibuang():
    a = app()
    a.keu_simpan(dict(skenario=SKENARIO, paket=[dict(nama="x" * 500, teknologi="bukan daftar", skema=dict(aneh=dict(porsi=1), kredit=dict(porsi=float("inf"), jahat="y")))],
                      inflasi=[1], tambahan="abaikan"))
    isi = a.s.book.keuangan
    assert "tambahan" not in isi and len(isi["paket"][0]["nama"]) <= 100 and isi["paket"][0]["teknologi"] == []
    assert list(isi["paket"][0]["skema"]) == ["kredit"] and isi["paket"][0]["skema"]["kredit"] == {}
    assert isi.get("inflasi") is None


def test_tersimpan_di_berkas_proyek(tmp_path):
    a = app()
    a.keu_simpan(isian(a))
    path = tmp_path / "uang.divo"
    a.s.save(path)
    b = store.load(path)
    assert b.keuangan == a.s.book.keuangan and b.keuangan["paket"]


def test_ganti_nama_ikut_di_pengaturan():
    a = app("pasokan", hitung=())
    a.keu_simpan(dict(skenario="Pasokan dan permintaan", acuan=ACUAN,
                      paket=[dict(nama="Surya", teknologi=["PLTS atap"], skema=dict(ppa=dict(tarif=50, kontrak=20, pemasok=["Kontrak PLTS (PPA)"])))]))
    a.s.change("t", lambda b: objects.rename(b, objects.key(TECH, "PLTS atap"), "Surya atap"))
    a.s.change("s", lambda b: objects.rename(b, objects.key(SUPPLIER, "Kontrak PLTS (PPA)"), "PPA surya"))
    a.scenario("nama", "Pasokan dan permintaan", new="Gabungan")
    a.scenario("nama", ACUAN, new="Dasar")
    isi = a.s.book.keuangan
    assert isi["paket"][0]["teknologi"] == ["Surya atap"] and isi["paket"][0]["skema"]["ppa"]["pemasok"] == ["PPA surya"]
    assert (isi["skenario"], isi["acuan"]) == ("Gabungan", "Dasar")


def test_biaya_modal_disalin_ke_tingkat_diskonto():
    a = app()
    isi = isian(a)
    a.keu_simpan(isi)
    d = fin.data(a.s.result(SKENARIO), a.s.result(ACUAN))
    want = fin.capital_cost(d, fin.config(d, isi))
    undo = len(a.s.undo_)
    got = a.keu_biaya_modal()
    assert got["jumlah"] == len(d.techs) and len(a.s.undo_) == undo + 1
    for p in isi["paket"]:
        for t in p["teknologi"]:
            v = a.s.book.cells[SKENARIO][Addr(TECH, t, "tingkat diskonto")]
            assert v.way == "tetap" and v.number == pytest.approx(100 * want[p["nama"]], abs=1e-4) and "Keuangan" in v.source
    assert a.s.status(SKENARIO) == "usang" and a.keuangan()["usang"] == [SKENARIO]


def test_biaya_modal_tanpa_paket_ditolak():
    a = app()
    with pytest.raises(EditError, match="paket"):
        a.keu_biaya_modal()


# ---- Lembar Excel berumus -----------------------------------------------------

def ekspor(a, tmp_path, lang="id"):
    path = tmp_path / f"keuangan-{lang}.xlsx"
    a.keu_ekspor(str(path), True, lang)
    return path


def baris(buku, lembar, label):
    """Angka di baris berlabel itu, menurut kolom tahun; dihitung dari rumusnya."""
    cells = buku.cells[lembar]
    r = next(r for (c, r), v in cells.items() if c == 1 and v == label)
    n = max(c for c, row in cells if row == r)
    return [buku.value(lembar, f"{kolom(c)}{r}") for c in range(2, n + 1)]


def cocok(buku, a, shock=None):
    d = fin.data(a.s.result(SKENARIO), a.s.result(ACUAN))
    cfg = fin.config(d, a.s.book.keuangan | dict(tanggung={p["nama"]: p.get("tanggung", {}) for p in a.s.book.keuangan["paket"]}))
    out = fin.evaluate(d, cfg, shock)
    names = fin.PARTY_NAMES
    ind = fin.indicators(out, cfg)
    for p in fin.PARTIES:
        got = baris(buku, "Arus kas", f"Arus kas {names[p]}")
        assert got == pytest.approx(out.flows[p], abs=1e-6, rel=1e-9), p
        if not any(out.flows[p]):
            continue
        npv, irr, balik = baris(buku, "Indikator", names[p])
        assert npv == pytest.approx(ind["pihak"][p]["npv"], rel=1e-9, abs=1e-6), p
        assert (irr == "–") if ind["pihak"][p]["irr"] is None else irr == pytest.approx(ind["pihak"][p]["irr"], abs=1e-6), p
        assert balik == (ind["pihak"][p]["balik"] if ind["pihak"][p]["balik"] is not None else "–"), p
    for name, of in ind["dscr"].items():
        low, mean = baris(buku, "Indikator", f"DSCR {name}")
        assert (low, mean) == (pytest.approx(of["terendah"]), pytest.approx(of["rata"])), name


def test_excel_berumus_sama_dengan_divo(tmp_path):
    a = app()
    a.keu_simpan(isian(a))
    path = ekspor(a, tmp_path)
    wb = openpyxl.load_workbook(path)
    assert wb.sheetnames == ["Baca dulu", "Asumsi", "Dasar", "Arus kas", "Indikator", "Risiko", "Perbandingan"]
    formulas = sum(1 for ws in wb for row in ws.iter_rows() for c in row if str(c.value).startswith("="))
    assert formulas > 500
    teks = [str(c.value) for row in wb["Baca dulu"].iter_rows() for c in row if c.value]
    assert any("nasihat investasi" in t for t in teks)
    cocok(Buku(path), a)


@pytest.mark.parametrize("guncangan", [dict(investasi=20), dict(terlambat=2), dict(kinerja=-20), dict(energi=-30), dict(kurs=25), dict(bunga=3),
                                       dict(produksi=-25), dict(karbon=-100), dict(investasi=15, terlambat=1, bunga=2, produksi=-10)])
def test_guncangan_di_lembar_asumsi_dihitung_oleh_rumus(tmp_path, guncangan):
    a = app()
    a.keu_simpan(isian(a))
    buku = Buku(ekspor(a, tmp_path))
    for key, value in guncangan.items():
        name, _, unit = fin.RISKS[key]
        r = next(r for (c, r), v in buku.cells["Asumsi"].items() if c == 1 and v == f"{name} ({unit})")
        buku.set("Asumsi", f"B{r}", value)
    cocok(buku, a, guncangan)


def test_excel_ppa_dan_berbahasa_inggris(tmp_path):
    a = app("pasokan", hitung=(ACUAN, "Pasokan dan permintaan"))
    got = a.keuangan(skenario="Pasokan dan permintaan", acuan=ACUAN)
    techs = [t["nama"] for t in got["teknologi"]]
    a.keu_simpan(dict(skenario="Pasokan dan permintaan", acuan=ACUAN, inflasi=2,
                      paket=[dict(nama="Surya", teknologi=["PLTS atap"], skema=dict(ppa=dict(tarif=60, satuan="USD/MWh", kenaikan=2, kontrak=15, pemasok=["Kontrak PLTS (PPA)"])))]))
    assert "PLTS atap" in techs and not a.keuangan()["galat"]
    path = ekspor(a, tmp_path, "en")
    wb = openpyxl.load_workbook(path)
    assert wb.sheetnames == ["Read me", "Assumptions", "Base data", "Cash flow", "Indicators", "Risk", "Comparison"]
    buku = Buku(path)
    d = fin.data(a.s.result("Pasokan dan permintaan"), a.s.result(ACUAN))
    cfg = fin.config(d, a.s.book.keuangan)
    out = fin.evaluate(d, cfg)
    assert baris(buku, "Cash flow", "Cash flow Factory") == pytest.approx(out.flows["pabrik"], abs=1e-6, rel=1e-9)
    assert baris(buku, "Cash flow", "Cash flow Developer") == pytest.approx(out.flows["pengembang"], abs=1e-6, rel=1e-9)


def test_ekspor_tanpa_hasil_ditolak(tmp_path):
    a = app(hitung=())
    with pytest.raises(EditError):
        a.keu_ekspor(str(tmp_path / "x.xlsx"), True)


def test_bawaan_memilih_skenario_yang_menambah_investasi():
    a = app(hitung=(ACUAN, "Harga karbon saja", SKENARIO))
    got = a.keuangan()
    assert got["acuan"] == ACUAN and got["teknologi"], got["skenario"]


def test_pesan_dan_label_ikut_bahasa_inggris(tmp_path):
    a = app()
    isi = isian(a)
    a.keu_simpan(isi | dict(paket=[dict(isi["paket"][0], skema=dict(kredit=dict(porsi=50)))]))
    pesan = walk([a.keuangan()["galat"]], "en", ",")[0]
    assert "interest (% per year)" in pesan and "tenor (years)" in pesan and "bunga" not in pesan
    a.keu_simpan(isi)
    wb = openpyxl.load_workbook(ekspor(a, tmp_path, "en"))
    label = [str(row[0].value) for row in wb["Cash flow"].iter_rows() if row[0].value]
    assert "Outside packages" in label and not [x for x in label if "Di luar paket" in x]
