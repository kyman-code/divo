"""Layar Keuangan: pengaturan yang disimpan di proyek, angka untuk ditampilkan, dan penyalinan biaya modal (D5-8).

Perhitungannya ada di `divo.finance`; berkas Excelnya di `keuangan_xlsx.py`.
"""
from __future__ import annotations

import math
from copy import deepcopy

from .. import finance as fin
from ..bahasa import J, T, walk
from ..book import BASE
from ..model import DataError
from ..schema import SUPPLIER, TECH, Addr
from . import table
from .objects import EditError

SCENARIO = "skenario"


# ---- Bentuk yang disimpan -----------------------------------------------------

def _value(x):
    """Angka atau teks pendek yang diketik; yang lain dibuang."""
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return x if math.isfinite(x) else None
    if isinstance(x, str) and x.strip():
        return x.strip()[:50]
    return None


def _picked(raw, keys) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    return {k: v for k in keys if (v := _value(raw.get(k))) is not None}


def _names(raw) -> list:
    return list(dict.fromkeys(str(x)[:200] for x in raw if isinstance(x, str))) if isinstance(raw, list) else []


def tidy(raw) -> dict:
    """Menyimpan hanya isian yang dikenal. Kelengkapannya baru diperiksa saat dihitung, supaya bisa diisi sedikit demi sedikit."""
    raw = raw if isinstance(raw, dict) else {}
    out = {k: str(raw[k])[:200] for k in ("skenario", "acuan") if isinstance(raw.get(k), str) and raw[k]}
    out |= _picked(raw, ("inflasi",))
    if isinstance(tax := raw.get("pajak"), dict) and (tax.get("aktif") or _value(tax.get("tarif")) is not None):
        out["pajak"] = dict(aktif=bool(tax.get("aktif"))) | _picked(tax, ("tarif",))
    for key, keys in (("imbal", fin.PARTIES), ("guncangan", fin.RISKS)):
        if got := _picked(raw.get(key), keys):
            out[key] = got
    packages = []
    for p in (raw.get("paket") if isinstance(raw.get("paket"), list) else [])[:fin.MOST]:
        if not isinstance(p, dict):
            continue
        q = dict(nama=str(p.get("nama") or "").strip()[:100] or f"Paket {len(packages) + 1}", teknologi=_names(p.get("teknologi")), skema={})
        q |= _picked(p, ("porsi",))
        for kind in fin.SCHEMES:
            terms = (p.get("skema") if isinstance(p.get("skema"), dict) else {}).get(kind)
            if not isinstance(terms, dict):
                continue
            got = _picked(terms, ("porsi", *fin.FIELDS[kind], *(("satuan",) if kind == "ppa" else ())))
            if kind == "ppa" and (sellers := _names(terms.get("pemasok"))):
                got["pemasok"] = sellers
            q["skema"][kind] = got
        if isinstance(g := p.get("jaminan"), dict):
            q["jaminan"] = _picked(g, fin.FIELDS["jaminan"])
        if isinstance(who := p.get("tanggung"), dict) and (kept := {k: v for k, v in who.items() if k in fin.RISKS and v in fin.PARTIES}):
            q["tanggung"] = kept
        packages.append(q)
    if packages:
        out["paket"] = packages
    return out


def raw_config(isi: dict) -> dict:
    """Isian tersimpan dalam bentuk yang dibaca mesin: pembagian risiko menjadi satu peta menurut nama paket."""
    return isi | dict(tanggung={p["nama"]: p["tanggung"] for p in isi.get("paket", ()) if p.get("tanggung")})


def renamed(b, kind: str, old: str, new: str) -> None:
    isi = b.keuangan
    if not isi:
        return
    swap = lambda x: new if x == old else x
    if kind == SCENARIO:
        for key in ("skenario", "acuan"):
            if key in isi:
                isi[key] = swap(isi[key])
    for p in isi.get("paket", ()):
        if kind == TECH:
            p["teknologi"] = [swap(t) for t in p["teknologi"]]
        if kind == SUPPLIER and (s := p["skema"].get("ppa")) and "pemasok" in s:
            s["pemasok"] = [swap(x) for x in s["pemasok"]]


# ---- Angka untuk layar --------------------------------------------------------

def picked(session, isi, skenario=None, acuan=None) -> tuple:
    """(skenario, acuan) yang dipakai: yang diminta, yang tersimpan, lalu bawaan."""
    names = list(session.scenarios())
    base = next((x for x in (acuan, isi.get("acuan")) if x in names), names[0])
    done = [n for n in names if n != base and session.result(n)]
    other = next((x for x in (skenario, isi.get("skenario")) if x in names), None)
    return other or next(iter(done), names[min(1, len(names) - 1)]), base


def gather(session, skenario=None, acuan=None) -> tuple:
    """(isian, skenario, acuan, data). FinError bila belum bisa dihitung."""
    with session.lock:
        session._need()
        session.links_here()
        isi = deepcopy(session.book.keuangan)
        s, r = picked(session, isi, skenario, acuan)
        runs = [session.part(session.result(s), session.active()), session.part(session.result(r), session.active())]
    if s == r:
        raise fin.FinError(T("Skenario dan acuannya sama, jadi tidak ada selisih. Pilih dua skenario yang berbeda."))
    if missing := [n for n, run in zip((s, r), runs) if run is None]:
        raise fin.FinError(T("Skenario {0} belum dihitung. Tekan Hitung lebih dulu.", J(", ", missing)))
    try:
        d = fin.data(*runs)
    except DataError:
        raise fin.FinError(T("Hasil hitung yang lama tidak bisa dibaca lagi. Tekan Hitung.")) from None
    d.stale = [n for n in (s, r) if session.status(n) == "usang"]
    d.runs = runs
    return isi, s, r, d


