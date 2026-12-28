"""Layar LCT: daftar teknologi, perbandingan, dialog penerapan, paket data, dan tambahan milik pengguna (T3).

Paket dari pemilik Divo dan tambahan pengguna disimpan di dua berkas terpisah, jadi memasang paket baru tidak menyentuh tambahan
(T3-5). Paket yang dipasang dari berkas dipakai bila versinya lebih baru daripada bawaan aplikasi (T3-6).
"""
from __future__ import annotations

import json
import os
import re
import uuid
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook

from .. import lct, sheet, store, units
from ..bahasa import Formula, J, T, Unit, canon, cap, code, listed, low, say
from ..book import BASE, View
from ..lct import LctError, Pilihan, angka
from ..schema import ASSUMPTION, SPEC, TECH, Addr
from ..series import SeriesError
from . import objects, table
from .objects import EditError

INDUSTRI = ("semen", "baja", "pulp dan kertas", "amonia dan pupuk", "tekstil", "makanan dan minuman", "utilitas umum")
PROSES = ("pengolahan bahan baku", "boiler dan uap", "kiln", "tungku", "pengering", "motor dan pompa", "udara tekan", "pendingin", "aliran gas buang", "penggilingan", "sinter dan kokas", "pengerolan", "pembangkit di lokasi", "hidrogen di lokasi", "seluruh pabrik",
          "pembuatan pulp", "pemulihan bahan kimia", "pembuatan kertas", "sintesis amonia", "gasifikasi dan reforming", "pemurnian gas", "konversi geser", "asam nitrat", "pemintalan",
          "pencelupan dan penyelesaian", "pengolahan minuman")
PERAN = ("bahan bakar", "listrik", "panas", "gas", "biomassa", "limbah", "hidrogen", "panas buang", "bahan baku", "bijih besi")
DASAR = ("semen", "klinker", "besi cair", "baja", "baja cair", "baja canai", "sinter", "kokas", "CO2", "pulp", "kertas", "amonia", "asam nitrat", "benang", "kain", "minuman")
AWAL = (("semen", "semen"), ("baja", "baja"), ("pulp", "pulp dan kertas"), ("kertas", "pulp dan kertas"), ("amonia", "amonia dan pupuk"), ("asam nitrat", "amonia dan pupuk"),
        ("benang", "tekstil"), ("kain", "tekstil"), ("minuman", "makanan dan minuman"))     # nama produk dan industrinya
BARU = "+"
LEWAT = "-"


class Pustaka:
    """Paket yang berlaku dan tambahan pengguna. Tanpa folder (demo web), tambahannya hanya ada di ingatan."""

    def __init__(self, folder: Path | None = None):
        self.folder, self.pesan, self.tunggu = folder, [], None
        self.bawaan = self.paket = lct.bawaan()
        self.isi = []
        self.muat()

    def muat(self):
        if self.folder:
            if x := self._baca("paket.json"):
                if lct.nomor(x.versi) > lct.nomor(self.bawaan.versi):
                    self.paket = x
            if x := self._baca("tambahan.json"):
                self.isi = x.data["teknologi"]
        self._susun()

    def _baca(self, name):
        p = self.folder / name
        if not p.exists():
            return None
        try:
            return lct.baca(p.read_bytes())
        except (OSError, LctError) as e:
            self.pesan.append(T("{0} tidak bisa dibaca dan tidak dipakai: {1}", str(p), str(e)))
            return None

    def _susun(self):
        self.tambahan = lct.Paket({**self.paket.data, "versi": "", "teknologi": self.isi, "sumber": {}}, "tambahan")

    def _tulis(self, name, data):
        if not self.folder:
            return
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            tmp = self.folder / f"{name}.{uuid.uuid4().hex[:6]}.tmp"
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
            os.replace(tmp, self.folder / name)
        except OSError as e:
            raise EditError(T("Tidak bisa menulis '{0}': {1}. Bila sedang terbuka di aplikasi lain, tutup dulu.", name, e.strerror or e)) from None

    def cari(self, kunci) -> tuple:
        milik, _, id_ = str(kunci).partition(":")
        p = self.tambahan if milik == "tambahan" else self.paket
        if id_ not in p.teknologi:
            raise EditError(T("Teknologi itu tidak ada di paket data."))
        return p, p.teknologi[id_]

    def semua(self):
        return [(p, t) for p in (self.tambahan, self.paket) for t in p.data["teknologi"]]

    # ---- Paket dari berkas (T3-6)
    def baca_paket(self, isi: bytes) -> dict:
        x = lct.baca(isi)
        if lct.nomor(x.versi) <= lct.nomor(self.paket.versi):
            raise EditError(T("Berkas ini versi {0}, sedangkan yang terpasang sudah versi {1}.", x.versi, self.paket.versi))
        a, b = self.paket.teknologi, x.teknologi
        self.tunggu = ("paket", x)
        salah = [T("{0}: {1}", x.nama(t), m[1]) for t in b.values() for m in lct.periksa(x, t) if m[2]]
        return dict(jenis="paket", versi=x.versi, lama=self.paket.versi, tanggal=x.tanggal, jumlah=len(b), tambah=[x.nama(b[k]) for k in b if k not in a][:200], hilang=[self.paket.nama(a[k]) for k in a if k not in b][:200],
                    ubah=[x.nama(b[k]) for k in b if k in a and lct.beda(a[k], b[k])][:200], salah=salah[:200])

    def pasang(self):
        jenis, x = self.tunggu or (None, None)
        if jenis is None:
            raise EditError(T("Pilih dulu berkasnya."))
        self.tunggu = None
        if jenis == "paket":
            self._tulis("paket.json", x.data)
            self.paket = x
        else:
            self._simpan([*(t for t in self.isi if t["id"] not in {y["id"] for y in x}), *x])
        self._susun()

    def lepas(self):
        """Kembali ke paket bawaan aplikasi. Berkas yang dipasang disimpan sebagai cadangan."""
        if self.folder and (p := self.folder / "paket.json").exists():
            os.replace(p, self.folder / "paket-dilepas.json")
        self.paket = self.bawaan
        self._susun()

    # ---- Tambahan pengguna (T3-7)
    def _simpan(self, isi):
        self._tulis("tambahan.json", dict(paket="divo-lct", nama="Tambahan", versi="1", format=1, teknologi=isi))
        self.isi = isi
        self._susun()

    def simpan(self, isi: dict, kunci="", dec=",") -> str:
        t = dari_isian(isi, dec)
        lama = kunci.partition(":")[2] if kunci else ""
        ids = {x["id"] for x in self.isi}
        if lama and lama not in ids:
            raise EditError(T("Teknologi itu tidak ada di paket data."))
        t["id"] = lama or _kode(t["nama"]["id"], ids)
        _tolak(self.tambahan, t)
        self._simpan([t if x["id"] == lama else x for x in self.isi] if lama else [*self.isi, t])
        return f"tambahan:{t['id']}"

    def hapus(self, kunci):
        self.cari(kunci)
        self._simpan([x for x in self.isi if x["id"] != kunci.partition(":")[2]])


