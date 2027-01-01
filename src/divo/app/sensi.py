"""Uji sensitivitas di aplikasi: tugas yang bisa dihentikan, dan tabel hasilnya untuk diekspor.

Satu uji terdiri dari banyak hitungan pendek, jadi cukup dijalankan di utas sendiri dan dihentikan di antara hitungan.
"""
from __future__ import annotations

import time
from dataclasses import replace

from .. import montecarlo as mc
from .. import sensitivity as sens
from .. import store
from ..bahasa import J, T, Unit
from ..model import DataError
from .objects import EditError


def options(book, scenario, reference) -> dict:
    """Angka yang bisa diuji, beserta skenario yang dipakai."""
    names = [s.name for s in book.scenarios]
    if not names:
        raise EditError(T("Buat minimal satu skenario dulu."))
    scenario = scenario if scenario in names else names[0]
    reference = reference if reference in names else "Acuan" if "Acuan" in names else names[0]
    try:
        items = sens.items(book, scenario)
    except (sens.SensError, DataError) as e:
        raise EditError(str(e)) from None
    return dict(skenario=scenario, acuan=reference, daftar_skenario=names, jenis=sens.KINDS,
                angka=[x.to_dict() | dict(nama_jenis=sens.KINDS[x.kind]) for x in items])


def start(book, scenario, reference, mode="tornado", items=(), x=None, y=None, nx=5, ny=5, runs=None, seed=None):
    """(tugas, generator hitungannya). Pilihan yang salah ditolak di sini, sebelum mulai."""
    try:
        have = {i.key: i for i in sens.items(book, scenario)}

        def pick(o):
            got = have.get((o or {}).get("key"))
            if got is None:
                raise EditError(T("Angka '{0}' tidak ada di skenario ini.", (o or {}).get("key", "")))
            return replace(got, low=o.get("low", got.low), high=o.get("high", got.high))

        if mode == "mc":
            chosen = [(pick(o), o.get("likely")) for o in items or ()]
            steps = mc.simulate_steps(book, scenario, reference, chosen, mc.RUNS if runs is None else runs, mc.SEED if seed is None else seed)
        else:
            steps = sens.two_way_steps(book, scenario, reference, pick(x), pick(y), nx, ny) if mode == "dua" else \
                sens.tornado_steps(book, scenario, reference, [pick(o) for o in items or ()])
        done, total = next(steps)                        # memeriksa susunannya, dan berhenti sebelum hitungan pertama
    except (sens.SensError, DataError) as e:
        raise EditError(str(e)) from None
    marks = {n: store.fingerprint(book, n) for n in {scenario, reference}}
    job = dict(aktif=True, batal=False, ke=0, dari=total, mulai=time.monotonic(), detik=0.0, galat="", hasil=None, sidik=marks)
    return job, steps


def step(job, steps) -> bool:
    """Satu hitungan. False bila sudah selesai, dibatalkan, atau gagal."""
    if not job["aktif"]:
        return False
    try:
        if not job["batal"]:
            done, _ = next(steps)                        # menghitung yang ke-`ke`, lalu berhenti sebelum berikutnya
            job["ke"] = done - 1
            job["detik"] = round(time.monotonic() - job["mulai"], 1)
            return True
    except StopIteration as e:
        job["ke"], job["hasil"] = job["dari"], e.value
    except DataError as e:
        job["galat"] = T("Perhitungan gagal: {0}", str(e.problems[0]) if e.problems else str(e))
    except sens.SensError as e:
        job["galat"] = str(e)
    except Exception as e:                               # satu uji gagal tidak boleh menjatuhkan aplikasi
        job["galat"] = T("Perhitungan gagal: {0}", f"{type(e).__name__}: {e}")
    job["detik"] = round(time.monotonic() - job["mulai"], 1)
    job["aktif"] = False
    return False


# ---- Tabel untuk diekspor ---------------------------------------------------

def _changes(cell) -> str:
    notes = [J(", ", cell["berubah"])] if cell["berubah"] else []
    return J("; ", notes + ([T("melanggar batas")] if cell["melanggar"] else []))


