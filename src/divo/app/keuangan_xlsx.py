"""Lembar Excel mode Keuangan dengan rumus hidup (D5-7).

Asumsi, Dasar, dan Arus kas datang dari hitungan yang sama dengan layar (`finance.evaluate` yang menulis rumus). Indikator
dirumuskan di sini. Risiko dan Perbandingan berisi angka, karena tiap barisnya adalah satu hitungan tersendiri.
"""
from __future__ import annotations

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .. import finance as fin
from ..bahasa import T, walk
from ..lembar import kolom

SHEETS = dict(baca=T("Baca dulu"), asumsi=T("Asumsi##lembar"), dasar=T("Dasar"), arus=T("Arus kas"), indikator=T("Indikator"), risiko=T("Risiko"), banding=T("Perbandingan"))
NUMBER = '#,##0.0;-#,##0.0;"-"'
PLAIN = Font(name="Arial", size=10)
BOLD = Font(name="Arial", size=10, bold=True)
INPUT = Font(name="Arial", size=10, color="0000FF")
HEAD = PatternFill("solid", fgColor="F3F4F6")
TINY = "0.000001"


def write(path, d, cfg, info, lang: str, dec: str) -> None:
    say = lambda x: str(walk([x], lang, dec)[0]) if x is not None else ""
    names = {k: say(v) for k, v in SHEETS.items()}
    out = fin.evaluate(d, cfg, write={k: names[k] for k in ("asumsi", "dasar", "arus")})
    wb = Workbook()
    wb.remove(wb.active)
    ws = {k: wb.create_sheet(n) for k, n in names.items()}

    def put(sheet, r, c, value, font=PLAIN, fmt=None):
        cell = ws[sheet].cell(r, c, value)
        cell.font = font
        if fmt:
            cell.number_format = fmt
        return cell

    def text(sheet, r, c, value, font=PLAIN):
        """Teks selalu teks, juga bila diawali tanda sama dengan."""
        cell = put(sheet, r, c, say(value), font)
        cell.data_type = "s"
        return cell

    def number(x):
        return x.v if x.f is None else "=" + x.f

    for sheet in ("asumsi", "dasar", "arus"):
        for r, (label, kind, cells, note) in enumerate(out.book.lembar[sheet], 1):
            text(sheet, r, 1, label, BOLD if kind in ("judul", "tahun", "jumlah") else PLAIN)
            for i, x in enumerate(cells):
                font = INPUT if kind == "isian" and x.f is None else BOLD if kind in ("tahun", "jumlah") else PLAIN
                put(sheet, r, i + 2, number(x), font, "0" if kind == "tahun" else "General" if kind == "isian" else NUMBER)
            if note:
                text(sheet, r, 3, note)
            if kind in ("judul", "tahun"):
                for c in range(1, max(len(cells) + 2, 4)):
                    ws[sheet].cell(r, c).fill = HEAD
    _indicators(put, text, out, cfg, len(out.years))
    _risks(put, text, d, cfg)
    _compare(put, text, d, cfg)
    _cover(put, text, info)
    for k, sheet in ws.items():
        sheet.column_dimensions["A"].width = 100 if k == "baca" else 52
        for c in range(2, sheet.max_column + 1):
            sheet.column_dimensions[kolom(c)].width = 40 if k == "baca" else 22 if k in ("risiko", "banding", "indikator") else 13
        if k in ("dasar", "arus"):
            sheet.freeze_panes = "B2"
    ws["baca"].column_dimensions["A"].width = 24
    ws["baca"].column_dimensions["B"].width = 100
    wb.save(path)


def _head(put, text, sheet, r, labels):
    for c, label in enumerate(labels, 1):
        text(sheet, r, c, label, BOLD).fill = HEAD