def _kode(nama, ids) -> str:
    dasar = "saya-" + (re.sub(r"[^a-z0-9]+", "-", nama.lower()).strip("-")[:40] or "lct")
    n, out = 1, dasar
    while out in ids:
        n += 1
        out = f"{dasar}-{n}"
    return out


def _tolak(p, t):
    """Isian yang tidak bisa dihitung ditolak; yang hanya di luar batas wajar cukup ditandai."""
    bentuk = lct.periksa_bentuk(t)
    if bentuk:
        raise EditError(cap(bentuk[0]) + ".")
    berat = [m for _, m, b in lct.periksa(p, t) if b]
    if berat:
        raise EditError(berat[0])


def dari_isian(isi, dec=",") -> dict:
    teks = lambda k: str(isi.get(k) or "").strip()
    try:
        tahun = int(table.number(teks("tahun_harga"), dec))
    except SeriesError:
        raise EditError(T("Isi tahun harganya, misalnya 2024.")) from None
    pasang = teks("pasang")
    t = dict(id="?", nama=dict(id=teks("nama"), en=teks("nama_en")), kategori=teks("kategori"), industri=[str(x).strip() for x in isi.get("industri") or [] if str(x).strip()], proses=teks("proses"), pasang=pasang, uang=teks("uang").upper(),
             tahun_harga=tahun, wilayah=teks("wilayah"), kepercayaan=teks("kepercayaan") or "rendah", angka=[], ciri=[], catatan=teks("catatan"))
    if pasang in ("pengganti", "tambahan"):
        t["hasil"] = teks("hasil")
    else:
        t["dasar"] = "CO2" if pasang == "penangkap" else teks("dasar")
        if teks("tempat"):                                  # petunjuk teknologi sasaran, ikut dari LCT yang disalin
            t["tempat"] = teks("tempat")
    for i, x in enumerate(isi.get("angka") or [], 1):
        got = {k: str(x.get(k) or "").strip() for k in ("jenis", "peran", "satuan", "sumber", "tautan", "hal")}
        if not str(x.get("nilai") if x.get("nilai") is not None else "").strip():
            if any(got[k] for k in ("sumber", "tautan", "hal")):
                raise EditError(T("Baris angka ke-{0}: nilainya masih kosong.", i))
            continue
        try:
            nilai = {k: table.number(x[k], dec) for k in ("nilai", "rendah", "tinggi") if str(x.get(k) if x.get(k) is not None else "").strip()}
        except SeriesError as e:
            raise EditError(T("Baris angka ke-{0}: {1}", i, e.args[0])) from None
        if not got["sumber"]:
            raise EditError(T("Baris angka ke-{0}: sumbernya masih kosong.", i))
        if got["tautan"] and not re.match(r"https?://\S+$", got["tautan"]):
            raise EditError(T("Baris angka ke-{0}: tautannya harus alamat web lengkap, diawali http atau https.", i))
        if got["jenis"] not in ("hemat", "pakai", "efisiensi"):
            got["peran"] = ""
        elif not got["peran"]:
            raise EditError(T("Baris angka ke-{0}: pilih energi atau bahannya.", i))
        t["angka"].append({k: v for k, v in got.items() if v or k == "satuan"} | nilai)
    if not t["angka"]:
        raise EditError(T("Isi minimal satu angka."))
    return t


# ---- Daftar dan rincian ---------------------------------------------------------

def _angka(p, x) -> dict:
    s = p.sumber(x.get("sumber"))
    link = x.get("tautan") or s.get("tautan", "")
    return dict(jenis=lct.NAMA[x["jenis"]], kode=x["jenis"], peran=p.kata(x.get("peran", "")) if x.get("peran") else "", nilai=x["nilai"], rendah=x.get("rendah"), tinggi=x.get("tinggi"), satuan=Unit(x["satuan"]), per=x.get("per", ""),
                sumber=p.kata(s["judul"]) if s else x.get("sumber", ""), hal=p.kata(x["hal"]) if x.get("hal") else "", tautan=link if re.match("https?://", link) else "", lisensi=p.kata(s["lisensi"]) if s.get("lisensi") else "",
                turunan=p.kata(x["turunan"]) if x.get("turunan") else "", cek=x.get("cek", ""), buka=s.get("dibuka", ""))


def ringkas(t) -> list:
    """Kinerja utama untuk satu baris daftar: [(nilai, satuan, keterangan)]."""
    out = []
    for j in ("tangkap", "kurangi gas", "hemat", "efisiensi", "pakai", "sinar matahari"):
        for x in t["angka"]:
            if x["jenis"] == j and len(out) < 2:
                out.append((x["nilai"], x["satuan"], x.get("peran", "")))
        if out:
            break
    return out


