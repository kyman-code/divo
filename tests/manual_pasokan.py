"""Hitungan pembanding untuk pasokan energi v1.1 (pagar P-7).

Sengaja TIDAK memakai modul Divo mana pun, dan susunannya dibuat berbeda: daya tersambung adalah variabel yang dibayar penuh,
setiap pembelian dipecah menjadi bagian biasa dan bagian yang ditutup REC, dan emisi kedua basis berupa variabel tersendiri.
Solver-nya scipy.linprog. Satu produk memakai listrik dan uap.
"""
import numpy as np
from scipy.optimize import linprog


def cicilan(rate, n):
    return rate / (1 - (1 + rate) ** -n)


def hitung(d):
    """`d`: lihat acak_pasokan di cases.py. Satu kamus per tahun, atau None di tahun yang tidak punya jawaban."""
    out, pembangkit = [], d["pembangkit"]
    ada = {(n, y): q for n, a in pembangkit.items() for y, q in a["stok"].items()}
    for y in range(d["tahun"]):
        ada = {(n, h): q for (n, h), q in ada.items() if h + pembangkit[n]["umur"] > y}
        kol, biaya, lo, hi = {}, [], [], []

        def kolom(nama, c=0.0, bawah=0.0, atas=None):
            kol[nama] = len(biaya)
            biaya.append(c)
            lo.append(bawah)
            hi.append(atas)

        A, b, Aeq, beq = [], [], [], []

        def baris(isi, kanan, sama=False):
            z = [0.0] * 200
            for nama, v in isi:
                z[kol[nama]] += v
            (Aeq if sama else A).append(z)
            (beq if sama else b).append(kanan)

        pajak = d["pajak"]
        kolom("scope1", pajak)
        kolom("lokasi", pajak if d["kena"] == "lokasi" else 0.0)
        kolom("pasar", pajak if d["kena"] == "pasar" else 0.0)
        if d["batas"]:
            basis, (awal, ubah) = d["batas"]
            baris([("scope1", 1.0), (basis, 1.0)], awal + ubah * y)
        rec = {n: r for n, r in d["rec"].items() if r["mulai"] <= y <= r["akhir"]}
        for n, r in rec.items():
            kolom(("rec", n), r["harga"], 0.0, r["maks"])
        for n, s in d["penjual"].items():
            buka = s["mulai"] <= y <= s["akhir"]
            kolom(("beli", n), s["harga"][0] + s["harga"][1] * y, s["min"] if buka else 0.0, s["maks"] if buka else 0.0)
            kolom(("biasa", n))
            for r in rec:
                kolom(("hijau", n, r))
            baris([(("beli", n), 1.0), (("biasa", n), -1.0), *((("hijau", n, r), -1.0) for r in rec)], 0.0, True)
            if s["jam"] and buka:
                kolom(("daya", n), s["beban"], s["tetap"], None if s["daya"] is None else max(s["daya"], s["tetap"]))
                baris([(("beli", n), 1.0), (("daya", n), -s["jam"])], 0.0)
                if s["daya"] is not None:
                    baris([(("beli", n), 1.0)], s["daya"] * s["jam"])
        for r in rec:
            baris([*((("hijau", n, r), 1.0) for n in d["penjual"]), (("rec", r), -1.0)], 0.0, True)
        for n, s in d["bahan bakar"].items():
            kolom(("bahan", n), s["harga"], 0.0, s["maks"])
        for n, a in pembangkit.items():
            kolom(("bangun", n), a["investasi"] * cicilan(a["bunga"], a["umur"]))
            kolom(("jalan", n), a["operasi"])
            baris([(("jalan", n), 1.0), (("bangun", n), -1.0)], sum(q for (m, _), q in ada.items() if m == n))
            if a["kap"] is not None:
                baris([(("bangun", n), 1.0)], a["kap"] - sum(q for (m, _), q in ada.items() if m == n))
        jalan = {j: [(("jalan", n), 1.0) for n, a in pembangkit.items() if a["hasil"] == j] for j in ("listrik", "uap")}
        listrik = [(("beli", n), 1.0) for n in d["penjual"]] + jalan["listrik"]
        baris([(k, -v) for k, v in listrik] + [(("jalan", n), a["listrik"]) for n, a in pembangkit.items()], -d["listrik"] * d["produk"])
        baris([(k, -v) for k, v in jalan["uap"]], -d["uap"] * d["produk"])
        baris([(("bahan", n), -1.0) for n in d["bahan bakar"]] + [(("jalan", n), a["bara"]) for n, a in pembangkit.items()], 0.0)
        baris([(k, (1.0 if k == ("jalan", "PLTS") else 0.0) - d["serap"]) for k, _ in listrik], 0.0)
        baris([("scope1", 1.0), *((("jalan", n), -a["bara"] * d["ef bara"]) for n, a in pembangkit.items())], 0.0, True)
        baris([("lokasi", 1.0), *((("beli", n), -s["lokasi"]) for n, s in d["penjual"].items())], 0.0, True)
        baris([("pasar", 1.0), *((("biasa", n), -s["pasar"]) for n, s in d["penjual"].items())], 0.0, True)
        m = len(biaya)
        got = linprog(biaya, A_ub=np.array(A)[:, :m], b_ub=b, A_eq=np.array(Aeq)[:, :m], b_eq=beq, bounds=list(zip(lo, hi)), method="highs",
                      options=dict(primal_feasibility_tolerance=1e-9, dual_feasibility_tolerance=1e-9))
        if got.status != 0:
            return [*out, None]
        x = {k: float(got.x[i]) for k, i in kol.items()}
        out.append(dict(biaya=float(got.fun), scope1=x["scope1"], lokasi=x["lokasi"], pasar=x["pasar"], beli={n: x["beli", n] for n in d["penjual"]},
                        rec=sum(x["rec", n] for n in rec), belanja_rec=sum(x["rec", n] * r["harga"] for n, r in rec.items()), jalan={n: x["jalan", n] for n in pembangkit},
                        beban=sum(x["daya", n] * s["beban"] for n, s in d["penjual"].items() if ("daya", n) in x)))
        ada |= {(n, y): x["bangun", n] for n in pembangkit if x["bangun", n] > 1e-9}
    return out
