"""Basis data teknologi rendah karbon (LCT): membaca paket, memeriksa setiap angka, dan menerapkannya ke proyek.

Angka di paket tidak pernah diubah. Yang masuk ke proyek adalah rumus bersatuan asli, misalnya
`8 * [Indeks harga USD 2009 ke 2025] * [Faktor lokasi LCT]` dengan satuan USD/(ston/tahun), sehingga nilai sumber, penyesuaian
tahun harga, dan faktor lokasi selalu terlihat dan bisa diganti (T3-2).

Empat cara pasang:
  retrofit    teknologi baru "T + langkah" yang hanya bisa didapat dengan meretrofit T; pemakaian energinya berkurang
  penangkap   seperti retrofit, tetapi menangkap CO2 dan menambah pemakaian energi
  pengganti   teknologi baru yang bersaing dengan yang sudah ada
  tambahan    seperti pengganti, untuk peralatan yang belum ada di pabrik
"""
from __future__ import annotations

import json
import re
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import plants, units
from .bahasa import Lazy, Num, T, Unit, say
from .book import BASE, DEFAULT, Book, Currency, LimitInfo, View
from .model import PURCHASE, REST
from .schema import ASSUMPTION, FLOW, LIMIT, PLANS, PROJECT, TECH, Addr
from .expression import SERIES, compile_formula
from .series import SeriesError, Value, expand

FILE = Path(__file__).parent / "data" / "lct.json"
KATEGORI = ("efisiensi energi", "elektrifikasi", "bahan bakar rendah karbon", "hidrogen", "CCS/CCUS", "pemanfaatan panas buang", "bahan baku alternatif", "energi terbarukan di lokasi", "pembanding",
            "pengurangan gas proses")
PASANG = ("retrofit", "penangkap", "pengganti", "tambahan")
HASIL = ("panas", "listrik", "hidrogen", "klinker", "baja", "lain")
JENIS = ("investasi", "tetap", "variabel", "operasi", "penurunan", "umur", "ketersediaan", "hemat", "pakai", "efisiensi", "hasil samping", "tangkap", "CO2 proses", "sinar matahari", "tahun tersedia", "TRL", "kurangi gas")
NAMA = {"investasi": T("Investasi"), "tetap": T("Biaya operasi tetap"), "variabel": T("Biaya operasi"), "operasi": T("Perubahan biaya operasi"), "penurunan": T("Penurunan harga per tahun"), "umur": T("Umur"), "ketersediaan": T("Faktor ketersediaan"),
        "hemat": T("Penghematan"), "pakai": T("Pemakaian"), "efisiensi": T("Efisiensi"), "hasil samping": T("Panas yang ikut dihasilkan"), "tangkap": T("CO2 yang ditangkap"), "CO2 proses": T("CO2 proses"), "sinar matahari": T("Hasil PLTS per hari"),
        "tahun tersedia": T("Mulai tersedia"), "TRL": T("TRL"), "kurangi gas": T("Pengurangan gas proses")}
YAKIN = ("rendah", "tengah", "tinggi")
KINERJA = ("hemat", "pakai", "efisiensi", "sinar matahari", "kurangi gas")      # salah satunya harus ada
TARAF = ("hati-hati", "tengah", "optimis")
GRUP = "LCT"
JAM = 8000                              # jam operasi setahun bila pengguna tidak mengisinya
KETEL = 93.0                            # efisiensi ketel gas, untuk mengubah kebutuhan panas menjadi bahan bakar


class LctError(ValueError):
    """Paket atau penerapan ditolak; pesannya ditampilkan ke pengguna."""


class Dua(Lazy):
    """Teks dari paket dalam dua bahasa. Tanpa padanan Inggris, teks aslinya yang tampil."""
    def __new__(cls, text, en=""):
        self = super().__new__(cls, text)
        self.en = en
        return self

    def __reduce__(self):
        return Dua, ("".join(tuple(str.__str__(self))), self.en)

    def render(self, lang, dec):
        return self.en if lang == "en" and self.en else str.__str__(self)


# ---- Membaca dan memeriksa paket ---------------------------------------------

@dataclass
class Paket:
    data: dict
    milik: str = "divo"                 # divo | tambahan
    teknologi: dict = field(init=False)

    def __post_init__(self):
        self.teknologi = {t["id"]: t for t in self.data["teknologi"]}

    def __getattr__(self, name):
        if name in ("versi", "tanggal", "paket"):
            return self.data.get(name, "")
        raise AttributeError(name)

    def sumber(self, kunci) -> dict:
        return self.data.get("sumber", {}).get(kunci, {})

    def kata(self, text) -> Dua:
        return Dua(text, _inggris(text, self.data.get("inggris", {})))

    def nama(self, tek) -> Dua:
        n = tek["nama"]
        return Dua(n["id"], n.get("en", "")) if isinstance(n, dict) else Dua(n)


# Letak angka di sumbernya, misalnya "hal. 22; lembar asal 401.c"
_LETAK = [(r"\bhal\. ", "p. "), (r"\bbagian\b", "section"), (r"\bbaris\b", "row"), (r"\blembar asal\b", "source sheet"), (r"\bLampiran\b", "Appendix"),
          (r"\bdari ([\d.e+]+) \((\d+)\) ke\b", r"from \1 (\2) to"), (r"\bditambah\b", "plus")]


def _inggris(text, kamus) -> str:
    if text in kamus:
        return kamus[text]
    out = text
    for a, b in _LETAK:
        out = re.sub(a, b, out)
    return out if out != text else ""


def baca(data, milik="divo") -> Paket:
    """Paket dari isi berkas JSON. Yang bentuknya salah ditolak dengan alasannya."""
    if isinstance(data, (bytes, str)):
        try:
            data = json.loads(data)
        except ValueError:
            raise LctError(T("Berkas ini bukan paket data LCT.")) from None
    if not isinstance(data, dict) or data.get("paket") != "divo-lct" or not isinstance(data.get("teknologi"), list):
        raise LctError(T("Berkas ini bukan paket data LCT."))
    if data.get("format", 1) != 1:
        raise LctError(T("Paket ini memakai format yang lebih baru. Perbarui Divo dulu."))
    if not re.fullmatch(r"\d+(\.\d+){0,3}", str(data.get("versi", ""))):
        raise LctError(T("Paket ini tidak punya nomor versi."))
    bad, ids = [], set()
    for i, t in enumerate(data["teknologi"], 1):
        salah = periksa_bentuk(t)
        if not salah and t["id"] in ids:
            salah = [T("kodenya dipakai dua kali")]
        if salah:
            bad.append(T("Teknologi ke-{0} ({1}): {2}", i, str(t.get("id", "?")) if isinstance(t, dict) else "?", salah[0]))
        else:
            ids.add(t["id"])
    if bad:
        raise LctError(bad[0] if len(bad) == 1 else T("{0} Ada {1} kesalahan lain.", bad[0], len(bad) - 1))
    for x in (data.setdefault("sumber", {}), data.setdefault("inggris", {})):
        if not isinstance(x, dict):
            raise LctError(T("Berkas ini bukan paket data LCT."))
    return Paket(data, milik)


def bawaan() -> Paket:
    return baca(FILE.read_text("utf-8"))


def nomor(versi) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", str(versi)))


def periksa_bentuk(t) -> list:
    """Kekurangan bentuk satu teknologi: bagian yang wajib ada dan jenis isinya."""
    if not isinstance(t, dict):
        return [T("bukan teknologi")]
    nama = t.get("nama")
    nama = nama.get("id") if isinstance(nama, dict) else nama
    if not isinstance(t.get("id"), str) or not t["id"].strip() or not isinstance(nama, str) or not nama.strip():
        return [T("kode atau namanya kosong")]
    if t.get("kategori") not in KATEGORI:
        return [T("kategori '{0}' tidak dikenal", str(t.get("kategori", "")))]
    if t.get("pasang") not in PASANG:
        return [T("cara pasang '{0}' tidak dikenal", str(t.get("pasang", "")))]
    if t["pasang"] in ("pengganti", "tambahan") and t.get("hasil") not in HASIL:
        return [T("hasil '{0}' tidak dikenal", str(t.get("hasil", "")))]
    if t["pasang"] == "retrofit" and not str(t.get("dasar", "")).strip():
        return [T("dasar satuannya kosong, misalnya semen")]
    if not isinstance(t.get("industri"), list) or not t["industri"] or not all(isinstance(x, str) for x in t["industri"]) or not isinstance(t.get("proses"), str):
        return [T("industri atau prosesnya kosong")]
    if not re.fullmatch("[A-Z]{3}", str(t.get("uang", ""))) or not isinstance(t.get("tahun_harga"), int) or not 1980 <= t["tahun_harga"] <= 2100:
        return [T("mata uang atau tahun harganya belum benar")]
    if not isinstance(t.get("angka"), list):
        return [T("angkanya kosong")]
    for x in t["angka"]:
        if not isinstance(x, dict) or x.get("jenis") not in JENIS or type(x.get("nilai")) not in (int, float) or not abs(x["nilai"]) < 1e12 or not isinstance(x.get("satuan"), str):
            return [T("angka '{0}' tidak bisa dibaca", str(x.get("jenis", "?")) if isinstance(x, dict) else "?")]
        if any(type(x.get(k, 0.0)) not in (int, float) for k in ("rendah", "tinggi")):
            return [T("rentang '{0}' tidak bisa dibaca", x["jenis"])]
    return []


