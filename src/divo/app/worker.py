"""Proses hitung terpisah (H-01): aplikasi tetap bisa dipakai, dan perhitungan bisa dihentikan kapan saja.

Masukan: satu baris JSON {data, skenario: [...]} di stdin. Keluaran: satu JSON per baris di stdout.
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict


def work(book, scenario, say) -> None:
    """Menghitung satu skenario dan melaporkan kemajuannya lewat `say`. Dipakai juga oleh demo web."""
    from ..model import DataError
    from ..store import calculate
    start = time.perf_counter()
    spent = lambda: round(time.perf_counter() - start, 2)
    say(jenis="mulai", skenario=scenario)
    try:
        _, run = calculate(book, scenario, lambda y: say(jenis="tahun", skenario=scenario, tahun=y))
        say(jenis="selesai", skenario=scenario, detik=spent(), hasil=asdict(run))
    except DataError as e:
        say(jenis="data", skenario=scenario, detik=spent(),
            pesan=[dict(level="salah", text=p.text, scenario=p.scenario, addr=list(p.addr) if p.addr else None) for p in e.details]
            if hasattr(e, "details") else [dict(level="salah", text=t, scenario=scenario, addr=None) for t in e.problems])
    except Exception as e:                               # satu skenario gagal tidak menghentikan yang lain
        say(jenis="gagal", skenario=scenario, detik=spent(), pesan=f"{type(e).__name__}: {e}")


def main() -> int:
    out = sys.stdout
    sys.stdout = sys.stderr                              # cetakan solver tidak boleh mengotori jalur pesan

    def say(**x):
        out.write(json.dumps(x, ensure_ascii=False) + "\n")
        out.flush()

    job = json.loads(sys.stdin.readline())
    from ..store import from_dict
    book = from_dict(job["data"])
    for s in job["skenario"]:
        work(book, s, say)
    return 0


if __name__ == "__main__":
    sys.exit(main())