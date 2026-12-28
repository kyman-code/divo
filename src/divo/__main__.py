"""Perintah `divo`. Tanpa apa-apa: membuka aplikasinya. Dengan perintah: bekerja dari terminal."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

from .bahasa import J, T, say
from . import __version__
from .book import ACCOUNT, BASE, WRONG, Book
from .fuels import esdm_fuels
from .model import DataError
from .review import write_review
from .sheet import SheetError, changes, merge, read_csv, read_workbook, unexplained, write_csv, write_fixes, write_workbook
from .store import FileError, calculate, duplicate, load, load_history, load_runs, load_versions, recompute, save


LANG = "id"


def _print(x, **k) -> None:
    print(say(x, LANG, "," if LANG == "id" else "."), **k)


def _old(path) -> tuple:
    """(hasil, catatan perhitungan, versi) yang sudah ada di berkas proyek, supaya tidak hilang saat ditulis ulang."""
    try:
        return (load_runs(path), load_history(path), load_versions(path)) if path.exists() else ([], [], [])
    except FileError:
        raise FileError(T("'{0}' sudah ada tetapi bukan proyek Divo. Pindahkan dulu berkas itu.", path.name)) from None


def _free(path: Path) -> Path:
    """Nama yang belum terpakai, supaya isian pengguna di berkas lama tidak tertimpa."""
    n, out = 1, path
    while out.exists():
        n += 1
        out = path.with_name(f"{path.stem} {n}{path.suffix}")
    return out


def _keep_old(project: Path, new: Book) -> None:
    """Proyek lama disalin dulu bila berisi data yang tidak ada di Excel."""
    if project.exists() and any(c["jenis"] == "hapus" for c in changes(load(project), new)):
        spare = _free(project.with_name(say(T("{0} - sebelumnya.divo", project.stem), LANG)))
        shutil.copy2(project, spare)
        _print(T("Proyek lama berisi data yang tidak ada di Excel ini, jadi disimpan sebagai '{0}'.", spare.name))


def _save(b, path, *rest) -> None:
    if spare := save(b, path, *rest):
        _print(T("Berkas asli berformat lama disimpan sebagai '{0}'.", spare.name))


def hitung(a) -> int:
    src = Path(a.berkas)
    stem = re.sub(r" - (perbaiki|to fix)( \d+)?$", "", src.stem)
    project = src if src.suffix.lower() == ".divo" else src.with_name(f"{stem}.divo")
    out = src.with_name(say(T("{0} - hasil.xlsx", stem), LANG))
    if src.suffix.lower() == ".divo":
        got, b = None, load(src)
    else:
        got = read_workbook(src)
        b = got.book
        _print(T("{0} data terbaca, {1} baris ditolak.", got.rows, len(got.rejected)))
    problems = unexplained(got, b.check_all()) if got else b.check_all()
    wrong = [p for p in problems if p.level == WRONG]
    if wrong or (got and got.rejected):
        fix = _free(src.with_name(say(T("{0} - perbaiki.xlsx", stem), LANG)))
        write_fixes(src, fix, got, problems) if got else write_workbook(b, fix, problems, LANG)
        for x in [*(got.rejected if got else []), *wrong][:10]:
            _print(T("  - {0}", str(x)))
        _print(T("\nBelum bisa dihitung. Perbaiki lewat lembar Masalah di '{0}', simpan, lalu hitung file itu.", fix.name))
        return _show(a, fix, 1)
    old, history, versions = _old(project)
    _keep_old(project, b)
    runs = []
    for s in ([x.name for x in b.scenarios] or [BASE]):
        runs.append(calculate(b, s))
        r = runs[-1][0]
        first = min((v["tahun"] for v in r.violations), default=None)
        e = r.series("emisi_total", "scope1")
        _print(T("  {0} ({1}): Scope 1 {2} menjadi {3} {4}", s, T(r.mode), format(e[b.base_year], ",.0f"), format(e[b.end_year], ",.0f"), b.emission_unit)
              + (T("; melanggar batas sejak {0}", first) if first else ""))
    write_review(b, runs, out, problems, LANG)
    _save(b, project, old + [run for _, run in runs], history, versions)
    _print(T("\nHasil : {0}\nProyek: {1}", out.name, project.name))
    return _show(a, out, 0)


def _show(a, path, code):
    if len(str(path.resolve())) > 218:
        _print(T("Excel tidak bisa membuka berkas ini karena alamat foldernya terlalu panjang. Pindahkan ke folder yang lebih pendek."))
        return code
    if a.buka and hasattr(os, "startfile"):
        os.startfile(path)
    return code


def baru(a) -> int:
    path = Path(a.berkas)
    if path.exists():
        raise FileError(T("'{0}' sudah ada.", path.name))
    if a.contoh or a.contoh_baja or a.contoh_pasokan:
        from .examples import example
        b = example("baja" if a.contoh_baja else "pasokan" if a.contoh_pasokan else "semen", LANG)
    else:
        b = Book()
        b.fuels = esdm_fuels()                           # proyek baru: faktor nasional Indonesia
        if LANG == "en":
            from .examples import english_fuels
            english_fuels(b)
        b.add_scenario(say(T("Acuan"), LANG))
    write_workbook(b, path, lang=LANG)
    _print(T("Dibuat: {0}", path.name))
    return 0


def impor(a) -> int:
    path = Path(a.proyek)
    old = load(path)
    src = Path(a.sumber)
    got = read_csv(src, old) if src.suffix.lower() == ".csv" else read_workbook(src)
    new = got.book if src.suffix.lower() == ".csv" else merge(old, got.book)
    rows = changes(old, new)
    for r in got.rejected:
        _print(T("  DITOLAK  {0}", str(r)))
    for c in rows:
        kind = {"tambah": T("TAMBAH"), "ubah": T("UBAH"), "hapus": T("HAPUS")}[c["jenis"]]
        _print(T("  {0} {1} {2}: {3}  ->  {4}", f"{say(kind, LANG):8}", c["letak"], c["data"], c["lama"] or "-", c["baru"] or "-"))
    _print(T("\n{0} perubahan, {1} baris ditolak.", len(rows), len(got.rejected)))
    if a.terapkan and rows:
        _save(new, path, *_old(path))
        _print(T("Diterapkan ke '{0}'.", path.name))
    elif rows:
        _print(T("Belum diterapkan. Tambahkan --terapkan bila sudah sesuai."))
    return 0


def ekspor(a) -> int:
    b, path = load(a.proyek), Path(a.tujuan)
    if path.exists() and not a.timpa:
        raise FileError(T("'{0}' sudah ada. Tambahkan --timpa untuk menggantinya.", path.name))
    if path.suffix.lower() == ".csv":
        write_csv(b, path, ";" if a.titik_koma else ",", LANG)
    else:
        write_workbook(b, path, lang=LANG)
    _print(T("Ditulis: {0}", path.name))
    return 0


def salin(a) -> int:
    b, (runs, history, versions) = load(a.proyek), _old(Path(a.proyek))
    if b.scenario(a.skenario) is None or b.mode(a.skenario) == ACCOUNT:
        raise DataError([T("'{0}' harus berupa skenario optimasi.", a.skenario)])
    b.copy_result(b.run(a.skenario), a.nama)
    runs.append(calculate(b, a.nama)[1])
    _save(b, a.proyek, runs, history, versions)
    _print(T("Skenario accounting '{0}' dibuat dari hasil '{1}'.", a.nama, a.skenario))
    return 0


def ulang(a) -> int:
    code = 0
    for run in load_runs(a.proyek):
        got = recompute(run)
        note = J("", [T("; {0} dulu {1}, sekarang {2}", k, x, y) for k, (x, y) in got["versi_berbeda"].items()])
        _print(T("  {0} {1}: {2}, {3} angka, selisih terbesar {4}{5}", run.time[:16], run.scenario, T('sama') if got['sama'] else T('BERBEDA'), got['angka'], format(got['selisih'], ".1e"), note))
        code |= not got["sama"]
    return code


def gandakan(a) -> int:
    _print(T("Dibuat: {0}", duplicate(a.proyek, a.tujuan).name))
    return 0


def laporan(a) -> int:
    import threading
    from .app import server
    app = server.App()
    threading.Thread(target=app.serve_forever, daemon=True).start()
    try:
        app.session.open(a.proyek)
        out = app.api.report(str(Path(a.pdf or Path(a.proyek).with_suffix(".pdf")).resolve()), a.timpa)
    except FileExistsError as e:
        raise FileError(T("'{0}' sudah ada. Tambahkan --timpa untuk menggantinya.", Path(str(e.args[0])).name)) from None
    except ValueError as e:
        raise FileError(str(e)) from None
    finally:
        app.session.stopped.set()
        app.shutdown()
        app.server_close()
    _print(T("Ditulis: {0} dan {1}", Path(out['pdf']).name, Path(out['word']).name))
    return 0


def buka(a) -> int:
    from .app import server
    try:
        return server.launch(a.proyek, not a.tanpa_jendela, a.port)
    except Exception as e:
        server._log_error()
        if sys.stderr is None and os.name == "nt":        # dibuka tanpa jendela terminal, jadi pesannya harus muncul di layar
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, say(T("Divo tidak bisa dibuka: {0}\n\nRinciannya ada di {1}", e, server.home() / "kesalahan.txt"), LANG), "Divo", 0x10)
            return 1
        raise


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv or (len(argv) == 1 and argv[0].lower().endswith(".divo")):
        argv = ["buka", *argv]        # klik ganda, atau berkas proyek yang diseret
    global LANG
    from .app.session import Settings
    LANG = next((x for x in (argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--bahasa") if x in ("id", "en")), None) or Settings().lang
    h = lambda text, *x: say(T(text, *x), LANG)
    p = argparse.ArgumentParser(prog="divo", description=h("Divo v{0}: data, skenario, perhitungan, dan analisis.", __version__))
    p.add_argument("--bahasa", choices=("id", "en"), help=h("bahasa pesan dan berkas yang ditulis"))
    sub = p.add_subparsers(required=True, metavar=h("perintah"))

    def add(name, do, text, *args):
        q = sub.add_parser(name, help=text)
        q.set_defaults(do=do)
        for x in args:
            q.add_argument(x[0], help=x[1], **(dict(action="store_true") if x[0].startswith("--") else {}))

    add("baru", baru, h("membuat template Excel"), ("berkas", h("nama berkas .xlsx")), ("--contoh", h("berisi contoh semen")),
        ("--contoh-baja", h("berisi contoh baja")), ("--contoh-pasokan", h("berisi contoh pasokan dan permintaan")))
    add("hitung", hitung, h("memeriksa dan menghitung semua skenario"), ("berkas", h("template .xlsx atau proyek .divo")),
        ("--buka", h("langsung membuka hasilnya")))
    add("impor", impor, h("melihat dan menerapkan perubahan dari Excel atau CSV"), ("sumber", h(".xlsx atau .csv")), ("proyek", ".divo"),
        ("--terapkan", h("menulis perubahan ke proyek")))
    add("ekspor", ekspor, h("menulis proyek ke Excel atau CSV"), ("proyek", ".divo"), ("tujuan", h(".xlsx atau .csv")),
        ("--titik-koma", h("CSV untuk Excel berbahasa Indonesia")), ("--timpa", h("mengganti berkas tujuan yang sudah ada")))
    add("salin", salin, h("menyalin hasil optimasi menjadi skenario accounting"), ("proyek", ".divo"), ("skenario", h("skenario optimasi")),
        ("nama", h("nama skenario baru")))
    add("ulang", ulang, h("menghitung ulang semua hasil yang tersimpan"), ("proyek", ".divo"))
    add("gandakan", gandakan, h("menggandakan proyek"), ("proyek", ".divo"), ("tujuan", ".divo"))
    q = sub.add_parser("laporan", help=h("membuat laporan PDF dan Word dari hasil yang tersimpan"))
    q.set_defaults(do=laporan)
    q.add_argument("proyek", help=".divo")
    q.add_argument("pdf", nargs="?", help=h("nama berkas .pdf; bawaannya sama dengan nama proyek"))
    q.add_argument("--timpa", action="store_true", help=h("mengganti laporan yang sudah ada"))
    q = sub.add_parser("buka", help=h("membuka aplikasi"))
    q.set_defaults(do=buka)
    q.add_argument("proyek", nargs="?", help=".divo")
    q.add_argument("--tanpa-jendela", action="store_true", help=h("hanya mencetak alamatnya"))
    q.add_argument("--port", type=int, default=0)
    a = p.parse_args(argv)
    try:
        return int(a.do(a))
    except (FileError, SheetError, DataError) as e:
        _print(T("Gagal: {0}", str(e)), file=sys.stderr)
        return 2
    except OSError as e:
        _print(T("Gagal: {0}{1}. Bila berkasnya sedang terbuka di aplikasi lain, tutup dulu.", e.strerror or e, f": {e.filename}" if e.filename else ""), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
