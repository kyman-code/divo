"""v1.2 tahap 4: uji sensitivitas (D4-1 sampai D4-5).

Lolos jika hasil uji sama dengan menghitung ulang satu per satu secara manual. "Manual" di sini: angkanya diubah di
salinan proyek, lalu dihitung dan dijumlahkan lewat jalur layar Biaya-manfaat.
"""
import asyncio
import json
import time
from copy import deepcopy

import pytest

from divo import analysis as an
from divo import lct, sensitivity as sens, store
from divo.app.demo import Demo
from divo.app.objects import EditError
from divo.app.server import Api
from divo.app.session import Session
from divo.examples import example
from divo.lct import Paket, Pilihan
from divo.schema import FLOW, PROJECT, SUPPLIER, TECH, Addr
from divo.store import calculate

SKENARIO, ACUAN = "Harga karbon", "Acuan"
P = lct.bawaan()


def kali(b, addr, f):
    """Seperti pengguna yang mengalikan angka itu di Data: di setiap skenario yang mengisinya."""
    kena = 0
    for cells in b.cells.values():
        v = cells.get(Addr(*addr))
        if v is None:
            continue
        kena += 1
        if v.way == "tetap":
            v.number *= f
        elif v.way == "rumus":
            v.text = f"({v.text.lstrip('= ')}) * {f!r}"
        elif v.way != "kosong":
            v.points = {y: None if x is None else x * f for y, x in v.points.items()}
    return kena


def manual(b, skenario=SKENARIO, acuan=ACUAN):
    runs = [calculate(b, s)[1] for s in dict.fromkeys((acuan, skenario))]
    rows = {r["skenario"]: r for r in an.cost_benefit([an.model(r) for r in runs], acuan)["baris"]}
    t = rows[skenario]["jumlah"]
    return dict(biaya=t["investasi"] + t["operasi"] + t["energi_bahan"] + t["karbon"] + t["pajak_energi"] - t["subsidi"],
                emisi=t["scope1"] + t["scope2"], per_ton=rows[skenario]["per_ton"] if skenario != acuan else None)


def sama(uji, tangan):
    for k in ("biaya", "emisi", "per_ton"):
        if tangan[k] is None:
            assert uji[k] is None, k
        else:
            assert uji[k] == pytest.approx(tangan[k], rel=1e-6, abs=1e-6), k


def angka(b, key, skenario=SKENARIO):
    return next(x for x in sens.items(b, skenario) if x.key == key)


def teknologi(b, nama):
    return b.tech(nama)


def test_daftar_angka_dan_rentang_bawaan():
    b = example("semen")
    ada = {x.key: x for x in sens.items(b, SKENARIO)}
    for k in ("harga:Batu bara", "harga:Listrik", "investasi:Kiln efisien", "investasi:Kiln dengan CCS", "pemakaian:Kiln lama", "produksi:Semen", "karbon", "diskonto"):
        assert k in ada, k
    assert "kurs" not in ada                                        # belum ada teknologi berporsi valuta asing
    assert (ada["harga:Batu bara"].low, ada["harga:Batu bara"].high, ada["harga:Batu bara"].unit) == (-20, 20, "%")
    assert (ada["pemakaian:Kiln lama"].low, ada["produksi:Semen"].high) == (-10, 10)
    assert (ada["diskonto"].low, ada["diskonto"].high, ada["diskonto"].unit) == (-2, 2, "poin")
    assert "karbon" not in {x.key for x in sens.items(b, ACUAN)}      # skenario itu tidak punya harga karbon


def ubah_manual(b, key, v):
    jenis, _, nama = key.partition(":")
    f = 1 + v / 100
    if jenis == "harga":
        kali(b, (FLOW, nama, "harga"), f)
    elif jenis == "investasi":
        n = sum(kali(b, (TECH, nama, var), f) for var in ("investasi", "investasi pemasangan", "investasi infrastruktur"))
        for a in [a for c in b.cells.values() for a in c if a.kind == TECH and a.name == nama and a.var == "biaya retrofit"]:
            n += kali(b, a, f)
        assert n
    elif jenis == "pemakaian":
        energi = {x.name for x in b.flows if x.kind == "energi"}
        for a in dict.fromkeys(a for c in b.cells.values() for a in c if a.kind == TECH and a.name == nama):
            if a.var == "pemakaian" and a.item in energi or a.var == "kebutuhan campuran":
                kali(b, a, f)
    elif jenis == "produksi":
        kali(b, (FLOW, nama, "permintaan"), f)
    elif jenis == "karbon":
        assert kali(b, (PROJECT, "", "harga karbon"), f)
    elif jenis == "diskonto":
        from divo.book import View
        lama = View(b, "Data dasar")
        for t in b.techs:
            d = lama.scalar(Addr(TECH, t.name, "tingkat diskonto"))
            b.set((TECH, t.name, "tingkat diskonto"), 100 * (0.10 if d is None else d) + v, "%")
        s = lama.scalar(Addr(PROJECT, "", "diskonto sosial"))
        b.set((PROJECT, "", "diskonto sosial"), 100 * (0.05 if s is None else s) + v, "%")


