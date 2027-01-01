"""Ekspor ke PowerPoint (v1.3, D5-1 dan D5-2).

Grafiknya grafik PowerPoint sungguhan, bukan gambar: angkanya tersimpan di dalam salindia dan di lembar data yang bisa
dibuka dengan "Edit Data". Isinya blok yang sama dengan laporan PDF dan Word (`report.compose`), sudah diterjemahkan.
Berkas .pptx adalah zip berisi XML, ditulis di sini tanpa pustaka tambahan; openpyxl hanya untuk lembar data grafik.
"""
from __future__ import annotations

import io
import math
import struct
import zipfile
from xml.sax.saxutils import escape

import openpyxl

from ..bahasa import T, say
from . import merek
from .report import number

EMU = 914400                                                    # per inci
WIDTH, HEIGHT = 12192000, 6858000                               # 16:9, 13,33 x 7,5 inci
LEFT, FULL = 457200, WIDTH - 2 * 457200
PALETTE = dict(s0="257DE0", s1="F47230", s2="00B894", s3="F2A600", s4="EE7FAC", s5="008A17", s6="6A4CE2", s7="EC4647",
               sx="8D9398", axis="7B828C", ink="1B1F24", mute="565E69", strip="E5E7EB", grid="DCDFE3", head="374151")
A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
P = f'{A} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
C = f'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" {A} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
TOP = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
TYPE = "application/vnd.openxmlformats-officedocument."
MARGIN = 'lIns="0" tIns="0" rIns="0" bIns="0"'


def _t(x) -> str:
    return escape("".join(c for c in str(x) if c >= " " or c in "\t\n"), {'"': "&quot;"})


def _rels(items) -> str:
    return TOP + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(
        f'<Relationship Id="{i}" Type="{REL}/{kind}" Target="{to}"/>' for i, kind, to in items) + "</Relationships>"


def _fill(color) -> str:
    return f'<a:solidFill><a:srgbClr val="{PALETTE.get(color, color)}"/></a:solidFill>'


# ---- Teks, bentuk, dan tabel ------------------------------------------------

def _run(text, size, color="ink", bold=False, lang="id") -> str:
    return f'<a:r><a:rPr lang="{"en-US" if lang == "en" else "id-ID"}" sz="{int(size * 100)}" b="{int(bold)}" dirty="0">{_fill(color)}</a:rPr><a:t>{_t(text)}</a:t></a:r>'


def _paras(lines, size, color="ink", bold=False, align="l", lang="id") -> str:
    return "".join(f'<a:p><a:pPr algn="{align}"/>{_run(x, size, color, bold, lang)}</a:p>' for x in lines) or "<a:p/>"


def _xfrm(x, y, w, h, tag="a:xfrm") -> str:
    return f'<{tag}><a:off x="{int(x)}" y="{int(y)}"/><a:ext cx="{int(w)}" cy="{int(h)}"/></{tag}>'


def _box(n, x, y, w, h, paras, placeholder="", anchor="t") -> str:
    ph = f'<p:ph type="{placeholder}"/>' if placeholder else ""
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{n}" name="teks {n}"/><p:cNvSpPr{"" if placeholder else " txBox=" + chr(34) + "1" + chr(34)}/><p:nvPr>{ph}</p:nvPr></p:nvSpPr>'
            f'<p:spPr>{_xfrm(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" {MARGIN} anchor="{anchor}"><a:normAutofit/></a:bodyPr><a:lstStyle/>{paras}</p:txBody></p:sp>')


def _cell(text, size, fill, color="ink", bold=False, align="l", lang="id") -> str:
    edge = "".join(f'<a:{s} w="6350">{_fill("grid")}</a:{s}>' for s in ("lnL", "lnR", "lnT", "lnB"))
    return (f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>{_paras([text], size, color, bold, align, lang)}</a:txBody>'
            f'<a:tcPr marL="54864" marR="54864" marT="27432" marB="27432" anchor="ctr">{edge}{_fill(fill)}</a:tcPr></a:tc>')


def _sizes(t, rows, width) -> tuple:
    """Lebar kolom menurut panjang isinya, dan tinggi setiap baris menurut jumlah barisnya sesudah dibungkus."""
    size = 12 if len(t["cols"]) <= 8 else 10
    char, pad = size * 0.55 / 72 * EMU, 130000                                     # lebar rata-rata satu huruf
    cells = [[str(c[0]), *(str(r[i]) for r in rows)] for i, c in enumerate(t["cols"])]
    least = [min(max(len(w) for x in col for w in (x.split() or [""])), 24) * char * 1.1 + pad for col in cells]     # kata tidak dipotong
    want = [max(low, min(max(len(col[0]) * (1 if c[1] == "text" else 0.55), *map(len, col[1:]), 5), 46) * char + pad) for c, col, low in zip(t["cols"], cells, least)]
    if sum(want) > width:                                                          # yang dipersempit hanya bagian di atas lebar terkecilnya
        part = max(width - sum(least), 0) / (sum(want) - sum(least) or 1)
        widths = [int(low + (w - low) * part) for w, low in zip(want, least)]
    else:                                                                          # sisa lebar dibagi ke kolom teks
        room = [i for i, c in enumerate(t["cols"]) if c[1] == "text"] or list(range(len(want)))
        widths = [int(w + (min((width - sum(want)) / len(room), 2 * EMU) if i in room else 0)) for i, w in enumerate(want)]

    def lines(text, w):
        fit, n, used = max(int((w - 110000) / char), 1), 1, 0
        for word in str(text).split():
            used = used + 1 + len(word) if used else len(word)
            if used > fit:
                n, used = n + math.ceil(len(word) / fit), len(word) % fit or fit
        return n
    height = lambda row: int(max(lines(x, w) for x, w in zip(row, widths)) * size * 1.2 / 72 * EMU + 75000)
    return size, widths, height([c[0] for c in t["cols"]]), [height(r) for r in rows]