# Batas wajar: angka di luar ini hampir pasti salah satuan atau salah ketik. Investasi dalam mata uang asalnya
WAJAR = {"tetap": (0, 30), "penurunan": (-5, 15), "umur": (1, 80), "ketersediaan": (5, 100), "efisiensi": (5, 110), "hasil samping": (1, 100), "tangkap": (30, 100), "CO2 proses": (0, 5), "sinar matahari": (1, 8),
         "tahun tersedia": (1990, 2100), "TRL": (1, 9), "kurangi gas": (1, 100)}
WAJAR_KATEGORI = {("elektrifikasi", "efisiensi"): (50, 800), ("pemanfaatan panas buang", "efisiensi"): (5, 800), ("CCS/CCUS", "tangkap"): (50, 100), ("CCS/CCUS", "umur"): (10, 60), ("energi terbarukan di lokasi", "umur"): (10, 60)}
WAJAR_INVESTASI = {"massa": (0, 5000), "daya": (5, 20000), "laju": (1e4, 3e7), "energi": (0, 5000), "volume": (0, 5000)}


def rupa(satuan, uang) -> tuple:
    """(rupa, pengali ke t, kW, atau MWh) satuan investasi: per ton, per daya, atau per ton per jam."""
    laju = bool(re.search(r"/\s*(jam|hour|h)\b", satuan))
    parts, k = units.parse(re.sub(r"/\s*(jam|hour|h)\b", "", satuan), {uang: 1})
    if len(parts) != 2 or parts[0].dim != "uang" or parts[1].power != -1 or parts[1].dim not in ("massa", "daya", "energi", "volume"):
        raise units.UnitError(T("Satuan investasi '{0}' tidak cocok. Contoh yang cocok: {1}.", Unit(satuan), Unit(f"{uang}/(t/tahun), {uang}/kW")))
    d = parts[1].dim
    dasar = {"massa": units.UNITS["t"][1], "daya": units.UNITS["kW"][1], "energi": units.UNITS["MWh"][1], "volume": units.UNITS["kL"][1]}[d]
    return "laju" if laju and d == "massa" else d, float(k * parts[0].factor * dasar / parts[1].factor)


def _dim(satuan, uang, *mau):
    parts, _ = units.parse(satuan, {uang: 1})
    got = tuple(p.dim for p in parts)
    if got not in mau or [p.power for p in parts] != [1, -1][:len(parts)]:
        raise units.UnitError(T("Satuan '{0}' tidak cocok.", satuan))
    return got


def periksa(p: Paket, t: dict) -> list:
    """T3-8: [(jenis angka, pesan, tidak bisa dihitung)] satuan yang tidak sah, angka di luar batas wajar, dan sumber yang tidak ada."""
    out, uang = [], t["uang"]
    for x in t["angka"]:
        j, n, s = x["jenis"], x["nilai"], x["satuan"]
        try:
            if j == "investasi":
                r, k = rupa(s, uang)
                lo, hi = WAJAR_INVESTASI[r]
                kurs = 1 if uang in ("USD", "EUR", "GBP") else None
                if kurs and not lo <= n * k <= hi:
                    out.append((j, T("Investasi {0} {1} di luar batas wajar.", Num(format(n, "g")), s), False))
            elif j in ("tetap", "penurunan", "ketersediaan", "efisiensi", "hasil samping", "tangkap", "kurangi gas") or j == "hemat" and s.strip() == "%":
                if s.strip() != "%":
                    raise units.UnitError(T("Satuan '{0}' tidak cocok. Isi persen (%).", s))
            elif j == "umur":
                if s.strip().lower() not in units.YEAR:
                    raise units.UnitError(T("Satuan '{0}' tidak cocok. Isi tahun.", s))
            elif j in ("variabel", "operasi"):
                _dim(s, uang, ("uang", "massa"), ("uang", "energi"), ("uang", "volume"))
            elif j in ("hemat", "pakai"):
                _dim(s, uang, ("energi", "massa"), ("massa", "massa"), ("energi", "energi"), ("energi", "volume"))
            elif j == "CO2 proses":
                _dim(s, uang, ("massa", "massa"), ("massa", "energi"))
        except units.UnitError as e:
            out.append((j, e.args[0], True))
            continue
        if n < 0 and j in ("investasi", "tetap", "variabel", "pakai", "hasil samping", "CO2 proses") or n <= 0 and j in ("umur", "efisiensi", "tangkap", "ketersediaan", "sinar matahari", "kurangi gas"):
            out.append((j, T("{0} tidak boleh nol atau negatif.", NAMA[j]), True))
            continue
        batas = WAJAR_KATEGORI.get((t["kategori"], j), WAJAR.get(j))
        if j == "hemat" and s.strip() == "%":
            batas = (-50, 80)
        elif j in ("hemat", "pakai"):
            parts, k = units.parse(s)
            n = n * float(k * parts[0].factor / (units.UNITS["GJ"][1] if parts[0].dim == "energi" else units.UNITS["t"][1]) / parts[1].factor * units.UNITS[{"massa": "t", "volume": "kL"}.get(parts[1].dim, "MWh")][1])
            batas = (-5, 20) if j == "hemat" else (0, 40)
        if batas and not batas[0] <= n <= batas[1]:
            out.append((j, T("{0} {1} {2} di luar batas wajar {3} sampai {4}.", NAMA[j], Num(format(x["nilai"], "g")), s, Num(format(batas[0], "g")), Num(format(batas[1], "g"))), False))
        lo, hi = x.get("rendah"), x.get("tinggi")
        if lo is not None and hi is not None and not min(lo, hi) <= x["nilai"] <= max(lo, hi):
            out.append((j, T("{0}: nilai tengahnya di luar rentang rendah sampai tinggi.", NAMA[j]), False))
        if not p.sumber(x.get("sumber")) and not str(x.get("sumber", "")).strip():
            out.append((j, T("{0} belum punya sumber.", NAMA[j]), False))
    if angka(t, "umur") is None:
        out.append(("umur", T("Umurnya belum diisi."), False))
    if angka(t, "investasi") is None:
        out.append(("investasi", T("Tanpa harga: isi harganya sebelum diterapkan."), False))
    if not any(x["jenis"] in KINERJA for x in t["angka"]):
        out.append(("hemat", T("Kinerjanya belum diisi."), False))
    return out


def lengkap(t: dict) -> bool:
    ada = {x["jenis"] for x in t["angka"]}
    return {"investasi", "umur"} <= ada and bool(ada & set(KINERJA)) and all(str(x.get("sumber", "")).strip() for x in t["angka"])


def angka(t, jenis, peran=None) -> dict | None:
    return next((x for x in t["angka"] if x["jenis"] == jenis and (peran is None or x.get("peran") == peran)), None)


def pakai(x, taraf="tengah", hemat=False) -> float:
    """Nilai menurut taraf: hati-hati = biaya tinggi dan hemat sedikit; optimis kebalikannya."""
    lo, hi = x.get("rendah"), x.get("tinggi")
    if taraf == "tengah" or lo is None or hi is None:
        return x["nilai"]
    return lo if (taraf == "hati-hati") == hemat else hi


# ---- Menebak pasangan di proyek ------------------------------------------------

KATA = {"semen": r"semen|cement", "klinker": r"klinker|clinker", "besi cair": r"besi cair|pig iron|hot metal|\biron\b(?! ore)", "baja": r"baja|steel", "sinter": r"sinter", "kokas": r"\bkokas\b(?<!batu bara kokas)|\bcoke\b",
        "listrik": r"listrik|electric|\bgrid\b|\bpower\b|\bPLN\b", "gas": r"gas alam|natural gas|\blng\b|\bcng\b", "biomassa": r"biomas|kayu|wood|sekam|cangkang|\bhusk", "hidrogen": r"hidrogen|hydrogen|\bh2\b",
        "limbah": r"limbah|sampah|waste(?! heat)|\brdf\b", "panas buang": r"panas buang|waste heat|excess heat", "panas": r"uap|steam|panas(?! buang)|\bheat\b", "bahan baku": r"batu kapur|limestone|bahan baku|raw m", "bijih besi": r"bijih|pelet|pellet|iron ore",
        "pulp": r"pulp", "kertas": r"kertas|karton|paper", "amonia": r"amonia|ammonia", "asam nitrat": r"asam nitrat|nitric",
        "benang": r"benang|\byarn", "kain": r"\bkain\b|tekstil|fabric|textile", "minuman": r"minuman|beverage|\bbir\b|\bbeer\b",
        "busur listrik": r"busur listrik|electric arc|\bEAF\b", "konverter oksigen": r"konverter|basic oxygen|\bBOF\b|oxygen (converter|furnace)",
        "bahan bakar": r"batu bara|coal|gas alam|natural gas|solar|diesel|minyak|\boil\b"}
KATA |= {k: KATA["baja"] for k in ("baja cair", "baja canai")}


def cocok(peran, nama) -> bool:
    return bool(re.search(KATA.get(peran, re.escape(peran)), nama, re.I))


def _dimensi(b, flow) -> str:
    f = b.flow(flow)
    try:
        return units.dimension(f.unit) if f else ""
    except units.UnitError:
        return ""


def _listrik(b, flow) -> bool:
    return cocok("listrik", flow) or b.flow(flow).unit.lower().endswith("wh")