KUNCI = ["harga:Batu bara", "harga:Listrik", "investasi:Kiln efisien", "investasi:Kiln dengan CCS", "pemakaian:Kiln lama", "produksi:Semen", "karbon", "diskonto"]


@pytest.mark.parametrize("key", KUNCI)
def test_hasil_uji_sama_dengan_menghitung_ulang_manual(key):
    b = example("semen")
    x = angka(b, key)
    baris = sens.tornado(b, SKENARIO, ACUAN, [x])["baris"][0]
    for sisi, v in (("bawah", x.low), ("atas", x.high)):
        salinan = deepcopy(b)
        ubah_manual(salinan, key, v)
        assert baris[sisi]["nilai"] == v
        sama(baris[sisi], manual(salinan))


def test_harga_listrik_termasuk_biaya_beban_dan_semua_pemasoknya():
    b = example("pasokan")
    x = angka(b, "harga:Listrik", "Pasokan dan permintaan")
    baris = sens.tornado(b, "Pasokan dan permintaan", "Acuan", [x])["baris"][0]
    salinan = deepcopy(b)
    assert kali(salinan, (FLOW, "Listrik", "harga"), 1.2) and kali(salinan, (FLOW, "Listrik", "biaya beban"), 1.2)
    for pemasok in (s for s in salinan.suppliers if s.flow == "Listrik"):
        assert kali(salinan, (SUPPLIER, pemasok.name, "harga"), 1.2)
    sama(baris["atas"], manual(salinan, "Pasokan dan permintaan"))


def test_dasar_sama_dengan_biaya_manfaat_dan_proyek_tidak_berubah():
    b = example("semen")
    sebelum = store.to_dict(b)
    out = sens.tornado(b, SKENARIO, ACUAN, sens.items(b, SKENARIO))
    sama(out["dasar"], manual(b))
    assert store.to_dict(b) == sebelum                              # D4-5
    assert out["dasar"]["per_ton"] is not None


def test_acuan_terhadap_dirinya_tidak_punya_biaya_per_ton():
    out = sens.tornado(example("semen"), ACUAN, ACUAN, [angka(example("semen"), "diskonto", ACUAN)])
    assert out["dasar"]["per_ton"] is None and out["baris"][0]["atas"]["per_ton"] is None


def test_uji_kurs_hanya_mengubah_bagian_valuta_asing():
    b = example("semen")
    b.set((TECH, "Kiln efisien", "porsi valuta asing"), 60, "%")
    x = angka(b, "kurs")
    assert (x.low, x.high, x.unit) == (-20, 20, "%")
    baris = sens.tornado(b, SKENARIO, ACUAN, [x])["baris"][0]
    for sisi, v in (("bawah", -20), ("atas", 20)):
        salinan = deepcopy(b)
        assert kali(salinan, (TECH, "Kiln efisien", "investasi"), 1 + 0.6 * v / 100)
        sama(baris[sisi], manual(salinan))


def pasang(b, id_, paket=P, **kw):
    t = paket.teknologi[id_]
    if not lct.angka(t, "investasi"):
        kw = dict(harga=10, satuan_harga=lct.satuan_harga(t)) | kw
    return lct.terapkan(b, paket, id_, Pilihan(**kw)).teknologi


def paket_dengan(id_, jenis, nilai):
    """Paket yang sama, tetapi satu angka diganti: cara manual memakai ujung rentang sumbernya."""
    data = deepcopy(P.data)
    t = next(t for t in data["teknologi"] if t["id"] == id_)
    x = next(x for x in t["angka"] if x["jenis"] == jenis)
    x.update(nilai=nilai, rendah=None, tinggi=None)
    return Paket(data)


