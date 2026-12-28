"""Setiap tampilan hasil: angkanya untuk gambar, dan tabelnya untuk layar, ekspor (R-07), serta laporan (F-05).

Satu sumber untuk semuanya, jadi yang diekspor selalu sama dengan yang terlihat. Bentuknya:
{what, title, sub, notes, choice, options, data, tables: [{title, cols: [[judul, jenis]], rows, bold}]}
"""
from __future__ import annotations

from ..bahasa import J, T, Unit, code, low, rowname
from .. import analysis as an
from ..book import BASE
from ..model import PURCHASE
from . import results

NAMES = {"grafik": T("Grafik"), "neraca": T("Neraca"), "sankey": "Sankey", "manfaat": T("Biaya-manfaat"), "abatement": T("Kurva abatement"), "teknologi": T("Pilihan teknologi"),
         "kalibrasi": T("Kalibrasi")}
GROUP = {"energi": T("Energi"), "bahan": T("Bahan dan produk")}
DETAIL = {"proses": T("Proses"), "teknologi": T("Teknologi")}


def table(title, cols, rows, bold=()) -> dict:
    return dict(title=title, cols=[list(c) if isinstance(c, tuple) else [c, "num"] for c in cols], rows=[[x + 0.0 if isinstance(x, float) else x for x in r] for r in rows], bold=list(bold))      # + 0.0: tidak ada "-0"


def outside(name) -> str:
    return T("Beli dari luar") if name == PURCHASE else name


def _rate(x) -> str:
    return T("{0}%", an.number(100 * x))


def build(runs: list, book, what: str, order=(), **c) -> dict:
    """`runs`: hasil terbaru setiap skenario. Pilihan yang tidak berlaku diganti yang paling dekat."""
    runs = [r for r in runs if r.result.get("tables", {}).get("biaya")]
    what = what if what in NAMES else "grafik"
    if not runs:
        return dict(what=what, empty=True)
    if what == "grafik":
        out = _chart(runs, book, order, c)
    else:
        names = [r.scenario for r in runs]
        scenario = c.get("scenario") if c.get("scenario") in names else names[0]
        m = an.model(next(r for r in runs if r.scenario == scenario))
        out = dict(neraca=_balance, sankey=_sankey, manfaat=_benefit, abatement=_macc, teknologi=_explain, kalibrasi=_calibrate)[what](m, runs, book, c)
        out["choice"] = dict(scenario=scenario) | out["choice"]
        out["options"] = dict(scenario=names, years=m.years) | out.get("options", {})
    names, asked = {r.scenario for r in runs}, c.get("scenario")
    lost = [] if asked in (None, "", BASE) or asked in names or out["choice"].get("by") == "skenario" or what == "manfaat" else [T("{0} belum punya hasil, jadi yang ditampilkan {1}.", asked, out['choice']['scenario'])]
    return dict(what=what, empty=False, lost=len(lost)) | out | dict(notes=[*lost, *out.get("notes", [])])


def _chart(runs, book, order, c):
    keys = ("measure", "by", "scenario", "value", "reference", "scenarios", "filters", "first", "last", "step", "unit")
    q = results.query(runs, order=order, variables=book.variables, **{k: c[k] for k in keys if c.get(k) is not None})
    if q["by"] == "skenario":
        sub = T("Dibandingkan dengan {0}", q['reference']) if q["value"] != "mutlak" else T("Semua skenario") if len(q["scenarios"]) == len(runs) else ", ".join(q["scenarios"])
    else:
        sub = q["scenario"]
    cut = [T(v) if k == "komponen" else v for k, v in q["filters"].items()]
    sub = T("{0} ({1})", sub, J(", ", cut)) if cut else sub
    rows = [[s["n"], *s["y"]] for s in q["series"]] + ([[T("Jumlah"), *q["total"]]] if q["total"] else [])
    head = {"skenario": T("Skenario"), "total": T("Ukuran")}.get(q["by"]) or results.DIMS[q["by"]]
    t = table(T("{0} ({1})", q["title"], Unit(q["unit"])) if q["unit"] else q["title"], [(head, "text"), *map(str, q["years"])], rows, [len(rows) - 1] if q["total"] else ())
    return dict(title=q["title"], sub=sub, notes=q["notes"], data=q, tables=[t],
                options={k: [[code(x), T(code(x))] for x in v] if k == "komponen" else v for k, v in q["options"].items()},
                choice={k: q[k] for k in keys if k != "unit"} | dict(unit=c.get("unit") or ""))