def daftar(b, pustaka: Pustaka) -> dict:
    pakai = {}
    for r in b.lct:
        k = f"{r['paket']}:{r['id']}"
        pakai[k] = pakai.get(k, 0) + 1
    rows = []
    for p, t in pustaka.semua():
        inv, umur = angka(t, "investasi"), angka(t, "umur")
        k = f"{p.milik}:{t['id']}"
        rows.append(dict(kunci=k, nama=p.nama(t), lain=" ".join(v for v in t["nama"].values() if v), kategori=t["kategori"], industri=t["industri"], proses=t["proses"], pasang=t["pasang"], tahun=t["tahun_harga"], wilayah=p.kata(t.get("wilayah", "")),
                         milik=p.milik, lengkap=lct.lengkap(t), tanda=any(j not in ("investasi", "umur", "hemat") or angka(t, j) for j, _, _ in lct.periksa(p, t)), dipakai=pakai.get(k, 0), umur=umur and umur["nilai"],
                         investasi=inv and [inv["nilai"], Unit(inv["satuan"])], kinerja=[[n, Unit(s), p.kata(r) if r else ""] for n, s, r in ringkas(t)]))
    nama = lambda xs, ks: [[k, cap(T(k)) if k in ks else cap(pustaka.paket.kata(k))] for k in xs]
    ada = lambda f, dulu: [x for x in dulu if any(f(r, x) for r in rows)] + sorted({y for r in rows for y in (r["industri"] if f is _industri else [r["proses"]])} - set(dulu)) if f in (_industri, _proses) else dulu
    p = pustaka.paket
    return dict(rows=rows, kategori=nama(lct.KATEGORI, lct.KATEGORI), pasang=nama(lct.PASANG, lct.PASANG), industri=nama(ada(_industri, INDUSTRI), INDUSTRI), proses=nama(ada(_proses, PROSES), PROSES),
                paket=dict(versi=p.versi, tanggal=p.tanggal, jumlah=len(p.teknologi), lengkap=sum(map(lct.lengkap, p.teknologi.values())), angka=sum(len(t["angka"]) for t in p.teknologi.values()), bawaan=p is pustaka.bawaan, versi_bawaan=pustaka.bawaan.versi,
                           tambahan=len(pustaka.isi), folder=str(pustaka.folder or ""), pesan=pustaka.pesan,
                           sumber=[dict(judul=p.kata(s["judul"]), tautan=s["tautan"] if re.match("https?://", s.get("tautan", "")) else "", lisensi=p.kata(s.get("lisensi", "")), wilayah=p.kata(s.get("wilayah", "")), dibuka=s.get("dibuka", ""),
                                        jumlah=sum(x.get("sumber") == k for t in p.teknologi.values() for x in t["angka"])) for k, s in p.data["sumber"].items()]),
                proyek=dipakai(b, pustaka), awal=_industri_awal(b), pilihan=pilihan(pustaka))


def _industri(r, x):
    return x in r["industri"]


def _proses(r, x):
    return x == r["proses"]


def pilihan(pustaka) -> dict:
    """Pilihan untuk formulir tambahan."""
    return {k: [[x, cap(T(x))] for x in v] for k, v in dict(peran=PERAN, dasar=DASAR, hasil=lct.HASIL, yakin=lct.YAKIN).items()} | dict(satuan=SATUAN, jenis=[[k, v] for k, v in lct.NAMA.items()])


SATUAN = {"investasi": ["USD/(t/tahun)", "USD/kW", "USD/(t CO2/jam)"], "tetap": ["%"], "variabel": ["USD/t", "USD/MWh", "USD/t CO2"], "operasi": ["USD/t"], "penurunan": ["%"], "umur": ["tahun"], "ketersediaan": ["%"],
          "hemat": ["GJ/t", "kWh/t", "%"], "pakai": ["GJ/t", "MWh/t", "t/t", "MWh/t CO2"], "efisiensi": ["%"], "hasil samping": ["%"], "tangkap": ["%"], "CO2 proses": ["t CO2/t"], "sinar matahari": ["kWh/kWp per hari"], "tahun tersedia": [""], "TRL": [""], "kurangi gas": ["%"]}


def rinci(b, pustaka, kunci) -> dict:
    p, t = pustaka.cari(kunci)
    fakta = [(T("Kategori"), cap(T(t["kategori"]))), (T("Industri"), J(", ", [p.kata(x) for x in t["industri"]])), (T("Proses asal"), cap(p.kata(t["proses"]))), (T("Cara pasang"), T(KET[t["pasang"]])),
             (T("Mata uang dan tahun harga"), f"{t['uang']} {t['tahun_harga']}"), (T("Wilayah data"), p.kata(t.get("wilayah", ""))), (T("Kepercayaan"), T(t.get("kepercayaan", "rendah")))]
    fakta += [(n, p.kata(t[k])) for k, n in (("suhu", T("Suhu")), ("ukuran", T("Ukuran unit"))) if t.get(k)]
    if t["pasang"] == "retrofit":
        fakta.insert(4, (T("Angka dihitung per"), T("ton {0}", p.kata(t["dasar"]))))
    if t.get("ciri"):
        fakta.append((T("Syarat"), cap(J("; ", [p.kata(x) for x in t["ciri"]]))))
    if not angka(t, "TRL"):
        fakta.append((T("TRL"), T("tidak disebut di sumber")))
    isian = None
    if p.milik == "tambahan":
        isian = {**{k: v for k, v in t.items() if k not in ("id", "nama")}, "nama": t["nama"]["id"], "nama_en": t["nama"].get("en", "")}
    return dict(kunci=kunci, nama=p.nama(t), milik=p.milik, catatan=p.kata(t["catatan"]) if t.get("catatan") else "", fakta=[[a, c] for a, c in fakta if c], angka=[_angka(p, x) for x in t["angka"]], masalah=[m for _, m, _ in lct.periksa(p, t)],
                lengkap=lct.lengkap(t), isian=isian, salinan=_salinan(p, t))


def _salinan(p, t) -> dict:
    """Isian formulir untuk 'Salin sebagai tambahan': angka paket beserta sumbernya."""
    nama = t["nama"] if isinstance(t["nama"], dict) else dict(id=t["nama"])
    xs = []
    for x in t["angka"]:
        s = p.sumber(x.get("sumber"))
        xs.append({k: v for k, v in x.items() if k in ("jenis", "peran", "nilai", "rendah", "tinggi", "satuan", "hal")} | dict(sumber=s.get("judul") or x.get("sumber", ""), tautan=x.get("tautan") or s.get("tautan", "")))
    return {**{k: t.get(k, "") for k in ("kategori", "industri", "proses", "pasang", "dasar", "tempat", "hasil", "uang", "tahun_harga", "wilayah", "kepercayaan", "catatan")}, "nama": nama["id"], "nama_en": nama.get("en", ""), "angka": xs}


