"""Uji Expression, tahap 5 PRD v1.1 (T6): setiap fungsi dihitung tangan, lalu ratusan kasus acak dibandingkan dengan kalkulator terpisah."""
import inspect
import json
import math
import random
import re

import numpy as np
import pytest

import rumus_v10
from divo import expression, links, practice, references, store
from divo.app import table
from divo.app.objects import EditError
from divo.app.server import Api
from divo.app.session import Session
from divo.bahasa import english, formula, say
from divo.book import BASE, View
from divo.expression import FUNCTIONS, FormulaError, Scope, SeriesError, _eval, compile_formula, evaluate, tidy
from divo.schema import ASSUMPTION, FLOW, SUPPLIER, TECH, Addr

LAT = Addr(ASSUMPTION, "Latihan", "nilai")


def hitung(raw, cell="latihan", lang="id"):
    r = practice.run(raw, cell, lang)
    assert "error" not in r, (raw, say(r["error"], "id"))
    return dict(zip(r["years"], r["values"]))


def salah(raw, cell="latihan"):
    r = practice.run(raw, cell)
    assert "error" in r, raw
    return say(r["error"], "id"), raw[slice(*r["at"])] if r["at"] else None


# ---- Setiap fungsi, hitungan tangan. Kotak latihan: Latihan 40 di 2025; PDB 100 di 2025 menjadi 200 di 2050 -----------------------

@pytest.mark.parametrize("raw, want", [
    ("Interp(2030, 50, 2050, 80)", {2025: 40, 2027: 44, 2030: 50, 2040: 65, 2050: 80}),
    ("Interp(2030, 50)", {2026: 42, 2030: 50, 2050: 50}),
    ("Interp(2030, 50, 2040, 80, 10%)", {2040: 80, 2041: 88, 2042: 96.8}),
    ("Interp(2025, 999, 2030, 50)", {2025: 40, 2026: 42}),                       # nilai tahun dasar tidak bisa ditimpa dari skenario
    ("Interp(2020, 1, 2030, 50)", {2026: 42}),
    ("LinForecast([Data lama])", {2030: 80, 2050: 140}), ("Interp([Kiln baru:Investasi])", {2026: 44.4, 2050: 150}),
    ("Step(2030, 50, 2040, 80)", {2029: 40, 2030: 50, 2039: 50, 2040: 80, 2050: 80}),
    ("Smooth(2035, 70, 2045, 80)", {2030: 57.5, 2035: 70, 2040: 77.5, 2050: 80}),  # parabola lewat (−1, 40), (0, 70), (1, 80): 70 + 20t − 10t²
    ("Data(2030, 50, 2050, 80)", {2029: 0, 2030: 50, 2031: 0, 2050: 80}),
    ("Growth(10%)", {2026: 44, 2027: 48.4}),
    ("Growth(10%, 2027, 0%, 2029, -50%)", {2026: 44, 2028: 44, 2029: 22, 2030: 11}),
    ("GrowthAs([PDB])", {2030: 48, 2050: 80}),
    ("GrowthAs([PDB], 2)", {2050: 160}),
    ("LinForecast(2018, 90, 2020, 96, 2023, 105)", {2030: 126, 2050: 186}),       # tepat di garis: 3 per tahun
    ("LinForecast(2018, 90, 2020, 100, 2022, 104)", {2030: 133}),                 # kuadrat terkecil: 98 + 3,5(t − 2020)
    ("ExpForecast(2020, 10, 2021, 20, 2022, 40)", {2026: 640}),
    ("LogisticForecast(2020, 0, 2021, 20, 2022, 50, 2023, 80, 2024, 100)", {2026: 100 / (1 + 0.25 ** 4)}),    # ln(1/s − 1) = 0 di 2022, kemiringan ln(1/4)
    ("BaseYearValue * 2", {2026: 80, 2050: 80}),
    ("BaseYearValue([PDB])", {2030: 100}),
    ("PrevYearValue + 1", {2026: 41, 2030: 45}),
    ("PrevYearValue([PDB])", {2026: 100, 2030: 116}),
    ("Value([PDB], 2030)", {2026: 120, 2050: 120}),
    ("Value(2025)", {2050: 40}),
    ("BaselineValue * 0.9", {2030: 45, 2040: 63}),
    ("BaselineValue([PDB])", {2050: 200}),
    ("ScenarioValue(Acuan)", {2030: 50, 2040: 70}),
    ("ScenarioValue(Acuan, 2030)", {2050: 50}),
    ("Remainder(100)", {2030: 35, 2050: 15}),                                     # 100 − 35 − biomassa (25 menjadi 50)
    ("Sum", {2030: 65, 2050: 85}),
    ("Sum([PDB])", {2026: 204, 2027: 312}),
    ("Sum([PDB], 2026)", {2050: 204}),
    ("Sum([PDB], 2026, 2027)", {2050: 212}),
    ("Share([Produksi pabrik A])", {2030: 100 * 30 / 110, 2050: 20}),
    ("If(Year < 2030, 10, 20)", {2029: 10, 2030: 20}),
    ("If(Year < 2030, 10, Year < 2040, 15, 20)", {2029: 10, 2030: 15, 2040: 20}),
    ("If(Year >= 2030 And Year < 2040, 1, 0)", {2029: 0, 2030: 1, 2040: 0}),
    ("And(Year >= 2030, Year < 2040)", {2029: 0, 2030: 1, 2040: 0}),
    ("Or(Year < 2030, Year = 2040)", {2029: 1, 2030: 0, 2040: 1}),
    ("Not(Year < 2030)", {2029: 0, 2030: 1}),
    ("Between(Year, 2030, 2040)", {2029: 0, 2030: 1, 2040: 1, 2041: 0}),
    ("Choose(2, 10, 20, 30)", {2030: 20}),
    ("Choose(9, 10, 20, 30)", {2030: 30}),
    ("Lookup(Linear, [PDB], 100, 10, 200, 20)", {2030: 12, 2050: 20}),
    ("Lookup(Step, [PDB], 100, 10, 150, 20)", {2030: 10, 2040: 20}),
    ("Min(50, 80, [PDB])", {2030: 50}), ("Max(50, 80, [PDB])", {2030: 120}),
    ("Constrain([PDB], 0, 150)", {2030: 120, 2050: 150}), ("Constrain(-80, 50)", {2030: -50}),
    ("Abs(-5)", {2030: 5}), ("Round(2.5)", {2030: 2}), ("Round(12.345, -2)", {2030: 12.35}), ("Round(1234567, 3)", {2030: 1235000}),
    ("Floor(2.8)", {2030: 2}), ("Floor(-2.2)", {2030: -3}), ("Ceil(2.2)", {2030: 3}), ("Int(2.8)", {2030: 2}), ("Int(-2.8)", {2030: -2}),
    ("Sqrt(16)", {2030: 4}), ("Ln(Exp(2))", {2030: 2}), ("Log(1000)", {2030: 3}), ("Exp(0)", {2030: 1}),
    ("250 * ConvUnits(GWh, GJ)", {2030: 900000}), ("ConvUnits(USD/GJ, USD/MWh)", {2030: 3.6}),
    ('Excel("data.xlsx", "Sheet1!B2")', {2030: 50}),
    ("Interp(data.xlsx, Sheet1!A2:B4)", {2026: 42, 2035: 57.5, 2050: 80}),
    ("BaseYear + 0 * EndYear", {2030: 2025}), ("FirstScenarioYear - LastHistoricalYear", {2030: 1}),
    ("[Kiln baru:Investasi] * 0.5", {2030: 95}), ("[Kiln baru:Investment, USD/kg]", {2050: 0.15}),
    ("100 * 5%", {2030: 5}), ("-2^2", {2030: -4}), ("2^3^2", {2030: 512}), ("10 - 4 - 3", {2030: 3}),
    ("1 + 2 = 3", {2030: 1}), ("Not 1 = 2", {2030: 1}), ("0.1 + 0.2 = 0.3", {2030: 1}),
    ("If(1 = 1, 7, 1 / 0)", {2030: 7}),                                          # cabang yang tidak dipilih tidak dihitung
    ("Interp(BaseYear, BaseYearValue, 2030, 50) + 1", {2026: 43, 2030: 51}),
])
def test_hitungan_tangan(raw, want):
    got = hitung(raw)
    assert {y: got[y] for y in want} == pytest.approx(want, rel=1e-11)
    assert got[2020] == got[2025] == 40                                           # tahun historis selalu dari Data dasar


