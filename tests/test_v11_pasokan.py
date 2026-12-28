"""v1.1 tahap 4: modul pasokan energi, REC, dan Scope 2 dua basis di mesin hitung."""
import pytest

from cases import YEAR0, acak_pasokan, pasokan_divo
from divo import PURCHASE, REST, EmissionLimit, Flow, Project, ShareLimit, StockLimit, Supplier, Technology, optimize
from divo.model import DataError
from divo.run import Plan, account, copy_to_plan
from manual_pasokan import hitung


@pytest.mark.parametrize("awal", range(0, 400, 25))
def test_p7_sama_dengan_hitungan_pembanding(awal):
    """400 proyek acak, setiap tahun: biaya, biaya beban, REC, pembelian setiap pemasok, kapasitas berjalan, dan emisi kedua basis."""
    for seed in range(awal, awal + 25):
        d = acak_pasokan(seed)
        ref, r = hitung(d), optimize(pasokan_divo(d))
        for y, q in enumerate(ref):
            year = YEAR0 + y
            if q is None:
                assert r.conflicts and r.conflicts[0]["tahun"] == year, seed
                break
            b, e = r.tables["biaya"][y], r.tables["emisi_total"][y]
            beli = {x["pemasok"]: x["jumlah"] for x in r.tables["pembelian"] if x["tahun"] == year and x["aliran"] == "listrik"}
            jalan = dict.fromkeys(q["jalan"], 0.0)
            for a in r.tables["aktivitas"]:
                if a["tahun"] == year and a["teknologi"] in jalan:
                    jalan[a["teknologi"]] += a["aktivitas"]
            pairs = [("biaya", b["tujuan"], q["biaya"]), ("beban", b["beban_daya"], q["beban"]), ("rec", b["rec"], q["belanja_rec"]), ("scope 1", e["scope1"], q["scope1"]),
                     ("lokasi", e["scope2"], q["lokasi"]), ("pasar", e["scope2_pasar"], q["pasar"])]
            pairs += [(n, beli[PURCHASE if n == "Beli" else n], v) for n, v in q["beli"].items()] + [(n, jalan[n], v) for n, v in q["jalan"].items()]
            for name, a, z in pairs:
                assert abs(a - z) <= 1e-6 * max(100, abs(z)), (seed, year, name, a, z)
        else:
            assert not r.conflicts, seed


def sama(a, b, seed):
    for t in ("biaya", "emisi_total", "neraca", "pembelian"):
        assert len(a.tables[t]) == len(b.tables[t])
        for x, z in zip(a.tables[t], b.tables[t]):
            for k, v in x.items():                       # REC mana menutup pembelian mana boleh berbeda; jumlahnya tidak
                if isinstance(v, float) and (x.get("jenis"), k) != ("rec", "scope2_pasar"):
                    assert abs(v - z[k]) <= 1e-5 * max(100, abs(v)), (seed, t, k, x, z)


@pytest.mark.parametrize("awal", range(0, 80, 10))
def test_t106_rencana_dari_hasil_optimasi_memberi_hasil_yang_sama(awal):
    """Hasil optimasi disalin menjadi rencana, lalu dihitung dengan accounting penuh, pasokan ditetapkan, dan permintaan ditetapkan."""
    for seed in range(awal, awal + 10):
        p = pasokan_divo(acak_pasokan(seed))
        r = optimize(p)
        if r.conflicts:
            continue
        plan = copy_to_plan(r)
        sama(r, account(p, plan), seed)
        sama(r, optimize(p, plan=plan, fixed=({"listrik", "uap", "batu bara"}, {t.name for t in p.techs if t.process == "Pasokan"})), seed)
        sama(r, optimize(p, plan=plan, fixed=({"produk"}, {"Pabrik"})), seed)


# ---- Hitungan tangan --------------------------------------------------------

def pabrik(suppliers=(), techs=(), limits=(), last=2025, listrik=None, **kw):
    """Pabrik yang memakai 87,6 GWh listrik setahun. PLN 70 per GWh, 0,8 kt CO2 per GWh."""
    pln = dict(price=70.0, ef_scope2=0.8) | (listrik or {})
    return Project("tangan", 2025, last, [Flow("produk", "kt", "produk", demand=876.0), Flow("listrik", "GWh", "energi", **pln), Flow("bara", "TJ", "energi", price=4.0, ef_fossil=0.1)],
                   [Technology("Pabrik", "proses", "produk", {"produk": 1.0}, {"listrik": 0.1}, existing={2025: 876.0}, life=30), *techs], list(limits), suppliers=list(suppliers), **kw)


def beli(r, name, col="jumlah", year=2025):
    return next(x[col] for x in r.tables["pembelian"] if x["tahun"] == year and x["pemasok"] == name and x["aliran"] == "listrik")


