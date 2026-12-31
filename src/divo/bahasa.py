"""Dua bahasa: Indonesia dan Inggris (T11).

Teks Indonesia adalah kodenya: ditulis di program, tersimpan di berkas proyek, dan dipakai mesin hitung. `T(...)` membuat teks
yang tetap ingat kalimat asal dan isiannya, sehingga bisa diterjemahkan saat ditampilkan, di mana pun ia disusun. Yang diketik
pengguna tidak pernah dibungkus `T`, jadi tidak pernah ikut diterjemahkan. Padanan Inggrisnya ada di app/web/bahasa-en.json,
berkas yang juga dipakai layar.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

LANGUAGES = {"id": "Bahasa Indonesia", "en": "English"}
FILE = Path(__file__).parent / "app" / "web" / "bahasa-en.json"
HOLE = re.compile(r"\{(\d+)\}")
RESERVED = {"Data dasar", "(beli)"}       # nama milik Divo yang tidak bisa dipakai pengguna


@lru_cache(None)
def catalog() -> dict:
    return json.loads(FILE.read_text("utf-8"))


def plain(key: str) -> str:
    """Teks Indonesia dari sebuah kunci. Bagian sesudah ## membedakan kata yang sama dengan arti lain."""
    return key.partition("##")[0]


def english(key: str) -> str | None:
    """Padanan Inggris; huruf besar di awal mengikuti teks asalnya."""
    c = catalog()
    if key in c:
        return c[key]
    other = c.get(key[:1].swapcase() + key[1:]) if key else None
    if other is None and "##" in key:
        return english(plain(key))
    return other and (other[:1].upper() if key[:1].isupper() else other[:1].lower() if not other[:2].isupper() else other[:1]) + other[1:]


class Lazy(str):
    """Teks yang bentuk akhirnya ditentukan saat ditampilkan. Sebagai str, isinya bahasa Indonesia."""
    __slots__ = ()

    def render(self, lang: str, dec: str) -> str:
        return str.__str__(self)

    def __str__(self):
        return self

    def __add__(self, other):
        return T("{0}{1}", self, other) if isinstance(other, str) else NotImplemented

    def __radd__(self, other):
        return T("{0}{1}", other, self) if isinstance(other, str) else NotImplemented


class Msg(Lazy):
    def __new__(cls, key: str, args=(), change=""):
        text = plain(key) if not args else HOLE.sub(lambda m: code(args[int(m[1])]), plain(key))
        self = super().__new__(cls, _change(text, change))
        self.key, self.args, self.change = key, tuple(args), change
        return self

    def __reduce__(self):
        return Msg, (self.key, self.args, self.change)

    def render(self, lang, dec):
        text = plain(self.key) if lang == "id" else english(self.key)
        if text is None:
            text = plain(self.key)
        return _change(HOLE.sub(lambda m: say(self.args[int(m[1])], lang, dec), text) if self.args else text, self.change)


def _change(text, change):
    return text[:1].upper() + text[1:] if change == "cap" else text[:1].lower() + text[1:] if change == "low" and not text[1:2].isupper() else text


class Num(Lazy):
    """Angka di dalam kalimat. Tanda desimalnya mengikuti pengaturan; bentuk str-nya memakai koma."""
    def __new__(cls, text: str):
        self = super().__new__(cls, text.translate(_SWAP))
        self.text = text
        return self

    def __reduce__(self):
        return Num, (self.text,)

    def render(self, lang, dec):
        return self.text.translate(_SWAP) if dec == "," else self.text


_SWAP = str.maketrans(",.", ".,")
_WORDS = [("ribu", "thousand"), ("juta", "million"), ("miliar", "billion"), ("triliun", "trillion"), ("tahun", "year"), ("bulan", "month"), ("jam", "hour"), ("hari", "day"), ("poin persentase", "percentage points")]
_TO = {"en": dict(_WORDS), "id": {b: a for a, b in _WORDS}}
_UNIT = {k: re.compile(r"\b(" + "|".join(sorted(v, key=len, reverse=True)) + r")\b") for k, v in _TO.items()}