def test_parent_dan_satuannya():
    """Harga kontrak PLTS mengikuti harga listrik; satuannya disamakan dengan sel."""
    assert hitung("Parent * 0.9", "pemasok")[2030] == pytest.approx(81)
    assert hitung("Parent(Harga) * 0.9", "pemasok")[2030] == pytest.approx(81)
    assert hitung("[Kiln lama] * 1.2", "kiln")[2050] == pytest.approx(120)         # nama cabang saja: variabel yang sama


def test_semua_fungsi_ada_di_hitungan_tangan_dan_contohnya_jalan():
    src = open(__file__, encoding="utf8").read()
    for name, f in FUNCTIONS.items():
        assert f"{name}" in src
        cell = "pemasok" if name == "Parent" else "latihan"
        text = f.example(name)
        if name == "Remainder":
            assert hitung(text)[2030] == pytest.approx(35)
        elif name in ("And", "Or", "Not", "Between"):
            assert set(hitung(text)[y] for y in range(2026, 2051)) <= {0, 1}
        else:
            hitung(text, cell)


# ---- Pembanding acak -----------------------------------------------------------------------------------------------

def test_rumus_v10_memberi_nilai_yang_sama_persis():
    rnd = random.Random(510)

    def make(d):
        if d == 0 or rnd.random() < .2:
            return rnd.choice([repr(round(rnd.uniform(0, 50), rnd.randint(0, 3))), str(rnd.randint(0, 9)), "tahun", "[PDB]", "[ Harga karbon ]", "1e-3", ".5", "2."])
        a, b = make(d - 1), make(d - 1)
        return rnd.choice([f"{a} + {b}", f"{a}-{b}", f"({a}) * {b}", f"{a} / ({b})", f"-{a}", f"({a})^2", f"({a})**0.5", f"min({a}, {b})", f"max({a},{b}, 3)", f"({a})", f"+{a}", f"2^-{rnd.randint(0, 3)}", f"-({a})^3"])
    look = lambda n, y: {"PDB": 7.25, "Harga karbon": -3.5}[n] + (y - 2025) / 10
    same = failed = 0
    for _ in range(3000):
        text = rnd.choice(["", "="]) + make(rnd.randint(0, 4))
        out = []
        for read, run, err in ((rumus_v10.compile_formula, rumus_v10._eval, rumus_v10.SeriesError), (compile_formula, _eval, SeriesError)):
            try:
                out.append(float(run(read(text), 2031, look)))
            except err:
                out.append(None)
        assert out[0] == out[1], text                                             # persis, bukan hampir sama
        same, failed = same + (out[0] is not None), failed + (out[0] is None)
    assert same > 2000 and failed > 20


