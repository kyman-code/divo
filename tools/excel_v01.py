"""Membuat file Excel pemeriksaan v0.1.

    python tools/excel_v01.py HASIL.xlsx [laporan-uji.xml]

Rumus dihitung oleh pustaka `formulas`, terpisah dari Divo, lalu nilainya disimpan di file supaya
terlihat juga di aplikasi yang tidak menghitung ulang.
"""
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import xlsxwriter

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from divo import __version__, at  # noqa: E402
from divo.example import (ADD, BIO, CCS, CEMENT, CLINKER, COAL, GRID, HIGH, LOW, NEW, OLD, STONE, WHR,  # noqa: E402
                          example_results)
from divo.physics import unit_invest  # noqa: E402

YEAR = 2040                      # tahun yang dihitung ulang di lembar "Cek tangan"
CHECK = "Harga karbon"
COPY = "Harga karbon (salinan)"
COLORS = {"Acuan": "#257de0", "Harga karbon": "#f47230", "Rencana analis": "#00b894", "Target terlalu ketat": "#f2a600"}
UJI = [
    ("V-01", "Setiap persamaan dicek dengan hitungan tangan", "test_v01"),
    ("V-02", "Biaya dan emisi dibandingkan dengan implementasi terpisah dari manual acuan", "test_v02"),
    ("V-03", "Hasil optimasi dihitung ulang dengan accounting", "test_v03"),
    ("V-04", "Neraca aliran dan kapasitas", "test_v04"),
    ("V-05", "Batas yang bertentangan disebut nama dan tahunnya", "test_v05"),
    ("V-08", "Hasil contoh sama dengan hasil acuan", "test_v08"),
]


def col(i):
    return xlsxwriter.utility.xl_col_to_name(i)


