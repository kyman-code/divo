"""V-08: hasil contoh dibandingkan dengan hasil acuan.

Bila perubahan angka memang disengaja, jalankan `python tests/test_v08_acuan.py "alasan perubahan"`.
Perintah itu menulis acuan baru berstatus belum disahkan dan mencatat alasannya.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from divo import __version__  # noqa: E402
from divo.example import example_results  # noqa: E402

FILE = Path(__file__).with_name("acuan_v08.json")
PICK = {
    "emisi_total": ("scope1", "scope2", "co2_proses", "co2_energi", "co2_biogenik", "ditangkap"),
    "biaya": ("tujuan", "investasi", "cicilan_semua", "cicilan_sosial", "operasi", "energi_bahan", "pajak_karbon", "biaya_sistem"),
}


def snapshot():
    out = {}
    for name, r in example_results().items():
        d = out[name] = {}
        for table, cols in PICK.items():
            for c in cols:
                d[f"{table}.{c}"] = [round(v, 6) for v in r.series(table, c).values()]
        for f in r.project.flow:
            d[f"pakai.{f}"] = [round(v, 6) for v in r.series("neraca", "pakai", aliran=f).values()]
        for t in r.project.tech:
            d[f"aktivitas.{t}"] = [round(v, 6) for v in r.series("aktivitas", "aktivitas", teknologi=t).values()]
        d["tahun_bertentangan"] = [c["tahun"] for c in r.conflicts]
    return out


def test_v08_sama_dengan_hasil_acuan():
    want, got = json.loads(FILE.read_text("utf-8"))["hasil"], snapshot()
    assert want.keys() == got.keys()
    changed = [f"{s} / {k} / {2025 + i}: {a} menjadi {b}" for s in want for k in want[s]
               for i, (a, b) in enumerate(zip(want[s][k], got[s][k], strict=True)) if b != pytest.approx(a, rel=1e-6, abs=1e-4)]
    assert not changed, f"{len(changed)} angka berubah, contoh:\n" + "\n".join(changed[:10])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Tulis alasan perubahannya sebagai satu argumen.")
    log = json.loads(FILE.read_text("utf-8"))["riwayat"] if FILE.exists() else []
    log.append({"versi": __version__, "alasan": sys.argv[1], "disahkan": False})
    FILE.write_text(json.dumps({"riwayat": log, "hasil": snapshot()}, ensure_ascii=False, indent=0), "utf-8")
    print("Acuan ditulis, menunggu pengesahan:", FILE)