def test_deret_waktu_acak_sama_dengan_kalkulator_terpisah():
    """Interp, Step, Smooth, dan tren dibandingkan dengan numpy; Growth dengan perkalian satu per satu."""
    rnd = random.Random(511)
    years = np.arange(2026, 2051)
    for _ in range(300):
        n = rnd.randint(1, 5)
        ts = sorted(rnd.sample(range(2026, 2051), n))
        vs = [round(rnd.uniform(1, 200), 2) for _ in ts]
        pairs = ", ".join(f"{t}, {v}" for t, v in zip(ts, vs))
        xs, ys = [2025, *ts], [40.0, *vs]
        near = lambda text, want: np.testing.assert_allclose([x for y, x in hitung(text).items() if y >= 2026], want, rtol=1e-9, atol=1e-8, err_msg=text)
        rate = rnd.randint(-5, 9)
        line = np.interp(years, xs, ys)
        near(f"Interp({pairs})", line)
        near(f"Interp({pairs}, {rate}%)", np.where(years > ts[-1], ys[-1] * (1 + rate / 100) ** np.maximum(0, years - ts[-1]).astype(float), line))
        near(f"Step({pairs})", [ys[np.searchsorted(xs, y, "right") - 1] for y in years])
        near(f"Data({pairs})", [dict(zip(ts, vs)).get(y, 0) for y in years])
        if n >= 2:
            inside = np.clip(years, 2025, ts[-1])
            c = np.polynomial.Polynomial.fit(xs, ys, min(n, 4))
            near(f"Smooth({pairs})", np.where(years >= ts[-1], ys[-1], c(inside)))
            past = sorted(rnd.sample(range(2000, 2026), n))
            text = ", ".join(f"{t}, {v}" for t, v in zip(past, vs))
            near(f"LinForecast({text})", np.polyval(np.polyfit(np.array(past) - 2000, vs, 1), years - 2000))
            want = np.exp(np.polyval(np.polyfit(np.array(past) - 2000, np.log(vs), 1), years - 2000))
            if want.max() < 1e12:
                near(f"ExpForecast({text})", want)
        g, x, want = rnd.randint(-3, 8), 40.0, []
        turn = rnd.randint(2026, 2050)
        for y in years:
            x *= 1 + (rate if y >= turn else g) / 100
            want.append(x)
        near(f"Growth({g}%, {turn}, {rate}%)", want)


def test_hitungan_acak_sama_dengan_python():
    """Seluruh operator dan fungsi hitungan melawan Python, termasuk logika."""
    rnd = random.Random(512)
    env = {"Min": min, "Max": max, "Abs": abs, "Floor": math.floor, "Ceil": math.ceil, "Int": int, "Sqrt": math.sqrt, "Exp": math.exp, "Ln": math.log, "Log": math.log10,
           "If": lambda t, a, b: a if t else b, "And": lambda *a: float(all(a)), "Or": lambda *a: float(any(a)), "Between": lambda x, a, b: float(a <= x <= b), "Constrain": lambda x, a, b: min(max(x, a), b)}

    def make(d):
        if d == 0 or rnd.random() < .15:
            return rnd.choice([str(round(rnd.uniform(.1, 20), 2)), str(rnd.randint(1, 30)), "Year"])
        a, b, c = make(d - 1), make(d - 1), make(d - 1)
        return rnd.choice([f"({a} + {b})", f"({a} - {b})", f"{a} * {b}", f"({a}) / ({b})", f"Min({a}, {b}, {c})", f"Max({a}, {b})", f"Abs({a} - {b})", f"Floor({a})", f"Ceil({a})", f"Int({a} - {b})",
                           f"Sqrt(Abs({a}))", f"Ln(1 + Abs({a}))", f"Log(1 + Abs({a}))", f"If({a} < {b}, {c}, {a})", f"If(And({a} >= {b}, {c} > 3), {a}, {b})", f"Between({a}, 3, 9)", f"Constrain({a}, 2, 8)", f"If(Or({a} < 2, {b} > 9), 1, 0)"])
    n = 0
    for _ in range(2000):
        text = make(rnd.randint(1, 4))
        try:
            want = eval(text, {"__builtins__": {}}, env | {"Year": 2031.0})
        except (ZeroDivisionError, OverflowError):
            continue
        assert evaluate(compile_formula(text), 2031, Scope()) == pytest.approx(want, rel=1e-9, abs=1e-9), text
        n += 1
    assert n > 1800


