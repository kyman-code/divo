"""Basis data alat untuk gambar pabrik (T2): membaca paket, memeriksa isinya, dan mencari LCT yang cocok.

Paketnya berkas data biasa, sama seperti paket LCT: punya nomor versi sendiri dan bisa diganti tanpa memasang ulang aplikasi.
Ikon dari berkas mana pun dibersihkan dulu; hanya bentuk gambar yang diterima, tidak ada skrip atau alamat luar.
"""
from __future__ import annotations

import fnmatch
import json
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from dataclasses import dataclass, field
from pathlib import Path

from .bahasa import T
from .lct import Dua, _inggris, nomor

FILE = Path(__file__).parent / "data" / "alat.json"
KELOMPOK = ("batas pabrik", "penanganan bahan", "penggilingan", "pembakaran dan tungku", "uap dan panas", "cairan", "udara dan gas buang", "pendinginan",
            "listrik dan pembangkit", "reaksi dan pemisahan", "pembentukan")
JENIS = ("alat", "batas")               # batas: sumber dan tujuan, yang neracanya tidak diperiksa
UMUM = "umum"
SVG = "http://www.w3.org/2000/svg"


class AlatError(ValueError):
    """Paket atau ikon ditolak; pesannya ditampilkan ke pengguna."""


@dataclass
class Paket:
    data: dict
    milik: str = "divo"                 # divo | tambahan
    alat: dict = field(init=False)

    def __post_init__(self):
        self.alat = {a["id"]: a for a in self.data["alat"]}

    @property
    def versi(self):
        return self.data.get("versi", "")

    def nama(self, a) -> Dua:
        return Dua(a["nama"]["id"], a["nama"].get("en", ""))

    def fungsi(self, a) -> Dua:
        f = a.get("fungsi") or {}
        return Dua(f.get("id", ""), f.get("en", ""))

    def kata(self, text) -> Dua:
        return Dua(text, _inggris(text, self.data.get("inggris", {})))

    def ikon(self, a) -> str:
        """Isi gambar. Ikon paket berupa potongan garis yang warnanya mengikuti tema; ikon pengguna berupa SVG utuh."""
        k = a.get("ikon", "")
        return k if k.startswith("<") else self.data.get("ikon", {}).get(k) or bawaan().data["ikon"]["unit"]


_bawaan = None


def bawaan() -> Paket:
    global _bawaan
    if _bawaan is None:
        _bawaan = baca(FILE.read_text("utf-8"))
    return _bawaan


def baca(data, milik="divo") -> Paket:
    """Paket dari isi berkas JSON. Yang bentuknya salah ditolak dengan alasannya."""
    if isinstance(data, (bytes, str)):
        try:
            data = json.loads(data)
        except ValueError:
            raise AlatError(T("Berkas ini bukan paket alat.")) from None
    if not isinstance(data, dict) or data.get("paket") != "divo-alat" or not isinstance(data.get("alat"), list):
        raise AlatError(T("Berkas ini bukan paket alat."))
    if data.get("format", 1) != 1:
        raise AlatError(T("Paket ini memakai format yang lebih baru. Perbarui Divo dulu."))
    if not re.fullmatch(r"\d+(\.\d+){0,3}", str(data.get("versi", ""))):
        raise AlatError(T("Paket ini tidak punya nomor versi."))
    for k in ("sumber", "inggris", "ikon"):
        if not isinstance(data.setdefault(k, {}), dict):
            raise AlatError(T("Berkas ini bukan paket alat."))
    data["ikon"] = {str(k): potongan(v) for k, v in data["ikon"].items()}
    ids = set()
    for i, a in enumerate(data["alat"], 1):
        salah = periksa(a, data["ikon"]) or (T("kodenya dipakai dua kali") if a["id"] in ids else None)
        if salah:
            raise AlatError(T("Alat ke-{0} ({1}): {2}", i, str(a.get("id", "?")) if isinstance(a, dict) else "?", salah))
        ids.add(a["id"])
    return Paket(data, milik)


