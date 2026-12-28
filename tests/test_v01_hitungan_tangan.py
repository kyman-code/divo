"""V-01: setiap persamaan dicek dengan angka yang dihitung tangan (hitungannya ditulis di komentar)."""
import math

import pytest

from divo import (PURCHASE, REST, BuildLimit, DataError, EmissionLimit, Flow, Mix, MixLimit, Plan, Project, Retrofit,
                  RetrofitLimit, ShareLimit, State, StockLimit, SupplyLimit, Technology, account, at, optimize)
from divo.physics import Asset, carry_over, crf, initial_stock, survival

near = lambda x, abs=1e-6: pytest.approx(x, abs=abs, rel=1e-9)


def project(techs, flows=None, limits=(), end=2025, **kw):
    flows = flows or [Flow("produk", kind="produk", demand=100), Flow("batu bara", kind="energi", price=4, ef_fossil=0.1)]
    return Project("uji", 2025, end, flows, techs, list(limits), **kw)


def tech(name="A", coal=3.0, **kw):
    kw.setdefault("existing", {2025: 200})
    return Technology(name, "proses", "produk", {"produk": 1.0}, {"batu bara": coal}, **kw)


def act(r, name, year=2025):
    return r.series("aktivitas", "aktivitas", teknologi=name)[year]


# ---- Data antartahun ----

def test_interpolasi():
    s = {2025: 10, 2030: 20}
    assert [at(s, y) for y in (2020, 2025, 2027, 2030, 2040)] == [10, 10, 14, 20, 20]


# ---- Emisi dan energi: (1), (2), (3) ----

def test_emisi_pembakaran_proses_bahan_baku_dan_penangkapan():
    # Per satuan: pakai 3 GJ, seperempatnya bahan baku -> 2,25 GJ dibakar x 0,1 = 0,225; proses 0,5
    # Fosil 0,725; ditangkap 80% -> 0,145. Aktivitas 100 -> 14,5; tertangkap 58
    r = optimize(project([tech(feedstock={"batu bara": 0.25}, process_co2=0.5, capture=0.8)]))
    e = r.tables["emisi_total"][0]
    assert e["scope1"] == near(14.5) and e["ditangkap"] == near(58.0)
    assert e["co2_energi"] == near(22.5) and e["co2_proses"] == near(50.0)


def test_penghematan_operasi_mengurangi_energi():
    # (1 - 0,1) x 3 x 100 = 270 GJ -> 27 CO2
    r = optimize(project([tech(op_saving=0.1)]))
    assert r.series("neraca", "beli", aliran="batu bara")[2025] == near(270)
    assert r.tables["emisi_total"][0]["scope1"] == near(27)


def test_biogenik_tertangkap_mengurangi_emisi_bersih():
    # 2 GJ biomassa x 0,112 = 0,224 biogenik; tangkap 90% -> bersih -0,2016 per satuan
    flows = [Flow("produk", demand=100), Flow("biomassa", kind="energi", price=1, ef_bio=0.112)]
    t = Technology("A", "proses", "produk", {"produk": 1}, {"biomassa": 2}, capture=0.9, existing={2025: 100})
    e = optimize(project([t], flows)).tables["emisi_total"][0]
    assert e["scope1"] == near(-20.16) and e["co2_biogenik"] == near(22.4) and e["co2_energi"] == 0


def test_listrik_jaringan_masuk_scope2():
    flows = [Flow("produk", demand=100), Flow("listrik", kind="energi", price=80, ef_scope2=0.8)]
    t = Technology("A", "proses", "produk", {"produk": 1}, {"listrik": 0.1}, existing={2025: 100})
    r = optimize(project([t], flows, carbon_price=10))
    e, c = r.tables["emisi_total"][0], r.tables["biaya"][0]
    assert (e["scope1"], e["scope2"]) == (0, near(8.0)) and c["pajak_karbon"] == 0
    c = optimize(project([t], flows, carbon_price=10, carbon_price_scope2=True)).tables["biaya"][0]
    assert c["pajak_karbon"] == near(80) and c["tujuan"] == near(880)


# ---- Batas: (4)-(21) ----

