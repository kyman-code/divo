"""v1.2 tahap 3: teknologi rendah karbon dan empat industri baru (D3-1 sampai D3-4)."""
import pytest

import divo
from divo import lct
from divo.book import BASE, Book, FlowInfo, TechInfo
from divo.examples import example
from divo.lct import LctError, Pilihan
from divo.schema import FLOW, PROJECT, TECH, Addr
from divo.store import calculate

P = lct.bawaan()
BARU = ("amonia dan pupuk", "pulp dan kertas", "tekstil", "makanan dan minuman")


def punya(industri):
    return [t for t in P.data["teknologi"] if industri in t["industri"]]


@pytest.mark.parametrize("industri", BARU)
def test_setiap_industri_baru_punya_sepuluh_teknologi_bersumber_dan_berhalaman(industri):
    got = punya(industri)
    assert len(got) >= 10
    for t in got:
        for x in t["angka"]:
            s = P.sumber(x["sumber"])
            assert s["judul"] and s["tautan"].startswith("https://") and x["hal"] and x["cek"], (t["id"], x)


def test_yang_tidak_ada_di_sumber_dibiarkan_kosong_dan_ditandai():
    """D3-4: tindakan amonia tidak punya umur di sumbernya, jadi tidak diisi perkiraan."""
    amonia = [t for t in punya("amonia dan pupuk") if t["angka"][0]["sumber"] == "lbnl-amonia"]
    assert len(amonia) >= 20 and not any(lct.angka(t, "umur") for t in amonia) and not any(map(lct.lengkap, amonia))
    kertas = [t for t in punya("pulp dan kertas") if t["angka"][0]["sumber"] == "lbnl-kertas"]
    assert len(kertas) == 23 and all(map(lct.lengkap, kertas))


def test_angka_sama_dengan_tabel_sumbernya():
    """Beberapa baris diketik ulang di sini langsung dari halaman sumbernya."""
    t = P.teknologi["kertas-shoe-press"]
    assert (lct.angka(t, "hemat", "bahan bakar")["nilai"], lct.angka(t, "hemat", "listrik")["nilai"], lct.angka(t, "investasi")["nilai"],
            lct.angka(t, "operasi")["nilai"], lct.angka(t, "umur")["nilai"]) == (1.56, -17.63, 30.24, 0.75, 25)
    t = P.teknologi["amonia-mdea"]
    assert (lct.angka(t, "hemat", "bahan bakar")["nilai"], lct.angka(t, "investasi")["nilai"], t["uang"]) == (3.52, 28.0, "CNY")
    t = P.teknologi["tekstil-isolasi"]
    assert (lct.angka(t, "hemat", "bahan bakar")["nilai"], lct.angka(t, "hemat", "listrik")["nilai"], lct.angka(t, "investasi")["nilai"]) == (4, 6.3, 5.2)
    x = lct.angka(P.teknologi["bir-kompresi-termal"], "hemat", "bahan bakar")
    assert x["satuan"] == "GJ/kL" and x["nilai"] == pytest.approx(17 * 0.009)


# ---- Menerapkan ----------------------------------------------------------------

def pabrik(produk, satuan, alat, bakar="Gas alam", per="GJ/t", pakai=10.0):
    """Proyek sekecil mungkin: satu alat proses yang memakai bahan bakar dan listrik."""
    b = Book("Uji", "Uji", "", 2025, 2025, 2026, 2030)
    b.flows = [FlowInfo(produk, "produk", satuan), FlowInfo(bakar, "energi", "TJ", "Gas alam"), FlowInfo("Listrik", "energi", "GWh")]
    b.techs = [TechInfo(alat, "Proses", produk)]
    b.set((FLOW, produk, "permintaan"), 100, satuan)
    b.set((FLOW, bakar, "harga"), 8, "USD/GJ")
    b.set((FLOW, "Listrik", "harga"), 80, "USD/MWh")
    b.set((TECH, alat, "pemakaian", bakar), pakai, per)
    b.set((TECH, alat, "pemakaian", "Listrik"), 500, per.replace("GJ", "kWh"))
    b.set((TECH, alat, "kapasitas awal"), 120, f"{satuan}/tahun")
    b.set((TECH, alat, "umur"), 30, "tahun")
    return b


def nilai(b, tech, var, item=""):
    """Dalam satuan dalam mesin: per satuan aliran (TJ/kt, GWh/kt), kg gas per kt, dan persen sebagai pecahan."""
    return divo.book.View(b, BASE).series(Addr(TECH, tech, var, item))[2025]


def test_tindakan_kertas_menghemat_menurut_angka_sumbernya():
    b = pabrik("Kertas", "kt", "Mesin kertas")
    h = lct.terapkan(b, P, "kertas-shoe-press", Pilihan(sasaran="Mesin kertas"))
    assert nilai(b, h.teknologi, "pemakaian", "Gas alam") == pytest.approx(10 - 1.56)
    assert nilai(b, h.teknologi, "pemakaian", "Listrik") == pytest.approx((500 + 17.63) / 1000)        # listriknya bertambah


