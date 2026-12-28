"""Daftar alat untuk gambar pabrik: paket data, tambahan pengguna, rincian, dan LCT yang cocok (T2-1 sampai T2-5).

Cara pembaruannya sama dengan paket LCT: paket dan tambahan pengguna disimpan di dua berkas terpisah, dan paket yang dipasang
dari berkas dipakai bila versinya lebih baru daripada bawaan aplikasi.
"""
from __future__ import annotations

import re
from pathlib import Path

from .. import alat, units
from ..alat import UMUM, AlatError
from ..bahasa import Num, T, Unit, cap
from ..series import SeriesError
from . import lct as layar_lct
from . import table
from .objects import EditError, clean_name

INDUSTRI = (UMUM, "semen", "baja")
NAMA_KELOMPOK = dict(zip(alat.KELOMPOK, (T("batas pabrik"), T("penanganan bahan"), T("penggilingan"), T("pembakaran dan tungku"), T("uap dan panas"), T("cairan"), T("udara dan gas buang"), T("pendinginan"), T("listrik dan pembangkit"), T("reaksi dan pemisahan"), T("pembentukan")), strict=True))
NAMA_INDUSTRI = {UMUM: T("Umum"), "semen": T("Semen"), "baja": T("Baja")}


class Gudang:
    """Paket alat yang berlaku dan tambahan pengguna. Tanpa folder (demo web), tambahannya hanya ada di ingatan."""
    _tulis = layar_lct.Pustaka._tulis

    def __init__(self, folder: Path | None = None):
        self.folder, self.pesan, self.tunggu = folder, [], None
        self.bawaan = self.paket = alat.bawaan()
        self.isi = []
        if folder:
            if (x := self._baca("paket.json")) and alat.nomor(x.versi) > alat.nomor(self.bawaan.versi):
                self.paket = x
            if x := self._baca("tambahan.json"):
                self.isi = x.data["alat"]
        self._susun()

    def _baca(self, name):
        p = self.folder / name
        if not p.exists():
            return None
        try:
            return alat.baca(p.read_bytes())
        except (OSError, AlatError) as e:
            self.pesan.append(T("{0} tidak bisa dibaca dan tidak dipakai: {1}", str(p), str(e)))
            return None

    def _susun(self):
        self.tambahan = alat.Paket(dict(alat=self.isi, ikon=self.paket.data["ikon"], sumber={}, inggris={}), "tambahan")

    def _simpan(self, isi):
        self._tulis("tambahan.json", dict(paket="divo-alat", nama="Tambahan", versi="1", format=1, ikon={}, alat=isi))
        self.isi = isi
        self._susun()

    def cari(self, kunci) -> tuple:
        milik, _, id_ = str(kunci).partition(":")
        p = self.tambahan if milik == "tambahan" else self.paket
        if id_ not in p.alat:
            raise EditError(T("Alat itu tidak ada di paket data."))
        return p, p.alat[id_]

    def semua(self):
        return [(p, a) for p in (self.tambahan, self.paket) for a in p.data["alat"]]

    # ---- Paket dan tambahan dari berkas
    def baca_berkas(self, isi: bytes) -> dict:
        """Paket baru, atau tambahan yang diekspor dari Divo lain. Baru dipakai setelah pengguna menyetujui."""
        x = alat.baca(isi)
        if x.data.get("nama") == "Tambahan":
            if not x.alat:
                raise EditError(T("Berkas ini tidak berisi alat."))
            ada = {a["id"] for a in self.isi}
            self.tunggu = ("tambahan", list(x.alat.values()))
            return dict(jenis="tambahan", jumlah=len(x.alat), tambah=[x.nama(a) for k, a in x.alat.items() if k not in ada][:200], ubah=[x.nama(a) for k, a in x.alat.items() if k in ada][:200], hilang=[])
        if alat.nomor(x.versi) <= alat.nomor(self.paket.versi):
            raise EditError(T("Berkas ini versi {0}, sedangkan yang terpasang sudah versi {1}.", x.versi, self.paket.versi))
        a, b = self.paket.alat, x.alat
        self.tunggu = ("paket", x)
        return dict(jenis="paket", versi=x.versi, lama=self.paket.versi, tanggal=str(x.data.get("tanggal", "")), jumlah=len(b), tambah=[x.nama(b[k]) for k in b if k not in a][:200],
                    hilang=[self.paket.nama(a[k]) for k in a if k not in b][:200], ubah=[x.nama(b[k]) for k in b if k in a and b[k] != a[k]][:200])

    def pasang(self):
        jenis, x = self.tunggu or (None, None)
        if jenis is None:
            raise EditError(T("Pilih dulu berkasnya."))
        self.tunggu = None
        if jenis == "paket":
            self._tulis("paket.json", x.data)
            self.paket = x
            self._susun()
        else:
            baru = {a["id"] for a in x}
            self._simpan([*(a for a in self.isi if a["id"] not in baru), *x])

    def lepas(self):
        """Kembali ke paket bawaan aplikasi. Berkas yang dipasang disimpan sebagai cadangan."""
        if self.folder and (p := self.folder / "paket.json").exists():
            p.replace(self.folder / "paket-dilepas.json")
        self.paket = self.bawaan
        self._susun()

    # ---- Tambahan pengguna (T2-4)
    def simpan(self, isi: dict, kunci="", dec=",") -> str:
        a = dari_isian(isi, dec, self.paket.data["ikon"])
        lama = kunci.partition(":")[2] if kunci else ""
        ids = {x["id"] for x in self.isi}
        if lama and lama not in ids:
            raise EditError(T("Alat itu tidak ada di paket data."))
        a["id"] = lama or layar_lct._kode(a["nama"]["id"], ids)
        if salah := alat.periksa(a, self.paket.data["ikon"]):
            raise EditError(cap(salah) + ".")
        self._simpan([a if x["id"] == lama else x for x in self.isi] if lama else [*self.isi, a])
        return f"tambahan:{a['id']}"

    def hapus(self, kunci):
        milik, _, id_ = kunci.partition(":")
        if milik != "tambahan" or id_ not in {x["id"] for x in self.isi}:
            raise EditError(T("Hanya alat tambahan Anda yang bisa dihapus."))
        self._simpan([x for x in self.isi if x["id"] != id_])

    def berkas(self) -> dict:
        if not self.isi:
            raise EditError(T("Belum ada alat tambahan untuk diekspor."))
        return dict(paket="divo-alat", nama="Tambahan", versi="1", format=1, ikon={}, alat=[a | dict(ikon=self.tambahan.ikon(a) if a["ikon"].startswith("<") else a["ikon"]) for a in self.isi])