def two(limits=(), end=2025, dear=5.0, **kw):
    """A murah (3 GJ), B mahal (dear GJ); keduanya sudah punya kapasitas berlebih."""
    return project([tech("A", 3.0, life=50), tech("B", dear, life=50)], limits=limits, end=end, **kw)


def test_batas_emisi():
    # A 3 GJ -> 0,3 CO2; B 1 GJ tapi biaya operasi 20 -> 0,1 CO2. Batas 20: 0,3a + 0,1(100-a) = 20 -> a = 50
    p = project([tech("A", 3), tech("B", 1, opex=20)], limits=[EmissionLimit("batas", 20)])
    r = optimize(p)
    assert act(r, "A") == near(50) and act(r, "B") == near(50)


def test_batas_emisi_per_proses():
    b = tech("B", 1, opex=20)
    b.process = "lain"
    r = optimize(project([tech("A", 3), b], limits=[EmissionLimit("batas", 15, processes=["proses"])]))
    assert act(r, "A") == near(50)                      # hanya A yang dihitung: 0,3a = 15


def test_batas_pasokan_maksimum_dan_minimum():
    # Maksimum 260 GJ: 3a + 1(100-a) = 260 -> a = 80
    p = project([tech("A", 3), tech("B", 1, opex=20)], limits=[SupplyLimit("maks", "batu bara", max=260)])
    assert act(optimize(p), "A") == near(80)
    # Minimum 400 GJ: 3a + 5(100-a) = 400 -> a = 50
    assert act(optimize(two([SupplyLimit("min", "batu bara", min=400)])), "A") == near(50)


def test_kapasitas_dikali_tingkat_operasi():
    # Kapasitas 60 x 0,9 = 54 dari A, sisanya B
    r = optimize(project([tech("A", 3, existing={2025: 60}, rate=0.9, buildable=False), tech("B", 5)]))
    assert act(r, "A") == near(54) and act(r, "B") == near(46)


def test_permintaan_dengan_susut_pengiriman():
    # 100 / 0,8 = 125
    flows = [Flow("produk", demand=100, supply_rate=0.8), Flow("batu bara", price=4)]
    assert act(optimize(project([tech()], flows)), "A") == near(125)


def test_neraca_produk_antara():
    # Semen 100 butuh klinker 70, batu bara 210
    flows = [Flow("semen", demand=100), Flow("klinker"), Flow("batu bara", price=4)]
    kiln = Technology("Kiln", "kiln", "klinker", {"klinker": 1}, {"batu bara": 3}, existing={2025: 100})
    mill = Technology("Giling", "giling", "semen", {"semen": 1}, {"klinker": 0.7}, existing={2025: 100})
    r = optimize(project([kiln, mill], flows))
    assert act(r, "Kiln") == near(70) and r.series("neraca", "beli", aliran="batu bara")[2025] == near(210)


def test_batas_pangsa_teknologi_dan_kelompok():
    assert act(optimize(two([ShareLimit("maks", "produk", ["A"], max=0.7)])), "A") == near(70)
    assert act(optimize(two([ShareLimit("min", "produk", ["B"], min=0.2)])), "B") == near(20)
    p = project([tech("A", 3), tech("B", 4), tech("C", 5)], limits=[ShareLimit("kel", "produk", ["A", "B"], max=0.6)])
    r = optimize(p)
    assert (act(r, "A"), act(r, "B"), act(r, "C")) == (near(60), 0, near(40))


def test_batas_campuran_bahan_bakar():
    # Panas 4 GJ x 100 = 400 GJ; biomassa lebih murah tetapi maksimal 15% -> 60 GJ
    flows = [Flow("produk", demand=100), Flow("batu bara", price=4), Flow("biomassa", price=1)]
    t = Technology("A", "proses", "produk", {"produk": 1}, mixes=[Mix("panas", 4, {"batu bara": 1, "biomassa": 1})],
                   existing={2025: 100})
    r = optimize(project([t], flows, [MixLimit("bio", "A", "panas", "biomassa", max=0.15)]))
    assert r.series("neraca", "beli", aliran="biomassa")[2025] == near(60)
    assert r.series("neraca", "beli", aliran="batu bara")[2025] == near(340)


