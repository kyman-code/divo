"""Tahap 5 v1.2: mode Keuangan. Setiap angka dicocokkan dengan hitungan terpisah dari tabel hasil."""
from functools import lru_cache

import pytest

from divo import analysis as an
from divo import finance as fin
from divo.examples import example
from divo.store import calculate

PIHAK = ("pabrik", "bank", "leasing", "esco", "pengembang", "hibah")


@lru_cache(maxsize=None)
def hasil(contoh, skenario):
    return calculate(example(contoh), skenario)[1]


@lru_cache(maxsize=None)
def data(contoh="semen", skenario="Harga karbon", acuan="Acuan"):
    return fin.data(hasil(contoh, skenario), hasil(contoh, acuan))


def semua(d, nama="Proyek", **skema):
    """Satu paket berisi semua teknologi yang berinvestasi, dengan skema yang diberikan."""
    paket = dict(nama=nama, teknologi=list(d.techs), skema=skema)
    return fin.config(d, dict(paket=[paket]))


def jumlah_pihak(out, i):
    return sum(out.flows[p][i] for p in PIHAK)


def sama(a, b, tol=1e-6):
    assert len(a) == len(b)
    for i, (x, y) in enumerate(zip(a, b)):
        assert x == pytest.approx(y, abs=tol, rel=1e-9), i


def tabel(contoh, skenario):
    return an.model(hasil(contoh, skenario))


def test_penghematan_sama_dengan_selisih_biaya_model():
    d = data()
    s, r = tabel("semen", "Harga karbon"), tabel("semen", "Acuan")
    for i, (a, b) in enumerate(zip(s.tables["biaya"], r.tables["biaya"])):
        assert d.saving["energi"][i] + d.saving["bahan"][i] == pytest.approx(b["energi_bahan"] - a["energi_bahan"], abs=1e-6)
        assert d.saving["karbon"][i] == pytest.approx(b["pajak_karbon"] - a["pajak_karbon"], abs=1e-6)
        operasi = lambda x: x["operasi"] + x.get("operasi_tetap", 0) - x["subsidi_operasi"]
        assert d.saving["operasi"][i] == pytest.approx(operasi(b) - operasi(a), abs=1e-6)
    assert d.years[0] == 2025 and d.end == 2050


def test_skenario_sama_dengan_acuan_semuanya_nol():
    d = data("semen", "Acuan")
    cfg = fin.config(d, {})
    out = fin.evaluate(d, cfg)
    assert d.techs == [] and all(abs(v) < 1e-9 for p in PIHAK for v in out.flows[p])
    ind = fin.indicators(out, cfg)
    assert ind["pihak"]["pabrik"] == dict(npv=0.0, irr=None, balik=None)


def test_modal_sendiri_dengan_inflasi():
    d = data()
    cfg = semua(d)
    cfg["inflasi"] = 3.0
    out = fin.evaluate(d, cfg)
    n = d.end - d.years[0] + 1
    for i in range(n):
        hemat = sum(d.saving[k][i] for k in d.saving)
        modal = sum(x.get(d.years[i], 0.0) for x in d.capex.values())
        assert out.flows["pabrik"][i] == pytest.approx((hemat - modal) * 1.03 ** i, abs=1e-6)
        assert jumlah_pihak(out, i) == out.flows["pabrik"][i]


def test_sesudah_tahun_akhir_diteruskan_sampai_umur_habis():
    d = data()
    cfg = semua(d)
    out = fin.evaluate(d, cfg)
    akhir = max(tahun + umur - 1 for _, tahun, nilai, umur in d.assets if nilai > 0 and tahun + umur > d.end)
    assert out.years[-1] >= akhir > d.end
    hidup = lambda y: sum(nilai for _, tahun, nilai, umur in d.assets if nilai > 0 and tahun <= y < tahun + umur)
    n = d.end - d.years[0]
    dasar = sum(d.saving[k][n] for k in d.saving if k != "penutupan")
    for y in (d.end + 1, d.end + 7):
        i = y - d.years[0]
        assert out.flows["pabrik"][i] == pytest.approx(dasar * hidup(y) / hidup(d.end), rel=1e-9)


