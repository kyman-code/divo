"""Menghubungkan `Session` dengan layar: server kecil yang hanya bisa dibuka dari komputer ini.

Tidak ada data yang keluar dari komputer. Setiap permintaan harus membawa kunci acak yang dibuat saat
aplikasi dibuka, sehingga situs lain di browser tidak bisa membaca proyek.
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from copy import copy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.request import Request, urlopen

from ..bahasa import J, T, Unit, low, result_name, revive, say, walk
from .. import APP, __version__, plants
from ..book import BASE, View, unlayer
from ..examples import english_fuel
from ..fuels import SETS, blend, switch
from ..alat import AlatError, bersihkan
from ..lct import LctError, terapkan
from ..model import DataError
from ..gases import GASES
from ..schema import EMISSION_TYPES, LIMIT, LIMIT_TYPES, SPEC, TECH
from ..series import SeriesError, Value
from ..sheet import SheetError
from ..store import FileError
from ..units import UnitError
from .. import analysis, links, practice, variables
from . import alat, board, fx, gambar, lct, objects, pptx, problem, report, res, stock, table, views
from .objects import EditError
from .session import ChangedError, Session, home, projects_folder

WEB = Path(__file__).parent / "web"
TYPES = {".json": "application/json; charset=utf-8", ".md": "text/markdown; charset=utf-8", ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png"}
QUIET = 600                             # detik tanpa kabar dari layar sebelum aplikasi menutup diri
GRACE = 6                               # detik setelah jendela ditutup; memberi waktu untuk memuat ulang


class Api:
    """Semua perintah yang boleh dipanggil layar. Nama fungsi = alamatnya."""

    def __init__(self, session: Session):
        self.s, self._reports, self.base, self.token = session, {}, "", ""

    @property
    def dec(self):
        return self.s.settings.dec

    def told(self, data):
        """Semua yang dikirim ke layar, dalam bahasa dan tanda desimal yang dipilih."""
        return walk(data, self.s.settings.lang, self.dec)

    # ---- Keadaan dan berkas
    def state(self):
        return {}

    def trouble(self, text=""):
        """Kesalahan di layar, supaya sebabnya bisa ditelusuri dari berkas yang sama."""
        _write_error("Layar: " + str(text)[:4000])

    def ping(self):
        return dict(rev=self.s.rev, job=self.s.progress())

    def settings(self, **new):
        self.s.settings.set(**{k: v for k, v in new.items() if k != "terbaru"})

    def new(self, **p):
        self.s.new(**p)

    def example(self, name="semen"):
        self.s.example(name)

    def open(self, path):
        self.s.open(path)

    def save(self, path=None, overwrite=False, force=False):
        return dict(path=self.s.save(path, overwrite, force))

    def close(self):
        self.s.close()

    def versions(self):
        return dict(versions=self.s.version_list())

    def version(self, do, id=None, name=""):
        return dict(id=self.s.version(do, id, name))

    def compare_versions(self, a, b=None):
        return self.s.compare_versions(a, b)

    def notice(self, text=""):
        """Pesan sekali tampil di layar, dari berkas yang dibuka lewat Windows."""
        with self.s.lock:
            self.s.notice = str(text)[:400]
            self.s.rev += 1

    def recover(self, id):
        self.s.recover(id)

    def discard(self, id):
        self.s.discard(id)

    def forget(self, path=None):
        self.s.settings.recent(path, forget=True)

    def dialog(self, mode, name="", kinds="divo"):
        return dict(path=native_dialog(mode, name, kinds, self.s))

    def files(self):
        """Proyek yang ada di folder Divo, untuk layar Beranda."""
        f = projects_folder()
        found = sorted(f.glob("*.divo"), key=lambda p: -p.stat().st_mtime)[:50] if f.is_dir() else []
        return dict(folder=str(f), files=[dict(path=str(p), name=p.stem) for p in found])

    def export(self, path, overwrite=False, lang=""):
        return dict(path=self.s.export(path, overwrite, self.dec == ",", lang))

    def apply_import(self, as_new=False):
        self.s.apply_import(as_new)

    # ---- Data
    def table(self, branch, scenario=BASE, tab="", trl=0):
        with self.s.lock:
            self.s._need()
            b = self.s.data_book()
            if not objects.exists(b, branch):
                branch = "proyek"
            scenario = scenario if scenario == BASE or b.scenario(scenario) else self.s.scenarios()[0]
            look = self.s.settings.data
            tab = "*" if look["susunan"] == "daftar" else "" if tab == "*" else tab
            got = dict(branch=branch, scenario=scenario, table=table.table(b, branch, scenario, tab, look["tahun"], look, self.s.outcome(scenario, total=self._joint(branch)), int(trl or 0)) | dict(usang=scenario in b.cells and self.s.status(scenario) == "usang"), props=objects.properties(self.s.book, branch),
                        steps=self._steps() if branch == "proyek" else [])
            if self.s.book.plants:
                self._mark(got["table"], scenario)
            return got

    def _joint(self, branch) -> bool:
        """Batas gabungan dibandingkan dengan hasil semua pabrik, bukan satu pabrik."""
        what, kind, name = objects.split_key(branch)
        return bool(self.s.book.plants) and kind == LIMIT and (x := self.s.book.limit(name)) is not None and x.joint and x.type in EMISSION_TYPES

    def _mark(self, t, scenario):
        """Menandai baris yang isiannya berbeda antarpabrik."""
        plant, head = self.s.data_plant(), self.s.book.plants[0]
        differ = plants.overrides(self.s.book, scenario)
        for r in t.get("rows", ()):
            if r.get("calc") or r.get("item") and ":" not in r["id"]:
                continue
            try:
                who = differ.get(table.to_addr(r["id"]), [])
            except (ValueError, KeyError, TypeError):
                continue
            if plant != head and plant in who:
                r["khusus"] = True
            elif plant == head and who:
                r["beda"] = who

    def _steps(self):
        """Urutan membuat model dari kosong; tercentang bila sudah ada isinya."""
        b = self.s.book
        has = lambda var, kind=None: any(a.var == var and (kind is None or a.kind == kind) for c in b.cells.values() for a in c)
        product = next((f.name for f in b.flows if f.kind == "produk"), None)
        return [dict(done=product is not None, text=T("Tambahkan produk akhir"), add="produk"),
                dict(done=has("permintaan"), text=T("Isi permintaan produk per tahun"), go=objects.key("Aliran", product) if product else "bagian:produk"),
                dict(done=any(f.kind in ("energi", "bahan") for f in b.flows), text=T("Tambahkan energi dan bahan yang dibeli"), add="energi"),
                dict(done=has("harga"), text=T("Isi harga energi dan bahan"), go="bagian:energi"),
                dict(done=bool(b.techs), text=T("Tambahkan teknologi yang membuat produk"), add="Proses"),
                dict(done=has("pemakaian") or has("kebutuhan campuran"), text=T("Isi pemakaian energi dan bahan setiap teknologi"),
                     go=objects.key("Teknologi", b.techs[0].name) if b.techs else "bagian:Proses"),
                dict(done=bool(self.s.runs), text=T("Hitung, lalu buka Hasil"), run=True)]

    # ---- Pabrik (v2.0)
    def plant(self, do, name="", new="", first="", scenario=BASE, id="", ids=()):
        if do == "ikut":
            def follow(b):
                for i in ids or [id]:
                    plants.follow(b, scenario, self.s.active(), table.to_addr(i))
            self.s.change(T("Ikuti pabrik pertama"), follow, dict(scenario=scenario))
            return {}
        return self.s.manage_plants(do, name, new, first)

    def edit(self, branch, scenario, changes, label=""):
        n = len(changes)
        text = label or (T("Isi data") if n == 1 else T("Isi {0} sel", n))
        if n == 1 and branch not in ("acuan", "uang") and not str(changes[0]["id"]).startswith(table.CALC):
            text = T("Isi {0}", table.title(table.to_addr(changes[0]['id'])))
        self.s.change(text, self.s.on_plant(lambda b: table.edit(b, branch, scenario, changes, self.dec, self.s.settings.data["tahun"])), dict(branch=branch, scenario=scenario))

    def add_item(self, branch, scenario, var, item="", sub="", value=None, options=()):
        got = self.s.change(T("Tambah baris"), self.s.on_plant(lambda b: table.add_item(b, branch, scenario, var, item, sub, value, self.dec, options)), dict(branch=branch, scenario=scenario))
        return dict(row=got)

    def drop_items(self, branch, scenario, ids):
        def do(b):
            for i in ids:
                objects.delete_row(b, branch, i) if branch in ("acuan", "uang") else table.drop_item(b, table.to_addr(i))
        self.s.change(T("Hapus baris"), do if branch in ("acuan", "uang") else self.s.on_plant(do), dict(branch=branch, scenario=scenario))

    def chart(self, scenario, ids):
        with self.s.lock:
            self.s._need()
            return dict(chart=table.chart(self.s.data_book(), scenario, ids, self.s.outcome(scenario)))

    def stock(self, scenario=BASE, pick="", year=None):
        """Layar Stok."""
        with self.s.lock:
            self.s._need()
            scenario = scenario if scenario == BASE or self.s.book.scenario(scenario) else BASE
            run = self.s.part(self.s.result(scenario), self.s.data_plant())
            return dict(stock=stock.build(self.s.data_book(), scenario, run, pick, year) | dict(usang=run is not None and self.s.status(scenario) == "usang"))

    def problem(self, scenario=BASE):
        """Ringkasan persoalan di layar Perhitungan."""
        with self.s.lock:
            self.s._need()
            self.s.book.order(scenario)                  # nama basi ditolak dengan pesan, bukan galat program
            run = self.s.part(self.s.result(scenario), self.s.data_plant())
            return dict(problem=problem.summary(self.s.data_book(), scenario, run, run is not None and self.s.status(scenario) == "usang"))

    def find(self, text, scope, scenario, ids=()):
        with self.s.lock:
            self.s._need()
            hits = table.search(self.s.data_book(), text, *self._scope(scope, scenario, ids), self.dec)
            return dict(count=len(hits), hits=[dict(scenario=s, addr=list(a), place=table.title(a), field=f, value=v) for s, a, f, v in hits[:200]])

    def replace(self, text, new, scope, scenario, ids=()):
        n = self.s.change(T("Ganti '{0}' dengan '{1}'", text, new), self.s.on_plant(lambda b: table.replace(b, text, new, *self._scope(scope, scenario, ids), self.dec)), dict(scenario=scenario))
        return dict(count=n)

    def _scope(self, scope, scenario, ids):
        if scope == "tabel":
            return [scenario], {table.to_addr(i) for i in ids if not i.startswith(table.CALC)}
        return ([scenario] if scope == "skenario" else [k for k in self.s.book.cells if not unlayer(k)[1]]), None

    # ---- Pohon
    def branch(self, do, key="", **p):
        words = dict(add=T("Tambah"), copy=T("Salin"), rename=T("Ganti nama"), delete=T("Hapus"), move=T("Pindah"), set=T("Ubah"), row=T("Tambah"), offer=T("Tambah pemasok"), switch=T("Pindah modul"))
        name = objects.split_key(key)[2] or p.get("name", "")
        run = dict(add=lambda b: objects.add(b, p.pop("what"), p.pop("name"), **p), copy=lambda b: objects.copy(b, key),
                   rename=lambda b: objects.rename(b, key, p["name"]), delete=lambda b: objects.delete(b, key),
                   move=lambda b: objects.move(b, key, p["target"], p.get("where", "dalam")), set=lambda b: objects.set_property(b, key, p["prop"], p["value"]),
                   row=lambda b: objects.add_row(b, key, p["name"]), offer=lambda b: objects.offer(b, p.pop("what"), decimal=self.dec, **p),
                   switch=lambda b: objects.switch(b, key, p["to"]))
        if do not in run:
            raise EditError(T("Perintah tidak dikenal."))
        if do in ("copy", "delete", "rename", "move", "switch", "set") and self.s.book and not objects.exists(self.s.book, key):       # pohonnya bisa tertinggal selangkah
            raise EditError(T("'{0}' sudah tidak ada di proyek ini.", name or key))
        got = self.s.change(J(" ", [words[do], name or T("proyek")]), run[do], dict(branch=key))
        return dict(said=got) if do == "delete" else dict(key=got)

    def options(self, key):
        """Pilihan untuk dialog tambah."""
        with self.s.lock:
            self.s._need()
            b = self.s.data_book()
            tech = b.tech(objects.split_key(key)[2]) if key.startswith("objek:Teknologi/") else None
            return dict(flows=[dict(name=f.name, kind=f.kind, unit=f.unit) for f in b.flows], processes=objects.processes(b), techs=[t.name for t in b.techs],
                        fuels=[f.name for f in b.fuels], limits={k: dict(help=v[0], needs=list(v[1])) for k, v in LIMIT_TYPES.items()}, sections=objects.SECTIONS, offers=objects.OFFERS,
                        bought=[f.name for f in b.flows if objects.bought(b, f.name)], money=b.money,
                        mixes={t.name: objects.mixes(b, t.name) for t in b.techs}, output=tech.output if tech else "", folders=b.folders, base=b.base_year,
                        co2e=b.co2e(), gases=list(GASES),
                        burned=list(dict.fromkeys(a.item if a.var == "pemakaian" else a.sub for cells in b.cells.values() for a in cells
                                                  if tech and a.kind == TECH and a.name == tech.name and a.var in ("pemakaian", "pilihan campuran"))))

    # ---- Basis data LCT (T3)
    def _lct(self, make):
        with self.s.lock:
            self.s._need()
            return make(self.s.data_book(), self.s.pustaka)

    def lct(self):
        return self._lct(lambda b, p: lct.daftar(b, p))

    def lct_rinci(self, kunci):
        return self._lct(lambda b, p: lct.rinci(b, p, kunci))

    def lct_banding(self, kunci):
        return self._lct(lambda b, p: lct.banding(b, p, kunci))

    def lct_formulir(self, kunci, isi=None):
        """Isian dialog penerapan, menurut pilihan yang sudah dibuat, beserta pratinjaunya."""
        def make(b, p):
            f = lct.formulir(b, p, kunci, isi or {}, self.dec, self.s.settings.lang)
            if f["kosong"]:
                return f
            try:
                return f | dict(pratinjau=lct.pratinjau(b, p, kunci, {x["id"]: x["nilai"] for x in f["isian"]}, self.dec, self.s.settings.lang), galat="")
            except (EditError, LctError, UnitError, SeriesError) as e:
                return f | dict(pratinjau=None, galat=e.args[0])
        return self._lct(make)

    def lct_terapkan(self, kunci, isi):
        p, t = self.s.pustaka.cari(kunci)
        o = lct.baca_isian(isi, self.dec, self.s.settings.lang)
        got = self.s.change(T("Terapkan LCT {0}", p.nama(t)), lambda b: terapkan(b, p, t["id"], o))
        return dict(kunci=objects.key("Teknologi", got.teknologi), teknologi=got.teknologi)

    def lct_simpan(self, isi, kunci=""):
        with self.s.lock:
            return dict(kunci=self.s.pustaka.simpan(isi, kunci, self.dec))

    def lct_hapus(self, kunci):
        with self.s.lock:
            self.s.pustaka.hapus(kunci)

    def lct_pasang(self):
        """Memakai berkas yang sudah dibaca: paket baru, atau tambahan dari Excel."""
        with self.s.lock:
            self.s.pustaka.pasang()

    def lct_lepas(self):
        with self.s.lock:
            self.s.pustaka.lepas()

    def lct_excel(self, path, contoh=False, overwrite=False, lang=""):
        with self.s.lock:
            isi, target, lang = [lct.CONTOH] if contoh else self.s.pustaka.isi, self.s._target(path, overwrite, ".xlsx"), self.s.settings.file_lang(lang)
        if not isi:
            raise EditError(T("Belum ada LCT tambahan untuk diekspor."))
        return dict(path=self.s._put(target, lambda: lct.tulis_excel(target, isi, lang)))

    def _lct_berkas(self, isi: bytes, name: str):
        """Paket data (.json) atau tambahan (.xlsx) yang dipilih di layar; baru dipakai setelah pengguna menyetujui."""
        p = self.s.pustaka
        if not name.lower().endswith(".xlsx"):
            return p.baca_paket(isi)
        folder = tempfile.mkdtemp(prefix="divo-")
        try:
            f = Path(folder) / "lct.xlsx"
            f.write_bytes(isi)
            got, tolak = lct.baca_excel(p.tambahan, f)
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        ada = {t["id"] for t in p.isi}
        p.tunggu = ("tambahan", got) if got else None
        return dict(jenis="tambahan", tambah=[t["nama"]["id"] for t in got if t["id"] not in ada], ubah=[t["nama"]["id"] for t in got if t["id"] in ada], salah=tolak)

    # ---- Daftar alat untuk gambar pabrik (T2)
    def alat(self):
        with self.s.lock:
            return alat.daftar(self.s.gudang)

    def alat_rinci(self, kunci):
        with self.s.lock:
            return alat.rinci(self.s.gudang, self.s.pustaka, kunci)

    def alat_ikon(self, svg):
        """Ikon SVG milik pengguna, sudah dibersihkan dari skrip dan tautan luar."""
        return dict(ikon=bersihkan(svg))

    def alat_simpan(self, isi, kunci=""):
        with self.s.lock:
            return dict(kunci=self.s.gudang.simpan(isi, kunci, self.dec))

    def alat_hapus(self, kunci):
        with self.s.lock:
            self.s.gudang.hapus(kunci)

    def alat_pasang(self):
        with self.s.lock:
            self.s.gudang.pasang()

    def alat_lepas(self):
        with self.s.lock:
            self.s.gudang.lepas()

    def alat_ekspor(self, path, overwrite=False):
        with self.s.lock:
            isi, target = self.s.gudang.berkas(), self.s._target(path, overwrite, ".json")
        return dict(path=self.s._put(target, lambda: target.write_text(json.dumps(isi, ensure_ascii=False, indent=1), "utf-8")))

    # ---- Gambar pabrik (PFD) dan letak kotak diagram
    def _hasil(self, scenario):
        b = self.s.data_book()
        scenario = scenario if b.scenario(scenario) else BASE
        run = self.s.part(self.s.result(scenario), self.s.data_plant())
        return b, scenario, run and analysis.model(run)

    def pfd(self, scenario=BASE, id="", year=None):
        with self.s.lock:
            self.s._need()
            b, scenario, m = self._hasil(scenario)
            return gambar.tampil(b, scenario, m, id, year) | dict(usang=m is not None and self.s.status(scenario) == "usang")

    def pfd_usul(self, scenario=BASE):
        """Susunan awal dari model. Letaknya dihitung layar, lalu dikirim lewat pfd_ubah."""
        with self.s.lock:
            self.s._need()
            b = self.s.data_book()
            return gambar.dari_model(b, scenario if b.scenario(scenario) else BASE)

    def pfd_neraca(self, scenario, id, year=None):
        with self.s.lock:
            self.s._need()
            return gambar.neraca_tabel(*self._hasil(scenario), id, year)

    def pfd_ubah(self, do, id="", **p):
        words = {"lembar baru": T("Lembar gambar baru"), "hapus lembar": T("Hapus lembar gambar"), "salin lembar": T("Salin lembar gambar"), "lembar": T("Ubah lembar gambar"), "tambah": T("Tambah alat"), "geser": T("Geser alat"),
                 "alat": T("Ubah alat"), "sambung": T("Sambungkan alat"), "garis": T("Ubah garis aliran"), "hapus": T("Hapus dari gambar"), "salin": T("Salin alat")}
        return dict(hasil=self.s.change(words.get(do, do), lambda b: gambar.edit(b, self.s.gudang, do, id, self.dec, **p), dict(gambar=id), looks=True))

    def letak(self, tampilan, isi=None):
        """Letak kotak yang digeser di diagram, RES, atau Sankey; None mengembalikan susunan bawaannya."""
        self.s.change(T("Geser kotak") if isi else T("Rapikan otomatis"), lambda b: gambar.letak(b, tampilan, isi), looks=True)

    # ---- Skenario
    def scenario(self, do, name="", **p):
        words = dict(tambah=T("Tambah skenario"), salin=T("Salin skenario"), nama=T("Ganti nama skenario"), hapus=T("Hapus skenario"), urut=T("Urutkan skenario"),
                     mode=T("Ubah mode"), periode=T("Ubah periode optimasi"), induk=T("Ubah induk"), gabungan=T("Ubah gabungan"), catatan=T("Ubah catatan"))
        return dict(name=self.s.change(J(" ", [words.get(do, do), name]), lambda b: objects.scenario(b, do, name, **p), dict(scenario=name)))

    def copy_result(self, scenario, name):
        return dict(name=self.s.copy_result(scenario, name))

    def compare(self, a, b, step=5):
        """Isi yang berbeda antara dua skenario, atau tumpang tindih bila keduanya sama."""
        with self.s.lock:
            self.s._need()
            book = self.s.book
            ys = table.shown_years(book, 10)
            def show(v, addr):
                """Dari satuan model ke satuan yang ditampilkan, misalnya pecahan ke persen."""
                k = 1.0
                if (addr.kind, addr.var) in SPEC and addr.kind != "Asumsi" and SPEC[addr.kind, addr.var].form != "pilihan":
                    try:
                        k = float(book.factor(addr, Value("tetap", 1.0, unit=table.hint(book, addr))))
                    except UnitError:
                        pass
                one = lambda x: table._clean(x / k) if isinstance(x, float) else x
                return {str(y): one(v[y]) for y in ys if y in v} if isinstance(v, dict) else one(v)
            rows = [dict(addr=list(r["addr"]), place=table.title(r["addr"]) if (r["addr"].kind, r["addr"].var) in SPEC else T("Mode hitung"), why=T(r["sebab"]),
                         a=show(r["a"], r["addr"]), b=show(r["b"], r["addr"]), unit=table.hint(book, r["addr"]) if (r["addr"].kind, r["addr"].var) in SPEC else "") for r in book.diff(a, b)]
            return dict(rows=rows, years=ys, overlaps=[dict(place=table.title(o["addr"]), addr=list(o["addr"]), sources=o["sumber"], used=o["dipakai"])
                                                       for s in dict.fromkeys((a, b)) if s != BASE and book.scenario(s).sources for o in book.overlaps(s) if not o["sama"]])

    # ---- Menghitung dan hasil
    def run(self, scenarios=None, force=False):
        return self.s.run(scenarios, force)

    def cancel(self):
        return dict(ok=self.s.cancel())

    def problems(self):
        return dict(problems=self.s.problems(), history=[h | dict(pesan=[m | dict(text=revive(m["text"])) for m in h["pesan"]]) for h in self.s.history[-300:]])

    def undo(self):
        return dict(did=self.s.undo())

    # ---- Set bahan bakar dan campuran biodiesel
    def fuel_set(self, name):
        if name not in SETS:
            raise EditError(T("Set bahan bakar itu tidak ada."))
        translate = english_fuel if self.s.settings.lang == "en" else lambda f: f
        self.s.change(T("Pakai set bahan bakar"), lambda b: setattr(b, "fuels", switch(b.fuels, name, {f.fuel for f in b.flows}, translate)), dict(branch="acuan"))

    def fuel_blend(self, percent, base):
        wrong = T("Persen campuran harus lebih dari 0 dan paling banyak 100.")
        try:
            p = table.number(percent, self.dec)
        except SeriesError:
            raise EditError(wrong) from None

        def do(b):
            dasar = next((f for f in b.fuels if f.name == base), None)
            if dasar is None:
                raise EditError(T("Pilih solar dasarnya dari daftar."))
            if dasar.heat is None or dasar.ef_fossil is None:
                raise EditError(T("'{0}' belum punya nilai kalor dan faktor emisi.", base))
            try:
                f = blend(p, dasar, next((x for x in b.fuels if x.name == "Biodiesel"), None))
            except ValueError:
                raise EditError(wrong) from None
            if self.s.settings.lang == "en":
                f.name = f"Biodiesel blend B{p:g}"
                f.source = english_fuel(copy(f)).source
            if any(x.name == f.name for x in b.fuels):
                raise EditError(T("'{0}' sudah ada di daftar.", f.name))
            b.fuels.append(f)
            return f.name
        return dict(name=self.s.change(T("Tambah campuran biodiesel"), do, dict(branch="acuan")))

    def redo(self):
        return dict(did=self.s.redo())

    # ---- Analisis, dasbor, ekspor, dan laporan
    def view(self, what="grafik", choice=None):
        return dict(result=self.s.view(what, **(choice or {})))

    def slide_items(self, scenario=None):
        return self.s.slide_items(scenario)

    def slide(self, scenario, values=None, year=None):
        return self.s.slide(scenario, values, year)

    def slide_save(self, scenario, values=None):
        return self.s.slide_save(scenario, values)

    def sens_items(self, scenario=None, reference=None):
        return self.s.sens_items(scenario, reference)

    def sens_start(self, scenario, reference, mode="tornado", items=None, x=None, y=None, nx=5, ny=5, runs=None, seed=None):
        return self.s.sens_start(scenario=scenario, reference=reference, mode=mode, items=items or [], x=x, y=y, nx=nx, ny=ny, runs=runs, seed=seed)

    def sens_stop(self):
        return dict(ok=self.s.sens_stop())

    def sens_state(self):
        return self.s.sens_state()

    def sens_save(self, path, overwrite=False, lang=""):
        return dict(path=self.s.sens_save(path, overwrite, lang))

    def keuangan(self, skenario=None, acuan=None):
        return self.s.keuangan(skenario, acuan)

    def keu_simpan(self, isi):
        self.s.keu_simpan(isi)

    def keu_biaya_modal(self):
        return self.s.keu_biaya_modal()

    def keu_ekspor(self, path, overwrite=False, lang=""):
        return dict(path=self.s.keu_ekspor(path, overwrite, lang))

    def diagram(self, scenario=BASE, what="proses", year=None, detail="proses"):
        """Tampilan Proses, atau RES bila `what` "res"."""
        with self.s.lock:
            self.s._need()
            b = self.s.data_book()
            scenario = scenario if b.scenario(scenario) else BASE
            if what != "res":
                return board.diagram(b, scenario) | dict(letak={k[7:]: v for k, v in b.layouts.items() if k.startswith("proses:")})
            run = self.s.part(self.s.result(scenario), self.s.data_plant())
            return res.build(b, scenario, board.connections(b, scenario), run, year, detail) | dict(usang=run is not None and self.s.status(scenario) == "usang")

    def board(self, do, i=None, **p):
        words = dict(tambah=T("Tambah ke dasbor"), ubah=T("Ubah dasbor"), pindah=T("Susun dasbor"), salin=T("Salin gambar dasbor"), hapus=T("Hapus dari dasbor"))
        return dict(i=self.s.change(words.get(do, do), lambda b: board.edit(b, do, i, **p)))

    def variable(self, do, name="", **p):
        return dict(name=self.s.change(T({"tambah": "Tambah variabel {0}", "ubah": "Ubah variabel {0}", "hapus": "Hapus variabel {0}"}.get(do, "Ubah variabel {0}"), p.get("new") or name), lambda b: board.variable(b, do, name, **p)))

    # ---- Rumus (Expression)
    def fx_list(self):
        return fx.functions()

    def fx_names(self, scenario, id):
        with self.s.lock:
            self.s._need()
            a = table.to_addr(id)
            b = self.s.data_book()
            if reason := View(b, scenario).misplaced(a):       # cabangnya baru saja dihapus
                raise EditError(reason)
            return fx.options(b, scenario, a, self.s.settings.lang)

    def fx_try(self, scenario, id, text):
        """Pratinjau rumus yang belum disimpan. Proyek tidak berubah."""
        with self.s.lock:
            self.s._need()
            self.s.links_here()
            a = table.to_addr(id)
            b = self.s.data_book()
            return dict(coba=practice.attempt(b, scenario, a, text), sekarang=fx.now(b, scenario, a))

    def fx_practice(self, text, cell="latihan"):
        """Kotak latihan di panduan: proyek kecil di memori, bukan proyek pengguna."""
        return dict(coba=practice.run(text, cell if cell in practice.cells() else "latihan", self.s.settings.lang))

    def excel_links(self):
        with self.s.lock:
            self.s._need()
            return dict(tautan=fx.excel(self.s.book))

    def excel_refresh(self):
        got = []
        self.s.change(T("Perbarui dari Excel"), lambda b: got.extend(links.refresh(b)))
        return dict(hasil=[dict(berkas=f, rentang=r, waktu=w, pesan=p) for f, r, w, p in got])

    def names(self):
        """Nama yang bisa dipakai di rumus variabel sendiri."""
        with self.s.lock:
            self.s._need()
            own = {v.name for v in self.s.book.variables}
            return dict(names=[[n if n in own else result_name(n, self.s.settings.lang), Unit(u) if u else u] for n, u in variables.names(self.s.book).items()])

    def calibrate(self, do, name="", value="", scenario=""):
        rows = [] if do == "statistik" else self.s.view("kalibrasi", scenario=scenario).get("data", {}).get("baris", [])
        words = dict(statistik=T("Isi statistik"), terapkan=T("Terapkan faktor kalibrasi"), lepas=T("Lepas faktor kalibrasi"))
        self.s.change(J(" ", [x for x in (words.get(do, do), name) if x]), self.s.on_plant(lambda b: board.calibrate(b, do, rows, self.dec, name, value)), dict(scenario=scenario))

    def save_view(self, path, what, choice=None, title="", overwrite=False, lang=""):
        return dict(path=self.s.save_view(path, overwrite, what, choice or {}, title, lang))

    def save_image(self, path, data, overwrite=False):
        return dict(path=self.s.save_image(path, overwrite, data))

    def open_file(self, path):
        """Membuka berkas yang baru saja ditulis Divo, dengan aplikasi bawaannya."""
        if path not in self.s.made or not Path(path).is_file():
            raise EditError(T("Berkas itu tidak ditemukan."))
        if hasattr(os, "startfile") and not os.environ.get("DIVO_TANPA_DIALOG"):
            os.startfile(path)

    def catalog(self):
        return self.s.catalog()

    def extract(self, **c):
        got = self.s.extract(**c)
        got["tables"][0]["rows"] = got["tables"][0]["rows"][:self._PREVIEW if not c.get("full") else None]
        return got

    _PREVIEW = 200

    def copy_extract(self, **c):
        """Semua baris, untuk disalin ke papan klip."""
        return self.s.extract(**c)

    def save_extract(self, path, overwrite=False, lang="", **c):
        return dict(path=self.s.save_extract(path, overwrite, lang, **c))

    def sections(self):
        return dict(sections=[[k, v] for k, v in report.SECTIONS.items()], printer=bool(report.browsers()))

    def report(self, path, overwrite=False, title="", author="", scenarios=(), sections=None, lang=""):
        """F-05: satu perintah menghasilkan PDF dan Word."""
        lang = self.s.settings.file_lang(lang)
        pdf = self.s._target(path, True, ".pdf")
        word = pdf.with_suffix(".docx")
        if not overwrite and (old := next((p for p in (word, pdf) if p.exists()), None)):
            raise FileExistsError(old)
        blocks, key = self.s.compose(title, author, scenarios, sections), secrets.token_urlsafe(12)
        name = self.s.book.name
        footer = walk(J(", ", [x for x in (name, low(objects.label(self.s.book)), T("dibuat dengan Divo {0}", __version__)) if x]), lang, self.dec)
        self._reports[key] = dict(blocks=walk(blocks, lang, self.dec), dec=self.dec, images=None, footer=footer, lang=lang)
        try:
            pdf.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="divo-") as t:       # keduanya jadi dulu, baru ditulis ke tempat pengguna
                a, b = Path(t) / "a.pdf", Path(t) / "b.docx"
                report.render(f"{self.base}laporan.html?k={self.token}&id={key}", a)
                got = self._reports[key]["images"]
                if got is None:
                    raise FileError(T("Grafik untuk laporan tidak selesai digambar. Coba sekali lagi."))
                report.docx(b, self._reports[key]["blocks"], report.decode(got), self.dec, footer, lang)
                for src, to in ((a, pdf), (b, word)):
                    self.s._put(to, lambda: shutil.copyfile(src, to))
        finally:
            self._reports.pop(key, None)
        return dict(pdf=str(pdf), word=str(word))

    def year_notes(self, notes=None):
        return self.s.year_notes(notes)

    def pptx(self, path, overwrite=False, title="", author="", scenarios=(), sections=None, lang=""):
        """D5-1: isi yang sama dengan laporan, sebagai salindia dengan grafik yang bisa diedit."""
        return self._deck(path, overwrite, lang, lambda: self.s.compose(title, author, scenarios, sections))

    def pptx_view(self, path, what, choice=None, title="", overwrite=False, lang=""):
        def blocks():
            v = self.s.view(what, **(choice or {}))
            if v["empty"]:
                raise EditError(views.needs_plant() if v.get("pilih") else T("Belum ada hasil untuk diekspor."))
            v = v | dict(title=title or v["title"], sub="" if title and v["sub"].lower() in title.lower() else v["sub"])
            return [dict(t="gambar", view=v, kind=(choice or {}).get("kind", ""), tables=[report.brief(t) for t in v["tables"]], notes=v["notes"])]
        return self._deck(path, overwrite, lang, blocks)

    def _deck(self, path, overwrite, lang, compose):
        lang = self.s.settings.file_lang(lang)
        target = self.s._target(path, overwrite, ".pptx")
        blocks = compose()
        name = self.s.book.name
        footer = walk(J(", ", [x for x in (name, low(objects.label(self.s.book)), T("dibuat dengan Divo {0}", __version__)) if x]), lang, self.dec)
        blocks = walk(blocks, lang, self.dec)
        return dict(path=self.s._put(target, lambda: pptx.write(target, blocks, footer, lang, self.dec)))

    def report_page(self, id):
        x = self._reports.get(id)
        if x is None:
            raise EditError(T("Laporan ini sudah selesai dibuat."))
        return dict(blocks=x["blocks"], dec=x["dec"], footer=x["footer"], bahasa=x["lang"])

    def report_images(self, id, images):
        if id in self._reports:
            self._reports[id]["images"] = images


ALLOWED = {n for n in vars(Api) if not n.startswith("_") and n not in ("dec", "told")}
LIGHT = {"fx_list", "fx_names", "fx_try", "fx_practice", "excel_links", "lct", "lct_rinci", "lct_banding", "lct_formulir", "lct_upload", "lct_excel", "alat", "alat_rinci", "alat_ikon", "alat_upload", "alat_ekspor", "pfd", "pfd_usul", "pfd_neraca", "trouble", "notice", "versions", "compare_versions", "ping", "table", "stock", "problem", "chart", "find", "options", "compare", "problems", "files", "dialog", "view", "diagram", "names", "save_view", "save_image", "catalog", "extract", "copy_extract",
         "save_extract", "sections", "report", "open_file", "report_page", "report_images",
         "pptx", "pptx_view", "sens_items", "sens_start", "sens_stop", "sens_state", "sens_save", "slide_items", "slide", "keuangan", "keu_ekspor"}      # tidak mengubah apa pun, jadi tidak perlu mengirim seluruh keadaan


def native_dialog(mode, name, kinds, session) -> str | None:
    """Jendela berkas milik Windows. None bila tidak tersedia; layar lalu memakai kotak isian biasa."""
    if os.environ.get("DIVO_TANPA_DIALOG"):
        return None
    folder = session.path.parent if session.path else projects_folder()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        got = subprocess.run([sys.executable, "-X", "utf8", "-c", _DIALOG, mode, str(folder), name, kinds, say(_KINDS[kinds], session.settings.lang)], capture_output=True, text=True, encoding="utf-8",
                             timeout=1800, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return None
    return got.stdout.strip() if got.returncode == 0 else None


_KINDS = dict(divo=T("Proyek Divo"), excel=T("Excel atau CSV"), png=T("Gambar PNG"), svg=T("Gambar SVG"), laporan=T("Laporan PDF"), pptx=T("Presentasi PowerPoint"), json=T("Berkas JSON"))
_DIALOG = """
import sys, tkinter
from tkinter import filedialog
mode, folder, name, kinds = sys.argv[1:5]
types = [(sys.argv[5], {'divo': '*.divo', 'excel': '*.xlsx *.csv', 'laporan': '*.pdf'}.get(kinds, '*.' + kinds))]
try:
    import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception: pass