class Unit(Lazy):
    """Satuan. Lambangnya tetap; hanya kata seperti ribu, juta, dan tahun yang mengikuti bahasa."""
    def render(self, lang, dec):
        return unit(str.__str__(self), lang)


def unit(text: str, lang: str) -> str:
    return _UNIT[lang].sub(lambda m: _TO[lang][m[1]], text)


class Formula(Lazy):
    """Rumus. Nama hasil di dalam [ ] dan kata `tahun` tampil dalam bahasa aktif; yang tersimpan selalu kodenya (T11-4)."""
    def __new__(cls, text: str, names=None):
        self = super().__new__(cls, text)
        self.names = names                           # None: rumus data, yang isinya hanya asumsi milik pengguna
        return self

    def __reduce__(self):
        return Formula, (code(self), self.names)

    def render(self, lang, dec):
        return formula(code(self), lang, self.names)


# Awalan dan nama hasil yang bisa dipakai di dalam rumus. Nama milik pengguna sesudahnya tidak disentuh
RESULT = {"Emisi Scope 1": "Scope 1 emissions", "Emisi Scope 2": "Scope 2 emissions", "CO2 proses": "Process CO2", "CO2 pembakaran": "Combustion CO2", "CO2 biogenik": "Biogenic CO2", "CO2 ditangkap": "Captured CO2",
          "Biaya sistem": "System cost", "Investasi": "Investment", "Cicilan investasi": "Annualized investment", "Biaya operasi": "Operating cost", "Biaya energi dan bahan": "Energy and material cost",
          "Subsidi investasi": "Investment subsidy", "Subsidi operasi": "Operating subsidy", "Pajak energi": "Energy tax", "Harga karbon dibayar": "Carbon price paid",
          "Biaya operasi tetap": "Fixed operating cost", "Biaya pembongkaran": "Dismantling cost", "Nilai sisa aset": "Asset salvage value",
          "Emisi Scope 2 berbasis pasar": "Market-based Scope 2 emissions", "Biaya beban": "Demand charge", "Biaya REC": "REC cost"}
PREFIX = {"Pemakaian": "Use of", "Pembelian dari": "Purchase from", "Pembelian": "Purchase of", "Produksi": "Production of", "Permintaan": "Demand for", "Aktivitas": "Activity of", "Kapasitas baru": "New capacity of", "Kapasitas pensiun": "Retired capacity of", "Kapasitas": "Capacity of", "Asumsi": "Assumption"}


def result_name(name: str, lang: str) -> str:
    """Nama hasil dalam bahasa `lang`. Menerima kedua bahasa; yang bukan nama hasil dikembalikan apa adanya."""
    low_ = name.casefold()
    for a, b in RESULT.items():
        if low_ in (a.casefold(), b.casefold()):
            return b if lang == "en" else a
    for a, b in PREFIX.items():
        for x in (a, b):
            if low_.startswith(x.casefold() + " "):
                return f"{b if lang == 'en' else a} {name[len(x) + 1:]}"
    return name


def _reference(inner: str, lang: str, shown=True) -> str:
    """Isi kurung siku di rumus data. Kode variabelnya ditulis dalam bahasa `lang`, misalnya Kiln baru:Investasi; nama milik pengguna tetap (T11-4)."""
    global _VARS
    if _VARS is None:
        from .schema import VARS
        _VARS = {w.casefold(): v.name for v in VARS for w in (v.name, english(v.name) or v.name)}
    head, comma, unit_ = inner.rpartition(",")
    body, tail = (head, f", {unit(unit_.strip(), lang)}") if comma and ":" in head or comma and head.strip().casefold() in _VARS else (inner, "")
    parts = body.split(":")
    for i in range(len(parts) - 1, -1, -1):              # nama cabang bisa memuat titik dua, jadi dicari dari belakang
        v = _VARS.get(parts[i].strip().casefold())
        if v and (i or tail or len(parts) > 1):
            word = (english(v) or v) if lang == "en" else v
            parts[i] = word[:1].upper() + word[1:] if shown else word
            if i == 1 and parts[0].strip().casefold() in ("proyek", "project"):
                parts[0] = "Project" if lang == "en" else "Proyek"
            if shown:
                parts[i + 1:] = [("Buy" if lang == "en" else "Beli") if x.strip() == "(beli)" else x for x in parts[i + 1:]]
            break
    return ":".join(parts) + tail


