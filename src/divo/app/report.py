"""Laporan PDF dan Word dalam satu perintah (F-05).

`compose` menyusun isi sebagai daftar blok. Halaman laporan.html menggambar blok yang sama dengan grafik milik aplikasi,
lalu Edge atau Chrome mencetaknya ke PDF tanpa membuka jendela. Gambar dari halaman itu juga dipakai berkas Word.
"""
from __future__ import annotations

import base64
import math
import os
import shutil
import struct
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from .. import __version__, TAGLINE
from .. import analysis as an
from ..bahasa import J, T, Unit, cap, say, source
from ..book import BASE, unlayer
from ..store import FileError, plant_run
from . import merek
from . import table as cells
from . import results, views
from .objects import EditError

SECTIONS = {"ringkasan": T("Ringkasan"), "emisi": T("Emisi"), "energi": T("Energi dan bahan"), "teknologi": T("Teknologi"), "biaya": T("Biaya"), "manfaat": T("Biaya-manfaat"), "penyebab": T("Penyebab emisi"),
            "abatement": T("Kurva biaya abatement"), "aliran": T("Neraca dan Sankey"), "dasbor": T("Isi dasbor"), "data": T("Skenario dan sumber data"), "catatan": T("Pesan perhitungan")}
MONTHS = [T(m) for m in "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split()]


def number(v, dec=",", sig=5) -> str:
    """Angka yang sama dengan yang tampil di layar."""
    if v is None:
        return "–"
    if not isinstance(v, (int, float)):
        return str(v)
    if not math.isfinite(v):
        return "–"
    places = 0 if v == 0 else min(8, max(0, sig - 1 - math.floor(math.log10(abs(v)))))
    text = f"{v:,.{places}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    text = "0" if text in ("-0", "") else text
    return text.translate(str.maketrans(",.", ".,")) if dec == "," else text


# ---- Isi --------------------------------------------------------------------

def compose(book, runs, order=(), title="", author="", scenarios=(), sections=None, problems=(), plant="") -> list:
    """Daftar blok: {t: judul|h1|h2|p|kecil|tabel|gambar, ...}. `runs`: hasil terbaru setiap skenario.
    Pada banyak pabrik, `runs` adalah total, atau bagian `plant` bila satu pabrik dipilih."""
    names = [r.scenario for r in runs]
    chosen = [s for s in (scenarios or names) if s in names]
    if not chosen:
        raise EditError(T("Belum ada hasil untuk dilaporkan. Hitung dulu skenarionya."))
    want = [s for s in SECTIONS if sections is None or s in sections]
    picked, out, now = [r for r in runs if r.scenario in chosen], [], datetime.now()
    sites = book.plants if not plant else []             # total banyak pabrik: ada perbandingan antarpabrik
    whose = (plant or T("Semua pabrik")) if book.plants else ""
    if plant:
        book = book.for_plant(plant)
    # Tampilan yang butuh data satu pabrik, misalnya kurva abatement, digambar per pabrik
    each = [(p, [plant_run(r, p) for r in runs if p in r.result.get("plants", {})], book.for_plant(p)) for p in sites] or [(plant, runs, book)]
    out.append(dict(t="judul", text=title or T("Laporan {0}", book.name), sub=[x for x in (book.region, whose, author, T("{0} {1} {2}", now.day, MONTHS[now.month - 1], now.year)) if x]))
    if book.note:
        out.append(dict(t="p", text=book.note))

    def view(what, height=300, table=True, runs_=None, book_=None, **c):
        v = views.build(runs if runs_ is None else runs_, book_ or book, what, order, **c)
        out.append(dict(t="gambar", view=v, kind=c.get("kind", ""), height=height, table=table))
        return v

    def every(what, **c):
        for s in chosen:
            view(what, scenario=s, **c)
    end = picked[0].result["tables"]["biaya"][-1]["tahun"]
    first = next((s for s in chosen if s in ("Acuan", "Reference")), chosen[0])
    for part in want:
        at = len(out)
        out.append(dict(t="h1", text=SECTIONS[part]))
        if part == "ringkasan":
            out.append(dict(t="tabel", table=_summary(book, picked)))
            if wider := [r for r in picked if results.wide(r)]:
                out.append(dict(t="p", text=T("Emisi dinyatakan dalam CO2e dengan GWP 100 tahun IPCC {0}. CH4, N2O, dan gas proses sudah termasuk.",
                                                   an.model(wider[0]).p.gwp)))
            if book.boundary:
                out.append(dict(t="p", text=T("Batas model: {0}", book.boundary)))
        elif part == "emisi":
            if len(chosen) > 1:
                view("grafik", measure="emisi", by="skenario", scenarios=chosen, kind="garis")
            if sites:                                    # D6-2: jalur emisi antarpabrik
                every("grafik", measure="emisi", by="pabrik", kind="garis")
            every("grafik", measure="emisi_rinci", by="komponen", kind="garis")
            if "scope2" in results.measures(picked):
                every("grafik", measure="scope2", by="komponen", kind="garis")
        elif part == "energi":
            every("grafik", measure="energi", by="aliran")
            for s in chosen:                             # pembelian per pemasok, untuk aliran yang punya lebih dari satu
                m = an.model(next(r for r in runs if r.scenario == s))
                for k in dict.fromkeys(x.flow for x in m.book.suppliers if x.kind != "rec"):
                    view("grafik", scenario=s, measure="pembelian", by="pemasok", filters={"aliran": k})
        elif part == "teknologi":
            for s in chosen:
                m = an.model(next(r for r in runs if r.scenario == s))
                for k in [k for k in an.products(m) if m.book.flow(k).kind == "produk"][:3]:
                    view("grafik", scenario=s, measure="produksi", by="teknologi", filters={"aliran": k})
                if any(x["cara"] == "dini" for x in m.tables.get("pensiun", ())) or m.tables.get("perpanjangan"):       # hanya bila pergantian asetnya diatur
                    for k in dict.fromkeys(m.p.tech[x["teknologi"]].output for x in m.tables["pensiun"] + m.tables["perpanjangan"]):
                        view("grafik", scenario=s, measure="pensiun", by="komponen", filters={"aliran": k}, kind="batang")
        elif part == "biaya":
            if len(chosen) > 1:
                view("grafik", measure="biaya", by="skenario", scenarios=chosen, kind="garis")
            if sites:
                every("grafik", measure="biaya", by="pabrik", kind="garis")
            every("grafik", measure="biaya", by="komponen")
        elif part == "manfaat":
            if len(chosen) > 1:
                view("manfaat", reference=first, scenarios=chosen, scenario=first)
        elif part == "penyebab":                         # D2-4: wedge tiap lima tahun, lalu penyebab di tahun terakhir
            others = [s for s in chosen if s != first]
            for s in others:
                v = view("penyebab", scenario=s, mode="acuan", reference=first, year=end, chart="wedge")
                years = v["data"]["wedge"]["tahun"]           # gambarnya semua tahun, bukan hanya tahun terakhir
                v["sub"] = T("{0} terhadap {1}, {2} sampai {3}", s, first, years[0], years[-1])
                v["tables"] = [t | dict(rows=[r for r in t["rows"] if int(r[0]) % 5 == 0 or r[0] == str(end)]) for t in v["tables"][2:]]
                v = view("penyebab", scenario=s, mode="acuan", reference=first, year=end, chart="sebab")
                v["tables"] = v["tables"][:2]
            if not others:
                view("penyebab", scenario=first, mode="tahun")
        elif part == "abatement":
            for p, mine, one in each:
                for way in ("urut", "sendiri"):              # D3-1 lalu D3-2: berurutan, kemudian satu per satu
                    v = view("abatement", runs_=mine, book_=one, scenario=first, year=min(end, book.base_year + 5), cara=way)
                    if p:
                        v["sub"] = J(", ", [x for x in (p, v.get("sub")) if x])
        elif part == "aliran":
            for s in chosen:
                view("sankey", height=360, table=False, scenario=s, year=end)
                view("neraca", scenario=s, year=end)
        elif part == "dasbor":
            for t in book.board:
                c = dict(t["choice"])
                for p, mine, one in (each if t["what"] in views.PER_PLANT else [("", runs, book)]):
                    v = views.build(mine, one, t["what"], order, **c)
                    title, sub = t["title"] or v.get("title", ""), v.get("sub", "")
                    sub = "" if sub.lower() in title.lower() else sub
                    if p and t["what"] in views.PER_PLANT:
                        sub = J(", ", [x for x in (p, sub) if x])
                    out.append(dict(t="gambar", view=v | dict(title=title, sub=sub), kind=c.get("kind", ""), height=max(260, min(420, t["height"])), table=True))
        elif part == "data":
            out += _data(book, picked)
        elif part == "catatan":
            out += _messages(picked, problems)
        if len(out) == at + 1:
            out.pop()                                    # bagian yang tidak punya isi tidak ditulis
    for x in out:
        if x["t"] == "gambar":
            x["tables"] = [brief(t) for t in x["view"].get("tables", [])] if x["table"] else []
            x["notes"] = x["view"].get("notes", [])
    return out


def brief(t) -> dict:
    """Tabel per tahun disingkat ke tiap lima tahun, dan kolom satuan yang berulang dibuang, supaya muat di kertas."""
    cols, rows = t["cols"], t["rows"]
    years = [i for i, c in enumerate(cols) if c[1] == "num" and c[0].isdigit()]
    keep = list(range(len(cols)))
    if len(years) > 9:
        keep = [i for i in keep if i not in years or i in (years[0], years[-1]) or int(cols[i][0]) % 5 == 0]
    if not years and len(cols) > 6:
        keep = [i for i in keep if cols[i][0] in ("Total masuk", "Total keluar") or cols[i][1] == "text" or any(r[i] for r in rows)]
        keep = [i for i in keep if not cols[i][0].startswith("Satuan ") and (cols[i][1] != "text" or any(r[i] for r in rows))]
    return t | dict(cols=[cols[i] for i in keep], rows=[[r[i] for i in keep] for r in rows])


def _summary(book, runs) -> dict:
    m0 = an.model(runs[0])
    rate, (k, unit) = m0.p.social_discount, (1.0, book.money)
    rows = []
    x = {r["skenario"]: r for r in an.cost_benefit([an.model(r) for r in runs], runs[0].scenario)["baris"]}
    for r in runs:
        e = [y | dict(scope1=y.get("scope1_co2e", y["scope1"])) for y in r.result["tables"]["emisi_total"]]
        t = x.get(r.scenario, {}).get("jumlah")
        rows.append([r.scenario, cap(T(r.mode)), e[0]["scope1"], e[-1]["scope1"], 100 * (e[-1]["scope1"] - e[0]["scope1"]) / e[0]["scope1"] if e[0]["scope1"] else None,
                     sum(y["scope1"] + y["scope2"] for y in e), k * sum(t[p] for p in an.PARTS) if t else None, T("Melanggar batas") if r.result["violations"] else T("Semua batas terpenuhi")])
    y0, y1 = m0.years[0], m0.years[-1]
    return views.table(T("Hasil setiap skenario, {0} sampai {1}", y0, y1), [(T("Skenario"), "text"), (T("Mode"), "text"), T("Scope 1 {0} ({1})", y0, Unit(book.emission_unit)), T("Scope 1 {0} ({1})", y1, Unit(book.emission_unit)), T("Perubahan (%)"),
                       T("Scope 1 dan 2 kumulatif ({0})", Unit(book.emission_unit)), T("Nilai kini biaya sistem ({0}, diskonto {1}%)", Unit(unit), an.number(100 * rate)), (T("Batas"), "text")], rows)


def _data(book, runs) -> list:
    out, chosen = [dict(t="h2", text=T("Skenario"))], {r.scenario for r in runs}
    own = lambda name: sum(len(cells) for key, cells in book.cells.items() if unlayer(key)[0] == name)     # termasuk isian per pabrik
    rows = [[s.name, T(BASE) if s.parent == BASE else s.parent, ", ".join(s.sources), cap(T(s.mode)), own(s.name), s.note] for s in book.scenarios if s.name in chosen]
    out.append(dict(t="tabel", table=views.table(T("Skenario yang dilaporkan"), [(T("Skenario"), "text"), (T("Induk"), "text"), (T("Digabung dari"), "text"), (T("Mode"), "text"), T("Data yang diubah"), (T("Catatan"), "text")], rows)))
    by, empty, none = {}, 0, T("(sumber belum diisi)")
    for s, got in book.cells.items():
        if unlayer(s)[0] == BASE or unlayer(s)[0] in chosen:
            for a, v in got.items():
                src = source((v.source or "").strip())
                empty += not src
                by.setdefault(src or none, {}).setdefault(a.var, []).append(a.name or T("Proyek"))
    out.append(dict(t="h2", text=T("Sumber data")))
    rows = [[src, J("; ", [T("{0} ({1} dan lainnya)" if len(set(n)) > 6 else "{0} ({1})", T(var), J(", ", list(dict.fromkeys(n))[:6])) for var, n in used.items()]), sum(map(len, used.values()))]
            for src, used in sorted(by.items(), key=lambda x: (x[0].startswith("("), -sum(map(len, x[1].values()))))]
    fuels = {}
    for f in book.flows:
        if f.fuel and (x := next((x for x in book.fuels if x.name == f.fuel), None)):
            fuels.setdefault(source(x.source) or none, []).append(T("{0} dari {1}", f.name, x.name))
    rows += [[src, T("nilai kalor dan faktor emisi ({0})", J(", ", n)), len(n)] for src, n in fuels.items()]
    out.append(dict(t="tabel", table=views.table(T("Asal setiap data masukan"), [(T("Sumber"), "text"), (T("Dipakai untuk"), "text"), T("Jumlah data")], rows)))
    if empty:
        out.append(dict(t="kecil", text=T("{0} data belum punya keterangan sumber.", empty)))
    times = "; ".join(f"{r.scenario} {r.time[:16].replace('T', ' ')}" for r in runs)
    versions = ", ".join(f"{k} {v}" for k, v in runs[0].versions.items()) if getattr(runs[0], "versions", None) else f"Divo {__version__}"
    out.append(dict(t="kecil", text=T("Dihitung: {0}. Perangkat lunak: {1}.", times, versions)))
    return out


def _messages(runs, problems) -> list:
    from .results import warnings
    rows = [[r.scenario, T("Salah") if w["level"] == "salah" else T("Periksa"), w["text"]] for r in runs for w in warnings(r)]
    rows += [[p["scenario"], T("Salah") if p["level"] == "salah" else T("Periksa"), T("{0}: {1}", p["place"], p["text"]) if p["place"] else p["text"]] for p in problems]
    return [dict(t="tabel", table=views.table(T("Pesan saat data diperiksa dan dihitung"), [(T("Skenario"), "text"), (T("Tingkat"), "text"), (T("Pesan"), "text")], rows))] if rows else []


# ---- Mencetak ---------------------------------------------------------------

def browsers() -> list:
    folders = [os.environ.get(v) for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    found = [str(p) for f in folders if f for p in (Path(f) / "Microsoft/Edge/Application/msedge.exe", Path(f) / "Google/Chrome/Application/chrome.exe") if p.is_file()]
    return found + [p for n in ("msedge", "chrome", "chromium", "google-chrome") if (p := shutil.which(n))]


def render(url: str, pdf: Path, timeout=120) -> None:
    """Membuka `url` tanpa jendela dan mencetaknya ke `pdf`."""
    tried, folder = "", tempfile.mkdtemp(prefix="divo-cetak-")
    try:
        for exe in browsers():
            tmp = Path(folder) / "laporan.pdf"
            try:
                subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-background-networking", f"--user-data-dir={Path(folder) / 'profil'}",
                                "--no-pdf-header-footer", "--virtual-time-budget=30000", "--run-all-compositor-stages-before-draw", f"--print-to-pdf={tmp}", url],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            except (OSError, subprocess.TimeoutExpired) as e:
                tried = type(e).__name__
                continue
            if tmp.is_file() and tmp.stat().st_size > 1000:
                pdf.write_bytes(tmp.read_bytes())
                return
        raise FileError(T("PDF tidak berhasil dibuat ({0}). Coba sekali lagi.", tried or T("peramban tidak menghasilkan berkas")) if browsers() else
                        T("Laporan membutuhkan Microsoft Edge atau Google Chrome untuk menggambar grafiknya, dan keduanya tidak ditemukan di komputer ini."))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# ---- Word -------------------------------------------------------------------

_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
LOGO = 1100000                                             # lebar logo di kepala halaman, dalam EMU (3 cm)
PAGE = 9638                                                # lebar isi A4 dengan tepi 2 cm, dalam seperdua puluh poin


def _t(x) -> str:
    return escape("".join(c for c in str(x) if c >= " " or c in "\t"))


def _p(text, style="", extra="") -> str:
    props = (f'<w:pStyle w:val="{style}"/>' if style else "") + extra
    return f'<w:p>{f"<w:pPr>{props}</w:pPr>" if props else ""}<w:r><w:t xml:space="preserve">{_t(text)}</w:t></w:r></w:p>'


def _table(t, dec) -> str:
    cols, rows = t["cols"], t["rows"]
    size = [max([min(44, len(str(c[0])) * (.55 if c[1] == "num" else 1))] + [min(44 if len(cols) < 5 else 26, len(number(r[i], dec) if c[1] == "num" else str(r[i] or ""))) for r in rows]) + 2 for i, c in enumerate(cols)]
    fs = 18 if len(cols) <= 6 else 16 if len(cols) <= 9 else 14
    # Kata terpanjang di judul kolom dan angka terpanjang tidak boleh terpotong; sisanya dibagi menurut isi
    least = [150 + 5.9 * fs * max([len(w) for w in str(c[0]).split()] + [len(number(r[i], dec)) for r in rows if c[1] == "num"] + [1]) for i, c in enumerate(cols)]
    spare = max(0.0, PAGE - sum(least))
    want = [max(0.0, PAGE * s / sum(size) - m) for s, m in zip(size, least)]
    width = [m + spare * w / (sum(want) or 1) for m, w in zip(least, want)]
    width = [round(w * PAGE / sum(width)) for w in width]

    def cell(i, text, bold=False, head=False):
        right = cols[i][1] == "num"
        return (f'<w:tc><w:tcPr><w:tcW w:w="{width[i]}" w:type="dxa"/>{"<w:shd w:val=%sclear%s w:color=%sauto%s w:fill=%sE9ECEF%s/>" % ((chr(34),) * 6) if head else ""}</w:tcPr><w:p><w:pPr><w:pStyle w:val="Sel"/>'
                f'{"<w:jc w:val=%sright%s/>" % ((chr(34),) * 2) if right else ""}</w:pPr><w:r><w:rPr>{"<w:b/>" if bold else ""}<w:sz w:val="{fs}"/></w:rPr><w:t xml:space="preserve">{_t(text)}</w:t></w:r></w:p></w:tc>')
    out = ('<w:tbl><w:tblPr><w:tblStyle w:val="Kisi"/><w:tblW w:w="%d" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>%s</w:tblGrid>'
           % (PAGE, "".join(f'<w:gridCol w:w="{w}"/>' for w in width)))
    out += '<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' + "".join(cell(i, c[0], True, True) for i, c in enumerate(cols)) + "</w:tr>"
    for n, r in enumerate(rows):
        out += ("<w:tr>" if any(len(str(x or "")) > 300 for x in r) else '<w:tr><w:trPr><w:cantSplit/></w:trPr>') + "".join(cell(i, number(r[i], dec) if c[1] == "num" else r[i] or "", n in t["bold"]) for i, c in enumerate(cols)) + "</w:tr>"
    return out + "</w:tbl>"


def _picture(n, png, alt) -> str:
    w, h = struct.unpack(">II", png[16:24])
    cx = 6120000                                         # 17 cm
    cy = round(cx * h / w)
    if cy > 8000000:
        cx, cy = round(cx * 8000000 / cy), 8000000
    return f'<w:p><w:pPr><w:pStyle w:val="Gambar"/></w:pPr>{_drawing(n, f"gambar{n}", alt, cx, cy)}</w:p>'


def _drawing(n, name, alt, cx, cy) -> str:
    a = "http://schemas.openxmlformats.org/drawingml/2006"
    return (f'<w:r><w:drawing><wp:inline xmlns:wp="{a}/wordprocessingDrawing" distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{n + 1}" name="{name}" descr="{_t(alt).replace(chr(34), "&quot;")}"/><a:graphic xmlns:a="{a}/main"><a:graphicData uri="{a}/picture"><pic:pic xmlns:pic="{a}/picture"><pic:nvPicPr><pic:cNvPr id="{n}" name="{name}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="rIdG{n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')


def _styles(lang="id") -> str:
    def style(id_, name, size, extra="", para="", base="Normal", next_="Normal"):
        return (f'<w:style w:type="paragraph" w:styleId="{id_}"{" w:customStyle=%s1%s" % (chr(34), chr(34)) if id_ in ("Sel", "Gambar", "Kecil") else ""}><w:name w:val="{name}"/><w:basedOn w:val="{base}"/><w:next w:val="{next_}"/><w:qFormat/><w:pPr>{para}</w:pPr>'
                f'<w:rPr>{extra}<w:sz w:val="{size}"/></w:rPr></w:style>')
    keep = '<w:keepNext/><w:keepLines/>'
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {_W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/><w:sz w:val="21"/><w:lang w:val="{"id-ID" if lang == "id" else "en-GB"}"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'
            '<w:style w:type="table" w:customStyle="1" w:styleId="Kisi"><w:name w:val="Kisi"/><w:basedOn w:val="TableNormal"/><w:tblPr><w:tblBorders>' + "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="BFC3C7"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
            + '</w:tblBorders></w:tblPr></w:style>' + style("Title", "Title", 44, "<w:b/>", '<w:spacing w:before="0" w:after="60"/>')
            + style("Heading1", "heading 1", 30, "<w:b/>", keep + '<w:spacing w:before="360" w:after="100"/><w:outlineLvl w:val="0"/>') + style("Heading2", "heading 2", 24, "<w:b/>", keep + '<w:spacing w:before="240" w:after="60"/><w:outlineLvl w:val="1"/>')
            + style("Caption", "caption", 19, "<w:b/>", '<w:keepNext/><w:spacing w:before="140" w:after="60"/>') + style("Sel", "Sel tabel", 18, "", '<w:spacing w:before="10" w:after="10" w:line="240" w:lineRule="auto"/>')
            + style("Gambar", "Gambar", 21, "", '<w:spacing w:before="60" w:after="60" w:line="240" w:lineRule="auto"/>') + style("Kecil", "Keterangan", 18, '<w:color w:val="595F64"/>', '<w:spacing w:after="80"/>') + "</w:styles>")


def docx(path: Path, blocks: list, images: dict, dec=",", footer="", lang="id") -> None:
    """Menulis blok yang sama ke Word. `images`: {nomor blok: PNG}."""
    body, media = [], []
    logo = merek.png("logo.svg", 480)
    high = round(LOGO * struct.unpack(">I", logo[20:24])[0] / struct.unpack(">I", logo[16:20])[0])
    for i, x in enumerate(blocks):
        if x["t"] == "judul":
            body += [_p(x["text"], "Title"), _p("  |  ".join(x["sub"]), "Kecil")]
        elif x["t"] in ("h1", "h2"):
            body.append(_p(x["text"], "Heading1" if x["t"] == "h1" else "Heading2"))
        elif x["t"] in ("p", "kecil"):
            body.append(_p(x["text"], "Kecil" if x["t"] == "kecil" else ""))
        elif x["t"] == "tabel":
            body += [_p(x["table"]["title"], "Caption"), _table(x["table"], dec), _p("", "Kecil")]
        else:
            v = x["view"]
            body.append(_p(v.get("title", "") + (f", {v['sub']}" if v.get("sub") else ""), "Heading2"))
            if i in images:
                media.append(images[i])
                body.append(_picture(len(media), images[i], f"{v.get('title', '')} {v.get('sub', '')}"))
            for t in x["tables"]:
                if t["rows"]:
                    body += [_p(t["title"], "Caption"), _table(t, dec), _p("", "Kecil")]
            body += [_p(n, "Kecil") for n in x["notes"]]
    ink = merek.colors()["merek"].lstrip("#").upper()
    field = lambda code: f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {code} </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    top = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    parts = {
        "[Content_Types].xml": top + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
        + "".join(f'<Override PartName="/word/{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{k}+xml"/>' for n, k in (("document", "document.main"), ("styles", "styles"), ("header1", "header"), ("footer1", "footer"))) + "</Types>",
        "_rels/.rels": top + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": top + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/styles" Target="styles.xml"/><Relationship Id="rId2" Type="{rel}/footer" Target="footer1.xml"/><Relationship Id="rId3" Type="{rel}/header" Target="header1.xml"/>'
        + "".join(f'<Relationship Id="rIdG{n}" Type="{rel}/image" Target="media/gambar{n}.png"/>' for n in range(1, len(media) + 1)) + "</Relationships>",
        "word/_rels/header1.xml.rels": top + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdG0" Type="{rel}/image" Target="media/logo.png"/></Relationships>',
        "word/header1.xml": top + f'<w:hdr {_W}><w:p><w:pPr><w:pStyle w:val="Kecil"/><w:pBdr><w:bottom w:val="single" w:sz="8" w:space="6" w:color="{ink}"/></w:pBdr><w:tabs><w:tab w:val="right" w:pos="{PAGE}"/></w:tabs></w:pPr>{_drawing(0, "logo", "Divo", LOGO, high)}<w:r><w:tab/></w:r><w:r><w:t>{TAGLINE}</w:t></w:r></w:p></w:hdr>',
        "word/styles.xml": _styles(lang),
        "word/footer1.xml": top + f'<w:ftr {_W}><w:p><w:pPr><w:pStyle w:val="Kecil"/><w:tabs><w:tab w:val="right" w:pos="{PAGE}"/></w:tabs></w:pPr><w:r><w:t xml:space="preserve">{_t(footer)}</w:t></w:r><w:r><w:tab/></w:r>{field("PAGE")}<w:r><w:t xml:space="preserve"> {say(T("dari##halaman"), lang)} </w:t></w:r>{field("NUMPAGES")}</w:p></w:ftr>',
        "word/document.xml": top + f'<w:document {_W}><w:body>{"".join(body)}<w:sectPr><w:headerReference w:type="default" r:id="rId3"/><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1500" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>'}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(name, text)
        z.writestr("word/media/logo.png", logo, zipfile.ZIP_STORED)
        for n, png in enumerate(media, 1):
            z.writestr(f"word/media/gambar{n}.png", png, zipfile.ZIP_STORED)


def decode(images: dict) -> dict:
    """{nomor: PNG} dari yang dikirim halaman laporan."""
    out = {}
    for i, x in (images or {}).items():
        data = base64.b64decode(str(x).partition("base64,")[2])
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            out[int(i)] = data
    return out


__all__ = ["SECTIONS", "browsers", "cells", "compose", "decode", "docx", "number", "render"]