def test_batas_pembangunan_dan_laju():
    # B hemat 2 GJ x 4 = 8 per satuan, cicilan 1 -> selalu ingin dibangun.
    # Tahun 1 maks 10; laju 50% -> 15; 22,5
    b = tech("B", 1, existing={}, invest=10, life=10, discount=0)
    lim = [BuildLimit("bangun", ["B"], max={2025: 10, 2026: 1e6}), BuildLimit("laju", ["B"], growth_max=0.5)]
    r = optimize(project([tech("A", 3, life=50), b], limits=lim, end=2027))
    assert [act(r, "B", y) for y in (2025, 2026, 2027)] == [near(10), near(25), near(47.5)]


def test_minimum_pembangunan_dan_batas_stok():
    b = tech("B", 5, existing={}, invest=10)
    r = optimize(project([tech("A", 3), b], limits=[BuildLimit("min", ["B"], min=7)]))
    assert r.stocks[2025][State("B", 2025, 2025)] == near(7)
    b = tech("B", 1, existing={2024: 5}, invest=1)
    r = optimize(project([tech("A", 3), b], limits=[StockLimit("maks", ["B"], max=30)]))
    assert act(r, "B") == near(30)
    r = optimize(project([tech("A", 3), tech("B", 5, existing={2024: 5}, invest=1)], limits=[StockLimit("min", ["B"], min=12)]))
    assert r.stocks[2025][State("B", 2025, 2025)] == near(7)


# ---- Stok: (22)-(31) ----

def test_pensiun():
    t = tech(life=20)
    assert survival(t, 19) == 1 and survival(t, 20) == 0
    t.retirement = "rata"
    assert survival(t, 5) == near(0.95)
    t.retirement, t.beta = "weibull", 3.0
    assert survival(t, 10) == near(1 - 3 * 10 ** 2 / 20 ** 3)       # 0,9625


def test_stok_awal_pensiun_menurut_tahun_pasang():
    p = project([tech(existing={2000: 30, 2010: 50}, life=27)], end=2028)
    s = initial_stock(p)
    assert sum(carry_over(p, s, 2026).values()) == 80               # umur 26
    assert sum(carry_over(p, s, 2027).values()) == 50               # umur 27, pensiun


def test_efisiensi_melekat_pada_tahun_pasang():
    # Kapasitas 60 lama (4 GJ), 40 baru dibangun 2025 (3 GJ) -> 240 + 120 = 360 GJ; tahun 2026 data membaik
    # menjadi 2 GJ tetapi tidak ada pembangunan, jadi tetap 360
    t = tech("A", {2024: 4, 2025: 3, 2026: 2}, existing={2024: 60}, invest=1000, life=50)
    r = optimize(project([t], end=2026))
    assert list(r.series("neraca", "beli", aliran="batu bara").values()) == [near(360), near(360)]


def test_rata_rata_kinerja_sama_dengan_rumus_berantai_manual():
    # (30): E(t) x stok = E(t-1) x stok tersisa + E baru x kapasitas baru
    t = tech("A", {2020: 4.0, 2030: 3.0}, existing={2015: 40, 2020: 60}, life=10, retirement="weibull", invest=1000)
    p = project([t], end=2030)
    r = optimize(p)
    energy = lambda s: at(t.inputs["batu bara"], s.perf)
    avg = sum(c * energy(s) for s, c in r.stocks[2025].items()) / sum(r.stocks[2025].values())
    for y in range(2026, 2031):
        stock = r.stocks[y]
        new = stock[State("A", y, y)]
        left = sum(stock.values()) - new
        # laju pensiun berbeda per angkatan, jadi rata-rata sisa dihitung dari stok tersisa
        kept = carry_over(p, r.stocks[y - 1], y)
        avg_left = sum(c * energy(s) for s, c in kept.items()) / sum(kept.values())
        avg = (avg_left * left + at(t.inputs["batu bara"], y) * new) / (left + new)
        assert avg == near(sum(c * energy(s) for s, c in stock.items()) / sum(stock.values()))
        # pada pemakaian penuh, energi Divo = rata-rata x aktivitas
        assert r.series("neraca", "pakai", aliran="batu bara")[y] == near(avg * 100, 1e-3)


def ccs_project(limits=(), price=200, end=2025):
    a = tech("Kiln", 3, existing={2015: 100}, life=30, buildable=False)
    b = tech("Kiln CCS", 4, existing={}, buildable=False, capture=0.9, life=30, discount=0,
             retrofits=[Retrofit("Kiln", 300)])
    return project([a, b], limits=limits, carbon_price=price, end=end)