def tables(h) -> list:
    """Hasil satu uji sebagai tabel Excel atau CSV."""
    u = h["satuan"]
    units = {sens.BIAYA: u["uang"], sens.EMISI: u["emisi"], sens.PER_TON: u["per_ton"]}
    if h["jenis"] == "mc":
        return _mc_tables(h, units)
    if h["jenis"] == "tornado":
        cols = [(T("Angka"), "text"), (T("Batas bawah"), "num"), (T("Batas atas"), "num"), (T("Satuan rentang"), "text")]
        for k, name in sens.METRICS.items():
            cols += [(T("{0} di batas bawah ({1})", name, Unit(units[k])), "num"), (T("{0} di batas atas ({1})", name, Unit(units[k])), "num")]
        cols += [(T("Berubah di batas bawah"), "text"), (T("Berubah di batas atas"), "text")]
        base = h["dasar"]
        rows = [[T("Tanpa perubahan"), None, None, "", *(base[k] for k in sens.METRICS for _ in (0, 1)), _changes(base), ""]]
        for r in h["baris"]:
            x, lo, hi = r["angka"], r["bawah"], r["atas"]
            rows.append([x["label"], lo["nilai"], hi["nilai"], _unit(x), *(side[k] for k in sens.METRICS for side in (lo, hi)), _changes(lo), _changes(hi)])
        return [dict(title=T("Uji sensitivitas"), cols=cols, rows=rows, bold=[0])]
    a, b = h["angka_x"], h["angka_y"]
    head = [(T("{0} ke bawah, {1} ke samping", b["label"], a["label"]), "text"), *((f"{v:g} {_unit(a)}", "num") for v in h["x"])]
    out = [dict(title=T("{0} ({1})", name, Unit(units[k])), cols=head, rows=[[f"{w:g} {_unit(b)}", *(c[k] for c in row)] for w, row in zip(h["y"], h["sel"])], bold=[])
           for k, name in sens.METRICS.items()]
    changed = [[f"{v:g} {_unit(a)}", f"{w:g} {_unit(b)}", _changes(c)] for w, row in zip(h["y"], h["sel"]) for v, c in zip(h["x"], row) if c["berubah"] or c["melanggar"]]
    if changed:
        out.append(dict(title=T("Sel yang pilihannya berubah atau melanggar batas"), cols=[(a["label"], "text"), (b["label"], "text"), (T("Yang berubah"), "text")], rows=changed, bold=[]))
    return out


def _mc_tables(h, units) -> list:
    num, text = lambda name: (name, "num"), lambda name: (name, "text")
    cols = [text(T("Ukuran")), text(T("Satuan")), num(T("Tanpa perubahan")), num("P10"), num("P50"), num("P90")]
    rows = [[name, Unit(units[k]), h["dasar"][k], *(h["persentil"][k] or (None,) * 3)] for k, name in sens.METRICS.items()]
    out = [dict(title=T("Simulasi Monte Carlo"), cols=cols, rows=rows, bold=[])]
    years = h["emisi_tahun"]
    out.append(dict(title=T("Emisi per tahun ({0})", Unit(units[sens.EMISI])), cols=[num(T("Tahun")), num(T("Tanpa perubahan")), num("P10"), num("P50"), num("P90")],
                    rows=[list(r) for r in zip(h["tahun"], years["dasar"], years["p10"], years["p50"], years["p90"])], bold=[]))
    if h["teknologi"]:
        cols = [text(T("Teknologi")), num(T("Hitungan")), num(T("Persen")), num(T("Tahun pertama (P10)")), num(T("Tahun pertama (P50)")), num(T("Tahun pertama (P90)")), num(T("Tanpa perubahan"))]
        rows = [[t["nama"], t["kali"], round(100 * t["kali"] / len(h["tarikan"]), 1), *(t["tahun"] or (None,) * 3), t["dasar"]] for t in h["teknologi"]]
        out.append(dict(title=T("Seberapa sering teknologi dipasang"), cols=cols, rows=rows, bold=[]))
    out.append(dict(title=T("Rentang angka"), cols=[text(T("Angka")), num(T("Batas bawah")), num(T("Paling mungkin")), num(T("Batas atas")), text(T("Satuan rentang"))],
                    rows=[[x["label"], x["low"], x["likely"], x["high"], _unit(x)] for x in h["angka"]], bold=[]))
    out.append(dict(title=T("Semua hitungan"), cols=[num(T("No.")), *(num(x["label"]) for x in h["angka"]), *(num(T("{0} ({1})", n, Unit(units[k]))) for k, n in sens.METRICS.items())],
                    rows=[[i + 1, *row, *(h["nilai"][k][i] for k in sens.METRICS)] for i, row in enumerate(h["tarikan"])], bold=[]))
    return out


def _unit(x) -> str:
    return T("poin") if x["unit"] == "poin" else Unit(x["unit"])


def notes(h) -> list:
    if h["jenis"] == "mc":
        out = [T("Skenario {0}, acuan {1}. Biaya total adalah nilai kini; emisi adalah jumlah Scope 1 dan 2 selama masa simulasi.", h["skenario"], h["acuan"]),
               T("Simulasi Monte Carlo: {0} hitungan, benih acak {1}. Rentangnya pilihan uji, bukan data.", h["n"], h["benih"]),
               T("Angka ditarik saling bebas; hubungan antarangka, misalnya harga gas dan batu bara, belum dimodelkan.")]
        return out + [t for t in (h["gagal"] and T("{0} hitungan tidak berhasil dan tidak ikut dihitung.", h["gagal"]),
                                  h["melanggar"] and T("{0} hitungan melanggar batas, jadi biayanya belum lengkap.", h["melanggar"])) if t]
    out = [T("Skenario {0}, acuan {1}. Biaya total adalah nilai kini; emisi adalah jumlah Scope 1 dan 2 selama masa simulasi.", h["skenario"], h["acuan"]),
           T("Uji sensitivitas tornado: setiap baris dihitung ulang dengan hanya angka itu yang diubah. Rentangnya pilihan uji, bukan perkiraan peluang.") if h["jenis"] == "tornado" else
           T("Uji sensitivitas dua arah: setiap sel dihitung ulang dengan hanya dua angka itu yang diubah. Rentangnya pilihan uji, bukan perkiraan peluang.")]
    if h["dasar"]["melanggar"]:
        out.append(T("Hasil tanpa perubahan sudah melanggar batas, jadi biayanya belum lengkap."))
    return out