def anuitas(pokok, bunga, n):
    return pokok / n if not bunga else pokok * bunga / (1 - (1 + bunga) ** -n)


def modal_tambahan(d, tahun):
    return sum(max(0.0, x.get(tahun, 0.0)) for x in d.capex.values())


def test_kredit_sama_dengan_anuitas_dan_tidak_mengubah_jumlah():
    d = data()
    dasar = fin.evaluate(d, semua(d))
    out = fin.evaluate(d, semua(d, kredit=dict(porsi=70, bunga=10, tenor=8, tenggang=2)))
    bank = [0.0] * len(out.years)
    for c in range(d.years[0], d.end + 1):
        pokok = 0.7 * modal_tambahan(d, c)
        bank[c - d.years[0]] -= pokok
        for k in range(1, 9):
            bayar = pokok * 0.10 if k <= 2 else anuitas(pokok, 0.10, 6)
            bank[c + k - d.years[0]] += bayar
    sama(out.flows["bank"], bank)
    sama([jumlah_pihak(out, i) for i in range(len(out.years))], dasar.flows["pabrik"][:len(out.years)])


def test_leasing():
    d = data()
    out = fin.evaluate(d, semua(d, leasing=dict(porsi=100, cicilan=18, tenor=7, opsi_beli=5)))
    lessor = [0.0] * len(out.years)
    for c in range(d.years[0], d.end + 1):
        nilai = modal_tambahan(d, c)
        lessor[c - d.years[0]] -= nilai
        for k in range(1, 8):
            lessor[c + k - d.years[0]] += 0.18 * nilai
        lessor[c + 7 - d.years[0]] += 0.05 * nilai
    sama(out.flows["leasing"], lessor)


def test_esco_bagi_hasil():
    d = data()
    out = fin.evaluate(d, semua(d, esco_bagi=dict(porsi=100, bagi=60, kontrak=10)))
    esco = [0.0] * len(out.years)
    for i, y in enumerate(out.years):
        terpasang = sum(modal_tambahan(d, c) for c in range(d.years[0], min(y, d.end) + 1))
        dalam = sum(modal_tambahan(d, c) for c in range(d.years[0], min(y, d.end) + 1) if y < c + 10)
        hemat = out.saving["Proyek"][i]
        esco[i] = -modal_tambahan(d, y) + (0.6 * max(0.0, hemat) * dalam / terpasang if terpasang else 0.0)
    sama(out.flows["esco"], esco)


def test_ppa_dari_teknologi_dan_hibah():
    d = data("pasokan", "Pasokan dan permintaan")
    energi = {y: q for y, q in d.output["PLTS atap"].items()}
    cfg = fin.config(d, dict(paket=[dict(nama="PLTS", teknologi=["PLTS atap"], skema=dict(ppa=dict(porsi=100, tarif=60, satuan="USD/MWh", kenaikan=2, kontrak=15)))]))
    out = fin.evaluate(d, cfg)
    mulai = min(t for t, x in d.capex["PLTS atap"].items() if x > 0)
    for i, y in enumerate(out.years[:d.end - d.years[0] + 1]):
        bayar = 60 * 1.02 ** (y - mulai) * energi.get(y, 0.0) if mulai <= y < mulai + 15 else 0.0      # GWh x USD/MWh = ribu USD
        modal = max(0.0, d.capex["PLTS atap"].get(y, 0.0))
        assert out.flows["pengembang"][i] == pytest.approx(bayar - modal, abs=1e-6), y
    hibah = fin.evaluate(d, fin.config(d, dict(paket=[dict(nama="PLTS", teknologi=["PLTS atap"], skema=dict(hibah=dict(porsi=25)))])))
    sama(hibah.flows["hibah"][:3], [-0.25 * max(0.0, d.capex["PLTS atap"].get(d.years[0] + k, 0.0)) for k in range(3)])