# ---- Bahasa penulisan -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("raw, text", [
    ("interp(2030; 50,5; 2050; 80)", "Interp(2030, 50.5, 2050, 80)"),
    ("INTERP( 2030 , 50 )", "Interp( 2030 , 50 )"),
    ("=Kiln baru:Investasi * 0.5", "[Kiln baru:investasi, USD/t] * 0.5"),
    ("PDB * 2", "[PDB] * 2"),
    ("harga karbon + PDB", "[Harga karbon] + [PDB]"),
    ("scenariovalue(acuan)", "ScenarioValue([Acuan])"),
    ("Year * 2", "tahun * 2"),
    ("excel(data.xlsx, Sheet1!B2)", 'Excel("data.xlsx", "Sheet1!B2")'),
])
def test_tulisan_baku(raw, text):
    r = practice.run(raw)
    assert "error" not in r and str.__str__(r["text"]) == text
    assert practice.run(text)["values"] == r["values"]                            # tulisan bakunya berarti sama


def test_tampil_dalam_dua_bahasa_dan_diterima_kembali():
    """T11-4: Kiln baru:Investasi dan Kiln baru:Investment menunjuk data yang sama."""
    code = "[Kiln baru:investasi, USD/t] * If(tahun < 2030, 1, 2)"
    assert formula(code, "id") == "[Kiln baru:Investasi, USD/t] * If(tahun < 2030, 1, 2)"
    assert formula(code, "en") == "[Kiln baru:Investment, USD/t] * If(year < 2030, 1, 2)"
    for lang in ("id", "en"):
        assert str.__str__(practice.run(formula(code, lang))["text"]) == code
    assert formula('Excel("data tahun.xlsx", "A1")', "en") == 'Excel("data tahun.xlsx", "A1")'      # nama berkas tidak pernah diterjemahkan


# ---- T6-4: pesan menunjuk letak salahnya ------------------------------------------------------------------------------

@pytest.mark.parametrize("raw, words, where", [
    ("Interpp(2030, 50)", "Interp?", "Interpp"),
    ("Interp(2030, 50, 2050)", "belum punya nilai", "2050"),
    ("Step(2030, 50, 2040)", "genap", "2040"),
    ("Interp(2050, 50, 2030, 80)", "berurutan", "2030"),
    ("Interp(20.5, 50)", "bukan tahun", "20.5"),
    ("If(Year < 2030, 10", "belum ditutup", "("),
    ("If(Year < 2030, 10)", "pasangan syarat", "If(Year < 2030, 10)"),
    ("(1 + 2", "belum ditutup", "("),
    ("1 + 2)", "kelebihan", ")"),
    ("2 * * 3", "seharusnya ada angka", "*"),
    ("Kiln bru:Investasi", "[Kiln baru]", "Kiln bru:Investasi"),
    ("[Kiln baru]", "[Kiln baru:investasi]", "[Kiln baru]"),
    ("[Kiln baru:Warna]", "tidak punya variabel 'Warna'", "[Kiln baru:Warna]"),
    ("[Kiln baru:Pemakaian]", "butuh rincian", "[Kiln baru:Pemakaian]"),
    ("[PDB, USD]", "tidak punya satuan", "[PDB, USD]"),
    ("[Kiln baru:Investasi, GWh]", "", "[Kiln baru:Investasi, GWh]"),
    ("[Harga karbon] * 0,5", "titik", ","),
    ("Sqrt(1 - 5)", "Akar kuadrat dari -4", "Sqrt(1 - 5)"),
    ("Ln(0)", "lebih dari nol", "Ln(0)"),
    ("10 / (Year - 2030)", "nol di tahun 2030", None),
    ("1 + Interp(2030, 50)", "Interp(BaseYear, BaseYearValue, 2030", "Interp(2030, 50)"),
    ("Interp(2030, 50%)", "tulis 50 saja", "50%"),
    ("ScenarioValue(Entah)", "belum ada", None),
    ("ScenarioValue(Kebijakan)", "juga berlaku di skenario itu", None),
    ("ConvUnits(GWh, t)", "jenisnya berbeda", None),
    ("Growth(1%, 2040, 2%, 2030, 3%)", "berurutan", None),
    ("Lookup(Linear, [PDB], 200, 1, 100, 2)", "dari kecil ke besar", None),
    ("Lookup([PDB], 1, 2, 3)", "Linear atau Step", None),
    ("Choose(0, 1)", "dimulai dari 1", None),
    ("Between(1, 5, 2)", "lebih kecil", None),
    ("LogisticForecast(2020, 1, 2021, 5, 2022, 3, 2023, 4)", "naik atau turun terus", None),
    ("ExpForecast(2020, 0, 2021, 5)", "lebih dari nol", None),
    ("Smooth(2030, 50)", "paling sedikit 2 pasang", None),
    ("Excel(lain.xlsx, A1)", "aplikasi unduhan", None),
    ("Year >= 2030 < 2040", "gabungkan dengan And", None),
    ("Interp()", "paling sedikit 1", None), ("Interp(2030, )", "masih kosong", None), ("", "kosong", None),
    ("Growth", "diikuti kurung", "Growth"), ("Sum(5)", "Sum berisi", None), ("GrowthAs(5)", "kurung siku", "5"),
])
def test_t64_pesan_menunjuk_letaknya(raw, words, where):
    says, at = salah(raw)
    assert words in says and (where is None or at == where), (says, at)


