"""Data gambar RES, Reference Energy System (T10-5): dari sumber, pemasok, energi final, sampai permintaan dan produk.

Semuanya disusun dari data yang berlaku di satu skenario. Bila skenarionya sudah dihitung, setiap garis membawa
besar alirannya, sehingga tebalnya bisa mengikuti hasil. Letak kotaknya ditata di layar (web/res.js).
"""
from __future__ import annotations

import re
from collections import defaultdict

from ..analysis import ENERGY, model
from ..bahasa import T, Unit
from ..book import SUPPLY_SIDE, Book
from ..model import PURCHASE
from ..schema import FLOW, SUPPLIER, SUPPLIER_TYPES, TECH, Addr
from . import objects

NATURE = ((r"plts|surya|solar|\bpv\b|photovolt", T("Matahari")), (r"angin|bayu|wind|pltb", T("Angin")), (r"plta|pltmh|hidro|hydro", T("Air")), (r"panas bumi|geotherm|pltp", T("Panas bumi")))


def _electric(f) -> bool:
    return bool(re.search(r"listrik|electric|power", f.name, re.I)) or f.unit.casefold().endswith("wh")


def _source(name) -> str:
    return next((word for pattern, word in NATURE if re.search(pattern, name, re.I)), T("Sumber lain"))


