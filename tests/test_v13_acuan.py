"""Pengaman v1.3: hasil setiap skenario di semua contoh harus sama dengan v1.2.1.

Acuan direkam dengan kode v1.2.1 sebelum pengembangan v1.3 dimulai. Berkas itu tidak ditulis ulang tanpa persetujuan
pemilik. Bila perubahan angka memang disetujui: `python tests/test_v13_acuan.py --rekam`, lalu catat alasannya di commit.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from divo.examples import EXAMPLES  # noqa: E402

FILE = Path(__file__).with_name("acuan_v121.json")
NAMES = ("semen", "baja", "pasokan", "kertas", "amonia", "tekstil", "minuman")
BY = dict(neraca="aliran", aktivitas="teknologi", pembangunan="teknologi", pensiun="teknologi", perpanjangan="teknologi",
          pembelian="pemasok", emisi_total=None, biaya=None)


def figures(r) -> dict:
    """{nama deret: [angka per tahun]} dari satu hasil hitung, ditambah batas yang mentok, harga, dan catatan."""
    years = list(r.project.years)
    out = {}
    for table, by in BY.items():
        for row in r.tables[table]:
            for column, v in row.items():
                if column in ("tahun", "dibangun", "kinerja", "sampai") or isinstance(v, str) or not isinstance(v, (int, float)):
                    continue
                key = f"{table}.{column}" + (f"/{row[by]}" if by else "")
                out.setdefault(key, [0.0] * len(years))[row["tahun"] - years[0]] += v
    out = {k: [float(f"{v:.10g}") for v in series] for k, series in out.items()}
    out["harga_aliran"] = [float(f"{p['harga']:.6g}") for p in r.prices]
    out["batas_mentok"] = [f"{a['tahun']} {a['batas']} {a['arah']}" for a in r.active]
    out["bertentangan"] = [f"{c['tahun']}: {'; '.join(c['batas'])}" for c in r.conflicts]
    out["catatan"] = list(r.notes)
    return out


def snapshot(name: str) -> dict:
    book = EXAMPLES[name][2]()
    return {s.name: figures(book.run(s.name)) for s in book.scenarios}


def differences(want: dict, got: dict) -> list:
    out = []
    if want.keys() != got.keys():
        return [f"skenario berbeda: {sorted(want)} menjadi {sorted(got)}"]
    for scenario, series in want.items():
        for key in sorted({*series, *got[scenario]}):
            a, b = series.get(key), got[scenario].get(key)
            same = a == b or (a is not None and b is not None and len(a) == len(b) and all(
                x == y or (not isinstance(x, str) and y == pytest.approx(x, rel=1e-6, abs=1e-4)) for x, y in zip(a, b)))
            if not same:
                out.append(f"{scenario} / {key}")
    return out


@pytest.mark.parametrize("name", NAMES)
def test_contoh_sama_dengan_v121(name):
    changed = differences(json.loads(FILE.read_text("utf-8"))[name], snapshot(name))
    assert not changed, f"{len(changed)} deret berubah, contoh:\n" + "\n".join(changed[:10])


def test_semua_contoh_punya_acuan():
    assert set(json.loads(FILE.read_text("utf-8"))) == set(EXAMPLES) == set(NAMES)


if __name__ == "__main__":
    if sys.argv[1:] != ["--rekam"]:
        sys.exit("Tambahkan --rekam untuk menulis ulang acuan.")
    FILE.write_text(json.dumps({n: snapshot(n) for n in NAMES}, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