def test_t66_rumus_tidak_bisa_menjalankan_perintah(monkeypatch):
    for name in ("eval", "exec", "compile", "__import__", "open"):
        monkeypatch.setattr(expression, name, lambda *a, _n=name, **k: pytest.fail(_n), raising=False)
    assert not re.search(r"(?<!\.)\b(eval|exec|compile|__import__|getattr|ast)\b\s*\(", inspect.getsource(expression) + inspect.getsource(references))
    for raw in ("__import__('os').system('calc')", "().__class__", "Call(x)", "open('a')", "lambda: 1", "Year.__class__", "eval(1)", "1;import os", "`ls`", "$(x)"):
        with pytest.raises(SeriesError):
            compile_formula(raw)
    with pytest.raises(SeriesError):
        compile_formula("(" * 500 + "1" + ")" * 500)                               # tidak membuat program macet
    with pytest.raises(SeriesError):
        compile_formula("-" * 1900 + "1")
    with pytest.raises(SeriesError):
        compile_formula("1+" * 1500 + "1")


def test_teks_acak_selalu_ditolak_dengan_rapi():
    """Apa pun yang diketik menghasilkan angka atau penjelasan, tidak pernah kesalahan program."""
    rnd = random.Random(513)
    bits = ["Interp", "(", ")", ",", ";", "[", "]", "PDB", "Kiln baru", ":", "Investasi", "2030", "50", "%", "+", "-", "*", "/", "^", "<", "=", "And", "Not", "Year", ' "', "data.xlsx", "Sheet1!B2", "Remainder", "Sum", "Lookup", "Linear", "If", "Parent", " ", "0,5", "é", "🙂", "Excel", "ConvUnits", "GWh", "ScenarioValue", "Acuan"]
    ok = 0
    for _ in range(3000):
        raw = "".join(rnd.choice(bits) + rnd.choice(["", " "]) for _ in range(rnd.randint(1, 9)))
        r = practice.run(raw)
        ok += "values" in r
        if "error" in r:
            assert say(r["error"], "id").strip() and (r["at"] is None or 0 <= r["at"][0] <= r["at"][1] <= len(raw)), raw
    assert ok > 20


# ---- Di proyek: rujukan, nama yang berganti, dan putaran -------------------------------------------------------------------

@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "folder"))
    a = Api(Session())
    a.s._start(store.clone(practice.book()))
    a.settings(bahasa="id")
    yield a
    a.s.stopped.set()


def isi(api, s, addr, v, col="nilai"):
    key = f"objek:{addr[0]}/{addr[1]}" if addr[0] != ASSUMPTION else "asumsi"
    api.edit(key, s, [dict(id=table.row_id(Addr(*addr) if len(addr) == 5 else Addr(*addr, *[""] * (5 - len(addr)))), col=col, v=v)])


def nilai(api, s, addr, y):
    b = api.s.book
    v, _ = b.find(s, addr)
    return View(b, s).series(addr)[y] / float(b.factor(addr, v))


NEW, OLD = Addr(TECH, "Kiln baru", "investasi"), Addr(TECH, "Kiln lama", "investasi")


def test_t61_rujukan_mengikuti_nama_baru(api):
    isi(api, "Kebijakan", LAT, "Kiln baru:Investasi * 0.1 + ScenarioValue(Acuan)")
    isi(api, BASE, OLD, "[Kiln baru] * 0.5 + 0 * [PDB]")
    was = nilai(api, "Kebijakan", LAT, 2040), nilai(api, BASE, OLD, 2040)
    api.branch("rename", "objek:Teknologi/Kiln baru", name="Tanur: hemat (2)")
    api.scenario("nama", name="Acuan", new="Tanpa kebijakan")
    api.branch("rename", "objek:Asumsi/PDB", name="Pendapatan")
    b = api.s.book
    assert b.cells["Kebijakan"][LAT].text == "[Tanur: hemat (2):investasi, USD/t] * 0.1 + ScenarioValue([Tanpa kebijakan])"
    assert b.cells[BASE][OLD].text == "[Tanur: hemat (2):investasi, USD/t] * 0.5 + 0 * [Pendapatan]"
    assert (nilai(api, "Kebijakan", LAT, 2040), nilai(api, BASE, OLD, 2040)) == pytest.approx(was)


def test_cabang_yang_dipakai_rumus_tidak_bisa_dihapus(api):
    isi(api, "Kebijakan", LAT, "[Kiln baru:Investasi]")
    with pytest.raises(EditError, match="masih dipakai rumus"):
        api.branch("delete", "objek:Teknologi/Kiln baru")
    isi(api, "Kebijakan", LAT, "ScenarioValue(Acuan)")
    api.branch("delete", "objek:Teknologi/Kiln baru")
    b = api.s.book
    b.add_scenario("Lain", BASE)
    b.cells["Lain"][LAT] = type(b.cells["Kebijakan"][LAT])("rumus", text="ScenarioValue([Kebijakan])", unit="%")
    with pytest.raises(EditError, match="masih dipakai rumus"):
        api.scenario("hapus", name="Kebijakan")