@pytest.mark.parametrize("contoh, id_, jenis, kunci, rentang", [
    ("tekstil", "tekstil-kondensat", "hemat", "hemat", (1.3, 1.65, 2)),
    ("amonia", "nitrat-sekunder", "kurangi gas", "gas", (70, 80, 90)),
])
def test_rentang_penghematan_dari_sumber_lct(contoh, id_, jenis, kunci, rentang):
    b = example(contoh)
    nama = pasang(b, id_)
    x = angka(b, f"{kunci}:{nama}", "Harga karbon")
    assert (x.low, x.middle, x.high, x.sourced) == (*rentang, True)
    baris = sens.tornado(b, "Harga karbon", "Acuan", [x])["baris"][0]
    for sisi, v in (("bawah", x.low), ("atas", x.high)):
        lain = example(contoh)
        assert pasang(lain, id_, paket_dengan(id_, jenis, v)) == nama
        sama(baris[sisi], manual(lain, "Harga karbon", "Acuan"))


def test_rentang_investasi_dari_sumber_lct():
    b = example("semen")
    t = P.teknologi["semen-roller-press"]
    nama = lct.terapkan(b, P, t["id"], Pilihan()).teknologi
    x = angka(b, f"investasi:{nama}")
    assert x.sourced and x.low == pytest.approx(100 * (2.3 / 4.8 - 1), abs=0.01) and x.high == pytest.approx(100 * (7.3 / 4.8 - 1), abs=0.01)
    assert angka(b, f"hemat:{nama}").sourced


def test_uji_yang_mengubah_pilihan_teknologi_ditandai():
    b = example("semen")
    x = angka(b, "karbon")
    x.low, x.high = 0, 400
    baris = sens.tornado(b, SKENARIO, ACUAN, [x])["baris"][0]
    assert baris["bawah"]["berubah"] == []                          # tidak diubah sama sekali
    assert baris["atas"]["berubah"]                                 # harga karbon lima kali lipat


def test_dua_arah_sama_dengan_menghitung_satu_per_satu():
    b = example("semen")
    x, y = angka(b, "karbon"), angka(b, "harga:Batu bara")
    out = sens.two_way(b, SKENARIO, ACUAN, x, y, 3, 5)
    assert out["x"] == [-20, 0, 20] and out["y"] == [-20, -10, 0, 10, 20]
    assert len(out["sel"]) == 5 and all(len(r) == 3 for r in out["sel"])
    sama(out["sel"][2][1], manual(b))
    salinan = deepcopy(b)
    ubah_manual(salinan, "karbon", 20)
    ubah_manual(salinan, "harga:Batu bara", -10)
    sama(out["sel"][1][2], manual(salinan))


def test_skenario_accounting_juga_bisa_diuji():
    b = example("semen")
    x = angka(b, "harga:Batu bara", "Rencana analis")
    baris = sens.tornado(b, "Rencana analis", ACUAN, [x])["baris"][0]
    salinan = deepcopy(b)
    ubah_manual(salinan, x.key, x.high)
    sama(baris["atas"], manual(salinan, "Rencana analis"))


def test_kemajuan_dilaporkan_dan_rentang_salah_ditolak():
    b = example("semen")
    pesan = []
    sens.tornado(b, SKENARIO, ACUAN, [angka(b, "karbon")], tick=lambda i, n: pesan.append((i, n)))
    assert pesan[0][0] == 1 and pesan[-1][0] == pesan[-1][1] == len(pesan)
    x = angka(b, "harga:Batu bara")
    x.low = -150
    with pytest.raises(sens.SensError):
        sens.tornado(b, SKENARIO, ACUAN, [x])
    with pytest.raises(sens.SensError):
        sens.tornado(b, SKENARIO, ACUAN, [])


def test_setiap_contoh_bisa_diuji():
    from divo.examples import EXAMPLES
    for k in EXAMPLES:
        b = example(k)
        nama = [s.name for s in b.scenarios]
        semua = sens.items(b, nama[-1])
        assert any(x.kind == "harga" for x in semua) and any(x.kind == "produksi" for x in semua), k
        out = sens.tornado(b, nama[-1], nama[0], semua[:4])
        assert len(out["baris"]) == 4, k


# ---- Di aplikasi ------------------------------------------------------------

def app(contoh="semen", lang="id"):
    a = Api(Session())
    a.s.settings.data["bahasa"] = lang                   # tanpa menulis berkas pengaturan, yang dipakai bersama oleh uji paralel
    a.s.example(contoh)
    return a


def tunggu(a, detik=60):
    habis = time.monotonic() + detik
    while time.monotonic() < habis:
        got = a.sens_state()
        if not got["aktif"]:
            return got
        time.sleep(0.02)
    raise AssertionError("uji tidak selesai")