KET = {"retrofit": "Retrofit alat yang sudah ada", "penangkap": "Retrofit penangkap CO2", "pengganti": "Alat baru pengganti", "tambahan": "Alat tambahan"}


# ---- Membandingkan (T3-4) ---------------------------------------------------------

def _kurs(b, p, uang) -> float | None:
    """Nilai satu satuan mata uang sumber dalam mata uang utama proyek."""
    rate = {c.code.upper(): c.rate for c in b.currencies}
    if uang in rate:
        return rate[uang]
    k = p.data.get("kurs", {})
    if uang in k and k[uang]["terhadap"] in rate:
        return k[uang]["nilai"] * rate[k[uang]["terhadap"]]
    return next((rate[a] / x["nilai"] for a, x in k.items() if x["terhadap"] == uang and a in rate), None)


def _tahun_harga(b, p, t) -> tuple:
    """(pengali tahun harga, tahun tujuan)."""
    x = p.data.get("indeks", {}).get(t["uang"], {}).get("nilai", {})
    if str(t["tahun_harga"]) not in x:
        return 1.0, t["tahun_harga"]
    tuju = min(max(b.base_year, min(map(int, x))), max(map(int, x)))
    return x[str(tuju)] / x[str(t["tahun_harga"])], tuju


def banding(b, pustaka, kunci) -> dict:
    """Beberapa LCT dalam satu tabel, dengan satuan dan mata uang yang sama. Angka aslinya ada di rincian."""
    utama = b.currencies[0].code
    kolom, isi = [], {}

    def put(nama, i, v, satuan=""):
        isi.setdefault((code(nama), satuan), dict(nama=nama, satuan=Unit(satuan), v={}))["v"][i] = v
    for i, k in enumerate(kunci[:6]):
        p, t = pustaka.cari(k)
        kolom.append(dict(kunci=k, nama=p.nama(t), harga=angka(t, "investasi") is not None))
        for n, v in ((T("Kategori"), cap(T(t["kategori"]))), (T("Proses asal"), cap(p.kata(t["proses"]))), (T("Cara pasang"), T(KET[t["pasang"]]))):
            put(n, i, v)
        kurs, (idx, _) = _kurs(b, p, t["uang"]), _tahun_harga(b, p, t)
        uang = utama if kurs else t["uang"]
        for x in t["angka"]:
            lo, hi = x.get("rendah"), x.get("tinggi")
            nama, k_, satuan = lct.NAMA[x["jenis"]], 1.0, x["satuan"]
            if x["jenis"] == "investasi":
                r, k_ = lct.rupa(x["satuan"], t["uang"])
                satuan = f"{uang}/" + {"massa": "(t/tahun)", "daya": "kW", "laju": "(t/jam)", "energi": "(MWh/tahun)", "volume": "(kL/tahun)"}[r]
                k_ *= (kurs or 1) * idx
            elif x["jenis"] in ("variabel", "operasi"):
                parts, m = units.parse(x["satuan"], {t["uang"]: 1})
                per = {"massa": "t", "volume": "kL"}.get(parts[1].dim, "MWh")
                k_ = float(m / parts[1].factor * units.UNITS[per][1]) * (kurs or 1) * idx
                satuan, nama = f"{uang}/{per}", T("Biaya operasi")
            elif x["jenis"] in ("hemat", "pakai") and x["satuan"].strip() != "%":
                parts, m = units.parse(x["satuan"])
                if parts[0].dim == "energi" and parts[1].dim == "massa":
                    tuju = "kWh" if x.get("peran") == "listrik" else "GJ"
                    k_, satuan = float(m * parts[0].factor / units.UNITS[tuju][1] * units.UNITS["t"][1] / parts[1].factor), f"{tuju}/t"
            if x.get("peran"):
                nama = J(" ", [nama, p.kata(x["peran"])])
            put(cap(nama), i, dict(nilai=x["nilai"] * k_, rendah=lo if lo is None else lo * k_, tinggi=hi if hi is None else hi * k_), satuan)
        put(T("Tahun harga asli"), i, str(t["tahun_harga"]))
        put(T("Wilayah data"), i, p.kata(t.get("wilayah", "")))
        put(T("Kepercayaan"), i, T(t.get("kepercayaan", "rendah")))
        put(T("Sumber"), i, J("; ", list(dict.fromkeys(p.kata(p.sumber(x["sumber"])["judul"]) if p.sumber(x.get("sumber")) else x.get("sumber", "") for x in t["angka"]))))
    urut = {n: i for i, n in enumerate(["Kategori", "Proses asal", "Cara pasang", "Investasi", "Biaya operasi", "Biaya operasi tetap", "Penurunan harga per tahun", "Umur", "CO2 yang ditangkap", "Efisiensi", "Penghematan", "Pemakaian"])}
    akhir = {n: 100 + i for i, n in enumerate(["Tahun harga asli", "Wilayah data", "Kepercayaan", "Sumber"])}
    baris = sorted(isi.values(), key=lambda r: urut.get(next((u for u in sorted(urut, key=len, reverse=True) if code(r["nama"]).startswith(u)), ""), akhir.get(code(r["nama"]), 50)))
    return dict(kolom=kolom, baris=[r | dict(v=[r["v"].get(i) for i in range(len(kolom))]) for r in baris], uang=utama, tahun=b.base_year)


# ---- Dialog penerapan (T3-1, T3-2) -------------------------------------------------

def _sebut(b, k) -> str:
    if k == LEWAT:
        return T("Tidak dipakai")
    if k == BARU:
        return T("Aliran baru…")
    if k.startswith("c:"):
        return T("Campuran {0}", k[2:])
    if k.startswith("s:"):
        x, m = k[2:].split("|", 1)
        return T("Campuran {0} yang sama dengan {1}", m, x)
    return k[2:]


