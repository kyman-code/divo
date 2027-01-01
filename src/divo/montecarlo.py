"""v1.3 tahap 4: simulasi Monte Carlo (D4).

Semua angka yang tidak pasti diubah sekaligus, berkali-kali, lalu setiap hitungan diukur dengan mesin uji
sensitivitas. Daftar angkanya sama, dan proyeknya tidak disentuh. Angka ditarik saling bebas: hubungan
antarangka, misalnya harga gas dan batu bara, tidak dimodelkan.
"""
from __future__ import annotations

import numpy as np

from .bahasa import T
from .book import ACCOUNT
from .model import DataError
from .sensitivity import BIAYA, EMISI, PER_TON, METRICS, SensError, _check, _drive, _known, _Lab

RUNS, MOST_RUNS, SEED = 500, 10000, 1
LEVELS = (10, 50, 90)                                  # P10, P50, P90


def quantile(u, low: float, high: float, likely: float | None = None):
    """Mengubah angka acak 0 sampai 1 menjadi nilai: rata antara bawah dan atas, atau segitiga bila ada yang paling mungkin."""
    u = np.asarray(u, float)
    if high == low:
        return np.full(u.shape, float(low))
    if likely is None:
        return low + u * (high - low)
    left = (likely - low) / (high - low)
    return np.where(u < left, low + np.sqrt(u * (high - low) * (likely - low)), high - np.sqrt((1 - u) * (high - low) * (high - likely)))


def draws(chosen, runs: int, seed: int):
    """Matriks `runs` x angka. Benih yang sama memberi matriks yang sama, dan menambah `runs` hanya menambah baris."""
    u = np.random.default_rng(seed).random((runs, len(chosen)))
    return np.column_stack([quantile(u[:, j], x.low, x.high, likely) for j, (x, likely) in enumerate(chosen)])


def _whole(v, low, high) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and low <= v <= high


def _checked(chosen, runs, seed):
    if not chosen:
        raise SensError(T("Pilih minimal satu angka untuk diuji."))
    for x, likely in chosen:
        _check(x)
        if x.low > x.high:
            raise SensError(T("{0}: batas bawah tidak boleh di atas batas atas.", x.label))
        if likely is not None and not (isinstance(likely, (int, float)) and x.low <= likely <= x.high):
            raise SensError(T("{0}: nilai paling mungkin harus di antara batas bawah dan atas.", x.label))
    if not _whole(runs, 2, MOST_RUNS):
        raise SensError(T("Jumlah hitungan harus bilangan bulat 2 sampai {0}.", MOST_RUNS))
    if not _whole(seed, 0, 2 ** 32 - 1):
        raise SensError(T("Benih acak harus bilangan bulat, nol atau lebih."))


def _annual(r) -> dict:
    return {row["tahun"]: row.get("scope1_co2e", row["scope1"]) + row["scope2"] for row in r.tables["emisi_total"]}


def _installed(r) -> dict:
    """{teknologi: tahun pertama dibangun baru atau dipasang sebagai retrofit}."""
    out = {}
    for row in r.tables["pembangunan"]:
        if row["kapasitas"] > 1e-6:
            out[row["teknologi"]] = min(row["tahun"], out.get(row["teknologi"], row["tahun"]))
    return out


def _levels(values):
    have = [v for v in values if v is not None]
    return np.percentile(have, LEVELS).tolist() if have else None


def simulate(b, scenario, ref, chosen, runs=RUNS, seed=SEED, tick=None) -> dict:
    """`chosen` berisi (angka uji sensitivitas, nilai paling mungkin atau None)."""
    return _drive(simulate_steps(b, scenario, ref, chosen, runs, seed), tick)


def simulate_steps(b, scenario, ref, chosen, runs=RUNS, seed=SEED):
    """Seperti `simulate`, tetapi satu hitungan setiap langkah, supaya bisa dihentikan di tengah jalan."""
    _known(b, scenario, ref)
    _checked(chosen, runs, seed)
    lab = _Lab(b, scenario, ref, runs + 1)
    got = yield from lab.solve()                       # hitungan tanpa perubahan, sebagai pembanding
    base, mine = lab.measure(got), got[scenario]
    plain_year, plain_built = _annual(mine), _installed(mine)
    years, names = sorted(plain_year), [t.name for t in mine.project.techs]
    nilai, yearly, used = {k: [] for k in METRICS}, [], []
    often, failed, broken = {n: [] for n in names}, 0, 0            # per teknologi: tahun pertama di tiap hitungan yang memasangnya
    neutral = [x.middle if x.kind in ("hemat", "gas") else 0 for x, _ in chosen]
    for i, row in enumerate(draws(chosen, runs, seed).tolist()):
        # angka yang tidak berubah dilewati, supaya rentang nol persis sama dengan hitungan biasa
        changes = [(x, v) for (x, _), v, same in zip(chosen, row, neutral) if v != same]
        try:
            got = yield from lab.solve(changes)
        except DataError:
            failed += 1
            lab.done = (i + 2) * len(lab.names)
            continue
        out, mine = lab.measure(got), got[scenario]
        for k in METRICS:
            nilai[k].append(out[k])
        year = _annual(mine)
        yearly.append([year.get(y, 0.0) for y in years])
        used.append(row)
        broken += out["melanggar"]
        for name, first in _installed(mine).items():
            often.setdefault(name, []).append(first)
    if not used:
        raise SensError(T("Tidak satu pun hitungan berhasil. Persempit rentangnya."))
    bands = np.percentile(np.array(yearly), LEVELS, axis=0).tolist()
    chosen_tech = None
    if b.mode(scenario) != ACCOUNT:                    # D4-4: di accounting rencananya tetap
        chosen_tech = [dict(nama=n, kali=len(often[n]), dasar=plain_built.get(n),
                            tahun=np.percentile(often[n], LEVELS, method="nearest").astype(int).tolist() if often[n] else None)
                       for n in sorted(often, key=lambda n: -len(often[n]))]
    return lab.head() | dict(
        jenis="mc", n=runs, benih=seed, gagal=failed, melanggar=int(broken), dasar={k: base[k] for k in METRICS},
        angka=[x.to_dict() | dict(likely=likely) for x, likely in chosen], tarikan=used, nilai=nilai,
        persentil={k: _levels(v) for k, v in nilai.items()}, tahun=years,
        emisi_tahun=dict(dasar=[plain_year[y] for y in years], p10=bands[0], p50=bands[1], p90=bands[2]), teknologi=chosen_tech)