def build(b: Book, scenario: str, links: tuple, run=None, year=None, detail="proses") -> dict:
    """`links`: (pemakaian, hasil) setiap teknologi, sama dengan yang dipakai diagram proses."""
    uses, makes = links
    m = model(run) if run else None
    if m:
        year = m.year(year)
    amount = _amounts(m, year) if m else {}
    price = lambda name: b.find(scenario, Addr(FLOW, name, "harga"))[0] is not None
    energy = [f for f in b.flows if b.side(FLOW, f.name) == SUPPLY_SIDE]
    inside, shown = {f.name for f in energy}, {f.name for f in b.flows if f.kind != "bahan"} | {f.name for f in energy}
    supply, demand = [t for t in b.techs if t.supply], [t for t in b.techs if not t.supply]
    nodes, lines = {}, {}
    free = lambda kind, name: not b.planned(scenario, kind, name)

    def node(id_, name, kind, k="", sub="", side="pasokan", choice=False):
        nodes.setdefault(id_, dict(id=id_, n=name, kind=kind, k=k, sub=sub, side=side, free=choice))
        return id_

    def line(a, c, flow, keys, dash=False):
        """Satu garis; `keys` menunjuk angka hasil yang dijumlahkan ke garis itu."""
        x = lines.setdefault((a, c, flow), dict(a=a, b=c, flow=flow, unit=Unit(b.flow(flow).unit), dash=dash, amount=0.0 if m else None))
        if m:
            x["amount"] += sum(amount.get(key, 0.0) for key in keys)

    used = {f for t in b.techs for f in uses[t.name]} | {f for t in b.techs for f in makes[t.name]}
    for f in energy:
        others = [s for s in b.suppliers if s.flow == f.name]
        own = [t for t in supply if t.output == f.name]
        if f.name not in used and not others and not own:
            continue
        me = "f:" + f.name
        alone = price(f.name) and not others and not own       # hanya "Beli": cukup satu kotak
        node(me, f.name, "energi", objects.key(FLOW, f.name), T("dibeli") if alone and f.kind == "energi" else "", choice=alone and free(FLOW, f.name))
        if alone:
            continue
        outside = T("Jaringan listrik") if _electric(f) else T("Pasar")
        if price(f.name):
            here = node(f"beli:{f.name}", T("Beli {0}", f.name), "beli", f"beli:{f.name}", choice=free(FLOW, f.name))
            line(node(f"asal:{outside.key}", outside, "sumber", f"beli:{f.name}"), here, f.name, [("beli", f.name, PURCHASE)])
            line(here, me, f.name, [("beli", f.name, PURCHASE)])
        for s in others:
            here = node("s:" + s.name, s.name, s.kind, objects.key(SUPPLIER, s.name), SUPPLIER_TYPES[s.kind][0], choice=free(SUPPLIER, s.name))
            if s.kind != "rec":
                line(node(f"asal:{outside.key}", outside, "sumber", objects.key(FLOW, f.name)), here, f.name, [("beli", f.name, s.name)])
            line(here, me, f.name, [("beli", f.name, s.name)], dash=s.kind == "rec")
    for t in supply:
        here = node("t:" + t.name, t.name, "teknologi", objects.key(TECH, t.name), choice=free(TECH, t.name))
        for f in [f for f in uses[t.name] if f in shown]:
            if f not in inside:
                node("f:" + f, f, b.flow(f).kind, objects.key(FLOW, f), side="permintaan")
            line("f:" + f, here, f, [("pakai", t.name, f)])
        if not uses[t.name]:
            word = _source(t.name)
            line(node(f"asal:{word.key}", word, "sumber", objects.key(TECH, t.name)), here, t.output, [("hasil", t.name, t.output)])
        for f in [f for f in makes[t.name] if f in shown]:
            if f not in inside:
                node("f:" + f, f, b.flow(f).kind, objects.key(FLOW, f), side="permintaan")
            line(here, "f:" + f, f, [("hasil", t.name, f)])
    for t in demand:
        one = detail == "teknologi"
        here = node(("t:" + t.name) if one else "p:" + t.process, t.name if one else t.process or T("(tanpa proses)"), "teknologi" if one else "proses",
                    objects.key(TECH, t.name) if one else f"proses:{t.process}", side="permintaan", choice=free(TECH, t.name))
        for way, names in (("pakai", uses[t.name]), ("hasil", makes[t.name])):
            for f in [f for f in names if f in shown]:
                if "f:" + f not in nodes:
                    node("f:" + f, f, b.flow(f).kind, objects.key(FLOW, f), side="pasokan" if f in inside else "permintaan")
                ends = ("f:" + f, here) if way == "pakai" else (here, "f:" + f)
                line(*ends, f, [(way, t.name, f)])
    out = [_sized(m, x) for x in lines.values()]
    linked = {x["a"] for x in out} | {x["b"] for x in out}
    into = defaultdict(float)
    for x in out:
        if x["amount"] is not None and not x["dash"]:
            into[x["b"]] += x["amount"]
            into[x["a"], "keluar"] += x["amount"]
    for n in nodes.values():                             # angka di kotak aliran: yang masuk, atau yang keluar bila tidak ada yang masuk
        if m and n["id"].startswith("f:"):
            n["amount"], n["unit"] = into.get(n["id"]) or into.get((n["id"], "keluar"), 0.0), Unit(b.flow(n["id"][2:]).unit)
    # Ujung hasil hanya boleh menyebut yang ada; sisanya ditulis di bawah gambar
    loose = [dict(n=f.name, kind=f.kind, k=objects.key(FLOW, f.name)) for f in energy if "f:" + f.name not in linked]
    return dict(nodes=[n for n in nodes.values() if n["id"] in linked], links=out, loose=loose, unit=ENERGY, year=year if m else None, years=m.years if m else [], detail=detail,
                letak=b.layouts.get(f"res:{detail}"), rec=any(n["kind"] == "rec" for n in nodes.values()))


def _sized(m, x) -> dict:
    """Besar aliran dalam TJ, supaya listrik dan bahan bakar bisa dibandingkan tebalnya. Bukan energi: None."""
    k = m.to(x["flow"], ENERGY) if m and m.book.flow(x["flow"]) else None
    return x | dict(v=None if k is None or x["amount"] is None else x["amount"] * k)


def _amounts(m, year) -> dict:
    out = defaultdict(float)
    for r in m.rows("aliran_teknologi", year):
        out[r["arah"], r["teknologi"], r["aliran"]] += r["jumlah"]
    for r in m.purchases(year):
        out["beli", r["aliran"], r["pemasok"]] += r["jumlah"]
    trace = {f.name: m.trace(f.name) for f in m.book.flows}
    return {key: v if v > trace.get(key[2] if key[0] != "beli" else key[1], 0.0) else 0.0 for key, v in out.items()}
