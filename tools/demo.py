"""Menyusun demo web: folder berisi berkas biasa yang bisa ditaruh di hosting statis mana pun (P-01, P-02).

    python tools/demo.py folder-tujuan
    python tools/demo.py --buka           (membuat, lalu membukanya di komputer ini)

Tidak ada bagian yang berjalan di server. Python dan solver diambil browser pengunjung dari jsDelivr, yaitu
hosting resmi Pyodide; selain itu tidak ada permintaan ke luar.
"""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/"
SKIP = {"review.py", "__main__.py"}                      # hanya dipakai dari terminal
ABOUT = ("Divo, Industrial Decarbonization Modeling Platform. Pengunjung mengubah data contoh pabrik semen atau baja, menghitung skenario "
         "dengan optimasi biaya atau accounting, lalu melihat emisi, biaya, neraca, Sankey, dan kurva biaya abatement. Tampilannya seperti aplikasi desktop.")


def build(out: Path) -> Path:
    src, web = ROOT / "src" / "divo", ROOT / "src" / "divo" / "app" / "web"
    version = re.search(r'__version__ = "(.+?)"', (src / "__init__.py").read_text("utf-8"))[1]
    out.mkdir(parents=True, exist_ok=True)
    code = {f"divo/{p.relative_to(src).as_posix()}": p.read_text("utf-8") for p in sorted(src.rglob("*.py")) if p.name not in SKIP}
    code |= {f"divo/app/web/{n}": (web / n).read_text("utf-8") for n in ("bahasa-en.json", "contoh-en.json", "tema.css")}      # kamus dan warna yang dibaca Python; layar membaca berkas yang sama
    code |= {f"divo/data/{p.name}": p.read_text("utf-8") for p in sorted((src / "data").glob("*.json"))}
    (out / "kode.json").write_text(json.dumps(code, ensure_ascii=False), "utf-8", newline="\n")
    for p in web.iterdir():
        if not p.name.startswith("laporan") and p.name != "index.html":
            shutil.copyfile(p, out / p.name)
    page = (web / "index.html").read_text("utf-8").replace("{{versi}}", version).replace("{{nama}}", "Divo").replace("{{kunci}}", "").replace("{{bahasa}}", "id")
    page = page.replace("<title>Divo</title>", f'<title>Demo Divo</title>\n<meta name="claude:search" content="{ABOUT}">\n<meta name="description" content="{ABOUT}">')
    page = page.replace("<body ", f'<body data-demo="1" data-pyodide="{PYODIDE}" ')
    page = page.replace('<input type="file" id="file" accept=".xlsx,.csv" hidden>', '<input id="file" hidden disabled>')      # P-02: tidak ada unggah berkas
    assert "data-demo" in page and 'type="file"' not in page
    (out / "index.html").write_text(page, "utf-8", newline="\n")
    return out


def show(out: Path, port=0) -> None:
    """Browser tidak menjalankan modul dari file://, jadi foldernya dilayani sebentar di 127.0.0.1."""
    import webbrowser
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Files(SimpleHTTPRequestHandler):
        # Ditulis di sini karena di sebagian Windows registri menyebut .js sebagai teks biasa, lalu browser menolaknya
        extensions_map = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json",
                          ".svg": "image/svg+xml", ".png": "image/png", ".md": "text/markdown; charset=utf-8", "": "application/octet-stream"}

        def log_message(self, *a):
            pass

    with ThreadingHTTPServer(("127.0.0.1", port), partial(Files, directory=str(out))) as s:
        url = f"http://localhost:{s.server_port}/"
        print(f"Demo terbuka di {url}\nTutup jendela ini bila sudah selesai.", flush=True)
        webbrowser.open(url)
        try:
            s.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    if "--buka" in sys.argv:
        show(build(ROOT / "rilis" / "demo"))
        raise SystemExit
    print(build(Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "rilis" / "demo")))