class _Formulir:
    def __init__(self, b, p, t, isi, dec, lang):
        self.b, self.p, self.t, self.isi, self.dec, self.lang, self.out = b, p, t, isi, dec, lang, []

    def pilih(self, id_, label, opsi, awal, ket=""):
        nilai = self.isi.get(id_)
        keys = [k for k, _ in opsi]
        nilai = nilai if nilai in keys else awal if awal in keys else keys[0] if keys else ""
        self.out.append(dict(id=id_, label=label, jenis="pilih", nilai=nilai, opsi=opsi, ket=ket))
        self.isi[id_] = nilai
        return nilai

    def tulis(self, id_, label, awal="", ket="", satuan="", contoh=""):
        nilai = self.isi.get(id_, awal)
        self.out.append(dict(id=id_, label=label, jenis="teks", nilai=nilai, ket=ket, satuan=satuan, contoh=contoh))
        self.isi[id_] = nilai

    def aliran(self, peran, label, opsi, awal, baru=True, ket=""):
        b = self.b
        ks = [*dict.fromkeys(opsi), *([BARU] if baru else [])]
        k = self.pilih(f"pakai.{peran}" if peran != "hasil" else "hasil", label, [[x, _sebut(b, x)] for x in ks], awal, ket)
        if k == BARU:
            nama = say(cap(self.p.kata(peran if peran != "hasil" else self.t["hasil"])), self.lang)
            self.tulis(f"baru.{peran}.nama", T("Nama aliran baru"), _bebas(nama, b))
            if peran != "hasil":
                uang = b.currencies[0].code
                self.tulis(f"baru.{peran}.harga", T("Harganya"), "0" if peran == "panas buang" else "", T("Tulis 0 bila tidak dibeli.") if peran == "panas buang" else "")
                self.tulis(f"baru.{peran}.satuan", T("Satuan harga"), f"{uang}/t" if peran in ("bahan baku", "bijih besi") else f"{uang}/kWh" if peran == "listrik" else f"{uang}/GJ")

    def asumsi(self, id_, nama, awal, satuan="", ket=""):
        nama_ = say(nama, self.lang)
        v = self.b.cells[BASE].get(Addr(ASSUMPTION, nama_, "nilai"))
        kini = _tampil(v.number, self.dec) if v and v.number is not None else None
        ket_ = T("Sudah ada di asumsi kunci. Mengubahnya di sini mengubah semua LCT yang memakainya.") if v else ket
        self.tulis(id_, nama, kini if kini is not None else awal, ket_, satuan)


def _bebas(nama, b) -> str:
    ada = {f.name.casefold() for f in b.flows}
    return next(x for x in (nama, *(f"{nama} {i}" for i in range(2, 999))) if x.casefold() not in ada)


def _industri_awal(b) -> str:
    """Industri yang dibuka lebih dulu, ditebak dari aliran proyek."""
    return next((i for kata, i in AWAL if any(f.kind == "produk" and lct.cocok(kata, f.name) for f in b.flows)), "")


def _tampil(x, dec) -> str:
    s = f"{x:.10g}"
    return s.replace(".", ",") if dec == "," else s


