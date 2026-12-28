"""Variabel buatan sendiri (U-07): rumus dari angka hasil, misalnya [Emisi Scope 1] / [Produksi Semen].

Dihitung sesudah perhitungan selesai dan tidak pernah dibaca mesin hitung, jadi tidak bisa mengubah hasil.
"""
from __future__ import annotations

import re

from .bahasa import T
from .book import BASE, Book, View
from .schema import ASSUMPTION, FLOW, SUPPLIER, TECH
from .series import SeriesError, _eval, compile_formula, formula_names

WORDS = {FLOW: ("Pemakaian", "Pembelian", "Produksi", "Permintaan"), TECH: ("Aktivitas", "Kapasitas", "Kapasitas baru", "Kapasitas pensiun"), ASSUMPTION: ("Asumsi",), SUPPLIER: ("Pembelian dari",)}
_SUPPLY = {"Emisi Scope 2 berbasis pasar": "scope2_pasar", "Biaya beban": "beban_daya", "Biaya REC": "rec"}      # setelah modul Pasokan dipakai
_EMISSION = {"Emisi Scope 1": "scope1", "Emisi Scope 2": "scope2", "CO2 proses": "co2_proses", "CO2 pembakaran": "co2_energi",
             "CO2 biogenik": "co2_biogenik", "CO2 ditangkap": "ditangkap"}
_WIDE = "Emisi Scope 1 CO2e"      # hanya bila cakupan gas proyek CO2e
_COST = {"Biaya sistem": "biaya_sistem", "Investasi": "investasi", "Cicilan investasi": "cicilan_semua", "Biaya operasi": "operasi",
         "Biaya energi dan bahan": "energi_bahan", "Harga karbon dibayar": "pajak_karbon", "Pajak energi": "pajak_energi",
         "Subsidi investasi": "subsidi_investasi", "Subsidi operasi": "subsidi_operasi", "Biaya operasi tetap": "operasi_tetap",
         "Biaya pembongkaran": "pembongkaran", "Nilai sisa aset": "nilai_sisa"}


def names(b: Book) -> dict:
    """{nama: satuan} semua angka yang boleh disebut di rumus, menurut data sekarang."""
    out = {**{n: b.emission_unit for n in _EMISSION}, **{n: b.money for n in _COST}}
    if b.co2e():
        out[_WIDE] = b.emission_unit
    out |= {f"{w} {f.name}": f.unit for f in b.flows for w in WORDS[FLOW]}
    unit = {f.name: f.unit for f in b.flows}
    if b.supply_used():
        out |= {n: b.emission_unit if n.startswith("Emisi") else b.money for n in _SUPPLY} | {f"Pembelian dari {s.name}": unit.get(s.flow, "") for s in b.suppliers}
    out |= {f"{w} {t.name}": unit.get(t.output, "") if w == "Aktivitas" else t.capacity_unit or unit.get(t.output, "") for t in b.techs for w in WORDS[TECH]}
    for cells in b.cells.values():
        for a, v in cells.items():
            if a.kind == ASSUMPTION:
                out.setdefault(f"Asumsi {a.name}", v.unit)
    return out


