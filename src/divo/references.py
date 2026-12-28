"""Rujukan antar cabang di dalam rumus (T6-1): [Kiln baru:investasi, USD/t], [Harga karbon], atau [investasi] untuk cabang yang sama.

Yang tersimpan selalu kode variabelnya; bahasa.formula menampilkannya dalam bahasa yang aktif (T11-4).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from . import units
from .bahasa import T, english, listed, unit as unit_words
from .expression import FormulaError, SeriesError, _Reader, compile_formula, walk
from .model import PURCHASE
from .series import Value
from .schema import ASSUMPTION, FLOW, LIMIT, PROJECT, SPEC, SUPPLIER, TECH, VARS, Addr

VALUE = "nilai"
KIND_VARS = {k: [v.name for v in VARS if v.kind == k and v.form != "pilihan"] for k in dict.fromkeys(v.kind for v in VARS)}

USUAL = {TECH: "investasi", FLOW: "harga", SUPPLIER: "harga"}


@dataclass
class Ref:
    addr: Addr
    unit: str = ""                  # satuan yang diminta; kosong = satuan yang tertulis di data itu
    short: bool = False             # variabel lain di cabang yang sama

    def text(self) -> str:
        a = self.addr
        if a.kind == ASSUMPTION:
            return a.name
        parts = [] if self.short else [a.name or PROJECT]
        out = ":".join([*parts, a.var, *(x for x in (a.item, a.sub) if x)])
        return f"{out}, {self.unit}" if self.unit else out


def _same(a, b) -> bool:
    return a.strip().casefold() == b.strip().casefold()


def objects(b) -> list:
    """[(jenis, nama)] semua cabang yang punya variabel. Asumsi lebih dulu, karena begitulah arti [nama] sejak v1.0."""
    known = {a.name: None for cells in b.cells.values() for a in cells if a.kind == ASSUMPTION}
    return [*((ASSUMPTION, n) for n in known), (PROJECT, ""), *((k, x.name) for k, xs in ((FLOW, b.flows), (TECH, b.techs), (SUPPLIER, b.suppliers), (LIMIT, b.limits)) for x in xs)]


def _titles(kind, name) -> tuple:
    return (name,) if name else (PROJECT, english(PROJECT) or PROJECT)


def _var(kind, text):
    """Kode variabel dari namanya dalam salah satu bahasa."""
    return next((v for v in KIND_VARS.get(kind, ()) if _same(v, text) or _same(english(v) or "", text)), None)


def _pool(b, a: Addr) -> dict:
    """Nama yang bisa menjadi rincian, menurut jenisnya."""
    return {"aliran": [f.name for f in b.flows], "teknologi": [t.name for t in b.techs], "pemasok": [PURCHASE, *(t.name for t in b.techs), *(s.name for s in b.suppliers)],
            "campuran": [x.item for cells in b.cells.values() for x in cells if x[:3] == a[:3]]}


def _stray(b, a: Addr) -> str:
    """Rincian yang tidak dikenal di proyek ini, atau teks kosong."""
    if not a.item or any(a in cells for cells in b.cells.values()):
        return ""
    spec, pool = SPEC[a.kind, a.var], _pool(b, a)
    return next((x for x, kind in ((a.item, spec.item), (a.sub, spec.sub)) if x and x not in pool.get(kind, ())), "")


def _detail(b, a: Addr) -> Addr:
    """Rincian ditulis seperti di daftarnya: huruf besar-kecil, dan nama pemasok "Beli" dalam kedua bahasa."""
    spec, pool = SPEC[a.kind, a.var], _pool(b, a)

    def pick(kind, text):
        if kind == "pemasok" and text.casefold() in ("beli", "buy", "purchase"):
            return PURCHASE
        return next((n for n in pool.get(kind, ()) if _same(n, text)), text)
    return a._replace(item=pick(spec.item, a.item), sub=pick(spec.sub, a.sub))


def resolve(b, inner: str, cell: Addr | None = None) -> Ref:
    """Isi kurung siku menjadi alamat data. Yang tidak dikenal dijelaskan, dengan nama yang mirip bila ada."""
    inner = inner.strip()
    got = _find(b, inner, cell)
    stray = _stray(b, got.addr) if isinstance(got, Ref) else ""     # "Listrik, MWh/t" bukan nama aliran, melainkan aliran dan satuannya
    if isinstance(got, Ref) and not stray:
        return got
    head, comma, unit = inner.rpartition(",")
    if comma and unit.strip():
        ref = _find(b, head.strip(), cell)
        if isinstance(ref, Ref) and _stray(b, ref.addr):
            stray, ref = _stray(b, ref.addr), got
        elif isinstance(ref, Ref):
            if ref.addr.kind == ASSUMPTION:
                raise SeriesError(T("Asumsi '{0}' tidak punya satuan untuk diubah. Tulis [{0}] saja, lalu kalikan dengan ConvUnits bila perlu.", ref.addr.name))
            units.parse(unit, b.rates())
            ref.unit = unit_words(unit.strip(), "id")
            return ref
        got = ref
    if stray:
        raise SeriesError(T("Rincian '{0}' tidak ada di proyek ini.", stray))
    raise SeriesError(got)


def _find(b, text, cell):
    """Ref, atau kalimat yang menjelaskan mengapa tidak ketemu."""
    all_ = objects(b)
    exact = [(k, n) for k, n in all_ if k == ASSUMPTION and n == text] or [(k, n) for k, n in all_ if k == ASSUMPTION and _same(n, text)]
    if exact:
        return Ref(Addr(ASSUMPTION, exact[0][1], VALUE))
    hits = []
    for k, n in all_:
        for title in _titles(k, n):
            if _same(title, text):
                hits.append((len(title), k, n, None))
            elif text[len(title):].lstrip().startswith(":") and _same(text[:len(title)], title):
                hits.append((len(title), k, n, text[len(title):].lstrip()[1:].strip()))
    if hits:
        long_ = max(h[0] for h in hits)
        hits = [h for h in hits if h[0] == long_]
        rest = hits[0][3]
        if rest is None:                                 # nama cabang saja: variabel yang sama di cabang itu
            same = [h for h in hits if cell and (h[1], cell.var) in SPEC]
            if same:
                k, n = next(((k, n) for _, k, n, _ in same if k == cell.kind), same[0][1:3])
                return Ref(Addr(k, n, cell.var, cell.item, cell.sub))
            return T("[{0}] belum menyebut variabelnya. Tulis misalnya [{0}:{1}].", hits[0][2] or T(PROJECT), T(USUAL.get(hits[0][1], KIND_VARS[hits[0][1]][0])))
        parts = [x.strip() for x in rest.split(":")]
        ok = [(k, n, v) for _, k, n, _ in hits if (v := _var(k, parts[0]))]
        if not ok:
            return T("'{0}' tidak punya variabel '{1}'. Pilihannya: {2}.", hits[0][2] or T(PROJECT), parts[0], listed([T(v) for v in KIND_VARS[hits[0][1]]][:12]))
        if len({k for k, _, _ in ok}) > 1:
            near_ = [x for x in ok if cell and x[0] == cell.kind]
            if len(near_) != 1:
                return T("Ada lebih dari satu cabang bernama '{0}' yang punya variabel '{1}'. Ganti nama salah satunya.", ok[0][1], T(ok[0][2]))
            ok = near_
        return _whole(b, *ok[0], parts[1:])
    if cell:
        parts = [x.strip() for x in text.split(":")]
        if v := _var(cell.kind, parts[0]):
            ref = _whole(b, cell.kind, cell.name, v, parts[1:])
            if isinstance(ref, Ref):
                ref.short = True
            return ref
    from difflib import get_close_matches
    titles = {t.casefold(): t for k, n in all_ for t in _titles(k, n)[:1]}
    like = get_close_matches(text.split(":")[0].strip().casefold(), titles, 1, .6)
    if like:
        return T("Tidak ada asumsi atau cabang bernama '{0}'. Mungkin maksudnya [{1}]?", text.split(":")[0].strip(), titles[like[0]])
    return T("Asumsi '{0}' belum ada atau isinya bermasalah.", text) if ":" not in text else T("Tidak ada asumsi atau cabang bernama '{0}'.", text.split(":")[0].strip())


def _whole(b, kind, name, var, rest):
    spec = SPEC[kind, var]
    need = [x for x in (spec.item, spec.sub) if x]
    if len(rest) != len(need) or not all(rest):
        if not need:
            return T("Variabel '{0}' tidak punya rincian. Tulis [{1}:{0}] saja.", T(var), name)
        return T("Variabel '{0}' butuh rincian: {1}. Tulis misalnya [{2}:{0}:…].", T(var), listed([T(x) for x in need]), name)
    return Ref(_detail(b, Addr(kind, name, var, *rest, *[""] * (2 - len(rest)))))


def matcher(b, cell: Addr | None = None):
    """Pengenal nama yang ditulis tanpa kurung siku, untuk `compile_formula(known=…)`. Yang terpanjang menang."""
    all_ = objects(b)
    names = sorted(((t, k, n) for k, n in all_ for t in _titles(k, n)), key=lambda x: -len(x[0]))
    details = sorted({x for a in (y for c in b.cells.values() for y in c) for x in (a.item, a.sub) if x} | {f.name for f in b.flows} | {"Beli", "Buy"}, key=len, reverse=True)

    def at(text, i, options):
        """Pilihan terpanjang yang tertulis di `i` sebagai kata utuh."""
        for o in options:
            z = i + len(o)
            if o and _same(text[i:z], o) and not (z < len(text) and (text[z].isalnum() or text[z] == "_") and (o[-1].isalnum() or o[-1] == "_")):
                return o
        return None

    def both(vs):
        return sorted({w for v in vs for w in (v, english(v) or v)}, key=len, reverse=True)

    def known(text, i):
        for title in dict.fromkeys(t for t, _, _ in names):
            if at(text, i, [title]) is None:
                continue
            kinds = [k for t, k, _ in names if t == title]
            z = i + len(title)
            m = re.match(r"\s*:\s*", text[z:])
            if not m:
                if ASSUMPTION in kinds or cell and any((k, cell.var) in SPEC for k in kinds):
                    return len(title), title
                continue
            start = z + m.end()
            v = at(text, start, both(v for k in kinds for v in KIND_VARS.get(k, ())))
            if v is None:
                continue
            z, inner = start + len(v), f"{title}:{v}"
            while (m := re.match(r"\s*:\s*", text[z:])) and (d := at(text, z + m.end(), details)):
                z, inner = z + m.end() + len(d), f"{inner}:{d}"
            return z - i, inner
        v = cell and at(text, i, both(KIND_VARS.get(cell.kind, ())))
        return (len(v), v) if v else None
    return known


def compiled(b, text, cell=None):
    """Pohon rumus. Pengenal nama hanya disiapkan bila rumusnya memang belum baku."""
    try:
        return compile_formula(text)
    except FormulaError:
        return compile_formula(text, matcher(b, cell))


def settle(b, scenario: str, cell: Addr | None, raw: str) -> str:
    """Rumus yang diketik menjadi tulisan bakunya, sekaligus diperiksa: setiap rujukan harus ada, dan satuannya ikut dicatat."""
    r = _Reader(raw, matcher(b, cell))
    tree, swaps = r.read(), {(a, z): new for a, z, new in r.swaps}
    for n in walk(tree):
        try:
            if n.kind == "rujukan":
                swaps[n.at] = f"[{_with_unit(b, scenario, resolve(b, n.value, cell)).text()}]"
            elif n.kind == "fungsi" and n.value == "Parent" and n.parts and cell:
                ref = parent(b, cell, n.parts[0].value)
                ref.short = True
                swaps[n.parts[0].at] = f"[{_with_unit(b, scenario, ref).text()}]"
            elif n.kind == "fungsi" and n.value == "ScenarioValue":
                name = n.parts[0].value
                hit = next((s.name for s in b.scenarios if _same(s.name, name)), None)
                if hit is None:
                    raise SeriesError(T("Skenario '{0}' belum ada.", name))
                swaps[n.parts[0].at] = f"[{hit}]"
            elif n.kind == "teks" and re.search(r"\.xls[xm]$|[!:]|\d$", n.value or "", re.I):
                swaps[n.at] = f'"{n.value}"'             # nama berkas dan rentang
            elif n.kind == "fungsi" and n.value == "ConvUnits":
                convert(b, *(p.value for p in n.parts))
        except (SeriesError, units.UnitError) as e:
            raise FormulaError(e.args[0], n.at) from None
    out = r.text
    for (a, z), new in sorted(swaps.items(), reverse=True):
        out = out[:a] + new + out[z:]
    out = out.strip().lstrip("=").strip()
    compile_formula(out)
    return out


def not_percent(text, unit) -> None:
    """50% di sel bersatuan % berarti 0,5%, hampir pasti salah ketik."""
    if unit.strip() != "%":
        return
    n = compile_formula(text)
    parts = [n] if n.kind == "hitung" else n.parts[1::2] if n.kind == "fungsi" and n.value in ("Interp", "Step", "Smooth", "Data") and len(n.parts) > 1 else []
    for p in parts:
        if p.kind == "hitung" and p.value == "%" and p.parts[0].kind == "angka":
            raise FormulaError(T("Satuan sel ini sudah %, jadi tulis {0} saja, bukan {0}%.", format(p.parts[0].value, "g")), p.at)


def _with_unit(b, scenario, ref: Ref) -> Ref:
    if ref.unit:
        b.factor(ref.addr, Value(unit=ref.unit))         # menolak satuan yang jenisnya lain
    if not ref.unit and ref.addr.kind != ASSUMPTION:
        v, _ = b.find(scenario, ref.addr)
        ref.unit = b.hint(ref.addr) if v is None or v.unit == "*" else v.unit
    return ref


def convert(b, old: str, new: str) -> float:
    """Pengali dari satu satuan ke satuan lain yang sejenis, juga mata uang menurut kurs proyek."""
    (p, k), (q, m) = units.parse(old, b.rates()), units.parse(new, b.rates())
    shape = lambda xs: sorted((x.dim, x.power) for x in xs)
    if shape(p) != shape(q):
        raise SeriesError(T("Satuan '{0}' tidak bisa diubah menjadi '{1}', karena jenisnya berbeda.", old, new))
    out = k / m
    for x in p:
        out *= x.factor ** x.power
    for x in q:
        out /= x.factor ** x.power
    return float(out)


def parent(b, cell: Addr, var=None) -> Ref:
    """Cabang induk: aliran untuk pemasok, batas, dan teknologi yang membuatnya; proyek untuk yang lain."""
    name = {SUPPLIER: lambda: b.supplier(cell.name), LIMIT: lambda: b.limit(cell.name)}.get(cell.kind, lambda: None)()
    t = b.tech(cell.name) if cell.kind == TECH else None
    up = (FLOW, t.output) if t else (FLOW, name.flow) if name and name.flow else (PROJECT, "")
    if cell.kind == PROJECT:
        raise SeriesError(T("Data proyek tidak punya cabang induk."))
    var, comma, unit = (var or "").partition(",") if var else (cell.var, "", "")
    code = _var(up[0], var)
    if not code:
        raise SeriesError(T("Induknya, {0}, tidak punya variabel '{1}'.", up[1] or T(PROJECT), T(var.strip())))
    if SPEC[up[0], code].item:
        raise SeriesError(T("Variabel '{0}' punya rincian, jadi tidak bisa dibaca lewat Parent. Tulis rujukan lengkapnya.", T(code)))
    return Ref(Addr(*up, code), unit.strip())


def neighbors(b, view, cell: Addr) -> list:
    """Alamat tetangga sebuah sel: rincian lain di data yang sama, atau variabel yang sama di cabang yang sekelompok."""
    spec = SPEC[cell.kind, cell.var]
    if spec.item:
        return [a for a in view.details(cell[:3]) if a != cell and (not spec.sub or a.item == cell.item)]
    if cell.kind == ASSUMPTION:
        group = lambda n: b.placed.get(f"{ASSUMPTION}/{n}", "")
        names = [n for k, n in objects(b) if k == ASSUMPTION and group(n) == group(cell.name)]
    elif cell.kind == FLOW:
        kind = b.flow(cell.name).kind
        names = [f.name for f in b.flows if f.kind == kind]
    elif cell.kind == TECH:
        mine = b.tech(cell.name)
        names = [t.name for t in b.techs if (t.process, t.output) == (mine.process, mine.output)]
    elif cell.kind == SUPPLIER:
        names = [s.name for s in b.suppliers if s.flow == b.supplier(cell.name).flow]
    elif cell.kind == LIMIT:
        names = [x.name for x in b.limits if x.type == b.limit(cell.name).type]
    else:
        names = []
    return [cell._replace(name=n) for n in names if n != cell.name]


def used(b, cell: Addr, text: str) -> list:
    """Semua alamat yang disebut sebuah rumus; yang tidak dikenal dilewati."""
    out = []
    try:
        for n in walk(compiled(b, text, cell)):
            if n.kind == "rujukan":
                try:
                    out.append(resolve(b, n.value, cell).addr)
                except (SeriesError, units.UnitError):
                    pass
    except SeriesError:
        pass
    return out


def scenarios_used(text: str) -> list:
    """Nama skenario yang disebut ScenarioValue."""
    if "scenariovalue" not in text.lower():
        return []
    try:
        return [n.parts[0].value for n in walk(compile_formula(text)) if n.kind == "fungsi" and n.value == "ScenarioValue"]
    except SeriesError:
        return []


def rewrite(b, cell: Addr, text: str, change, unit=lambda u: u, scenario=lambda s: s) -> str:
    """Rumus yang sama setelah cabang, satuan, atau skenario yang disebutnya berganti nama. `change(Addr)` memberi alamat barunya."""
    try:
        tree = compiled(b, text, cell)
    except SeriesError:
        return text
    swaps = []
    for n in walk(tree):
        if n.kind == "rujukan":
            try:
                ref = resolve(b, n.value, cell)
            except (SeriesError, units.UnitError):
                continue
            new = change(ref.addr)
            if new and (new != ref.addr or unit(ref.unit) != ref.unit):
                swaps.append((n.at, f"[{Ref(new, unit(ref.unit), ref.short).text()}]"))
        elif n.kind == "fungsi" and n.value == "ScenarioValue" and scenario(n.parts[0].value) != n.parts[0].value:
            swaps.append((n.parts[0].at, f"[{scenario(n.parts[0].value)}]"))
    for (a, z), new in sorted(swaps, reverse=True):
        text = text[:a] + new + text[z:]
    return text