def test_uji_di_aplikasi_sama_dengan_mesinnya_dan_tidak_mengubah_proyek():
    a = app()
    d = a.sens_items(scenario=SKENARIO)
    assert d["skenario"] == SKENARIO and d["acuan"] == ACUAN and SKENARIO in d["daftar_skenario"]
    sebelum, undo = store.to_dict(a.s.book), len(a.s.undo_)
    a.sens_start(scenario=SKENARIO, reference=ACUAN, items=[dict(key="karbon", low=-50, high=50)])
    got = tunggu(a)
    assert not got["galat"] and not got["batal"] and not got["usang"]
    x = angka(a.s.book, "karbon")
    x.low, x.high = -50, 50
    assert got["hasil"] == sens.tornado(a.s.book, SKENARIO, ACUAN, [x])
    assert (got["ke"], got["dari"]) == (6, 6)
    assert store.to_dict(a.s.book) == sebelum and len(a.s.undo_) == undo


def test_uji_bisa_dibatalkan():
    a = app()
    a.sens_start(scenario=SKENARIO, reference=ACUAN, mode="dua", x=dict(key="karbon"), y=dict(key="diskonto"), nx=21, ny=21)
    with pytest.raises(EditError):                                  # satu uji pada satu waktu
        a.sens_start(scenario=SKENARIO, reference=ACUAN, items=[dict(key="karbon")])
    assert a.sens_stop()["ok"]
    got = tunggu(a)
    assert got["batal"] and got["hasil"] is None and got["ke"] < got["dari"]


def test_menutup_proyek_menghentikan_uji():
    a = app()
    a.sens_start(scenario=SKENARIO, reference=ACUAN, mode="dua", x=dict(key="karbon"), y=dict(key="diskonto"), nx=21, ny=21)
    a.s.example("amonia")
    assert a.sens_state()["hasil"] is None and not a.sens_state()["aktif"]


def test_hasil_uji_ditandai_usang_setelah_data_berubah():
    a = app()
    a.sens_start(scenario=SKENARIO, reference=ACUAN, items=[dict(key="karbon")])
    assert not tunggu(a)["usang"]
    a.s.change("ubah", lambda b: b.set((FLOW, "Batu bara", "harga"), 9, "USD/GJ"))
    assert a.sens_state()["usang"]


def test_pilihan_yang_salah_ditolak_sebelum_mulai():
    a = app()
    for kw in (dict(items=[]), dict(items=[dict(key="harga:Tidak ada")]), dict(items=[dict(key="karbon", low="a")]),
               dict(mode="dua", x=dict(key="karbon"), y=dict(key="karbon"))):
        with pytest.raises(EditError):
            a.sens_start(scenario=SKENARIO, reference=ACUAN, **kw)
    assert not a.sens_state()["aktif"]


@pytest.mark.parametrize("mode, lang", [("tornado", "id"), ("dua", "en")])
def test_ekspor_hasil_uji(tmp_path, mode, lang):
    from openpyxl import load_workbook
    a = app(lang=lang)
    with pytest.raises(EditError):
        a.sens_save(str(tmp_path / "kosong.xlsx"))
    kw = dict(items=[dict(key="karbon")]) if mode == "tornado" else dict(mode="dua", x=dict(key="karbon"), y=dict(key="diskonto"), nx=3, ny=3)
    acuan, skenario = (s.name for s in a.s.book.scenarios[:2])          # nama contoh ikut bahasanya
    a.sens_start(scenario=skenario, reference=acuan, **kw)
    hasil = tunggu(a)["hasil"]
    path = a.sens_save(str(tmp_path / "uji.xlsx"))["path"]
    isi = [c for s in load_workbook(path, data_only=True) for r in s.iter_rows(values_only=True) for c in r if c is not None]
    assert any(isinstance(c, float) and c == pytest.approx(hasil["dasar"]["biaya"]) for c in isi)
    teks = " ".join(str(c) for c in isi)
    teks = teks.casefold()
    assert ("sensitivity" in teks) == (lang == "en") and ("sensitivitas" in teks) == (lang == "id")
    assert a.sens_save(str(tmp_path / "uji.csv"))["path"].endswith(".csv")


def test_demo_web_juga_bisa_menguji():
    async def jalan():
        d = Demo("semen")
        kirim = lambda name, **kw: json.loads(d.call(name, json.dumps(kw)))
        assert kirim("sens_items", scenario=SKENARIO)["status"] == 200
        assert kirim("sens_start", scenario=SKENARIO, reference=ACUAN, items=[dict(key="karbon")])["status"] == 200
        for _ in range(3000):
            got = kirim("sens_state")["data"]
            if not got["aktif"]:
                return got, kirim("sens_save", path="x.xlsx")["status"]
            await asyncio.sleep(0.01)
        raise AssertionError("uji tidak selesai")

    got, simpan = asyncio.run(jalan())
    assert got["hasil"]["baris"][0]["angka"]["key"] == "karbon" and not got["galat"]
    assert simpan == 400