root = tkinter.Tk(); root.withdraw(); root.attributes('-topmost', True); root.update()
opt = dict(parent=root, initialdir=folder, filetypes=types)
if mode == 'simpan':
    print(filedialog.asksaveasfilename(initialfile=name, defaultextension={'divo': '.divo', 'excel': '.xlsx', 'laporan': '.pdf'}.get(kinds, '.' + kinds), **opt))
else:
    print(filedialog.askopenfilename(**opt))
"""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "Divo"
    sys_version = ""

    def log_message(self, *a):
        pass

    def _send(self, code, body: bytes, kind="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, data):
        self._send(code, json.dumps(self.server.api.told(data), ensure_ascii=False).encode())

    def _trusted(self) -> bool:
        """Hanya alamat lokal; menolak situs yang menyamar lewat nama domain."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        return host in ("127.0.0.1", "localhost")

    def do_GET(self):
        url = urlsplit(self.path)
        if not self._trusted():
            return self._json(403, dict(error=T("Ditolak.")))
        if url.path in ("/", "/laporan.html"):
            if not secrets.compare_digest(parse_qs(url.query).get("k", [""])[0], self.server.token):
                return self._send(403, ("<!DOCTYPE html><meta charset=utf-8><p>" + say(T("Buka Divo lewat ikon atau berkas 'Buka Divo'."), self.server.session.settings.lang) + "</p>").encode(), TYPES[".html"])
            page = (WEB / ("index.html" if url.path == "/" else "laporan.html")).read_text("utf-8").replace("{{kunci}}", self.server.token).replace("{{versi}}", __version__).replace("{{nama}}", APP).replace("{{bahasa}}", self.server.session.settings.lang)
            return self._send(200, page.encode(), TYPES[".html"])
        file = WEB / unquote(url.path.lstrip("/"))
        if file.parent != WEB or file.suffix not in TYPES or file.suffix == ".html" or not file.is_file():
            return self._json(404, dict(error=T("Tidak ada.")))
        self._send(200, file.read_bytes(), TYPES[file.suffix])

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        url, app = urlsplit(self.path), self.server
        if url.path == "/tutup":                         # dikirim browser saat jendela ditutup; tidak bisa membawa kepala khusus
            key = self.rfile.read(min(size, 200)).decode("utf-8", "replace")
            if self._trusted() and secrets.compare_digest(key, app.token):
                app.bye = time.monotonic()
            return self._json(200, {})
        if not self._trusted() or not secrets.compare_digest(self.headers.get("X-Divo") or "", app.token):
            self.rfile.read(min(size, 1_000_000))        # dibaca dulu; bila tidak, Windows memutus sambungan sebelum jawabannya sampai
            self.close_connection = True
            return self._json(403, dict(error=T("Ditolak.")))
        if size > 200_000_000:
            self.close_connection = True
            return self._json(413, dict(error=T("Berkas terlalu besar.")))
        body = self.rfile.read(size)
        app.seen, app.bye = time.monotonic(), None
        name = url.path.removeprefix("/api/")
        try:
            if name == "import":
                got = self._import(body)
            elif name == "lct_upload":
                with app.session.lock:
                    got = app.api._lct_berkas(body, unquote(self.headers.get("X-Nama") or ""))
            elif name == "alat_upload":
                with app.session.lock:
                    got = app.session.gudang.baca_berkas(body)
            elif name in ALLOWED:
                got = getattr(app.api, name)(**json.loads(body or b"{}")) or {}
            else:
                return self._json(404, dict(error=T("Perintah tidak dikenal.")))
            self._json(200, got if name in LIGHT else got | dict(state=app.session.state()))
        except FileExistsError as e:
            self._json(409, dict(exists=str(e), error=T("'{0}' sudah ada.", Path(str(e)).name)))
        except ChangedError as e:
            self._json(409, dict(changed=True, error=str(e)))
        except (EditError, FileError, SheetError, DataError, LctError, AlatError) as e:
            self._json(400, dict(error=str(e)) | (dict(at=list(e.at)) if getattr(e, "at", None) else {}))
        except (BrokenPipeError, ConnectionError):
            pass
        except Exception as e:
            traceback.print_exc()
            _log_error()
            self._json(500, dict(error=T("Ada kesalahan di Divo ({0}). Pekerjaan Anda tetap aman; rinciannya dicatat di {1}.", type(e).__name__, home() / 'kesalahan.txt')))

    def _import(self, body):
        """Berkas yang dipilih di layar ditulis sementara, dibaca, lalu dihapus."""
        name = unquote(self.headers.get("X-Nama") or "impor.xlsx")
        folder = tempfile.mkdtemp(prefix="divo-")
        try:
            p = Path(folder) / ("impor" + (".csv" if name.lower().endswith(".csv") else ".xlsx"))
            p.write_bytes(body)
            return dict(preview=self.server.session.read_import(p, name))
        finally:
            shutil.rmtree(folder, ignore_errors=True)