def build(path, results, tests, cached):
    wb = xlsxwriter.Workbook(path)
    F = lambda **k: wb.add_format({"font_name": "Arial", "font_size": 10, "valign": "top", **k})
    f = dict(text=F(), wrap=F(text_wrap=True), title=F(bold=True, font_size=14), head=F(bold=True, font_size=11),
             th=F(bold=True, bg_color="#E1E0D9", border=1, border_color="#C3C2B7", text_wrap=True),
             n0=F(num_format='#,##0;-#,##0;"-"'), n1=F(num_format='#,##0.0;-#,##0.0;"-"'), n3=F(num_format='#,##0.000;-#,##0.000;"-"'),
             pct=F(num_format='0.0%;-0.0%;"-"'), pct6=F(num_format="0.000000%"), year=F(num_format="0", align="left"),
             i0=F(num_format='[=0]"-";General', font_color="#0000FF"), ipct=F(num_format="0.0%", font_color="#0000FF"),
             link=F(num_format='#,##0.0;-#,##0.0;"-"', font_color="#008000"), ok=F(bold=True), warn=F(bold=True, font_color="#B00020"),
             note=F(italic=True, font_color="#52514E", text_wrap=True))

    def sheet(name, widths, freeze=None):
        ws = wb.add_worksheet(name)
        ws.hide_gridlines(2)
        for i, w in enumerate(widths):
            ws.set_column(i, i, w, f["text"])
        if freeze:
            ws.freeze_panes(*freeze)
        return ws

    def formula(ws, r, c, text, fmt):
        ws.write_formula(r, c, text, fmt, cached.get((ws.name.upper(), f"{col(c)}{r + 1}"), 0))

    def head(ws, r, names, c=0):
        for i, n in enumerate(names):
            ws.write(r, c + i, n, f["th"])

    first = results["Acuan"].project
    years = list(first.years)

    # ---- Baca dulu
    ws = sheet("Baca dulu", [26, 96])
    ws.write(0, 0, f"Divo v{__version__}: pemeriksaan mesin hitung", f["title"])
    ws.write(1, 0, "ILUSTRASI. Biaya, stok, dan permintaan di file ini adalah contoh, bukan data resmi.", f["warn"])
    rows = [("Yang diperiksa", "Pabrik semen kecil, 2025 sampai 2050, dihitung dengan mode optimasi dan mode accounting."),
            ("Langkah 1", "Lembar Ringkasan: apakah arah emisi, biaya, dan pilihan teknologinya masuk akal menurut Anda?"),
            ("Langkah 2", "Lembar Banding mode: hasil optimasi dan salinannya di accounting harus sama."),
            ("Langkah 3", f"Lembar Cek tangan: emisi dan biaya {YEAR} dihitung ulang dengan rumus Excel. Klik selnya untuk melihat rumusnya."),
            ("Langkah 4", "Lembar Kegagalan: apakah penjelasan target yang mustahil mudah dipahami?"),
            ("Lembar lain", "Masukan memuat semua data contoh. Lembar yang diawali Data memuat hasil lengkap. Hasil uji memuat uji otomatis."),
            ("Warna angka", "Biru = data masukan. Hijau = diambil dari hasil Divo. Hitam = dihitung dengan rumus di lembar ini."),
            ("Satuan", "Bahan dalam ribu ton (kt), panas dalam TJ, listrik dalam GWh, emisi dalam kt CO2, uang dalam ribu USD."),
            ("Emisi bersih negatif", "Terjadi bila CO2 biomassa yang ditangkap lebih besar daripada CO2 fosil dan proses yang masih lepas."),
            ("Biaya tujuan", "Yang diminimalkan solver: cicilan pabrik baru tahun itu, operasi, energi, bahan, dan pajak karbon, setelah subsidi."),
            ("Biaya sistem", "Cicilan semua pabrik yang dibangun sejak 2025, ditambah operasi, energi, dan bahan. Pajak dan subsidi tidak termasuk.")]
    for i, (a, b) in enumerate(rows):
        ws.write(3 + i, 0, a, f["head"])
        ws.write(3 + i, 1, b, f["wrap"])
    head(ws, 16, ["Perhitungan", "Isi"])
    about = {"Acuan": "Optimasi, tanpa harga karbon.",
             "Harga karbon": "Optimasi. Harga karbon naik dari 0 menjadi 10 USD/ton (2030) dan 110 USD/ton (2050); biomassa boleh sampai 30%.",
             COPY: "Accounting. Keputusan disalin dari hasil optimasi di atas.",
             "Rencana analis": "Accounting. Pangsa teknologi ditentukan sendiri, dengan harga karbon yang sama.",
             "Target terlalu ketat": "Optimasi dengan batas emisi 100 kt di 2050 dan CCS maksimal 300 kt. Sengaja dibuat mustahil."}
    for i, (a, b) in enumerate(about.items()):
        ws.write(17 + i, 0, a, f["text"])
        ws.write(17 + i, 1, b, f["wrap"])

    # ---- Data (ditulis setelah lembar baca, tetapi posisinya diketahui dulu)
    tables = {}

    def data_ref(name, column, scenario, year):
        cols, n = tables[name]
        rng = lambda c: f"'{name}'!${col(cols.index(c))}$2:${col(cols.index(c))}${n + 1}"
        return f"SUMIFS({rng(column)},{rng('perhitungan')},{scenario},{rng('tahun')},{year})"

    long = {"Data emisi": "emisi_total", "Data biaya": "biaya", "Data neraca": "neraca", "Data aktivitas": "aktivitas",
            "Data pembangunan": "pembangunan"}
    content = {}
    for name, key in long.items():
        rows = [dict(perhitungan=s, **x) for s, r in results.items() for x in r.tables[key]
                if key != "aktivitas" or x["kapasitas"] > 1e-9]
        content[name] = rows
        tables[name] = (list(rows[0]), len(rows))

    # ---- Ringkasan
    ws = sheet("Ringkasan", [30] + [9] * len(years), (3, 1))
    ws.write(0, 0, "Ringkasan hasil", f["title"])
    ws.write(1, 0, "ILUSTRASI, bukan data resmi", f["warn"])
    row, places = 2, {}
    for title, table, column in (("Emisi bersih Scope 1 (kt CO2)", "Data emisi", "scope1"),
                                 ("Emisi listrik Scope 2 (kt CO2)", "Data emisi", "scope2"),
                                 ("CO2 tertangkap (kt CO2)", "Data emisi", "ditangkap"),
                                 ("Biaya sistem (ribu USD)", "Data biaya", "biaya_sistem")):
        ws.write(row, 0, title, f["th"])
        for i, y in enumerate(years):
            ws.write_number(row, i + 1, y, f["th"])
        for j, s in enumerate(results):
            ws.write(row + 1 + j, 0, s, f["text"])
            for i in range(len(years)):
                c = col(i + 1)
                formula(ws, row + 1 + j, i + 1, "=" + data_ref(table, column, f"$A{row + 2 + j}", f"{c}${row + 1}"), f["n0"])
        places[title] = row
        row += len(results) + 2
    top = row
    ws.write(row, 0, f"Produksi klinker, {CHECK} (kt)", f["th"])
    for i, y in enumerate(years):
        ws.write_number(row, i + 1, y, f["th"])
    for j, t in enumerate((OLD, NEW, CCS)):
        ws.write(row + 1 + j, 0, t, f["text"])
        made = results[CHECK].series("aktivitas", "aktivitas", teknologi=t)
        for i, y in enumerate(years):
            ws.write_number(row + 1 + j, i + 1, made[y], f["n0"])
    row += 5

    def chart(kind, title, first_row, count, colors, unit, at_col, names, subtype=None):
        ch = wb.add_chart({"type": kind, **({"subtype": subtype} if subtype else {})})
        for j, (label, color) in enumerate(zip(names, colors)):
            r = first_row + 1 + label[0]
            s = {"name": ["Ringkasan", r, 0], "categories": ["Ringkasan", first_row, 1, first_row, len(years)],
                 "values": ["Ringkasan", r, 1, r, len(years)]}
            if kind == "line":
                s["line"] = {"color": color, "width": 2}
            else:
                s.update(fill={"color": color}, border={"color": "#FFFFFF", "width": 0.75}, gap=35)
            ch.add_series(s)
        font = {"name": "Arial", "size": 9, "color": "#52514E"}
        ch.set_title({"name": title, "name_font": {"name": "Arial", "size": 11, "bold": True}, "overlay": False})
        ch.set_x_axis({"num_font": font, "interval_unit": 5, "interval_tick": 5, "label_position": "low", "line": {"color": "#C3C2B7"}})
        ch.set_y_axis({"num_font": font, "name": unit, "name_font": {**font, "bold": False}, "num_format": "#,##0",
                       "major_gridlines": {"visible": True, "line": {"color": "#E1E0D9", "width": 0.75}}, "line": {"none": True}})
        ch.set_legend({"position": "bottom", "font": font})
        ch.set_size({"width": 620, "height": 330})
        ws.insert_chart(row, at_col, ch)

    names = [(i, s) for i, s in enumerate(results) if s != COPY]
    chart("line", "Emisi bersih Scope 1", places["Emisi bersih Scope 1 (kt CO2)"], 4, [COLORS[s] for _, s in names], "kt CO2", 0, names)
    chart("column", f"Produksi klinker menurut kiln, {CHECK}", top, 3, ["#257de0", "#f47230", "#00b894"], "kt klinker", 8,
          [(i, t) for i, t in enumerate((OLD, NEW, CCS))], "stacked")
    ws.write(row + 18, 0, f"{COPY} tidak digambar karena sama dengan {CHECK}.", f["text"])

    # ---- Banding mode
    ws = sheet("Banding mode", [9] + [13] * 9, (5, 1))
    ws.write(0, 0, "Optimasi dibandingkan dengan salinannya di accounting", f["title"])
    ws.write(1, 0, "Selisih terbesar", f["head"])
    ws.write(2, 0, "Syarat lulus V-03: selisih energi dan emisi maksimal 0,1%.", f["text"])
    groups = (("Emisi Scope 1 (kt CO2)", "Data emisi", "scope1"), ("CO2 energi (kt CO2)", "Data emisi", "co2_energi"),
              ("Biaya tujuan (ribu USD)", "Data biaya", "tujuan"))
    ws.write(4, 0, "Tahun", f["th"])
    n = len(years)
    for g, (title, table, column) in enumerate(groups):
        base = 1 + 3 * g
        head(ws, 4, [f"{title}, optimasi", "accounting", "selisih"], base)
        for i, y in enumerate(years):
            r = 5 + i
            ws.write_number(r, 0, y, f["year"])
            formula(ws, r, base, "=" + data_ref(table, column, f'"{CHECK}"', f"$A{r + 1}"), f["n1"])
            formula(ws, r, base + 1, "=" + data_ref(table, column, f'"{COPY}"', f"$A{r + 1}"), f["n1"])
            a, b = f"{col(base)}{r + 1}", f"{col(base + 1)}{r + 1}"
            formula(ws, r, base + 2, f"=IF({a}=0,0,ABS({b}-{a})/ABS({a}))", f["pct6"])
        formula(ws, 1, base + 2, f"=MAX({col(base + 2)}6:{col(base + 2)}{5 + n})", f["pct6"])

    # ---- Cek tangan
    r0, p = results[CHECK], results[CHECK].project
    ws = sheet("Cek tangan", [25, 11, 11, 12, 12, 12, 12, 12, 12, 12, 12, 13, 13, 13])
    ws.write(0, 0, f"Hitung ulang tahun {YEAR}, {CHECK}", f["title"])
    ws.write(1, 0, "Keputusan (aktivitas dan kapasitas baru) diambil dari Divo. Energi, emisi, dan biaya di bawah dihitung ulang oleh Excel.", f["text"])
    ws.write(3, 0, "Data umum", f["head"])
    gen = [("Harga batu bara (USD/GJ)", at(p.flow[COAL].price, YEAR)), ("Harga biomassa (USD/GJ)", at(p.flow[BIO].price, YEAR)),
           ("Harga listrik (USD/MWh)", at(p.flow[GRID].price, YEAR)), ("Harga batu kapur (USD/t)", at(p.flow[STONE].price, YEAR)),
           ("Harga bahan tambahan (USD/t)", at(p.flow[ADD].price, YEAR)), ("Harga karbon (USD/t CO2)", at(p.carbon_price, YEAR)),
           ("Faktor emisi batu bara (t/GJ)", at(p.flow[COAL].ef_fossil, YEAR)), ("Faktor emisi biomassa (t/GJ)", at(p.flow[BIO].ef_bio, YEAR)),
           ("CO2 proses (t/t klinker)", 0.52), ("Batu kapur (t/t klinker)", 1.55), ("Permintaan semen (kt)", at(p.flow[CEMENT].demand, YEAR))]
    g = {}
    for i, (label, v) in enumerate(gen):
        ws.write(4 + i, 0, label, f["text"])
        ws.write_number(4 + i, 1, v, F(num_format="0.0000", font_color="#0000FF") if v < 1 else f["i0"])
        g[label.split(" (")[0]] = f"$B${5 + i}"

    x, stock = r0.decisions[YEAR], r0.stocks[YEAR]
    r = 17
    ws.write(r, 0, "Kiln", f["head"])
    head(ws, r + 1, ["Teknologi", "Dibangun", "Tahun kinerja", "Klinker (kt), dari Divo", "Panas 2025 (GJ/t)", "Panas 2050 (GJ/t)", "Panas dipakai (GJ/t)",
                     "Porsi biomassa, dari Divo", "Batu bara (TJ)", "Biomassa (TJ)", "Tertangkap", "CO2 bersih (kt)", "Listrik (MWh/t)", "Operasi (USD/t)"])
    kilns = [s for s in sorted(stock) if s.tech in (OLD, NEW, CCS) and x.get(("X", s), 0) > 1e-6]
    k0 = r + 2
    for i, s in enumerate(kilns):
        t, q = p.tech[s.tech], k0 + i
        heat, e = t.mixes[0].need, q + 1
        a = x[("X", s)]
        fuel = {k: x.get(("F", s, "panas", k), 0.0) for k in (COAL, BIO)}
        ws.write(q, 0, s.tech, f["text"])
        ws.write_number(q, 1, s.built, f["year"])
        ws.write_number(q, 2, s.perf, f["year"])
        ws.write_number(q, 3, a, f["link"])
        ws.write_number(q, 4, at(heat, 2025), f["i0"])
        ws.write_number(q, 5, at(heat, 2050), f["i0"])
        formula(ws, q, 6, f"=E{e}+(F{e}-E{e})*MAX(0,C{e}-2025)/25", f["n3"])
        ws.write_number(q, 7, fuel[BIO] / sum(fuel.values()), F(num_format="0.0%", font_color="#008000"))
        formula(ws, q, 8, f"=D{e}*G{e}*(1-H{e})", f["n1"])
        formula(ws, q, 9, f"=D{e}*G{e}*H{e}", f["n1"])
        ws.write_number(q, 10, at(t.capture, s.perf), f["ipct"])
        formula(ws, q, 11, f"=(1-K{e})*(D{e}*{g['CO2 proses']}+I{e}*{g['Faktor emisi batu bara']})-K{e}*J{e}*{g['Faktor emisi biomassa']}", f["n3"])
        ws.write_number(q, 12, at(t.inputs[GRID], s.perf), f["i0"])
        ws.write_number(q, 13, at(t.opex, YEAR), f["i0"])
    k1 = k0 + len(kilns) - 1
    K = lambda c: f"{c}{k0 + 1}:{c}{k1 + 1}"

    r = k1 + 2
    ws.write(r, 0, "Penggilingan dan pembangkit", f["head"])
    head(ws, r + 1, ["Teknologi", "Dibangun", "Tahun kinerja", "Aktivitas, dari Divo", "Klinker (t/t)", "Bahan tambahan (t/t)", "Listrik dipakai (MWh/t)",
                     "Listrik dihasilkan", "Operasi (USD/satuan)"])
    others = [s for s in sorted(stock) if s.tech in (HIGH, LOW, WHR) and x.get(("X", s), 0) > 1e-6]
    m0 = r + 2
    for i, s in enumerate(others):
        t, q = p.tech[s.tech], m0 + i
        ws.write(q, 0, s.tech, f["text"])
        ws.write_number(q, 1, s.built, f["year"])
        ws.write_number(q, 2, s.perf, f["year"])
        ws.write_number(q, 3, x[("X", s)], f["link"])
        for c, v in ((4, t.inputs.get(CLINKER, 0)), (5, t.inputs.get(ADD, 0)), (6, t.inputs.get(GRID, 0)), (7, t.outputs.get(GRID, 0)), (8, at(t.opex, YEAR))):
            ws.write_number(q, c, v, f["i0"])
    m1 = m0 + len(others) - 1
    M = lambda c: f"{c}{m0 + 1}:{c}{m1 + 1}"

    r = m1 + 2
    ws.write(r, 0, "Kapasitas baru dan retrofit", f["head"])
    head(ws, r + 1, ["Teknologi", "Asal", "", "Kapasitas, dari Divo", "Investasi (USD per satuan)", "Umur (tahun)", "Diskonto", "Cicilan (ribu USD)"])
    news = [(k, v) for k, v in sorted(x.items(), key=str) if k[0] in "RM" and v > 1e-6]
    b0 = r + 2
    for i, (k, v) in enumerate(news):
        q, e = b0 + i, b0 + i + 1
        tech, src = (k[1], None) if k[0] == "R" else (k[2], k[1])
        inv, _, life, disc = unit_invest(p, tech, YEAR, src.tech if src else None)
        ws.write(q, 0, tech, f["text"])
        ws.write(q, 1, f"{src.tech} {src.built}" if src else "baru", f["text"])
        ws.write_number(q, 3, v, f["link"])
        ws.write_number(q, 4, inv, f["i0"])
        ws.write_number(q, 5, life, f["i0"])
        ws.write_number(q, 6, disc, f["ipct"])
        formula(ws, q, 7, f"=D{e}*E{e}*G{e}*(1+G{e})^F{e}/((1+G{e})^F{e}-1)", f["n1"])
    b1 = b0 + len(news) - 1

    r = b1 + 2
    ws.write(r, 0, "Perbandingan", f["head"])
    head(ws, r + 1, ["Besaran", "Excel", "Divo", "Selisih"])
    emi = next(e for e in r0.tables["emisi_total"] if e["tahun"] == YEAR)
    cost = next(c for c in r0.tables["biaya"] if c["tahun"] == YEAR)
    bal = {b["aliran"]: b for b in r0.tables["neraca"] if b["tahun"] == YEAR}
    power = f"SUMPRODUCT({K('D')},{K('M')})+SUMPRODUCT({M('D')},{M('G')})-SUMPRODUCT({M('D')},{M('H')})"
    lines = [
        ("Klinker dibuat (kt)", f"=SUM({K('D')})", bal[CLINKER]["produksi"]),
        ("Klinker dipakai (kt)", f"=SUMPRODUCT({M('D')},{M('E')})", bal[CLINKER]["pakai"]),
        ("Semen dibuat (kt)", f'=SUMIF({M("E")},">0",{M("D")})', bal[CEMENT]["produksi"]),
        ("Permintaan semen (kt)", f"={g['Permintaan semen']}", bal[CEMENT]["permintaan"]),
        ("Batu bara (TJ)", f"=SUM({K('I')})", bal[COAL]["beli"]),
        ("Biomassa (TJ)", f"=SUM({K('J')})", bal[BIO]["beli"]),
        ("Listrik dibeli (GWh)", f"={power}", bal[GRID]["beli"]),
        ("Emisi bersih Scope 1 (kt CO2)", f"=SUM({K('L')})", emi["scope1"]),
        ("Cicilan pabrik baru (ribu USD)", f"=SUM(H{b0 + 1}:H{b1 + 1})", cost["cicilan_baru"]),
        ("Operasi (ribu USD)", f"=SUMPRODUCT({K('D')},{K('N')})+SUMPRODUCT({M('D')},{M('I')})", cost["operasi"]),
    ]
    c0 = r + 2
    at_row = {}
    for i, (label, text, v) in enumerate(lines):
        at_row[label.split(" (")[0]] = c0 + i + 1
        ws.write(c0 + i, 0, label, f["text"])
        formula(ws, c0 + i, 1, text, f["n1"])
        ws.write_number(c0 + i, 2, v, f["link"])
    q = c0 + len(lines)
    A = at_row
    more = [("Energi dan bahan (ribu USD)", f"=B{A['Batu bara']}*{g['Harga batu bara']}+B{A['Biomassa']}*{g['Harga biomassa']}+B{A['Listrik dibeli']}*{g['Harga listrik']}"
             f"+B{A['Klinker dibuat']}*{g['Batu kapur']}*{g['Harga batu kapur']}+SUMPRODUCT({M('D')},{M('F')})*{g['Harga bahan tambahan']}", cost["energi_bahan"]),
            ("Pajak karbon (ribu USD)", f"=B{A['Emisi bersih Scope 1']}*{g['Harga karbon']}", cost["pajak_karbon"]),
            ("Biaya tujuan (ribu USD)", f"=B{A['Cicilan pabrik baru']}+B{A['Operasi']}+B{q + 1}+B{q + 2}", cost["tujuan"])]
    for i, (label, text, v) in enumerate(more):
        ws.write(q + i, 0, label, f["text"])
        formula(ws, q + i, 1, text, f["n1"])
        ws.write_number(q + i, 2, v, f["link"])
    last = q + len(more)
    for i in range(c0, last):
        formula(ws, i, 3, f"=IF(C{i + 1}=0,ABS(B{i + 1}),ABS(B{i + 1}-C{i + 1})/ABS(C{i + 1}))", f["pct6"])
    ws.write(last + 1, 0, "Selisih terbesar", f["head"])
    formula(ws, last + 1, 3, f"=MAX(D{c0 + 1}:D{last})", f["pct6"])

    # ---- Kegagalan
    bad = results["Target terlalu ketat"]
    ws = sheet("Kegagalan", [10, 34, 24, 16, 18, 60], (6, 0))
    ws.write(0, 0, "Penjelasan target yang mustahil", f["title"])
    ws.write(1, 0, f"Tahun pertama yang gagal: {bad.conflicts[0]['tahun']}. Batas yang saling mengunci tahun itu:", f["head"])
    ws.write(2, 0, "; ".join(bad.conflicts[0]["batas"]) + ".", f["text"])
    ws.write(3, 0, "Bila salah satu batas itu cukup dilonggarkan, tahun tersebut bisa dihitung. Tabel berisi pelanggaran terkecil yang tidak bisa dihindari.", f["text"])
    head(ws, 5, ["Tahun", "Batas yang dilanggar", "Arah", "Besar", "Satuan"])
    for i, v in enumerate(bad.violations):
        ws.write_number(6 + i, 0, v["tahun"], f["year"])
        ws.write(6 + i, 1, v["batas"], f["text"])
        ws.write(6 + i, 2, v["arah"], f["text"])
        ws.write_number(6 + i, 3, v["besar"], f["n1"])
        ws.write(6 + i, 4, v["satuan"], f["text"])
    ws.write(7 + len(bad.violations), 0, bad.notes[0], f["text"])

    # ---- Masukan
    ws = sheet("Masukan", [28, 20, 22, 12, 12, 12, 12, 12, 12, 12, 12])
    ws.write(0, 0, "Data masukan contoh", f["title"])
    ws.write(1, 0, "ILUSTRASI. Faktor emisi bahan bakar dan kalsinasi dari IPCC 2006; angka lain dibuat untuk contoh.", f["warn"])
    head(ws, 3, ["Aliran", "Satuan", "Jenis", "Harga 2025", "Harga 2050", "CO2 fosil", "CO2 biogenik", "Scope 2 2025", "Scope 2 2050", "Permintaan 2025", "Permintaan 2050"])
    for i, k in enumerate(p.flows):
        ws.write(4 + i, 0, k.name, f["text"])
        ws.write(4 + i, 1, k.unit, f["text"])
        ws.write(4 + i, 2, k.kind, f["text"])
        cells = [None if k.price is None else at(k.price, y) for y in (2025, 2050)] + [at(k.ef_fossil, 2025), at(k.ef_bio, 2025)]
        cells += [at(k.ef_scope2, y) for y in (2025, 2050)] + [at(k.demand, y) for y in (2025, 2050)]
        for c, v in enumerate(cells):
            if v is None:
                ws.write(4 + i, 3 + c, "tidak dibeli", f["text"])
            else:
                ws.write_number(4 + i, 3 + c, v, F(num_format='0.0000;-0.0000;"-"', font_color="#0000FF") if 0 < v < 1 else f["i0"])
    r = 6 + len(p.flows)
    head(ws, r, ["Teknologi", "Proses", "Kapasitas awal (tahun: kt)", "Panas 2025", "Panas 2050", "Tertangkap", "Investasi", "Operasi", "Umur", "Diskonto", "Bisa dibangun"])
    for i, t in enumerate(p.techs):
        q = r + 1 + i
        ws.write(q, 0, t.name, f["text"])
        ws.write(q, 1, t.process, f["text"])
        ws.write(q, 2, ", ".join(f"{y}: {c:g}" for y, c in t.existing.items()) or "-", f["wrap"])
        need = t.mixes[0].need if t.mixes else 0
        for c, v in enumerate((at(need, 2025), at(need, 2050), None, at(t.invest, 2025), at(t.opex, 2025), t.life)):
            if v is not None:
                ws.write_number(q, 3 + c, v, f["i0"])
        ws.write_number(q, 5, at(t.capture, 2025), f["ipct"])
        ws.write_number(q, 9, t.discount, f["ipct"])
        ws.write(q, 10, "ya" if t.buildable else "tidak", f["text"])
    r += len(p.techs) + 3
    head(ws, r, ["Pemakaian dan hasil", "Aliran", "Arah", "Per satuan"])
    for t in p.techs:
        for way, d in (("pakai", t.inputs), ("hasil", t.outputs)):
            for k, v in d.items():
                r += 1
                ws.write(r, 0, t.name, f["text"])
                ws.write(r, 1, k, f["text"])
                ws.write(r, 2, way, f["text"])
                ws.write_number(r, 3, at(v, 2025), f["i0"])
    r += 3
    head(ws, r, ["Retrofit ke", "Dari", "", "Investasi"])
    for t in p.techs:
        for z in t.retrofits:
            r += 1
            ws.write(r, 0, t.name, f["text"])
            ws.write(r, 1, z.source, f["text"])
            ws.write_number(r, 3, at(z.invest, 2025), f["i0"])
    r += 3
    head(ws, r, ["Batas maksimum", "Perhitungan", "", "2025", "2035", "2050"])
    for s, res in results.items():
        if s == COPY:
            continue
        for z in res.project.limits:
            r += 1
            ws.write(r, 0, z.name, f["wrap"])
            ws.write(r, 1, s, f["text"])
            for c, y in enumerate((2025, 2035, 2050)):
                v = at(z.max, y)
                ws.write_number(r, 3 + c, v, f["ipct"] if v < 1 else f["i0"])

    # ---- Hasil uji
    ws = sheet("Hasil uji", [9, 70, 12, 12])
    ws.write(0, 0, "Uji otomatis mesin hitung", f["title"])
    head(ws, 2, ["Kode", "Yang diuji", "Jumlah uji", "Lulus"])
    for i, (code, text, _) in enumerate(UJI):
        n_all, n_ok = tests.get(code, (0, 0))
        ws.write(3 + i, 0, code, f["head"])
        ws.write(3 + i, 1, text, f["wrap"])
        ws.write_number(3 + i, 2, n_all, f["n0"])
        ws.write_number(3 + i, 3, n_ok, f["n0"])
    q = 4 + len(UJI)
    for i, text in enumerate((
            "V-02 memakai 80 kasus acak: 40 dengan efisiensi tetap persis seperti rumus manual, 40 dengan efisiensi menurut tahun pasang.",
            "Pembanding ditulis terpisah dari manual, tetapi solvernya juga HiGHS. Yang diuji adalah rumus dan susunan model.",
            "Hasil belum pernah dibandingkan dengan program asli dari manual acuannya.",
            "V-08 baru membandingkan Divo dengan hasil pertamanya sendiri. Hasil itu menunggu pengesahan pemilik produk.")):
        ws.write(q + i, 1, text, f["note"])

    # ---- Lembar data
    for name, rows in content.items():
        cols = tables[name][0]
        ws = sheet(name, [22] + [15] * (len(cols) - 1), (1, 1))
        head(ws, 0, cols)
        for i, x_ in enumerate(rows):
            for c, k in enumerate(cols):
                v = x_[k]
                if isinstance(v, str):
                    ws.write(i + 1, c, v, f["text"])
                else:
                    ws.write_number(i + 1, c, v, f["year"] if k in ("tahun", "dibangun", "kinerja") else f["n3"])
        ws.autofilter(0, 0, len(rows), len(cols) - 1)
    wb.close()