def formulir(b, pustaka, kunci, isi, dec, lang) -> dict:
    p, t = pustaka.cari(kunci)
    f = _Formulir(b, p, t, dict(isi), dec, lang)
    retro = t["pasang"] in ("retrofit", "penangkap")
    kosong = ""
    if retro:
        xs = lct.sasaran(b, p, t)
        if not xs:
            kosong = T("Proyek ini belum punya teknologi yang bisa dipasangi LCT ini.")
            return dict(nama=p.nama(t), isian=[], kosong=kosong)
        asal = f.pilih("sasaran", T("Dipasang di"), [[x, x] for x in xs], xs[0])
        bakar, setrum = lct.masukan(b, asal)
        if t["pasang"] == "retrofit":
            r = lct.rasio(p, t, b.tech(asal).output)
            if r is None or r[1]:
                f.tulis("rasio", T("Ton {0} per ton {1}", p.kata(t["dasar"]), b.tech(asal).output), _tampil(r[0], dec) if r else "", T("Angka LCT ini per ton {0}, sedangkan teknologi Anda per ton {1}.", p.kata(t["dasar"]), b.tech(asal).output))
            for x in t["angka"]:
                if x["jenis"] == "hemat":
                    peran = x.get("peran", "bahan bakar")
                    opsi = lct.pilihan_energi(b, asal, x)
                    f.aliran(peran, T("Mengurangi {0}", p.kata(peran)) if x["nilai"] >= 0 else T("Menambah {0}", p.kata(peran)), [*opsi, LEWAT], opsi[0] if opsi else LEWAT, baru=False)
        else:
            energi = [f"a:{x.name}" for x in b.flows if b.energy(x.name) and x.name != b.tech(asal).output and x.kind != "produk"]
            if angka(t, "pakai", "panas") or angka(t, "pakai", "bahan bakar"):
                f.aliran("panas", T("Sumber panasnya"), [*bakar, *(k for k in energi if not lct._listrik(b, k[2:]))], bakar[0] if bakar else "")
            if angka(t, "pakai", "listrik"):
                xs = [*setrum, *(k for k in energi if lct._listrik(b, k[2:]))]
                f.aliran("listrik", T("Listriknya"), xs, xs[0] if xs else BARU)
    else:
        mau = "massa" if t["hasil"] in ("klinker", "baja") else "" if t["hasil"] in ("hidrogen", "lain") else "energi"
        cocok = [f"a:{n}" for n in lct.hasil_cocok(b, t)]
        lain = [f"a:{x.name}" for x in b.flows if not mau or lct._dimensi(b, x.name) == mau]
        f.aliran("hasil", T("Menghasilkan"), [*cocok, *lain], cocok[0] if cocok else BARU, baru=mau != "massa")
        ada = objects.processes(b)
        f.tulis("proses", T("Proses"), next((x.process for x in b.techs if f.isi["hasil"] == f"a:{x.output}"), "") or say(cap(p.kata(t["proses"])), lang), J("", [T("Yang sudah ada: {0}", ", ".join(ada)), "."]) if ada else "")
        hasil = f.isi["hasil"][2:]
        for x in t["angka"]:
            if x["jenis"] not in ("efisiensi", "pakai"):
                continue
            peran = x.get("peran", "bahan bakar")
            bahan = peran in ("bahan baku", "bijih besi")
            tepat = [f"a:{n}" for n in lct.masukan_cocok(b, peran)]
            semua = [f"a:{y.name}" for y in b.flows if y.name != hasil and (bahan or b.energy(y.name)) and (peran == "listrik") == lct._listrik(b, y.name)]
            tiru = [f"s:{y.name}|{k[2:]}" for y in b.techs if y.output == hasil for k in lct.masukan(b, y.name)[0] if k.startswith("c:")] if peran == "bahan bakar" and x["jenis"] == "pakai" else []
            opsi = [*tiru, *tepat, *semua]
            f.aliran(peran, T("Memakai {0}", p.kata(peran)), opsi, (tiru or tepat or [BARU])[0])
        if angka(t, "hasil samping"):
            f.aliran("hasil samping", T("Panas yang ikut dihasilkan"), [LEWAT, *(f"a:{y.name}" for y in b.flows if y.kind == "antara" and b.energy(y.name) and not lct._listrik(b, y.name) and y.name != hasil)], LEWAT, baru=False)
    inv = angka(t, "investasi")
    if inv is None:
        f.tulis("harga", T("Investasi"), "", T("Sumbernya tidak memberi harga yang bisa dilacak. Isi dari penawaran atau studi Anda, dalam harga tahun ini."))
        f.tulis("satuan_harga", T("Satuan investasi"), say(Unit(lct.satuan_harga(t)), lang))
    rate = {c.code.upper() for c in b.currencies}
    if t["uang"] not in rate:
        k = _kurs(b, p, t["uang"])
        f.tulis("kurs", T("Kurs: 1 {0} berapa {1}", t["uang"], b.currencies[0].code), _tampil(float(f"{k:.6g}"), dec) if k else "", T("Ditambahkan ke halaman Mata uang."))
    if any(x.get("rendah") is not None for x in t["angka"]):
        f.pilih("taraf", T("Angka yang dipakai"), [["tengah", T("Tengah")], ["hati-hati", T("Hati-hati: biaya tinggi, hemat sedikit")], ["optimis", T("Optimis: biaya rendah, hemat banyak")]], "tengah")
    f.asumsi("lokasi", T("Faktor lokasi LCT"), "1", ket=T("Pengali investasi. Harga paket berasal dari {0}; isi lebih dari 1 bila di lokasi Anda lebih mahal.", p.kata(t.get("wilayah", ""))))
    if t["pasang"] == "penangkap" or t["pasang"] in ("pengganti", "tambahan") and not angka(t, "sinar matahari") and not angka(t, "ketersediaan") and (inv is None or lct.rupa(inv["satuan"], t["uang"])[0] == "daya"):
        f.asumsi("jam", T("Jam operasi LCT"), "8000", T("jam/tahun"))
    if t["pasang"] == "penangkap":
        f.asumsi("simpan", T("Biaya angkut dan simpan CO2"), "0", f"{b.currencies[0].code}/t CO2", T("Tidak termasuk di harga penangkapan. Isi bila Anda punya angkanya."))
    f.pilih("skenario", T("Tersedia di"), [["", T("Semua skenario")], *([s.name, T("Hanya {0} dan turunannya", s.name) if any(x.parent == s.name for x in b.scenarios) else T("Hanya {0}", s.name)] for s in b.scenarios)], "")
    f.tulis("nama", T("Nama di proyek"), "", contoh=T("dibuat otomatis"))
    return dict(nama=p.nama(t), isian=f.out, kosong=kosong)


ANGKA = {"rasio": T("Rasio"), "harga": T("Investasi"), "kurs": T("Kurs"), "lokasi": T("Faktor lokasi LCT"), "jam": T("Jam operasi LCT"), "simpan": T("Biaya angkut dan simpan CO2")}


def baca_isian(isi, dec, lang) -> Pilihan:
    o, baru = Pilihan(bahasa=lang), {}

    def angka_(k, nama):
        s = str(isi.get(k) or "").strip()
        if not s:
            return None
        try:
            return table.number(s, dec)
        except SeriesError as e:
            raise EditError(T("{0}: {1}", nama, e.args[0])) from None
    for k in ("sasaran", "nama", "skenario", "proses", "hasil", "satuan_harga"):
        setattr(o, k, str(isi.get(k) or "").strip())
    o.taraf = isi.get("taraf") or "tengah"
    for k, nama in ANGKA.items():
        setattr(o, k, angka_(k, nama))
    if any(getattr(o, k) is not None and getattr(o, k) <= 0 for k in ("lokasi", "jam")) or (o.simpan or 0) < 0:
        raise EditError(T("Faktor lokasi dan jam operasi harus lebih dari nol, dan biaya simpan CO2 tidak boleh negatif."))
    for k, v in isi.items():
        if k.startswith("pakai."):
            o.pakai[k[6:]] = str(v or "")
        elif k.startswith("baru."):
            _, peran, apa = k.split(".", 2)
            baru.setdefault(peran, {})[apa] = angka_(k, T("Harganya")) if apa == "harga" else str(v or "").strip()
    o.baru = baru
    return o


def _nilai(b, addr) -> tuple:
    """(nilai tahun dasar dalam satuan yang biasa ditampilkan, satuannya)."""
    spec = SPEC[addr.kind, addr.var]
    if spec.form != "deret":
        return View(b, BASE).scalar(addr), table.hint(b, addr)
    satuan = table.hint(b, addr)
    x = lct._di(View(b, BASE), addr, b.base_year)
    if x is None:
        return None, satuan
    return x / float(b.factor(addr, lct.Value("tetap", 1.0, unit=satuan))), satuan