def total(r, year=2025):
    return next(x for x in r.tables["emisi_total"] if x["tahun"] == year), next(x for x in r.tables["biaya"] if x["tahun"] == year)


def test_tangan_pln_tarif_beban_dan_dua_basis():
    """Faktor beban 80%: 1 MW memberi 7,008 GWh, jadi 87,6 GWh butuh 12,5 MW. Tarif 87,6 x 70 = 6.132; beban 12,5 x 60 = 750.
    Lokasi 87,6 x 0,8 = 70,08; pasar 87,6 x 0,7 = 61,32."""
    r = optimize(pabrik(listrik=dict(charge=60.0, load=7.008, ef_market=0.7)))
    e, b = total(r)
    assert beli(r, PURCHASE) == pytest.approx(87.6) and beli(r, PURCHASE, "daya") == pytest.approx(12.5)
    assert (b["energi_bahan"], b["beban_daya"], b["biaya_sistem"]) == pytest.approx((6882, 750, 6882))
    assert (e["scope1"], e["scope2"], e["scope2_pasar"]) == pytest.approx((0, 70.08, 61.32))


def test_tangan_pln_daya_tersambung_tetap_dibayar_dan_batas_daya():
    """Tersambung 15 MW: tetap dibayar 15 x 60 = 900. Batas 10 MW hanya memberi 70,08 GWh, jadi batasnya dilanggar 17,52 GWh."""
    r = optimize(pabrik(listrik=dict(charge=60.0, load=7.008, connected=15.0)))
    assert total(r)[1]["beban_daya"] == pytest.approx(900)
    r = optimize(pabrik(listrik=dict(load=7.008, power_max=10.0)))
    (v,) = r.violations
    assert v["batas"] == "Batas daya Beli listrik" and v["besar"] == pytest.approx(17.52)


def captive(**kw):
    """1 GWh per tahun: investasi 300 umur 20 tanpa bunga = 15; batu bara 10 TJ x 4 = 40; operasi 5. Jumlah 60, di bawah PLN 70. CO2 1 kt."""
    return Technology("Captive", "Pembangkit", "listrik", {"listrik": 1.0}, {"bara": 10.0}, **(dict(invest=300.0, life=20, discount=0.0, opex=5.0) | kw))


def test_tangan_captive_lebih_murah_dari_pln():
    r = optimize(pabrik(techs=[captive()], limits=[StockLimit("Kapasitas captive", ["Captive"], None, 50.0)]))
    e, b = total(r)
    assert beli(r, PURCHASE) == pytest.approx(37.6)
    assert (b["cicilan_semua"], b["operasi"], b["energi_bahan"]) == pytest.approx((750, 250, 2000 + 37.6 * 70))
    assert (e["scope1"], e["scope2"]) == pytest.approx((50, 37.6 * 0.8))
    # Harga karbon 100 per kt atas Scope 1 saja: captive 60 + 100 = 160, jadi tidak dibangun
    assert beli(optimize(pabrik(techs=[captive()], carbon_price=100.0)), PURCHASE) == pytest.approx(87.6)


def test_tangan_captive_stok_awal_diganti_saat_umurnya_habis():
    """Captive 2006 berumur 20 tahun habis pada 2026. Investasi baru 600 / 20 = 30 membuatnya 75, kalah dari PLN 70."""
    r = optimize(pabrik(techs=[captive(existing={2006: 87.6}, invest=600.0)], last=2026))
    assert beli(r, PURCHASE) == pytest.approx(0, abs=1e-9) and beli(r, PURCHASE, year=2026) == pytest.approx(87.6)


def test_tangan_plts_atap_dan_batas_serapan():
    """PLTS 16% x 8.760 jam = 1,4016 GWh per MW; investasi 1.000 per MW umur 25 tanpa bunga = 40 per MW, atau 28,54 per GWh, di bawah PLN.
    Atap 10 MW memberi 14,016 GWh. Serapan 10% hanya memberi 8,76 GWh, yaitu 6,25 MW."""
    plts = Technology("PLTS atap", "Pembangkit", "listrik", {"listrik": 1.0}, invest=1000 / 1.4016, life=25, discount=0.0)
    atap = StockLimit("Atap", ["PLTS atap"], None, 14.016)
    r = optimize(pabrik(techs=[plts], limits=[atap]))
    assert beli(r, PURCHASE) == pytest.approx(87.6 - 14.016) and total(r)[1]["investasi"] == pytest.approx(10000)
    r = optimize(pabrik(techs=[plts], limits=[atap, ShareLimit("Serapan", "listrik", ["PLTS atap"], None, 0.10)]))
    assert beli(r, PURCHASE) == pytest.approx(78.84) and total(r)[1]["investasi"] == pytest.approx(6250)
    assert total(r)[0]["scope2"] == pytest.approx(78.84 * 0.8)