_VARS = None


def formula(text: str, lang: str, names=None, shown=True) -> str:
    """Rumus dalam bahasa `lang`. `shown` False untuk yang disimpan: nama variabelnya persis kodenya. `names`: nama milik pengguna yang tidak boleh diubah; None bila rumusnya bukan rumus hasil."""
    old, new = ("tahun", "year") if lang == "en" else ("year", "tahun")

    def part(p):
        if p.startswith("["):
            inner = p.strip("[]").strip()
            if names is None:
                return f"[{_reference(inner, lang, shown)}]"
            return p if inner in names else f"[{result_name(inner, lang)}]"
        return p if p.startswith('"') else re.sub(rf"\b{old}\b", new, p, flags=re.I)
    return "".join(part(p) for p in re.split(r"(\[[^\]]*\]|\"[^\"]*\")", text))


def code(x) -> str:
    """Isi teks sebagai str biasa, yaitu kodenya."""
    return "".join(tuple(str.__str__(x))) if isinstance(x, str) else str(x)


def canon(text, options):
    """Kode dari `options` yang ditulis pengguna atau layar sebagai `text`, dalam salah satu bahasa. Yang tidak dikenal dikembalikan apa adanya."""
    t = str(text).strip().casefold()
    return next((code(o) for o in options if t and t in (code(o).casefold(), (english(code(o)) or "").casefold())), text)


def T(key: str, *args) -> Msg:
    """Teks milik Divo. `{0}`, `{1}`, … diisi `args`; isian yang juga buatan T ikut diterjemahkan."""
    return (key if not args else Msg(key.key, args)) if isinstance(key, Msg) else Msg(key, args)


def J(sep: str, items) -> Msg:
    """Seperti sep.join(items), tetapi setiap bagiannya masih bisa diterjemahkan."""
    items = list(items)
    return Msg(sep.join("{%d}" % i for i in range(len(items))), items)


def listed(codes) -> Msg:
    """Daftar kode milik Divo, dipisah koma."""
    return J(", ", [T(c) for c in codes])


def cap(x) -> str:
    return _with(x, "cap")


def low(x) -> str:
    return _with(x, "low")


def _with(x, change):
    return Msg(x.key, x.args, change) if isinstance(x, Msg) and x.key != "{0}" else Msg("{0}", (x,), change)


def say(x, lang: str = "id", dec: str = ",") -> str:
    """Bentuk akhir satu teks dalam bahasa `lang`."""
    if isinstance(x, Lazy):
        return x.render(lang, dec)
    if isinstance(x, str):
        return english(x) or x if lang != "id" and x in RESERVED else str(x)
    got = str(x)                                    # misalnya alamat data, yang namanya disusun dari T
    return got.render(lang, dec) if isinstance(got, Lazy) else got


UNITS = {"unit", "satuan", "satuan_potensi", "base_unit", "money", "uang"}      # isian yang selalu berisi satuan