def periksa(a, ikon=()) -> str | None:
    """Kekurangan bentuk satu alat, atau None. Ikon yang berupa SVG utuh sekaligus dibersihkan."""
    if not isinstance(a, dict) or not isinstance(a.get("id"), str) or not a["id"].strip():
        return T("kodenya kosong")
    n = a.get("nama")
    if not isinstance(n, dict) or not isinstance(n.get("id"), str) or not n["id"].strip() or not isinstance(n.get("en", ""), str):
        return T("namanya kosong")
    if not isinstance(a.get("industri"), list) or not a["industri"] or not all(isinstance(x, str) and x.strip() for x in a["industri"]):
        return T("industrinya kosong")
    if a.get("kelompok") not in KELOMPOK:
        return T("kelompok '{0}' tidak dikenal", str(a.get("kelompok", "")))
    if a.setdefault("jenis", "alat") not in JENIS:
        return T("jenis '{0}' tidak dikenal", str(a["jenis"]))
    for k in ("masuk", "keluar", "lct"):
        if not isinstance(a.setdefault(k, []), list) or not all(isinstance(x, str) for x in a[k]):
            return T("isian '{0}' tidak bisa dibaca", k)
    f = a.setdefault("fungsi", {"id": ""})
    if not isinstance(f, dict) or not all(isinstance(x, str) for x in f.values()) or not isinstance(a.setdefault("satuan", ""), str):
        return T("isian '{0}' tidak bisa dibaca", "fungsi")
    for e in a.setdefault("energi", []) if isinstance(a.get("energi", []), list) else [None]:
        angka = isinstance(e, dict) and [e[k] for k in ("nilai", "rendah", "tinggi") if k in e]
        if not angka or not all(type(x) in (int, float) and abs(x) < 1e12 for x in angka) or not all(isinstance(e.get(k, ""), str) for k in ("nama", "satuan", "sumber", "hal")):
            return T("rentang energinya tidak bisa dibaca")
    k = a.setdefault("ikon", "")
    if not isinstance(k, str):
        return T("ikonnya tidak bisa dibaca")
    if k.startswith("<"):
        a["ikon"] = bersihkan(k)
    elif k and ikon and k not in ikon and k not in _ikon_bawaan():
        return T("ikon '{0}' tidak ada di paket", k)
    return None


def _ikon_bawaan():
    return _bawaan.data["ikon"] if _bawaan else ()


# ---- Ikon -------------------------------------------------------------------