def test_hemat_per_kiloliter_untuk_produk_bersatuan_volume():
    b = pabrik("Minuman", "kL", "Pemasakan", per="GJ/kL", pakai=2.0)
    h = lct.terapkan(b, P, "bir-kompresi-termal", Pilihan(sasaran="Pemasakan", harga=10, satuan_harga="USD/(kL/tahun)"))
    assert nilai(b, h.teknologi, "pemakaian", "Gas alam") == pytest.approx((2 - 17 * 0.009) / 1000)        # TJ per kL


def n2o():
    b = pabrik("Asam nitrat", "kt", "Pabrik asam nitrat")
    b.set((PROJECT, "", "cakupan gas"), "CO2e")
    b.set((TECH, "Pabrik asam nitrat", "gas proses", "N2O"), 6.0, "kg N2O/t")
    return b


def test_pengurangan_n2o_mengalikan_gas_proses_teknologi_asalnya():
    b = n2o()
    t = P.teknologi["nitrat-sekunder"]
    assert lct.angka(t, "kurangi gas", "N2O")["nilai"] == 80 and lct.sasaran(b, P, t) == ["Pabrik asam nitrat"]
    h = lct.terapkan(b, P, "nitrat-sekunder", Pilihan(sasaran="Pabrik asam nitrat", harga=5, satuan_harga="USD/(t/tahun)"))
    assert nilai(b, h.teknologi, "gas proses", "N2O") == pytest.approx(6000 * 0.2)
    assert nilai(b, "Pabrik asam nitrat", "gas proses", "N2O") == pytest.approx(6000)


def test_pengurangan_n2o_ditolak_tanpa_gas_proses():
    b = pabrik("Asam nitrat", "kt", "Pabrik asam nitrat")
    with pytest.raises(LctError, match="N2O"):
        lct.terapkan(b, P, "nitrat-sekunder", Pilihan(sasaran="Pabrik asam nitrat", harga=5, satuan_harga="USD/(t/tahun)"))


def test_porsi_valuta_asing_seratus_persen_untuk_harga_paket():
    """D3-3."""
    b = pabrik("Kertas", "kt", "Mesin kertas")
    h = lct.terapkan(b, P, "kertas-shoe-press", Pilihan(sasaran="Mesin kertas"))
    assert nilai(b, h.teknologi, "porsi valuta asing") == 1
    assert Addr(TECH, "Mesin kertas", "porsi valuta asing") not in b.cells[BASE]        # bawaannya 0, tidak perlu diisi


def test_porsi_valuta_asing_tidak_diisi_bila_harganya_diketik_sendiri():
    b = pabrik("Kertas", "kt", "Mesin kertas")
    a = lct.terapkan(b, P, "kertas-shoe-press", Pilihan(sasaran="Mesin kertas")).teknologi
    h = lct.terapkan(b, P, "kertas-sifon", Pilihan(sasaran=a, harga=3.0, satuan_harga="USD/(t/tahun)"))
    assert Addr(TECH, h.teknologi, "porsi valuta asing") not in b.cells[BASE]        # yang disalin dari alat asal pun dibuang


# ---- Empat contoh proyek --------------------------------------------------------

CONTOH = {"kertas": "pulp dan kertas", "amonia": "amonia dan pupuk", "tekstil": "tekstil", "minuman": "makanan dan minuman"}


@pytest.mark.parametrize("lang", ["id", "en"])
@pytest.mark.parametrize("kunci", CONTOH)
def test_contoh_industri_baru_dihitung_di_semua_skenario(kunci, lang):
    b = example(kunci, lang)
    assert len(b.scenarios) == 4 and b.note
    for s in b.scenarios:
        assert calculate(b, s.name)[0].tables["emisi_total"]


@pytest.mark.parametrize("kunci", CONTOH)
def test_target_emisi_contoh_bisa_dicapai(kunci):
    b = example(kunci)
    r = calculate(b, "Target emisi")[0]
    assert not r.violations and not r.conflicts


def isian(t):
    """Harga contoh untuk LCT yang sumbernya tidak memberi harga."""
    return {} if lct.angka(t, "investasi") else dict(harga=10, satuan_harga=lct.satuan_harga(t))


@pytest.mark.parametrize("kunci", CONTOH)
def test_teknologi_industrinya_bisa_dipasang_di_contohnya(kunci):
    khusus = punya(CONTOH[kunci])
    gagal = []
    for t in khusus:
        b = example(kunci)
        try:
            lct.terapkan(b, P, t["id"], Pilihan(**isian(t)))
        except LctError as e:
            gagal.append((t["id"], str(e)))
    assert not gagal


@pytest.mark.parametrize("kunci", CONTOH)
def test_contoh_tetap_dihitung_setelah_dipasangi_beberapa_lct(kunci):
    b = example(kunci)
    for t in punya(CONTOH[kunci])[::4]:
        lct.terapkan(b, P, t["id"], Pilihan(**isian(t)))
    assert calculate(b, "Harga karbon")[0].tables["emisi_total"]