def walk(x, lang: str = "id", dec: str = ","):
    """Menerjemahkan semua teks milik Divo di dalam data yang akan dikirim atau ditulis. Teks biasa dibiarkan."""
    if isinstance(x, Lazy):
        return x.render(lang, dec)
    if isinstance(x, dict):
        return {walk(k, lang, dec) if isinstance(k, Lazy) else k: unit(v, lang) if k in UNITS and type(v) is str else walk(v, lang, dec) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [walk(v, lang, dec) for v in x]
    return x


# ---- Menghidupkan teks lama ----------------------------------------------------

@lru_cache(None)
def _patterns() -> list:
    out = []
    for k in catalog():
        text = plain(k)
        if "{0}" in text and len(re.findall(r"[^\W\d_]{2,}", HOLE.sub(" ", text))) >= 2:
            parts = HOLE.split(text)
            out.append((len(text), re.compile("".join(re.escape(p) if i % 2 == 0 else "(.+?)" for i, p in enumerate(parts)), re.S), k, [int(p) for p in parts[1::2]]))
    return sorted(out, key=lambda x: -x[0])


@lru_cache(4096)
def revive(text):
    """Pesan yang tersimpan sebagai teks biasa oleh Divo 1.0 dikenali lagi, supaya bisa tampil dalam bahasa aktif."""
    if not isinstance(text, str) or isinstance(text, Lazy) or not text:
        return text
    if english(text) is not None:
        return T(text)
    for _, p, k, order in _patterns():
        if m := p.fullmatch(text):
            args = [""] * (max(order) + 1)
            for i, v in zip(order, m.groups()):
                args[i] = Num(v.translate(_SWAP)) if re.fullmatch(r"-?[\d.]+,\d+", v) else revive(v) if " " in v or v[:1].islower() else v
            return T(k, *args)
    return text


# Nama batasan buatan Divo di hasil yang tersimpan. Nama batas buatan pengguna dibiarkan, kecuali tanda (laju) di belakangnya
ROWS = ("Daya tersambung Beli {0}", "Daya tersambung {0}", "Volume Beli {0}", "Volume {0}", "Batas daya Beli {0}", "Batas daya {0}", "Kapasitas maksimum {0}", "Pangsa pasokan {0}",
        "REC paling banyak sebesar pembelian", "Rencana pembangunan {0}", "Rencana retrofit {0}", "Rencana pensiun dini {0}", "Rencana perpanjangan {0}", "Pembelian REC {0}",
        "Campuran {0} di {1}: {2}", "Pangsa {0}: {1}", "Campuran {0} di {1} ({2})", "Kapasitas {0} ({1})", "Stok {0} ({1}) yang bisa diretrofit", "Permintaan {0}", "Neraca {0}",
        "Beban minimum {0} ({1})", "Perpanjangan umur {0} ({1})", "Stok {0} ({1}) yang tersisa")


def rowname(text: str, own=()) -> str:
    """Nama batasan untuk ditampilkan. `own`: nama batas milik pengguna."""
    if text in own:
        return text
    if text.endswith(" (laju)"):
        return T("{0} ({1})", text[:-7], T("laju"))
    for k in ROWS:
        if m := re.fullmatch(re.sub(r"\\\{\d\\\}", "(.+)", re.escape(k)), text):
            return T(k, *m.groups())
    return text


# Keterangan sumber yang ditulis Divo sendiri. Sumber lain ditulis pengguna, jadi tidak pernah diubah
SOURCES = ("Kalibrasi terhadap statistik {0}", "Mata uang utama", "IPCC 2006, dikutip di Lampiran VI Tabel 1 Peraturan (EU) 2018/2066",
           "IPCC 2006, dikutip di Lampiran VI Tabel 1 Peraturan (EU) 2018/2066; CO2 biogenik: IPCC 2006, dikutip di Chatham House (2017), Woody Biomass for Power and Heat",
           "ESDM, tabel faktor emisi CO2 dan nilai kalor netto bahan bakar nasional",
           "IPCC 2006, dikutip di Pedoman GRK Sub Bidang Ketenagalistrikan ESDM (2019), lampiran 3",
           "Belum ada sumber resmi; isi dari hasil uji",
           "Dihitung Divo: campuran per volume; energi per liter dari US DOE AFDC, massa jenis dari Lemigas dan SNI 04-7182-2006",
           "IPCC 2006 Jilid 2 Bab 2 Tabel 2.3 (industri manufaktur dan konstruksi)")


def source(text: str) -> str:
    """Keterangan sumber untuk ditampilkan; menerima kedua bahasa."""
    for k in SOURCES:
        for x in (k, english(k)):
            if x and text[:9] == x[:9] and (m := re.fullmatch(re.escape(x).replace(r"\{0\}", r"(\d+)"), text)):
                return T(k, *m.groups())
    return text


__all__ = ["Formula", "J", "LANGUAGES", "Lazy", "Msg", "Num", "PREFIX", "RESULT", "T", "Unit", "canon", "cap", "catalog", "code", "english", "formula", "listed", "low", "result_name", "revive", "rowname", "say", "source", "unit", "walk"]