def test_tangan_rec_hanya_menurunkan_basis_pasar():
    """Emisi pasar dibatasi 30,08: dari 70,08 harus turun 40, yaitu 50 GWh REC x 5 = 250. Basis lokasi tetap 70,08."""
    rec = Supplier("REC", "listrik", "rec", 5.0)
    r = optimize(pabrik([rec], limits=[EmissionLimit("Target", 30.08, scope2=True, basis="pasar")]))
    e, b = total(r)
    assert (e["scope2"], e["scope2_pasar"]) == pytest.approx((70.08, 30.08))
    assert beli(r, "REC") == pytest.approx(50) and b["rec"] == pytest.approx(250) and b["biaya_sistem"] == pytest.approx(6132 + 250)
    # T10-4: batas yang sama berbasis lokasi tidak bisa dipenuhi REC, jadi dilanggar 40 dan REC tidak dibeli
    r = optimize(pabrik([rec], limits=[EmissionLimit("Target", 30.08, scope2=True)]))
    assert r.violations[0]["besar"] == pytest.approx(40) and beli(r, "REC") == pytest.approx(0, abs=1e-9)


def test_tangan_rec_tidak_melebihi_pembelian_dan_mengikuti_harga_karbon():
    """Harga karbon 10 per kt berbasis pasar menghemat 8 per GWh, di atas harga REC 5, jadi semua pembelian ditutup, tidak lebih."""
    rec = Supplier("REC", "listrik", "rec", 5.0)
    kw = dict(carbon_price=10.0, carbon_price_scope2=True)
    r = optimize(pabrik([rec], basis="pasar", **kw))
    assert beli(r, "REC") == pytest.approx(87.6) and total(r)[0]["scope2_pasar"] == pytest.approx(0, abs=1e-9) and total(r)[1]["pajak_karbon"] == pytest.approx(0, abs=1e-9)
    r = optimize(pabrik([rec], **kw))                    # berbasis lokasi: REC tidak mengurangi pajaknya
    assert beli(r, "REC") == pytest.approx(0, abs=1e-9) and total(r)[1]["pajak_karbon"] == pytest.approx(700.8)
    r = optimize(pabrik([Supplier("REC", "listrik", "rec", 5.0, max=20.0, start=2026)], basis="pasar", last=2026, **kw))
    assert (beli(r, "REC"), beli(r, "REC", year=2026)) == pytest.approx((0, 20), abs=1e-9)


def test_tangan_kontrak_listrik():
    """PPA 90 per GWh, wajib 20 dan paling banyak 40 GWh, tahun 2026 sampai 2027, tanpa emisi. Lebih mahal dari PLN, jadi hanya minimumnya."""
    ppa = lambda price: Supplier("PPA", "listrik", "kontrak", price, ef_scope2=0.0, min=20.0, max=40.0, start=2026, end=2027)
    r = optimize(pabrik([ppa(90.0)], last=2028))
    assert [beli(r, "PPA", year=y) for y in range(2025, 2029)] == pytest.approx([0, 20, 20, 0])
    assert total(r, 2026)[0]["scope2"] == pytest.approx(67.6 * 0.8) and total(r, 2026)[1]["energi_bahan"] == pytest.approx(20 * 90 + 67.6 * 70)
    r = optimize(pabrik([ppa(60.0)], last=2028))         # lebih murah: sampai maksimumnya
    assert [beli(r, "PPA", year=y) for y in range(2025, 2029)] == pytest.approx([0, 40, 40, 0])


def test_tangan_dua_pemasok_bahan_bakar():
    """Captive memakai 500 TJ. Pemasok dekat 3 per TJ sampai 300 TJ, sisanya 200 TJ dibeli seharga 4: 900 + 800 = 1.700."""
    p = pabrik([Supplier("Dekat", "bara", price=3.0, max=300.0)], techs=[captive(existing={2025: 50.0}, buildable=False)])
    r = optimize(p)
    got = {x["pemasok"]: (x["jumlah"], x["belanja"]) for x in r.tables["pembelian"] if x["aliran"] == "bara"}
    assert got["Dekat"] == pytest.approx((300, 900)) and got[PURCHASE] == pytest.approx((200, 800))


def test_tangan_uap_dari_boiler_pompa_panas_atau_dibeli():
    """Uap 100. Boiler: 1,25 TJ x 4 + 1 = 6; pompa panas: 0,1 GWh x 70 + 1 = 8; dibeli 7. Termurah boiler, lalu dibeli sesudah boiler dibatasi 60%."""
    def model(limits=()):
        return Project("uap", 2025, 2025, [Flow("uap", "TJ", "energi", price=7.0, demand=100.0), Flow("bara", "TJ", "energi", price=4.0), Flow("listrik", "GWh", "energi", price=70.0)],
                       [Technology("Boiler", "Utilitas", "uap", {"uap": 1.0}, {"bara": 1.25}, opex=1.0), Technology("Pompa panas", "Utilitas", "uap", {"uap": 1.0}, {"listrik": 0.1}, opex=1.0)], list(limits))
    assert optimize(model()).tables["biaya"][0]["tujuan"] == pytest.approx(600)
    assert optimize(model([ShareLimit("Boiler", "uap", ["Boiler"], None, 0.6)])).tables["biaya"][0]["tujuan"] == pytest.approx(60 * 6 + 40 * 7)


