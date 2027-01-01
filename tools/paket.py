"""Membuat rilis: pemasang Windows, versi tanpa pemasangan, kode sumber, demo web, dan sidik SHA-256 (P-03, P-04).

    python tools/paket.py [folder-tujuan]

Jalankan dengan Python 3.13 64-bit dari python.org yang sudah berisi highspy, numpy, dan openpyxl. Python itu disalin
ke dalam paket, jadi komputer pengguna tidak perlu memasang apa pun. Pembuatan paket tidak mengunduh apa-apa.
Pembuka dan pemasangnya program kecil C# di tools/windows, dikompilasi dengan .NET Framework bawaan Windows.
"""
from __future__ import annotations

import compileall
import hashlib
import importlib.metadata as meta
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path
from py_compile import PycInvalidationMode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
CSC = Path(os.environ.get("WINDIR", "C:/Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
PACKAGES = ("highspy", "numpy", "openpyxl", "et_xmlfile")
# Bagian Python yang tidak pernah dipakai Divo. Tanpa _ssl, paket ini juga tidak bisa membuat sambungan https ke luar.
NO_LIB = {"site-packages", "test", "idlelib", "ensurepip", "turtledemo", "venv", "pydoc_data", "lib2to3", "__pycache__", "_pyrepl", "curses", "dbm", "wsgiref", "xmlrpc"}
NO_DLL = re.compile(r"(_test|_ssl|_wmi|_overlapped|_asyncio|_hashlib|libcrypto|libssl|pyc?d?\.ico|python_lib|.*\.pdb)", re.I)
SKIP = {"tests", "test", "__pycache__", "include", "f2py", "distutils"}


def pinned(version) -> dict:
    """{pustaka: versi} dari requirements-rilis.txt untuk satu versi Python."""
    out = {}
    for line in (ROOT / "requirements-rilis.txt").read_text("utf-8").splitlines():
        spec, _, marker = line.partition(";")
        if "==" not in spec or spec.startswith("#"):
            continue
        if marker:
            op, limit = re.fullmatch(r'\s*python_version\s*(>=|<)\s*"([\d.]+)"\s*', marker).groups()
            if (tuple(version) >= tuple(map(int, limit.split(".")))) != (op == ">="):
                continue
        name, _, number = spec.partition("==")
        out[name.strip()] = number.strip()
    return out


def check_versions(installed=meta.version) -> None:
    """Berhenti bila pustaka yang akan dikemas bukan versi yang sudah diuji."""
    wrong = [f"{name}: terpasang {installed(name)}, dikunci {want}" for name, want in pinned(sys.version_info[:2]).items() if installed(name) != want]
    if wrong:
        sys.exit("Versi pustaka tidak sesuai requirements-rilis.txt:\n" + "\n".join(wrong))


def icon(path: Path) -> None:
    """Ikon Windows yang dibuat dari web/divo.png."""
    from divo.app import merek
    pics = [(s, merek.icon(s)) for s in (16, 24, 32, 48, 64, 256)]
    at, head = 6 + 16 * len(pics), struct.pack("<HHH", 0, 1, len(pics))
    for s, p in pics:
        head += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(p), at)
        at += len(p)
    path.write_bytes(head + b"".join(p for _, p in pics))


def python(to: Path) -> None:
    """Salinan Python yang bisa dipindah ke folder mana pun dan hanya melihat isinya sendiri."""
    base = Path(sys.base_prefix)
    tag = f"python{sys.version_info[0]}{sys.version_info[1]}"
    to.mkdir(parents=True)
    for n in ("python.exe", "pythonw.exe", f"{tag}.dll", "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        shutil.copy2(base / n, to / n)
    shutil.copytree(base / "DLLs", to / "DLLs", ignore=lambda d, names: [n for n in names if NO_DLL.match(n)])
    shutil.copytree(base / "Lib", to / "Lib", ignore=lambda d, names: [n for n in names if n in NO_LIB])
    shutil.copytree(base / "tcl", to / "tcl", ignore=lambda d, names: [n for n in names if n.endswith((".lib", ".sh")) or n in ("nmake", "demos", "tzdata", "dde1.4", "reg1.3")])
    site = to / "Lib" / "site-packages"
    site.mkdir()
    for p in PACKAGES:
        tops = {Path(str(f)).parts[0] for f in meta.files(p)}
        for d in sorted(tops - {"..", "__pycache__"}):
            src = Path(meta.distribution(p).locate_file(d))
            if src.is_dir():
                shutil.copytree(src, site / d, dirs_exist_ok=True, ignore=lambda x, names: [n for n in names if n in SKIP or n.endswith((".lib", ".pyi", ".h"))])
    # Berkas ini membuat Python mengabaikan PYTHONPATH, registri, dan paket lain di komputer itu
    (to / f"{tag}._pth").write_text("\n".join(["Lib", "DLLs", "Lib/site-packages", "../kode"]) + "\n", "ascii")


def licences(to: Path) -> None:
    to.mkdir()
    shutil.copy2(ROOT / "LICENSE", to / "Divo - Apache-2.0.txt")
    shutil.copy2(ROOT / "NOTICE", to / "Divo - NOTICE.txt")
    shutil.copy2(Path(sys.base_prefix) / "LICENSE.txt", to / f"Python {sys.version.split()[0]}.txt")
    rows = ["Divo membawa perangkat lunak berikut. Teks lisensinya ada di folder ini.", "", f"Python {sys.version.split()[0]}: PSF License (memuat Tcl/Tk, SQLite, dan pustaka lain)"]
    for p in PACKAGES:
        d = meta.distribution(p)
        found = [f for f in d.files if re.search(r"(LICEN|COPYING|NOTICE|AUTHORS)", f.name, re.I) and ".dist-info" in str(f)]
        if not found:
            raise SystemExit(f"Lisensi {p} tidak ditemukan")
        for i, f in enumerate(found):
            shutil.copy2(d.locate_file(f), to / f"{p} {d.version}{f' ({i + 1})' if i else ''}.txt")
        rows.append(f"{p} {d.version}: {d.metadata.get('License-Expression') or (d.metadata.get('License') or 'lihat berkasnya').splitlines()[0]}")
    (to / "Daftar.txt").write_text("\n".join(rows) + "\n", "utf-8")


def app_name(version) -> str:
    """Versi uji dipasang berdampingan dengan rilis, dengan nama sendiri (P-8)."""
    return "Divo Uji" if "dev" in version else "Divo"


def compile_cs(out: Path, sources, version, ico: Path, work: Path, *extra) -> None:
    info = work / f"{out.stem.replace(' ', '')}-info.cs"
    name, plain = app_name(version), re.match(r"\d+\.\d+\.\d+", version)[0]
    info.write_text(f'using System.Reflection;\n[assembly: AssemblyTitle("{name}")]\n[assembly: AssemblyProduct("{name}")]\n[assembly: AssemblyVersion("{plain}.0")]\n'
                    f'[assembly: AssemblyInformationalVersion("{version}")]\n'
                    f'static class Identitas {{ public const string Nama = "{name}", Lepas = "Lepas {name}.exe"; public static readonly bool Uji = {str(name != "Divo").lower()}; }}\n', "utf-8")
    refs = [f"/r:{r}.dll" for r in ("System", "System.Core", "System.Drawing", "System.Windows.Forms", "System.IO.Compression", "System.IO.Compression.FileSystem", "Microsoft.CSharp")]
    got = subprocess.run([str(CSC), "/nologo", "/utf8output", "/codepage:65001", "/optimize+", "/target:winexe", "/platform:x64", f"/out:{out}", f"/win32icon:{ico}",
                          f"/win32manifest:{ROOT / 'tools/windows/divo.manifest'}", *refs, *extra, str(info), *(str(ROOT / "tools/windows" / s) for s in sources)],
                         capture_output=True, text=True, encoding="utf-8")
    if got.returncode:
        raise SystemExit(got.stdout + got.stderr)


def pack(folder: Path, out: Path, prefix="") -> None:
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                z.write(p, prefix + p.relative_to(folder).as_posix())


def source(out: Path, name: str) -> None:
    no = {"__pycache__", ".pytest_cache", ".git"}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(ROOT.rglob("*")):
            rel = p.relative_to(ROOT)
            if p.is_file() and rel.parts[0] != "rilis" and not no & set(rel.parts) and ".egg-info" not in str(rel):
                z.write(p, f"{name}/{rel.as_posix()}")


def main(out: Path) -> None:
    import demo
    check_versions()
    if not CSC.exists() or sys.version_info[:2] < (3, 11):
        raise SystemExit("Butuh Windows 64-bit dengan .NET Framework 4 dan Python 3.11 ke atas.")
    version = re.search(r'__version__ = "(.+?)"', (ROOT / "src/divo/__init__.py").read_text("utf-8"))[1]
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="divo-") as t:      # jalur pendek: Windows membatasi 260 huruf
        make(out, Path(t), version, demo)


def make(out: Path, work: Path, version: str, demo) -> None:
    app = work / "Divo"
    app.mkdir()
    ico = work / "divo.ico"
    icon(ico)
    python(app / "python")
    shutil.copytree(ROOT / "src/divo", app / "kode/divo", ignore=shutil.ignore_patterns("__pycache__"))
    licences(app / "lisensi")
    compile_cs(app / f"{app_name(version)}.exe", ["Buka.cs", "Umum.cs"], version, ico, work)
    compile_cs(app / f"Lepas {app_name(version)}.exe", ["Lepas.cs", "Umum.cs"], version, ico, work)
    (app / "divo-cli.cmd").write_text('@"%~dp0python\\python.exe" -X utf8 -m divo %*\r\n', "ascii", newline="")
    # Dikompilasi lebih dulu supaya pembukaan pertama cepat; "unchecked" karena waktu berkas berubah saat dipasang
    if not compileall.compile_dir(app, quiet=1, workers=0, stripdir=str(app), invalidation_mode=PycInvalidationMode.UNCHECKED_HASH):
        raise SystemExit("Kompilasi Python gagal.")
    longest = max(len(str(p.relative_to(app))) for p in app.rglob("*"))
    if longest > 130:
        raise SystemExit(f"Ada jalur sepanjang {longest} huruf di dalam paket; pemasangan bisa gagal di folder yang dalam.")
    pack(app, work / "isi.zip")
    stem = app_name(version).replace(" ", "-")
    names = [f"{stem}-{version}-pasang.exe", f"{stem}-{version}-tanpa-pasang.zip", f"divo-{version}-sumber.zip", f"{stem}-{version}-demo-web.zip"]
    compile_cs(out / names[0], ["Pasang.cs", "Umum.cs"], version, ico, work, f"/resource:{work / 'isi.zip'},isi.zip")
    pack(app, out / names[1], f"{app_name(version)}/")
    source(out / names[2], f"divo-{version}")
    demo.build(out / "demo")
    pack(out / "demo", out / names[3])
    sums = [f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}" for n in names]
    (out / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", "ascii", newline="\n")
    for n in names:
        print(f"{(out / n).stat().st_size / 1e6:7.1f} MB  {n}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "rilis").resolve())