def test_t64_rujukan_melingkar_ditolak_dan_menyebut_rantainya(api):
    isi(api, "Acuan", OLD, "[Kiln baru:Investasi]")
    was = store.to_dict(api.s.book)
    with pytest.raises(EditError) as e:
        isi(api, "Acuan", NEW, "[Kiln lama:Investasi] * 0.9")
    says = say(e.value.args[0], "id")
    assert "Kiln baru:investasi > Kiln lama:investasi > Kiln baru:investasi" in says
    assert store.to_dict(api.s.book) == was
    isi(api, "Kebijakan", LAT, "BaselineValue")
    with pytest.raises(EditError, match="berputar"):                               # lewat skenario lain
        isi(api, "Acuan", LAT, "ScenarioValue(Kebijakan)")


@pytest.mark.parametrize("raw, words", [("Growth(3%)", "hanya bisa dipakai di skenario"), ("BaselineValue", "hanya bisa dipakai di skenario"), ("ScenarioValue(Acuan)", "hanya bisa dipakai di skenario")])
def test_fungsi_skenario_ditolak_di_data_dasar(api, raw, words):
    with pytest.raises(EditError, match=words) as e:
        isi(api, BASE, LAT, raw)
    assert e.value.at


def test_data_dasar_memakai_titik_yang_ditulis(api):
    """Di Data dasar tidak ada nilai tahun dasar yang bisa diambil, jadi titik-titiknya berlaku apa adanya, juga di skenario yang mewarisinya."""
    isi(api, BASE, LAT, "Interp(2020, 10, 2030, 50)")
    b = api.s.book
    del b.cells["Acuan"][LAT]
    for s in (BASE, "Acuan", "Kebijakan"):
        assert [nilai(api, s, LAT, y) for y in (2020, 2025, 2030, 2050)] == pytest.approx([10, 30, 50, 50])
    isi(api, "Kebijakan", LAT, "Interp(2030, 80)")
    assert [nilai(api, "Kebijakan", LAT, y) for y in (2025, 2026, 2030)] == pytest.approx([30, 40, 80])


@pytest.mark.parametrize("raw", ["Interp(2030, 50)", "=2 * 3", "PDB * 2", "Remainder(100)", "[PDB]", "Kiln baru:Investasi", "BaselineValue", "tahun - 2000", "if(Year<2030; 1,5; 2)"])
def test_rumus_dikenali_tanpa_sama_dengan(api, raw):
    isi(api, "Kebijakan", LAT, raw)
    assert api.s.book.cells["Kebijakan"][LAT].way == "rumus"


@pytest.mark.parametrize("raw, way", [("tumbuh 2%", "pertumbuhan"), ("growth 2%", "pertumbuhan"), ("12,5", "tetap"), ("sisanya", None), ("kosong", "kosong")])
def test_tulisan_v10_tetap_berarti_sama(api, raw, way):
    if way is None:
        with pytest.raises(EditError):
            isi(api, "Kebijakan", LAT, raw)
        return
    isi(api, "Kebijakan", LAT, raw)
    assert api.s.book.cells["Kebijakan"][LAT].way == way


def test_simpan_buka_dan_tulis_excel_membawa_rumusnya(api, tmp_path):
    from divo.sheet import read_workbook, write_workbook
    isi(api, "Kebijakan", LAT, "[Kiln baru:Investasi] * 0.1 + Interp(BaseYear, 5, 2050, 10)")
    b = api.s.book
    store.save(b, tmp_path / "a.divo")
    assert store.same(store.load(tmp_path / "a.divo"), b)
    for lang in ("id", "en"):
        write_workbook(b, tmp_path / f"{lang}.xlsx", lang=lang)
        got = read_workbook(tmp_path / f"{lang}.xlsx")
        assert not got.rejected and got.book.cells["Kebijakan"][LAT].text == b.cells["Kebijakan"][LAT].text and got.book.links == b.links


def test_rumus_diketik_di_excel_tanpa_kurung_siku(api, tmp_path):
    from openpyxl import load_workbook

    from divo.sheet import read_workbook, write_workbook
    write_workbook(api.s.book, tmp_path / "a.xlsx")
    wb = load_workbook(tmp_path / "a.xlsx")
    ws = wb["Data"]
    col = {c.value: c.column for c in ws[1]}
    row = next(r for r in range(2, ws.max_row + 1) if ws.cell(r, col["Skenario"]).value == "Acuan" and ws.cell(r, col["Nama"]).value == "Latihan")
    ws.cell(row, col["Nilai"], "Kiln baru:Investment * 0.5")
    wb.save(tmp_path / "a.xlsx")
    got = read_workbook(tmp_path / "a.xlsx")
    assert not got.rejected and got.book.cells["Acuan"][LAT].text == "[Kiln baru:investasi, USD/t] * 0.5"


def test_sidik_jari_mengikuti_yang_dibaca_rumus(api):
    b = api.s.book
    b.add_scenario("Lain", BASE)
    was = store.fingerprint(b, "Kebijakan")
    b.set(LAT, 55, "%", scenario="Lain")
    assert store.fingerprint(b, "Kebijakan") == was                                # skenario lain tidak dibaca
    isi(api, "Kebijakan", LAT, "ScenarioValue(Lain)")
    was = store.fingerprint(b := api.s.book, "Kebijakan")
    b.set(LAT, 56, "%", scenario="Lain")
    assert store.fingerprint(b, "Kebijakan") != was


