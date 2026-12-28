"""Sidik persoalan yang dikirim ke solver (P-2). Dijalankan dengan kode v1.0.0, hasilnya disimpan di tests/sidik_v10.json.

    PYTHONPATH=<src v1.0.0>;<tests v1.0.0> python tools/sidik_solver.py tests/sidik_v10.json
    PYTHONPATH=<src v1.0.0>;<tests v1.0.0> python tools/sidik_solver.py tests/sidik_v10_py311.json --sum-lama

Sejak Python 3.12, sum() menjumlahkan pecahan dengan pembulatan yang lebih teliti, jadi digit terakhirnya bisa berbeda.
Karena itu Python 3.11 punya berkas sidik sendiri; --sum-lama meniru penjumlahannya di Python yang lebih baru.
"""
import builtins
import hashlib
import json
import sys


def fingerprints(kinds=("contoh", "acak"), bagian=(0, 1)) -> dict:
    """`bagian` = (ke, dari): sebagian perhitungan saja, supaya uji bisa berjalan bersamaan. {nama perhitungan: sidik semua matriks, biaya, dan batas yang diterima solver}. Sama berarti persoalannya sama persis."""
    from cases import random_case, to_divo

    from divo import yearly
    from divo.examples import EXAMPLES
    from divo.run import optimize
    seen, asli, urut = [], yearly._run, iter(range(10 ** 6))
    mine = lambda: next(urut) % bagian[1] == bagian[0]

    def rekam(cost, upper, rows):
        seen.append(repr((list(map(float, cost)), list(map(float, upper)), [([int(i) for i in r[0]], list(map(float, r[1])), float(r[2]), float(r[3])) for r in rows])))
        return asli(cost, upper, rows)

    def sidik():
        h = hashlib.sha256("\n".join(seen).encode()).hexdigest()[:24]
        n = len(seen)
        seen.clear()
        return [n, h]
    out = {}
    yearly._run = rekam
    try:
        if "contoh" in kinds:
            for k in ("semen", "baja"):          # contoh yang sudah ada di v1.0.0
                b = EXAMPLES[k][2]()
                for s in b.scenarios:
                    if s.mode == "optimasi" and mine():
                        b.run(s.name)
                        out[f"{k} / {s.name}"] = sidik()
        if "acak" in kinds:
            for seed in range(40):
                for vintage in (False, True):
                    if not mine():
                        continue
                    optimize(to_divo(random_case(seed, vintage)))
                    out[f"acak {seed} {'tahun-pasang' if vintage else 'manual'}"] = sidik()
    finally:
        yearly._run = asli
    return out


def sum_lama(items, /, start=0):
    """sum() seperti di Python 3.11: dijumlahkan satu per satu."""
    for x in items:
        start = start + x
    return start


if __name__ == "__main__":
    if "--sum-lama" in sys.argv:
        builtins.sum = sum_lama
    got = fingerprints()
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
        json.dump(got, f, ensure_ascii=False, indent=0)
    print(len(got), "perhitungan,", sum(n for n, _ in got.values()), "persoalan")