def _table(n, t, rows, sizes, x, y, lang) -> str:
    size, widths, top, heights = sizes
    grid = "".join(f'<a:gridCol w="{w}"/>' for w in widths)
    head = "".join(_cell(c[0], size, "head", "FFFFFF", True, "l" if c[1] == "text" else "r", lang) for c in t["cols"])
    body = ""
    for i, (row, high) in enumerate(zip(rows, heights)):
        number_, bold = row
        body += f'<a:tr h="{high}">' + "".join(_cell(v, size, "strip" if bold else "FFFFFF", bold=bold, align="l" if c[1] == "text" else "r", lang=lang) for v, c in zip(number_, t["cols"])) + "</a:tr>"
    return (f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{n}" name="tabel {n}"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            f'{_xfrm(x, y, sum(widths), top + sum(heights), "p:xfrm")}<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            f'<a:tbl><a:tblPr firstRow="1"/><a:tblGrid>{grid}</a:tblGrid><a:tr h="{top}">{head}</a:tr>{body}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>')


# ---- Grafik -----------------------------------------------------------------

def _ticks(lo, hi, n) -> list:
    span = hi - lo or abs(hi) or 1
    base = 10 ** math.floor(math.log10(span / n))
    step = next((k * base for k in (1, 2, 2.5, 5, 10) if span / (k * base) <= n), 10 * base)
    first, out = math.floor(lo / step + 1e-9), []
    while not out or out[-1] < hi - step * 1e-9:
        out.append((first + len(out)) * step)
    return out


def _series(name, values, color, kind="", **more) -> dict:
    return dict(name=str(name), vals=list(values), color=color, kind=kind, **more)


def _fold(series) -> list:
    """Sama dengan `fold` di grafik.js: lebih dari delapan warna digabung menjadi 'Lainnya'."""
    if len(series) <= 8 and all(s["c"] < 8 for s in series):
        return series
    size = lambda s: sum(abs(v or 0) for v in s["y"])
    keep = sorted(series, key=size, reverse=True)[:7]
    rest, out, used = [s for s in series if s not in keep], [dict(s) for s in series if s in keep], set()
    for s in out:
        if 0 <= s["c"] < 8 and s["c"] not in used:
            used.add(s["c"])
        else:
            s["c"] = -1
    for s in out:
        if s["c"] < 0:
            s["c"] = next(i for i in range(8) if i not in used)
            used.add(s["c"])
    if rest:
        out.append(dict(n=T("Lainnya ({0})", len(rest)), c=99, y=[sum(s["y"][i] or 0 for s in rest) for i in range(len(rest[0]["y"]))]))
    return out


def _color(s) -> str:
    c = s.get("c", -1)
    return c if isinstance(c, str) else "axis" if s.get("ref") else f"s{c}" if 0 <= c < 8 else "sx"


def _trend(v, lang) -> dict | None:
    """Grafik per tahun, memakai aturan pilihan gambar yang sama dengan layar (`kindOf` di gambar.js)."""
    d = v["data"]
    stacks = d["measure"] != "umur" and bool(d["total"]) or d["value"] == "persen"
    kinds = ["garis", "batang"] if d["by"] == "total" else ["area", "batang", "garis"] if stacks else ["garis", "kelompok"]
    wish = v.get("kind") or ""
    kind = wish if wish in kinds else "batang" if stacks and (len(d["years"]) <= 8 or d["measure"] in ("pensiun", "sisa_nilai")) else kinds[0]
    series = _fold(d["series"])
    if not any(isinstance(y, (int, float)) for s in series for y in s["y"]):
        return None
    group = dict(garis="line", area="area", batang="column", kelompok="column")[kind]
    out = [_series(say(s["n"], lang), s["y"], _color(s), group, dash=bool(s.get("ref"))) for s in series]
    if d["total"] and kind in ("area", "batang") and any(sum(y for y in (s["y"][i] or 0 for s in series) if y < 0) for i in range(len(d["years"]))):
        out.append(_series(say(T("Bersih"), lang), d["total"], "ink", "line"))
    return dict(cats=[str(y) for y in d["years"]], series=out, unit=d["unit"], stacked=kind in ("area", "batang"), years=d["years"], marks=d.get("catatan"))


def _wedge(v, lang) -> dict:
    d, w = v["data"], v["data"]["wedge"]
    keep = [j for j, _ in sorted(enumerate(max([0, *x["y"]]) for x in w["lapisan"]), key=lambda x: -x[1])[:8]]
    series = [_series(say(T("Emisi yang tersisa"), lang), [s - n for s, n in zip(w["skenario"], w["naik"])], "strip", "area")]
    series += [_series(x["n"], x["y"], f"s{j}" if j in keep and j < 8 else "sx", "area") for j, x in enumerate(w["lapisan"]) if any(y > 0 for y in x["y"])]
    series += [_series(w["nama"][0], w["acuan"], "ink", "line", dash=True), _series(w["nama"][1], w["skenario"], "ink", "line")]
    return dict(cats=[str(y) for y in w["tahun"]], series=series, unit=d["satuan"], stacked=True, years=w["tahun"], marks=d.get("catatan"))


def _steps(v, lang, dec) -> dict:
    """Tangga penyebab: batang bertumpuk mendatar dengan alas yang tidak diwarnai."""
    d, at, parts = v["data"], 0, {k: [] for k in ("alas", "jumlah", "turun", "naik", "jumlah2", "turun2", "naik2")}
    for b in d["batang"]:
        start, end = (0, b["v"]) if b["jenis"] == "total" else (at, at + b["v"])
        at = end
        key = "jumlah" if b["jenis"] == "total" else "turun" if b["v"] < 0 else "naik"
        lo, hi = sorted((start, end))
        base, main, other = (lo, hi - lo, 0) if lo >= 0 else (hi, lo - hi, 0) if hi <= 0 else (0, hi, lo)
        for k in parts:
            parts[k].append(base if k == "alas" else main if k == key else other if k == key + "2" else 0)
    looks = dict(jumlah=(T("Jumlah emisi"), "axis"), turun=(T("Menurunkan"), "s0"), naik=(T("Menaikkan"), "s1"))
    series = [_series(" ", parts["alas"], None, "bar", hidden=True)]
    for k in ("jumlah", "turun", "naik", "jumlah2", "turun2", "naik2"):
        if any(parts[k]):
            name, color = looks[k.rstrip("2")]
            series.append(_series(say(name, lang), parts[k], color, "bar", again=k.endswith("2")))
    signed = lambda b: ("+" if b["jenis"] == "sebab" and b["v"] > 0 else "") + number(b["v"], dec)
    return dict(cats=[f'{b["n"]}  {signed(b)}' for b in d["batang"]], series=series, unit=d["satuan"], stacked=True, reverse=True)


def _bars(cats, parts, unit, note="") -> dict:
    return dict(cats=cats, series=[_series(n, y, f"s{j}" if j < 8 else "sx", "bar") for j, (n, y) in enumerate(parts)], unit=unit, stacked=True, reverse=True, note=note)


def _benefit(v, lang) -> dict | None:
    d = v["data"]
    rows = [r for r in d["baris"] if not r["acuan"]]
    parts = [(say(name, lang), [r["selisih"][k] for r in rows]) for k, name in (("investasi", T("Investasi")), ("operasi", T("Operasi")), ("energi_bahan", T("Energi dan bahan")))]
    return _bars([r["skenario"] for r in rows], parts, say(T("Nilai kini tambahan biaya, {0}", d["uang"]), lang)) if rows else None


def _technology(v, lang, dec) -> dict | None:
    d = v["data"]
    if not d.get("batang"):
        return None
    note = say(T("{0}: {1} {2}", T("Biaya satu satuan tambahan") if d["marginal"] else T("Rata-rata"), number(d["patokan"], dec), d["satuan"]), lang)
    return _bars([f'{b["teknologi"]}, {b["pilihan"]}' for b in d["batang"]], [(n, [b["bagian"][n] for b in d["batang"]]) for n in d["bagian"]], d["satuan"], note)


def _curve(v, lang) -> dict | None:
    """Kurva biaya abatement: grafik area pada sumbu "tanggal", sehingga lebar setiap langkah sebanding potensinya."""
    d = v["data"]
    used = [s for s in d["langkah"] if s["dipakai"]]
    total = sum(s["potensi"] for s in used)
    if not used or total <= 0:
        return None
    scale = 10 ** math.floor(math.log10(20000 / total))                              # 2.000 sampai 20.000 satuan sumbu
    ends, at = [0], 0
    for s in used:
        at += s["potensi"]
        ends.append(round(at * scale))
    cats = [x for i in range(len(used)) for x in (ends[i], ends[i + 1])]
    series = [_series(f'{i + 1}. {s["langkah"]}', [s["biaya"] if j // 2 == i else 0 for j in range(2 * len(used))], f"s{i}" if i < 8 else "sx", "area") for i, s in enumerate(used)]
    numbers = [dict(x=(ends[i] + ends[i + 1]) / 2 / ends[-1], value=s["biaya"], text=str(i + 1)) for i, s in enumerate(used)]
    wide = say(T("Lebar batang: potensi penurunan emisi, seluruhnya {0} {1}.", number(total, v["dec"]), d["satuan_potensi"]), lang)
    return dict(cats=cats, series=series, unit=d["satuan"], stacked=False, date=True, numbers=numbers, note=wide)


def _spec(v, lang, dec) -> dict | None:
    """Uraian grafik untuk satu tampilan, atau None bila tampilan itu tidak punya gambar."""
    if v.get("empty"):
        return None
    what = v.get("what")
    if what == "grafik":
        return _trend(v, lang)
    if what == "abatement":
        return _curve(v | dict(dec=dec), lang)
    if what == "penyebab":
        return _wedge(v, lang) if v["data"]["chart"] == "wedge" else _steps(v, lang, dec)
    if what == "manfaat":
        return _benefit(v, lang)
    if what == "teknologi":
        return _technology(v, lang, dec)
    return None


def _ref(column, first, last=0) -> str:
    name = ""
    while column:
        column, k = divmod(column - 1, 26)
        name = chr(65 + k) + name
    return f"Sheet1!${name}${first}" + (f":${name}${last}" if last else "")


def _cache(values, ref, numeric) -> str:
    pts = "".join(f'<c:pt idx="{i}"><c:v>{_t(x)}</c:v></c:pt>' for i, x in enumerate(values) if x is not None)
    inside = f'{"<c:formatCode>General</c:formatCode>" if numeric else ""}<c:ptCount val="{len(values)}"/>{pts}'
    kind = "num" if numeric else "str"
    return f"<c:{kind}Ref><c:f>{ref}</c:f><c:{kind}Cache>{inside}</c:{kind}Cache></c:{kind}Ref>"


def _code(values) -> str:
    """Banyaknya desimal menurut besar angkanya. Format "#,##0.###" menulis bilangan bulat sebagai "600."."""
    top = max((abs(v) for v in values if isinstance(v, (int, float))), default=0)
    return "#,##0" if top >= 20 else "#,##0.0" if top >= 2 else "0.000"


def _words(size=11, color="mute", rot="") -> str:
    turn = f' rot="{rot}" vert="horz"' if rot else ""
    return f'<c:txPr><a:bodyPr{turn}/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="{size * 100}">{_fill(color)}<a:latin typeface="Segoe UI"/></a:defRPr></a:pPr><a:endParaRPr lang="en-US"/></a:p></c:txPr>'


def _paint(s, group) -> str:
    if s.get("hidden"):
        return "<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>"
    if group == "line":
        dash = '<a:prstDash val="dash"/>' if s.get("dash") else ""
        return f'<c:spPr><a:ln w="25400" cap="rnd">{_fill(s["color"])}{dash}<a:round/></a:ln></c:spPr>'
    return f'<c:spPr>{_fill(s["color"])}<a:ln w="9525">{_fill("FFFFFF")}</a:ln></c:spPr>'


def _plot_box(spec) -> tuple:
    """Letak bidang gambar di dalam grafik (bagian dari lebar dan tinggi), supaya garis catatan bisa ditaruh tepat."""
    left = 0.28 if spec.get("reverse") else 0.085
    return left, 0.05, 0.975 - left, 0.70 if len(spec["series"]) > 8 else 0.76


def chart_xml(spec, userdrawn) -> str:
    cats, date = spec["cats"], spec.get("date", False)
    n, flat = len(cats), spec.get("reverse", False)
    groups, out = {}, ""
    for i, s in enumerate(spec["series"]):
        groups.setdefault(s["kind"], []).append((i, s))
    ids = '<c:axId val="1001"/><c:axId val="1002"/>'
    for group, got in sorted(groups.items(), key=lambda g: g[0] == "line"):        # garis digambar paling atas
        series = ""
        for i, s in got:
            tx = f'<c:tx>{_cache([s["name"]], _ref(i + 2, 1), False)}</c:tx>'
            cat = f'<c:cat>{_cache(cats, _ref(1, 2, n + 1), date)}</c:cat>'
            val = f'<c:val>{_cache(s["vals"], _ref(i + 2, 2, n + 1), True)}</c:val>'
            head = f'<c:idx val="{i}"/><c:order val="{i}"/>{tx}{_paint(s, group)}'
            if group == "line":
                series += f'<c:ser>{head}<c:marker><c:symbol val="none"/></c:marker>{cat}{val}<c:smooth val="0"/></c:ser>'
            elif group == "area":
                series += f"<c:ser>{head}{cat}{val}</c:ser>"
            else:
                series += f'<c:ser>{head}<c:invertIfNegative val="0"/>{cat}{val}</c:ser>'
        if group == "line":
            out += f'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>{series}<c:marker val="1"/>{ids}</c:lineChart>'
        elif group == "area":
            out += f'<c:areaChart><c:grouping val="{"stacked" if spec["stacked"] else "standard"}"/><c:varyColors val="0"/>{series}{ids}</c:areaChart>'
        else:
            grouping, overlap = ("stacked", '<c:overlap val="100"/>') if spec["stacked"] else ("clustered", "")
            out += (f'<c:barChart><c:barDir val="{"bar" if group == "bar" else "col"}"/><c:grouping val="{grouping}"/><c:varyColors val="0"/>{series}'
                    f'<c:gapWidth val="60"/>{overlap}{ids}</c:barChart>')

    line = lambda color: f'<c:spPr><a:ln w="9525">{_fill(color)}</a:ln></c:spPr>'
    unit = (f'<c:title><c:tx><c:rich><a:bodyPr{"" if flat else " rot=" + chr(34) + "-5400000" + chr(34) + " vert=" + chr(34) + "horz" + chr(34)}/><a:lstStyle/>'
            f'<a:p><a:pPr><a:defRPr sz="1100" b="0"/></a:pPr>{_run(spec["unit"], 11, "mute")}</a:p></c:rich></c:tx><c:overlay val="0"/></c:title>') if spec["unit"] else ""
    scale = ""
    if spec.get("numbers"):                                                        # batas sumbu dikunci supaya nomor langkah jatuh di batangnya
        values = [x["value"] for x in spec["numbers"]]
        ticks = _ticks(min(0, *values), max(0, *values) or 1, 6)
        spec["range"] = ticks[0], ticks[-1]
        scale = f'<c:max val="{ticks[-1]}"/><c:min val="{ticks[0]}"/>'
    across = (f'<c:axId val="1001"/><c:scaling><c:orientation val="{"maxMin" if flat else "minMax"}"/></c:scaling><c:delete val="0"/><c:axPos val="{"l" if flat else "b"}"/>')
    ticks_ = '<c:majorTickMark val="none"/><c:minorTickMark val="none"/>'
    end = f'{line("axis")}{_words()}<c:crossAx val="1002"/><c:crosses val="autoZero"/>'
    if date:
        out += f'<c:dateAx>{across}<c:numFmt formatCode="General" sourceLinked="0"/>{ticks_}<c:tickLblPos val="none"/>{end}<c:auto val="0"/><c:lblOffset val="100"/><c:baseTimeUnit val="days"/></c:dateAx>'
    else:
        out += f'<c:catAx>{across}<c:numFmt formatCode="General" sourceLinked="0"/>{ticks_}<c:tickLblPos val="low"/>{end}<c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>'
    between = "between" if any(s["kind"] in ("column", "bar") for s in spec["series"]) else "midCat"
    out += (f'<c:valAx><c:axId val="1002"/><c:scaling><c:orientation val="minMax"/>{scale}</c:scaling><c:delete val="0"/><c:axPos val="{"b" if flat else "l"}"/>'
            f'<c:majorGridlines>{line("grid")}</c:majorGridlines>{unit}<c:numFmt formatCode="{_code([v for s in spec["series"] for v in s["vals"]])}" sourceLinked="0"/>{ticks_}<c:tickLblPos val="nextTo"/>'
            f'<c:spPr><a:ln><a:noFill/></a:ln></c:spPr>{_words()}<c:crossAx val="1001"/><c:crosses val="{"max" if flat else "autoZero"}"/><c:crossBetween val="{between}"/></c:valAx>')

    x, y, w, h = _plot_box(spec)
    layout = f'<c:layout><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="{x}"/><c:y val="{y}"/><c:w val="{w}"/><c:h val="{h}"/></c:manualLayout></c:layout>'
    gone = "".join(f'<c:legendEntry><c:idx val="{i}"/><c:delete val="1"/></c:legendEntry>' for i, s in enumerate(spec["series"]) if s.get("hidden") or s.get("again"))
    legend = f'<c:legend><c:legendPos val="b"/>{gone}<c:overlay val="0"/>{_words()}</c:legend>' if len(spec["series"]) > 1 else ""
    user = '<c:userShapes r:id="rId2"/>' if userdrawn else ""
    return (f'{TOP}<c:chartSpace {C}><c:date1904 val="0"/><c:roundedCorners val="0"/><c:chart><c:autoTitleDeleted val="1"/><c:plotArea>{layout}{out}</c:plotArea>{legend}'
            f'<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{_words()}'
            f'<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData>{user}</c:chartSpace>')


def drawing_xml(spec, lang) -> str:
    """Catatan tahun (garis dan tulisan) serta nomor langkah, digambar di atas grafik; ikut bergerak bersama grafiknya."""
    x, y, w, h = _plot_box(spec)
    clamp = lambda v: round(min(max(v, 0.0), 1.0), 5)
    out, n = [], [1]

    def anchor(x0, y0, x1, y1, inside):
        out.append(f'<cdr:relSizeAnchor xmlns:cdr="http://schemas.openxmlformats.org/drawingml/2006/chartDrawing">'
                   f'<cdr:from><cdr:x>{clamp(x0)}</cdr:x><cdr:y>{clamp(y0)}</cdr:y></cdr:from><cdr:to><cdr:x>{clamp(x1)}</cdr:x><cdr:y>{clamp(y1)}</cdr:y></cdr:to>{inside}</cdr:relSizeAnchor>')

    def words(text, x0, y0, x1, y1, align):
        n[0] += 1
        anchor(x0, y0, x1, y1, f'<cdr:sp macro="" textlink=""><cdr:nvSpPr><cdr:cNvPr id="{n[0]}" name="tulisan {n[0]}"/><cdr:cNvSpPr txBox="1"/></cdr:nvSpPr>'
               f'<cdr:spPr><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></cdr:spPr><cdr:txBody><a:bodyPr wrap="none" {MARGIN} anchor="ctr"/><a:lstStyle/>{_paras([text], 10, "ink", False, align, lang)}</cdr:txBody></cdr:sp>')

    years, between = spec.get("years"), any(s["kind"] == "column" for s in spec["series"])
    for i, (year, text) in enumerate(spec.get("marks") or []):
        if year not in years:
            continue
        k, count = years.index(year), len(years)
        at = x + w * ((k + .5) / count if between or count == 1 else k / (count - 1))
        n[0] += 1
        anchor(at, y, at, y + h, f'<cdr:cxnSp macro=""><cdr:nvCxnSpPr><cdr:cNvPr id="{n[0]}" name="garis {n[0]}"/><cdr:cNvCxnSpPr/></cdr:nvCxnSpPr>'
               f'<cdr:spPr>{_xfrm(0, 0, 0, 0)}<a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="12700">{_fill("ink")}<a:prstDash val="sysDash"/></a:ln></cdr:spPr></cdr:cxnSp>')
        top, label = y + .06 * (i % 4), f"{year} {text}"
        right = at + .012 * len(label) * .62 < x + w                                  # cukup tempat di kanan garis
        words(label, at + .006, top, min(at + .3, 1), top + .06, "l") if right else words(label, max(at - .3, 0), top, at - .006, top + .06, "r")
    if spec.get("numbers"):
        lo, hi = spec["range"]
        Y = lambda v: y + h * (hi - v) / (hi - lo)
        for step in spec["numbers"]:
            at, top = x + w * step["x"], Y(max(step["value"], 0)) - .05 if step["value"] >= 0 else Y(step["value"]) + .005
            words(step["text"], at - .03, top, at + .03, top + .045, "ctr")
    return f'{TOP}<c:userShapes {C}>{"".join(out)}</c:userShapes>' if out else ""


def workbook(spec) -> bytes:
    """Lembar data di balik grafik: kolom pertama kategori, kolom berikutnya satu seri."""
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Sheet1"
    sheet.append([spec["unit"] or None, *(s["name"] for s in spec["series"])])
    for i, c in enumerate(spec["cats"]):
        sheet.append([c, *(s["vals"][i] for s in spec["series"])])
    for row in sheet.iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith("="):            # nama buatan pengguna tidak boleh menjadi rumus
                cell.data_type = "s"
    sheet.column_dimensions["A"].width = 24
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


# ---- Salindia ---------------------------------------------------------------

class _Deck:
    def __init__(self, footer, lang, dec):
        self.footer, self.lang, self.dec = footer, lang, dec
        self.slides, self.charts, self.title_only = [], [], None

    def foot(self, n) -> str:
        page = (f'<a:p><a:pPr algn="r"/><a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum"><a:rPr lang="en-US" sz="1000">{_fill("mute")}</a:rPr><a:t>{n}</a:t></a:fld></a:p>')
        return (_box(90, LEFT, HEIGHT - 330000, FULL - 700000, 220000, _paras([self.footer], 10, "mute", lang=self.lang))
                + _box(91, WIDTH - LEFT - 600000, HEIGHT - 330000, 600000, 220000, page))

    def add(self, shapes, layout=2, charts=(), pictures=()):
        self.slides.append(dict(shapes=shapes, layout=layout, charts=list(charts), pictures=list(pictures)))

    def title(self, text, sub, notes, logo):
        high = round(1700000 * struct.unpack(">I", logo[20:24])[0] / struct.unpack(">I", logo[16:20])[0])
        picture = (f'<p:pic><p:nvPicPr><p:cNvPr id="5" name="logo Divo" descr="Divo"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rIdLogo"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
                   f'<p:spPr>{_xfrm(LEFT, 500000, 1700000, high)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
        shapes = picture + _box(2, LEFT, 2000000, FULL, 1500000, _paras([text], 40, "head", True, lang=self.lang), "title", "b")
        shapes += _box(3, LEFT, 3700000, FULL, 1000000, _paras(sub, 18, "mute", lang=self.lang))
        if notes:
            shapes += _box(4, LEFT, 4900000, FULL, 1300000, _paras(notes, 14, "ink", lang=self.lang))
        self.add(shapes, 1, pictures=["rIdLogo"])

    def head(self, title, sub="") -> str:
        out = _box(2, LEFT, 260000, FULL, 560000, _paras([title], 24, "head", True, lang=self.lang), "title", "b")
        return out + (_box(3, LEFT, 870000, FULL, 270000, _paras([sub], 13, "mute", lang=self.lang)) if sub else "")

    def chart(self, title, sub, spec, notes):
        notes = [x for x in [spec.get("note"), *notes] if x]
        low = min(1100000, 190000 * sum(math.ceil(len(x) / 175) or 1 for x in notes))
        high = HEIGHT - 1200000 - low - 420000
        self.charts.append(spec)
        k = len(self.charts)
        frame = (f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="10" name="grafik {k}" descr="{_t(title + " " + sub)}"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>'
                 f'{_xfrm(LEFT, 1180000, FULL, high, "p:xfrm")}<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
                 f'<c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rIdC{k}"/></a:graphicData></a:graphic></p:graphicFrame>')
        foot = _box(11, LEFT, 1180000 + high + 40000, FULL, low, _paras(notes, 11, "mute", lang=self.lang)) if notes else ""
        self.add(self.head(title, sub) + frame + foot, charts=[k])

    def tables(self, t, notes=()):
        """Satu tabel, dipecah ke beberapa salindia bila barisnya atau kolomnya terlalu banyak."""
        cols = list(range(len(t["cols"])))
        parts = [cols] if len(cols) <= 11 else [[0, *cols[i:i + 10]] for i in range(1, len(cols), 10)]
        cell = lambda v: v if isinstance(v, str) else number(v, self.dec)
        for part in parts:
            sub = dict(t, cols=[t["cols"][i] for i in part])
            rows = [[cell(r[i]) for i in part] for r in t["rows"]]
            size, widths, top, heights = _sizes(sub, rows, FULL)
            start, room = 0, HEIGHT - 1150000 - 420000 - (600000 if notes else 0) - top
            while start < len(rows) or not rows:
                end, used = start, 0
                while end < len(rows) and (end == start or used + heights[end] <= room):
                    used += heights[end]
                    end += 1
                chunk = [(rows[i], i in t["bold"]) for i in range(start, end)]
                title = t["title"] if start == 0 else say(T("{0} (lanjutan)", t["title"]), self.lang)
                shapes = self.head(title) + _table(10, sub, chunk, (size, widths, top, heights[start:end]), LEFT, 1050000, self.lang)
                if notes and end >= len(rows) and part is parts[-1]:
                    shapes += _box(11, LEFT, 1050000 + top + used + 80000, FULL, 500000, _paras(list(notes), 11, "mute", lang=self.lang))
                self.add(shapes)
                start = end
                if not rows:
                    break


def _build(blocks, footer, lang, dec) -> tuple:
    deck = _Deck(footer, lang, dec)
    logo = merek.png("logo.svg", 640)
    notes, waiting = [], []                                             # teks yang menunggu salindia berikutnya
    if blocks and blocks[0]["t"] == "judul":
        head, rest = blocks[0], blocks[1:]
        lead = []
        while rest and rest[0]["t"] == "p":
            lead.append(rest.pop(0)["text"])
        deck.title(head["text"], head["sub"], lead, logo)
        blocks = rest
    for x in blocks:
        if x["t"] in ("p", "kecil"):
            waiting.append(x["text"])
        elif x["t"] == "tabel":
            deck.tables(x["table"], waiting)
            waiting = []
        elif x["t"] == "gambar":
            v = dict(x["view"], kind=x.get("kind", ""))
            title, sub, notes = v.get("title", ""), v.get("sub", ""), list(x.get("notes", []))
            spec = _spec(v, lang, dec)
            tables = [t for t in x.get("tables", []) if t["rows"]]
            if spec:
                deck.chart(title, sub, spec, waiting + notes)
                waiting, notes = [], []
            elif v.get("what") == "sankey":
                waiting.append(say(T("Diagram aliran tidak bisa dibuat sebagai grafik PowerPoint yang bisa diedit, jadi tidak disertakan."), lang))
            for i, t in enumerate(tables):
                deck.tables(t, waiting + notes if i == len(tables) - 1 else [])
            if tables:
                waiting = []
            elif not spec and v.get("what") != "sankey":
                waiting += notes
    if waiting:                                                          # tidak ada lagi salindia untuk menampungnya
        deck.add(deck.head(say(T("Catatan"), lang)) + _box(10, LEFT, 1100000, FULL, 4800000, _paras(waiting, 14, lang=lang)))
    return deck, logo


# ---- Berkas -----------------------------------------------------------------

def _theme() -> str:
    slots = dict(dk1="000000", lt1="FFFFFF", dk2=PALETTE["head"], lt2="F3F4F6", **{f"accent{i + 1}": PALETTE[f"s{i}"] for i in range(6)}, hlink="4D7C0F", folHlink="6A4CE2")
    colors = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in slots.items())
    font = '<a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/>'
    solid = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    return (f'{TOP}<a:theme {A} name="Divo"><a:themeElements><a:clrScheme name="Divo">{colors}</a:clrScheme>'
            f'<a:fontScheme name="Divo"><a:majorFont>{font}</a:majorFont><a:minorFont>{font}</a:minorFont></a:fontScheme>'
            f'<a:fmtScheme name="Divo"><a:fillStyleLst>{solid * 3}</a:fillStyleLst><a:lnStyleLst>{("<a:ln w=" + chr(34) + "9525" + chr(34) + ">" + solid + "</a:ln>") * 3}</a:lnStyleLst>'
            f'<a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>" * 3}</a:effectStyleLst><a:bgFillStyleLst>{solid * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def _tree(shapes) -> str:
    return f'<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{shapes}</p:spTree>'


def _placeholder(n, kind, y, h) -> str:
    index = "" if kind == "title" else ' idx="1"'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{n}" name="{kind}"/><p:cNvSpPr/><p:nvPr><p:ph type="{kind}"{index}/></p:nvPr></p:nvSpPr><p:spPr>{_xfrm(LEFT, y, FULL, h)}</p:spPr>'
            f'<p:txBody><a:bodyPr {MARGIN}/><a:lstStyle/><a:p><a:endParaRPr lang="id-ID"/></a:p></p:txBody></p:sp>')


def write(path, blocks, footer="", lang="id", dec=",") -> None:
    """Menulis blok laporan (sudah diterjemahkan) menjadi berkas .pptx."""
    deck, logo = _build(blocks, footer, lang, dec)
    style = lambda size, color, bold: f'<a:lvl1pPr><a:defRPr sz="{size}" b="{bold}">{_fill(color)}<a:latin typeface="+mn-lt"/></a:defRPr></a:lvl1pPr>'
    clr = 'bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"'
    master = (f'{TOP}<p:sldMaster {P}><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>{_tree(_placeholder(2, "title", 260000, 560000) + _placeholder(3, "body", 1180000, 5000000))}</p:cSld>'
              f'<p:clrMap {clr}/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/><p:sldLayoutId id="2147483650" r:id="rId2"/></p:sldLayoutIdLst>'
              f'<p:txStyles><p:titleStyle>{style(2400, "head", 1)}</p:titleStyle><p:bodyStyle>{style(1400, "ink", 0)}</p:bodyStyle><p:otherStyle>{style(1400, "ink", 0)}</p:otherStyle></p:txStyles></p:sldMaster>')
    layout = lambda kind, name: f'{TOP}<p:sldLayout {P} type="{kind}" preserve="1"><p:cSld name="{name}">{_tree(_placeholder(2, "title", 260000, 560000))}</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'
    count = len(deck.slides)
    parts = {
        "_rels/.rels": _rels([("rId1", "officeDocument", "ppt/presentation.xml")]),
        "ppt/presentation.xml": (f'{TOP}<p:presentation {P}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>'
                                 + "".join(f'<p:sldId id="{256 + i}" r:id="rId{10 + i}"/>' for i in range(count))
                                 + f'</p:sldIdLst><p:sldSz cx="{WIDTH}" cy="{HEIGHT}"/><p:notesSz cx="{HEIGHT}" cy="{WIDTH}"/></p:presentation>'),
        "ppt/_rels/presentation.xml.rels": _rels([("rId1", "slideMaster", "slideMasters/slideMaster1.xml"), ("rId2", "theme", "theme/theme1.xml")]
                                                 + [(f"rId{10 + i}", "slide", f"slides/slide{i + 1}.xml") for i in range(count)]),
        "ppt/theme/theme1.xml": _theme(),
        "ppt/slideMasters/slideMaster1.xml": master,
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": _rels([("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"), ("rId2", "slideLayout", "../slideLayouts/slideLayout2.xml"),
                                                               ("rId3", "theme", "../theme/theme1.xml")]),
        "ppt/slideLayouts/slideLayout1.xml": layout("title", "Judul"),
        "ppt/slideLayouts/slideLayout2.xml": layout("titleOnly", "Judul saja"),
    }
    for i in (1, 2):
        parts[f"ppt/slideLayouts/_rels/slideLayout{i}.xml.rels"] = _rels([("rId1", "slideMaster", "../slideMasters/slideMaster1.xml")])
    types = [("ppt/presentation.xml", "presentationml.presentation.main"), ("ppt/slideMasters/slideMaster1.xml", "presentationml.slideMaster"), ("ppt/theme/theme1.xml", "theme"),
             ("ppt/slideLayouts/slideLayout1.xml", "presentationml.slideLayout"), ("ppt/slideLayouts/slideLayout2.xml", "presentationml.slideLayout")]
    binary = {}
    for k, spec in enumerate(deck.charts, 1):
        xml = chart_xml(spec, bool(spec.get("marks") or spec.get("numbers")))        # mengisi spec["range"] sebelum digambari
        links = [("rId1", "package", f"../embeddings/Microsoft_Excel_Worksheet{k}.xlsx")]
        if spec.get("marks") or spec.get("numbers"):
            shapes = drawing_xml(spec, lang)
            if shapes:
                parts[f"ppt/drawings/drawing{k}.xml"] = shapes
                links.append(("rId2", "chartUserShapes", f"../drawings/drawing{k}.xml"))
                types.append((f"ppt/drawings/drawing{k}.xml", "drawingml.chartshapes"))
            else:
                xml = chart_xml(spec, False)
        parts[f"ppt/charts/chart{k}.xml"] = xml
        parts[f"ppt/charts/_rels/chart{k}.xml.rels"] = _rels(links)
        binary[f"ppt/embeddings/Microsoft_Excel_Worksheet{k}.xlsx"] = workbook(spec)
        types.append((f"ppt/charts/chart{k}.xml", "drawingml.chart"))
    for i, s in enumerate(deck.slides, 1):
        parts[f"ppt/slides/slide{i}.xml"] = f'{TOP}<p:sld {P}><p:cSld>{_tree(s["shapes"] + deck.foot(i))}</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
        parts[f"ppt/slides/_rels/slide{i}.xml.rels"] = _rels([("rId1", "slideLayout", f"../slideLayouts/slideLayout{s['layout']}.xml")]
                                                             + [(f"rIdC{k}", "chart", f"../charts/chart{k}.xml") for k in s["charts"]]
                                                             + [(x, "image", "../media/logo.png") for x in s["pictures"]])
        types.append((f"ppt/slides/slide{i}.xml", "presentationml.slide"))
    binary["ppt/media/logo.png"] = logo
    content = (f'{TOP}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
               '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
               f'<Default Extension="xlsx" ContentType="{TYPE}spreadsheetml.sheet"/>'
               + "".join(f'<Override PartName="/{name}" ContentType="{TYPE}{kind}+xml"/>' for name, kind in types) + "</Types>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content)
        for name, text in parts.items():
            z.writestr(name, text)
        for name, data in binary.items():
            z.writestr(name, data, zipfile.ZIP_STORED)