def pratinjau(b0, pustaka, kunci, isi, dec, lang) -> dict:
    """Menerapkan ke salinan proyek dan menunjukkan apa yang berubah. Proyek aslinya tidak disentuh."""
    p, t = pustaka.cari(kunci)
    b = store.clone(b0)
    lama = {(x.text, x.addr) for x in b.check_all()}
    h = lct.terapkan(b, p, t["id"], baca_isian(isi, dec, lang))
    baris = []
    for r in h.baris:
        a = r["addr"]
        nilai, satuan = _nilai(b, a)
        s = p.sumber(r["sumber"])
        sebelum = None
        if r["lama"] is not None and h.teknologi:
            sebelum = r["lama"] / float(b.factor(a, lct.Value("tetap", 1.0, unit=satuan)))
        v = b.cells[BASE].get(a)
        baris.append(dict(apa=r["apa"], asli=r["nilai"], satuan_asli=Unit(r["satuan"]), rendah=r["rendah"], tinggi=r["tinggi"], sumber=p.kata(s["judul"]) if s else r["sumber"], hal=p.kata(r["hal"]) if r["hal"] else "", nilai=nilai, satuan=Unit(satuan), sebelum=sebelum,
                          letak=J(" / ", [table.label(a), a.item]) if a.item and a.item != h.teknologi else table.label(a), rumus=Formula(v.text) if v and v.way == "rumus" else ""))
    pakai_ = {n for c in b.cells.values() for v in c.values() if v.way == "rumus" for n in re.findall(r"\[([^\]]+)\]", v.text)}
    asumsi = [dict(nama=x.name, nilai=v.number, satuan=Unit(v.unit), sumber=v.source, baru=(ASSUMPTION, x.name) in h.dibuat) for x in _asumsi(b, h, pakai_) if (v := b.cells[BASE].get(x))]
    uang = [dict(kode=c.code, kurs=c.rate, utama=b.currencies[0].code, sumber=c.source) for c in b.currencies if ("uang", c.code) in h.dibuat]
    masalah = [dict(level=x.level, text=x.text) for x in b.check_all() if (x.text, x.addr) not in lama]
    return dict(teknologi=h.teknologi, baris=baris, asumsi=asumsi, uang=uang, dibuat=[[T(k) if k != "uang" else T("Mata uang"), n] for k, n in h.dibuat if k != ASSUMPTION], pesan=h.pesan, masalah=masalah, tahun=b.base_year)


def _asumsi(b, h, pakai_) -> list:
    """Asumsi kelompok LCT yang dipakai teknologi baru ini."""
    mine = {n for c in b.cells.values() for a, v in c.items() if a.name == h.teknologi and v.way == "rumus" for n in re.findall(r"\[([^\]]+)\]", v.text)} & pakai_
    return [Addr(ASSUMPTION, n, "nilai") for n in sorted(mine | {n for k, n in h.dibuat if k == ASSUMPTION}) if b.placed.get(f"{ASSUMPTION}/{n}") == lct.GRUP or Addr(ASSUMPTION, n, "nilai") in b.cells[BASE]]


def dipakai(b, pustaka) -> list:
    """LCT di proyek ini, dan apakah paket sekarang punya nilai lain (T3-3). Isi proyek tidak pernah diubah."""
    out = []
    for r in b.lct:
        p = pustaka.tambahan if r["paket"] == "tambahan" else pustaka.paket
        kini = p.teknologi.get(r["id"])
        ubah = lct.beda(r["isi"], kini) if kini else []
        nama = r["isi"]["nama"]
        out.append(dict(teknologi=r["teknologi"], kunci=objects.key(TECH, r["teknologi"]), lct=p.nama(r["isi"]) if nama else r["id"], id=f"{r['paket']}:{r['id']}", asal=r.get("asal", ""), versi=r["versi"], milik=r["paket"], waktu=r["waktu"], ada=kini is not None, taraf=T(r.get("taraf", "tengah")),
                        beda=[dict(apa=J(" ", [lct.NAMA[j], p.kata(q)]) if q else lct.NAMA[j], lama=x and [x["nilai"], Unit(x["satuan"])], baru=y and [y["nilai"], Unit(y["satuan"])]) for j, q, x, y in ubah]))
    return out


def ada_baru(b, pustaka) -> int:
    return sum(bool(r["beda"]) for r in dipakai(b, pustaka)) if b.lct else 0


# ---- Excel: tambah banyak sekaligus, dan ekspor untuk diusulkan (T3-7) ------------------

LEMBAR = ("Teknologi", "Angka")
KOL_T = ["Kode", "Nama", "Nama Inggris", "Kategori", "Industri", "Proses", "Cara pasang", "Angka per ton", "Menghasilkan", "Mata uang", "Tahun harga", "Wilayah", "Kepercayaan", "Catatan", "Dipasang di"]
KOL_A = ["Kode", "Jenis", "Energi atau bahan", "Nilai", "Rendah", "Tinggi", "Satuan", "Sumber", "Tautan", "Halaman"]
CONTOH = dict(id="contoh-1", nama=dict(id="CONTOH: isolasi pipa uap", en="EXAMPLE: steam pipe insulation"), kategori="efisiensi energi", industri=["semen"], proses="kiln", pasang="retrofit", dasar="klinker", uang="USD", tahun_harga=2024, wilayah="Indonesia",
              kepercayaan="rendah", catatan="Baris contoh. Hapus atau ganti sebelum diimpor.", angka=[dict(jenis="investasi", nilai=1.5, rendah=1.0, tinggi=2.0, satuan="USD/(t/tahun)", sumber="Contoh: penawaran PT ABC, 12 Maret 2024", hal="hal. 3"),
              dict(jenis="umur", nilai=15, satuan="tahun", sumber="Contoh: penawaran PT ABC, 12 Maret 2024", hal="hal. 3"), dict(jenis="hemat", peran="bahan bakar", nilai=0.05, satuan="GJ/t", sumber="Contoh: audit energi 2024", hal="Tabel 2")])