def _balance(m, runs, book, c):
    year, group = m.year(c.get("year")), c.get("group") if c.get("group") in GROUP else "energi"
    detail = c.get("detail") if c.get("detail") in DETAIL else "proses"
    rows = an.balance(m, year, group, detail)
    into, out = (list(dict.fromkeys(k for b in rows for k in getattr(b, side))) for side in ("made", "used"))
    some = lambda f: any(getattr(b, f) for b in rows)
    cols, get = [(T("Aliran"), "text"), (T("Satuan"), "text")], []

    def add(label, f):
        cols.append(label)
        get.append(f)
    extra = list(dict.fromkeys(n for b in rows for n in b.sellers if n != PURCHASE))      # pemasok selain "Beli" punya kolom sendiri
    plain = lambda b: b.bought - sum(v for n, v in b.sellers.items() if n != PURCHASE)
    if any(plain(b) > 1e-12 * b.bought for b in rows):
        add(T("Dibeli"), lambda b: plain(b) if plain(b) > 1e-12 * b.bought else 0.0)
    for n in extra:
        add(T("Dari {0}", n), lambda b, n=n: b.sellers.get(n, 0.0))
    for p in into:
        add(T("Hasil {0}", p), lambda b, p=p: b.made.get(p, 0.0))
    if some("short"):
        add(T("Kekurangan"), lambda b: b.short)
    add(T("Total masuk"), lambda b: b.supply)
    left = len(cols)
    for p in out:
        add(T("Dipakai {0}", p), lambda b, p=p: b.used.get(p, 0.0))
    for f, label in (("lost", T("Hilang di penyaluran")), ("demand", T("Permintaan akhir")), ("surplus", T("Kelebihan"))):
        if some(f):
            add(label, lambda b, f=f: getattr(b, f))
    add(T("Total keluar"), lambda b: b.use)
    add(T("Selisih"), lambda b: 0.0 if abs(b.supply - b.use) <= 1e-7 * max(b.supply, b.use) else b.supply - b.use)
    body = [[b.flow, b.unit, *(f(b) for f in get)] for b in rows]
    same, bold = {b.unit for b in rows}, []
    if group == "energi" and len(same) == 1 and len(rows) > 1:
        bold = [len(body)]
        body.append([T("Jumlah"), rows[0].unit, *(sum(f(b) for b in rows) for f in get)])
    notes = []
    if group == "energi" and (left_out := [b.flow for b in rows if b.unit != an.ENERGY]):
        notes.append(T("Nilai kalornya kosong, jadi tidak dijumlahkan dalam {0}: {1}.", an.ENERGY, ', '.join(left_out)))
    unmatched = [r[0] for r in body if r[-1]]
    notes.append(T("Belum cocok: {0}.", ', '.join(unmatched)) if unmatched else T("Total masuk sama dengan total keluar untuk setiap aliran."))
    return dict(title=T("Neraca {0} {1}", low(GROUP[group]), year), sub=m.scenario, notes=notes, data=dict(split=left, matched=not unmatched),
                tables=[table(T("Neraca {0} {1}", low(GROUP[group]), year), cols, body, bold)], choice=dict(year=year, group=group, detail=detail),
                options=dict(group=[*map(list, GROUP.items())], detail=[*map(list, DETAIL.items())]))