def _log_error():
    _write_error(traceback.format_exc())


def _write_error(text):
    p = home() / "kesalahan.txt"
    if p.exists() and p.stat().st_size > 500_000:
        p.unlink()
    with p.open("a", encoding="utf-8") as f:
        f.write(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} Divo {__version__}\n{text}\n")


class App(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, port=0, token=None):
        super().__init__(("127.0.0.1", port), Handler)
        self.token = token or secrets.token_urlsafe(24)
        self.session = Session()
        self.api = Api(self.session)
        self.seen, self.bye = time.monotonic(), None
        self.api.base, self.api.token = f"http://127.0.0.1:{self.server_address[1]}/", self.token
        self.url = f"{self.api.base}?k={self.token}"

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)

    def watch(self):
        """Menutup aplikasi setelah jendelanya ditutup. Pekerjaan yang belum disimpan sudah punya salinan pemulihan."""
        while True:
            time.sleep(1)
            now = time.monotonic()
            if (self.bye and now - self.bye > GRACE) or now - self.seen > QUIET:
                self.finish()
                return

    def finish(self):
        self.session.cancel()
        self.session.stopped.set()
        self.session.autosave()
        self.shutdown()


# ---- Membuka aplikasi -------------------------------------------------------

def _running() -> str | None:
    """Alamat Divo yang sudah terbuka, supaya tidak berjalan dua kali."""
    try:
        x = json.loads((home() / "berjalan.json").read_text("utf-8"))
        req = Request(x["url"].split("?")[0] + "api/ping", b"{}", {"X-Divo": x["token"], "Content-Type": "application/json"})
        with urlopen(req, timeout=2) as r:
            return x["url"] if r.status == 200 else None
    except (OSError, ValueError, KeyError):
        return None