def tulis_excel(path, techs, lang="id"):
    wb = Workbook()
    wb.remove(wb.active)
    wb.lang = lang
    a, c, d = sheet.sheet(wb, LEMBAR[0]), sheet.sheet(wb, LEMBAR[1]), sheet.sheet(wb, "Pilihan")
    sheet.head(a, KOL_T, (18, 42, 42, 26, 24, 22, 14, 12, 12, 11, 11, 18, 13, 50, 18))
    sheet.head(c, KOL_A, (18, 18, 14, 11, 11, 11, 20, 60, 50, 26))
    k = lambda x: T(x) if x else None
    n = 1
    for i, t in enumerate(techs, 2):
        row = [t["id"], t["nama"]["id"], t["nama"].get("en", ""), k(t["kategori"]), listed(t["industri"]), k(t["proses"]), k(t["pasang"]), k(t.get("dasar")), k(t.get("hasil")), t["uang"], t["tahun_harga"], t.get("wilayah", ""), k(t.get("kepercayaan")), t.get("catatan", ""), t.get("tempat", "")]
        for j, v in enumerate(row, 1):
            sheet.put(a, i, j, v if v != "" else None)
        for x in t["angka"]:
            n += 1
            for j, v in enumerate([t["id"], lct.NAMA[x["jenis"]], k(x.get("peran")), x["nilai"], x.get("rendah"), x.get("tinggi"), Unit(x["satuan"]), x.get("sumber", ""), x.get("tautan", ""), x.get("hal", "")], 1):
                sheet.put(c, n, j, v if v != "" else None)
    lists = [("Kategori", lct.KATEGORI), ("Industri", INDUSTRI), ("Proses", PROSES), ("Cara pasang", lct.PASANG), ("Angka per ton", DASAR), ("Menghasilkan", lct.HASIL), ("Kepercayaan", lct.YAKIN), ("Jenis", list(lct.NAMA.values())), ("Energi atau bahan", PERAN)]
    sheet.head(d, [x for x, _ in lists], [24] * len(lists))
    for j, (name, xs) in enumerate(lists, 1):
        for i, x in enumerate(xs, 2):
            sheet.put(d, i, j, T(x))
        s, col = (c, KOL_A) if name in KOL_A else (a, KOL_T)
        huruf = "ABCDEFGHIJKLMNOP"
        sheet.choose(s, huruf[col.index(name)], "pilih_" + re.sub(r"\W", "_", name.lower()), f"'{d.title}'!${huruf[j - 1]}$2:${huruf[j - 1]}${len(xs) + 1}", 500)
    sheet._save(wb, path)


def baca_excel(p: lct.Paket, path) -> tuple:
    """([teknologi], [pesan baris yang ditolak]). Judul kolom dan pilihan boleh dalam kedua bahasa."""
    try:
        wb = load_workbook(path, data_only=True)
    except Exception:
        raise EditError(T("Berkas ini tidak bisa dibaca sebagai Excel.")) from None

    def rows(nama, kolom):
        ws = next((w for w in wb.worksheets if canon(w.title, [nama]) == nama), None)
        if ws is None:
            raise EditError(T("Lembar '{0}' tidak ada. Mulai dari contoh isian Excel.", T(nama)))
        it = ws.iter_rows(values_only=True)
        judul = [canon(x or "", kolom) for x in next(it, [])]
        if kurang := [x for x in kolom[:4] if x not in judul]:
            raise EditError(T("Lembar '{0}' tidak punya kolom '{1}'.", T(nama), T(kurang[0])))
        for i, r in enumerate(it, 2):
            x = {k: v for k, v in zip(judul, r) if v is not None and str(v).strip()}
            if x:
                yield i, x
    pilih = lambda v, xs: canon(v, xs) if v is not None else ""
    angka_, tolak, out = {}, [], []
    for i, r in rows("Angka", KOL_A):
        angka_.setdefault(str(r.get("Kode", "")).strip(), []).append((i, dict(jenis=_jenis(r.get("Jenis")), peran=pilih(r.get("Energi atau bahan"), PERAN), nilai=r.get("Nilai"), rendah=r.get("Rendah"), tinggi=r.get("Tinggi"),
                                                                              satuan=units_id(r.get("Satuan", "")), sumber=r.get("Sumber"), tautan=r.get("Tautan"), hal=r.get("Halaman"))))
    seen = set()
    for i, r in rows("Teknologi", KOL_T):
        kode = str(r.get("Kode", "")).strip()
        xs = angka_.pop(kode, [])
        isi = dict(nama=r.get("Nama"), nama_en=r.get("Nama Inggris"), kategori=pilih(r.get("Kategori"), lct.KATEGORI), industri=[canon(x, INDUSTRI) for x in re.split("[,;]", str(r.get("Industri", "")))], proses=pilih(r.get("Proses"), PROSES),
                   pasang=pilih(r.get("Cara pasang"), lct.PASANG), dasar=pilih(r.get("Angka per ton"), DASAR), hasil=pilih(r.get("Menghasilkan"), lct.HASIL), uang=r.get("Mata uang"), tahun_harga=r.get("Tahun harga"), wilayah=r.get("Wilayah"),
                   kepercayaan=pilih(r.get("Kepercayaan"), lct.YAKIN), catatan=r.get("Catatan"), tempat=r.get("Dipasang di"), angka=[x for _, x in xs])
        try:
            t = dari_isian(isi)
            t["id"] = kode or _kode(t["nama"]["id"], seen)
            if t["id"] in seen:
                raise EditError(T("kode '{0}' dipakai dua kali", t["id"]))
            _tolak(p, t)
            seen.add(t["id"])
            out.append(t)
        except EditError as e:
            tolak.append(T("Teknologi, baris {0}: {1}", i, e.args[0]))
    tolak += [T("Angka, baris {0}: kode '{1}' tidak ada di lembar Teknologi", xs[0][0], k) for k, xs in angka_.items()]
    return out, tolak


def _jenis(v) -> str:
    """Kode jenis angka dari namanya, dalam salah satu bahasa."""
    got = canon(v or "", lct.NAMA.values())
    return next((k for k, n in lct.NAMA.items() if got in (k, code(n))), str(v or ""))


def units_id(text) -> str:
    from ..bahasa import unit
    return unit(str(text or "").strip(), "id")


__all__ = ["CONTOH", "Pustaka", "banding", "baca_excel", "baca_isian", "daftar", "formulir", "pratinjau", "rinci", "tulis_excel"]
