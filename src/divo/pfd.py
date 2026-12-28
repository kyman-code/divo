"""Gambar pabrik (PFD) dan pemeriksaan neracanya (T2-6 sampai T2-9).

Satu proyek boleh punya beberapa lembar. Satu lembar berisi alat dan garis aliran:

    lembar: {id, nama, industri, basis: "jam" | "tahun", jam, toleransi, alat: [...], garis: [...]}
    alat:   {id, alat: "divo:kiln", nama, x, y, taut: {"dari": "proses" | "teknologi", "nama"} | None, rugi_massa, rugi_energi, lewati: [besaran]}
    garis:  {id, a, b, nama, massa: {...}, energi: {...}}

`rugi_*` adalah kehilangan yang wajar dalam persen. `lewati` berisi neraca yang sengaja tidak diperiksa, misalnya energi di alat yang
menyerap panas reaksi.

Massa dan energi setiap garis diisi sendiri-sendiri dengan salah satu cara:

    {}                                              tidak diisi
    {"cara": "ketik", "nilai", "satuan"}            angka tetap, misalnya 250 t/jam
    {"cara": "hasil", "aliran": acuan, "bagian"}    dari hasil hitungan, sebesar `bagian` persen
    {"cara": "rasio", "aliran": acuan, "nilai"}     `nilai` ton atau GJ untuk setiap satuan aliran acuan

`acuan` = {"dari": "proses" | "teknologi" | "pasar", "nama", "arah": "pakai" | "hasil" | "beli" | "jual" | "CO2 proses" | "CO2 ditangkap", "aliran"}.

Gambar hanya membaca hasil. Tidak ada satu pun angka di sini yang sampai ke solver (T2-9).
"""
from __future__ import annotations

from collections import defaultdict

from . import units
from .bahasa import T, Unit
from .book import Book

# satuan: (basis, pengali ke t atau GJ)
SATUAN = {"massa": {"t/jam": ("jam", 1.0), "kg/jam": ("jam", 0.001), "t/tahun": ("tahun", 1.0), "kt/tahun": ("tahun", 1000.0)},
          "energi": {"GJ/jam": ("jam", 1.0), "MW": ("jam", 3.6), "GJ/tahun": ("tahun", 1.0), "TJ/tahun": ("tahun", 1000.0), "MWh/tahun": ("tahun", 3.6), "GWh/tahun": ("tahun", 3600.0)}}
DASAR = {"massa": "t", "energi": "GJ"}
CARA = ("ketik", "hasil", "rasio")
JAM, TOLERANSI = 8000.0, 2.0
SETAHUN = 8760.0
CO2 = ("CO2 proses", "CO2 ditangkap")

SEIMBANG, SELISIH, SEPIHAK, KURANG, KOSONG = "seimbang", "selisih", "sepihak", "kurang", "kosong"


def lembar_baru(id_, nama, industri="") -> dict:
    return dict(id=id_, nama=nama, industri=industri, basis="jam", jam=JAM, toleransi=TOLERANSI, alat=[], garis=[])


# ---- Angka dari hasil hitungan ----------------------------------------------

class Angka:
    """Aliran tahunan satu skenario di satu tahun, dalam t atau GJ. `m`: hasil yang dibuka, atau None bila belum dihitung."""

    def __init__(self, b: Book, m=None, year=None):
        self.b, self.m, self.year = b, m, year
        self.jumlah = defaultdict(float)
        if m is None:
            return
        for r in m.rows("aliran_teknologi", year):
            for dari in ("teknologi", "proses"):
                self.jumlah[dari, r[dari], r["arah"], r["aliran"]] += r["jumlah"]
        for r in m.rows("emisi", year):
            for dari in ("teknologi", "proses"):
                self.jumlah[dari, r[dari], "CO2 proses", ""] += r["co2_proses"]
                self.jumlah[dari, r[dari], "CO2 ditangkap", ""] += r["ditangkap"]
        for r in m.rows("neraca", year):
            self.jumlah["pasar", "", "jual", r["aliran"]] = r["permintaan"]
        for r in m.purchases(year):
            if r["jenis"] != "rec":
                self.jumlah["pasar", "", "beli", r["aliran"]] += r["jumlah"]

    def ada(self, x) -> bool:
        """Acuannya masih ada di proyek."""
        if x["arah"] in CO2:
            return self._cabang(x)
        return self.b.flow(x.get("aliran", "")) is not None and (x["dari"] == "pasar" or self._cabang(x))

    def _cabang(self, x) -> bool:
        if x["dari"] == "teknologi":
            return any(t.name == x["nama"] for t in self.b.techs)
        return any(t.process == x["nama"] for t in self.b.techs)

    def mentah(self, x) -> float:
        """Jumlah dalam satuan aliran itu sendiri; sisa pembulatan solver dijadikan nol."""
        v = self.jumlah.get((x["dari"], x.get("nama", ""), x["arah"], x.get("aliran", "")), 0.0)
        return 0.0 if x["arah"] not in CO2 and abs(v) <= self.m.trace(x["aliran"]) else v

    def faktor(self, x, besaran) -> float | None:
        """Pengali satuan aliran ke t atau GJ. None bila tidak bisa diubah, misalnya listrik menjadi massa."""
        if x["arah"] in CO2:
            if besaran != "massa":
                return None
            (e,), _ = units.parse(self.b.emission_unit)
            return float(e.factor / units.parse("t CO2")[0][0].factor)
        f = self.b.flow(x["aliran"])
        try:
            return float(units.factor(f.unit, [units.Slot(DASAR[besaran], 1, f.name.casefold(), kalor(self.b, f))]))
        except units.UnitError:
            return None

    def ambil(self, x, besaran) -> tuple:
        """(jumlah setahun, sebab). Salah satunya None."""
        if not self.ada(x):
            return None, T("aliran yang ditautkan sudah tidak ada di proyek")
        k = self.faktor(x, besaran)
        if k is None:
            return None, T("{0} tidak bisa diubah menjadi massa", x["aliran"]) if besaran == "massa" else T("{0} tidak punya nilai kalor", x.get("aliran") or x["arah"])
        if self.m is None:
            return None, T("skenario ini belum dihitung")
        return self.mentah(x) * k, None