def masukan(b: Book, tech: str) -> tuple:
    """(kunci bahan bakar, kunci listrik) yang dipakai satu teknologi. "c:nama" = campuran, "a:nama" = aliran."""
    v, bakar, setrum = View(b, BASE), [], []
    besar = {}
    for m in dict.fromkeys(v.items(TECH, tech, "kebutuhan campuran") + v.items(TECH, tech, "pilihan campuran")):
        opsi = v.items(TECH, tech, "pilihan campuran", m)
        if opsi and any(b.energy(k) for k in opsi):
            bakar.append(f"c:{m}")
            besar[f"c:{m}"] = _tingkat(v, b, tech, f"c:{m}")
    for var in ("pemakaian", "efisiensi"):
        for k in v.items(TECH, tech, var):
            if b.flow(k) and b.energy(k):
                (setrum if _listrik(b, k) else bakar).append(f"a:{k}")
                besar[f"a:{k}"] = _tingkat(v, b, tech, f"a:{k}")
    urut = lambda xs: sorted(dict.fromkeys(xs), key=lambda k: -besar[k])
    return urut(bakar), urut(setrum)


def pilihan_energi(b: Book, tech: str, x: dict) -> list:
    """Kunci masukan yang bisa diubah oleh satu angka penghematan. Bila angkanya tambahan pemakaian, aliran yang belum dipakai teknologi itu juga boleh."""
    setrum = x.get("peran") == "listrik"
    ada = masukan(b, tech)[1 if setrum else 0]
    if x["nilai"] >= 0:
        return ada
    lain = [f.name for f in b.flows if f.kind in ("energi", "antara") and f.name != b.tech(tech).output and b.energy(f.name) and _listrik(b, f.name) == setrum]
    tepat = [] if setrum else [n for n in lain if cocok("gas", n)]
    return list(dict.fromkeys([*ada, *(f"a:{n}" for n in tepat + lain if not cocok("panas buang", n))]))


def _tingkat(v, b, tech, kunci) -> float:
    """Pemakaian tahun dasar dalam TJ per satuan produk; hanya untuk mengurutkan pilihan."""
    try:
        a, flow = _alamat(b, tech, kunci)
        x = _di(v, a, b.base_year)
        return 0.0 if x is None else x * (b.energy(flow) or 0) if a.var != "efisiensi" else (b.energy(b.tech(tech).output) or 0) / x
    except (units.UnitError, ZeroDivisionError):
        return 0.0


def _alamat(b, tech, kunci) -> tuple:
    """(alamat data pemakaian, aliran yang menentukan satuannya)."""
    apa, _, nama = kunci.partition(":")
    if apa == "c":
        return Addr(TECH, tech, "kebutuhan campuran", nama), b.mix_flow(tech, nama)
    a = Addr(TECH, tech, "pemakaian", nama)
    if not any(a in c for c in b.cells.values()) and any(Addr(TECH, tech, "efisiensi", nama) in c for c in b.cells.values()):
        a = Addr(TECH, tech, "efisiensi", nama)
    return a, nama


def _di(v: View, addr, year):
    s = v.series(addr)
    x = s.get(year) if s else None
    return x if isinstance(x, (int, float)) else None


def rasio(p: Paket, t: dict, hasil: str) -> tuple | None:
    """(satuan dasar LCT per satuan produk teknologi sasaran, keterangan), misalnya 1,087 t semen per t klinker."""
    if cocok(t["dasar"], hasil) or t["dasar"].casefold() == hasil.casefold():
        return 1.0, None
    for r in p.data.get("rasio", []):
        if r["dari"] == t["dasar"] and cocok(r["ke"], hasil):
            return r["nilai"], r
    return None


def per_produk(t) -> str:
    """Rupa satuan produk yang dipakai angka hemat LCT ini: "volume" bila per kL atau m3, selain itu "massa"."""
    for x in t["angka"]:
        if x["jenis"] == "hemat" and x["satuan"].strip() != "%":
            try:
                return units.parse(x["satuan"])[0][-1].dim
            except units.UnitError:
                break
    return "massa"


def sasaran(b: Book, p: Paket, t: dict) -> list:
    """Teknologi di proyek yang bisa dipasangi LCT ini, yang paling cocok lebih dulu."""
    tempat = t.get("tempat") or t.get("dasar", "")
    lewat_nama = not any(cocok(tempat, x.output) for x in b.techs)      # nama teknologi baru dilihat bila tidak ada produk yang cocok
    out = []
    for x in b.techs:
        dim = _dimensi(b, x.output)
        mau = per_produk(t)
        if t["pasang"] == "retrofit" and (dim != mau or x.capacity_unit and units.dimension(x.capacity_unit) != mau):
            continue
        ada = any(a[:3] == (TECH, x.name, "kapasitas awal") for a in b.cells[BASE])
        co2 = 0.0
        if t["pasang"] == "penangkap":
            g = co2_kotor(b, x.name)
            if g is None or g[0] <= 0 or _di(View(b, BASE), (TECH, x.name, "tingkat penangkapan"), b.base_year):
                continue
            co2 = g[0]
        nilai = (4 if tempat and (cocok(tempat, x.output) or lewat_nama and cocok(tempat, x.name)) else 0) + (1 if t.get("dasar") and cocok(t["dasar"], x.output) else 0) + (2 if ada else 0) + (1 if co2 > 0.1 else 0) - (3 if any(r["teknologi"] == x.name for r in b.lct) else 0)
        nilai += 3 if t["pasang"] == "penangkap" and any(cocok(i, x.output) or i == "semen" and cocok("klinker", x.output) for i in t["industri"]) else 0
        gas = [a.get("peran", "N2O") for a in t["angka"] if a["jenis"] == "kurangi gas"]
        if t["pasang"] == "retrofit" and gas:
            if not set(gas) & set(View(b, BASE).items(TECH, x.name, "gas proses")):
                continue
        elif t["pasang"] == "retrofit":
            bakar, setrum = masukan(b, x.name)
            bisa = [bool(setrum if a.get("peran") == "listrik" else bakar) for a in t["angka"] if a["jenis"] == "hemat"]
            if not any(ok for ok, a in zip(bisa, (a for a in t["angka"] if a["jenis"] == "hemat")) if a["nilai"] > 0):
                continue
            nilai -= 0 if all(bisa) else 3                 # sebagian penghematannya akan hilang di sini
        out.append((-nilai, x.name))
    return [n for _, n in sorted(out, key=lambda q: q[0])]


# ---- Mengubah isian -------------------------------------------------------------

def _tulis(x) -> str:
    """Angka di dalam rumus: titik desimal, tanpa pangkat."""
    s = f"{x:.12g}"
    if "e" in s:
        s = f"{x:.15f}".rstrip("0").rstrip(".")
    return s


def _bersih(x) -> float:
    return float(f"{x:.12g}")


def _hitung(v: View, teks, years) -> dict:
    return expand(Value("rumus", text=teks), years, 1, v._assume, None, v.book.first_year)


def _tiap(b, addr, f, teks, sumber):
    """Mengubah satu data di semua skenario yang mengisinya. `f(angka, tahun, view, pengali satuan)`; `teks` untuk rumus."""
    n = 0
    for s, cells in b.cells.items():
        v = cells.get(addr)
        if v is None or v.way in ("kosong", "sisanya", "pilihan"):
            continue
        view = plants.view(b, s)
        k = float(b.factor(addr, v))
        if v.way == "tetap":
            v.number = _bersih(f(v.number, b.base_year, view, k))
        elif v.way in ("interpolasi", "per tahun"):
            v.points = {y: _bersih(f(x, y, view, k)) for y, x in v.points.items()}
        elif v.way == "pertumbuhan":                     # laju tidak bisa dikurangi angka tetap, jadi ditulis per tahun
            got = view.series(addr) or {}
            pts = {y: _bersih(f(x / k, y, view, k)) for y, x in got.items() if x is not None and y >= b.first_year}
            cells[addr] = v = Value("interpolasi", points=pts, unit=v.unit, source=v.source, note=v.note)
        else:
            v.text = teks(v.text.lstrip("= "), k)
        v.source = f"{v.source}; {sumber}" if v.source and sumber not in v.source else v.source or sumber
        n += 1
    return n


def kurangi(b, addr, hemat, satuan, sumber):
    """Mengurangi (atau menambah, bila negatif) pemakaian. `satuan` "%" berarti sebagian dari pemakaiannya."""
    if satuan == "%":
        p = 1 - hemat / 100
        f = (lambda x, *_: x / p) if addr.var == "efisiensi" else (lambda x, *_: x * p)
        _tiap(b, addr, f, lambda old, k: f"({old}) {'/' if addr.var == 'efisiensi' else '*'} {_tulis(p)}", sumber)
        return
    if addr.var == "efisiensi":                          # pakai = c / efisiensi, dengan c dari satuan kedua aliran
        c = b.energy(b.tech(addr.name).output) / b.energy(addr.item)
        d = hemat * float(b.factor(Addr(TECH, addr.name, "pemakaian", addr.item), Value(unit=satuan)))
        _tiap(b, addr, lambda x, y, v, k: x / (1 - d * x * k / c), lambda old, k: f"({old}) / (1 - {_tulis(d * k / c)} * ({old}))", sumber)
        return
    d = hemat * float(b.factor(addr, Value(unit=satuan)))
    _tiap(b, addr, lambda x, y, v, k: x - d / k, lambda old, k: f"max(0, ({old}) - {_tulis(d / k)})", sumber)


