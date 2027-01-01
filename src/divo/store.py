"""File proyek .divo (D-01) dan catatan perhitungan (H-08).

Satu proyek = satu berkas SQLite: tabel data yang bisa dibaca alat lain, ditambah setiap perhitungan
beserta salinan data, versi Divo, dan versi solver yang dipakai.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import sqlite3
import tempfile
import zlib
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, fields, replace
from datetime import datetime
from pathlib import Path

from . import pfd
from .bahasa import T, english, revive
from .schema import BUDGET
from .book import ACCOUNT, BASE, OPTIMIZE, Book, Currency, FlowInfo, LimitInfo, Scenario, SupplierInfo, TechInfo, UserVar, unlayer
from .fuels import GRK, Fuel
from .model import DataError
from .run import TABLES
from .schema import STATS, Addr
from .series import Value

FORMAT = 6                              # format proyek tanpa fitur v1.3, supaya Divo 1.2.1 tetap bisa membukanya
FORMAT_PERIOD = 7                       # 7: fitur v1.3 (seluruh periode, anggaran karbon, catatan tahun); dipakai hanya bila isinya ada
FORMAT_PLANTS = 8                       # 8: banyak pabrik (v2.0); juga hanya bila dipakai
# 2: susunan pohon dan riwayat (v0.3); 3: dasbor dan variabel sendiri (v0.4); 4: riwayat versi (v0.5); 5: satuan berbahasa Inggris (v1.1); 6: GRK selain CO2 (v1.2)
APP_ID = 0x4449564F                     # "DIVO", penanda jenis berkas di kepala SQLite
LISTS = {"currencies": Currency, "fuels": Fuel, "flows": FlowInfo, "techs": TechInfo, "limits": LimitInfo,
         "suppliers": SupplierInfo, "scenarios": Scenario, "variables": UserVar}
LOOKS = ("name", "region", "boundary", "note", "folders", "placed", "board", "lct", "links", "layouts", "pfd", "alat", "keuangan", "year_notes")        # tidak memengaruhi hasil
EXTRAS = ("links", "layouts", "pfd", "alat", "keuangan", "year_notes", "plants")    # baru ditulis bila dipakai, jadi berkas proyek lama tidak berubah
SCALARS = [f.name for f in fields(Book) if f.name not in (*LISTS, "cells")]


class FileError(Exception):
    pass


# ---- Bentuk polos, untuk sidik jari dan salinan data ------------------------

def to_dict(b: Book) -> dict:
    return dict(info={k: getattr(b, k) for k in SCALARS if k not in EXTRAS or getattr(b, k)}, **{k: [_record(x) for x in getattr(b, k)] for k in LISTS},
                cells=[[s, *a, _value(v)] for s, cells in b.cells.items() for a, v in cells.items()])


# Isian baru yang tidak ditulis selama nilainya bawaan, supaya berkas tanpa fitur baru sama seperti sebelumnya
ADDED = dict(first=0, last=0, horizon="tahunan", joint=False)


def _record(x) -> dict:
    return {k: v for k, v in asdict(x).items() if k not in ADDED or v != ADDED[k]}


def format_needed(b: Book) -> int:
    """Format terendah yang bisa menyimpan isi proyek ini."""
    if b.plants or any(x.joint for x in b.limits):
        return FORMAT_PLANTS
    new = any(x.type == BUDGET for x in b.limits) or any(getattr(s, "horizon", "tahunan") != "tahunan" for s in b.scenarios) or bool(b.year_notes)
    return FORMAT_PERIOD if new else FORMAT


def _value(v: Value) -> dict:
    d = {k: x for k, x in asdict(v).items() if x not in (None, "", {})}
    if v.points:
        d["points"] = {str(y): x for y, x in v.points.items()}
    return d


def from_dict(d: dict) -> Book:
    b = Book(**d["info"], **{k: [c(**x) for x in d.get(k, [])] for k, c in LISTS.items()})
    b.cells = {BASE: {}, **{s.name: {} for s in b.scenarios}}
    for s, *a, v in d["cells"]:
        v = dict(v)
        v["points"] = {int(y): x for y, x in v.get("points", {}).items()}
        b.cells.setdefault(s, {})[Addr(*a)] = Value(**v)
    if b.pfd or b.layouts:
        pfd.bersih(b)
    return b


def clone(b: Book) -> Book:
    return from_dict(json.loads(json.dumps(to_dict(b))))


def whole(b: Book) -> bytes:
    """Seluruh isi proyek dalam bentuk mampat; dipakai riwayat versi."""
    return zlib.compress(json.dumps(to_dict(b), ensure_ascii=False).encode(), 6)


def unwhole(data: bytes) -> Book:
    return from_dict(json.loads(zlib.decompress(data)))


def same(a: Book, b: Book) -> bool:
    return to_dict(a) == to_dict(b)


def _gas_counts(b: Book, f: Fuel) -> bool:
    """CH4 dan N2O bawaan tidak memengaruhi hasil proyek yang hanya menghitung CO2, jadi tidak ikut sidik jarinya."""
    return (f.ef_ch4, f.ef_n2o) != (None, None) and (b.co2e() or f.ghg_source not in (GRK, english(GRK)))


def fingerprint(b: Book, scenario: str) -> str:
    """Sidik jari data yang memengaruhi satu skenario. Sumber dan keterangan tidak ikut."""
    d, chain = to_dict(b), b.order(scenario)
    mine = lambda s: unlayer(s)[0] in chain                       # isian skenario, termasuk lapisan pabriknya
    data = dict(
        info={k: v for k, v in d["info"].items() if k not in LOOKS},
        currencies=[[c.code, c.rate] for c in b.currencies],
        fuels=[[f.name, f.heat, f.ef_fossil, f.ef_bio] + ([f.ef_ch4, f.ef_n2o] if _gas_counts(b, f) else [])
               for f in b.fuels if any(x.fuel == f.name for x in b.flows)],
        flows=sorted([f.name, f.kind, f.unit, f.fuel] for f in b.flows),        # urutan di pohon bukan data
        techs=sorted([t.name, t.process, t.output, t.capacity_unit] for t in b.techs),
        limits=sorted([x.name, x.type, x.techs, x.flow, x.mix, x.processes, x.scope2] + ([x.first, x.last] if x.first or x.last else []) for x in b.limits),
        chain=[[s, (b.scenario(s).detail if s != BASE else None)] for s in chain],
        mode=b.scenario(scenario).mode if scenario != BASE else "",
        cells=sorted(([s, *a, {k: x for k, x in v.items() if k not in ("source", "note")}] for s, *a, v in d["cells"] if mine(s) and a[2] not in STATS), key=lambda c: c[:6]))
    # Modul Pasokan ikut hanya bila dipakai, supaya hasil dari versi sebelumnya tetap dianggap terbaru
    if b.suppliers:
        data["suppliers"] = sorted([x.name, x.flow, x.kind] for x in b.suppliers)
    if any(x.gas != "co2" for x in b.limits):
        data["gas"] = sorted([x.name, x.gas] for x in b.limits if x.gas != "co2")
    if any(x.basis != "lokasi" for x in b.limits):
        data["basis"] = sorted([x.name, x.basis] for x in b.limits if x.basis != "lokasi")
    if any(x.joint for x in b.limits):
        data["joint"] = sorted(x.name for x in b.limits if x.joint)
    texts = [v["text"] for s, *a, v in d["cells"] if mine(s) and v.get("way") == "rumus"]
    if any("." in t and ".xls" in t.lower() for t in texts):
        data["links"] = {k: v["isi"] for k, v in sorted(b.links.items())}
    if any("statistik" in t for t in texts):             # biasanya hanya catatan, tetapi rumus boleh merujuknya
        data["stats"] = sorted(([s, *a, v] for s, *a, v in d["cells"] if mine(s) and a[2] in STATS), key=lambda c: c[:6])
    if away := _elsewhere(b, chain, texts):              # ScenarioValue membaca skenario di luar induknya sendiri
        data["elsewhere"] = sorted(([s, *a, {k: x for k, x in v.items() if k not in ("source", "note")}] for s, *a, v in d["cells"] if unlayer(s)[0] in away), key=lambda c: c[:6])
        data["elsechain"] = [[s, b.order(s)] for s in sorted(away)]
    if b.mode(scenario) != ACCOUNT and b.horizon(scenario) != "tahunan":     # cara optimasi mengubah hasil
        data["periode"] = b.horizon(scenario)
    if b.mode(scenario) not in (OPTIMIZE, ACCOUNT):
        data["pasokan"] = sorted(t.name for t in b.techs if t.supply)
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _elsewhere(b, chain, texts) -> set:
    """Skenario lain yang ikut dibaca rumus lewat ScenarioValue, beserta induk-induknya."""
    from .references import scenarios_used
    out, todo = set(), [n for t in texts for n in scenarios_used(t)]
    while todo:
        name = todo.pop().casefold()
        s = next((x.name for x in b.scenarios if x.name.casefold() == name), None)
        for x in b.order(s) if s else ():
            if x not in chain and x not in out:
                out.add(x)
                todo += [n for v in b.cells.get(x, {}).values() if v.way == "rumus" for n in scenarios_used(v.text)]
    return out


# ---- Perhitungan ------------------------------------------------------------

@dataclass
class Run:
    """Satu perhitungan yang tersimpan, lengkap dengan data yang dipakainya."""
    scenario: str
    mode: str
    time: str
    versions: dict
    data_hash: str
    snapshot: dict
    result: dict                        # tabel hasil, pelanggaran, pertentangan, dan catatan
    id: int | None = None
    plant: str = ""                     # diisi pada potongan satu pabrik (plant_run); tidak disimpan


def plant_run(run: "Run", plant: str) -> "Run":
    """Bagian satu pabrik dari perhitungan banyak pabrik, dibaca seperti perhitungan biasa."""
    return replace(run, result=run.result["plants"][plant], plant=plant)


def versions() -> dict:
    import highspy
    import numpy

    from . import __version__
    return dict(divo=__version__, highs=highspy.Highs().version(), python=platform.python_version(), numpy=numpy.__version__)


def _content(r) -> dict:
    return dict(tables=r.tables, violations=r.violations, conflicts=r.conflicts, notes=r.notes, active=r.active, prices=r.prices)


def calculate(b: Book, scenario: str, tick=None) -> tuple:
    """Menghitung satu skenario. Mengembalikan (Result, Run)."""
    r = b.run(scenario, tick)
    content = _content(r)
    if r.plants:
        content["plants"] = {name: _content(x) for name, x in r.plants.items()}
    return r, Run(scenario, r.mode, datetime.now().astimezone().isoformat(timespec="seconds"), versions(),
                  fingerprint(b, scenario), to_dict(b), json.loads(json.dumps(content)))


def recompute(run: Run) -> dict:
    """H-08: menghitung ulang dari data yang tersimpan, lalu membandingkan setiap angka."""
    again = from_dict(run.snapshot).run(run.scenario)
    worst, count, rows_differ = 0.0, 0, False
    pairs = [(run.result["tables"], again.tables)] + [(x["tables"], again.plants[n].tables) for n, x in run.result.get("plants", {}).items()]
    for t, before, after in ((t, x, y) for x, y in pairs for t in TABLES):
        if t not in before:
            continue                                     # tabel yang belum ada di versi lama
        old, new = before[t], after[t]
        rows_differ |= len(old) != len(new)
        top = {k: max((abs(r[k]) for r in old if isinstance(r[k], float)), default=0.0) or 1.0 for k in (old[0] if old else ())}
        for a, b in zip(old, new):
            row = 1e-3 * max((abs(x) for x in a.values() if isinstance(x, float)), default=0.0)     # kolom yang isinya hanya sisa pembulatan
            for k, x in a.items():
                if isinstance(x, float) and isinstance(b[k], (int, float)):
                    count += 1
                    worst = max(worst, abs(x - b[k]) / max(top[k], row))
                else:
                    rows_differ |= x != b[k]
    now = versions()
    return dict(sama=not rows_differ and worst <= 1e-9, selisih=worst, angka=count,
                versi_berbeda={k: (v, now.get(k)) for k, v in run.versions.items() if now.get(k) != v})


# ---- Berkas -----------------------------------------------------------------

_SQL = '''
CREATE TABLE info (kunci TEXT PRIMARY KEY, isi TEXT);
CREATE TABLE objek (jenis TEXT, urutan INTEGER, nama TEXT, isi TEXT);
CREATE TABLE data (urutan INTEGER PRIMARY KEY, skenario TEXT, objek TEXT, nama TEXT, variabel TEXT, rincian TEXT, rincian2 TEXT,
  cara TEXT, nilai REAL, tahun TEXT, teks TEXT, satuan TEXT, sumber TEXT, keterangan TEXT,
  UNIQUE (skenario, objek, nama, variabel, rincian, rincian2));
CREATE TABLE perhitungan (id INTEGER PRIMARY KEY, waktu TEXT, skenario TEXT, mode TEXT, versi TEXT, sidik_data TEXT,
  data BLOB, hasil BLOB);
CREATE TABLE riwayat (urutan INTEGER PRIMARY KEY, isi TEXT);
CREATE TABLE versi (id INTEGER PRIMARY KEY, waktu TEXT, nama TEXT, otomatis INTEGER, data BLOB);
'''


def _pack(x) -> bytes:
    return zlib.compress(json.dumps(x, ensure_ascii=False).encode(), 6)


def _unpack(x):
    return json.loads(zlib.decompress(x))


def _blobs(r: Run) -> tuple:
    """Data dan hasil yang sudah dimampatkan; disimpan di Run supaya simpan otomatis tidak mengulangnya."""
    if "_blobs" not in r.__dict__:
        r.__dict__["_blobs"] = _pack(r.snapshot), _pack(r.result)
    return r.__dict__["_blobs"]


def format_of(path) -> int | None:
    """Format berkas proyek; None bila bukan proyek Divo atau tidak bisa dibaca."""
    try:
        with open(path, "rb") as f:
            head = f.read(100)
    except OSError:
        return None
    whole_ = len(head) == 100 and head.startswith(b"SQLite format 3\0") and int.from_bytes(head[68:72], "big") == APP_ID
    return int.from_bytes(head[60:64], "big") if whole_ else None


def keep_original(path, new: int = FORMAT) -> Path | None:
    """P-4: salinan berkas berformat lama di folder yang sama, dibuat sebelum berkas itu ditulis dengan format baru.

    Versi Divo yang lama tidak bisa membuka format baru, jadi salinan ini satu-satunya jalan kembali.
    """
    path = Path(path)
    old = format_of(path)
    if old is None or old >= new:
        return None
    n, to = 1, path.with_name(T("{0} (asli, format {1}).divo", path.stem, old))
    while to.exists():
        if to.read_bytes() == path.read_bytes():
            return to                                    # sudah pernah disalin
        n += 1
        to = path.with_name(T("{0} (asli, format {1}) {2}.divo", path.stem, old, n))
    shutil.copy2(path, to)
    return to


def save(b: Book, path, runs=(), history=(), versions=()) -> Path | None:
    """Menulis proyek utuh. Berkas lama baru diganti setelah yang baru selesai ditulis.

    `history`: catatan perhitungan (F-07), yang terbaru di belakang. `versions`: riwayat versi proyek (F-02).
    Mengembalikan alamat salinan aslinya bila berkas yang diganti memakai format lama.
    """
    path = Path(path)
    number = format_needed(b)
    if versions and (old := format_of(path) or 0) > FORMAT:   # riwayat versinya mungkin masih memakai fitur baru
        number = max(number, old)
    fd, tmp = tempfile.mkstemp(prefix=".divo-", suffix=".tmp", dir=path.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(tmp)) as db:
            db.executescript(_SQL)
            db.execute(f"PRAGMA application_id = {APP_ID}")
            db.execute(f"PRAGMA user_version = {number}")
            d = to_dict(b)
            db.executemany("INSERT INTO info VALUES (?, ?)", [(k, json.dumps(v, ensure_ascii=False)) for k, v in d["info"].items()])
            db.executemany("INSERT INTO objek VALUES (?, ?, ?, ?)",
                           [(k, i, x.get("name", x.get("code")), json.dumps(x, ensure_ascii=False)) for k in LISTS for i, x in enumerate(d[k])])
            db.executemany(f"INSERT INTO data VALUES ({', '.join('?' * 14)})", [
                (i, s, *a, v.way, v.number, json.dumps({str(y): x for y, x in v.points.items()}) if v.points else None,
                 v.text, v.unit, v.source, v.note)
                for i, (s, a, v) in enumerate((s, a, v) for s, cells in b.cells.items() for a, v in cells.items())])
            db.executemany("INSERT INTO perhitungan VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
                (r.id, r.time, r.scenario, r.mode, json.dumps(r.versions), r.data_hash, *_blobs(r)) for r in runs])
            db.executemany("INSERT INTO riwayat VALUES (?, ?)", [(i, json.dumps(x, ensure_ascii=False)) for i, x in enumerate(history)])
            db.executemany("INSERT INTO versi VALUES (?, ?, ?, ?, ?)", [(v["id"], v["waktu"], v["nama"], int(v["otomatis"]), v["data"]) for v in versions])
            db.commit()
        spare = keep_original(path, number)
        os.replace(tmp, path)
        return spare
    except PermissionError:
        raise FileError(T("'{0}' sedang dipakai aplikasi lain atau tidak boleh ditulis.", path.name)) from None
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _uri(path: Path) -> str:
    """Alamat untuk SQLite. Folder jaringan (\\\\server\\bagian) butuh dua garis miring tambahan."""
    uri = path.resolve().as_uri()
    return uri if uri.startswith("file:///") else "file:////" + uri.removeprefix("file://")


@contextmanager
def _reading(path):
    """Berkas proyek yang siap dibaca. Isi yang rusak dijelaskan sebagai `FileError`."""
    with closing(_open(path)) as db:
        try:
            yield db
        except (sqlite3.DatabaseError, zlib.error, ValueError, KeyError, TypeError, IndexError) as e:
            raise FileError(T("Isi '{0}' rusak atau tidak lengkap ({1}).", Path(path).name, type(e).__name__)) from None


def _open(path):
    path = Path(path)
    if not path.is_file():
        raise FileError(T("Berkas '{0}' tidak ditemukan.", path))
    try:
        db = sqlite3.connect(f"{_uri(path)}?mode=ro", uri=True)
    except sqlite3.Error:
        raise FileError(T("'{0}' tidak bisa dibuka. Periksa izin berkas dan sambungan ke foldernya.", path.name)) from None
    try:
        if db.execute("PRAGMA application_id").fetchone()[0] != APP_ID:
            raise FileError(T("'{0}' bukan file proyek Divo.", path.name))
        if db.execute("PRAGMA user_version").fetchone()[0] > FORMAT_PLANTS:
            raise FileError(T("'{0}' dibuat oleh versi Divo yang lebih baru.", path.name))
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise FileError(T("'{0}' rusak.", path.name))
    except sqlite3.DatabaseError:
        db.close()
        raise FileError(T("'{0}' bukan file proyek Divo, atau berkasnya rusak.", path.name)) from None
    except FileError:
        db.close()
        raise
    return db


def load(path) -> Book:
    with _reading(path) as db:
        d = dict(info={k: json.loads(v) for k, v in db.execute("SELECT kunci, isi FROM info")})
        for k in LISTS:
            d[k] = [json.loads(x) for x, in db.execute("SELECT isi FROM objek WHERE jenis = ? ORDER BY urutan", (k,))]
        d["cells"] = [[*r[:6], dict(way=r[6], number=r[7], points=json.loads(r[8] or "{}"), text=r[9], unit=r[10], source=r[11], note=r[12])]
                      for r in db.execute("SELECT skenario, objek, nama, variabel, rincian, rincian2, cara, nilai, tahun, teks, "
                                          "satuan, sumber, keterangan FROM data ORDER BY urutan")]
        if any(not isinstance(c[6]["number"], (int, float, type(None))) for c in d["cells"]):
            raise ValueError("nilai")
        return from_dict(d)


def load_runs(path) -> list:
    with _reading(path) as db:
        return [Run(r[2], r[3], r[1], json.loads(r[4]), r[5], _unpack(r[6]), _unpack(r[7]), r[0])
                for r in db.execute("SELECT id, waktu, skenario, mode, versi, sidik_data, data, hasil FROM perhitungan ORDER BY id")]


def load_history(path) -> list:
    with _reading(path) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'riwayat'").fetchone():
            return []          # berkas v0.2
        return [json.loads(x) for x, in db.execute("SELECT isi FROM riwayat ORDER BY urutan")]


def open_project(path) -> Book:
    """Membuka proyek `.divo` untuk dipakai dari Python (F-08)."""
    return load(path)


def save_project(b: Book, path, runs=()) -> Path:
    """Menyimpan proyek dari Python. Hasil, riwayat, dan versi yang sudah ada di berkas itu dipertahankan.

    `runs`: perhitungan baru dari `calculate`, supaya hasilnya langsung tampil saat proyek dibuka di aplikasi.
    """
    path = Path(path)
    old = (load_runs(path), load_history(path), load_versions(path)) if path.exists() else ([], [], [])
    save(b, path, old[0] + list(runs), old[1], old[2])
    return path


def load_versions(path) -> list:
    """F-02: versi proyek yang tersimpan, yang terlama lebih dulu. `data` dibuka dengan `unwhole`."""
    with _reading(path) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'versi'").fetchone():
            return []          # berkas sebelum v0.5
        got = [dict(id=r[0], waktu=r[1], nama=r[2], otomatis=bool(r[3]), data=r[4]) for r in db.execute("SELECT id, waktu, nama, otomatis, data FROM versi ORDER BY id")]
        for v in got:
            zlib.decompress(v["data"])                     # yang rusak ketahuan sekarang, bukan saat dipulihkan
        return got


def duplicate(path, new_path, name: str | None = None) -> Book:
    """Menggandakan proyek ke berkas baru. Berkas tujuan yang sudah ada tidak ditimpa."""
    if Path(new_path).exists():
        raise FileError(T("'{0}' sudah ada.", Path(new_path).name))
    b, runs = load(path), load_runs(path)
    b.name = name or T("{0} (salinan)", b.name)
    save(b, new_path, runs, load_history(path), load_versions(path))
    return b


__all__ = ["FileError", "Run", "calculate", "clone", "duplicate", "fingerprint", "format_of", "from_dict", "keep_original", "load", "load_history", "load_runs",
           "load_versions", "open_project", "recompute", "same", "save", "save_project", "to_dict", "unwhole", "versions", "whole", "DataError"]