BENTUK = {"svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "defs", "linearGradient", "radialGradient", "stop", "clipPath", "title", "desc", "use", "symbol", "text", "tspan", "style", "mask"}
SIFAT = {"d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "fx", "fy", "width", "height", "points", "viewBox", "transform", "class", "id", "style", "fill", "stroke", "opacity", "offset",
         "fill-rule", "clip-rule", "fill-opacity", "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset", "stroke-opacity", "stop-color", "stop-opacity",
         "gradientUnits", "gradientTransform", "clip-path", "clipPathUnits", "mask", "maskUnits", "href", "font-size", "font-family", "font-weight", "text-anchor", "preserveAspectRatio", "vector-effect", "display", "visibility", "color"}
BATAS = 200_000


def _aman(text) -> bool:
    """Tidak ada alamat luar atau skrip; url(#...) di dalam berkas yang sama boleh."""
    t = re.sub(r"\s|/\*.*?\*/|\\", "", text, flags=re.S).casefold()
    return not re.search(r"@import|javascript:|expression\(|data:|https?:|//", t) and not re.search(r"url\((?!['\"]?#)", t)


def bersihkan(text: str) -> str:
    """SVG yang hanya berisi bentuk gambar. Yang bukan SVG ditolak; yang tidak dikenal dibuang."""
    if len(text) > BATAS:
        raise AlatError(T("Ikonnya terlalu besar. Paling besar 200 kB."))
    text = re.sub(r"^\ufeff|<\?xml.*?\?>|<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<!DOCTYPE[^>\[]*>", "", text, flags=re.I)
    if re.search(r"<!(DOCTYPE|ENTITY)", text, re.I):     # entitas bisa mengembang tanpa batas
        raise AlatError(T("Berkas ini bukan ikon SVG yang bisa dipakai."))
    try:
        root = ET.fromstring(text.strip())
    except ET.ParseError:
        raise AlatError(T("Berkas ini bukan ikon SVG yang bisa dipakai.")) from None
    if root.tag.rpartition("}")[2] != "svg":
        raise AlatError(T("Berkas ini bukan ikon SVG yang bisa dipakai."))
    out = _salin(root)
    if not out.get("viewBox"):
        w, h = (re.match(r"\s*(\d+(?:\.\d+)?)", root.get(k, "")) for k in ("width", "height"))
        if not w or not h or not float(w[1]) or not float(h[1]):
            raise AlatError(T("Ikon SVG ini tidak menyebut ukurannya (viewBox)."))
        out.set("viewBox", f"0 0 {w[1]} {h[1]}")
    for k in ("width", "height"):
        out.attrib.pop(k, None)
    if not any(e.tag.rpartition("}")[2] in ("path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "text", "use") for e in out.iter()):
        raise AlatError(T("Ikon SVG ini tidak berisi gambar."))
    out.set("xmlns", SVG)
    return ET.tostring(out, encoding="unicode")


def _salin(e, dalam=0):
    if dalam > 60:
        raise AlatError(T("Berkas ini bukan ikon SVG yang bisa dipakai."))
    tag = e.tag.rpartition("}")[2]
    new = ET.Element(tag)
    for k, v in e.attrib.items():
        k = k.rpartition("}")[2]
        if k in SIFAT and _aman(v) and (k != "href" or v.startswith("#")):
            new.set(k, v)
    if tag == "style":
        if e.text and _aman(e.text) and "<" not in e.text:
            new.text = e.text
        return new
    if tag in ("text", "tspan", "title", "desc"):
        new.text = e.text
    for c in e:
        if isinstance(c.tag, str) and c.tag.rpartition("}")[2] in BENTUK and (c.tag.startswith("{" + SVG) or not c.tag.startswith("{")):
            new.append(_salin(c, dalam + 1))
    return new


def potongan(text) -> str:
    """Ikon paket: potongan SVG yang langsung digambar di halaman, jadi hanya bentuk dasar yang boleh ada."""
    if not isinstance(text, str) or len(text) > BATAS:
        raise AlatError(T("ikonnya tidak bisa dibaca"))
    try:
        root = _salin(ET.fromstring(f'<svg xmlns="{SVG}">{text}</svg>'))
    except ET.ParseError:
        raise AlatError(T("ikonnya tidak bisa dibaca")) from None
    out = []
    for e in root.iter():
        tag = e.tag.rpartition("}")[2]
        if tag in ("path", "circle", "ellipse", "rect", "line", "polyline", "polygon"):
            isi = "".join(f' {k}="{_kutip(v)}"' for k, v in e.attrib.items() if k in ("d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "width", "height", "points", "transform", "class"))
            out.append(f"<{tag}{isi}/>")
    if not out:
        raise AlatError(T("ikonnya tidak bisa dibaca"))
    return "".join(out)


@lru_cache(maxsize=500)
def ikon_aman(text) -> str:
    """Ikon dari berkas proyek, yang bisa saja dibuat orang lain. Yang tidak bisa dibaca diganti ikon umum."""
    try:
        return bersihkan(text) if text.lstrip().startswith("<svg") else potongan(text)
    except (AlatError, AttributeError):
        return bawaan().data["ikon"]["unit"]


def _kutip(v) -> str:
    return v.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


# ---- LCT yang cocok (T2-5) --------------------------------------------------

def lct_cocok(a: dict, paket) -> list:
    """[(paket, teknologi)] yang bisa diterapkan pada alat ini. `lct` alat berisi pola kode, atau "proses:<nama>" untuk semua LCT di proses itu."""
    out = []
    for p, t in paket:
        dari = [x for x in a.get("lct", ()) if (t["proses"] == x[7:] and _seindustri(a, t) if x.startswith("proses:") else p.milik == "divo" and fnmatch.fnmatchcase(t["id"], x))]
        if dari:
            out.append((min(a["lct"].index(x) for x in dari), p, t))
    return [(p, t) for _, p, t in sorted(out, key=lambda x: x[0])]


def _seindustri(a, t) -> bool:
    return UMUM in a["industri"] or bool({*a["industri"], "utilitas umum"} & set(t["industri"]))


__all__ = ["AlatError", "FILE", "JENIS", "KELOMPOK", "Paket", "UMUM", "baca", "bawaan", "bersihkan", "lct_cocok", "nomor", "periksa", "potongan"]