def _sankey(m, runs, book, c):
    year, group = m.year(c.get("year")), c.get("group") if c.get("group") in GROUP else "energi"
    detail = c.get("detail") if c.get("detail") in DETAIL else "proses"
    s = an.sankey(m, year, group, detail)
    # Skala tetap sepanjang tahun, supaya pita tidak melompat-lompat saat tahunnya digeser
    size = lambda y: sum(b.supply * (1.0 if b.unit == s["unit"] else m.to(b.flow, s["unit"]) or 0.0) for b in an.balance(m, y, group, detail))
    peak = max(size(y) for y in {m.years[0], m.years[-1], m.years[len(m.years) // 2], year})
    name = {n["id"]: n["name"] for n in s["nodes"]}
    notes = [T("Tidak digambar karena satuannya tidak bisa diubah ke {0}: {1}.", s['unit'], ', '.join(s['skipped']))] if s["skipped"] else []
    if group == "bahan":
        notes.append(T("Yang hilang di proses antara lain CO2, uap air, dan debu. Bahan bakar ada di Sankey energi."))
    return dict(title=T("Aliran {0} {1}", low(GROUP[group]), year), sub=m.scenario, notes=notes, data=s | dict(peak=peak, total=size(year), order=an.groups(m)[group], letak=book.layouts.get(f"sankey:{group}:{detail}"), tampilan=f"sankey:{group}:{detail}"),
                tables=[table(T("Aliran {0} {1}", low(GROUP[group]), year), [(T("Dari"), "text"), (T("Ke"), "text"), (T("Aliran"), "text"), s["unit"]],
                              [[name[x["a"]], name[x["b"]], x["flow"], x["v"]] for x in s["links"]]),
                        table(T("Hilang di setiap {0} {1}", low(DETAIL[detail]), year), [(DETAIL[detail], "text"), s["unit"]], [[p, v] for p, v in s["loss"].items()])],
                choice=dict(year=year, group=group, detail=detail), options=dict(group=[*map(list, GROUP.items())], detail=[*map(list, DETAIL.items())]))


def _benefit(m, runs, book, c):
    models = [an.model(r) for r in runs]
    ref = c.get("reference") if c.get("reference") in {x.scenario for x in models} else next((x.scenario for x in models if x.scenario == "Acuan"), models[0].scenario)
    rate = c.get("rate") if isinstance(c.get("rate"), (int, float)) and 0 <= c["rate"] <= 1 else None
    x = an.cost_benefit(models, ref, rate)
    chosen = [r for r in x["baris"] if not c.get("scenarios") or r["skenario"] in c["scenarios"] or r["acuan"]]
    money, co2 = x["uang"], x["emisi"]
    cols = [(T("Skenario"), "text"), T("Investasi ({0})", Unit(money)), T("Operasi ({0})", Unit(money)), T("Energi dan bahan ({0})", Unit(money)), T("Tambahan biaya ({0})", Unit(money)),
            T("Nilai kini bersih ({0})", Unit(money)), T("Emisi dihindari, kumulatif ({0})", Unit(co2)), T("Biaya per ton ({0})", Unit(x['satuan']))]
    rows = [[T("{0} (acuan)", r["skenario"]) if r["acuan"] else r["skenario"], *(r["selisih"][k] for k in an.PARTS), r["tambahan"], r["bersih"], r["dihindari"], r["per_ton"]] for r in chosen]
    side = [[r["skenario"], r["selisih"]["karbon"], r["selisih"]["pajak_energi"], r["selisih"]["subsidi"], -r["selisih"]["scope1"], -r["selisih"]["scope2"]] for r in chosen]
    t0, t1 = x["tahun"][0], x["tahun"][-1]
    notes = [T("Tingkat diskonto {0}, dinilai pada {1}. Semua angka adalah selisih terhadap {2}, {3} sampai {4}.", _rate(x['diskonto']), t0, ref, t0, t1),
             T("Investasi dihitung sebagai cicilan selama masa simulasi. Pajak dan subsidi hanya memindahkan uang, jadi ditampilkan terpisah.")]
    notes += [T("Tidak dibandingkan karena tahun atau satuannya berbeda: {0}.", ', '.join(x['dilewati']))] if x["dilewati"] else []
    bad = [r["skenario"] for r in chosen if r["melanggar"]]
    notes += [T("Melanggar batas, jadi biayanya belum lengkap: {0}.", ', '.join(bad))] if bad else []
    return dict(title=T("Biaya-manfaat"), sub=T("terhadap {0}, diskonto {1}", ref, _rate(x['diskonto'])), notes=notes, data=x | dict(baris=chosen),
                tables=[table(T("Biaya-manfaat terhadap {0}, tingkat diskonto {1}", ref, _rate(x['diskonto'])), cols, rows),
                        table(T("Pajak, subsidi, dan emisi menurut jenisnya"), [(T("Skenario"), "text"), T("Harga karbon ({0})", Unit(money)), T("Pajak energi ({0})", Unit(money)), T("Subsidi ({0})", Unit(money)),
                              T("Scope 1 dihindari ({0})", Unit(co2)), T("Scope 2 dihindari ({0})", Unit(co2))], side)],
                choice=dict(reference=ref, rate=x["diskonto"], scenarios=c.get("scenarios") or []), options=dict(rate=x["sosial"]))


def _macc(m, runs, book, c):
    year = m.year(c.get("year"))
    refs = {k: v for k, v in (c.get("refs") or {}).items() if isinstance(v, str)}
    rate = c.get("rate") if isinstance(c.get("rate"), (int, float)) and 0 <= c["rate"] <= 1 else None
    x = an.macc(m, year, refs, rate)
    off = [s for s in (c.get("off") or []) if any(s == y["langkah"] for y in x["langkah"])]
    total = m.rows("emisi_total", year)[0]
    least = 1e-6 * (abs(total["scope1"]) + abs(total["scope2"]))          # di bawah ini hanya sisa pembulatan solver
    for s in x["langkah"]:
        s["dipakai"] = s["langkah"] not in off and s["biaya"] is not None and s["potensi"] > least
        s["alasan"] = "" if s["biaya"] is not None and s["potensi"] > least else T("Tidak menurunkan emisi") if s["biaya"] is None else T("Sudah dipakai sampai batasnya")
    rivals = {}
    for s in x["langkah"]:
        if s["dipakai"] and s["jenis"] != "bahan bakar":
            rivals.setdefault(s["acuan"], []).append(s["langkah"])
    notes = [T("Setiap langkah dibandingkan satu per satu dengan teknologi acuannya di {0}, tingkat diskonto {1}, tanpa pajak dan subsidi.", year, _rate(x['diskonto'])),
             T("Hasil langkah tunggal bisa berubah bila beberapa langkah diterapkan bersama.")]
    notes += [T("Menggantikan acuan yang sama, jadi potensinya tidak bisa dijumlahkan: {0}.", J(", ", v)) for v in rivals.values() if len(v) > 1]
    unit = lambda s: m.co2_per_unit(s["aliran"])[0]
    rows = [[str(i), s["langkah"], s["aliran"], s["acuan"], s["biaya"], s["potensi"], m.per_unit(s["aliran"])[0] * (s["biaya_langkah"] - s["biaya_acuan"]), m.per_unit(s["aliran"])[1],
             unit(s) * s["turun"], m.co2_per_unit(s["aliran"])[1], s["alasan"]] for i, s in enumerate(x["langkah"], 1)]
    return dict(title=T("Kurva biaya abatement {0}", year), sub=m.scenario, notes=notes, data=x,
                tables=[table(T("Kurva biaya abatement {0}", year), [(T("No."), "text"), (T("Langkah"), "text"), (T("Produk"), "text"), (T("Teknologi acuan"), "text"), T("Biaya ({0})", Unit(x['satuan'])),
                              T("Potensi ({0})", Unit(x['satuan_potensi'])), T("Selisih biaya per produk"), (T("Satuan biaya"), "text"), T("Penurunan emisi per produk"), (T("Satuan emisi"), "text"),
                              (T("Keterangan"), "text")], rows)],
                choice=dict(year=year, refs={k: v for k, v in x["acuan"].items() if k in refs}, rate=x["diskonto"], off=off), options=dict(rate=m.p.social_discount))


def _explain(m, runs, book, c):
    year, made = m.year(c.get("year")), an.products(m)
    if not made:
        return dict(title=T("Pilihan teknologi"), sub=m.scenario, notes=[T("Belum ada teknologi di proyek ini.")], data=dict(baris=[]), tables=[], choice=dict(year=year))
    product = c.get("product") if c.get("product") in made else made[0]
    x = an.explain(m, year, product)
    k = x["pengali"]
    parts = (("invest", T("Investasi")), ("fixed", T("Operasi tetap")), ("opex", T("Operasi")), ("inputs", T("Energi dan bahan")), ("carbon", T("Harga karbon")), ("cap", T("Batas emisi")), ("credit", T("Hasil samping")))
    bars, rows, tiny = [], [], m.trace(product)
    for r in x["baris"]:
        built = {b["asal"] for b in m.rows("pembangunan", year) if b["teknologi"] == r["teknologi"] and b["kapasitas"] > tiny}
        stood = r["produksi"] > tiny and (r["kapasitas"] or 0.0) - r["dibangun"] > tiny
        options = [(T("Pabrik yang ada"), r["lama"], stood), (T("Pabrik baru"), r["baru"], "baru" in built), *((T("Retrofit {0}", s), y, s in built) for s, y in r["retrofit"])]
        if r["kapasitas"] is None:
            options = [(T("Beli dari luar"), r["lama"], r["produksi"] > tiny)]
        for label, z, used in options:
            if z is not None:
                bars.append(dict(teknologi=outside(r["teknologi"]), pilihan=label, dipakai=used, total=k * z.total,
                                 bagian={n: k * getattr(z, f) * (-1 if f == "credit" else 1) for f, n in parts}))
        rows.append([outside(r["teknologi"]), 100 * r["pangsa"], r["kapasitas"], None if r["terpakai"] is None else 100 * r["terpakai"], r["dibangun"],
                     J(", ", [T("{0} ({1})" if b["menahan"] else "{0} ({1}, tidak menahan)", rowname(b["nama"]), T(b["arah"])) for b in r["batas"]]), r["alasan"]])
    seen = [n for _, n in parts if any(abs(b["bagian"][n]) > 1e-9 for b in bars)]
    cost = [[b["teknologi"], b["pilihan"], *(b["bagian"][n] for n in seen), b["total"]] for b in bars]
    notes = [(T("Bahan dan produk antara dinilai menurut biaya satu satuan tambahan, yaitu angka yang dipertimbangkan optimasi.") if x["marginal"] else
              T("Bahan dan produk antara dinilai menurut biaya rata-rata pasokannya.")) + T(" Investasi memakai tingkat diskonto setiap teknologi, sesudah subsidi.")]
    if not x["tercatat"]:
        notes.append(T("Hasil ini dihitung dengan versi Divo yang lama, jadi batas yang mentok tidak tercatat. Hitung ulang untuk melihatnya."))
    b = m.book
    cap = {t.capacity_unit or b.flow(t.output).unit for t in b.techs if t.output == product}
    return dict(title=T("Pilihan teknologi {0} {1}", product, year), sub=m.scenario, notes=notes,
                data=dict(satuan=x["satuan"], patokan=k * x["patokan"], marginal=x["marginal"], batang=bars, bagian=seen,
                          baris=[dict(nama=outside(r["teknologi"]), pangsa=r["pangsa"], alasan=r["alasan"], batas=r["batas"]) for r in x["baris"]]),
                tables=[table(T("Pilihan teknologi {0} {1}", product, year), [(T("Teknologi"), "text"), T("Pangsa (%)"), T("Kapasitas ({0})", Unit(', '.join(sorted(cap)))), T("Kapasitas terpakai (%)"),
                                                                       T("Dibangun tahun ini"), (T("Batas yang mentok"), "text"), (T("Alasan"), "text")], rows),
                        table(T("Biaya per satuan {0} {1} ({2})", product, year, Unit(x['satuan'])), [(T("Teknologi"), "text"), (T("Pilihan"), "text"), *seen, T("Jumlah")], cost)],
                choice=dict(year=year, product=product), options=dict(product=made))


def _calibrate(m, runs, book, c):
    x = an.calibration(m, book)
    rows = [[r["nama"], r["satuan"], r["statistik"], r["model"], r["selisih"], r["persen"], None if r["jenis"] == "emisi" else 100 * r["faktor"],
             None if r.get("usulan") is None else 100 * r["usulan"]] for r in x["baris"]]
    notes = [T("Isi angka statistik tahun dasar. Faktor kalibrasi mengalikan pemakaian aliran itu di semua teknologi dan semua tahun; faktornya tersimpan sebagai data biasa di Data dasar.")]
    if any(r.get("usulan") is not None and abs(r["usulan"] - r["faktor"]) > 1e-6 for r in x["baris"]) and not m.accounting:
        notes.append(T("Pada mode optimasi, faktor bisa menggeser pilihan bahan bakar. Hitung ulang, lalu periksa selisihnya sekali lagi."))
    if any(abs(r.get("faktor", 1) - r.get("faktor_hasil", 1)) > 1e-12 for r in x["baris"]):
        notes.append(T("Faktornya sudah berubah sejak hasil ini dihitung. Hitung ulang untuk melihat selisih yang baru."))
    return dict(title=T("Kalibrasi {0}", x['tahun']), sub=m.scenario, notes=notes, data=x,
                tables=[table(T("Kalibrasi {0}", x['tahun']), [(T("Energi dan emisi"), "text"), (T("Satuan"), "text"), T("Statistik"), T("Model"), T("Selisih"), T("Selisih (%)"), T("Faktor sekarang (%)"),
                                                         T("Faktor yang disarankan (%)")], rows)], choice={})