def test_retrofit_tanpa_kiln_baru():
    # Tanpa retrofit: 3x4 + 0,3x200 = 72. Dengan: 4x4 + 0,04x200 + 300/30 = 34
    r = optimize(ccs_project())
    assert act(r, "Kiln CCS") == near(100) and act(r, "Kiln") == 0
    assert r.stocks[2025][State("Kiln CCS", 2015, 2025)] == near(100)
    assert r.tables["biaya"][0]["tujuan"] == near(3400) and r.tables["biaya"][0]["investasi"] == near(30000)
    assert r.tables["emisi_total"][0]["scope1"] == near(4.0)


def test_retrofit_mengikuti_umur_pabrik_asal_dan_batasnya():
    r = optimize(ccs_project([RetrofitLimit("maks", "Kiln", "Kiln CCS", 25)], end=2026))
    assert [act(r, "Kiln CCS", y) for y in (2025, 2026)] == [near(25), near(50)]
    p = ccs_project(end=2026)
    left = carry_over(p, {State("Kiln CCS", 2015, 2025): 10.0}, 2045)
    assert left == {}                                   # dibangun 2015, umur 30 -> habis 2045, bukan 2055


# ---- Biaya: (32)-(39) ----

def test_faktor_cicilan():
    assert crf(0.1, 2) == near(0.1 * 1.21 / 0.21)       # 0,576190
    assert crf(0, 20) == near(0.05)
    assert crf(0.33, 30) == near(1 / 3, 0.005)          # manual: pengembalian tiga tahun, umur 30


def test_fungsi_tujuan():
    # Kapasitas 100 x 50 = 5.000; subsidi 20% -> 4.000 x 0,576190 = 2.304,76
    # Operasi 100 x 6 x (1 - 0,5) = 300; energi 300 GJ x (4 + 1) = 1.500; karbon 30 x 10 = 300 -> 4.404,76
    flows = [Flow("produk", demand=100), Flow("batu bara", kind="energi", price=4, tax=1, ef_fossil=0.1)]
    t = tech(existing={}, invest=50, subsidy=0.2, life=2, discount=0.1, opex=6, opex_subsidy=0.5)
    c = optimize(project([t], flows, carbon_price=10)).tables["biaya"][0]
    assert c["tujuan"] == near(4000 * 0.1 * 1.21 / 0.21 + 300 + 1500 + 300)
    assert (c["investasi"], c["energi_bahan"], c["pajak_energi"], c["pajak_karbon"]) == (near(5000), near(1200), near(300), near(300))
    assert (c["operasi"], c["subsidi_operasi"]) == (near(600), near(300))


def test_cicilan_menjumlahkan_semua_aset():
    # Aset 100 dibangun 2025, umur 2, bunga 0 -> cicilan 50 di 2025 dan 2026, nol di 2027
    z = Asset(2025, 100, 20, 2, 0.0)
    assert [z.annuity(y) for y in (2024, 2025, 2026, 2027)] == [(0, 0), (50, 10), (50, 10), (0, 0)]
    r = optimize(project([tech(existing={}, invest=1, life=3, discount=0)], end=2028))
    c = r.tables["biaya"]
    assert [round(k["cicilan_semua"], 9) for k in c] == [round(100 / 3, 9)] * 4       # dibangun ulang 2028
    assert [k["investasi"] for k in c] == [near(100), 0, 0, near(100)]


# ---- Accounting ----

def test_accounting_pangsa_dan_sisanya():
    p = two()
    r = account(p, Plan(shares={"produk": {"A": REST, "B": 0.3}}))
    assert act(r, "A") == near(70) and act(r, "B") == near(30)
    assert r.series("neraca", "beli", aliran="batu bara")[2025] == near(70 * 3 + 30 * 5)


def loop_project(**kw):
    """Kiln memakai listrik dan membuang panas; panas menjadi listrik yang juga memakai listrik."""
    flows = [Flow("klinker", demand=100), Flow("panas"), Flow("listrik", kind="energi", price=80), Flow("batu bara", price=4)]
    kiln = Technology("Kiln", "kiln", "klinker", {"klinker": 1, "panas": 1}, {"batu bara": 3, "listrik": 0.1}, existing={2025: 100})
    whr = Technology("WHR", "utilitas", "listrik", {"listrik": 1}, {"panas": 4, "listrik": 0.1}, existing={2025: 50}, **kw)
    return project([kiln, whr], flows)