def kalor(b: Book, f) -> tuple | None:
    """Nilai kalor aliran: yang diisi di alirannya, atau milik bahan bakarnya."""
    got = b.heat(f.name)
    if got is None and f.fuel:
        h = next((x.heat for x in b.fuels if x.name == f.fuel), None)
        got = units.heat_value(h, "GJ/t") if h else None
    return got


def per(b: Book, x) -> str:
    """Satuan pembagi untuk cara rasio: t, GJ, atau MWh aliran acuannya."""
    if x["arah"] in CO2:
        return "t"
    f = b.flow(x.get("aliran", ""))
    if f is None:
        return ""
    dim = units.dimension(f.unit)
    return "t" if dim == "massa" else "MWh" if dim == "energi" and f.unit.endswith("Wh") else "GJ" if dim == "energi" else f.unit


def _pembagi(a: Angka, x) -> tuple:
    if not a.ada(x):
        return None, T("aliran yang ditautkan sudah tidak ada di proyek")
    if a.m is None:
        return None, T("skenario ini belum dihitung")
    u = per(a.b, x)
    if x["arah"] in CO2:
        return a.ambil(x, "massa")
    f = a.b.flow(x["aliran"])
    return a.mentah(x) * float(units.factor(f.unit, [units.Slot(u, 1, f.name.casefold(), None)])), None


def besar(a: Angka, lembar: dict, isi: dict, besaran: str) -> tuple:
    """(jumlah setahun dalam t atau GJ, sebab bila tidak ada)."""
    cara = (isi or {}).get("cara")
    if cara == "ketik":
        v, (basis, k) = isi.get("nilai"), SATUAN[besaran].get(isi.get("satuan"), ("jam", 1.0))
        return (None, T("angkanya belum diisi")) if v is None else (v * k * (lembar["jam"] if basis == "jam" else 1.0), None)
    if cara == "hasil":
        v, sebab = a.ambil(isi["aliran"], besaran)
        return (None, sebab) if v is None else (v * isi.get("bagian", 100.0) / 100, None)
    if cara == "rasio":
        if isi.get("nilai") is None:
            return None, T("angkanya belum diisi")
        v, sebab = _pembagi(a, isi["aliran"])
        return (None, sebab) if v is None else (v * isi["nilai"], None)
    return None, None


# ---- Neraca -----------------------------------------------------------------

def neraca(masuk, keluar, rugi=0.0, toleransi=TOLERANSI) -> dict:
    """Neraca satu besaran di satu alat. `masuk` dan `keluar`: [(jumlah, sebab)] dari setiap garis.

    Yang masuk, dikurangi kehilangan yang wajar, harus sama dengan yang keluar sampai batas toleransi (persen dari sisi terbesar).
    """
    sebab = [s for _, s in (*masuk, *keluar) if s]
    ada = [[v for v, _ in x if v is not None] for x in (masuk, keluar)]
    m, k = map(sum, ada)
    out = dict(masuk=m if ada[0] else None, keluar=k if ada[1] else None, rugi=m * rugi / 100, selisih=None, persen=None, sebab=sebab[0] if sebab else None)
    if sebab:
        return out | dict(status=KURANG)
    if not ada[0] and not ada[1]:
        return out | dict(status=KOSONG)
    if not ada[0] or not ada[1]:
        return out | dict(status=SEPIHAK)
    d, top = m - out["rugi"] - k, max(abs(m), abs(k))
    persen = 100 * d / top if top else 0.0
    return out | dict(selisih=d, persen=persen, status=SEIMBANG if abs(persen) <= toleransi + 1e-9 else SELISIH)