def recalc(path):
    """Menghitung semua rumus di luar Divo dan di luar Excel."""
    import formulas
    model = formulas.ExcelModel().loads(path).finish()
    out = {}
    for key, cell in model.calculate().items():
        if hasattr(cell, "ranges") and cell.ranges and ":" not in str(key).split("!")[-1]:
            place = cell.ranges[0]
            v = cell.value[0, 0]
            out[place["sheet"].upper(), place["ref"]] = v if isinstance(v, str) else float(v)
    return out


def read_tests(path):
    out = {}
    for case in ET.parse(path).iter("testcase"):
        where = case.get("classname", "") + "." + case.get("name", "")
        code = next((c for c, _, tag in UJI if tag in where.split(".")[-1]), None) or ("V-01" if "test_v01" in where else "V-08")
        total, ok = out.get(code, (0, 0))
        out[code] = (total + 1, ok + (len(case) == 0))
    return out


if __name__ == "__main__":
    target = Path(sys.argv[1])
    tests = read_tests(sys.argv[2]) if len(sys.argv) > 2 else {}
    results = example_results()
    with tempfile.TemporaryDirectory() as d:
        first = os.path.join(d, "a.xlsx")
        build(first, results, tests, {})
        cached = recalc(first)
    build(str(target), results, tests, cached)
    print("Ditulis:", target, "| rumus dihitung:", len(cached))