def _hand_over(url, path) -> None:
    """Berkas yang diklik ganda dibuka di Divo yang sudah berjalan. Pekerjaan yang belum disimpan di sana tidak diganggu."""
    def ask(name, **args):
        head = {"X-Divo": url.split("k=")[-1], "Content-Type": "application/json"}
        with urlopen(Request(url.split("?")[0] + "api/" + name, json.dumps(args).encode(), head), timeout=30) as r:
            return json.loads(r.read())
    try:
        now = ask("state")["state"]
        if now["open"] and now["dirty"]:
            ask("notice", text=T("'{0}' belum dibuka karena '{1}' masih berisi perubahan yang belum disimpan. Simpan dulu, lalu buka lewat menu Berkas.", Path(path).name, now['name']))
        else:
            ask("open", path=str(Path(path).resolve()))
    except (OSError, ValueError, KeyError) as e:
        try:
            ask("notice", text=T("'{0}' tidak bisa dibuka: {1}", Path(path).name, json.loads(e.read())['error'] if hasattr(e, 'read') else e))
        except (OSError, ValueError, KeyError):
            pass


def window(url) -> None:
    """Jendela tanpa bilah alamat bila Edge atau Chrome ada; selain itu tab browser biasa."""
    for exe in report.browsers():
        try:
            subprocess.Popen([exe, f"--app={url}", "--window-size=1360,860"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            continue
    webbrowser.open(url)


def launch(path=None, show=True, port=0) -> int:
    """Membuka Divo dan menunggu sampai jendelanya ditutup."""
    old = _running()
    if old:
        if path:
            _hand_over(old, path)
        if show:
            window(old)
        print(T("Divo sudah terbuka."))
        return 0
    app = App(port)
    mark = home() / "berjalan.json"
    mark.write_text(json.dumps(dict(url=app.url, token=app.token, pid=os.getpid())), "utf-8")
    if path:
        try:
            app.session.open(path)
        except FileError as e:
            app.session.notice = str(e)
    if show:
        window(app.url)
    else:
        print(app.url, flush=True)
    threading.Thread(target=app.watch, daemon=True).start()
    try:
        app.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        app.session.stopped.set()
        app.session.autosave()
    finally:
        mark.unlink(missing_ok=True)
    return 0