def dari_isian(isi, dec, ikon) -> dict:
    teks = lambda k: re.sub(r"\s+", " ", str(isi.get(k) or "")).strip()
    daftar = lambda k: [x.strip()[:60] for x in str(isi.get(k) or "").split(",") if x.strip()][:12]
    nama = clean_name(teks("nama"), (), T("Nama"))
    a = dict(id="?", nama=dict(id=nama, en=teks("nama_en")[:100]), industri=[str(x).strip() for x in isi.get("industri") or [] if str(x).strip()] or [UMUM], kelompok=teks("kelompok"),
             fungsi=dict(id=teks("fungsi")[:300]), ikon=str(isi.get("ikon") or "unit"), jenis="alat", masuk=daftar("masuk"), keluar=daftar("keluar"), satuan=teks("satuan")[:30],
             lct=[f"proses:{teks('lct')}"] if teks("lct") else [], energi=[])
    if not a["ikon"].startswith("<") and a["ikon"] not in ikon:
        a["ikon"] = "unit"
    angka = {}
    for k in ("rendah", "tinggi"):
        if teks(k):
            try:
                angka[k] = table.number(teks(k), dec)
            except SeriesError as e:
                raise EditError(T("Pemakaian energi: {0}", e.args[0])) from None
    if angka:
        if not teks("satuan_energi") or not teks("sumber"):
            raise EditError(T("Isi satuan dan sumber angka pemakaian energinya."))
        if len(angka) == 2 and angka["rendah"] > angka["tinggi"]:
            raise EditError(T("Angka terendahnya lebih besar daripada angka tertinggi."))
        a["energi"] = [dict(nama="Pemakaian energi", satuan=teks("satuan_energi")[:30], sumber=teks("sumber")[:300], hal="") | angka]
    return a


