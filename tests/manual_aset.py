"""Hitungan pembanding untuk umur aset dan rincian biaya v1.1 (pagar P-7).

Sengaja TIDAK memakai modul Divo mana pun, dan susunannya dibuat berbeda: setiap kelompok alat berupa satu baris daftar,
kapasitasnya variabel tersendiri, dan semua batas berupa persamaan. Solver-nya scipy.linprog. Satu produk, beberapa alat,
satu bahan bakar per alat.
"""
import numpy as np
from scipy.optimize import linprog


def cicilan(rate, n):
    return 1 / n if rate == 0 else rate / (1 - (1 + rate) ** -n)


def bunga_bangun(rate, n):
    """Dana dibagi rata ke n tahun; bagian ke-k dibayar k - 1/2 tahun sebelum alatnya selesai."""
    return 1.0 if n == 0 else float(np.mean([(1 + rate) ** (k - 0.5) for k in range(1, n + 1)]))


def hitung(d):
    """`d`: lihat acak_aset di cases.py. Mengembalikan satu kamus per tahun, atau None di tahun yang tidak punya jawaban."""
    alat, out = d["alat"], []
    # [nama alat, tahun pasang, tahun kinerja, tahun terakhir + 1, sudah diperpanjang, jumlah]
    ada = [[n, y, y, y + a["umur"], False, q] for n, a in alat.items() for y, q in a["stok"].items()]

    def bangun(n, y):
        a = alat[n]
        return sum(a["bangun"]) * (1 - a["turun"]) ** max(0, y)

    def tetap(n, perf):
        a = alat[n]
        return a["tetap"] + a["tetap_persen"] * bangun(n, perf)

    for y in range(d["tahun"]):
        habis = [g for g in ada if g[3] <= y] if y else []
        ada = [g for g in ada if g not in habis]
        kelompok = [[*g[:5]] for g in ada]
        kol, biaya, seri = [], [], []

        def kolom(nama, c, tambahan=0.0):
            kol.append(nama)
            biaya.append(c)
            seri.append(tambahan)
            return len(kol) - 1

        ubah = []                                        # (indeks kelompok, indeks kolom, tanda)
        for n, a in alat.items():
            if a["mulai"] is not None and y < a["mulai"]:
                continue
            kelompok.append([n, y, y, y + a["umur"], False])
            c = bangun(n, y) * (1 - a["subsidi"]) * cicilan(a["bunga"], a["umur"]) * bunga_bangun(a["bunga"], a["masa"])
            ubah.append((len(kelompok) - 1, kolom(("baru", n), c), 1))
        for i, g in enumerate(ada):
            a = alat[g[0]]
            if a["cara"] == "dini" and y:
                c = a["bunga"] * (a["bongkar"] - a["sisa"])
                ubah.append((i, kolom(("dini", i), c, 1.0 + g[3] - y), -1))
        for g in habis:
            a = alat[g[0]]
            if a["cara"] == "perpanjang" and not g[4]:
                kelompok.append([g[0], g[1], g[2], y + a["tambah"], True])
                ubah.append((len(kelompok) - 1, kolom(("panjang", tuple(g[:3])), a["biaya_tambah"] * cicilan(a["bunga"], a["tambah"])), 1))
        # Kapasitas sesudah semua perubahan adalah variabel, dan biaya tetapnya dibayar atas variabel itu
        K = [kolom(("kap", i), tetap(g[0], g[2])) for i, g in enumerate(kelompok)]
        X = []
        for i, (n, dibangun, perf, akhir, lama) in enumerate(kelompok):
            a = alat[n]
            pakai = a["pakai"] * (1 + a["tua"]) ** (y - perf)
            X.append(kolom(("jalan", i), a["variabel"] + pakai * (d["harga"][a["bahan"]] + d["pajak"] * d["faktor"][a["bahan"]])))
        m = len(kol)
        Aeq, beq, Aub, bub = [], [], [], []

        def baris(isi, ke, nilai, kanan):
            z = np.zeros(m)
            for j, v in isi:
                z[j] += v
            ke.append(z)
            nilai.append(kanan)

        for i in range(len(kelompok)):
            baris([(K[i], 1.0)] + [(j, -t) for g, j, t in ubah if g == i], Aeq, beq, ada[i][5] if i < len(ada) else 0.0)
            a = alat[kelompok[i][0]]
            baris([(X[i], 1.0), (K[i], -a["siap"])], Aub, bub, 0.0)
            baris([(X[i], -1.0), (K[i], a["minimum"])], Aub, bub, 0.0)
        atas = [None] * m
        for j, k in enumerate(kol):
            if k[0] == "panjang":
                atas[j] = next(g[5] for g in habis if tuple(g[:3]) == k[1])
        baris([(X[i], -1.0) for i in range(len(kelompok))], Aub, bub, -(d["minta"][0] + d["minta"][1] * y))
        for n, (lo, hi) in d["pangsa"].items():
            baris([(X[i], (1.0 if g[0] == n else 0.0) - hi) for i, g in enumerate(kelompok)], Aub, bub, 0.0)
        A, b, teliti = np.array(Aub), np.array(bub), dict(method="highs", options=dict(primal_feasibility_tolerance=1e-9, dual_feasibility_tolerance=1e-9))
        got = linprog(biaya, A_ub=A, b_ub=b, A_eq=np.array(Aeq), b_eq=beq, bounds=[(0, u) for u in atas], **teliti)
        if got.status != 0:
            out.append(None)
            return out
        # Bila biayanya sama, yang dipensiunkan sesedikit mungkin dan yang sisa umurnya paling pendek lebih dulu
        # (semua jawaban berbiaya terendah: batas yang berharga tetap mentok, kolom yang merugikan tetap di batasnya).
        ikat = got.ineqlin.marginals < -1e-7
        batas = [(0, 0) if lo > 1e-7 else (u, u) if hi < -1e-7 else (0, u) for u, lo, hi in zip(atas, got.lower.marginals, got.upper.marginals)]
        lagi = linprog(seri, A_ub=A[~ikat], b_ub=b[~ikat], A_eq=np.vstack([Aeq, A[ikat]]), b_eq=[*beq, *b[ikat]], bounds=batas, **teliti)
        x = lagi.x if lagi.status == 0 else got.x
        pensiun = {n: 0.0 for n in alat}
        for g in habis:
            pensiun[g[0]] += g[5] - sum(x[j] for j, k in enumerate(kol) if k == ("panjang", tuple(g[:3])))
        dini = {n: sum(x[j] for j, k in enumerate(kol) if k[0] == "dini" and ada[k[1]][0] == n) for n in alat}
        out.append(dict(
            biaya=float(np.array(biaya) @ x), kapasitas={n: sum(x[K[i]] for i, g in enumerate(kelompok) if g[0] == n) for n in alat},
            habis=pensiun, dini=dini, diperpanjang=sum(x[j] for j, k in enumerate(kol) if k[0] == "panjang"),
            tetap=sum(x[K[i]] * tetap(g[0], g[2]) for i, g in enumerate(kelompok)),
            bongkar=sum((pensiun[n] + dini[n]) * a["bongkar"] for n, a in alat.items()), sisa=sum((pensiun[n] + dini[n]) * a["sisa"] for n, a in alat.items()),
            nilai=sum(x[j] * bangun(ada[k[1]][0], ada[k[1]][1]) * min(1, (ada[k[1]][3] - y) / alat[ada[k[1]][0]]["umur"]) for j, k in enumerate(kol) if k[0] == "dini"),
            emisi=sum(x[X[i]] * alat[g[0]]["pakai"] * (1 + alat[g[0]]["tua"]) ** (y - g[2]) * d["faktor"][alat[g[0]]["bahan"]] for i, g in enumerate(kelompok))))
        ada = [[*g, float(x[K[i]])] for i, g in enumerate(kelompok) if x[K[i]] > 1e-9]
    return out
