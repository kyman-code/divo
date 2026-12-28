"""Gambar pabrik (PFD) untuk contoh semen. Alirannya sebagian besar diambil dari hasil hitungan.

Udara dan gas buang tidak ada di model, jadi ditulis sebagai rasio per ton klinker. ILUSTRASI: rasionya dipilih supaya neraca massa
kiln kering dengan pemanas awal dan prakalsiner tertutup, bukan hasil pengukuran.
"""
from copy import deepcopy

from .alat import bawaan
from .bahasa import code
from .book import Book
from .example import ADD, BIO, CEMENT, CLINKER, COAL, GRID, HEAT, STONE, WHR
from .pfd import lembar_baru

KILN, MILL = "Kiln", "Penggilingan"


def salinan(p, id_) -> dict:
    """Yang disimpan di proyek dari satu alat: cukup untuk menggambarnya tanpa paketnya."""
    a = p.alat[id_]
    return dict(nama=dict(a["nama"]), jenis=a["jenis"], ikon=p.ikon(a), masuk=[code(x) for x in a["masuk"]], keluar=[code(x) for x in a["keluar"]])


def _dari(dari, nama, arah, aliran=""):
    return dict(dari=dari, nama=nama, arah=arah, aliran=aliran)


def cement_pfd(b: Book) -> Book:
    s = lembar_baru("l1", "Pabrik semen", "semen")
    p = bawaan()
    pakai, buat, beli, jual = (lambda f, n=KILN: _dari("proses", n, "pakai", f)), (lambda f, n=KILN: _dari("proses", n, "hasil", f)), (lambda f: _dari("pasar", "", "beli", f)), (lambda f: _dari("pasar", "", "jual", f))
    klinker = buat(CLINKER)

    def alat(id_, jenis, nama, x, y, taut=None, **lain):
        b.alat.setdefault(f"divo:{jenis}", salinan(p, jenis))
        s["alat"].append(dict(id=id_, alat=f"divo:{jenis}", nama=nama, x=24 + 212 * x, y=24 + 168 * y, taut=taut and dict(dari=taut[0], nama=taut[1])) | lain)

    def garis(a, c, nama, massa=None, energi=None):
        s["garis"].append(dict(id=f"g{len(s['garis']) + 1}", a=a, b=c, nama=nama, massa=massa or {}, energi=energi or {}))

    def h(x, bagian=100.0):
        return dict(cara="hasil", aliran=deepcopy(x), bagian=bagian)

    def r(v):
        return dict(cara="rasio", aliran=deepcopy(klinker), nilai=v)

    alat("tambang", "sumber", "Tambang", 0, 1)
    alat("pecah", "penghancur", "Pemecah batu", 0, 2)
    alat("baku", "vrm", "Penggiling bahan baku", 1, 2)
    alat("silo", "silo", "Silo tepung baku", 1, 1)
    alat("menara", "kalsinator", "Pemanas awal dan kalsinator", 2, 1, lewati=["energi"])      # panas reaksinya tidak digambar
    alat("kiln", "kiln", "Kiln", 3, 1, ("proses", KILN), lewati=["energi"])
    alat("dingin", "pendingin-klinker", "Pendingin klinker", 4, 1)
    alat("klinker", "silo", "Silo klinker", 4, 2)
    alat("semen", "ball-mill", "Penggiling semen", 4, 3, ("proses", MILL))
    alat("jual", "tujuan", "Semen dijual", 3, 3)
    alat("tambahan", "sumber", "Bahan tambahan", 5, 3)
    alat("batubara", "sumber", "Batu bara", 4, 0)
    alat("giling", "penggiling-batu-bara", "Penggiling batu bara", 3, 0)
    alat("bio", "sumber", "Biomassa", 1, 0)
    alat("whr", "boiler-panas-buang", "Pembangkit panas buang", 2, 2, ("teknologi", WHR), rugi_energi=70.0)
    alat("filter", "filter-kain", "Filter kain", 1, 3)
    alat("cerobong", "cerobong", "Cerobong", 0, 3)
    alat("pln", "sumber", "Listrik PLN", 2, 4)
    alat("panel", "trafo", "Panel listrik", 2, 3)
    alat("udara", "sumber", "Udara", 5, 1)

    garis("tambang", "pecah", "Batu kapur", h(pakai(STONE)))
    garis("pecah", "baku", "Batu pecah", h(pakai(STONE)))
    garis("baku", "silo", "Tepung baku", h(pakai(STONE)))
    garis("silo", "menara", "Tepung baku", h(pakai(STONE)))
    garis("batubara", "giling", "Batu bara", h(pakai(COAL)), h(pakai(COAL)))
    garis("giling", "menara", "Ke kalsinator", h(pakai(COAL), 60.0), h(pakai(COAL), 60.0))
    garis("giling", "kiln", "Ke pembakar kiln", h(pakai(COAL), 40.0), h(pakai(COAL), 40.0))
    garis("bio", "menara", "Biomassa", h(pakai(BIO)), h(pakai(BIO)))
    garis("menara", "kiln", "Tepung panas", r(1.07))
    garis("kiln", "menara", "Gas kiln", r(0.53))
    garis("kiln", "dingin", "Klinker panas", h(klinker))
    garis("udara", "dingin", "Udara pendingin", r(1.80))
    garis("dingin", "kiln", "Udara sekunder", r(0.40))
    garis("dingin", "menara", "Udara tersier", r(0.90))
    garis("dingin", "klinker", "Klinker", h(klinker))
    garis("dingin", "whr", "Udara buang", r(0.50))
    garis("menara", "whr", "Gas buang", r(2.00), h(_dari("teknologi", WHR, "pakai", HEAT)))
    garis("whr", "baku", "Gas pengering", r(2.50))
    garis("baku", "filter", "Gas berdebu", r(2.50))
    garis("filter", "cerobong", "Gas bersih", r(2.50))
    garis("klinker", "semen", "Klinker", h(pakai(CLINKER, MILL)))
    garis("tambahan", "semen", "Bahan tambahan", h(pakai(ADD, MILL)))
    garis("semen", "jual", "Semen", h(jual(CEMENT)))
    garis("whr", "panel", "Listrik sendiri", None, h(_dari("teknologi", WHR, "hasil", GRID)))
    garis("pln", "panel", "Listrik dibeli", None, h(beli(GRID)))
    garis("panel", "kiln", "Listrik lini kiln", None, h(pakai(GRID)))
    garis("panel", "semen", "Listrik penggilingan", None, h(pakai(GRID, MILL)))
    b.pfd.append(s)
    return b