def tambah_biaya(b, addr, rumus, satuan, sumber, catatan=""):
    """Menambahkan biaya berumus ke data yang mungkin sudah berisi. Hasilnya tidak pernah di bawah nol."""
    baru = float(b.factor(addr, Value(unit=satuan)))
    isi = [(s, c[addr]) for s, c in b.cells.items() if addr in c and c[addr].way != "kosong"]
    if not isi:
        b.set(addr, rumus, satuan, sumber, catatan)
        return
    for s, v in isi:
        view, k = plants.view(b, s), float(b.factor(addr, v))
        tambah = rumus if abs(baru / k - 1) < 1e-12 else f"{_tulis(baru / k)} * {rumus}"
        tree = compile_formula(v.text) if v.way == "rumus" else None
        alone = tree is not None and tree.kind == "fungsi" and tree.value in SERIES       # titik awalnya hilang bila disisipkan ke rumus lain, jadi ditulis per tahun
        if v.way in ("tetap", "rumus") and not alone:                  # angka lama tetap terbaca di dalam rumusnya
            lama = _tulis(v.number) if v.way == "tetap" else v.text.lstrip("= ")
            if tree is not None and tree.kind == "hitung" and tree.value not in ("+", "-", "*", "/", "^", "%"):
                lama = f"({lama})"
            teks = f"{lama} + {tambah}"
            v.way, v.number, v.text = "rumus", None, f"max(0, {teks})" if "-" in rumus else teks
        else:
            pts = {y: x / k for y, x in (view.series(addr) or {}).items() if x is not None and y >= b.first_year} if v.way == "pertumbuhan" or alone else dict(v.points)
            n = _hitung(view, rumus, sorted(pts))
            v.way, v.number, v.text, v.points = "interpolasi", None, "", {y: _bersih(max(0.0, x + n[y] * baru / k)) for y, x in pts.items()}
        v.source, v.note = f"{v.source}; {sumber}" if v.source else sumber, catatan or v.note


# ---- Menerapkan -----------------------------------------------------------------

@dataclass
class Hasil:
    teknologi: str
    dibuat: list = field(default_factory=list)           # [(jenis objek, nama)]
    baris: list = field(default_factory=list)            # [dict(apa, asal, sumber, hal, addr, lama)]
    pesan: list = field(default_factory=list)


@dataclass
class Pilihan:
    """Jawaban pengguna di dialog penerapan. Yang kosong ditebak."""
    sasaran: str = ""
    nama: str = ""
    skenario: str = ""                  # kosong = semua skenario
    taraf: str = "tengah"
    rasio: float | None = None
    pakai: dict = field(default_factory=dict)            # {peran: "c:campuran" | "a:aliran" | "-"}
    hasil: str = ""                     # aliran yang dihasilkan
    proses: str = ""
    baru: dict = field(default_factory=dict)             # {peran: {nama, harga, satuan}} aliran yang dibuat sekalian
    harga: float | None = None          # untuk yang tanpa harga
    satuan_harga: str = ""
    kurs: float | None = None           # nilai satu satuan mata uang sumber dalam mata uang utama
    lokasi: float | None = None
    jam: float | None = None
    simpan: float | None = None         # biaya angkut dan simpan CO2, dalam mata uang utama per t CO2
    bahasa: str = "id"