def test_accounting_aliran_berputar():
    # N = 10 + 0,1 x 0,5N -> N = 10/0,95 = 10,526316; WHR = 5,263158; panas dipakai 21,052632; sisa 78,947368
    r = account(loop_project(), Plan(shares={"listrik": {"WHR": 0.5, PURCHASE: REST}}))
    assert act(r, "WHR") == near(5.263158) and r.series("neraca", "beli", aliran="listrik")[2025] == near(5.263158)
    assert r.series("neraca", "kelebihan", aliran="panas")[2025] == near(78.947368)
    assert r.feasible


def test_accounting_produk_samping_mengurangi_pasokan():
    # A menghasilkan 0,2 uap; proses lain butuh uap 50 -> boiler hanya 50 - 20 = 30. Bila butuh 15, boiler 0 dan 5 berlebih
    def run(need):
        flows = [Flow("produk", demand=100), Flow("uap", demand=need), Flow("batu bara", price=4)]
        a = Technology("A", "x", "produk", {"produk": 1, "uap": 0.2}, {"batu bara": 1}, existing={2025: 100})
        b = Technology("Boiler", "y", "uap", {"uap": 1}, {"batu bara": 1}, existing={2025: 100})
        return account(project([a, b], flows), Plan())
    assert act(run(50), "Boiler") == near(30)
    r = run(15)
    assert act(r, "Boiler") == 0 and r.series("neraca", "kelebihan", aliran="uap")[2025] == near(5)


def test_accounting_membangun_kekurangan_dan_mencatat_yang_menganggur():
    # Butuh 100, stok 60 x 0,8 = 48 -> kurang 52 / 0,8 = 65
    r = account(project([tech(existing={2025: 60}, rate=0.8, invest=1)]), Plan())
    assert r.stocks[2025][State("A", 2025, 2025)] == near(60 + 65)
    r = account(project([tech(existing={2020: 150})]), Plan())
    a = r.tables["aktivitas"]
    assert sum(x["kapasitas"] for x in a) == near(150) and sum(x["aktivitas"] for x in a) == near(100)


def test_accounting_pangsa_tidak_100_ditolak():
    with pytest.raises(DataError, match="90%"):
        account(two(), Plan(shares={"produk": {"A": 0.6, "B": 0.3}}))
    with pytest.raises(DataError, match="belum diisi"):
        account(two(), Plan())


def test_accounting_batas_hanya_menjadi_peringatan():
    r = account(two([ShareLimit("Pangsa B", "produk", ["B"], max=0.2)]), Plan(shares={"produk": {"A": REST, "B": 0.3}}))
    assert act(r, "B") == near(30) and not r.feasible
    v = r.violations[0]
    assert (v["batas"], v["tahun"], v["satuan"]) == ("Pangsa B", 2025, "poin persentase") and v["besar"] == near(10)


def test_data_salah_disebut_semua():
    p = project([tech(capture=1.5), tech("B", life=0)],
                limits=[ShareLimit("x", "tidak ada", ["C"], max=2)])
    with pytest.raises(DataError) as e:
        optimize(p)
    text = str(e.value)
    assert len(e.value.problems) == 5
    assert all(k in text for k in ("tingkat penangkapan", "umur", "'tidak ada'", "'C'", "maksimum"))


def test_biaya_tanpa_batas_dijelaskan():
    # Kredit karbon biogenik tanpa batas membuat produksi berlebih selalu untung
    flows = [Flow("produk", demand=100), Flow("biomassa", kind="energi", price=1, ef_bio=0.112)]
    t = Technology("A", "proses", "produk", {"produk": 1}, {"biomassa": 2}, capture=0.9)
    with pytest.raises(DataError, match="tanpa batas"):
        optimize(project([t], flows, carbon_price=100))


def test_interpolasi_semua_rumus_angka_terhingga():
    assert all(math.isfinite(crf(r, n)) for r in (0, 0.05, 0.5) for n in (1, 30, 60))