class Reader:
    """Nilai semua nama di satu hasil. `variables` dari proyek yang sekarang, angkanya dari hasil yang tersimpan."""

    def __init__(self, m, variables):
        self.m, self.vars, self.busy, self.done = m, {v.name: v for v in variables}, [], {}
        self.unit = names(m.book) | {v.name: v.unit for v in variables}
        self._view = None

    def series(self, name) -> dict:
        if name not in self.done:
            self.done[name] = self._own(name) if name in self.vars else self._read(name)
        return self.done[name]

    def _own(self, name):
        if name in self.busy:
            raise SeriesError(T("Variabel '{0}' memakai dirinya sendiri lewat rumus.", name))
        if not self.vars[name].formula.strip():
            raise SeriesError(T("Rumus variabel '{0}' belum diisi.", name))
        self.busy.append(name)
        try:
            tree, out = compile_formula(self.vars[name].formula), {}
            parts = {n: self.series(n) for n in formula_names(self.vars[name].formula)}
            for y in self.m.years:
                if any(s.get(y) is None for s in parts.values()):
                    out[y] = None
                    continue
                try:
                    out[y] = _eval(tree, y, lambda n, year: parts[n][year])
                except SeriesError:                      # misalnya pembaginya nol di tahun itu: dikosongkan, bukan digagalkan
                    out[y] = None
            return out
        finally:
            self.busy.pop()

    def _read(self, name):
        t, out = self.m.tables, dict.fromkeys(self.m.years, 0.0)
        if name == _WIDE:                                # hasil tanpa gas lain: sama dengan CO2-nya
            return out | {r["tahun"]: r.get("scope1_co2e", r["scope1"]) for r in t["emisi_total"]}
        for cols, table in ((_EMISSION, "emisi_total"), (_COST, "biaya")):
            if name in cols:
                return out | {r["tahun"]: r.get(cols[name], 0.0) for r in t[table]}
        if name in _SUPPLY:
            col = _SUPPLY[name]
            return out | {r["tahun"]: r.get(col, r.get("scope2", 0.0) if col == "scope2_pasar" else 0.0) for r in t["emisi_total" if col == "scope2_pasar" else "biaya"]}
        if name.startswith("Pembelian dari ") and (k := name.removeprefix("Pembelian dari ")) in {s.name for s in self.m.book.suppliers}:
            for r in t.get("pembelian", ()):
                if r["pemasok"] == k:
                    out[r["tahun"]] += r["jumlah"]
            return out
        flows, techs = {f.name for f in self.m.book.flows}, {x.name for x in self.m.book.techs}
        for word, col in (("Pemakaian", "pakai"), ("Pembelian", "beli"), ("Produksi", "produksi"), ("Permintaan", "permintaan")):
            k = name.removeprefix(word + " ")
            if name.startswith(word + " ") and k in flows:
                return out | {r["tahun"]: r[col] for r in t["neraca"] if r["aliran"] == k}
        for word, table, col in (("Aktivitas", "aktivitas", "aktivitas"), ("Kapasitas baru", "pembangunan", "kapasitas"), ("Kapasitas pensiun", "pensiun", "kapasitas"), ("Kapasitas", "aktivitas", "kapasitas")):
            k = name.removeprefix(word + " ")
            if name.startswith(word + " ") and k in techs:
                for r in t.get(table, ()):
                    if r["teknologi"] == k:
                        out[r["tahun"]] += r[col]
                return out
        if name.startswith("Asumsi "):
            self._view = self._view or View(self.m.book, self.m.scenario)
            s = self._view.series((ASSUMPTION, name.removeprefix("Asumsi "), "nilai"))
            if s is not None:
                return {y: s.get(y) for y in self.m.years}
        raise SeriesError(T("[{0}] tidak dikenal. Pilih namanya dari daftar.", name))


def _own_words(e) -> str:
    """Pesan rumus data, dengan sebutan yang benar untuk rumus variabel sendiri."""
    x = str(e)
    swap = {"Rumus '{0}': tulis nama asumsi di dalam kurung siku, misalnya [{1}].": "Rumus '{0}': tulis nama variabel di dalam kurung siku, misalnya [{1}].",
            "Rumus '{0}' berisi hal yang tidak didukung. Pakai + - * / ^, kurung, min, max, tahun, dan [asumsi].": "Rumus '{0}' berisi hal yang tidak didukung. Pakai + - * / ^, kurung, min, max, tahun, dan [nama]."}
    return T(swap[x.key], *x.args) if getattr(x, "key", None) in swap else x


def check(b: Book, formula: str, name="") -> str | None:
    """Masalah sebuah rumus menurut data sekarang, atau None."""
    try:
        compile_formula(formula)
    except SeriesError as e:
        return _own_words(e)
    own = {v.name: v.formula for v in b.variables} | {name: formula}
    known, seen, todo = names(b), set(), [n for n in formula_names(formula)]
    while todo:
        n = todo.pop()
        if n == name:
            return T("Rumus ini memakai dirinya sendiri.")
        if n not in known and n not in own:
            return T("[{0}] tidak dikenal. Pilih namanya dari daftar.", n)
        if n in own and n not in seen:
            seen.add(n)
            todo += formula_names(own[n])
    return None


def renamed(b: Book, kind: str, old: str, new: str) -> None:
    """Rumus mengikuti nama baru. `kind` "" untuk variabel sendiri."""
    swap = {f"{w} {old}": f"{w} {new}" for w in WORDS.get(kind, ())} if kind else {old: new}
    for v in b.variables:
        v.formula = re.sub(r"\[([^\[\]]*)\]", lambda m: f"[{swap.get(m[1].strip(), m[1])}]", v.formula)


__all__ = ["BASE", "Reader", "check", "names", "renamed"]