class Penerap:
    def __init__(self, b: Book, p: Paket, t: dict, o: Pilihan):
        self.b, self.p, self.t, self.o = b, p, t, o
        self.h = Hasil("")
        self.uang = t["uang"]

    def kata(self, x):
        return say(x, self.o.bahasa, ".")

    def asal(self, x) -> str:
        """Keterangan sumber yang ikut tertulis di proyek (T3-3)."""
        s = self.p.sumber(x.get("sumber"))
        judul = self.kata(self.p.kata(s["judul"])) if s else str(x.get("sumber", ""))
        letak = self.kata(self.p.kata(x["hal"])) if x.get("hal") else ""
        cap = f"{GRUP} {self.p.versi}" if self.p.versi else self.kata(T("LCT tambahan sendiri"))
        return f"{judul}, {letak}; {cap}" if letak else f"{judul}; {cap}"

    # ---- Asumsi dan mata uang

    def asumsi(self, nama, nilai, satuan, sumber, note="", ganti=False) -> str:
        """Asumsi kunci di kelompok LCT. Yang sudah ada tidak ditimpa, karena mungkin sudah diubah pengguna."""
        b, nama = self.b, self.kata(nama)
        a = Addr(ASSUMPTION, nama, "nilai")
        if a not in b.cells[BASE] or ganti:
            b.set(a, float(nilai), self.kata(satuan), self.kata(sumber), self.kata(note))
            groups = b.folders.setdefault(ASSUMPTION, [])
            if GRUP not in groups:
                groups.append(GRUP)
            b.placed[f"{ASSUMPTION}/{nama}"] = GRUP
            self.h.dibuat.append((ASSUMPTION, nama))
        return f"[{nama}]"

    def siapkan_uang(self):
        b, kode = self.b, self.uang
        rate = {c.code.upper(): c.rate for c in b.currencies}
        if kode in rate:
            return
        kurs = self.p.data.get("kurs", {})
        if self.o.kurs:
            nilai, src = self.o.kurs, T("Diisi saat menerapkan LCT")
        elif kode in kurs and kurs[kode]["terhadap"] in rate:
            x = kurs[kode]
            nilai, src = x["nilai"] * rate[x["terhadap"]], x["judul"]
        elif (x := next((x for k, x in kurs.items() if x["terhadap"] == kode and k in rate), None)):
            k = next(k for k, y in kurs.items() if y is x)
            nilai, src = rate[k] / x["nilai"], x["judul"]
        else:
            raise LctError(T("Isi dulu kurs {0} terhadap {1}.", kode, b.currencies[0].code))
        if not nilai > 0:
            raise LctError(T("Kursnya harus lebih dari nol."))
        b.currencies.append(Currency(kode, float(f"{nilai:.12g}"), self.kata(self.p.kata(src) if isinstance(src, str) and not isinstance(src, Lazy) else src)))
        self.h.dibuat.append(("uang", kode))

    def indeks(self) -> str:
        """Penyesuaian tahun harga sebagai bagian rumus; kosong bila tahunnya sudah sama."""
        x, asal = self.p.data.get("indeks", {}).get(self.uang), self.t["tahun_harga"]
        if not x or str(asal) not in x["nilai"]:
            if asal != self.b.base_year:
                self.h.pesan.append(T("Harga {0} tahun {1} dipakai apa adanya, karena paket ini tidak punya indeks harganya.", self.uang, asal))
            return ""
        tuju = min(max(self.b.base_year, min(map(int, x["nilai"]))), max(map(int, x["nilai"])))
        if tuju == asal:
            return ""
        n = x["nilai"][str(tuju)] / x["nilai"][str(asal)]
        nama = self.asumsi(T("Indeks harga {0} {1} ke {2}", self.uang, str(asal), str(tuju)), _bersih(round(n, 6)), "", self.p.kata(x["judul"]),
                           T("{0} ({1}) dibagi {2} ({3})", Num(format(x["nilai"][str(tuju)], "g")), str(tuju), Num(format(x["nilai"][str(asal)], "g")), str(asal)))
        return f" * {nama}"

    def lokasi(self) -> str:
        n = self.o.lokasi or 1.0
        nama = T("Faktor lokasi LCT")
        ada = Addr(ASSUMPTION, self.kata(nama), "nilai") in self.b.cells[BASE]
        return " * " + self.asumsi(nama, n, "", T("Anggapan: harga di lokasi proyek sama dengan di sumbernya") if n == 1 else T("Diisi saat menerapkan LCT"),
                                   T("Pengali investasi LCT. Isi misalnya 0.9 bila memasang di lokasi proyek 10% lebih murah daripada di negara sumbernya."), ganti=ada and self.o.lokasi is not None)

    def jam(self) -> str:
        n = self.o.jam or JAM
        nama = T("Jam operasi LCT")
        ada = Addr(ASSUMPTION, self.kata(nama), "nilai") in self.b.cells[BASE]
        return self.asumsi(nama, n, T("jam/tahun"), T("Anggapan") if not self.o.jam else T("Diisi saat menerapkan LCT"), T("Untuk mengubah harga per kapasitas per jam, dan untuk faktor ketersediaan alat baru."), ganti=ada and self.o.jam is not None)

    # ---- Isian

    def taruh(self, addr, value, unit, x, apa, sumber="", note="", scenario=BASE, asal=None):
        """Mengisi satu data dan mencatatnya di pratinjau."""
        self.b.set(addr, value, unit, sumber or self.asal(x), self.kata(note), scenario)
        if x is not None:
            self.catat(apa, x, addr, asal=asal)

    def catat(self, apa, x, addr, lama=None, asal=None):
        n = pakai(x, self.o.taraf, x["jenis"] in ("hemat", "kurangi gas"))
        self.h.baris.append(dict(apa=apa, nilai=n if asal is None else asal, satuan=x["satuan"], rendah=x.get("rendah"), tinggi=x.get("tinggi"), sumber=x.get("sumber", ""), hal=x.get("hal", ""), turunan=x.get("turunan", ""),
                                 addr=addr and Addr(*addr), lama=lama))

    def invest(self) -> dict:
        x = angka(self.t, "investasi")
        if self.o.harga is not None:
            if not self.o.harga > 0:
                raise LctError(T("Harganya harus lebih dari nol."))
            x = dict(jenis="investasi", nilai=float(self.o.harga), satuan=self.o.satuan_harga or (x or {}).get("satuan") or self.satuan_wajar(), sumber=self.kata(T("Diisi saat menerapkan LCT")), hal="", **({"per": x["per"]} if x and x.get("per") else {}))
        if x is None:
            raise LctError(T("Teknologi ini tanpa harga. Isi investasinya dulu."))
        rupa(x["satuan"], self.uang)
        return x

    def satuan_wajar(self) -> str:
        return satuan_harga(self.t)

    def turun(self) -> str:
        """Penurunan harga sebagai bagian rumus, untuk biaya retrofit yang tidak punya isian laju sendiri."""
        x = angka(self.t, "penurunan")
        return f" * {_tulis(1 - x['nilai'] / 100)} ^ max(0, tahun - {self.t['tahun_harga']})" if x and x["nilai"] else ""

    def cadangan(self, addr, unit="%"):
        """Tingkat diskonto teknologi baru: sama dengan teknologi lain di proyek supaya tidak diam-diam memakai nilai bawaan."""
        b = self.b
        for t in b.techs:
            v, o = b.find(BASE, (TECH, t.name, "tingkat diskonto"))
            if t.name != addr.name and v and o != DEFAULT and v.way == "tetap":
                b.set(addr, v.number, v.unit, self.kata(T("Sama dengan {0}", t.name)))
                return
        b.set(addr, 10, "%", self.kata(T("Anggapan")))

    def nama_bebas(self, nama) -> str:
        from .app.objects import EditError, clean_name
        names = [x.name for x in self.b.techs]
        try:
            if self.o.nama.strip():
                return clean_name(self.o.nama, names)
        except EditError as e:
            raise LctError(e.args[0]) from None
        nama = re.sub(r"\s+", " ", re.sub(r"[;\[\]]", ",", nama))[:94].strip()
        n, out = 1, nama
        while out.casefold() in {x.casefold() for x in names}:
            n += 1
            out = f"{nama} {n}"
        return out

    # ---- Retrofit

    def salin(self, asal: str) -> str:
        """Teknologi baru yang sama dengan `asal`, tanpa stok dan rencana, dan hanya bisa didapat lewat retrofit."""
        b = self.b
        if not asal:
            raise LctError(T("Proyek ini belum punya teknologi yang cocok untuk LCT ini."))
        if b.tech(asal) is None:
            raise LctError(T("Teknologi '{0}' belum ada.", asal))
        nama = self.nama_bebas(f"{asal} + {self.kata(self.p.nama(self.t))}")
        i = next(i for i, x in enumerate(b.techs) if x.name == asal)
        x = deepcopy(b.techs[i])
        x.name, x.note = nama, self.kata(T("Dibuat dari LCT '{0}'", self.p.nama(self.t)))
        b.techs.insert(i + 1, x)
        buang = {*PLANS, "kapasitas awal", "biaya retrofit", "subsidi retrofit", "umur cicilan retrofit", "boleh dibangun", "tahun tersedia", "TRL", "porsi valuta asing"}
        for cells in b.cells.values():
            for a, v in list(cells.items()):
                if a.kind == TECH and a.name == asal and a.var not in buang:
                    cells[Addr(TECH, nama, a.var, nama if a.var == "hasil" and a.item == asal else a.item, a.sub)] = deepcopy(v)
        # Teknologi lain yang bisa didapat dari `asal` juga bisa didapat dari yang sudah dipasangi, kecuali jalurnya dibatasi
        dibatasi = {tuple(x.techs) for x in b.limits if x.type == "retrofit" and len(x.techs) == 2}
        langkah = {r["teknologi"] for r in b.lct}
        for cells in b.cells.values():
            for a, v in list(cells.items()):
                if a.kind == TECH and a.var in ("biaya retrofit", "subsidi retrofit", "umur cicilan retrofit") and a.item == asal and a.name not in langkah | {nama} and (asal, a.name) not in dibatasi:
                    cells[a._replace(item=nama)] = deepcopy(v)
        for x in list(b.limits):
            if x.type in ("pangsa teknologi", "stok") and asal in x.techs:
                x.techs.append(nama)
            elif x.type == "pangsa campuran" and x.techs == [asal]:
                self.batas(x, asal, nama)
        b.set((TECH, nama, "boleh dibangun"), "tidak", note=self.kata(T("Hanya lewat retrofit dari {0}", asal)))
        self.h.dibuat.insert(0, (TECH, nama))
        self.h.teknologi = nama
        self.pemasok(b.tech(asal).output, nama)
        return nama

    def batas(self, x, asal, nama):
        """Batas campuran yang sama untuk teknologi baru."""
        b, taken = self.b, {y.name for y in self.b.limits}
        new = x.name.replace(asal, nama) if asal in x.name else f"{x.name}: {nama}"
        new, n = new[:96], 1
        while new in taken:
            n += 1
            new = f"{new[:92]} {n}"
        b.limits.append(LimitInfo(new, x.type, [nama], x.flow, x.mix, note=x.note))
        for cells in b.cells.values():
            for a, v in list(cells.items()):
                if a.kind == LIMIT and a.name == x.name:
                    cells[a._replace(name=new)] = deepcopy(v)
        self.h.dibuat.append((LIMIT, new))

    def pemasok(self, flow, baru):
        """Aliran yang tadinya punya satu pemasok: pangsanya ditulis supaya skenario accounting tetap terhitung sama."""
        b = self.b
        lama = [t.name for t in b.techs if t.output == flow and t.name != baru]
        if any(Addr(FLOW, flow, "harga") in c for c in b.cells.values()):
            lama.append(PURCHASE)
        lama += [s.name for s in b.suppliers if s.flow == flow and s.kind != "rec"]
        if len(lama) == 1 and not any(a[:3] == (FLOW, flow, "pangsa") for c in b.cells.values() for a in c):
            b.set((FLOW, flow, "pangsa", lama[0]), REST)

    def biaya_retrofit(self, nama, asal, rumus, satuan, x):
        a = Addr(TECH, nama, "biaya retrofit", asal)
        self.b.factor(a, Value(unit=satuan))
        self.taruh(a, rumus, satuan, x, T("Investasi"))
        umur = angka(self.t, "umur")
        if umur:
            self.taruh((TECH, nama, "umur cicilan retrofit", asal), max(1, int(umur["nilai"])), "tahun", umur, T("Umur"))
        else:
            self.h.pesan.append(T("Umurnya tidak ada di sumber, jadi cicilannya mengikuti umur {0}.", asal))
        hidup = View(self.b, BASE).scalar((TECH, asal, "umur"))
        if umur and hidup and umur["nilai"] < hidup:
            self.h.pesan.append(T("Umur alat ini {0} tahun, lebih pendek dari {1} ({2} tahun). Penggantiannya sesudah itu belum dihitung biayanya.", int(umur["nilai"]), asal, hidup))
        self.terbatas(nama, asal)

    def terbatas(self, nama, asal=None):
        """Tersedia hanya di satu skenario, atau mulai tahun tertentu."""
        b, s = self.b, self.o.skenario
        if s and b.scenario(s) is None:
            raise LctError(T("Skenario '{0}' tidak ada.", s))
        mulai = angka(self.t, "tahun tersedia")
        mulai = int(mulai["nilai"]) if mulai and mulai["nilai"] > b.start_year else None
        if asal is None:
            a = Addr(TECH, nama, "tahun tersedia")
            if s:
                b.set(a, b.end_year + 1, note=self.kata(T("Hanya tersedia di skenario {0}", s)))
                b.set(a, mulai or b.start_year, scenario=s, note=self.kata(T("Tersedia di skenario ini")))
            elif mulai:
                b.set(a, mulai, source=self.asal(angka(self.t, "tahun tersedia")))
            return
        if not s and not mulai:
            return
        batas = T("Retrofit {0}", nama)
        batas, taken, n = self.kata(batas)[:96], {x.name for x in b.limits}, 1
        while batas in taken:
            n += 1
            batas = f"{batas[:92]} {n}"
        b.limits.append(LimitInfo(batas, "retrofit", [asal, nama], note=self.kata(T("Dibuat saat menerapkan LCT"))))
        self.h.dibuat.append((LIMIT, batas))
        unit = b._capacity_slot(nama).unit
        buka = f"min(1, max(0, tahun - {mulai - 1})) * 1000000" if mulai else None
        a = Addr(LIMIT, batas, "maksimum")
        if s:
            b.set(a, 0, unit, note=self.kata(T("Hanya tersedia di skenario {0}", s)))
            b.set(a, buka, unit if buka else "", scenario=s, note=self.kata(T("Tersedia di skenario ini")))
        else:
            b.set(a, buka, unit, note=self.kata(T("Tersedia mulai {0}", mulai)))

    def retrofit(self):
        b, t, o = self.b, self.t, self.o
        asal = o.sasaran or next(iter(sasaran(b, self.p, t)), "")
        nama = self.salin(asal)
        hasil = b.tech(asal).output
        r = (o.rasio, None) if o.rasio is not None else rasio(self.p, t, hasil)
        if r is None:
            raise LctError(T("Isi dulu berapa ton {0} untuk setiap ton {1}.", self.p.kata(t["dasar"]), hasil))
        r, ket = r
        if rasio(self.p, t, hasil) is None:
            self.h.pesan.append(T("LCT ini dibuat untuk {0}, sedangkan {1} menghasilkan {2}. Pastikan prosesnya memang termasuk di teknologi itu.", self.p.kata(t["dasar"]), asal, hasil))
        if not 0 < r < 1000:
            raise LctError(T("Rasionya harus lebih dari nol."))
        kali = "" if r == 1 else f" * {_tulis(r)}"
        if ket or r != 1:
            self.h.pesan.append(T("Angka per ton {0} diubah menjadi per ton {1} dengan rasio {2}.", self.p.kata(t["dasar"]), hasil, Num(format(r, ".4g"))))
        x = self.invest()
        indeks = "" if o.harga is not None else self.indeks()
        self.biaya_retrofit(nama, asal, f"{_tulis(pakai(x, o.taraf))}{indeks}{self.lokasi()}{kali}{self.turun()}", x["satuan"], x)
        kena = 0
        for x in t["angka"]:
            if x["jenis"] != "hemat":
                continue
            kunci = o.pakai.get(x.get("peran", ""), "") or next(iter(pilihan_energi(b, nama, x)), "")
            tambah = x["nilai"] < 0
            apa = (T("Tambahan listrik") if tambah else T("Hemat listrik")) if x.get("peran") == "listrik" else T("Tambahan bahan bakar") if tambah else T("Hemat bahan bakar")
            if kunci in ("", "-"):
                self.h.pesan.append(T("{0} dilewati, karena {1} tidak punya pemakaian yang cocok.", apa, asal))
                continue
            addr, _ = _alamat(b, nama, kunci)
            n = pakai(x, o.taraf, True) * (1 if x["satuan"].strip() == "%" else r)
            lama = _di(View(b, BASE), addr, b.base_year)
            if tambah and not any(addr in c for c in b.cells.values()):
                b.set(addr, f"{_tulis(-pakai(x, o.taraf, True))}{'' if r == 1 else kali}", x["satuan"], self.asal(x))
            else:
                self.cukup(addr, n, x["satuan"].strip(), apa)
                kurangi(b, addr, n, x["satuan"].strip(), self.asal(x))
            self.catat(apa, x, addr, lama=lama)
            kena += not tambah
        for x in t["angka"]:
            if x["jenis"] != "kurangi gas":
                continue
            gas = x.get("peran", "N2O")
            addr = Addr(TECH, nama, "gas proses", gas)
            if not any(addr in c for c in b.cells.values()):
                raise LctError(T("{0} belum punya gas proses {1}. Isi dulu gas prosesnya di Data.", asal, gas))
            lama = _di(View(b, BASE), addr, b.base_year)
            kurangi(b, addr, pakai(x, o.taraf, True), "%", self.asal(x))
            self.catat(T("Gas proses {0}", gas), x, addr, lama=lama)
            if not b.co2e():
                self.h.pesan.append(T("Cakupan gas proyek masih CO2, jadi pengurangan {0} belum terlihat di hasil. Ubah cakupan gas proyek ke CO2e.", gas))
            kena += 1
        if not kena:
            raise LctError(T("{0} tidak memakai energi yang bisa dihemat LCT ini. Pilih teknologi lain.", asal))
        x = angka(t, "operasi")
        if x:
            addr = Addr(TECH, nama, "biaya operasi")
            kosong = not any(addr in c for c in b.cells.values())
            if x["nilai"] < 0 and kosong:
                self.h.pesan.append(T("Penghematan biaya operasi dilewati, karena biaya operasi {0} belum diisi.", asal))
            else:
                lama = _di(View(b, BASE), addr, b.base_year)
                tambah_biaya(b, addr, f"{_tulis(x['nilai'])}{indeks or (self.indeks() if o.harga is not None else '')}{kali}", x["satuan"], self.asal(x))
                self.catat(T("Biaya operasi"), x, addr, lama=lama)
        return asal

    def cukup(self, addr, n, satuan, apa):
        """Menolak penghematan yang melebihi pemakaian di tahun mana pun, dan mengingatkan bila terlalu besar."""
        b, worst = self.b, 0.0
        for s in b.cells:
            if s != BASE and addr not in b.cells[s]:
                continue
            for y, x in (plants.view(b, s).series(addr) or {}).items():
                if not isinstance(x, (int, float)) or y < b.base_year or x <= 0:
                    continue
                if satuan == "%":
                    part = n / 100
                elif addr.var == "efisiensi":
                    d = n * float(b.factor(Addr(TECH, addr.name, "pemakaian", addr.item), Value(unit=satuan)))
                    part = d / (b.energy(b.tech(addr.name).output) / b.energy(addr.item) / x)
                else:
                    part = n * float(b.factor(addr, Value(unit=satuan))) / x
                worst = max(worst, part)
        if worst >= 0.999:
            raise LctError(T("{0} lebih besar daripada pemakaian teknologi ini. Periksa teknologi sasaran dan rasionya.", apa))
        if worst > 0.4:
            self.h.pesan.append(T("{0} mencapai {1}% dari pemakaian. Pastikan alat ini memang belum terpasang.", apa, Num(format(100 * worst, ".0f"))))

    # ---- Penangkap CO2

    def penangkap(self):
        b, t, o = self.b, self.t, self.o
        asal = o.sasaran or next(iter(sasaran(b, self.p, t)), "")
        nama = self.salin(asal)
        kotor = co2_kotor(b, asal)
        if kotor is None or kotor[0] <= 0:
            raise LctError(T("{0} tidak mengeluarkan CO2 yang bisa ditangkap.", asal))
        flow = b.flow(b.tech(asal).output)
        x = angka(t, "tangkap")
        bagian = x["nilai"] / 100
        bakar, setrum = masukan(b, nama)
        panas = angka(t, "pakai", "panas") or angka(t, "pakai", "bahan bakar")
        kunci = o.pakai.get("panas") or next(iter(bakar), "")
        tambah, ef = 0.0, 0.0                            # MWh bahan bakar per t CO2 ditangkap; t CO2 per MWh
        rumus_ketel = ""
        if panas and kunci not in ("", "-"):
            kunci = self.aliran("panas", kunci)
            tambah = panas["nilai"]
            adalah, ef = faktor_emisi(b, nama, kunci)
            if adalah and panas.get("peran") == "panas":
                rumus_ketel = self.asumsi(T("Efisiensi ketel untuk penangkapan CO2"), KETEL, "%", T("Danish Energy Agency, ketel uap gas 311.1c"), T("Mengubah kebutuhan panas menjadi bahan bakar."))
                tambah /= _di(View(b, BASE), (ASSUMPTION, rumus_ketel.strip("[]"), "nilai"), b.base_year) / 100
        elif panas:
            raise LctError(T("Pilih sumber panas untuk penangkapan CO2."))
        if 1 - bagian * tambah * ef <= 0:
            raise LctError(T("Bahan bakar tambahannya mengeluarkan CO2 lebih banyak daripada yang ditangkap. Pilih sumber panas lain."))
        g = kotor[0] / (1 - bagian * tambah * ef)        # t CO2 per satuan produk, termasuk dari bahan bakar tambahan
        c = float(f"{bagian * g:.6g}")
        sat = flow.unit
        self.taruh((TECH, nama, "tingkat penangkapan"), x["nilai"], "%", x, T("Tingkat penangkapan"))
        self.h.pesan.append(T("CO2 yang ditangkap {0} t per {1} {2}, dihitung dari pemakaian tahun dasar.", Num(format(c, ".4g")), sat, flow.name))
        x = self.invest()
        r, k = rupa(x["satuan"], self.uang)
        daya = b.tech(nama).capacity_unit and units.dimension(b.tech(nama).capacity_unit) == "daya"
        indeks = "" if o.harga is not None else self.indeks()
        pokok = f"{_tulis(pakai(x, o.taraf) * k)}{indeks}{self.lokasi()}"
        if r == "laju" and daya:
            per_mwh = c / float(units.factor(sat, [units.Slot("MWh")]))
            rumus, satuan = f"{pokok} * {_tulis(per_mwh)}", f"{self.uang}/MW"
        elif r == "laju":
            rumus, satuan = f"{pokok} / {self.jam()} * {_tulis(c)}", f"{self.uang}/{sat}"
        elif r == "massa":
            rumus, satuan = f"{pokok} * {_tulis(c)}", f"{self.uang}/{sat}"
            if daya:
                raise LctError(T("Isi harganya per kapasitas per jam, misalnya {0}.", Unit(f"{self.uang}/(t CO2/jam)")))
        else:
            raise LctError(T("Isi harganya per kapasitas per jam, misalnya {0}.", Unit(f"{self.uang}/(t CO2/jam)")))
        self.biaya_retrofit(nama, asal, rumus + self.turun(), satuan, x)
        x = angka(t, "tetap")
        if x:
            addr = Addr(TECH, nama, "biaya operasi tetap")
            tambah_biaya(b, addr, f"{_tulis(x['nilai'] / 100)} * ({rumus})", satuan, self.asal(x))
            self.catat(T("Biaya operasi tetap"), x, addr)
        addr = Addr(TECH, nama, "biaya operasi")
        x = angka(t, "variabel")
        if x:
            _, k = units.parse(x["satuan"], {self.uang: 1})
            lama = _di(View(b, BASE), addr, b.base_year)
            tambah_biaya(b, addr, f"{_tulis(x['nilai'])} * {_tulis(c)}{indeks}", f"{self.uang}/{sat}", self.asal(x))
            self.catat(T("Biaya operasi"), x, addr, lama=lama)
        utama = b.currencies[0].code
        simpan = T("Biaya angkut dan simpan CO2")
        ada = Addr(ASSUMPTION, self.kata(simpan), "nilai") in b.cells[BASE]
        biaya = self.asumsi(simpan, o.simpan or 0.0, f"{utama}/t CO2", T("Diisi saat menerapkan LCT") if o.simpan else T("Belum diisi, dihitung nol"), ganti=ada and o.simpan is not None)
        tambah_biaya(b, addr, f"{_tulis(c)} * {biaya}", f"{utama}/{sat}", self.kata(simpan))
        if not o.simpan and not ada:
            self.h.pesan.append(T("Biaya angkut dan simpan CO2 belum diisi, jadi masih dihitung nol. Isi di asumsi kunci '{0}'.", self.kata(simpan)))
        if tambah:
            self.tambah_pakai(nama, kunci, tambah * c, sat, panas, T("Tambahan panas"))
        x = angka(t, "pakai", "listrik")
        if x:
            kunci = self.aliran("listrik", o.pakai.get("listrik") or next(iter(setrum), "") or next((f"a:{f.name}" for f in b.flows if _listrik(b, f.name)), ""))
            if kunci in ("", "-"):
                raise LctError(T("Pilih aliran listrik untuk penangkapan CO2."))
            self.tambah_pakai(nama, kunci, x["nilai"] * c, sat, x, T("Tambahan listrik"))
        return asal

    def tambah_pakai(self, nama, kunci, mwh, sat, x, apa):
        b = self.b
        addr, _ = _alamat(b, nama, kunci)
        lama = _di(View(b, BASE), addr, b.base_year)
        if any(addr in c for c in b.cells.values()):
            kurangi(b, addr, -mwh, f"MWh/{sat}", self.asal(x))
        else:
            b.set(addr, _bersih(mwh), f"MWh/{sat}", self.asal(x))
        self.catat(apa, x, addr, lama=lama)

    # ---- Teknologi baru

    def aliran(self, peran, kunci) -> str:
        """Kunci aliran; "+": dibuat sekarang dari isian pengguna."""
        if kunci != "+":
            if kunci.startswith("a:") and self.b.flow(kunci[2:]) is None:
                raise LctError(T("Aliran '{0}' belum ada.", kunci[2:]))
            return kunci
        from .app import objects
        b, isi = self.b, self.o.baru.get(peran) or {}
        listrik, antara = peran == "listrik", peran in ("panas", "panas buang", "hasil")
        nama = str(isi.get("nama") or "").strip() or self.kata(T(peran)).capitalize()
        bahan = peran in ("bahan baku", "bijih besi")
        acuan = next((f.name for f in b.fuels if cocok(peran, f.name)), "") if peran in ("gas", "biomassa") else ""
        try:
            objects.add(b, FLOW, nama, kind="bahan" if bahan else "antara" if antara else "energi", unit=isi.get("satuan_aliran") or ("kt" if bahan else "GWh" if listrik else "TJ"), fuel=acuan)
        except objects.EditError as e:
            raise LctError(e.args[0]) from None
        nama = b.flows[-1].name
        self.h.dibuat.append((FLOW, nama))
        if peran == "panas buang":
            self.h.pesan.append(T("Panas buangnya dianggap selalu cukup. Bila jumlahnya terbatas, isi batas pasokan untuk {0}.", nama))
        if isi.get("harga") is not None:
            a = Addr(FLOW, nama, "harga")
            b.set(a, float(isi["harga"]), isi.get("satuan") or "", self.kata(T("Diisi saat menerapkan LCT")))
            try:
                b.factor(a, b.cells[BASE][a])
            except units.UnitError as e:
                raise LctError(e.args[0]) from None
        elif peran != "hasil":
            raise LctError(T("Isi harga {0} yang baru, karena belum ada yang memasoknya.", nama))
        return f"a:{nama}"

    def alat_baru(self):
        from .app import objects
        b, t, o = self.b, self.t, self.o
        hasil = self.aliran("hasil", o.hasil or next((f"a:{n}" for n in hasil_cocok(b, t)), ""))
        if hasil in ("", "-"):
            raise LctError(T("Pilih dulu aliran yang dihasilkan teknologi ini."))
        flow = hasil[2:]
        dim = _dimensi(b, flow)
        nama = self.nama_bebas(self.kata(self.p.nama(t)))
        proses = o.proses.strip() or next((x.process for x in b.techs if x.output == flow), "") or self.kata(self.p.kata(t["proses"])).capitalize()
        x = self.invest()
        r, k = rupa(x["satuan"], self.uang)
        energi = r == "daya"
        try:
            objects.add(b, TECH, nama, process=proses, output=flow, capacity_unit="MW" if energi and dim == "energi" else "")
        except objects.EditError as e:
            raise LctError(e.args[0]) from None
        b.tech(nama).note = self.kata(T("Dibuat dari LCT '{0}'", self.p.nama(t)))
        self.h.dibuat.insert(0, (TECH, nama))
        self.h.teknologi = nama
        A = lambda var, item="": Addr(TECH, nama, var, item)
        ef = angka(t, "efisiensi")
        indeks = "" if o.harga is not None else self.indeks()
        nilai, satuan = pakai(x, o.taraf), x["satuan"]
        bagi = f" / {_tulis(ef['nilai'] / 100)}" if x.get("per") == "masukan" and ef else ""
        if energi and dim != "energi":                   # misalnya hidrogen dalam ton
            isi = b.heat(flow)
            if not isi or isi[0] != dim:
                raise LctError(T("Isi dulu nilai kalor {0}, supaya kapasitas dalam kW bisa diubah ke {1}.", flow, b.flow(flow).unit))
            mwh = float(units.factor(b.flow(flow).unit, [units.Slot("MWh", 1, flow.casefold(), isi)]))
            nilai, bagi, satuan = nilai * k, f"{bagi} * {_tulis(mwh / 8.76)}", f"{self.uang}/{b.flow(flow).unit}"
        elif r == "laju":
            nilai, bagi, satuan = nilai * k, " / 8760", f"{self.uang}/(t/tahun)"
        self.taruh(A("investasi"), f"{_tulis(nilai)}{indeks}{self.lokasi()}{bagi}", satuan, x, T("Investasi"))
        x = angka(t, "penurunan")
        if x and x["nilai"] > 0:
            self.taruh(A("penurunan investasi"), x["nilai"], "%", x, T("Penurunan harga per tahun"))
        x = angka(t, "tetap")
        if x:
            self.taruh(A("biaya operasi tetap dari investasi"), x["nilai"], "%", x, T("Biaya operasi tetap"))
        x = angka(t, "variabel") or angka(t, "operasi")
        if x:
            self.taruh(A("biaya operasi"), f"{_tulis(x['nilai'])}{indeks or (self.indeks() if o.harga is not None else '')}", x["satuan"], x, T("Biaya operasi"))
        else:
            b.set(A("biaya operasi"), 0, f"{self.uang}/{b.flow(flow).unit}", self.kata(T("Tidak ada di sumber; hanya biaya tetap")))
        x = angka(t, "umur")
        if x:
            self.taruh(A("umur"), max(1, int(x["nilai"])), "tahun", x, T("Umur"))
        self.cadangan(A("tingkat diskonto"))
        x, sedia = angka(t, "sinar matahari"), angka(t, "ketersediaan")
        if x:
            sinar = self.asumsi(T("Hasil PLTS per hari"), x["nilai"], x["satuan"], self.asal(x), T("Rata-rata Indonesia. Ganti dengan angka lokasi Anda."))
            self.taruh(A("faktor ketersediaan"), f"{sinar} * 365 / 8760 * 100", "%", x, T("Faktor ketersediaan"))
        elif sedia:
            self.taruh(A("faktor ketersediaan"), sedia["nilai"], "%", sedia, T("Faktor ketersediaan"))
        elif energi:
            b.set(A("faktor ketersediaan"), f"min(100, {self.jam()} / 8760 * 100)", "%", self.kata(T("Anggapan jam operasi")))
        if ef:
            peran = ef.get("peran", "bahan bakar")
            kunci = self.aliran(peran, o.pakai.get(peran) or next(iter(f"a:{n}" for n in masukan_cocok(b, peran)), ""))
            if kunci in ("", "-"):
                raise LctError(T("Pilih aliran untuk {0}.", self.p.kata(peran)))
            if not b.energy(kunci[2:]) or not b.energy(flow):
                raise LctError(T("Isi dulu nilai kalor {0}, supaya efisiensinya bisa dihitung.", kunci[2:] if not b.energy(kunci[2:]) else flow))
            self.taruh(A("efisiensi", kunci[2:]), ef["nilai"], "%", ef, T("Efisiensi"))
        for x in t["angka"]:
            if x["jenis"] != "pakai":
                continue
            peran = x.get("peran", "bahan bakar")
            kunci = o.pakai.get(peran) or self.tebak(peran, flow, nama)
            if kunci in ("", "-"):
                raise LctError(T("Pilih aliran untuk {0}.", self.p.kata(peran)))
            kunci = self.aliran(peran, kunci)
            if kunci.startswith("s:"):                   # campuran yang sama dengan teknologi lain
                asal, m = kunci[2:].split("|", 1)
                self.salin_campuran(asal, m, nama)
                addr = A("kebutuhan campuran", m)
            else:
                addr = A("pemakaian", kunci[2:])
            self.taruh(addr, x["nilai"], x["satuan"], x, T("Pemakaian {0}", self.p.kata(peran)))
        x = angka(t, "hasil samping")
        if x:
            kunci = o.pakai.get("hasil samping", "-")
            if kunci in ("", "-"):
                self.h.pesan.append(T("Panas yang ikut dihasilkan belum dipakai. Pilih alirannya bila ada yang memakainya."))
            else:
                kunci = self.aliran("panas", kunci) if kunci != "+" else self.aliran("hasil samping", "+")
                self.taruh(A("hasil", kunci[2:]), f"{_tulis(x['nilai'])} / {_tulis(ef['nilai'])}", "MWh/MWh", x, T("Panas yang ikut dihasilkan"))
        x = angka(t, "CO2 proses")
        if x:
            self.taruh(A("CO2 proses"), x["nilai"], x["satuan"], x, T("CO2 proses"))
        x = angka(t, "tangkap")
        if x:
            self.taruh(A("tingkat penangkapan"), x["nilai"], "%", x, T("Tingkat penangkapan"))
            self.h.pesan.append(T("Biaya angkut dan simpan CO2 belum termasuk."))
        self.pemasok(flow, nama)
        self.terbatas(nama)
        return ""

    def tebak(self, peran, flow, nama) -> str:
        b = self.b
        if peran == "bahan bakar":
            for x in b.techs:
                if x.output == flow and x.name != nama:
                    m = next((k[2:] for k in masukan(b, x.name)[0] if k.startswith("c:")), None)
                    if m:
                        return f"s:{x.name}|{m}"
        return next((f"a:{n}" for n in masukan_cocok(b, peran)), "")

    def salin_campuran(self, asal, m, nama):
        b = self.b
        for cells in b.cells.values():
            for a, v in list(cells.items()):
                if a.kind == TECH and a.name == asal and a.item == m and a.var in ("pilihan campuran", "pangsa campuran"):
                    cells[a._replace(name=nama)] = deepcopy(v)
        for x in list(b.limits):
            if x.type == "pangsa campuran" and x.techs == [asal] and x.mix == m:
                self.batas(x, asal, nama)

    def jalan(self) -> Hasil:
        b, t = self.b, self.t
        if self.o.taraf not in TARAF:
            raise LctError(T("Pilihan taraf tidak dikenal."))
        salah = [m for j, m, _ in periksa(self.p, t) if j not in ("investasi", "umur", "hemat") or angka(t, j)]
        if salah and self.o.harga is None:
            self.h.pesan.append(T("Pemeriksaan data: {0}", salah[0]))
        self.siapkan_uang()
        try:
            asal = {"retrofit": self.retrofit, "penangkap": self.penangkap}.get(t["pasang"], self.alat_baru)()
        except (units.UnitError, SeriesError) as e:
            raise LctError(e.args[0]) from None
        if self.o.harga is None and self.p.milik == "divo" and t.get("wilayah") != "Indonesia":
            b.set((TECH, self.h.teknologi, "porsi valuta asing"), 100, "%", self.kata(T("Harga dari paket LCT, sumbernya di luar Indonesia")))
        trl = angka(t, "TRL")
        if trl:
            b.set((TECH, self.h.teknologi, "TRL"), int(trl["nilai"]), source=self.asal(trl))
        if angka(t, "sinar matahari"):
            self.h.pesan.append(T("Divo menghitung per tahun, jadi listrik siang dan malam tidak dibedakan. Isi luas tersedia atau kapasitas maksimum {0}, dan pangsa pasokan maksimumnya sesuai beban siang hari.", self.h.teknologi))
        utama, op = b.currencies[0], b.cells[BASE].get(Addr(TECH, self.h.teknologi, "biaya operasi"))
        if self.uang != utama.code and op and any(angka(t, j) for j in ("variabel", "operasi")) and self.uang not in (op.unit or ""):
            kurs = next(c.rate for c in b.currencies if c.code == self.uang)
            self.h.pesan.append(T("Biaya operasinya memakai kurs 1 {0} = {1} {2} saat LCT ini diterapkan. Bila kurs itu diubah nanti, sesuaikan juga rumusnya.", self.uang, Num(format(kurs, "g")), utama.code))
        sumber = {x.get("sumber"): self.p.sumber(x.get("sumber")) for x in t["angka"] if self.p.sumber(x.get("sumber"))}
        b.lct.append(dict(id=t["id"], paket=self.p.milik, versi=self.p.versi, teknologi=self.h.teknologi, asal=asal, taraf=self.o.taraf, waktu=datetime.now().astimezone().isoformat(timespec="seconds"),
                          isi=json.loads(json.dumps(t)), sumber=json.loads(json.dumps(sumber))))
        if any(b.planned(s.name, TECH, self.h.teknologi) for s in b.scenarios):
            self.h.pesan.append(T("Di skenario accounting, teknologi ini baru dipakai setelah Anda mengisi pangsa atau rencananya."))
        return self.h


