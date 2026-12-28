"""Menyusun src/divo/data/alat.json (T2-1, T2-2). Jalankan: python -X utf8 tools/alat/bangun.py

Rentang energi hanya diisi bila angkanya ada di sumber yang disebut. Angka efisiensi diambil dari paket LCT, jadi sumbernya sama.
`lct`: pola kode LCT yang cocok untuk alat itu.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT / "src")]
from ikon import IKON  # noqa: E402

LCT = json.loads((ROOT / "src/divo/data/lct.json").read_text("utf-8"))
SUMBER = {k: LCT["sumber"][k] for k in ("epa-semen", "lbnl-baja", "dea", "jrc", "orc", "bankdunia", "iea")}
U, S, B = ["umum"], ["semen"], ["baja"]


def lct(id_, jenis, nama, ket="", x=1.0, satuan=None):
    a = next(a for a in next(t for t in LCT["teknologi"] if t["id"] == id_)["angka"] if a["jenis"] == jenis and (not ket or a.get("peran") == ket))
    return dict(nama=nama, nilai=round(a["nilai"] * x, 4), satuan=satuan or a["satuan"], sumber=a["sumber"], hal=a.get("hal", ""), cek=a["cek"])


def baja(nilai, satuan, hal):
    return dict(nama="Energi primer, rata-rata Amerika Serikat 1994", nilai=nilai, satuan=satuan, sumber="lbnl-baja", hal=f"hal. {hal}", cek="2026-12-27")


A = []


def alat(id_, nama, en, industri, kelompok, fungsi, f_en, masuk, keluar, satuan, lct_=(), energi=(), ikon="", jenis="alat"):
    A.append(dict(id=id_, nama=dict(id=nama, en=en), industri=industri, kelompok=kelompok, fungsi=dict(id=fungsi, en=f_en), ikon=ikon or id_, jenis=jenis,
                  masuk=[x.strip() for x in masuk.split(",") if x.strip()], keluar=[x.strip() for x in keluar.split(",") if x.strip()], satuan=satuan, lct=list(lct_), energi=list(energi)))


ANGKUT, GILING, BAKAR, UAP, CAIR, GAS, DINGIN, LISTRIK, KIMIA, BENTUK, BATAS = ("penanganan bahan", "penggilingan", "pembakaran dan tungku", "uap dan panas", "cairan", "udara dan gas buang", "pendinginan",
                                                                               "listrik dan pembangkit", "reaksi dan pemisahan", "pembentukan", "batas pabrik")
# ---- Umum
alat("sumber", "Sumber", "Source", U, BATAS, "Tempat bahan atau energi masuk ke gambar. Neracanya tidak diperiksa.", "Where material or energy enters the drawing. Its balance is not checked.", "", "bahan atau energi", "", jenis="batas")
alat("tujuan", "Tujuan", "Destination", U, BATAS, "Tempat produk, limbah, atau energi keluar dari gambar. Neracanya tidak diperiksa.", "Where product, waste or energy leaves the drawing. Its balance is not checked.", "bahan atau energi", "", "", jenis="batas")
alat("cerobong", "Cerobong", "Stack", U, BATAS, "Melepas gas buang ke udara. Neracanya tidak diperiksa.", "Releases flue gas to the air. Its balance is not checked.", "gas buang", "", "", ("ccs-boiler",), jenis="batas")
alat("simpul", "Pertemuan aliran", "Junction", U, BATAS, "Menggabung atau membagi aliran.", "Joins or splits streams.", "aliran apa pun", "aliran apa pun", "")
alat("unit", "Unit proses", "Process unit", U, BATAS, "Alat atau kelompok alat yang tidak ada di daftar.", "Equipment, or a group of it, that is not in the list.", "bahan, energi", "hasil", "t/jam")
alat("silo", "Silo", "Silo", U, ANGKUT, "Menyimpan bahan curah.", "Stores bulk material.", "bahan curah", "bahan curah", "t", ("semen-silo",))
alat("timbunan", "Timbunan bahan", "Stockpile", U, ANGKUT, "Menyimpan dan meratakan mutu bahan di lapangan.", "Stores material in the yard and evens out its quality.", "bahan curah", "bahan curah", "t", ("semen-campur",))
alat("konveyor", "Konveyor", "Conveyor", U, ANGKUT, "Memindahkan bahan padat.", "Moves solid material.", "bahan padat, listrik", "bahan padat", "t/jam", ("semen-konveyor", "semen-elevator"))
alat("penghancur", "Penghancur", "Crusher", U, GILING, "Memecah batu menjadi ukuran umpan penggiling.", "Breaks rock to the size a mill can take.", "batu, listrik", "batu pecah", "t/jam")
alat("ayakan", "Ayakan", "Screen", U, GILING, "Memisahkan bahan menurut ukuran.", "Separates material by size.", "bahan padat", "halus, kasar", "t/jam")
alat("pencampur", "Pencampur", "Mixer", U, KIMIA, "Mencampur beberapa bahan.", "Mixes several materials.", "bahan, listrik", "campuran", "t/jam")
alat("tangki", "Tangki", "Tank", U, CAIR, "Menyimpan cairan.", "Stores liquid.", "cairan", "cairan", "m3")
alat("boiler", "Boiler", "Boiler", U, UAP, "Membuat uap atau air panas dari bahan bakar.", "Makes steam or hot water from fuel.", "bahan bakar, air umpan, udara", "uap, gas buang", "t/jam",
     ("uap-*", "pompa-panas-*", "air-panas-listrik", "chp-*", "ccs-boiler"), [lct("uap-gas", "efisiensi", "Efisiensi ketel uap gas")])
alat("boiler-panas-buang", "Boiler panas buang", "Waste heat boiler", U, UAP, "Membuat uap dari gas buang yang masih panas.", "Makes steam from flue gas that is still hot.", "gas panas, air umpan", "uap, gas buang", "t/jam", ("semen-whr", "baja-sinter-panas", "baja-bof-gas", "orc"))
alat("pompa-panas", "Pompa panas", "Heat pump", U, UAP, "Menaikkan suhu panas bersuhu rendah dengan listrik.", "Raises low-temperature heat to a useful temperature with electricity.", "listrik, panas suhu rendah", "panas", "kW", ("pompa-panas-*",),
     [lct("pompa-panas-125", "efisiensi", "Panas yang dihasilkan per listrik, sampai 125 °C")])
alat("penukar-panas", "Penukar panas", "Heat exchanger", U, UAP, "Memindahkan panas antara dua aliran tanpa mencampurnya.", "Moves heat between two streams without mixing them.", "aliran panas, aliran dingin", "aliran panas, aliran dingin", "kW", ("baja-rol-air", "baja-stove-rekuperator", "orc"))
alat("pengering", "Pengering", "Dryer", U, UAP, "Menguapkan air dari bahan.", "Evaporates water from material.", "bahan basah, panas", "bahan kering, uap air", "t/jam", ("bakar-padat", "pompa-panas-*"))
alat("tungku", "Tungku", "Furnace", U, BAKAR, "Memanaskan atau melelehkan bahan.", "Heats or melts material.", "bahan, bahan bakar, udara", "bahan panas, gas buang", "t/jam", ("bakar-padat", "ccs-boiler"))
alat("pompa", "Pompa", "Pump", U, CAIR, "Memindahkan cairan.", "Moves liquid.", "cairan, listrik", "cairan", "m3/jam", ("baja-kipas-pompa",))
alat("motor", "Motor listrik", "Electric motor", U, LISTRIK, "Memutar mesin lain dengan listrik.", "Drives another machine with electricity.", "listrik", "tenaga putar", "kW", ("semen-motor", "baja-rol-penggerak", "eaf-kecepatan"))
alat("kipas", "Kipas", "Fan", U, GAS, "Mengalirkan udara atau gas buang.", "Moves air or flue gas.", "gas, listrik", "gas", "m3/jam", ("semen-kipas", "baja-bof-kipas", "baja-kipas-pompa"))
alat("kompresor", "Kompresor udara", "Air compressor", U, GAS, "Membuat udara bertekanan.", "Makes compressed air.", "udara, listrik", "udara tekan", "m3/jam")
alat("menara-pendingin", "Menara pendingin", "Cooling tower", U, DINGIN, "Mendinginkan air dengan penguapan.", "Cools water by evaporation.", "air hangat, udara", "air dingin, uap air", "m3/jam")
alat("chiller", "Chiller", "Chiller", U, DINGIN, "Membuat air dingin untuk proses atau ruangan.", "Makes chilled water for process or buildings.", "air, listrik", "air dingin", "kW")
alat("turbin-uap", "Turbin uap", "Steam turbine", U, LISTRIK, "Mengubah tekanan uap menjadi tenaga putar.", "Turns steam pressure into shaft power.", "uap", "tenaga putar, uap bekas", "MW", ("chp-biomassa", "chp-limbah", "orc"), [lct("orc", "efisiensi", "Efisiensi listrik ORC dari panas buang")])
alat("turbin-gas", "Turbin gas", "Gas turbine", U, LISTRIK, "Membakar gas untuk tenaga putar; gas buangnya masih panas.", "Burns gas for shaft power; its exhaust is still hot.", "gas, udara", "listrik, gas buang panas", "MW", ("chp-gas", "fuel-cell"), [lct("chp-gas", "efisiensi", "Efisiensi listrik kogenerasi turbin gas")])
alat("generator", "Generator", "Generator", U, LISTRIK, "Mengubah tenaga putar menjadi listrik.", "Turns shaft power into electricity.", "tenaga putar", "listrik", "MW")
alat("trafo", "Trafo dan panel listrik", "Transformer and switchboard", U, LISTRIK, "Membagi listrik ke seluruh pabrik.", "Distributes electricity to the plant.", "listrik", "listrik", "MVA", ("eaf-trafo",))
alat("plts", "PLTS", "Solar PV", U, LISTRIK, "Membuat listrik dari sinar matahari.", "Makes electricity from sunlight.", "sinar matahari", "listrik", "kWp", ("plts-*",), [lct("plts-tanah", "sinar matahari", "Hasil listrik rata-rata Indonesia")])
alat("filter-kain", "Filter kain", "Bag filter", U, GAS, "Menyaring debu dari gas buang dengan kantong kain.", "Filters dust from flue gas with fabric bags.", "gas berdebu", "gas bersih, debu", "m3/jam")
alat("esp", "Penangkap debu elektrostatik", "Electrostatic precipitator", U, GAS, "Menangkap debu dari gas buang dengan medan listrik.", "Catches dust from flue gas with an electric field.", "gas berdebu, listrik", "gas bersih, debu", "m3/jam")
alat("penyerap", "Penangkap CO2", "CO2 capture unit", U, GAS, "Menyerap CO2 dari gas buang dengan pelarut.", "Absorbs CO2 from flue gas with a solvent.", "gas buang, uap, listrik", "CO2, gas bersih", "t CO2/jam", ("ccs-*",))
alat("kompresor-co2", "Kompresor CO2", "CO2 compressor", U, GAS, "Menaikkan tekanan CO2 untuk dikirim atau disimpan.", "Raises CO2 pressure for transport or storage.", "CO2, listrik", "CO2 bertekanan", "t CO2/jam", ("ccs-*",), ikon="kompresor-torak")
alat("reaktor", "Reaktor", "Reactor", U, KIMIA, "Tempat reaksi kimia.", "Where a chemical reaction takes place.", "bahan, panas", "hasil reaksi", "m3")
alat("kolom", "Kolom distilasi", "Distillation column", U, KIMIA, "Memisahkan campuran menurut titik didih.", "Separates a mixture by boiling point.", "campuran, uap", "hasil atas, hasil bawah", "t/jam", ("pompa-panas-*",))
alat("elektroliser", "Elektroliser", "Electrolyzer", U, KIMIA, "Membuat hidrogen dari air dan listrik.", "Makes hydrogen from water and electricity.", "listrik, air", "hidrogen, oksigen", "MW", ("elektrolisis-*",), [lct("elektrolisis-100", "efisiensi", "Efisiensi elektroliser alkali 100 MW")])
alat("ipal", "Pengolahan air limbah", "Wastewater treatment", U, CAIR, "Membersihkan air limbah sebelum dibuang atau dipakai lagi.", "Cleans wastewater before discharge or reuse.", "air limbah, listrik", "air bersih, lumpur", "m3/hari")
# ---- Semen
alat("vrm", "Penggiling rol vertikal", "Vertical roller mill", S, GILING, "Menggiling sekaligus mengeringkan bahan baku atau semen.", "Grinds and dries raw material or cement in one machine.", "bahan, gas panas, listrik", "tepung, gas", "t/jam", ("semen-giling-baku-vrm", "semen-vrm", "semen-pemisah-baku"))
alat("ball-mill", "Penggiling bola", "Ball mill", S, GILING, "Menggiling dengan bola baja di tabung berputar.", "Grinds with steel balls in a rotating tube.", "bahan, listrik", "tepung", "t/jam", ("semen-vrm", "semen-roller-press", "semen-giling-baku-*", "semen-pemisah"))
alat("roller-press", "Roller press", "Roller press", S, GILING, "Menekan bahan di antara dua rol sebelum digiling halus.", "Presses material between two rolls before fine grinding.", "bahan, listrik", "bahan remuk", "t/jam", ("semen-roller-press", "semen-giling-baku-rol"))
alat("pemisah", "Pemisah", "Separator", S, GILING, "Memisahkan tepung halus dari yang harus digiling lagi.", "Separates fine powder from what must be ground again.", "tepung, udara", "halus, kasar", "t/jam", ("semen-pemisah*",))
alat("penggiling-batu-bara", "Penggiling batu bara", "Coal mill", S + B, GILING, "Menggiling dan mengeringkan batu bara untuk pembakar.", "Grinds and dries coal for the burners.", "batu bara, gas panas, listrik", "tepung batu bara", "t/jam", ("semen-pemisah-baku",),
     [dict(nama="Listrik, penggiling rol", rendah=16, tinggi=18, satuan="kWh/ston", sumber="epa-semen", hal="hal. 19", cek="2026-12-27"), dict(nama="Listrik, penggiling tabung", rendah=25, tinggi=26, satuan="kWh/ston", sumber="epa-semen", hal="hal. 19", cek="2026-12-27")])
alat("pemanas-awal", "Menara pemanas awal", "Preheater tower", S, BAKAR, "Memanaskan tepung baku dengan gas kiln lewat beberapa siklon.", "Heats raw meal with kiln gas through several cyclones.", "tepung baku, gas kiln", "tepung panas, gas buang", "t/hari", ("semen-siklon", "semen-pemanas-bertingkat", "semen-tambah-tingkat", "semen-ph", "semen-phpc", "semen-refraktori", "ccs-semen-*"))
alat("kalsinator", "Kalsinator", "Calciner", S, BAKAR, "Mengurai sebagian besar batu kapur sebelum masuk kiln.", "Decomposes most of the limestone before the kiln.", "tepung panas, bahan bakar, udara tersier", "tepung terkalsinasi, gas", "t/hari", ("semen-phpc", "semen-gyrotherm", "ccs-semen-*"))
alat("kiln", "Kiln putar", "Rotary kiln", S, BAKAR, "Membakar tepung baku menjadi klinker.", "Burns raw meal into clinker.", "tepung panas, bahan bakar, udara", "klinker panas, gas kiln", "t/hari", ("semen-kiln-kendali", "semen-gyrotherm", "semen-isolasi", "semen-refraktori", "semen-ph*", "klinker-kering", "ccs-semen-*"),
     [lct("klinker-kering", "pakai", "Panas, kiln kering dengan pemanas awal dan prakalsiner", "bahan bakar", 3.6, "GJ/t"), lct("klinker-kering", "pakai", "Listrik sampai klinker", "listrik", 1000, "kWh/t")])
alat("pendingin-klinker", "Pendingin klinker", "Clinker cooler", S, DINGIN, "Mendinginkan klinker dan mengembalikan udara panas ke kiln.", "Cools clinker and returns hot air to the kiln.", "klinker panas, udara", "klinker, udara panas", "t/hari", ("semen-pendingin", "semen-whr"))
alat("pengemasan", "Pengemasan", "Packing plant", S, ANGKUT, "Mengisi semen ke kantong atau truk curah.", "Fills cement into bags or bulk trucks.", "semen, listrik", "semen kemasan", "t/jam")
# ---- Baja
alat("sinter", "Pabrik sinter", "Sinter plant", B, BAKAR, "Menggumpalkan bijih halus menjadi umpan tanur.", "Fuses fine ore into furnace feed.", "bijih halus, kokas halus, gas", "sinter, gas buang", "t/hari", ("baja-sinter-*",), [baja(2.6, "GJ/t", 38)])
alat("oven-kokas", "Oven kokas", "Coke oven", B, BAKAR, "Memanaskan batu bara tanpa udara menjadi kokas.", "Heats coal without air into coke.", "batu bara kokas, gas", "kokas, gas oven kokas", "t/hari", ("baja-kokas-*",), [baja(4.9, "GJ/t", 39)])
alat("tanur-tinggi", "Tanur tinggi", "Blast furnace", B, BAKAR, "Mereduksi bijih besi menjadi besi cair.", "Reduces iron ore to hot metal.", "sinter, kokas, udara panas", "besi cair, terak, gas tanur", "t/hari", ("baja-pci-*", "baja-ngi-*", "baja-tanur-kendali", "baja-trt", "baja-bfg", "hdri-eaf"), [baja(13.9, "GJ/t", 40)])
alat("tungku-udara", "Tungku udara panas", "Hot blast stove", B, BAKAR, "Memanaskan udara tiup untuk tanur tinggi.", "Heats the blast for the blast furnace.", "udara, gas tanur", "udara panas, gas buang", "m3/jam", ("baja-stove-*",))
alat("trt", "Turbin gas puncak tanur", "Top gas recovery turbine", B, LISTRIK, "Membuat listrik dari tekanan gas tanur tinggi.", "Makes electricity from blast furnace gas pressure.", "gas tanur bertekanan", "listrik, gas tanur", "MW", ("baja-trt",), ikon="turbin-uap")
alat("penampung-gas", "Penampung gas", "Gas holder", B, GAS, "Menampung gas proses sebelum dipakai lagi.", "Holds process gas before it is used again.", "gas proses", "gas proses", "m3", ("baja-bfg", "baja-bof-gas", "baja-chp"))
alat("konverter", "Konverter oksigen", "Basic oxygen furnace", B, BAKAR, "Meniup oksigen ke besi cair menjadi baja.", "Blows oxygen into hot metal to make steel.", "besi cair, skrap, oksigen", "baja cair, terak, gas", "t/hari", ("baja-bof-*", "hdri-eaf"), [baja(0.7, "GJ/t", 44)])
alat("busur-listrik", "Tungku busur listrik", "Electric arc furnace", B, BAKAR, "Melelehkan skrap atau besi spons dengan listrik.", "Melts scrap or sponge iron with electricity.", "skrap, besi spons, listrik", "baja cair, terak, gas buang", "t/hari", ("eaf-*",), [baja(5.5, "GJ/t", 44)])
alat("tungku-ladle", "Tungku ladle", "Ladle furnace", B, BAKAR, "Mengatur suhu dan susunan baja cair.", "Adjusts the temperature and chemistry of liquid steel.", "baja cair, listrik", "baja cair", "t/hari", ("baja-ladle",))
alat("tanur-reduksi", "Tanur reduksi langsung", "Direct reduction furnace", B, BAKAR, "Mereduksi bijih besi padat dengan gas alam atau hidrogen.", "Reduces solid iron ore with natural gas or hydrogen.", "bijih besi, gas pereduksi", "besi spons, gas buang", "t/hari", ("hdri-eaf", "elektrolisis-*"))
alat("cor-kontinu", "Mesin cor kontinu", "Continuous caster", B, BENTUK, "Membekukan baja cair menjadi slab atau billet.", "Solidifies liquid steel into slabs or billets.", "baja cair, air", "slab, billet", "t/hari", ("baja-slab-tipis", "baja-ladle"), [baja(0.7, "GJ/t", 49)])
alat("tungku-ulang", "Tungku pemanas ulang", "Reheating furnace", B, BAKAR, "Memanaskan slab sebelum dirol.", "Heats slabs before rolling.", "slab, gas, udara", "slab panas, gas buang", "t/jam", ("baja-rol-panas-langsung", "baja-rol-pembakar", "baja-rol-isolasi", "baja-rol-oksigen"))
alat("rol-panas", "Pabrik rol panas", "Hot rolling mill", B, BENTUK, "Menipiskan slab panas menjadi lembaran atau batang.", "Thins hot slabs into sheet or bar.", "slab panas, listrik", "baja canai panas", "t/jam", ("baja-rol-kendali", "baja-rol-penggerak", "baja-rol-air", "baja-pelumas"), [baja(5.4, "GJ/t", 50)])
alat("rol-dingin", "Pabrik rol dingin", "Cold rolling mill", B, BENTUK, "Menipiskan lembaran pada suhu ruang.", "Thins sheet at room temperature.", "baja canai panas, listrik", "baja canai dingin", "t/jam", ("baja-anil-panas", "baja-pikel-uap", "baja-rol-penggerak"), [baja(2.8, "GJ/t", 52)])


def periksa():
    import fnmatch
    ids = [t["id"] for t in LCT["teknologi"]]
    assert len({a["id"] for a in A}) == len(A)
    for a in A:
        assert a["ikon"] in IKON, a["id"]
        for p in a["lct"]:
            assert fnmatch.filter(ids, p), (a["id"], p)
    print(len(A), "alat;", len({a["ikon"] for a in A}), "ikon; tidak dipakai:", set(IKON) - {a["ikon"] for a in A})


KATA = json.loads((HERE / "kata.json").read_text("utf-8")) if (HERE / "kata.json").exists() else {}
if __name__ == "__main__":
    periksa()
    perlu = {x for a in A for x in (*a["masuk"], *a["keluar"])} | {e["nama"] for a in A for e in a["energi"]}
    if perlu - set(KATA):
        print("Belum ada padanan Inggris:", json.dumps(sorted(perlu - set(KATA)), ensure_ascii=False))
    used = {e["sumber"] for a in A for e in a["energi"]}
    inggris = {k: KATA[k] for k in sorted(perlu & set(KATA))} | {t: LCT["inggris"][t] for k in sorted(used) for t in (SUMBER[k]["judul"], SUMBER[k].get("lisensi", "")) if t in LCT["inggris"]}
    data = dict(paket="divo-alat", nama="Paket alat Divo", versi="1.0.0", tanggal="2026-12-27", format=1, sumber={k: SUMBER[k] for k in sorted(used)}, ikon=IKON, inggris=inggris, alat=A)
    (ROOT / "src/divo/data/alat.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