def daftar(g: Gudang) -> dict:
    rows = [dict(kunci=f"{p.milik}:{a['id']}", nama=p.nama(a), lain=" ".join([*a["nama"].values(), *a["keluar"], *map(str, map(p.kata, a["keluar"]))]), industri=a["industri"], kelompok=a["kelompok"], jenis=a["jenis"],
                 ikon=p.ikon(a), fungsi=p.fungsi(a), milik=p.milik) for p, a in g.semua()]
    lain = sorted({x for r in rows for x in r["industri"]} - set(INDUSTRI))
    p = g.paket
    return dict(alat=rows, kelompok=[[k, cap(v)] for k, v in NAMA_KELOMPOK.items()], industri=[*([k, v] for k, v in NAMA_INDUSTRI.items()), *([x, cap(x)] for x in lain)], ikon=list(p.data["ikon"].items()), proses=[[x, cap(T(x))] for x in layar_lct.PROSES],
                paket=dict(versi=p.versi, tanggal=p.data.get("tanggal", ""), jumlah=len(p.alat), bawaan=p is g.bawaan, versi_bawaan=g.bawaan.versi, tambahan=len(g.isi), folder=str(g.folder or ""), pesan=g.pesan))


def rinci(g: Gudang, pustaka, kunci) -> dict:
    p, a = g.cari(kunci)
    nama_industri = [NAMA_INDUSTRI.get(x, cap(x)) for x in a["industri"]]
    out = dict(kunci=kunci, nama=p.nama(a), milik=p.milik, industri=nama_industri, kelompok=cap(T(a["kelompok"])), fungsi=p.fungsi(a), ikon=p.ikon(a), masuk=[p.kata(x) for x in a["masuk"]], keluar=[p.kata(x) for x in a["keluar"]], satuan=Unit(a["satuan"]),
               energi=[_energi(p, e) for e in a["energi"]], lct=[dict(kunci=f"{q.milik}:{t['id']}", nama=q.nama(t), kategori=cap(T(t["kategori"])), pasang=t["pasang"]) for q, t in alat.lct_cocok(a, pustaka.semua())])
    if p.milik == "tambahan":
        e = a["energi"][0] if a["energi"] else {}
        out["isian"] = dict(nama=a["nama"]["id"], nama_en=a["nama"].get("en", ""), industri=a["industri"], kelompok=a["kelompok"], fungsi=a["fungsi"].get("id", ""), ikon=a["ikon"], masuk=", ".join(a["masuk"]), keluar=", ".join(a["keluar"]), satuan=a["satuan"],
                            lct=next((x[7:] for x in a["lct"] if x.startswith("proses:")), ""), rendah=e.get("rendah"), tinggi=e.get("tinggi"), satuan_energi=e.get("satuan", ""), sumber=e.get("sumber", ""))
    return out


def _energi(p, e) -> dict:
    """Satu rentang pemakaian energi. Satuan per ton pendek juga ditulis per ton metrik."""
    s = p.data["sumber"].get(e.get("sumber"), {})
    lo, hi = e.get("rendah", e.get("nilai")), e.get("tinggi", e.get("nilai"))
    out = dict(nama=p.kata(e["nama"]) if p.milik == "divo" else T(e["nama"]), rendah=lo, tinggi=hi, satuan=Unit(e["satuan"]), sumber=p.kata(s["judul"]) if s else e.get("sumber", ""), hal=p.kata(e["hal"]) if e.get("hal") else "",
               tautan=s.get("tautan", "") if re.match("https?://", s.get("tautan", "")) else "", metrik=None)
    if "/ston" in e["satuan"]:
        k = 1 / float(units.factor("ston", [units.Slot("t")]))
        out["metrik"] = [Num(f"{x * k:.3g}") for x in (lo, hi)] + [Unit(e["satuan"].replace("/ston", "/t"))]
    return out


__all__ = ["Gudang", "daftar", "rinci"]