def satuan_harga(t) -> str:
    x = angka(t, "investasi")
    if x:
        return x["satuan"]
    return f"{t['uang']}/(t CO2/jam)" if t["pasang"] == "penangkap" else f"{t['uang']}/kW" if t.get("hasil") in ("panas", "listrik", "hidrogen") else f"{t['uang']}/(kL/tahun)" if per_produk(t) == "volume" else f"{t['uang']}/(t/tahun)"


def hasil_cocok(b, t) -> list:
    """Aliran proyek yang bisa dihasilkan LCT ini."""
    mau = "massa" if t["hasil"] in ("klinker", "baja") else "energi"
    ok = [f.name for f in b.flows if cocok(t["hasil"], f.name) and (_dimensi(b, f.name) == mau or t["hasil"] == "hidrogen") and not (t["hasil"] == "panas" and _listrik(b, f.name))]
    return sorted(ok, key=lambda n: b.flow(n).kind == "bahan")


def masukan_cocok(b, peran) -> list:
    ok = [f.name for f in b.flows if cocok(peran, f.name) and (peran in ("bahan baku", "bijih besi") or b.energy(f.name)) and (peran == "listrik") == _listrik(b, f.name)]
    return ok


def co2_kotor(b: Book, tech: str) -> tuple | None:
    """(t CO2 per satuan produk di tahun dasar, bagian dari proses), sebelum penangkapan. None bila datanya belum terbaca."""
    v, y = View(b, BASE), b.base_year
    ton = float(units.factor(b.emission_unit, [units.Slot("t", 1, "co2")]))
    proses = (_di(v, (TECH, tech, "CO2 proses"), y) or 0.0) * ton
    total = proses
    try:
        for kunci in masukan(b, tech)[0]:
            a, flow = _alamat(b, tech, kunci)
            n = _di(v, a, y)
            if n is None:
                continue
            if a.var == "efisiensi":
                n = b.energy(b.tech(tech).output) / b.energy(flow) / n
            total += n * sum(p * _ef(v, k, y) * e for k, p, e in _bagian(v, b, tech, kunci)) * ton
    except (units.UnitError, ZeroDivisionError, TypeError):
        return None
    return total, proses


