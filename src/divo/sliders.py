"""v1.3 tahap 3: penggeser parameter (D3-3, D3-4).

Menggeser berarti menulis angka yang diubah ke skenario di salinan proyek, lalu menghitungnya. "Simpan ke skenario"
menulis hal yang sama persis ke proyek. Jadi hasil yang tampil saat digeser selalu sama dengan hasil sesudah disimpan.
Tahun historis selalu dibaca dari Data dasar, sehingga tidak ikut berubah.
"""
from __future__ import annotations

from types import SimpleNamespace

from . import analysis, plants, sensitivity
from .bahasa import T
from .book import View
from .gases import co2e_unit
from .schema import FLOW, PROJECT, SUPPLIER, TECH, Addr
from .store import calculate, clone

MOST = 6                                             # penggeser paling banyak sekaligus
# (bawah, atas, langkah, satuan). "%" perubahan dari angka proyek; "poin" tambahan tingkat diskonto
RANGE = {"karbon": (-100, 200, 5, "%"), "karbon_baru": (0, 200, 5, "USD/t CO2"), "harga": (-50, 100, 5, "%"),
         "produksi": (-50, 50, 5, "%"), "investasi": (-50, 50, 5, "%"), "diskonto": (-5, 5, 0.5, "poin")}


class SliderError(ValueError):
    """Penggeser tidak bisa dipakai."""


def sliders(b, scenario) -> list:
    """Angka kunci yang bisa digeser di satu skenario."""
    out = []
    for x in sensitivity.items(b, scenario):
        if x.kind in RANGE:
            low, high, step, unit = RANGE[x.kind]
            out.append(dict(key=x.key, kind=x.kind, target=x.target, label=x.label, low=low, high=high, step=step, unit=unit))
    if not any(x["kind"] == "karbon" for x in out):     # persen dari nol tetap nol, jadi harganya diisi langsung
        low, high, step, unit = RANGE["karbon_baru"]
        out.append(dict(key="karbon_baru", kind="karbon_baru", target="", label=T("Harga karbon"), low=low, high=high, step=step, unit=unit))
    order = ("karbon", "karbon_baru", "diskonto", "harga", "produksi", "investasi")
    return sorted(out, key=lambda x: order.index(x["kind"]))


def usual(have: list) -> list:
    """Penggeser yang dipasang pertama kali: harga karbon, diskonto, beberapa harga, dan produksi."""
    pick = [x["key"] for x in have if x["kind"] in ("karbon", "karbon_baru", "diskonto")]
    prices = [x["key"] for x in have if x["kind"] == "harga"]
    made = [x["key"] for x in have if x["kind"] == "produksi"]
    pick += prices[:MOST - len(pick) - min(1, len(made))]
    return pick + made[:MOST - len(pick)]


def _checked(b, scenario, values: dict) -> list:
    """[(penggeser, nilai)] yang benar-benar digeser."""
    if b.scenario(scenario) is None:
        raise SliderError(T("Skenario '{0}' tidak ada.", scenario))
    have = {x["key"]: x for x in sliders(b, scenario)}
    out = []
    for key, v in values.items():
        x = have.get(key)
        if x is None:
            raise SliderError(T("Angka '{0}' tidak ada di skenario ini.", key))
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
            raise SliderError(T("{0}: nilainya harus angka.", x["label"]))
        if not x["low"] <= v <= x["high"]:
            raise SliderError(T("{0}: nilainya di luar rentang penggeser.", x["label"]))
        if v:
            out.append((x, float(v)))
    if len(out) > MOST:
        raise SliderError(T("Paling banyak {0} angka digeser sekaligus.", MOST))
    return out


def move(b, scenario, values: dict) -> int:
    """Menulis angka yang digeser ke `scenario` di `b`. Mengembalikan jumlah angka yang ditulis."""
    chosen = _checked(b, scenario, values)
    # Semua dibaca dulu, baru ditulis: rumus tidak terkena dua kali. Pada banyak pabrik, setiap pabrik dari angkanya sendiri
    planned = {name: _writes(b.for_plant(name), scenario, chosen) for name in b.plants} if b.plants else {"": _writes(b, scenario, chosen)}
    for name, writes in planned.items():
        with plants.editing(b, name):
            for addr, value, unit, source, note in writes:
                b.set(addr, value, unit=unit, source=source, note=str(note), scenario=scenario)
    return len({w[0] for writes in planned.values() for w in writes})