def test_ppa_dari_pemasok_kontrak_mengganti_pembayaran_model():
    d = data("pasokan", "Pasokan dan permintaan")
    nama = "Kontrak PLTS (PPA)"
    dasar = fin.evaluate(d, fin.config(d, {}))
    cfg = fin.config(d, dict(paket=[dict(nama="Kontrak", teknologi=[], skema=dict(ppa=dict(porsi=100, tarif=50, satuan="USD/MWh", kenaikan=0, kontrak=40, pemasok=[nama], investasi=4000)))]))
    out = fin.evaluate(d, cfg)
    for i, y in enumerate(d.years[:d.end - d.years[0] + 1]):
        q, dibayar = d.suppliers[nama].get(y, (0.0, 0.0))
        assert out.flows["pabrik"][i] == pytest.approx(dasar.flows["pabrik"][i] + dibayar - 50 * q, abs=1e-6), y
        assert out.flows["pengembang"][i] == pytest.approx(50 * q - (4000 if i == 0 else 0), abs=1e-6), y


def test_jaminan_menutup_kekurangan_kinerja():
    d = data()
    paket = dict(nama="Proyek", teknologi=list(d.techs), skema={}, jaminan=dict(jaminan=100, biaya=500, kontrak=10))
    cfg = fin.config(d, dict(paket=[paket]))
    dasar, turun = fin.evaluate(d, cfg), fin.evaluate(d, cfg, dict(kinerja=-20))
    awal = min(t for x in d.capex.values() for t, v in x.items() if v > 0) - d.years[0]
    for i in range(awal, awal + 10):
        if dasar.saving["Proyek"][i] > 0:
            assert turun.flows["pabrik"][i] == pytest.approx(dasar.flows["pabrik"][i], abs=1e-6)
        assert dasar.flows["esco"][i] == pytest.approx(500, abs=1e-6)
    assert turun.flows["pabrik"][awal + 12] < dasar.flows["pabrik"][awal + 12]


def test_pajak_dan_penyusutan():
    d = data()
    cfg = semua(d)
    tanpa = fin.evaluate(d, cfg)
    cfg["pajak"] = dict(aktif=True, tarif=22)
    out = fin.evaluate(d, cfg)
    for i, y in enumerate(out.years[:20]):
        susut = sum(nilai / umur for _, tahun, nilai, umur in d.assets if tahun <= y < tahun + umur)
        assert out.flows["pabrik"][i] == pytest.approx(tanpa.flows["pabrik"][i] - 0.22 * (out.saving["Proyek"][i] + out.saving[""][i] - susut), abs=1e-6), y


def test_npv_irr_balik_modal():
    assert fin.npv([-100, 110], 0.10) == pytest.approx(0.0)
    assert fin.irr([-100, 110]) == pytest.approx(0.10)
    assert fin.irr([-1000] + [300] * 5) == pytest.approx(0.152382, abs=1e-5)
    assert fin.irr([100, 100]) is None and fin.irr([0, 0]) is None
    assert fin.payback([2025, 2026, 2027, 2028], [-100, 40, 40, 40]) == 3
    assert fin.payback([2025, 2026], [-100, 40]) is None and fin.payback([2025, 2026], [5, 40]) is None


def test_dscr_penghematan_paket_dibagi_cicilan():
    d = data()
    cfg = semua(d, kredit=dict(porsi=50, bunga=8, tenor=5, tenggang=0))
    out = fin.evaluate(d, cfg)
    rasio = [s / c for s, c in zip(out.saving["Proyek"], out.debt["Proyek"]) if c > 0]
    ind = fin.indicators(out, cfg)
    assert ind["dscr"]["Proyek"]["terendah"] == pytest.approx(min(rasio)) and ind["dscr"]["Proyek"]["rata"] == pytest.approx(sum(rasio) / len(rasio))


KRD = dict(porsi=70, bunga=10, tenor=8, tenggang=1)


