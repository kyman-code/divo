"""Satuan (D-04): membaca tulisan satuan dan menghitung faktor konversinya.

Faktor disimpan sebagai pecahan tepat, sehingga konversi antarsatuan yang setara tidak mengubah angka.
Contoh tulisan: "USD/t", "ribu USD/kt", "GJ/t klinker", "t CO2/GJ", "MWh/t", "%", "USD/(t/tahun)".
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction as Fr

from .bahasa import J, T, Unit
from .gases import LABEL as _GAS

SCALE = {"ribu": 10**3, "juta": 10**6, "miliar": 10**9, "triliun": 10**12, "thousand": 10**3, "million": 10**6, "billion": 10**9, "trillion": 10**12}
CAL = Fr("4.1868")                      # J, kalori tabel uap internasional
BTU = Fr("1055.05585262")               # J
_SI = {"": 1, "k": 10**3, "M": 10**6, "G": 10**9, "T": 10**12, "P": 10**15, "E": 10**18}

UNITS = {
    **{f"{p}J": ("energi", Fr(f)) for p, f in _SI.items()},
    **{f"{p}Wh": ("energi", Fr(f) * 3600) for p, f in _SI.items() if p not in "PE" or not p},
    **{f"{p}cal": ("energi", CAL * _SI[p]) for p in ("k", "M", "G")},
    "BTU": ("energi", BTU), "MMBTU": ("energi", BTU * 10**6),
    "toe": ("energi", CAL * 10**10), "ktoe": ("energi", CAL * 10**13), "Mtoe": ("energi", CAL * 10**16),
    "g": ("massa", Fr(1, 1000)), "kg": ("massa", Fr(1)), "t": ("massa", Fr(1000)), "ton": ("massa", Fr(1000)),
    "ston": ("massa", Fr("907.18474")), "kt": ("massa", Fr(10**6)), "Mt": ("massa", Fr(10**9)), "Gt": ("massa", Fr(10**12)),
    "L": ("volume", Fr(1, 1000)), "liter": ("volume", Fr(1, 1000)), "kL": ("volume", Fr(1)), "m3": ("volume", Fr(1)),
    "Nm3": ("volume", Fr(1)),
    **{f"{p}W": ("daya", Fr(_SI[p])) for p in ("k", "M", "G")},
    **{f"{p}VA": ("daya", Fr(_SI[p])) for p in ("k", "M")},                      # daya tersambung PLN; faktor dayanya ikut di faktor beban
    "m2": ("luas", Fr(1)), "ha": ("luas", Fr(10**4)), "km2": ("luas", Fr(10**6)),
    "unit": ("jumlah", Fr(1)),
}
UNITS |= {"Wh": ("energi", Fr(3600))}
_LOWER = {}
for _k in UNITS:
    _LOWER.setdefault(_k.lower(), []).append(_k)
_AMBIGUOUS = {"mt", "mj", "mwh", "mw", "gt", "pj"}      # huruf besar-kecilnya mengubah arti atau sering tertukar
YEAR = {"tahun", "thn", "th", "year", "years", "yr"}
MONTH = {"bulan", "bln", "month", "months"}
LABELS = {"co2": "CO2", **_GAS}          # label yang menyebut gas, ditulis seperti namanya
HOURS = Fr(8760)                        # jam per tahun, untuk tingkat operasi pembangkit


class UnitError(ValueError):
    pass


@dataclass(frozen=True)
class Part:
    dim: str
    factor: Fr
    label: str              # keterangan setelah satuan, misalnya "klinker" atau "CO2"
    power: int              # 1 di atas garis bagi, -1 di bawahnya
    text: str = ""


def parse(text: str, currencies: dict | None = None) -> tuple:
    """(bagian-bagian, pengali). `currencies` = {kode: nilai satu satuan dalam mata uang proyek}."""
    parts, factor = [], Fr(1)
    clean = str(text or "").replace("₂", "2").replace("³", "3").replace("²", "2").replace("(", "").replace(")", "").strip()
    if not clean or clean.lower() in ("fraksi", "-", "1"):
        return (), Fr(1)
    for i, piece in enumerate(clean.split("/")):
        power, words = (1 if i == 0 else -1), piece.split()
        if not words:
            raise UnitError(T("Satuan '{0}' tidak lengkap di sekitar garis miring.", text))
        scale = Fr(1)
        while words and words[0].lower() in SCALE:
            scale *= SCALE[words.pop(0).lower()]
        if not words:
            raise UnitError(T("Satuan '{0}' hanya berisi pengali tanpa satuan.", text))
        name, label = words[0], " ".join(words[1:]).casefold()
        tail = next((x for x in ("co2e", "co2", "ch4", "n2o") if name.lower().endswith(x) and len(name) > len(x)), "")
        if tail:                                         # "tCO2", "kgCH4"
            name, label = name[:-len(tail)], tail
        if label == "co2e":                              # satuan setara CO2 ditulis sama saja
            label = "co2"
        if name.lower() in YEAR:
            continue                                     # semua hitungan bersifat tahunan
        if name.lower() in MONTH:                        # per bulan menjadi per tahun
            factor *= (scale / 12) ** power
            continue
        if name == "%":
            factor *= (scale / 100) ** power
            continue
        if name == "1" or name.lower() == "fraksi":
            factor *= scale ** power
            continue
        dim, f = _lookup(name, currencies or {}, text)
        parts.append(Part(dim, scale * f, label, power, name))
    return tuple(parts), factor


def _lookup(name, currencies, text):
    if name.casefold() == "rp" and not any(c.casefold() == "rp" for c in currencies):      # tarif PLN ditulis dalam Rp
        name = "IDR"
    for code, rate in currencies.items():
        if name.casefold() == code.casefold():
            return "uang", rate if isinstance(rate, Fr) else Fr(str(rate))
    if name in UNITS:
        return UNITS[name]
    options = _LOWER.get(name.lower(), [])
    if len(options) == 1 and name.lower() not in _AMBIGUOUS:
        return UNITS[options[0]]
    hint = T(" Mungkin maksudnya {0}?", J(" / ", options)) if options else ""
    if not options and len(name) == 3 and name.isalpha() and name.isupper():
        hint = T(" Bila ini mata uang, isi dulu kursnya di lembar Mata uang.")
    raise UnitError(T("Satuan '{0}' dalam '{1}' tidak dikenal.{2}", name, text, hint))


def dimension(text: str) -> str:
    """Dimensi satuan tunggal, misalnya "kt" -> "massa"."""
    parts, _ = parse(text)
    if len(parts) != 1 or parts[0].power != 1:
        raise UnitError(T("'{0}' harus berupa satu satuan, misalnya t, GJ, atau MWh.", text))
    return parts[0].dim


@dataclass(frozen=True)
class Slot:
    """Satu bagian dari satuan yang diminta model. `heat` = (dimensi, J per satuan dasar) dari nilai kalor aliran."""
    unit: str
    power: int = 1
    label: str = ""
    heat: tuple | None = None


def factor(text: str, target: list, currencies: dict | None = None) -> Fr:
    """Pengali untuk mengubah angka bersatuan `text` menjadi satuan `target` (daftar Slot)."""
    given, k = parse(text, currencies)
    want = Unit("/".join(_show(target)))
    if not target:
        if given:
            raise UnitError(T("Satuan '{0}' tidak cocok. Isi persen (%) atau pecahan.", text))
        return k
    slots = []
    for s in target:
        (p,), f = parse(s.unit, currencies)
        slots.append((s, p, f))
    if not given:                                        # rasio sejenis boleh ditulis sebagai persen atau pecahan
        kinds = {p.dim for _, p, _ in slots}
        if len(slots) == 2 and len(kinds) == 1 and str(text or "").strip():
            for s, p, _ in slots:
                k /= p.factor ** s.power
            return k
        if not str(text or "").strip():
            raise UnitError(T("Satuan belum diisi. Contoh yang cocok: {0}.", want))
        raise UnitError(T("Satuan '{0}' tidak cocok. Contoh yang cocok: {1}.", text, want))
    left = list(given)
    for s, p, _ in slots:
        found = next((g for g in left if g.power == s.power and g.dim == p.dim), None)
        bridge = Fr(1)
        if found is None and s.heat is not None:         # massa atau volume bahan bakar ke energi, dan sebaliknya
            dim, joule = s.heat
            pair = {("energi", dim): joule, (dim, "energi"): 1 / joule}
            for g in left:
                if g.power == s.power and (p.dim, g.dim) in pair:
                    found, bridge = g, pair[(p.dim, g.dim)]
                    break
        if found is None:
            hint = ""
            if any(g.power == s.power and {g.dim, p.dim} in ({"energi", "massa"}, {"energi", "volume"}) for g in left) \
                    and s.heat is None and s.label not in LABELS:
                hint = T(" Isi nilai kalor alirannya bila ingin memakai satuan itu.")
            raise UnitError(T("Satuan '{0}' tidak cocok. Contoh yang cocok: {1}.{2}", text, want, hint))
        if found.label and s.label != found.label and not (found.label == "co2" and s.label == "co2"):
            raise UnitError(T("Satuan '{0}' menyebut '{1}', padahal yang diminta {2}. Contoh yang cocok: {3}.", text, found.label if found.label == 'co2' else LABELS.get(found.label, found.label), LABELS.get(s.label) or s.label or s.unit, want))
        k *= (found.factor * bridge / p.factor) ** s.power
        left.remove(found)
    if left:
        raise UnitError(T("Satuan '{0}' tidak cocok. Contoh yang cocok: {1}.", text, want))
    return k


def _show(target):
    for s in target:
        name = LABELS.get(s.label, "")
        yield s.unit + (f" {name}" if name and name not in s.unit else "")


def show(target: list) -> str:
    """Tulisan satuan yang diminta, misalnya "ribu USD/kt". Untuk pecahan: "%"."""
    return "/".join(_show(target)) if target else "%"


def heat_value(value: float, text: str) -> tuple:
    """Nilai kalor menjadi (dimensi, J per kg atau per m3)."""
    parts, k = parse(text)
    if len(parts) == 2 and parts[0].dim == "energi" and parts[0].power == 1 and parts[1].dim in ("massa", "volume"):
        return parts[1].dim, Fr(value) * k * parts[0].factor / parts[1].factor
    raise UnitError(T("Satuan nilai kalor '{0}' tidak cocok. Contoh yang cocok: GJ/t, kcal/kg, atau MJ/m3.", text))