def _indicators(put, text, out, cfg, n):
    parties = [p for p in fin.PARTIES if p == "pabrik" or any(abs(v) > 1e-9 for v in out.flows[p])]
    covered = [k for k, debt in out.debt.items() if any(v > 0 for v in debt)]
    _head(put, text, "indikator", 1, [T("Pihak"), "NPV", "IRR", T("Balik modal (tahun)")])
    helper = len(parties) + len(covered) + 6
    found = fin.indicators(out, cfg)["pihak"]
    years = out.year_row
    for i, p in enumerate(parties):
        r, flows = i + 2, out.rows[p]
        span = flows.rentang
        cum, neg, spent = helper + 1, helper + 2, helper + 3
        for row, label in ((helper, T("Bantu balik modal: {0}", fin.PARTY_NAMES[p])), (cum, T("Arus kumulatif")),
                           (neg, T("Tahun dengan kumulatif negatif")), (spent, T("Tahun dengan pengeluaran"))):
            text("indikator", row, 1, label, BOLD if row == helper else PLAIN)
        for j in range(n):
            c, col = j + 2, kolom(j + 2)
            put("indikator", cum, c, f"={flows[j].f}" if not j else f"={kolom(c - 1)}{cum}+{flows[j].f}", fmt=NUMBER)
            put("indikator", neg, c, f"=IF({col}{cum}<-{TINY},{years[j].f},0)", fmt="0")
            put("indikator", spent, c, f"=IF({flows[j].f}<-{TINY},{years[j].f},99999)", fmt="0")
        last = kolom(n + 1)
        low, high = f"MIN(B{spent}:{last}{spent})", f"MAX(B{neg}:{last}{neg})"
        text("indikator", r, 1, fin.PARTY_NAMES[p])
        put("indikator", r, 2, f"={flows[0].f}+NPV({out.refs[p].f}/100,{flows[1].f}:{flows[n - 1].f.rsplit('!', 1)[1]})", fmt=NUMBER)
        # Arus kas yang diawali bertahun-tahun nol sering gagal bila IRR mulai dari tebakan bawaannya, jadi hasil Divo dipakai sebagai tebakan.
        guess = found[p]["irr"] if found[p]["irr"] is not None else 0.1
        put("indikator", r, 3, f'=IF(COUNTIF({span},">{TINY}")*COUNTIF({span},"<-{TINY}")=0,"–",IFERROR(IRR({span},{guess!r}),"–"))', fmt="0.0%")
        put("indikator", r, 4, f'=IF(OR({low}=99999,{high}=0,{high}={years[n - 1].f}),"–",{high}+1-{low})', fmt="0")
        helper += 5
    r = len(parties) + 3
    if covered:
        _head(put, text, "indikator", r, [T("Kemampuan bayar utang"), T("DSCR terendah"), T("DSCR rata-rata")])
    for i, k in enumerate(covered):
        save, debt = out.packrows[k]
        row = helper
        text("indikator", row, 1, T("DSCR per tahun: {0}", k))
        for j in range(n):
            put("indikator", row, j + 2, f'=IF({debt[j].f}>0,{save[j].f}/{debt[j].f},"")', fmt="0.00")
        span = f"B{row}:{kolom(n + 1)}{row}"
        text("indikator", r + 1 + i, 1, T("DSCR {0}", k))
        put("indikator", r + 1 + i, 2, f"=MIN({span})", fmt="0.00")
        put("indikator", r + 1 + i, 3, f"=AVERAGE({span})", fmt="0.00")
        helper += 1


def _risks(put, text, d, cfg):
    rows = fin.risks(d, cfg)["baris"]
    parties = [p for p in fin.PARTIES if p == "pabrik" or any(row["npv"] and abs(row["npv"][p]) > 1e-9 for row in rows)]
    packages = [p["nama"] for p in cfg["paket"]]
    _head(put, text, "risiko", 1, [T("Risiko"), T("Guncangan"), *(T("Perubahan NPV {0}", fin.PARTY_NAMES[p]) for p in parties),
                                   *(T("Penanggung: {0}", k) for k in packages), T("Catatan")])
    for i, row in enumerate(rows):
        r = i + 2
        text("risiko", r, 1, row["nama"])
        if row["nilai"] is not None:
            text("risiko", r, 2, T("{0} {1}", f"{row['nilai']:+g}", row["satuan"]))
        for c, p in enumerate(parties, 3):
            if row["npv"]:
                put("risiko", r, c, row["npv"][p], fmt=NUMBER)
        for c, k in enumerate(packages, 3 + len(parties)):
            if row["npv"]:
                who = row["penanggung"][k]
                text("risiko", r, c, fin.PARTY_NAMES[who] if who else T("sesuai kontrak"))
        if row["catatan"]:
            text("risiko", r, 3 + len(parties) + len(packages), row["catatan"]).alignment = Alignment(wrap_text=True)


def _compare(put, text, d, cfg):
    _head(put, text, "banding", 1, [T("Paket"), T("Skema"), T("NPV Pabrik"), T("IRR Pabrik"), T("Balik modal (tahun)"), T("DSCR terendah")])
    named = dict(campuran=T("Campuran yang dipilih"), modal=T("Modal sendiri"), **fin.SCHEMES)
    r = 2
    for name, ways in fin.compare(d, cfg).items():
        for w in ways:
            text("banding", r, 1, name)
            text("banding", r, 2, named[w["skema"]])
            put("banding", r, 3, w["npv"], fmt=NUMBER)
            put("banding", r, 4, w["irr"] if w["irr"] is not None else "–", fmt="0.0%")
            put("banding", r, 5, w["balik"] if w["balik"] is not None else "–", fmt="0")
            put("banding", r, 6, w["dscr"] if w["dscr"] is not None else "–", fmt="0.00")
            r += 1


def _cover(put, text, info):
    r = 1
    for label, value in info:
        text("baca", r, 1, label, BOLD)
        text("baca", r, 2, value)
        r += 1
    notes = (T("Lembar Asumsi, Dasar, Arus kas, dan Indikator saling terhubung lewat rumus. Ubah angka biru di Asumsi untuk menguji syarat lain."),
             T("Sel guncangan di bagian atas Asumsi bernilai 0 untuk kasus dasar. Isi angkanya untuk melihat dampak satu atau beberapa risiko sekaligus."),
             T("Lembar Dasar berisi selisih dua hasil hitung Divo dalam harga tetap. Lembar Risiko dan Perbandingan berisi angka yang dihitung Divo, bukan rumus."),
             T("Guncangan tidak mengubah pilihan teknologi. Gagal bayar pihak lawan tidak dihitung."),
             T("Angka ini bukan nasihat investasi. Periksa syarat pendanaan yang sebenarnya dengan lembaga keuangan atau penasihat Anda."))
    for i, note in enumerate(notes):
        text("baca", r + 1 + i, 2, note).alignment = Alignment(wrap_text=True, vertical="top")