def test_tangan_accounting_dengan_pemasok_dan_rec():
    """Pangsa diisi pengguna: PPA 25% = 21,9 GWh, sisanya PLN 65,7 GWh. REC direncanakan 100 GWh, yang bisa ditutup hanya 65,7."""
    p = pabrik([Supplier("PPA", "listrik", "kontrak", 90.0, ef_scope2=0.0), Supplier("REC", "listrik", "rec", 5.0)])
    r = account(p, Plan(shares={"listrik": {"PPA": 0.25, PURCHASE: REST}}, rec={"REC": 100.0}))
    e, b = total(r)
    assert (beli(r, "PPA"), beli(r, PURCHASE), beli(r, "REC")) == pytest.approx((21.9, 65.7, 65.7))
    assert (e["scope2"], e["scope2_pasar"]) == pytest.approx((52.56, 0), abs=1e-9) and b["energi_bahan"] == pytest.approx(21.9 * 90 + 65.7 * 70 + 65.7 * 5)
    assert any("REC" in n for n in r.notes)


def test_t106_pangsa_di_permintaan_dan_optimasi_di_pasokan():
    """Produk dibuat 30% oleh Hemat (0,05 GWh per kt) sesuai isian, walau lebih mahal; pasokannya tetap memilih captive yang lebih murah dari PLN."""
    p = pabrik(techs=[captive(), Technology("Hemat", "proses", "produk", {"produk": 1.0}, {"listrik": 0.05}, invest=1000.0, life=10, discount=0.0)])
    plan = Plan(shares={"produk": {"Hemat": 0.3, "Pabrik": REST}})
    r = optimize(p, plan=plan, fixed=({"produk"}, {"Pabrik", "Hemat"}))
    a = {x["teknologi"]: x["aktivitas"] for x in r.tables["aktivitas"] if x["aktivitas"] > 0}
    assert (a["Hemat"], a["Pabrik"], a["Captive"]) == pytest.approx((262.8, 613.2, 262.8 * 0.05 + 613.2 * 0.1))
    # Sebaliknya: pasokan 40% captive menurut isian, permintaan dioptimalkan, jadi Hemat yang mahal tidak dibangun
    r = optimize(p, plan=Plan(shares={"listrik": {"Captive": 0.4, PURCHASE: REST}}), fixed=({"listrik", "bara"}, {"Captive"}))
    assert beli(r, PURCHASE) == pytest.approx(0.6 * 87.6) and not any(x["teknologi"] == "Hemat" for x in r.tables["aktivitas"] if x["aktivitas"] > 1e-9)


def test_isian_pasokan_yang_salah_ditolak_dengan_jelas():
    for s, kata in ((Supplier("PPA", "gas"), "gas"), (Supplier("PPA", "listrik", "sewa"), "sewa"), (Supplier("Pabrik", "listrik"), "sudah dipakai"), (Supplier("PPA", "listrik", start=2030, end=2027), "mendahului"),
                    (Supplier("PPA", "listrik", min=5.0, max=2.0), "di atas"), (Supplier("PPA", "listrik", charge=5.0), "energi")):
        with pytest.raises(DataError, match=kata):
            optimize(pabrik([s]))
    with pytest.raises(DataError, match="basis"):
        optimize(pabrik(limits=[EmissionLimit("Target", 1.0, basis="tahun")]))


def test_pembagian_emisi_antar_rec_tidak_bergantung_pada_solver():
    """Dua REC menutup dua pemasok (benih 7025): totalnya tunggal, dan bagian setiap REC mengikuti jumlah sertifikatnya."""
    p = pasokan_divo(acak_pasokan(7025))
    r = optimize(p)
    again = account(p, copy_to_plan(r))
    for t in (r, again):
        rec = [x for x in t.tables["pembelian"] if x["tahun"] == 2025 and x["jenis"] == "rec"]
        assert len(rec) == 2 and all(x["jumlah"] > 1 for x in rec)
        assert rec[0]["scope2_pasar"] / rec[0]["jumlah"] == pytest.approx(rec[1]["scope2_pasar"] / rec[1]["jumlah"], rel=1e-9)
        assert sum(x["scope2_pasar"] for x in rec) == pytest.approx(-62.0029, abs=1e-3)