def _ef(v, flow, y) -> float:
    return sum(_di(v, (FLOW, flow, x), y) or 0.0 for x in ("faktor emisi fosil", "faktor emisi biogenik"))


def _bagian(v, b, tech, kunci) -> list:
    """[(aliran, pangsa, satuan aliran per satuan kebutuhan)] isi satu masukan di tahun dasar."""
    if kunci.startswith("a:"):
        return [(kunci[2:], 1.0, 1.0)]
    m, y = kunci[2:], b.base_year
    opsi = v.items(TECH, tech, "pilihan campuran", m)
    pangsa = {k: (v.series((TECH, tech, "pangsa campuran", m, k)) or {}).get(y) for k in opsi}
    angka_ = {k: x for k, x in pangsa.items() if isinstance(x, (int, float))}
    sisa = next((k for k, x in pangsa.items() if x == REST), None)
    if sisa:
        angka_[sisa] = max(0.0, 1 - sum(angka_.values()))
    if not angka_ or abs(sum(angka_.values()) - 1) > 1e-6:
        angka_ = {opsi[0]: 1.0}
    return [(k, x, 1 / (_di(v, (TECH, tech, "pilihan campuran", m, k), y) or 1.0)) for k, x in angka_.items() if x]


def faktor_emisi(b, tech, kunci) -> tuple:
    """(apakah bahan bakar, t CO2 per MWh) untuk satu masukan."""
    v, y = View(b, BASE), b.base_year
    ton = float(units.factor(b.emission_unit, [units.Slot("t", 1, "co2")]))
    total, bakar = 0.0, kunci.startswith("c:")
    for k, p, e in _bagian(v, b, tech, kunci):
        mwh = b.energy(k)
        if not mwh:
            raise LctError(T("Isi dulu nilai kalor {0}.", k))
        total += p * e * _ef(v, k, y) * ton / (mwh * 1000 / 3.6)
        bakar |= b.flow(k).kind == "energi" and not _listrik(b, k)
    return bakar, total


def terapkan(b: Book, p: Paket, id_: str, o: Pilihan | None = None) -> Hasil:
    t = p.teknologi.get(id_)
    if t is None:
        raise LctError(T("Teknologi itu tidak ada di paket data."))
    return Penerap(b, p, t, o or Pilihan()).jalan()


# ---- Data yang lebih baru ---------------------------------------------------------

def beda(lama: dict, baru: dict) -> list:
    """T3-3: angka yang berbeda antara salinan di proyek dan paket: [(jenis, peran, lama, baru)]."""
    kunci = lambda x: (x["jenis"], x.get("peran", ""))
    a, b = ({kunci(x): x for x in t["angka"]} for t in (lama, baru))
    isi = lambda x: x and (x["nilai"], x["satuan"], x.get("rendah"), x.get("tinggi"))
    return [(j, peran, a.get((j, peran)), b.get((j, peran))) for j, peran in dict.fromkeys([*a, *b]) if isi(a.get((j, peran))) != isi(b.get((j, peran)))]


__all__ = ["Hasil", "KATEGORI", "LctError", "PASANG", "Paket", "Pilihan", "angka", "baca", "bawaan", "beda", "lengkap", "nomor", "periksa", "rasio", "sasaran", "terapkan"]