def hitung(b: Book, lembar: dict, m=None, year=None) -> dict:
    """Angka setiap garis dan neraca setiap alat, dalam basis lembarnya (per jam atau per tahun)."""
    year = m.year(year) if m else None
    a = Angka(b, m, year)
    bagi = lembar["jam"] if lembar["basis"] == "jam" else 1.0
    garis, masuk, keluar = [], defaultdict(list), defaultdict(list)
    for g in lembar["garis"]:
        x = {q: besar(a, lembar, g.get(q), q) for q in SATUAN}
        garis.append(dict(id=g["id"], **{q: None if v is None else v / bagi for q, (v, _) in x.items()}, sebab={q: s for q, (_, s) in x.items() if s}))
        for q, (v, s) in x.items():
            if v is not None or s:
                keluar[g["a"], q].append((v, s))
                masuk[g["b"], q].append((v, s))
    alat = []
    for n in lembar["alat"]:
        batas = b.alat.get(n["alat"], {}).get("jenis") == "batas"
        got = {}
        for q in SATUAN:
            r = neraca(masuk[n["id"], q], keluar[n["id"], q], n.get(f"rugi_{q}") or 0.0, lembar["toleransi"])
            if batas or q in n.get("lewati", ()):
                r |= dict(status=KOSONG, selisih=None, persen=None)
            got[q] = r | {k: None if r[k] is None else r[k] / bagi for k in ("masuk", "keluar", "rugi", "selisih")}
        alat.append(dict(id=n["id"], neraca=got, batas=batas, hasil=hasil(b, a, n.get("taut"))))
    return dict(garis=garis, alat=alat, year=year, satuan={q: Unit(f"{DASAR[q]}/{lembar['basis']}") for q in SATUAN})


def hasil(b: Book, a: Angka, taut) -> dict | None:
    """Hasil hitungan cabang yang ditautkan (T2-7), dalam satuan alirannya sendiri."""
    if not taut:
        return None
    nama, dari = taut["nama"], taut["dari"]
    if not a._cabang(taut):
        return dict(hilang=True)
    out = dict(hilang=False, belum=a.m is None, pakai=[], hasil=[], kapasitas=None)
    if a.m is None:
        return out
    for f in b.flows:
        for arah in ("pakai", "hasil"):
            x = dict(dari=dari, nama=nama, arah=arah, aliran=f.name)
            if (dari, nama, arah, f.name) in a.jumlah:
                out[arah].append(dict(aliran=f.name, jumlah=a.mentah(x), satuan=Unit(f.unit)))
    utama = {t.output for t in b.techs if (t.name if dari == "teknologi" else t.process) == nama}
    out["hasil"].sort(key=lambda r: r["aliran"] not in utama)
    out["co2"] = sum(r["bersih"] for r in a.m.rows("emisi", a.year) if r[dari] == nama)
    out["satuan_co2"] = Unit(b.emission_unit)
    rows = [r for r in a.m.rows("aktivitas", a.year) if r[dari] == nama]
    satuan = {t.capacity_unit or b.flow(t.output).unit for t in b.techs if (t.name if dari == "teknologi" else t.process) == nama and b.flow(t.output)}
    if len(utama) == 1 and len(satuan) == 1:
        out["kapasitas"], out["satuan_kapasitas"] = sum(r["kapasitas"] for r in rows), Unit(satuan.pop())
    return out


def masalah(d: dict) -> list:
    """Alat yang neracanya tidak seimbang: [(id, besaran)]."""
    return [(x["id"], q) for x in d["alat"] for q, r in x["neraca"].items() if r["status"] == SELISIH]


# ---- Mengikuti nama di proyek -------------------------------------------------

def acuan(b: Book):
    """Setiap acuan ke model di semua lembar, untuk diganti namanya di tempat."""
    for s in b.pfd:
        for n in s["alat"]:
            if n.get("taut"):
                yield n["taut"]
        for g in s["garis"]:
            for q in SATUAN:
                if (g.get(q) or {}).get("aliran"):
                    yield g[q]["aliran"]


def ganti_nama(b: Book, jenis: str, lama: str, baru: str) -> None:
    """`jenis`: "teknologi", "proses", atau "aliran"."""
    for x in acuan(b):
        if jenis == "aliran":
            if x.get("aliran") == lama:
                x["aliran"] = baru
        elif x.get("dari") == jenis and x.get("nama") == lama:
            x["nama"] = baru