# ---- T6-5: Excel --------------------------------------------------------------------------------------------------------

@pytest.fixture
def excel(tmp_path):
    from openpyxl import Workbook

    def write(name="data.xlsx", b2=50):
        wb = Workbook()
        ws = wb.active
        ws.title = "Target"
        for r in (("tahun", "nilai", None, 2030, 2040), (2030, b2, None, 11, 12), (2040, 65), (2050, None), (None, "teks")):
            ws.append(r)
        wb.save(tmp_path / name)
        return tmp_path / name
    return write


def test_t65_excel_menyimpan_salinan(api, excel, tmp_path):
    p = excel()
    with pytest.raises(EditError, match="Simpan proyek ini dulu"):
        isi(api, "Kebijakan", LAT, "Excel(data.xlsx, Target!B2)")
    api.save(str(tmp_path / "proyek.divo"))
    isi(api, "Kebijakan", LAT, "Interp(data.xlsx, Target!A2:B4, 1%)")
    assert nilai(api, "Kebijakan", LAT, 2035) == pytest.approx(57.5) and nilai(api, "Kebijakan", LAT, 2042) == pytest.approx(65 * 1.01 ** 2)      # 2050 kosong: tidak ada datanya
    isi(api, "Kebijakan", LAT, "Step(data.xlsx, Target!D1:E1, Target!D2:E2)")
    assert nilai(api, "Kebijakan", LAT, 2035) == 11
    isi(api, "Kebijakan", LAT, "Excel(data.xlsx, Target!B2)")
    api.save()
    p.unlink()                                                                    # laptop lain: berkas Excel tidak ikut
    api.open(str(tmp_path / "proyek.divo"))
    assert nilai(api, "Kebijakan", LAT, 2035) == 50
    got = api.excel_refresh()["hasil"]
    assert len(got) == 1 and "tidak ditemukan" in say(got[0]["pesan"], "id") and nilai(api, "Kebijakan", LAT, 2035) == 50      # salinan lama tetap dipakai
    was = store.fingerprint(api.s.book, "Kebijakan")
    excel(b2=51)
    assert nilai(api, "Kebijakan", LAT, 2035) == 50                                # tidak pernah berubah diam-diam
    assert api.excel_links()["tautan"][0]["berkas"] == "data.xlsx"
    assert not api.excel_refresh()["hasil"][0]["pesan"] and nilai(api, "Kebijakan", LAT, 2035) == 51
    assert store.fingerprint(api.s.book, "Kebijakan") != was and list(api.s.book.links) == ["data.xlsx|Target!B2"]


@pytest.mark.parametrize("raw, words", [("Excel(data.xlsx, Target!A1)", "bukan angka"), ("Excel(data.xlsx, Lain!A1)", "Lembar 'Lain' tidak ada"), ("Excel(data.xlsx, Target!A1:B2)", "satu sel"), ("Interp(data.xlsx, Target!A2:C4)", "dua kolom"),
                                        ("Excel(data.xlsx, ngawur)", "tidak ada di"), ("Interp(data.xlsx, Target!A2:A4, Target!B2:B3)", "sama panjang"), ("Interp(data.xlsx, Target!A1:B3)", "bukan angka"), ("Excel(palsu.xlsx, A1)", "bukan berkas Excel")])
def test_excel_yang_salah_dijelaskan(api, excel, tmp_path, raw, words):
    excel()
    (tmp_path / "palsu.xlsx").write_bytes(b"bukan excel")
    api.save(str(tmp_path / "proyek.divo"))
    r = api.fx_try("Kebijakan", table.row_id(LAT), raw)["coba"]
    assert words in say(r["error"], "id"), say(r["error"], "id")


def test_membuka_proyek_tidak_pernah_membaca_berkas(api, tmp_path, monkeypatch):
    b = api.s.book
    b.cells["Kebijakan"][LAT] = type(b.cells[BASE][LAT])("rumus", text=r'Excel("\\server\bersama\a.xlsx", "A1")', unit="%")
    store.save(b, tmp_path / "jauh.divo")
    monkeypatch.setattr(links, "read", lambda *a: pytest.fail("berkas dibaca"))
    api.open(str(tmp_path / "jauh.divo"))
    row = next(r for r in api.table("objek:Asumsi/Latihan", "Kebijakan")["table"]["rows"] if r["id"] == table.row_id(LAT))
    assert "belum pernah dibaca" in say(row["err"], "id")


# ---- Perintah untuk layar -----------------------------------------------------------------------------------------------

def test_pratinjau_tidak_mengubah_proyek(api):
    was = store.whole(api.s.book), api.s.rev
    r = api.fx_try("Kebijakan", table.row_id(LAT), "Interp(2030, 50)")
    assert r["coba"]["values"][-1] == 50 and r["sekarang"][-1] == 90
    assert api.fx_try("Kebijakan", table.row_id(LAT), "Interp(2030")["coba"]["at"] == [6, 7]
    assert (store.whole(api.s.book), api.s.rev) == was
    names = [n for n, _, _ in api.fx_names("Kebijakan", table.row_id(LAT))["nama"]]
    assert "Harga karbon" in names and "Kiln baru:Investasi" in names and "Latihan" not in names
    for n in names:
        assert "error" not in api.fx_try("Kebijakan", table.row_id(LAT), f"0 * [{n}] + 1")["coba"] or n == "Bagian gas", n
    json.dumps(api.told(api.fx_list()))


