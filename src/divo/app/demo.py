"""Demo web (P-01, P-02): layar dan mesin yang sama, tetapi Python-nya berjalan di dalam browser pengunjung.

Tidak ada server yang menerima data. Proyek hanya ada di ingatan tab itu dan hilang saat tab ditutup. Membuka,
menyimpan, mengimpor, dan mengekspor berkas dimatikan.
"""
from __future__ import annotations

import asyncio
import json
import threading
import time

from ..bahasa import T
from .. import links, store
from ..alat import AlatError
from ..lct import LctError
from ..model import DataError
from . import sensi, worker
from .objects import EditError
from .server import ALLOWED, LIGHT, Api
from .session import SETTINGS, Session, Settings

BLOCKED = {"open", "save", "files", "dialog", "recover", "discard", "forget", "export", "apply_import", "import", "save_view", "save_image",
           "save_extract", "sens_save", "report", "report_page", "report_images", "open_file", "lct_upload", "lct_excel", "lct_pasang", "excel_refresh", "alat_upload", "alat_ekspor", "alat_pasang", "keu_ekspor", "pptx", "pptx_view"}
SAYS = T("Demo web tidak membuka atau menyimpan berkas. Pasang aplikasi Divo untuk itu.")


class DemoSettings(Settings):
    def __init__(self):
        self.path, self.data = None, json.loads(json.dumps(SETTINGS))

    def set(self, **new):
        self.data |= {k: v for k, v in new.items() if k in SETTINGS and type(v) is type(SETTINGS[k])}


class _Nothing:
    def kill(self):
        pass


class DemoSession(Session):
    """Seperti `Session`, tanpa berkas, tanpa utas, dan tanpa proses lain."""

    def __init__(self):
        self.lock = threading.RLock()
        self.settings, self.job, self.notice, self.rev, self.made, self._pustaka, self._gudang = DemoSettings(), None, "", 0, set(), None, None
        self.sens = None
        self._drop()

    def links_here(self):
        links.FOLDER.set(False)

    def _folder_data(self, name):
        return None                                      # tambahan LCT dan alat hanya ada di ingatan

    def _forget_recovery(self):
        self.dirty_since = None

    def autosave(self):
        return False

    def recoverable(self):
        return []

    def dirty(self):
        return False                                     # tidak ada yang bisa disimpan, jadi tidak perlu ditanyakan

    def state(self):
        return super().state() | dict(demo=True)

    def run(self, scenarios=None, force=False):
        self._need()
        if self.job and self.job["aktif"]:
            raise EditError(T("Perhitungan masih berjalan."))
        todo = [s for s in self.scenarios() if (not scenarios or s in scenarios) and (force or self.status(s) != "terkini")]
        if not todo:
            return dict(jumlah=0)
        b = store.clone(self.book)
        self.job = dict(aktif=True, proses=_Nothing(), batal=False, project=self.id, mulai=time.monotonic(), tahun=[b.base_year, b.end_year],
                        skenario=[dict(nama=s, mode=b.mode(s), status="menunggu", tahun=None) for s in todo])
        self.rev += 1
        return dict(jumlah=len(todo), kerja=(b, todo))

    def sens_start(self, **how):
        job, steps = self._sens_prepare(**how)
        return dict(dari=job["dari"], kerja=(job, steps))

    async def sens_work(self, job, steps):
        """Satu hitungan setiap kali, supaya layar bisa bertanya dan tombol Hentikan didengar di antaranya."""
        while True:
            await asyncio.sleep(0.01)
            if not sensi.step(job, steps):
                return

    async def work(self, book, todo):
        """Satu skenario setiap kali, supaya layar bisa bertanya dan tombol Hentikan didengar di antaranya."""
        job = self.job
        for s in todo:
            await asyncio.sleep(0.01)
            if job["batal"] or job["project"] != self.id:
                break
            worker.work(book, s, lambda **x: self._heard(job, x))
        for s in job["skenario"]:
            if s["status"] in ("menunggu", "berjalan"):
                s["status"] = "dibatalkan"
                if job["project"] == self.id:
                    self._log(s, 0.0, [])
        job["aktif"] = False
        self.rev += 1


class Demo:
    """Pengganti server: menerima nama perintah dan JSON, mengembalikan (kode, JSON)."""

    def __init__(self, example="semen"):
        self.session = DemoSession()
        self.api = Api(self.session)
        self.tasks = set()
        if example:
            self.session.example(example)

    def call(self, name: str, body: str) -> str:
        code, got = self._call(name, body)
        return json.dumps(dict(status=code, data=self.api.told(got)), ensure_ascii=False)

    def _call(self, name, body):
        if name in BLOCKED:
            return 400, dict(error=SAYS)
        if name not in ALLOWED:
            return 404, dict(error=T("Perintah tidak dikenal."))
        try:
            got = getattr(self.api, name)(**json.loads(body or "{}")) or {}
            if "kerja" in got:
                work = self.session.sens_work if name == "sens_start" else self.session.work
                task = asyncio.ensure_future(work(*got.pop("kerja")))
                self.tasks.add(task)
                task.add_done_callback(self.tasks.discard)
            return 200, got if name in LIGHT else got | dict(state=self.session.state())
        except (EditError, DataError, LctError, AlatError) as e:
            return 400, dict(error=str(e)) | (dict(at=list(e.at)) if getattr(e, "at", None) else {})
        except Exception as e:
            import traceback
            traceback.print_exc()
            return 500, dict(error=T("Ada kesalahan di demo ({0}). Muat ulang halaman untuk memulai lagi.", type(e).__name__))