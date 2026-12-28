"""Menyusun paket LCT dari `data.py` dan dokumen sumber: `python tools/lct/bangun.py <folder dokumen>`.

Setiap angka dicocokkan dulu dengan halaman aslinya (T3-9). Paket tidak ditulis bila ada satu saja yang tidak ketemu.
Hasil pencocokan ikut tersimpan di setiap angka dan di catatan_cek.json.
"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import data as D
import industri as I

AKAR = Path(__file__).resolve().parents[2]
TUJUAN = AKAR / "src/divo/data/lct.json"
TAUTAN = Path(__file__).parent / "tautan.json"
SEDERHANA = {"C": "hasilnya bergantung lokasi", "EX": "sudah banyak dipakai", "N": "hanya untuk unit baru", "P": "belum matang", "S": "produk atau keadaan tertentu", "EE": "ada dampak lingkungan lain"}


def angka(jenis, nilai, satuan, sumber, hal, rendah=0, tinggi=0, **lain):
    x = dict(jenis=jenis, nilai=nilai, satuan=satuan, sumber=sumber, hal=hal)
    if rendah and tinggi and rendah != tinggi:
        x |= dict(rendah=rendah, tinggi=tinggi)
    return x | {k: v for k, v in lain.items() if v not in (None, "")}


def tek(id_, id_nama, en, **x):
    return dict(id=id_, nama=dict(id=id_nama, en=en), **x)


class Dokumen:
    """Teks halaman dokumen sumber, untuk mencocokkan angka."""

    def __init__(self, folder):
        self.folder, self.isi, self.catatan, self.salah = Path(folder), {}, [], []
        self.csv = {n: self._csv(n) for n in ("pypsa_costs_2025.csv", "pypsa_costs_2050.csv")}

    def _csv(self, nama):
        out = {}
        for r in csv.DictReader((self.folder / nama).open(encoding="utf8")):
            out[r["technology"], r["parameter"]] = r
        return out

    def halaman(self, berkas, n, cara="-raw"):
        k = berkas, n, cara
        if k not in self.isi:
            if berkas.endswith(".txt"):
                t = (self.folder / berkas).read_text("utf-8")
            else:
                t = subprocess.run(["pdftotext", cara, "-f", str(n), "-l", str(n), str(self.folder / berkas), "-"], capture_output=True).stdout.decode("latin1")
            self.isi[k] = t
        return self.isi[k]

    def cek(self, siapa, x, berkas, pdf, tulisan, baris="", cara="-raw"):
        """`tulisan`: bentuk angka seperti tercetak. `baris`: awal baris tabel tempat angkanya harus berada."""
        t = self.halaman(berkas, pdf, cara)
        if baris:
            rapat = lambda s: re.sub(r"[^a-z0-9]+", "", s.lower())
            cocok = [i for i, b in enumerate(t.splitlines()) if rapat(baris) and rapat(baris) in rapat(b)]
            t = "\n".join("\n".join(t.splitlines()[i:i + 2]) for i in cocok)
        baca = lambda s: float(re.sub(r"[%,]", "", s))
        punya = {baca(w) for w in re.findall(r"(?<![\d.])-?(?:\d[\d,]*)?\.?\d+", t.replace("\u2212", "-").replace("\xad", "-"))}
        ada = all(baca(w) in punya or -baca(w) in punya and baca(w) > 0 for w in tulisan)      # rentang "2.5-5" terbaca sebagai -5
        self.catatan.append(dict(teknologi=siapa, jenis=x["jenis"], nilai=x["nilai"], berkas=berkas, halaman_pdf=pdf, dicari=tulisan, baris=baris, cocok=ada))
        if not ada:
            self.salah.append(f"{siapa}: {x['jenis']} {tulisan} tidak ada di {berkas} hal. {pdf} {baris!r}")
        x["cek"] = D.TANGGAL
        return x


def baja(dok):
    out = []
    for r in D.BAJA + D.BAJA_KURANG:
        lengkap = len(r) == 15
        id_, nid, en, proses, dasar, hal, baris, bakar, listrik, op, inv, kode = r[:12]
        lb, umur = (r[12], r[13]) if lengkap else ("", None)
        kat = r[-1]
        pdf = 62 + int(hal[2:])
        A = []
        def tambah(jenis, nilai, satuan, cetak, **k):
            A.append(dok.cek(id_, angka(jenis, nilai, satuan, "epa-baja", f"hal. {hal}", **k), "epa_ironsteel.pdf", pdf, [cetak], baris, "-table"))
        cetak = lambda v: f"{v:g}"
        if inv is not None:
            tambah("investasi", inv, "USD/(t/tahun)", cetak(inv))
        if bakar:
            tambah("hemat", bakar, "GJ/t", cetak(bakar), peran="bahan bakar")
        if listrik:
            tambah("hemat", listrik, "GJ/t", cetak(listrik), peran="listrik")
        if op:
            tambah("operasi", op, "USD/t", cetak(op))
        if umur:
            A.append(dok.cek(id_, angka("umur", umur, "tahun", "lbnl-baja", "Lampiran A, hal. 34"), "lbnl_baja.pdf", 41, [str(umur)], lb, "-table"))
        ket = [SEDERHANA[k] for k in kode.split()]
        out.append(tek(id_, nid, en, kategori=kat, industri=["baja"], proses=proses, pasang="retrofit", dasar=dasar, tempat="busur listrik" if id_.startswith("eaf-") else "konverter oksigen" if id_.startswith("baja-bof") or id_ == "baja-ladle" else dasar, uang="USD", tahun_harga=2008, wilayah="Amerika Serikat",
                       kepercayaan="rendah" if {"N", "S", "P"} & set(kode.split()) or not lengkap else "tengah", angka=A, ciri=ket))
    return out


def semen(dok):
    out = []
    for id_, nid, en, proses, hal, tahun, isi, (lhal, lb, umur), kat, cat in D.SEMEN:
        A, pdf, S = [], hal + 3, "ston"
        def tambah(jenis, nilai, satuan, cetak, geser=0, **k):
            A.append(dok.cek(id_, angka(jenis, nilai, satuan, "epa-semen", f"hal. {hal + geser}", **k), "epa_cement.pdf", pdf + geser, cetak))
        def bentuk(v, lo, hi):
            f = lambda x: f"{x:,}" if x >= 1000 else f"{x:g}"
            return [f(lo), f(hi)] if lo else [f(v)]
        v, lo, hi = isi["inv"]
        teks = {(8, 0, 0): ["8"], (.5, 0, 0): ["0.50"], (2.5, 0, 0): ["2.50"], (12.8, 0, 0): ["12.80"], (5.0, 0, 0): ["5.0"], (2.9, 0, 0): ["2.90"]}.get((v, lo, hi)) or bentuk(v, lo, hi)
        tambah("investasi", v, f"USD/({S}/tahun)", teks, rendah=lo, tinggi=hi, turunan="titik tengah rentang" if lo else "")
        for apa, peran in (("bakar", "bahan bakar"), ("listrik", "listrik")):
            if apa in isi:
                v, lo, hi, u = isi[apa]
                tambah("hemat", v, f"{u}/{S}", bentuk(abs(v), lo, hi), peran=peran, rendah=lo, tinggi=hi, turunan="titik tengah rentang" if lo and v not in (2.1,) else "")
        if "persen" in isi:
            v, lo, hi = isi["persen"]
            tambah("hemat", v, "%", bentuk(v, lo, hi), peran="bahan bakar", rendah=lo, tinggi=hi, turunan="titik tengah rentang")
        if "op" in isi:
            v = isi["op"]
            tambah("operasi", v, f"USD/{S}", ["0.2", "0.3"] if v == .25 else [f"{abs(v):.2f}"], geser=1 if id_ == "semen-ph" else 0, turunan="titik tengah rentang" if v == .25 else "")
        A.append(dok.cek(id_, angka("umur", umur, "tahun", "lbnl-semen", f"Lampiran A, hal. {lhal}"), "lbnl_semen.pdf", int(lhal) + 7, [str(umur)], lb, "-table"))
        rendah = "Umur diambil" in cat or any(x.get("rendah") and x["tinggi"] > 3 * x["rendah"] for x in A) or id_ == "semen-whr"
        out.append(tek(id_, nid, en, kategori=kat, industri=["semen"], proses=proses, pasang="retrofit", dasar="semen", tempat="semen" if proses in ("motor dan pompa",) or id_ in ("semen-roller-press", "semen-vrm", "semen-pemisah") else "klinker", uang="USD", tahun_harga=tahun, wilayah="Amerika Serikat",
                       kepercayaan="rendah" if rendah else "tengah", angka=A, ciri=[], **({"catatan": cat} if cat else {})))
    return out


def baris_csv(dok, siapa, baris, par, jenis, satuan, k=1.0, sumber="dea", **lain):
    r = dok.csv["pypsa_costs_2025.csv"].get((baris, par))
    if r is None:
        return None
    asal = r["source"]
    if "JRC" in asal[:4]:
        sumber = "jrc"
    elif asal.startswith("IEA"):
        sumber = "iea"
    elif asal.startswith("IPCC"):
        sumber = "ipcc"
    elif asal.startswith("National Petroleum"):
        sumber = "npc"
    elif asal.startswith(("Agha", "Tartiere")):
        sumber = "orc"
    elif not asal.startswith(("Danish", "Combination", "DEA", "Calculated")):
        raise SystemExit(f"{siapa}: sumber '{asal[:60]}' belum dikenal")
    rinci = re.sub(r"\s+", " ", r["further description"]).split(":")[0].strip()
    x = angka(jenis, round(float(r["value"]) * k, 6), satuan, sumber, f"baris '{baris}', {par}" + (f"; lembar asal {rinci}" if sumber == "dea" and re.match(r"\d", rinci) else ""), **lain)
    if asal.startswith("Combination"):
        x["turunan"] = "gabungan dua baris oleh PyPSA"
    if asal.startswith("Calculated"):
        x["turunan"] = "dihitung PyPSA dari efisiensi listrik dan rasio tekanan balik"
    x["cek"] = D.TANGGAL
    dok.catatan.append(dict(teknologi=siapa, jenis=jenis, nilai=x["nilai"], berkas="pypsa_costs_2025.csv", baris=f"{baris} / {par}", cocok=True))
    return x


def turun(dok, siapa, baris):
    a, b = (float(dok.csv[f"pypsa_costs_{y}.csv"][baris, "investment"]["value"]) for y in (2025, 2050))
    p = round(100 * (1 - (b / a) ** (1 / 25)), 3)
    if p <= 0:
        return []
    x = baris_csv(dok, siapa, baris, "investment", "penurunan", "%")
    return [x | dict(nilai=p, hal=x["hal"] + f"; dari {round(a, 4):.10g} (2025) ke {round(b, 4):.10g} (2050)", turunan="dihitung dari nilai 2025 dan 2050")]


def utilitas(dok):
    out = []
    for id_, nid, en, baris, proses, hasil, bahan, kat, lain in D.UTILITAS:
        g = lambda par, jenis, satuan, k=1.0, **x: baris_csv(dok, id_, baris, par, jenis, satuan, k, **x)
        masukan = lain.get("masukan")
        A = []
        if not lain.get("tanpa_harga"):
            unit = dok.csv["pypsa_costs_2025.csv"][baris, "investment"]["unit"]
            A += [g("investment", "investasi", "EUR/kW", 1 / 1000 if "/MW" in unit else 1.0, per="masukan" if masukan else "")] + turun(dok, id_, baris)
        A += [g("FOM", "tetap", "%"), g("VOM", "variabel", "EUR/MWh"), g("lifetime", "umur", "tahun")]
        if bahan:
            A.append(g(lain.get("masuk", "efficiency"), "efisiensi", "%", 100.0, peran=bahan))
        if lain.get("panas"):
            A.append(g("efficiency-heat", "hasil samping", "%", 100.0, peran="panas"))
        if lain.get("tangkap"):
            A.append(baris_csv(dok, id_, lain["tangkap"], "capture_rate", "tangkap", "%", 100.0))
        if lain.get("surya"):
            A.append(dok.cek(id_, angka("sinar matahari", 3.77, "kWh/kWp per hari", "bankdunia", "bagian 3.2"), "wb_pv.txt", 1, ["3.77"]))
        A = [x for x in A if x]
        for x in A:
            if not x.get("per"):
                x.pop("per", None)
        semua = id_ in ("orc", "plts-atap", "plts-tanah")
        cat = {"surya": "Dihitung per tahun, jadi pergantian siang dan malam belum diperhitungkan.", "panas": ""}
        catatan = cat["surya"] if lain.get("surya") else "Efisiensi 12% adalah perkiraan kasar di sumbernya; bergantung pada suhu panas buang." if id_ == "orc" else \
            "Investasinya tidak dimasukkan karena sumbernya komunikasi pribadi. Isi harga dari penawaran atau studi Anda sebelum menerapkannya." if lain.get("tanpa_harga") else ""
        out.append(tek(id_, nid, en, kategori=kat, industri=["semen", "baja", "utilitas umum"] if semua else ["baja", "utilitas umum"] if hasil == "hidrogen" else ["utilitas umum"], proses=proses,
                       pasang="tambahan" if semua or hasil == "hidrogen" or id_ == "fuel-cell" else "pengganti", hasil=hasil, uang="EUR", tahun_harga=2025,
                       wilayah="Eropa", kepercayaan="rendah" if id_ == "orc" or lain.get("tanpa_harga") else "tengah" if any(x.get("turunan", "").startswith("gabungan") for x in A) or id_.startswith("smr") else "tinggi",
                       angka=A, ciri=[], **{k: lain[k] for k in ("suhu", "ukuran") if k in lain}, **({"catatan": catatan} if catatan else {})))
    return out


def tangkap(dok):
    out = []
    for id_, nid, en, baris, _, industri, proses in D.TANGKAP:
        g = lambda par, jenis, satuan, k=1.0, **x: baris_csv(dok, id_, baris, par, jenis, satuan, k, **x)
        uang = "USD" if "carbon capture retrofit" in baris else "EUR"
        r = dok.csv["pypsa_costs_2025.csv"]
        A = [g("investment", "investasi", f"{uang}/(t CO2/jam)")] + turun(dok, id_, baris) + [g("FOM", "tetap", "%"), g("VOM", "variabel", f"{uang}/t CO2"), g("lifetime", "umur", "tahun"),
             g("capture_rate", "tangkap", "%", 100.0), g("heat-input", "pakai", "MWh/t CO2", peran="panas"), g("gas-input", "pakai", "MWh/t CO2", peran="bahan bakar")]
        listrik = g("electricity-input", "pakai", "MWh/t CO2", peran="listrik")
        if (baris, "compression-electricity-input") in r:
            tambahan = float(r[baris, "compression-electricity-input"]["value"])
            listrik |= dict(nilai=round(listrik["nilai"] + tambahan, 6), hal=listrik["hal"] + f" {listrik['nilai']:g} ditambah compression-electricity-input {tambahan:g}", turunan="penangkapan ditambah kompresi")
        A = [x for x in [*A, listrik] if x]
        out.append(tek(id_, nid, en, kategori="CCS/CCUS", industri=industri, proses=proses, pasang="penangkap", dasar="CO2", uang=uang, tahun_harga=2025, wilayah=D.SUMBER[A[0]["sumber"]]["wilayah"],
                       kepercayaan="tengah" if uang == "EUR" else "rendah", angka=A, ciri=[],
                       catatan="Belum termasuk pengangkutan dan penyimpanan CO2; isi biayanya saat menerapkan." + (" Panasnya berasal dari pembakaran gas alam." if baris.startswith("cement carbon") else "")))
    return out


def lain(dok):
    b = "cement dry clinker"
    i = "klinker-kering"
    g = lambda par, jenis, satuan, k=1.0, **x: baris_csv(dok, i, b, par, jenis, satuan, k, **x)
    klinker = tek(i, "Kiln kering baru dengan pemanas awal dan prakalsiner", "New dry kiln with preheater and precalciner", kategori="efisiensi energi", industri=["semen"], proses="kiln", pasang="pengganti",
                  hasil="klinker", uang="EUR", tahun_harga=2025, wilayah="Uni Eropa", kepercayaan="rendah", ciri=[],
                  angka=[g("investment", "investasi", "EUR/(t/jam)"), g("FOM", "tetap", "%"), g("VOM", "variabel", "EUR/t"), g("lifetime", "umur", "tahun"), g("heat-input", "pakai", "MWh/t", peran="bahan bakar"),
                         g("electricity-input", "pakai", "MWh/t", peran="listrik"), g("carbondioxide-output", "CO2 proses", "t CO2/t"),
                         dok.cek(i, angka("pakai", 1.65, "t/t", "epa-semen", "hal. 7", peran="bahan baku"), "epa_cement.pdf", 10, ["1.65"])],
                  catatan="Harga aslinya 125 EUR per ton kapasitas per tahun; Divo memakai 8.760 jam untuk membaliknya. Kebutuhan bahan baku diambil dari US EPA.")
    v, i = D.VOGL, "hdri-eaf"
    c = lambda jenis, nilai, satuan, pdf, cetak, **x: dok.cek(i, angka(jenis, nilai, satuan, "vogl", f"hal. {735 + pdf}", **x), "vogl.pdf", pdf, cetak)
    op = round(v["paduan"][0] * v["paduan"][1] / 1000 + v["elektrode"][0] * v["elektrode"][1] + v["kerja"], 3)
    baja_h2 = tek(i, "Baja dari besi spons hidrogen (reduksi langsung, busur listrik)", "Hydrogen direct reduction and electric arc steel", kategori="hidrogen", industri=["baja"], proses="tungku", pasang="pengganti",
                  hasil="baja", uang="EUR", tahun_harga=2018, wilayah="Eropa", kepercayaan="rendah", ciri=[],
                  angka=[c("investasi", v["inv"], "EUR/(t/tahun)", 6, ["574"]), c("tetap", v["tetap"], "%", 4, ["3%"]),
                         c("variabel", op, "EUR/t", 4, ["1777", "53.2", "11"], turunan="paduan 11 kg x 1.777 EUR/t, elektrode 8 EUR, dan tenaga kerja 53,2 EUR per ton baja"),
                         c("umur", v["umur"], "tahun", 4, ["20"]), c("pakai", v["listrik"], "MWh/t", 4, ["3.48"], peran="listrik"),
                         c("pakai", v["pelet"] / 1000, "t/t", 4, ["1504"], peran="bijih besi"), c("CO2 proses", v["co2"] / 1000, "t CO2/t", 6, ["53"])],
                  catatan="Sudah termasuk elektroliser, tungku poros, dan busur listrik. Harganya 2015 sampai 2018. Elektroliser di sumbernya berumur 10 tahun; penggantiannya belum dihitung. Kapur 50 kg per ton baja belum dihitung biayanya.")
    return [klinker, baja_h2]


def industri(dok):
    """Empat industri v1.2. Yang tidak ada di sumbernya (umur, harga) tidak diisi."""
    out = []

    def satu(id_, nid, en, industri_, proses, dasar, uang, tahun, wilayah, A, catatan="", kategori="", yakin="tengah"):
        kat = kategori or (I.L if id_ in I.PANAS else I.P_ if id_ in I.RENDAH else I.E)
        out.append(tek(id_, nid, en, kategori=kat, industri=[industri_], proses=proses, pasang="retrofit", dasar=dasar, tempat=dasar, uang=uang, tahun_harga=tahun,
                       wilayah=wilayah, kepercayaan=yakin, angka=A, ciri=[], **({"catatan": catatan} if catatan else {})))

    def cek(A, id_, x, berkas, pdf, cetak, baris="", cara="-raw"):
        A.append(dok.cek(id_, x, berkas, pdf, cetak, baris, cara))

    cetak = lambda v: f"{v:.10g}"

    for id_, nid, en, proses, dasar, listrik, bakar, _, inv, op, umur, pdf, baris in I.KERTAS:
        A, hal = [], f"hal. {pdf - 7}"
        def t(jenis, nilai, satuan, **k):
            cek(A, id_, angka(jenis, nilai, satuan, "lbnl-kertas", hal, **k), "lbnl_kertas.pdf", pdf, [cetak(nilai)], baris, "-table")
        t("investasi", inv, "USD/(t/tahun)")
        if bakar:
            t("hemat", bakar, "GJ/t", peran="bahan bakar")
        if listrik:
            t("hemat", listrik, "kWh/t", peran="listrik")
        if op:
            t("operasi", op, "USD/t")
        t("umur", umur, "tahun")
        satu(id_, nid, en, "pulp dan kertas", proses, dasar, "USD", 2010, "Tiongkok", A)

    for id_, nid, en, proses, listrik, bakar, inv, op, pdf, baris in I.AMONIA:
        A, hal = [], f"hal. {pdf - 6}"
        def t(jenis, nilai, satuan, **k):
            cek(A, id_, angka(jenis, nilai, satuan, "lbnl-amonia", hal, **k), "lbnl_amonia.pdf", pdf, [cetak(nilai)], baris, "-table")
        t("investasi", inv, "CNY/(t/tahun)")
        if bakar:
            t("hemat", bakar, "GJ/t", peran="bahan bakar")
        if listrik:
            t("hemat", listrik, "kWh/t", peran="listrik")
        if op:
            t("operasi", op, "CNY/t")
        satu(id_, nid, en, "amonia dan pupuk", proses, "amonia", "CNY", 2012, "Tiongkok", A, "Sumbernya tidak memberi umur alat, jadi umurnya Anda isi sendiri.", yakin="rendah")

    for id_, nid, en, nilai, lo, hi, cari in I.NITRAT:
        A = []
        cek(A, id_, angka("kurangi gas", nilai, "%", "epa-nitrat", "hal. 9", lo, hi, peran="N2O", turunan="titik tengah rentang" if lo else ""), "epa_nitrat.pdf", 13, cari)
        satu(id_, nid, en, "amonia dan pupuk", "asam nitrat", "asam nitrat", "USD", 2010, "Amerika Serikat", A,
             "Sumbernya memberi biaya per ton CO2e, bukan per kapasitas, jadi harga dan umurnya Anda isi sendiri." + ("" if lo else " Sumbernya menulis lebih dari 80%; Divo memakai 80%."),
             kategori="pengurangan gas proses", yakin="tengah" if lo else "rendah")

    for id_, nid, en, proses, dasar, bakar, listrik, inv, pdf, catatan in I.TEKSTIL:
        A, hal = [], f"hal. {pdf - 5}"
        for x, peran in ((bakar, "bahan bakar"), (listrik, "listrik")):
            if x:
                nilai, lo, hi, satuan, cari = x
                cek(A, id_, angka("hemat", nilai, satuan, "lbnl-tekstil", hal, lo, hi, peran=peran, turunan="titik tengah rentang" if lo else ""), "lbnl_tekstil.pdf", pdf, cari)
        if inv:
            cek(A, id_, angka("investasi", inv[0], "USD/(t/tahun)", "lbnl-tekstil", hal), "lbnl_tekstil.pdf", pdf, inv[1])
        satu(id_, nid, en, "tekstil", proses, dasar, "USD", 2010, "Dunia", A, catatan, yakin="rendah")

    for id_, nid, en, proses, lo, hi, pdf, baris in I.BIR:
        A, rentang = [], lo != hi
        x = angka("hemat", round((lo + hi) / 2 * .009, 6), "GJ/kL", "lbnl-bir", f"hal. {pdf - 8}", round(lo * .009, 6) if rentang else 0, round(hi * .009, 6) if rentang else 0,
                  peran="bahan bakar", turunan="dikonversi dari kBtu per barel")
        cek(A, id_, x, "lbnl_bir.pdf", pdf, [cetak(lo), cetak(hi)], baris, "-table" if id_ in ("bir-pasteurisasi-kilat", "bir-pendingin-wort") else "-raw")
        satu(id_, nid, en, "makanan dan minuman", proses, "minuman", "USD", 2003, "Amerika Serikat", A, I.BIR_CATATAN, yakin="rendah")
    return out


def main(folder):
    dok = Dokumen(folder)
    tekno = semen(dok) + baja(dok) + tangkap(dok) + lain(dok) + utilitas(dok) + industri(dok)
    kejadian = {x["id"] for x in tekno}
    assert len(kejadian) == len(tekno), "id ganda"
    if dok.salah:
        print("\n".join(dok.salah))
        raise SystemExit(f"{len(dok.salah)} angka tidak ketemu di halamannya; paket tidak ditulis.")
    sumber = {k: {a: b for a, b in v.items() if a != "berkas"} for k, v in D.SUMBER.items()}
    kata = {teks for t in tekno for teks in [t["kategori"], t["proses"], t["wilayah"], t.get("dasar"), t.get("catatan"), t.get("suhu"), t.get("ukuran"), *t["industri"], *t["ciri"], *(x.get("turunan") for x in t["angka"]), *(x.get("peran") for x in t["angka"])] if teks}
    kata |= {s[k] for s in sumber.values() for k in ("judul", "lisensi", "wilayah")} | {s["judul"] for s in (*D.INDEKS.values(), *D.KURS.values())}
    kurang = sorted(k for k in kata if k not in D.INGGRIS)
    if kurang:
        raise SystemExit("Belum ada padanan Inggris:\n" + "\n".join(kurang))
    buka = json.loads(TAUTAN.read_text("utf-8")) if TAUTAN.exists() else {}
    for s in sumber.values():
        if s["tautan"] in buka:
            s["dibuka"] = buka[s["tautan"]]
    paket = dict(paket="divo-lct", nama="Paket LCT Divo", versi=D.VERSI, tanggal=D.TANGGAL, format=1, sumber=sumber,
                 indeks={k: v | dict(nilai={str(y): x for y, x in v["nilai"].items()}) for k, v in D.INDEKS.items()}, kurs=D.KURS,
                 rasio=[dict(dari="semen", ke="klinker", nilai=round(1 / .92, 6), sumber="epa-semen", hal="hal. 7", teks="0,92 t klinker per t semen")], inggris={k: D.INGGRIS[k] for k in sorted(kata) if D.INGGRIS[k] != k}, teknologi=tekno)
    r = dict(jenis="rasio", nilai=.92)
    dok.cek("rasio klinker", r, "epa_cement.pdf", 10, ["0.92"])
    assert not dok.salah
    TUJUAN.parent.mkdir(exist_ok=True)
    TUJUAN.write_bytes((json.dumps(paket, ensure_ascii=False, indent=1) + "\n").encode())
    Path(__file__).with_name("catatan_cek.json").write_bytes((json.dumps(dict(tanggal=D.TANGGAL, versi=D.VERSI, angka=dok.catatan), ensure_ascii=False, indent=0) + "\n").encode())
    lengkap = [t for t in tekno if {"investasi", "umur"} <= {x["jenis"] for x in t["angka"]} and {"hemat", "pakai", "efisiensi", "sinar matahari"} & {x["jenis"] for x in t["angka"]}]
    print(f"{len(tekno)} teknologi, {len(lengkap)} lengkap, {len(dok.catatan)} angka dicocokkan")
    print({i: (sum(i in t["industri"] for t in lengkap), sum(i in t["industri"] for t in tekno)) for i in sorted({x for t in tekno for x in t["industri"]})}, "(lengkap, semua)")


if __name__ == "__main__":
    main(sys.argv[1])