def _writes(b, scenario, chosen) -> list:
    view, writes = View(b, scenario), []

    def scaled(addr, factor, note):
        v, _ = b.find(scenario, addr)
        if v is None or v.way == "kosong":
            return
        series = view.series(addr)
        if series is None or not any(series.values()):           # nol dikali apa pun tetap nol, jadi tidak ditulis
            return
        k = float(b.factor(addr, v))
        if v.way == "tetap":
            value = v.number * factor
        else:
            value = {y: x / k * factor for y, x in series.items() if y >= b.start_year and x is not None}
        writes.append((addr, value, v.unit, v.source, note))

    def number(addr, value, unit, note):
        v, _ = b.find(scenario, addr)
        writes.append((addr, value, unit, v.source if v else "", note))

    for x, d in chosen:
        kind, name = x["kind"], x["target"]
        note = T("Diubah lewat penggeser ({0})", f"{d:+g} {x['unit']}" if kind != "karbon_baru" else f"{d:g} {x['unit']}")
        f = 1 + d / 100
        if kind == "karbon":
            scaled(Addr(PROJECT, "", "harga karbon"), f, note)
        elif kind == "karbon_baru":
            number(Addr(PROJECT, "", "harga karbon"), d, x["unit"], note)
        elif kind == "harga":
            for owner, who in ((FLOW, name), *((SUPPLIER, s.name) for s in b.suppliers if s.flow == name)):
                for var in ("harga", "biaya beban"):
                    scaled(Addr(owner, who, var), f, note)
        elif kind == "produksi":
            scaled(Addr(FLOW, name, "permintaan"), f, note)
        elif kind == "investasi":
            for var in ("investasi", "investasi pemasangan", "investasi infrastruktur"):
                scaled(Addr(TECH, name, var), f, note)
            for source in view.items(TECH, name, "biaya retrofit"):
                scaled(Addr(TECH, name, "biaya retrofit", source), f, note)
        elif kind == "diskonto":
            for addr in (Addr(PROJECT, "", "diskonto sosial"), *(Addr(TECH, t.name, "tingkat diskonto") for t in b.techs)):
                number(addr, max(0.0, 100 * view.scalar(addr) + d), "%", note)

    return writes


# ---- Menghitung -------------------------------------------------------------

def _figures(r) -> dict:
    """Ukuran ringkas satu hasil."""
    m = SimpleNamespace(tables=r.tables, p=r.project, years=[row["tahun"] for row in r.tables["biaya"]])
    t = analysis.sums(m, r.project.social_discount)
    total = t["investasi"] + t["operasi"] + t["energi_bahan"] + t["karbon"] + t["pajak_energi"] - t["subsidi"]
    yearly = [row.get("scope1_co2e", row["scope1"]) + row["scope2"] for row in r.tables["emisi_total"]]
    return dict(biaya=total, emisi=t["scope1"] + t["scope2"], tahun=[row["tahun"] for row in r.tables["emisi_total"]], deret=yearly, melanggar=bool(r.violations))


def measure(b, scenario) -> dict:
    """Hasil skenario apa adanya, sebagai pembanding penggeser."""
    r, _ = calculate(b, scenario)
    return _figures(r) | dict(pilihan=sensitivity._choices(r))


def compare(b, scenario, values: dict, base: dict) -> tuple:
    """(angka ringkas, Book yang sudah digeser, Run). `base` dari `measure`."""
    new = clone(b)
    move(new, scenario, values)
    r, run = calculate(new, scenario)
    now = _figures(r)
    units_ = dict(uang=b.money, emisi=co2e_unit(b.emission_unit) if b.co2e() else b.emission_unit)
    out = dict(satuan=units_, skenario=scenario, tahun=now["tahun"], emisi=now["deret"], emisi_asal=base["deret"],
               angka=dict(biaya=now["biaya"], emisi=now["emisi"]), asal=dict(biaya=base["biaya"], emisi=base["emisi"]),
               berubah=sensitivity._changed(base["pilihan"], sensitivity._choices(r)), melanggar=now["melanggar"])
    return out, new, run