def test_risiko_bunga_hanya_memindahkan_uang():
    d = data()
    cfg = semua(d, kredit=KRD)
    r = {x["risiko"]: x for x in fin.risks(d, cfg)["baris"]}
    assert r["bunga"]["npv"]["pabrik"] < 0 < r["bunga"]["npv"]["bank"]
    dasar, naik = fin.evaluate(d, cfg), fin.evaluate(d, cfg, dict(bunga=2))
    sama([jumlah_pihak(naik, i) for i in range(len(naik.years))], [jumlah_pihak(dasar, i) for i in range(len(dasar.years))])
    assert set(r) == {"investasi", "terlambat", "kinerja", "energi", "kurs", "bunga", "produksi", "karbon", "gagal_bayar"}
    assert r["gagal_bayar"]["npv"] is None and r["gagal_bayar"]["catatan"]


def test_investasi_membengkak_ditanggung_yang_membayar():
    d = data()
    r = {x["risiko"]: x for x in fin.risks(d, semua(d, kredit=KRD))["baris"]}
    assert r["investasi"]["npv"]["pabrik"] < 0 and r["investasi"]["npv"]["bank"] == pytest.approx(0, abs=1e-6)
    esco = {x["risiko"]: x for x in fin.risks(d, semua(d, esco_bagi=dict(porsi=100, bagi=80, kontrak=12)))["baris"]}
    assert esco["investasi"]["npv"]["esco"] < 0 and esco["investasi"]["npv"]["pabrik"] == pytest.approx(0, abs=1e-6)


def test_penanggung_pilihan_menyerap_seluruh_perubahan():
    d = data()
    cfg = semua(d, kredit=KRD)
    cfg["tanggung"] = {"Proyek": {"kinerja": "esco"}}
    baris = {x["risiko"]: x for x in fin.risks(d, cfg)["baris"]}["kinerja"]
    assert baris["npv"]["esco"] < 0
    assert baris["npv"]["pabrik"] == pytest.approx(0, abs=1e-6) or baris["npv"]["pabrik"] < 0      # sisanya hanya dari bagian di luar paket
    assert baris["npv"]["bank"] == pytest.approx(0, abs=1e-6)


def test_tanpa_tanggung_dan_terlambat():
    d = data()
    cfg = semua(d)
    dasar, telat = fin.evaluate(d, cfg), fin.evaluate(d, cfg, dict(terlambat=2))
    awal = min(t for x in d.capex.values() for t, v in x.items() if v > 0) - d.years[0]
    hilang = dasar.saving["Proyek"][awal] + dasar.saving[""][awal]                 # tahun pertama belum ada yang beroperasi
    assert telat.flows["pabrik"][awal] == pytest.approx(dasar.flows["pabrik"][awal] - hilang, abs=1e-6)
    for i, y in enumerate(dasar.years[awal:25], awal):                              # hanya yang dibangun dua tahun sebelumnya yang sudah menghasilkan
        terpasang = sum(modal_tambahan(d, c) for c in range(d.years[0], y + 1))
        beroperasi = sum(modal_tambahan(d, c) for c in range(d.years[0], y - 1))
        hemat = dasar.saving["Proyek"][i] + dasar.saving[""][i]
        assert telat.flows["pabrik"][i] - dasar.flows["pabrik"][i] == pytest.approx((beroperasi / terpasang - 1) * hemat, abs=1e-6), y


def test_bandingkan_skema_dan_biaya_modal():
    d = data()
    cfg = semua(d, kredit=dict(porsi=0, bunga=10, tenor=8, tenggang=1), esco_bagi=dict(porsi=0, bagi=80, kontrak=12))
    cfg["imbal"] = dict(pabrik=15.0)
    cfg["inflasi"] = 3.0
    hasil_ = {x["skema"]: x for x in fin.compare(d, cfg)["Proyek"]}
    assert set(hasil_) == {"campuran", "modal", "kredit", "esco_bagi"}
    assert hasil_["campuran"]["npv"] == pytest.approx(hasil_["modal"]["npv"])
    penuh = semua(d, kredit=dict(porsi=100, bunga=10, tenor=8, tenggang=1))
    penuh |= dict(imbal=dict(pabrik=15.0), inflasi=3.0)
    assert hasil_["kredit"]["npv"] == pytest.approx(fin.indicators(fin.evaluate(d, penuh), penuh)["pihak"]["pabrik"]["npv"] - fin.indicators(fin.evaluate(d, penuh), penuh, paket="")["pihak"]["pabrik"]["npv"])
    campur = semua(d, kredit=dict(porsi=60, bunga=10, tenor=8, tenggang=1))
    campur |= dict(imbal=dict(pabrik=15.0), inflasi=3.0)
    assert fin.capital_cost(d, campur)["Proyek"] == pytest.approx((0.6 * 0.10 + 0.4 * 0.15 + 1) / 1.03 - 1)