def bersih(b: Book) -> None:
    """Membuang isi yang rusak dari berkas yang disunting di luar Divo, supaya satu garis yang salah tidak menggagalkan seluruh proyek."""
    def angka(v, bawaan, bawah=-1e6, atas=1e6):
        return v if type(v) in (int, float) and bawah <= v <= atas else bawaan

    def isian(x, q):
        if not isinstance(x, dict) or x.get("cara") not in CARA:
            return {}
        if x["cara"] == "ketik":
            return dict(cara="ketik", nilai=angka(x.get("nilai"), None, 0, 1e12), satuan=x.get("satuan") if x.get("satuan") in SATUAN[q] else next(iter(SATUAN[q])))
        a = x.get("aliran")
        if not isinstance(a, dict) or a.get("dari") not in ("proses", "teknologi", "pasar") or a.get("arah") not in ("pakai", "hasil", "beli", "jual", *CO2):
            return {}
        a = {k: str(a.get(k) or "") for k in ("dari", "nama", "arah", "aliran")}
        return dict(cara="hasil", aliran=a, bagian=angka(x.get("bagian"), 100.0, 0, 1000)) if x["cara"] == "hasil" else dict(cara="rasio", aliran=a, nilai=angka(x.get("nilai"), None, 0, 1e12))

    daftar = lambda x: [y for y in x if isinstance(y, dict) and isinstance(y.get("id"), str)] if isinstance(x, list) else []
    dua = lambda x: {k: str(x.get(k) or "") for k in ("id", "en")} if isinstance(x, dict) else dict(id=str(x or ""), en="")
    b.alat = {str(k): dict(nama=dua(v.get("nama")), jenis="batas" if v.get("jenis") == "batas" else "alat", ikon=str(v.get("ikon") or ""), **{q: [str(x) for x in v[q]] if isinstance(v.get(q), list) else [] for q in ("masuk", "keluar")})
              for k, v in b.alat.items() if isinstance(v, dict)}
    lembar, ada = [], set()
    for s in daftar(b.pfd):
        if s["id"] in ada:
            continue
        ada.add(s["id"])
        alat, garis = {}, {}
        for n in daftar(s.get("alat")):
            if n.get("alat") not in b.alat or n["id"] in alat:
                continue
            t = n.get("taut")
            taut = dict(dari=t["dari"], nama=str(t.get("nama", ""))) if isinstance(t, dict) and t.get("dari") in ("proses", "teknologi") else None
            new = dict(id=n["id"], alat=n["alat"], nama=str(n.get("nama") or n["alat"]), x=angka(n.get("x"), 0), y=angka(n.get("y"), 0), taut=taut)
            new |= {k: angka(n[k], 0.0, 0, 100) for k in ("rugi_massa", "rugi_energi") if k in n}
            if isinstance(n.get("lewati"), list):
                new["lewati"] = [q for q in SATUAN if q in n["lewati"]]
            alat[n["id"]] = new
        for g in daftar(s.get("garis")):
            if g.get("a") in alat and g.get("b") in alat and g["a"] != g["b"] and g["id"] not in alat:
                garis[g["id"]] = dict(id=g["id"], a=g["a"], b=g["b"], nama=str(g.get("nama") or ""), massa=isian(g.get("massa"), "massa"), energi=isian(g.get("energi"), "energi"))
        lembar.append(dict(id=s["id"], nama=str(s.get("nama") or s["id"]), industri=str(s.get("industri") or ""), basis=s.get("basis") if s.get("basis") in ("jam", "tahun") else "jam", jam=angka(s.get("jam"), JAM, 1, SETAHUN + 24),
                           toleransi=angka(s.get("toleransi"), TOLERANSI, 0, 100), alat=list(alat.values()), garis=list(garis.values())))
    b.pfd = lembar
    b.layouts = {str(k): {str(i): list(p) for i, p in v.items() if isinstance(p, (list, tuple)) and len(p) == 2 and all(angka(z, None) is not None for z in p)} for k, v in b.layouts.items() if isinstance(v, dict)}


def rapikan(b: Book) -> None:
    """Membuang salinan alat yang tidak dipakai lagi di lembar mana pun."""
    dipakai = {n["alat"] for s in b.pfd for n in s["alat"]}
    b.alat = {k: v for k, v in b.alat.items() if k in dipakai}


__all__ = ["Angka", "CARA", "CO2", "JAM", "KOSONG", "KURANG", "SATUAN", "SEIMBANG", "SELISIH", "SEPIHAK", "TOLERANSI", "acuan", "bersih", "besar", "ganti_nama", "hasil", "hitung", "lembar_baru", "masalah", "neraca", "per", "rapikan"]
