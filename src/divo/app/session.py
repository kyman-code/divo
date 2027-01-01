"""Satu proyek yang sedang dibuka: perubahan, urungkan, simpan otomatis, perhitungan, dan riwayat.

Tidak tahu apa-apa tentang layar atau jaringan, jadi semua perilakunya bisa diuji langsung.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import uuid
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path

from ..bahasa import LANGUAGES, Formula, J, T, revive, say, walk
from .. import APP, TRIAL, finance, links, plants, store
from ..book import ACCOUNT, BASE, WRONG, Book, unlayer
from ..examples import EXAMPLES, english_fuels, example
from ..fuels import esdm_fuels
from ..model import DataError
from ..sheet import SheetError, changes, describe, merge, read_csv, read_workbook, unexplained, write_csv, write_fixes, write_workbook
from ..store import FileError, Run
from . import alat, board, extract, keuangan, keuangan_xlsx, lct, objects, report, results, sensi, table, views
from .. import sliders
from .objects import EditError
from .outcome import Outcome

UNDO = 200                              # langkah yang bisa diurungkan (U-02 meminta minimal 50)
VERSIONS = 30                           # versi otomatis yang disimpan; versi yang diberi nama tidak pernah dibuang
KEEP = 5                                # hasil lengkap yang disimpan per skenario; riwayatnya tetap semua
AUTOSAVE = 2.0                          # detik setelah perubahan terakhir
AUTOSAVE_MAX = 20.0                     # paling lama menunggu bila pengguna mengetik terus (F-01: < 60 detik)
SETTINGS = dict(bahasa="", bahasa_berkas="", tema="terang", aksen="hijau", kepadatan="sedang", desimal="", tahun=5, lanjutan=False, susunan="tumpuk", bilah="pita", variabel={},
                panel=dict(kiri=["model"], kanan=["properti", "bantuan"], bawah=["grafik", "pesan"], tutup=["bantuan"]),
                ukuran=dict(kiri=270, kanan=260, bawah=230), tertutup=[], terbaru=[])


def home() -> Path:
    """Folder Divo milik pengguna: pengaturan dan salinan pemulihan."""
    p = Path(os.environ.get("DIVO_DATA") or Path.home() / (".divo-1.1-uji" if TRIAL else ".divo"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def system_language() -> str:
    """Bahasa yang dipakai saat Divo pertama kali dibuka: Indonesia bila Windows berbahasa Indonesia, selain itu Inggris (T11-2)."""
    if got := os.environ.get("DIVO_BAHASA"):
        return got if got in LANGUAGES else "en"
    if os.name == "nt":
        import ctypes
        return "id" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x21 else "en"
    return "id" if (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower().startswith("id") else "en"


def projects_folder() -> Path:
    docs = Path.home() / "Documents"
    return Path(os.environ.get("DIVO_PROYEK") or (docs if docs.is_dir() else Path.home()) / APP)


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _write(path: Path, data) -> None:
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
    os.replace(tmp, path)


def _alive(pid, since: str) -> bool:
    """Apakah proses yang menulis salinan pada waktu `since` masih berjalan. Nomor proses bisa dipakai ulang oleh program lain."""
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, int(pid))           # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code, t = ctypes.c_ulong(), [ctypes.c_ulonglong() for _ in range(4)]
    k.GetExitCodeProcess(h, ctypes.byref(code))
    k.GetProcessTimes(h, *(ctypes.byref(x) for x in t))
    k.CloseHandle(h)
    started = t[0].value / 1e7 - 11644473600             # FILETIME ke detik sejak 1970
    return code.value == 259 and started < datetime.fromisoformat(since).timestamp() + 2      # 259: masih berjalan


class ChangedError(FileError):
    """Berkasnya diubah pihak lain sejak dibuka atau disimpan di sini."""


def _mark(path) -> str | None:
    """Sidik isi berkas; None bila berkasnya tidak ada."""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _read(path) -> tuple:
    """(proyek, hasil, riwayat, versi, bagian yang rusak). Data tetap terbuka walaupun hasil atau riwayatnya rusak."""
    book, rest, lost = store.load(path), [], []
    for name, get in ((T("hasil perhitungan"), store.load_runs), (T("riwayat perhitungan"), store.load_history), (T("riwayat versi"), store.load_versions)):
        try:
            rest.append(get(path))
        except FileError:
            rest.append([])
            lost.append(name)
    return (book, *rest, lost)


class Settings:
    """Pengaturan tampilan milik pengguna, bukan milik proyek (U-04)."""

    def __init__(self):
        self.path, self.data = home() / "pengaturan.json", json.loads(json.dumps(SETTINGS))
        try:
            got = json.loads(self.path.read_text("utf-8"))
            self.data |= {k: v for k, v in got.items() if k in SETTINGS and type(v) is type(SETTINGS[k])}
        except (OSError, ValueError):
            pass                                         # belum ada atau rusak: pakai bawaan

    @property
    def lang(self) -> str:
        return self.data["bahasa"] if self.data["bahasa"] in LANGUAGES else system_language()

    @property
    def dec(self) -> str:
        """Tanda desimal: pilihan pengguna, atau mengikuti bahasa (T11-7)."""
        return self.data["desimal"] or ("," if self.lang == "id" else ".")

    def file_lang(self, choice="") -> str:
        """Bahasa berkas yang ditulis: pilihan saat itu, lalu pengaturan, lalu bahasa layar (T11-6)."""
        return next((x for x in (choice, self.data["bahasa_berkas"], self.lang) if x in LANGUAGES))

    def set(self, **new):
        self.data |= {k: v for k, v in new.items() if k in SETTINGS and type(v) is type(SETTINGS[k])}
        _write(self.path, self.data)

    def recent(self, path=None, forget=False):
        old = [p for p in self.data["terbaru"] if path is None or os.path.normcase(p) != os.path.normcase(str(path))]
        self.set(terbaru=([] if forget or path is None else [str(path)]) + old[:11])


class Session:
    def __init__(self, settings: Settings | None = None):
        self.lock = threading.RLock()
        self.settings = settings or Settings()
        self.recovery = home() / "pemulihan"
        self.recovery.mkdir(exist_ok=True)
        self.job = self.sens = None
        self.notice = ""                                 # ditampilkan sekali saat layar terbuka
        self.rev = 0                                     # naik setiap ada yang berubah; layar memakainya untuk menyegarkan
        self.stopped = threading.Event()
        self._saving = threading.Lock()
        self._pustaka = self._gudang = None
        self.made = set()                                # berkas yang baru ditulis; hanya ini yang boleh dibuka lewat layar
        self._drop()
        threading.Thread(target=self._autosave_loop, daemon=True).start()

    @property
    def pustaka(self):
        """Paket data LCT; baru dibaca saat dibutuhkan."""
        if self._pustaka is None:
            self._pustaka = lct.Pustaka(self._folder_data("lct"))
        return self._pustaka

    @property
    def gudang(self):
        """Daftar alat untuk gambar pabrik; baru dibaca saat dibutuhkan."""
        if self._gudang is None:
            self._gudang = alat.Gudang(self._folder_data("alat"))
        self._gudang.lang = self.settings.lang
        return self._gudang

    def _folder_data(self, name):
        return home() / name

    def _drop(self):
        self.book, self.path, self.runs, self.history, self.versions = None, None, [], [], []
        self.undo_, self.redo_ = [], []
        self._slid = {}                                  # hasil pembanding penggeser terakhir
        self.id, self.dirty_since, self.touched = None, None, None
        self._disk = None                                # sidik berkas saat terakhir dibaca atau ditulis di sini
        self._import = None
        self._cache, self.autosaved, self._outcome = {}, "", None
        self.sens_stop()                                # uji sensitivitas dan hasilnya milik proyek yang ditutup
        self.sens = None
        self.plant = ""                                 # pabrik yang dipilih di layar; kosong = semua (v2.0)

    # ---- Berkas -----------------------------------------------------------

    def _start(self, book, path=None, runs=(), history=(), dirty=False, versions=()):
        self.close()
        self.book, self.path, self.runs, self.history, self.versions = book, Path(path) if path else None, list(runs), list(history), list(versions)
        self.id = uuid.uuid4().hex[:12]
        self._changed(dirty)

    def new(self, name="Proyek baru", base_year=2025, end_year=2050, first_year=None, money="ribu USD", scenario=""):
        with self.lock:
            b = Book()
            b.fuels = esdm_fuels()                       # proyek baru di aplikasi: faktor nasional Indonesia
            if self.settings.lang == "en":
                english_fuels(b)
            try:
                years = [int(x) for x in (first_year or int(base_year) - 5, base_year, int(base_year) + 1, end_year)]
            except ValueError:
                raise EditError(T("Tahun harus berupa angka, misalnya 2025.")) from None
            b.first_year, b.base_year, b.start_year, b.end_year = years
            if not 1900 <= years[0] <= years[1] < years[2] <= years[3] <= 2200:
                raise EditError(T("Tahun akhir harus sesudah tahun dasar."))
            b.name = objects.clean_name(name, (), T("Nama proyek"))
            objects.set_property(b, "proyek", "money", money)
            b.add_scenario(objects.clean_name(scenario or say(T("Acuan"), self.settings.lang), (), T("Nama skenario")))
            self._start(b, dirty=True)

    def example(self, name="semen"):
        if name not in EXAMPLES:
            raise EditError(T("Contoh itu tidak ada."))
        with self.lock:
            self._start(example(name, self.settings.lang))

    def open(self, path):
        path = Path(str(path).strip().strip('"'))
        if path.is_dir():
            raise FileError(T("'{0}' adalah folder. Pilih berkas .divo di dalamnya.", path.name))
        disk = _mark(path)
        book, runs, history, versions, lost = _read(path)
        with self.lock:
            self._start(book, path.resolve(), runs, history, versions=versions)
            self._disk = disk
            if lost:
                self.notice = T("Sebagian '{0}' rusak: {1} tidak terbaca. Datanya terbuka; periksa dulu, lalu simpan sebagai berkas baru.", path.name, J(", ", lost))
            if not versions:                             # berkas sebelum v0.5: keadaannya sekarang menjadi versi pertama
                self._version(T("Sebelum diubah di versi ini"), True, datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(timespec="seconds"))
            self.settings.recent(self.path)

    def save(self, path=None, overwrite=False, force=False):
        with self.lock:
            self._need()
            target = Path(str(path).strip().strip('"')).expanduser() if path else self.path
            if target is None:
                raise EditError(T("Pilih dulu tempat menyimpannya."))
            if target.suffix.lower() != ".divo":
                target = target.with_name(target.name + ".divo")
            if not target.is_absolute():
                target = projects_folder() / target
            if target.exists() and not overwrite and (self.path is None or not _same_file(target, self.path)):
                raise FileExistsError(target)
            if not force and self.path and self._disk and _same_file(target, self.path) and _mark(target) not in (None, self._disk):
                raise ChangedError(T("'{0}' sudah diubah di tempat lain sejak dibuka di sini. Bila ditimpa, perubahan itu hilang.", target.name))
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                self._version(T("Disimpan"), True)
                spare = store.save(self.book, target, self.runs, self.history, self.versions)
            except OSError as e:
                raise FileError(T("Tidak bisa menulis ke '{0}': {1}.", target.parent, e.strerror or e)) from None
            self.path = target.resolve()
            self._disk = _mark(target)
            self._forget_recovery()
            self.dirty_since = self.touched = None
            self.rev += 1
            self.settings.recent(self.path)
            if spare:
                self.notice = T("Proyek ini sekarang memakai format baru dan tidak bisa dibuka Divo versi lama. Berkas aslinya disimpan sebagai '{0}'.", spare.name)
            return str(self.path)

    def close(self):
        """Menutup proyek. Salinan pemulihan dibuang; pemanggil sudah menanyakan perubahan yang belum disimpan."""
        with self.lock:
            self.cancel()
            if self.id:
                self._forget_recovery()
            self._drop()
            self.rev += 1

    def dirty(self) -> bool:
        return self.book is not None and self.touched is not None

    def _need(self):
        if self.book is None:
            raise EditError(T("Belum ada proyek yang dibuka."))

    # ---- Simpan otomatis dan pemulihan (F-01) -----------------------------

    def _changed(self, dirty=True, looks=False):
        """`looks`: hanya gambar yang berubah, jadi pemeriksaan data dan sidik jarinya masih berlaku."""
        self.rev += 1
        self._cache = {k: v for k, v in self._cache.items() if looks and k in ("problems", "prints")}
        if dirty:
            self.touched = time.monotonic()
            self.dirty_since = self.dirty_since or self.touched

    def _file(self, name=None):
        return self.recovery / f"{name or self.id}.divo"

    def _forget_recovery(self):
        with self._saving:
            for p in (self._file(), self._file().with_suffix(".json")):
                p.unlink(missing_ok=True)
            self.dirty_since = None

    def autosave(self) -> bool:
        """Menulis salinan pemulihan bila ada perubahan yang belum tersalin."""
        with self.lock:
            if self.book is None or self.dirty_since is None:
                return False
            book, runs, history, versions, name = store.clone(self.book), list(self.runs), list(self.history), list(self.versions), self.id
            info = dict(nama=self.book.name, berkas=str(self.path or ""), waktu=_now(), pid=os.getpid(), sidik=self._disk)
            self.dirty_since = None
            self._saving.acquire()                       # dilepas setelah ditulis; layar tidak ikut menunggu
        try:
            store.save(book, self._file(name), runs, history, versions)
            _write(self._file(name).with_suffix(".json"), info)
            self.autosaved = info["waktu"]
            return True
        except (OSError, FileError):
            self.dirty_since = time.monotonic()          # coba lagi di putaran berikutnya
            return False
        finally:
            self._saving.release()

    def _autosave_loop(self):
        while not self.stopped.wait(0.5):
            now, first, last = time.monotonic(), self.dirty_since, self.touched
            if first and (now - (last or first) >= AUTOSAVE or now - first >= AUTOSAVE_MAX):
                self.autosave()

    def recoverable(self) -> list:
        """Pekerjaan yang belum disimpan dari aplikasi yang tertutup paksa."""
        out = []
        for p in sorted(self.recovery.glob("*.json"), key=lambda p: -p.stat().st_mtime):
            try:
                x = json.loads(p.read_text("utf-8"))
                if p.stem != self.id and p.with_suffix(".divo").is_file() and (x["pid"] == os.getpid() or not _alive(x["pid"], x["waktu"])):
                    out.append(dict(id=p.stem, nama=x["nama"], berkas=x["berkas"], waktu=x["waktu"]))
            except (OSError, ValueError, KeyError):
                continue
        return out

    def recover(self, id_):
        if id_ not in {x["id"] for x in self.recoverable()}:
            raise FileError(T("Salinan pemulihan itu sudah tidak ada."))
        src = self._file(id_)
        info = json.loads(src.with_suffix(".json").read_text("utf-8"))
        book, runs, history, versions, _ = _read(src)
        with self.lock:
            self._start(book, info["berkas"] or None, runs, history, dirty=True, versions=versions)
            self._disk = info.get("sidik")
            self.autosave()                              # salinan baru ada dulu, baru yang lama dibuang
            self.discard(id_)

    def discard(self, id_):
        if id_ in {x["id"] for x in self.recoverable()}:
            for p in (self._file(id_), self._file(id_).with_suffix(".json")):
                p.unlink(missing_ok=True)

    # ---- Mengubah, mengurungkan, mengulangi (U-02) ------------------------

    def _pack(self):
        return zlib.compress(json.dumps(store.to_dict(self.book), ensure_ascii=False).encode(), 1)

    def change(self, label: str, do, where: dict | None = None, looks=False):
        """Menjalankan `do(book)`. Bila gagal, proyek kembali persis seperti semula."""
        with self.lock:
            self._need()
            self.links_here()
            before = self._pack()
            try:
                out = do(self.book)
            except Exception as e:
                self.book = store.from_dict(json.loads(zlib.decompress(before)))
                if isinstance(e, DataError):
                    raise EditError(str(e)) from None
                raise
            if self._pack() != before:
                self.undo_ = [*self.undo_, (label, before, where or {})][-UNDO:]
                self.redo_ = []
                self._changed(looks=looks)
            return out

    # ---- Pabrik (v2.0) ------------------------------------------------------

    def active(self) -> str:
        return self.plant if self.book and self.plant in self.book.plants else ""

    def data_plant(self) -> str:
        """Pabrik yang isiannya ditampilkan: yang dipilih, atau pabrik pertama."""
        return self.active() or (self.book.plants[0] if self.book and self.book.plants else "")

    def data_book(self):
        return self.book.for_plant(self.data_plant()) if self.book.plants else self.book

    def part(self, run, plant) -> Run | None:
        """Hasil satu pabrik dari satu perhitungan. Perhitungan lama dari satu pabrik adalah milik pabrik pertama."""
        if run is None or not plant:
            return run
        if plant in run.result.get("plants", {}):
            return store.plant_run(run, plant)
        return run if not run.result.get("plants") and self.book.plants and plant == self.book.plants[0] else None

    def on_plant(self, do):
        """Perubahan isian: bila satu pabrik selain yang pertama dipilih, disimpan sebagai isian pabrik itu."""
        def wrapped(b):
            with plants.editing(b, self.active()):
                return do(b)
        return wrapped

    def manage_plants(self, do, name="", new="", first="") -> dict:
        with self.lock:
            self._need()
            if do == "pilih":
                self.plant = name if name in self.book.plants else ""
                self._cache, self._outcome = {}, None
                self.rev += 1
                return dict(name=self.active())
        words = dict(tambah=T("Tambah pabrik {0}", name), nama=T("Ganti nama pabrik {0}", name), hapus=T("Hapus pabrik {0}", name))
        if do not in words:
            raise EditError(T("Perintah tidak dikenal."))
        run = dict(tambah=lambda b: plants.add(b, name, first), nama=lambda b: plants.rename(b, name, new), hapus=lambda b: plants.remove(b, name))
        was = self.active()
        got = self.change(words[do], run[do], dict(branch="proyek"))
        if do == "nama" and was == name:
            self.plant = got
        return dict(name=got or "")

    def links_here(self):
        """Nama berkas Excel di rumus dicari di folder proyek ini."""
        links.FOLDER.set(str(self.path.parent) if self.path else None)

    def _step(self, src, dst):
        with self.lock:
            self._need()
            if not src:
                raise EditError(T("Tidak ada langkah untuk diurungkan.") if src is self.undo_ else T("Tidak ada langkah untuk diulangi."))
            label, data, where = src.pop()
            dst.append((label, self._pack(), where))
            self.book = store.from_dict(json.loads(zlib.decompress(data)))
            self._changed()
            return dict(label=label, where=where)

    def undo(self):
        return self._step(self.undo_, self.redo_)

    def redo(self):
        return self._step(self.redo_, self.undo_)

    # ---- Riwayat versi (F-02) ----------------------------------------------

    def _version(self, name, auto, when=None) -> dict | None:
        """Mencatat keadaan sekarang. Yang otomatis dilewati bila isinya sama dengan versi terakhir."""
        if auto and self.versions and store.same(store.unwhole(self.versions[-1]["data"]), self.book):
            return None
        v = dict(id=max((v["id"] for v in self.versions), default=0) + 1, waktu=when or _now(), nama=name, otomatis=auto, data=store.whole(self.book))
        self.versions.append(v)
        old = [v["id"] for v in self.versions if v["otomatis"]][:-VERSIONS]
        self.versions = [v for v in self.versions if v["id"] not in old]
        return v

    def _find_version(self, id_) -> dict:
        v = next((v for v in self.versions if v["id"] == id_), None)
        if v is None:
            raise EditError(T("Versi itu sudah tidak ada."))
        return v

    def version_list(self) -> list:
        with self.lock:
            self._need()
            return [dict(id=v["id"], waktu=v["waktu"], nama=revive(v["nama"]) if v["otomatis"] else v["nama"], otomatis=v["otomatis"], sama=store.same(store.unwhole(v["data"]), self.book)) for v in reversed(self.versions)]

    def version(self, do, id_=None, name=""):
        with self.lock:
            self._need()
            name = " ".join(str(name).split())[:80]
            if do == "simpan":
                got = self._version(name or T("Tanpa nama"), False)["id"]
            elif do == "nama":
                if not name:
                    raise EditError(T("Nama versi belum diisi."))
                self._find_version(id_).update(nama=name, otomatis=False)       # yang diberi nama tidak dibuang otomatis
                got = id_
            elif do == "hapus":
                self.versions.remove(self._find_version(id_))
                got = None
            elif do == "pulihkan":
                v = self._find_version(id_)
                self._version(T("Sebelum memulihkan versi lain"), True)
                new = store.unwhole(v["data"])

                def put(b):
                    self.book = new
                self.change(T("Pulihkan versi '{0}'", revive(v['nama'])), put)               # bisa diurungkan seperti perubahan lain
                got = id_
            else:
                raise EditError(T("Perintah tidak dikenal."))
            self._changed()
            return got

    def compare_versions(self, a, b=None) -> dict:
        """Yang berbeda dari versi `a` ke versi `b`; tanpa `b`: ke keadaan sekarang."""
        with self.lock:
            self._need()
            old = store.unwhole(self._find_version(a)["data"])
            new = store.clone(self.book) if b is None else store.unwhole(self._find_version(b)["data"])
        rows = changes(old, new)
        return dict(jumlah=len(rows), perubahan=rows[:500])

    # ---- Pemeriksaan ------------------------------------------------------

    def _once(self, name, make):
        if name not in self._cache:
            self._cache[name] = make()
        return self._cache[name]

    def problems(self) -> list:
        with self.lock:
            self._need()

            def make():
                try:
                    return [dict(level=p.level, text=p.text, scenario=p.scenario, addr=list(p.addr) if p.addr else None,
                                 place=table.title(p.addr) if p.addr and p.addr.var else p.addr.name if p.addr else "") for p in self.book.check_all()]
                except DataError as e:
                    return [dict(level=WRONG, text=t, scenario=BASE, addr=None, place="") for t in e.problems]
            return self._once("problems", make)

    def scenarios(self) -> list:
        return [s.name for s in self.book.scenarios] or [BASE]

    # ---- Hasil dan penanda usang (H-09) -----------------------------------

    def fingerprints(self) -> dict:
        def make():
            out = {}
            for s in self.scenarios():
                try:
                    out[s] = store.fingerprint(self.book, s)
                except DataError:
                    out[s] = None
            return out
        return self._once("prints", make)

    def result(self, scenario) -> Run | None:
        """Hasil yang cocok dengan data sekarang; bila tidak ada, hasil terakhir."""
        mine = [r for r in self.runs if r.scenario == scenario]
        now = self.fingerprints().get(scenario)
        return next((r for r in reversed(mine) if r.data_hash == now), mine[-1] if mine else None)

    def outcome(self, scenario, total=False) -> Outcome | None:
        """Angka hasil untuk ditampilkan di samping isian: milik pabrik yang isiannya ditampilkan, atau `total`. Dibaca sekali untuk setiap hasil."""
        r = self.result(scenario) if scenario != BASE else None
        if r is None:
            return None
        plant = "" if total else self.data_plant()
        if self._outcome is None or self._outcome[0] is not r or self._outcome[1] != plant:
            try:
                part = self.part(r, plant)
                self._outcome = (r, plant, part and Outcome(part))
            except DataError:                            # hasil lama yang datanya tidak terbaca lagi
                self._outcome = (r, plant, None)
        return self._outcome[2]

    def status(self, scenario) -> str:
        r = self.result(scenario)
        if r is None:
            return "belum"
        return "terkini" if r.data_hash == self.fingerprints().get(scenario) else "usang"

    # ---- Menghitung (H-01) ------------------------------------------------

    def run(self, scenarios=None, force=False) -> dict:
        """Mulai menghitung di proses terpisah. Tanpa pilihan: hanya skenario yang hasilnya usang atau belum ada."""
        with self.lock:
            self._need()
            if self.job and self.job["aktif"]:
                raise EditError(T("Perhitungan masih berjalan."))
            todo = [s for s in self.scenarios() if (not scenarios or s in scenarios) and (force or self.status(s) != "terkini")]
            if not todo:
                return dict(jumlah=0)
            env = os.environ | dict(PYTHONIOENCODING="utf-8", PYTHONPATH=os.pathsep.join(
                [str(Path(__file__).resolve().parents[2]), *filter(None, [os.environ.get("PYTHONPATH")])]))
            p = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "divo.app.worker"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            b = self.book
            self.job = job = dict(aktif=True, proses=p, batal=False, project=self.id, mulai=time.monotonic(), tahun=[b.base_year, b.end_year],
                                  skenario=[dict(nama=s, mode=b.mode(s), status="menunggu", tahun=None) for s in todo])
            data = json.dumps(dict(data=store.to_dict(b), skenario=todo), ensure_ascii=False)
            self.rev += 1
        threading.Thread(target=self._listen, args=(job, data), daemon=True).start()
        return dict(jumlah=len(todo))

    def _listen(self, job, data):
        p, tail = job["proses"], []
        drain = threading.Thread(target=lambda: tail.extend(p.stderr.readlines()[-5:]), daemon=True)
        drain.start()
        try:
            p.stdin.write(data + "\n")
            p.stdin.close()
            for line in p.stdout:
                self._heard(job, json.loads(line))
        except (OSError, ValueError):
            pass                                         # proses dihentikan di tengah jalan
        p.wait()
        drain.join(2)
        with self.lock:
            for s in job["skenario"]:
                if s["status"] in ("menunggu", "berjalan"):
                    s["status"] = "dibatalkan" if job["batal"] else "gagal"
                    if job["project"] == self.id:
                        self._log(s, 0.0, [] if job["batal"] else [dict(level=WRONG, scenario=s["nama"], addr=None, text=T("Proses hitung berhenti mendadak. ")
                                                                        + (tail[-1].strip() if tail else ""))])
            job["aktif"] = False
            self.rev += 1

    def _heard(self, job, x):
        with self.lock:
            s = next(s for s in job["skenario"] if s["nama"] == x["skenario"])
            if job["project"] != self.id or job["batal"]:
                return
            if x["jenis"] == "mulai":
                s["status"] = "berjalan"
            elif x["jenis"] == "tahun":
                s["tahun"] = x["tahun"]
                return
            elif x["jenis"] == "selesai":
                run = Run(**x["hasil"])
                run.id = max((r.id or 0 for r in self.runs), default=0) + 1
                same = [r for r in self.runs if r.scenario == run.scenario]
                drop = {id(r) for r in same[:max(0, len(same) - KEEP + 1)]}
                self.runs = [r for r in self.runs if id(r) not in drop] + [run]
                said = results.warnings(run)
                s["status"] = "melanggar batas" if run.result["violations"] else "selesai"
                self._log(s, x["detik"], said, run.id)
            elif x["jenis"] == "data":
                s["status"] = "data salah"
                self._log(s, x["detik"], x["pesan"])
            else:
                s["status"] = "gagal"
                self._log(s, x["detik"], [dict(level=WRONG, scenario=s["nama"], addr=None, text=T("Perhitungan gagal: {0}", x['pesan']))])
            self.rev += 1

    def _log(self, s, seconds, messages, run=None):
        """F-07: setiap perhitungan tercatat, juga yang gagal atau dibatalkan."""
        self.history.append(dict(waktu=_now(), skenario=s["nama"], mode=s["mode"], status=s["status"], detik=seconds, pesan=messages, hasil=run))
        self._changed()

    def cancel(self) -> bool:
        with self.lock:
            job = self.job
            if not job or not job["aktif"] or job["batal"]:
                return False
            job["batal"] = True
            try:
                job["proses"].kill()
            except OSError:
                pass
            return True

    def wait(self, seconds=60):
        end = time.monotonic() + seconds
        while self.job and self.job["aktif"] and time.monotonic() < end:
            time.sleep(0.02)

    # ---- Penggeser (v1.3, D3-3) --------------------------------------------

    def slide_items(self, scenario=None) -> dict:
        with self.lock:
            self._need()
            book = store.clone(self.book)
        names = [s.name for s in book.scenarios]
        if not names:
            raise EditError(T("Buat minimal satu skenario dulu."))
        scenario = scenario if scenario in names else names[0]
        have = self._sliding(lambda: sliders.sliders(book, scenario))
        return dict(skenario=scenario, daftar_skenario=names, daftar=have, bawaan=sliders.usual(have), paling_banyak=sliders.MOST,
                    tahun_tersedia=list(range(book.base_year, book.end_year + 1)))

    def _sliding(self, do):
        try:
            return do()
        except (sliders.SliderError, sensi.sens.SensError) as e:
            raise EditError(str(e)) from None
        except DataError as e:
            raise EditError(T("Perhitungan gagal: {0}", str(e.problems[0]) if e.problems else str(e))) from None

    def slide(self, scenario, values, year=None) -> dict:
        """Menghitung skenario dengan angka yang digeser. Proyeknya tidak disentuh (D3-4)."""
        with self.lock:
            self._need()
            book, mark = store.clone(self.book), self.fingerprints().get(scenario)
        base = self._slid.get((scenario, mark))
        if base is None:
            base = self._sliding(lambda: sliders.measure(book, scenario))
            self._slid = {(scenario, mark): base}
        out, new, run = self._sliding(lambda: sliders.compare(book, scenario, values or {}, base))
        year = year if year in out["tahun"] else out["tahun"][-1]
        if new.plants:                                   # kurva abatement dibaca per pabrik
            plant = self.data_plant()
            run, new = self.part(run, plant), new.for_plant(plant)
        curve = views.build([run], new, "abatement", order=self._order(), scenario=scenario, year=year, cara="urut")
        return out | dict(kurva=curve, tahun_kurva=year)

    def slide_save(self, scenario, values) -> dict:
        """Menyimpan angka yang digeser ke skenario; bisa diurungkan."""
        if not any((values or {}).values()):
            raise EditError(T("Belum ada angka yang digeser."))
        n = self._sliding(lambda: self.change(T("Simpan penggeser ke {0}", scenario), lambda b: sliders.move(b, scenario, values), dict(branch="proyek", scenario=scenario)))
        return dict(ditulis=n)

    # ---- Uji sensitivitas (D4) --------------------------------------------

    def sens_items(self, scenario=None, reference=None) -> dict:
        with self.lock:
            self._need()
            book = store.clone(self.book)
        return sensi.options(book, scenario, reference)

    def sens_start(self, **how) -> dict:
        """Menyiapkan uji di salinan proyek, lalu menjalankannya di utas sendiri (D4-5)."""
        job, steps = self._sens_prepare(**how)
        threading.Thread(target=self._sens_run, args=(job, steps), daemon=True).start()
        return dict(dari=job["dari"])

    def _sens_prepare(self, **how):
        with self.lock:
            self._need()
            if self.sens and self.sens["aktif"]:
                raise EditError(T("Uji masih berjalan."))
            book = store.clone(self.book)
            job, steps = sensi.start(book, **how)
            self.sens = job
        return job, steps

    def _sens_run(self, job, steps):
        while sensi.step(job, steps):
            pass

    def sens_stop(self) -> bool:
        job = getattr(self, "sens", None)
        if not job or not job["aktif"] or job["batal"]:
            return False
        job["batal"] = True
        return True

    def sens_state(self) -> dict:
        with self.lock:
            self._need()
            j = self.sens
            if not j:
                return dict(aktif=False, batal=False, ke=0, dari=0, detik=0.0, galat="", hasil=None, usang=False)
            now = self.fingerprints()
            stale = bool(j["hasil"]) and any(now.get(n) != mark for n, mark in j["sidik"].items())
            return {k: j[k] for k in ("aktif", "batal", "ke", "dari", "detik", "galat", "hasil")} | dict(usang=stale)

    def sens_save(self, path, overwrite=False, lang="") -> str:
        with self.lock:
            self._need()
            h = self.sens and self.sens["hasil"]
            if not h:
                raise EditError(T("Belum ada hasil uji untuk diekspor."))
            info = extract.info_rows(self.book, T("{0}, acuan {1}", h["skenario"], h["acuan"]))
        name = T("Simulasi Monte Carlo") if h["jenis"] == "mc" else T("Uji sensitivitas")
        return self._write_table(path, overwrite, name, sensi.tables(h), info, sensi.notes(h), lang=lang)

    # ---- Mode Keuangan (D5) ------------------------------------------------

    def keuangan(self, skenario=None, acuan=None) -> dict:
        return keuangan.view(self, skenario, acuan)

    def keu_simpan(self, isi) -> None:
        def put(b):
            b.keuangan = keuangan.tidy(isi)
        self.change(T("Ubah pendanaan"), put, dict(keuangan=True), looks=True)

    def year_notes(self, notes=None) -> dict:
        """D5-2: catatan tahun pada grafik. Tanpa `notes` hanya membaca."""
        if notes is not None:
            with self.lock:
                self._need()
                new = _year_notes(notes, self.book.first_year, self.book.end_year)

            def put(b):
                b.year_notes = new
            self.change(T("Ubah catatan tahun"), put, dict(branch="proyek"), looks=True)
        with self.lock:
            self._need()
            return dict(catatan=[dict(x) for x in self.book.year_notes])

    def keu_biaya_modal(self) -> dict:
        return keuangan.capital(self)

    def keu_ekspor(self, path, overwrite=False, lang="") -> str:
        try:
            isi, s, r, d = keuangan.gather(self)
            cfg = finance.config(d, keuangan.raw_config(isi))
        except finance.FinError as e:
            raise EditError(e.args[0]) from None
        with self.lock:
            target, lang = self._target(path, overwrite, ".xlsx"), self.settings.file_lang(lang)
            info = extract.info_rows(self.book, T("{0}, acuan {1}", s, r), d.runs, self.active())
        return self._put(target, lambda: keuangan_xlsx.write(target, d, cfg, info, lang, self.settings.dec))

    def copy_result(self, scenario, name):
        """S-04: menyalin hasil optimasi menjadi skenario accounting yang bisa diubah."""
        with self.lock:
            self._need()
            name = objects.clean_name(name, [s.name for s in self.book.scenarios], T("Nama skenario"))
            if self.book.scenario(scenario) is None or self.book.mode(scenario) == ACCOUNT:
                raise EditError(T("Hanya hasil skenario optimasi yang bisa disalin."))
            book, rev = store.clone(self.book), self._pack()
        try:
            got = book.run(scenario)
        except DataError as e:
            raise EditError(T("'{0}' belum bisa dihitung: {1}", scenario, e.problems[0])) from None
        with self.lock:
            if self._pack() != rev:
                raise EditError(T("Data berubah saat hasilnya disalin. Ulangi sekali lagi."))
            self.change(T("Salin hasil {0}", scenario), lambda b: b.copy_result(got, name))
        return name

    # ---- Impor dan ekspor -------------------------------------------------

    def read_import(self, path, name="") -> dict:
        """Membaca Excel atau CSV dan menyiapkan daftar perubahannya, tanpa menerapkan."""
        csv = Path(name or path).suffix.lower() == ".csv"
        with self.lock:
            old = store.clone(self.book) if self.book else None
            seen = self._pack() if self.book else None
        if csv and old is None:
            raise EditError(T("CSV hanya bisa diimpor ke proyek yang sedang dibuka."))
        got = read_csv(path, old) if csv else read_workbook(path)
        new = got.book if csv or old is None else merge(old, got.book)
        rows = changes(old, new) if old else []
        self._import = dict(got=got, new=new, seen=seen)
        return dict(baris=got.rows, ditolak=[r.message(name or Path(path).name) for r in got.rejected][:200], perubahan=rows[:500], jumlah=len(rows), baru=old is None)

    def apply_import(self, as_new=False):
        with self.lock:
            got = self._import
            if not got:
                raise EditError(T("Baca dulu berkas yang akan diimpor."))
            if as_new or self.book is None:
                self._start(got["got"].book, dirty=True)
            else:
                new = got["new"]
                if self._pack() != got["seen"]:
                    raise EditError(T("Data proyek berubah sejak berkas itu dibaca. Impor sekali lagi supaya perubahannya tidak hilang."))

                def do(b):
                    self.book = new
                self.change(T("Impor"), do)
            self._import = None

    def export(self, path, overwrite=False, semicolon=True, lang="") -> str:
        with self.lock:
            self._need()
            book, problems = store.clone(self.book), self.book.check_all()
            target, lang = self._target(path, overwrite, ".xlsx", ".csv"), self.settings.file_lang(lang)
        return self._put(target, lambda: write_csv(book, target, ";" if semicolon else ",", lang) if target.suffix.lower() == ".csv" else write_workbook(book, target, problems, lang))

    # ---- Ringkasan untuk layar --------------------------------------------

    def state(self) -> dict:
        with self.lock:
            out = dict(rev=self.rev, open=self.book is not None, settings=self.settings.data | dict(bahasa=self.settings.lang, desimal=self.settings.dec, desimal_pilihan=self.settings.data["desimal"]), notice=self.notice)
            self.notice = ""
            if self.book is None:
                return out | dict(recover=self.recoverable(), recent=[dict(path=p, name=Path(p).stem, ada=Path(p).is_file()) for p in self.settings.data["terbaru"]],
                                  folder=str(projects_folder()), examples=[dict(key=k, name=v[0], about=v[1]) for k, v in EXAMPLES.items()])
            b = self.book
            depth = {BASE: 0}
            rows = []
            mine = Counter()                             # isian per skenario, termasuk yang khusus satu pabrik
            for key, cells in b.cells.items():
                mine[unlayer(key)[0]] += len(cells)
            for s in _by_parent(b):
                depth[s.name] = depth.get(s.parent, 0) + 1
                rows.append(dict(name=s.name, parent=s.parent, sources=s.sources, mode=s.mode, horizon=s.horizon, note=s.note, depth=depth[s.name], own=mine[s.name],
                                 copied=bool(s.detail), status=self.status(s.name), bad=bool((r := self.result(s.name)) and r.result["violations"])))
            base = dict(name=BASE, parent="", sources=[], mode="", horizon="", note=T("Data historis dan nilai yang dipakai semua skenario"), depth=0,
                        own=mine[BASE], copied=False, status=self.status(BASE) if not b.scenarios else "")
            return out | dict(
                id=self.id, name=b.name, label=objects.label(b), path=str(self.path or ""), dirty=self.dirty(), autosaved=self.autosaved, folder=str(projects_folder()), tree=objects.tree(b), scenarios=[base, *rows],
                years=dict(first=b.first_year, base=b.base_year, start=b.start_year, end=b.end_year), undo=self.undo_[-1][0] if self.undo_ else "",
                redo=self.redo_[-1][0] if self.redo_ else "", job=self.progress(), stale=[s for s in self.scenarios() if self.status(s) == "usang"],
                missing=[s for s in self.scenarios() if self.status(s) == "belum"], runs=len(self.runs), money=b.money,
                plants=b.plants, plant=self.active(), data_plant=self.data_plant(),
                lct=dict(jumlah=len(b.lct), baru=lct.ada_baru(b, self.pustaka) if b.lct else 0), board=b.board, variables=[dict(name=v.name, formula=Formula(v.formula, {x.name for x in b.variables}), unit=v.unit, note=v.note) for v in b.variables])

    def progress(self) -> dict | None:
        j = self.job
        return j and dict(aktif=j["aktif"], batal=j["batal"], detik=round(time.monotonic() - j["mulai"], 1), tahun=j["tahun"], skenario=[dict(s) for s in j["skenario"]])

    # ---- Analisis, dasbor, dan laporan (v0.4) ------------------------------

    def _latest(self) -> list:
        """Hasil setiap skenario: total, atau bagian pabrik yang dipilih."""
        return [x for s in self.scenarios() if (x := self.part(self.result(s), self.active()))]

    def _order(self) -> list:
        """Urutan warna dan baris yang tetap, mengikuti pohon."""
        b = self.book
        return [*(f.name for f in b.flows), *objects.processes(b), *(t.name for t in b.techs), *(s.name for s in b.suppliers)]

    def view(self, what="grafik", **choice) -> dict:
        """Satu tampilan hasil. Dipakai layar Hasil, dasbor, ekspor, dan laporan."""
        with self.lock:
            self._need()
            runs = self._latest()
            book = self.data_book() if self.active() else self.book
            out = views.build(runs, book, what, self._order(), **{k: v for k, v in choice.items() if k not in ("runs", "book", "what", "order")})
            return out | dict(stale=[r.scenario for r in runs if self.status(r.scenario) == "usang"], missing=[s for s in self.scenarios() if self.result(s) is None])

    def save_view(self, path, overwrite, what, choice, title="", lang="") -> str:
        """R-07: tabel satu tampilan ke Excel atau CSV, lengkap dengan nama skenarionya."""
        with self.lock:
            v = self.view(what, **choice)
            if v["empty"]:
                raise EditError(views.needs_plant() if v.get("pilih") else T("Belum ada hasil untuk diekspor."))
            names = v["choice"].get("scenarios") if v["sub"] and what == "grafik" and v["choice"]["by"] == "skenario" else [v["choice"].get("scenario")]
            if what == "penyebab" and v["choice"]["mode"] == "acuan":
                names = [v["choice"]["reference"], v["choice"]["scenario"]]
            info = extract.info_rows(self.book, ", ".join(names or [v["sub"]]) if what != "manfaat" else v["sub"], [r for r in self._latest() if what == "manfaat" or r.scenario in (names or [])], self.active())
        kind = choice.get("kind") or ("garis" if v["choice"].get("by") == "skenario" else "batang")
        return self._write_table(path, overwrite, title or v["title"], v["tables"], info, v["notes"], kind if what == "grafik" else None, lang)

    def catalog(self) -> dict:
        with self.lock:
            self._need()
            return dict(groups=extract.catalog(self.book, self._latest()), scenarios=[BASE, *(s.name for s in self.book.scenarios)], first=self.book.first_year, base=self.book.base_year, last=self.book.end_year)

    def extract(self, **c) -> dict:
        with self.lock:
            self._need()
            if not c.get("keys") or not c.get("scenarios"):
                raise EditError(T("Pilih minimal satu variabel dan satu skenario."))
            got = extract.extract(self.book, self._latest(), **c, plant=self.active())
            if mark := objects.label(self.book):         # tabel ini tanpa keterangan di atasnya, jadi tandanya ikut di setiap baris
                t = got["tables"][0]
                t["cols"], t["rows"] = [*t["cols"], [T("Tanda"), "text"]], [[*r, mark] for r in t["rows"]]
            return got

    def save_extract(self, path, overwrite, lang="", **c) -> str:
        got = self.extract(**c)
        if not got["rows"]:
            raise EditError(T("Pilihan ini tidak punya data."))
        return self._write_table(path, overwrite, got["title"], got["tables"], lang=lang)

    def _target(self, path, overwrite, *endings) -> Path:
        """Alamat berkas tujuan; akhiran pertama dipakai bila tidak ditulis."""
        folder = self.path.parent if self.path else projects_folder()
        target = Path(str(path).strip().strip('"')).expanduser()
        target = target if target.is_absolute() else folder / target
        if target.suffix.lower() not in endings:
            target = target.with_name(target.name + endings[0])
        if target.exists() and not overwrite:
            raise FileExistsError(target)
        return target

    def _write_table(self, path, overwrite, title, tables, info=(), notes=(), chart=None, lang="") -> str:
        with self.lock:
            target, lang = self._target(path, overwrite, ".xlsx", ".csv"), self.settings.file_lang(lang)
        title, tables, info, notes = walk([title, tables, info, notes], lang, self.settings.dec)
        return self._put(target, lambda: extract.write(target, title, tables, info, notes, self.settings.dec == ",", chart, lang))

    def _put(self, target, do) -> str:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            do()
            self.made.add(str(target))
        except OSError as e:
            raise FileError(T("Tidak bisa menulis '{0}': {1}. Bila sedang terbuka di aplikasi lain, tutup dulu.", target.name, e.strerror or e)) from None
        return str(target)

    def save_image(self, path, overwrite, data) -> str:
        """Gambar yang dibuat layar: SVG sebagai teks, atau PNG sebagai data URL."""
        png = report.decode({0: data}).get(0) if str(data).startswith("data:image/png") else None
        if png is None and not str(data).lstrip().startswith("<svg"):
            raise EditError(T("Gambarnya tidak bisa dibaca."))
        target = self._target(path, overwrite, ".png" if png else ".svg")
        return self._put(target, lambda: target.write_bytes(png) if png else target.write_text(data, "utf-8"))

    def compose(self, title="", author="", scenarios=(), sections=None) -> list:
        with self.lock:
            self._need()
            return report.compose(store.clone(self.book), self._latest(), self._order(), title, author, scenarios, sections, self.problems(), self.active())


def _year_notes(notes, first, last) -> list:
    if not isinstance(notes, list) or len(notes) > 12:
        raise EditError(T("Paling banyak 12 catatan tahun."))
    out = []
    for x in notes:
        if not (isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[0], int) and not isinstance(x[0], bool) and isinstance(x[1], str)):
            raise EditError(T("Setiap catatan berisi tahun dan teks."))
        year, text = x[0], " ".join(x[1].split())
        if not first <= year <= last:
            raise EditError(T("Tahun {0} di luar masa model, {1} sampai {2}.", str(year), str(first), str(last)))
        if not 1 <= len(text) <= 80:
            raise EditError(T("Catatan tahun {0}: teksnya 1 sampai 80 huruf.", str(year)))
        out.append(dict(tahun=year, teks=text))
    return sorted(out, key=lambda x: x["tahun"])


def _by_parent(b) -> list:
    """Skenario berurutan sebagai pohon: anak tepat di bawah induknya."""
    out, seen = [], set()

    def walk(parent):
        for s in b.scenarios:
            if s.parent == parent and s.name not in seen:
                seen.add(s.name)
                out.append(s)
                walk(s.name)
    walk(BASE)
    return out + [s for s in b.scenarios if s.name not in seen]


def _same_file(a, b) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


__all__ = ["EditError", "FileError", "Session", "Settings", "SheetError", "describe", "home", "projects_folder", "unexplained", "write_fixes"]