@pytest.mark.parametrize("skema,pesan", [
    (dict(kredit=dict(porsi=70, tenor=8)), "bunga"),
    (dict(kredit=dict(porsi=70, bunga=10, tenor=2, tenggang=2)), "tenggang"),
    (dict(kredit=KRD, hibah=dict(porsi=40)), "100"),
    (dict(ppa=dict(porsi=100, tarif=60, kontrak=10, pemasok=["tidak ada"])), "tidak ada"),
])
def test_isian_yang_salah_disebut_paketnya(skema, pesan):
    with pytest.raises(fin.FinError) as e:
        semua(data(), **skema)
    assert "Proyek" in str(e.value) and pesan in str(e.value)


def test_teknologi_di_dua_paket_ditolak_dan_yang_sudah_hilang_diabaikan():
    d = data()
    satu = d.techs[0]
    with pytest.raises(fin.FinError):
        fin.config(d, dict(paket=[dict(nama="A", teknologi=[satu]), dict(nama="B", teknologi=[satu])]))
    cfg = fin.config(d, dict(paket=[dict(nama="A", teknologi=["sudah dihapus", satu])]))
    assert cfg["paket"][0]["teknologi"] == [satu]


KONTRAK = "Kontrak PLTS (PPA)"


def paket_kontrak(porsi):
    return dict(nama="Kontrak", teknologi=[], skema=dict(ppa=dict(porsi=porsi, tarif=50, satuan="USD/MWh", kontrak=40, pemasok=[KONTRAK], investasi=4000)))


def test_ppa_pemasok_sebagian():
    d = data("pasokan", "Pasokan dan permintaan")
    dasar = fin.evaluate(d, fin.config(d, {}))
    out = fin.evaluate(d, fin.config(d, dict(paket=[paket_kontrak(40)])))
    for i, y in enumerate(d.years[:d.end - d.years[0] + 1]):
        q, dibayar = d.suppliers[KONTRAK].get(y, (0.0, 0.0))
        assert out.flows["pabrik"][i] == pytest.approx(dasar.flows["pabrik"][i] + 0.4 * (dibayar - 50 * q), abs=1e-6), y


def test_harga_kontrak_tidak_ikut_guncangan_harga_energi():
    d = data("pasokan", "Pasokan dan permintaan")
    cfg = fin.config(d, {})
    dasar, turun = fin.evaluate(d, cfg), fin.evaluate(d, cfg, dict(energi=-20))
    s, r = tabel("pasokan", "Pasokan dan permintaan"), tabel("pasokan", "Acuan")
    energi = lambda m, y, jenis: sum(b["belanja"] + b["biaya_beban"] for b in m.purchases(y) if m.p.flow[b["aliran"]].kind == "energi" and (b["jenis"] == "kontrak") == jenis)
    for i, y in enumerate(d.years[:d.end - d.years[0] + 1]):
        bukan_kontrak = energi(r, y, False) - energi(s, y, False)
        assert turun.flows["pabrik"][i] - dasar.flows["pabrik"][i] == pytest.approx(-0.2 * bukan_kontrak, abs=1e-6), y


def test_jaminan_atas_penghematan_negatif_tidak_membayar():
    d = data()
    paket = dict(nama="Proyek", teknologi=list(d.techs), skema={}, jaminan=dict(jaminan=80, kontrak=25))
    out = fin.evaluate(d, fin.config(d, dict(paket=[paket])))
    assert any(x < 0 for x in out.saving["Proyek"]) and all(abs(v) < 1e-9 for v in out.flows["esco"])