def _definitions() -> dict:
    fields = lambda kind: [dict(kunci=k, label=label, wajib=required, bawaan=default) for k, (label, required, default) in fin.FIELDS[kind].items()]
    return dict(skema=[dict(kunci=k, nama=v, isian=fields(k)) for k, v in fin.SCHEMES.items()],
                jaminan=dict(nama=fin.GUARANTEE, isian=fields("jaminan")),
                risiko_def=[dict(kunci=k, nama=n, bawaan=v, satuan=u) for k, (n, v, u) in fin.RISKS.items()],
                pihak_def=[dict(kunci=k, nama=v) for k, v in fin.PARTY_NAMES.items()])


def view(session, skenario=None, acuan=None) -> dict:
    with session.lock:
        session._need()
        book = session.book
        isi = deepcopy(book.keuangan)
        s, r = picked(session, isi, skenario, acuan)
        out = dict(skenario=s, acuan=r, isi=isi, daftar=[dict(nama=n, status=session.status(n)) for n in session.scenarios()],
                   usang=[n for n in (s, r) if session.status(n) == "usang"], uang=book.money, imbal_bawaan=None,
                   teknologi=[], pemasok=[], galat=None, hasil=None, **_definitions())
    try:
        isi, s, r, d = gather(session, s, r)
    except fin.FinError as e:
        return out | dict(galat=e.args[0])
    unit = lambda flow: fin.default_unit(d, flow)
    total = sum(v for t in d.techs for v in d.capex[t].values() if v > 0)
    out["imbal_bawaan"] = 100 * d.social
    out["teknologi"] = [dict(nama=t, investasi=sum(v for v in d.capex[t].values() if v > 0),
                             porsi=100 * sum(v for v in d.capex[t].values() if v > 0) / total,
                             satuan=unit(d.energy[t]) if t in d.energy else None, aliran=d.energy.get(t)) for t in d.techs]
    out["pemasok"] = [dict(nama=n, aliran=d.supplier_flow[n], satuan=unit(d.supplier_flow[n])) for n in d.suppliers]
    try:
        cfg = fin.config(d, raw_config(isi))
        out["hasil"] = result(d, cfg)
    except fin.FinError as e:
        out["galat"] = e.args[0]
    return out


def result(d, cfg) -> dict:
    out = fin.evaluate(d, cfg)
    ind = fin.indicators(out, cfg)
    ways = fin.compare(d, cfg)
    cost = fin.capital_cost(d, cfg)
    parties = [p for p in fin.PARTIES if p == "pabrik" or any(abs(v) > 1e-9 for v in out.flows[p])]
    named = dict(campuran=T("Campuran yang dipilih"), modal=T("Modal sendiri"), **fin.SCHEMES)
    return dict(
        tahun=out.years, akhir=d.end, pelanggaran=len(d.violations),
        pihak=[dict(kunci=p, nama=fin.PARTY_NAMES[p], arus=out.flows[p], **ind["pihak"][p]) for p in parties],
        hemat=[sum(row) for row in zip(*out.saving.values())],
        paket=[dict(nama=p["nama"], porsi=p["porsi"], investasi=sum(v for t in p["teknologi"] for v in d.capex[t].values() if v > 0),
                    dscr=ind["dscr"].get(p["nama"]), biaya_modal=100 * cost[p["nama"]],
                    banding=[w | dict(nama=named[w["skema"]]) for w in ways[p["nama"]]]) for p in cfg["paket"]],
        risiko=fin.risks(d, cfg)["baris"])


# ---- Biaya modal ke tingkat diskonto (D5-8) -----------------------------------

def capital(session) -> dict:
    """Menulis biaya modal tiap paket ke tingkat diskonto teknologinya di skenario itu, sebagai satu langkah yang bisa diurungkan."""
    try:
        isi, s, _, d = gather(session)
        cfg = fin.config(d, raw_config(isi))
    except fin.FinError as e:
        raise EditError(e.args[0]) from None
    rates = fin.capital_cost(d, cfg)
    todo = [(t, p["nama"], round(100 * rates[p["nama"]], 4)) for p in cfg["paket"] for t in p["teknologi"]]
    if not todo:
        raise EditError(T("Belum ada paket investasi. Buat paket dan pilih skemanya lebih dulu."))
    lang, dec = session.settings.data.get("bahasa") or "id", session.settings.dec

    def put(b):
        for tech, name, value in todo:
            a = Addr(TECH, tech, "tingkat diskonto")
            table.put(b, s, a, "nilai", value, dec)
            b.cells[s][a].source = str(walk([T("Mode Keuangan: biaya modal paket {0}", name)], lang, dec)[0])

    session.change(T("Salin biaya modal ke tingkat diskonto"), put, dict(skenario=s))
    return dict(jumlah=len(todo), skenario=s)
