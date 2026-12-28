"""Implementasi pembanding, ditulis langsung dari Hanaoka dkk. (2015) bagian I.2.1.

Sengaja TIDAK memakai modul Divo mana pun. Notasinya mengikuti manual:
l alat, p proses penangkapan, j layanan, k energi, h angkatan. Satu sektor dan satu wilayah.
Solver yang dipakai scipy.linprog (HiGHS titik interior), jadi yang independen adalah rumus dan
susunan modelnya, bukan pustaka solvernya.

`cohort=False` : X per (l, p), seperti persamaan (7). Dipakai bila kinerja semua angkatan sama.
`cohort=True`  : X per (l, p, h), untuk memeriksa kinerja menurut tahun pasang.
"""
import numpy as np
from scipy.optimize import linprog


def _t(v, year):
    """Data berupa angka tetap atau (nilai tahun awal, perubahan per tahun)."""
    return v if not isinstance(v, tuple) else v[0] + v[1] * year


def solve_manual(d, cohort=False):
    """Mengembalikan daftar (biaya total, emisi) per tahun; berhenti di tahun pertama yang tidak layak."""
    out, prev_r = [], None
    # stok: (l, p, h, tahun kinerja) -> jumlah
    S = {(l, "-", h, h): q for l, a in d["alat"].items() for h, q in a["stok"].items()}
    for y in range(d["tahun"]):
        if y:                                                           # (23), (26)
            SS = {}
            for (l, p, h, v), q in S.items():
                T, b = d["alat"][l]["T"], d["alat"][l]["beta"]
                sr = max(0.0, 1 - b * (y - h) ** (b - 1) / T ** b)
                if q * sr > 1e-9:
                    SS[l, p, h, v] = q * sr
        else:
            SS = dict(S)
        combos = [(l, p) for l, a in d["alat"].items() for p in a["proses"]]
        R = [("r", c) for c in combos]
        M = [("m", s, p) for s in SS for (l, p) in combos if l == s[0] and p != s[1] and s[1] == "-"]
        cells = sorted(set(SS) | {(l, p, y, y) for l, p in combos} | {(m[1][0], m[2], m[1][2], y) for m in M})
        X = [("x", s) for s in cells] if cohort else [("x", c) for c in combos]
        col = {v: i for i, v in enumerate(R + M + X)}
        n = len(col)
        c, kembar, Aub, bub = np.zeros(n), np.zeros(n), [], []

        def E(k, l, p, v):                                              # (36)
            return (1 + d["proses"][p]["e"]) * _t(d["alat"][l]["E"].get(k, 0.0), v)

        def Eprime(l, v):
            return sum(_t(e, v) for e in d["alat"][l]["E"].values())

        def anu(B, l, sc):                                              # (33), (34)
            a, T = d["alat"][l]["alpha"], d["alat"][l]["T"]
            return B * (1 - sc) * a * (1 + a) ** T / ((1 + a) ** T - 1)

        def emis(l, p, v):                                              # (2)
            a = d["alat"][l]
            dm = d["proses"][p]["d"]
            xi = _t(a.get("xi", 0.0), y)
            return (a["f0"] + sum(d["energi"][k]["f"] * (1 - xi) * E(k, l, p, v) * (1 - a["U"].get(k, 0.0))
                                  for k in a["E"])) * (1 - dm)

        def cost(l, p, v):                                              # (37), (38), pajak energi
            a = d["alat"][l]
            xi = _t(a.get("xi", 0.0), y)
            g0 = a["g0"] + d["proses"][p]["g"] * Eprime(l, v)
            return g0 + sum((_t(d["energi"][k]["g"], y) + d["energi"][k]["pajak"]) * (1 - xi) * E(k, l, p, v)
                            for k in a["E"])

        def lp_of(x):
            """(l, p, tahun kinerja) untuk satu kolom X."""
            return (x[1][0], x[1][1], x[1][3]) if cohort else (x[1][0], x[1][1], y)

        for q in R:
            l, p = q[1]
            B = _t(d["alat"][l]["B"], y) + d["proses"][p]["b"] * Eprime(l, y)      # (35)
            c[col[q]] = anu(B, l, d["alat"][l]["SC"])
        for q in M:
            l = q[1][0]
            tukar = anu(d["proses"][q[2]]["b"] * Eprime(l, y), l, 0.0)            # biaya pertukaran
            # Manual tidak menentukan angkatan mana yang ditukar dulu bila biayanya sama; di sini yang termuda.
            c[col[q]] = tukar + max(tukar, 1.0) * 1e-7 * (y - q[1][2])
            kembar[col[q]] = c[col[q]] - tukar
        tax = _t(d["pajak_emisi"], y)
        for q in X:
            c[col[q]] = cost(*lp_of(q)) + tax * emis(*lp_of(q))                    # (39)

        def le(row, rhs):
            Aub.append(row)
            bub.append(rhs)

        def row(pairs):
            z = np.zeros(n)
            for q, v in pairs:
                z[col[q]] += v
            return z

        def stock_row(match):                                           # (22): S = SS + r + M masuk - M keluar
            z, const = np.zeros(n), 0.0
            for s in cells:
                if not match(s):
                    continue
                const += SS.get(s, 0.0)
                if s[2] == y:
                    z[col["r", (s[0], s[1])]] += 1
                for m in M:
                    if m[1] == s:
                        z[col[m]] -= 1
                    if (m[1][0], m[2], m[1][2], y) == s:
                        z[col[m]] += 1
            return z, const

        for q in X:                                                     # (7)
            lam = d["alat"][q[1][0]]["operasi"]
            z, k0 = stock_row((lambda s: s == q[1]) if cohort else (lambda s: s[:2] == q[1]))
            le(row([(q, 1.0)]) - lam * z, lam * k0)
        for s in SS:                                                    # (27)
            le(row([(m, 1.0) for m in M if m[1] == s]), SS[s])

        def A(j, q):
            l, p, v = lp_of(q)
            return _t(d["alat"][l]["A"].get(j, 0.0), v)

        for j, D in d["permintaan"].items():                            # (8)
            le(-row([(q, d["psi"].get(j, 1.0) * A(j, q)) for q in X]), -_t(D, y))
        for j in d["internal"]:                                         # (9): layanan j = energi k
            pairs = [(q, d["psi"].get(j, 1.0) * A(j, q)) for q in X]
            for q in X:
                l, p, v = lp_of(q)
                pairs.append((q, -(1 - _t(d["alat"][l].get("xi", 0.0), y)) * E(j, l, p, v)))
            le(-row(pairs), 0.0)
        for (j, ls), (lo, hi) in d["pangsa"].items():                   # (10)-(13)
            top = [(q, A(j, q)) for q in X if q[1][0] in ls]
            allq = [(q, A(j, q)) for q in X]
            if hi is not None:
                le(row(top) - hi * row(allq), 0.0)
            if lo is not None:
                le(lo * row(allq) - row(top), 0.0)
        for l, (lo, hi) in d["bangun"].items():                         # (16), (17)
            z = row([(q, 1.0) for q in R if q[1][0] == l])
            le(z, hi)
            le(-z, -lo)
        if prev_r is not None:                                          # (18)
            for l, eta in d["laju"].items():
                le(row([(q, 1.0) for q in R if q[1][0] == l]), (1 + eta) * prev_r[l])
        for l, (lo, hi) in d["batas_stok"].items():                     # (20), (21)
            z, k0 = stock_row(lambda s: s[0] == l)
            le(z, hi - k0)
            le(-z, k0 - lo)
        for k, (lo, hi) in d["pasokan"].items():                        # (3), (5), (6)
            z = row([(q, (1 - _t(d["alat"][q[1][0]].get("xi", 0.0), y)) * E(k, *lp_of(q))) for q in X])
            le(z, hi)
            le(-z, -lo)
        if d["batas_emisi"] is not None:                                # (4)
            le(row([(q, emis(*lp_of(q))) for q in X]), _t(d["batas_emisi"], y))

        res = linprog(c, A_ub=np.array(Aub), b_ub=np.array(bub), method="highs-ipm")
        if res.status != 0:
            out.append(None)
            return out
        x = res.x
        out.append((res.fun - kembar @ x, sum(x[col[q]] * emis(*lp_of(q)) for q in X)))
        S = {}
        for s in cells:
            z, k0 = stock_row(lambda q: q == s)
            q = float(z @ x) + k0
            if q > 1e-9:
                S[s] = q
        prev_r = {l: sum(x[col[q]] for q in R if q[1][0] == l) for l in d["alat"]}
    return out
