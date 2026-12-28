"""Menulis src/divo/app/web/contoh.json: hasil semua proyek contoh, untuk penjelajah contoh di halaman awal.

Angkanya keluar dari mesin hitung Divo sendiri. Jalankan lagi bila contoh atau mesin hitungnya berubah; uji otomatis memeriksa bahwa isinya masih sama.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from divo.examples import EXAMPLES, _english  # noqa: E402
from divo.model import PURCHASE  # noqa: E402
from divo.store import calculate  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "src/divo/app/web/contoh.json"


def short(x: float) -> float:
    return float(f"{x:.4g}")


def build() -> dict:
    out = {}
    for key, (name, about, make) in EXAMPLES.items():
        b, runs = make(), {}
        own, certificates = {x.flow for x in b.suppliers}, {x.name for x in b.suppliers if x.kind == "rec"}
        bought = lambda ts: ["Jaringan listrik", *(x.name for x in b.suppliers if x.kind == "kontrak")] if own & {t.output for t in ts} else []
        for s in b.scenarios:
            r = calculate(b, s.name)[0]
            years = list(range(b.base_year, b.end_year + 1))
            made, co2 = ({t.name: dict.fromkeys(years, 0.0) for t in b.techs} for _ in range(2))
            for x in r.tables["aktivitas"]:                  # satu baris per angkatan alat
                made[x["teknologi"]][x["tahun"]] += x["aktivitas"]
            for x in r.tables["emisi"]:
                co2[x["teknologi"]][x["tahun"]] += x["bersih"]
            for x in r.tables["pembelian"] if b.suppliers else ():       # yang dibeli berdiri di samping pembangkit sendiri
                name = "Jaringan listrik" if x["pemasok"] == PURCHASE else x["pemasok"]
                if x["aliran"] in own and x["pemasok"] not in certificates:
                    made.setdefault(name, dict.fromkeys(years, 0.0))[x["tahun"]] += x["jumlah"]
                    co2.setdefault(name, dict.fromkeys(years, 0.0))[x["tahun"]] += x["scope2_pasar"]
            emission = [short(x["scope1"] + x["scope2_pasar" if own else "scope2"]) for x in r.tables["emisi_total"]]
            runs[s.name] = dict(emisi=emission, teknologi={t: [short(v[y]) for y in years] for t, v in made.items()}, co2={t: [short(v[y]) for y in years] for t, v in co2.items() if any(v.values())})
        out[key] = dict(nama="".join(name), proyek=b.name, tahun=[b.base_year, b.end_year], satuan=b.emission_unit, **(dict(pasar=True) if own else {}),
                        proses={p: bought(ts) + [t.name for t in ts] for p in dict.fromkeys(t.process for t in b.techs) for ts in [[t for t in b.techs if t.process == p]]}, skenario=runs)
    seen = {n for x in out.values() for n in (*x["proses"], *x["skenario"], *(t for ts in x["proses"].values() for t in ts))}
    return out | dict(inggris={n: _english(n) for n in sorted(seen)})


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"{OUT.name}: {OUT.stat().st_size:,} bita")