def test_daftar_fungsi_lengkap_menurut_prd():
    prd = """Growth GrowthAs Interp Step Smooth Data LinForecast ExpForecast LogisticForecast BaseYearValue PrevYearValue Value BaselineValue ScenarioValue Remainder Sum Share Parent
             If And Or Not Between Choose Lookup Min Max Abs Round Floor Ceil Int Sqrt Ln Log Exp Constrain ConvUnits Excel""".split()
    assert set(prd) == set(FUNCTIONS)
    assert all(english(f.about.key if hasattr(f.about, "key") else str(f.about)) for f in FUNCTIONS.values())


def test_pemilih_mendahulukan_skenario_yang_bisa_dirujuk_dan_mengisi_angka_sekarang():
    """Skenario yang mewarisi sel ini ditaruh belakangan, karena ScenarioValue ke sana berputar."""
    from divo.app import fx, table
    from divo.examples import example
    b = example("semen")
    a = Addr("Aliran", "Semen", "permintaan")
    o = fx.options(b, "Biomassa", a)
    assert o["skenario"][0] == "Acuan" and len(o["skenario"]) == len(b.scenarios) - 1
    assert len(o["sekarang"]) == b.end_year - b.first_year + 1 and o["sekarang"][2030 - b.first_year] == pytest.approx(1120)
    api_nilai = [s["y"] for s in table.chart(b, "Biomassa", [table.to_id(a)])][0] if hasattr(table, "to_id") else None
    assert api_nilai is None or api_nilai == pytest.approx(o["sekarang"])


def test_remainder_sum_dan_share_di_data_yang_punya_rincian():
    """Tetangga sebuah rincian adalah rincian lain di cabang dan data yang sama."""
    from divo.book import View
    from divo.examples import example
    from divo.practice import attempt
    b = example("semen")
    a = Addr("Aliran", "Semen", "pangsa", "Semen klinker tinggi")
    lain = View(b, "Acuan").series(a._replace(item="Semen klinker rendah"))
    for rumus, harap in (("Remainder(100)", lambda y: 100 - 100 * lain[y]), ("Sum", lambda y: 100 * lain[y])):
        r = attempt(b, "Acuan", a, rumus)
        assert "values" in r, (rumus, str(r.get("error")))
        assert r["values"][-1] == pytest.approx(harap(b.end_year)), rumus


def test_setiap_fungsi_di_setiap_sel_deret_tidak_pernah_macet():
    """Semua contoh fungsi dicoba di semua jenis data ketiga proyek contoh: hasilnya angka, atau pesan yang jelas."""
    from divo.examples import EXAMPLES, example
    from divo.practice import attempt
    from divo.schema import SPEC
    for key in EXAMPLES:
        b = example(key)
        jenis = {}
        for cells in b.cells.values():
            for a in cells:
                if SPEC[a.kind, a.var].form == "deret":
                    jenis.setdefault((a.kind, a.var), a)
        for a in jenis.values():
            for n, f in FUNCTIONS.items():
                r = attempt(b, b.scenarios[0].name, a, f.example(n))
                assert "values" in r or str(r["error"]), (key, a, n)


def test_setiap_nama_yang_disarankan_bisa_disimpan_lalu_dihitung():
    """Semua saran nama, juga yang punya rincian dan satuan yang memuat nama produk, harus terbaca sama sesudah dibakukan."""
    from divo.app import fx
    from divo.book import View
    from divo.examples import EXAMPLES, example
    from divo.references import resolve, settle
    sel = {"semen": Addr("Teknologi", "Kiln lama", "investasi")}
    for key in EXAMPLES:
        for lang in ("id", "en"):
            b = example(key, lang)
            a = sel.get(key) if lang == "id" and key in sel else Addr("Teknologi", b.techs[0].name, "investasi")
            for nama, *_ in fx.names(b, "Acuan", a, lang):
                r = resolve(b, nama, a)
                assert not r.unit
                baku = settle(b, b.scenarios[0].name, a, f"[{nama}] * 1")
                z = resolve(b, re.search(r"\[(.+)\]", baku)[1], a)
                assert z.addr == r.addr, (key, lang, nama, baku)
                assert settle(b, b.scenarios[0].name, a, baku) == baku
                v = View(b, b.scenarios[0].name)
                try:
                    n = v.number(r.addr, b.end_year, z.unit)
                except SeriesError:
                    continue
                assert n == pytest.approx(v.number(z.addr, b.end_year, z.unit))


def test_rincian_yang_tidak_ada_ditolak(api):
    from divo.examples import example
    from divo.references import settle
    b = example("semen")
    a = Addr("Teknologi", "Kiln lama", "investasi")
    with pytest.raises(SeriesError, match="Rincian 'Solar' tidak ada"):
        settle(b, "Acuan", a, "[Kiln efisien:Pemakaian:Solar]")
    assert settle(b, "Acuan", a, "[Kiln efisien:pemakaian:listrik, kWh/t]") == "[Kiln efisien:pemakaian:Listrik, kWh/t]"
