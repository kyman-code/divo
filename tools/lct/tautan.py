"""Memeriksa apakah semua sumber paket LCT masih bisa dibuka (T3-8): `python tools/lct/tautan.py`.

Hasilnya ditulis ke tautan.json dan ikut masuk ke paket saat bangun.py dijalankan. Aplikasi yang terpasang tidak pernah menghubungi
internet, jadi pemeriksaan ini dijalankan setiap kali paket akan diterbitkan.
"""
import json
import ssl
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).parent))
import data as D

CATATAN = Path(__file__).parent / "tautan.json"


def buka(url) -> str:
    """"" bila terbuka, selain itu sebabnya."""
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (link check)", "Accept": "*/*"}), timeout=25, context=ssl.create_default_context()) as r:
            r.read(2000)
            return ""
    except HTTPError as e:
        return f"HTTP {e.code}"
    except (URLError, OSError) as e:
        return str(getattr(e, "reason", e))[:120]


def main() -> int:
    urls = list(dict.fromkeys(u for s in (*D.SUMBER.values(), *D.INDEKS.values(), *D.KURS.values()) for u in (s["tautan"], s.get("tautan2")) if u))
    lama = json.loads(CATATAN.read_text("utf-8")) if CATATAN.exists() else {}
    with ThreadPoolExecutor(8) as ex:
        hasil = dict(zip(urls, ex.map(buka, urls)))
    out = {u: str(date.today()) if not salah else lama.get(u) for u, salah in hasil.items()}
    CATATAN.write_text(json.dumps({u: d for u, d in out.items() if d}, indent=1, sort_keys=True), "utf-8", newline="\n")
    for u, salah in hasil.items():
        print("terbuka " if not salah else f"PERIKSA ({salah}) ", u)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
