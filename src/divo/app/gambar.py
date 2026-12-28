"""Menyunting gambar pabrik (PFD) dan letak kotak diagram (T2-6 sampai T2-9, T8-1, T8-2).

Semua perubahan lewat `Session.change`, jadi bisa diurungkan. Isinya hanya tampilan: tidak ada yang sampai ke solver.
"""
from __future__ import annotations

import math
import re
from copy import deepcopy

from .. import pfd
from ..alat import UMUM, ikon_aman
from ..bahasa import T, Unit, code
from ..book import BASE, Book
from ..schema import FLOW, SUPPLIER, TECH, Addr
from ..series import SeriesError
from . import board, objects, table
from .objects import EditError, clean_name

JAUH = 100_000                          # batas letak, supaya berkas yang rusak tidak membuat kanvas raksasa
PALING_BANYAK = 400                     # alat dalam satu lembar


# ---- Letak kotak di diagram, RES, dan Sankey ----------------------------------

def _titik(p) -> list:
    x, y = p
    if not all(isinstance(v, (int, float)) and math.isfinite(v) and abs(v) <= JAUH for v in (x, y)):
        raise EditError(T("Letak itu di luar kanvas."))
    return [round(x, 4) if abs(x) <= 4 else round(x), round(y, 4) if abs(y) <= 4 else round(y)]


def letak(b: Book, tampilan: str, isi=None) -> None:
    """Menyimpan letak kotak satu tampilan; None mengembalikan susunan bawaannya."""
    if not re.fullmatch(r"(proses|res|sankey)(:\w+){1,2}", str(tampilan)):
        raise EditError(T("Tampilan itu tidak dikenal."))
    if isi is None:
        b.layouts.pop(tampilan, None)
    else:
        b.layouts[tampilan] = b.layouts.get(tampilan, {}) | {str(k): _titik(v) for k, v in isi.items()}


KOTAK = {FLOW: ("f:", "beli:", "aliran:", "minta:"), TECH: ("t:",), SUPPLIER: ("s:", "pemasok:"), objects.PROCESS: ("p:", "proses:")}


def renamed(b: Book, kind: str, old: str, new: str) -> None:
    """Letak kotak dan acuan di gambar mengikuti nama baru."""
    for view, got in b.layouts.items():
        ids = KOTAK.get(kind, ())
        if view.startswith("sankey") and view.endswith(":teknologi"):          # di sini kotak "proses:" berisi nama teknologi
            ids = {TECH: ("t:", "proses:"), objects.PROCESS: ()}.get(kind, ids)
        b.layouts[view] = {next((i + new for i in ids if k == i + old), k): v for k, v in got.items()}
    if jenis := {FLOW: "aliran", TECH: "teknologi", objects.PROCESS: "proses"}.get(kind):
        pfd.ganti_nama(b, jenis, old, new)


# ---- Lembar gambar pabrik -------------------------------------------------------

def lembar(b: Book, id_) -> dict:
    s = next((s for s in b.pfd if s["id"] == id_), None)
    if s is None:
        raise EditError(T("Lembar itu sudah tidak ada."))
    return s


def _isi(xs, id_) -> dict:
    x = next((x for x in xs if x["id"] == id_), None)
    if x is None:
        raise EditError(T("Alat atau garis itu sudah tidak ada."))
    return x


def _baru(xs, awalan) -> str:
    n = max((int(m[1]) for x in xs if (m := re.fullmatch(awalan + r"(\d+)", x["id"]))), default=0)
    return f"{awalan}{n + 1}"


def _angka(text, dec, nama, bawah=0.0, atas=1e12, kosong=None):
    if text is None or str(text).strip() == "":
        return kosong
    try:
        v = float(text) if isinstance(text, (int, float)) and not isinstance(text, bool) else table.number(str(text), dec)
    except SeriesError as e:
        raise EditError(T("{0}: {1}", nama, e.args[0])) from None
    if not math.isfinite(v) or not bawah <= v <= atas:
        raise EditError(T("{0} harus di antara {1} dan {2}.", nama, table_num(bawah), table_num(atas)))
    return v


def table_num(v):
    from ..bahasa import Num
    return Num(f"{v:,.0f}" if v < 1e9 else f"{v:.0e}")


def _taut(b, x):
    if not x:
        return None
    x = dict(dari=str(x.get("dari")), nama=str(x.get("nama")))
    names = [t.name for t in b.techs] if x["dari"] == "teknologi" else objects.processes(b) if x["dari"] == "proses" else ()
    if x["nama"] not in names:
        raise EditError(T("Pilih proses atau teknologi yang ada di proyek."))
    return x


def _acuan(b, x):
    x = {k: str((x or {}).get(k) or "") for k in ("dari", "nama", "arah", "aliran")}
    if x["dari"] not in ("proses", "teknologi", "pasar") or x["arah"] not in ("pakai", "hasil", "beli", "jual", *pfd.CO2) or not pfd.Angka(b).ada(x):
        raise EditError(T("Pilih aliran yang ada di proyek."))
    return x


def _besaran(b, x, q, dec) -> dict:
    """Isian massa atau energi satu garis."""
    cara = (x or {}).get("cara") or ""
    if cara not in pfd.CARA:
        return {}
    nama = T("Massa") if q == "massa" else T("Energi")
    if cara == "ketik":
        satuan = next((u for u in pfd.SATUAN[q] if x.get("satuan") in (u, Unit(u).render("en", "."))), None)
        return dict(cara=cara, nilai=_angka(x.get("nilai"), dec, nama), satuan=satuan or next(iter(pfd.SATUAN[q])))
    out = dict(cara=cara, aliran=_acuan(b, x.get("aliran")))
    if cara == "hasil":
        if pfd.Angka(b).faktor(out["aliran"], q) is None:
            raise EditError(T("{0} tidak bisa diubah menjadi massa", out["aliran"]["aliran"]) + "." if q == "massa" else T("{0} tidak punya nilai kalor", out["aliran"]["aliran"] or out["aliran"]["arah"]) + ".")
        return out | dict(bagian=_angka(x.get("bagian"), dec, T("Bagian (%)"), 0, 1000, 100.0))
    return out | dict(nilai=_angka(x.get("nilai"), dec, nama))


def edit(b: Book, gudang, do: str, id_="", dec=",", **p):
    """Satu perubahan di gambar pabrik. Mengembalikan id yang baru dibuat atau yang diubah."""
    if do == "lembar baru":
        nama = clean_name(p.get("nama") or _nama_lembar(b), [s["nama"] for s in b.pfd], T("Nama lembar"))
        s = pfd.lembar_baru(_baru(b.pfd, "l"), nama, str(p.get("industri") or ""))
        b.pfd.append(s)
        if p.get("dari_model"):
            susun_dari_model(b, gudang, s, p["dari_model"] if b.scenario(p["dari_model"]) else BASE, p.get("letak") or {})
        return s["id"]
    s = lembar(b, id_)
    if do == "hapus lembar":
        b.pfd.remove(s)
        pfd.rapikan(b)
        return b.pfd[0]["id"] if b.pfd else ""
    if do == "salin lembar":
        new = deepcopy(s) | dict(id=_baru(b.pfd, "l"), nama=objects._free(s["nama"], [x["nama"] for x in b.pfd]))
        b.pfd.insert(b.pfd.index(s) + 1, new)
        return new["id"]
    if do == "lembar":
        if "nama" in p:
            s["nama"] = clean_name(p["nama"], [x["nama"] for x in b.pfd if x is not s], T("Nama lembar"))
        if "industri" in p:
            s["industri"] = str(p["industri"])[:60]
        if p.get("basis") in ("jam", "tahun"):
            s["basis"] = p["basis"]
        if "jam" in p:
            s["jam"] = _angka(p["jam"], dec, T("Jam operasi setahun"), 1, pfd.SETAHUN + 24, pfd.JAM)
        if "toleransi" in p:
            s["toleransi"] = _angka(p["toleransi"], dec, T("Batas toleransi"), 0, 100, pfd.TOLERANSI)
        return id_
    if do == "tambah":
        if len(s["alat"]) >= PALING_BANYAK:
            raise EditError(T("Satu lembar paling banyak berisi {0} alat. Buat lembar baru.", PALING_BANYAK))
        n = _tambah(b, gudang, s, p["alat"], _titik((p["x"], p["y"])))
        return n["id"]
    if do == "geser":
        for k, v in p["letak"].items():
            n = _isi(s["alat"], k)
            n["x"], n["y"] = _titik(v)
        return id_
    if do == "alat":
        n = _isi(s["alat"], p["i"])
        if "nama" in p:
            n["nama"] = clean_name(p["nama"], (), T("Nama alat"))
        if "taut" in p:
            n["taut"] = _taut(b, p["taut"])
        for q, nama in (("massa", T("Kehilangan massa")), ("energi", T("Kehilangan energi"))):
            if f"rugi_{q}" in p:
                n[f"rugi_{q}"] = _angka(p[f"rugi_{q}"], dec, nama, 0, 100, 0.0)
        if "lewati" in p:
            n["lewati"] = [q for q in pfd.SATUAN if q in p["lewati"]]
        return n["id"]
    if do == "sambung":
        a, c = _isi(s["alat"], p["dari"]), _isi(s["alat"], p["ke"])
        if a is c:
            raise EditError(T("Alat tidak bisa disambungkan ke dirinya sendiri."))
        asli = b.alat.get(a["alat"], {})
        sendiri = asli.get("jenis") == "batas" and a["nama"] not in (asli.get("nama") or {}).values()      # sumber yang sudah diberi nama, misalnya Batu bara
        g = dict(id=_baru(s["garis"], "g"), a=a["id"], b=c["id"], nama=a["nama"][:100] if sendiri else "", massa={}, energi={})
        s["garis"].append(g)
        return g["id"]
    if do == "garis":
        g = _isi(s["garis"], p["i"])
        if "nama" in p:
            g["nama"] = re.sub(r"\s+", " ", str(p["nama"])).strip()[:100]
        if p.get("balik"):
            g["a"], g["b"] = g["b"], g["a"]
        for q in pfd.SATUAN:
            if q in p:
                g[q] = _besaran(b, p[q], q, dec)
        if p.get("beri_nama") and not g["nama"]:
            x = (g["massa"] or g["energi"]).get("aliran") or {}
            g["nama"] = x.get("aliran") or x.get("arah", "")
        return g["id"]
    if do == "hapus":
        ids = set(p["ids"])
        s["alat"] = [n for n in s["alat"] if n["id"] not in ids]
        s["garis"] = [g for g in s["garis"] if not ids & {g["id"], g["a"], g["b"]}]
        pfd.rapikan(b)
        return id_
    if do == "salin":
        ids, peta = [i for i in p["ids"]], {}
        for n in [n for n in s["alat"] if n["id"] in ids]:
            new = deepcopy(n) | dict(id=_baru(s["alat"], "a"), x=n["x"] + 40, y=n["y"] + 40)
            peta[n["id"]] = new["id"]
            s["alat"].append(new)
        for g in [g for g in s["garis"] if g["a"] in peta and g["b"] in peta]:
            s["garis"].append(deepcopy(g) | dict(id=_baru(s["garis"], "g"), a=peta[g["a"]], b=peta[g["b"]]))
        return list(peta.values())
    raise EditError(T("Perintah tidak dikenal."))


def _nama_lembar(b) -> str:
    ada, n = {s["nama"] for s in b.pfd}, 1
    while (nama := code(T("Lembar {0}", n))) in ada:
        n += 1
    return nama


def _tambah(b, gudang, s, kunci, titik, nama="", taut=None) -> dict:
    p, a = gudang.cari(kunci)
    b.alat[kunci] = dict(nama=dict(a["nama"]), jenis=a["jenis"], ikon=p.ikon(a), masuk=list(a["masuk"]), keluar=list(a["keluar"]))
    nama = nama or p.nama(a).render(gudang.lang, ",")
    ada, dasar, n = {x["nama"] for x in s["alat"]}, nama, 1
    while nama in ada:
        n += 1
        nama = f"{dasar} {n}"
    x = dict(id=_baru(s["alat"], "a"), alat=kunci, nama=nama, x=titik[0], y=titik[1], taut=taut)
    s["alat"].append(x)
    return x


# ---- Menyusun gambar awal dari model ----------------------------------------------

TEBAK = ((r"plts|surya|solar|\bpv\b", "plts"), (r"kiln", "kiln"), (r"giling|grind|\bmill", "ball-mill"), (r"pompa panas|heat pump", "pompa-panas"), (r"panas buang|waste heat|whr", "boiler-panas-buang"),
         (r"boiler|ketel|\buap\b|steam", "boiler"), (r"tanur tinggi|blast|pembuatan besi|ironmaking|iron making", "tanur-tinggi"), (r"busur|\beaf\b|\barc\b", "busur-listrik"), (r"konverter|\bbof\b|pembuatan baja|steelmaking|steel making", "konverter"),
         (r"reduksi|\bdri\b", "tanur-reduksi"), (r"sinter", "sinter"), (r"kokas|coke", "oven-kokas"), (r"\brol|roll", "rol-panas"), (r"kering|dry", "pengering"), (r"dingin|chill|cool", "chiller"), (r"tekan|compress", "kompresor"),
         (r"hidrogen|hydrogen|elektrolis|electroly", "elektroliser"), (r"tangkap|captur|\bccs", "penyerap"), (r"turbin|kogenerasi|cogen|\bchp", "turbin-gas"), (r"pembangkit|genset|power|listrik|electric", "generator"),
         (r"pompa|pump", "pompa"), (r"motor", "motor"), (r"tungku|furnace|oven|panggang|bak", "tungku"), (r"campur|mix", "pencampur"))


def tebak(*nama) -> str:
    for n in nama:
        for pola, alat_ in TEBAK:
            if re.search(pola, n, re.I):
                return alat_
    return "unit"


def dari_model(b: Book, scenario: str) -> dict:
    """Usulan gambar: satu alat untuk setiap proses, sumber dan tujuan di tepinya, dan garis menurut aliran model.

    Aliran dengan banyak pembuat sekaligus banyak pemakai dilewatkan satu titik pertemuan, supaya setiap garis punya satu angka.
    """
    uses, makes = board.connections(b, scenario)
    proses = [p for p in dict.fromkeys(t.process for t in b.techs)]
    alat_ = {f"p{i}": dict(alat="divo:" + tebak(p, *(t.name for t in b.techs if t.process == p)), nama=p or code(T("(tanpa proses)")), taut=dict(dari="proses", nama=p) if p else None) for i, p in enumerate(proses)}
    ke = {p: f"p{i}" for i, p in enumerate(proses)}
    a, garis = pfd.Angka(b), []

    def garis_(x, y, f, acuan):
        got = {q: dict(cara="hasil", aliran=acuan, bagian=100.0) for q in pfd.SATUAN if a.faktor(acuan, q) is not None}
        garis.append(dict(a=x, b=y, nama=f, massa=got.get("massa", {}), energi=got.get("energi", {})))

    for i, f in enumerate(b.flows):
        dari = lambda p, arah: dict(dari="proses", nama=p, arah=arah, aliran=f.name)
        buat = [(ke[p], dari(p, "hasil")) for p in proses if any(f.name in makes[t.name] for t in b.techs if t.process == p)]
        pakai = [(ke[p], dari(p, "pakai")) for p in proses if any(f.name in uses[t.name] for t in b.techs if t.process == p)]
        if (b.find(scenario, Addr(FLOW, f.name, "harga"))[0] is not None or any(s.flow == f.name and s.kind != "rec" for s in b.suppliers)) and pakai:
            alat_[f"m{i}"] = dict(alat="divo:sumber", nama=f.name, taut=None)
            buat.append((f"m{i}", dict(dari="pasar", nama="", arah="beli", aliran=f.name)))
        if f.kind == "produk":
            alat_[f"j{i}"] = dict(alat="divo:tujuan", nama=f.name, taut=None)
            pakai.append((f"j{i}", dict(dari="pasar", nama="", arah="jual", aliran=f.name)))
        if not buat or not pakai:
            continue
        if len(buat) > 1 and len(pakai) > 1:
            alat_[f"s{i}"] = dict(alat="divo:simpul", nama=f.name, taut=None)
            for x, acuan in buat:
                garis_(x, f"s{i}", f.name, acuan)
            for y, acuan in pakai:
                garis_(f"s{i}", y, f.name, acuan)
        elif len(buat) == 1:
            for y, acuan in pakai:
                if y != buat[0][0]:
                    garis_(buat[0][0], y, f.name, acuan)
        else:
            for x, acuan in buat:
                if x != pakai[0][0]:
                    garis_(x, pakai[0][0], f.name, acuan)
    dipakai = {g[k] for g in garis for k in "ab"}
    return dict(alat=[dict(id=k, **v) for k, v in alat_.items() if k in dipakai or v["taut"]], garis=garis)


def susun_dari_model(b, gudang, s, scenario, titik) -> None:
    usul, peta = dari_model(b, scenario), {}
    for n in usul["alat"]:
        x = _tambah(b, gudang, s, n["alat"], _titik(titik.get(n["id"], (0, 0))), n["nama"], n["taut"])
        if n["taut"]:                                    # gas buang dan panas hilang belum digambar, jadi neracanya belum bisa menutup
            x["lewati"] = list(pfd.SATUAN)
        peta[n["id"]] = x["id"]
    for g in usul["garis"]:
        s["garis"].append(g | dict(id=_baru(s["garis"], "g"), a=peta[g["a"]], b=peta[g["b"]]))


# ---- Yang dikirim ke layar --------------------------------------------------------

def tampil(b: Book, scenario: str, m, id_="", year=None) -> dict:
    out = dict(lembar=[dict(id=s["id"], nama=s["nama"]) for s in b.pfd], isi=None, tahun=m.years if m else [], umum=UMUM)
    if not b.pfd:
        return out
    s = next((s for s in b.pfd if s["id"] == id_), b.pfd[0])
    d = pfd.hitung(b, s, m, year)
    return out | dict(isi=s, hitung=d, bentuk={k: dict(jenis=v.get("jenis", "alat"), ikon=ikon_aman(v.get("ikon", "")), nama=_dua(v), masuk=v.get("masuk", []), keluar=v.get("keluar", [])) for k, v in b.alat.items()},
                      satuan={q: [Unit(u) for u in us] for q, us in pfd.SATUAN.items()}, cabang=dict(proses=[p for p in objects.processes(b)], teknologi=[t.name for t in b.techs]), acuan=pilihan(b, scenario))


def _dua(v):
    from ..lct import Dua
    return Dua(v["nama"]["id"], v["nama"].get("en", ""))


def pilihan(b: Book, scenario: str) -> list:
    """Aliran model yang bisa diambil angkanya oleh garis."""
    uses, makes = board.connections(b, scenario)
    a, out = pfd.Angka(b), []

    def tambah(**x):
        out.append(x | {q: a.faktor(x, q) is not None for q in pfd.SATUAN} | dict(per=Unit(pfd.per(b, x))))
    grup = [("proses", p, [t.name for t in b.techs if t.process == p]) for p in objects.processes(b) if p] + [("teknologi", t.name, [t.name]) for t in b.techs]
    for dari, nama, techs in grup:
        for arah, got in (("pakai", uses), ("hasil", makes)):
            for f in b.flows:
                if any(f.name in got[t] for t in techs):
                    tambah(dari=dari, nama=nama, arah=arah, aliran=f.name)
        if any(Addr(TECH, t, "CO2 proses") in cells for t in techs for cells in b.cells.values()):
            tambah(dari=dari, nama=nama, arah="CO2 proses", aliran="")
        if any(Addr(TECH, t, "tingkat penangkapan") in cells for t in techs for cells in b.cells.values()):
            tambah(dari=dari, nama=nama, arah="CO2 ditangkap", aliran="")
    for f in b.flows:
        if b.find(scenario, Addr(FLOW, f.name, "harga"))[0] is not None or any(s.flow == f.name for s in b.suppliers):
            tambah(dari="pasar", nama="", arah="beli", aliran=f.name)
        if f.kind == "produk":
            tambah(dari="pasar", nama="", arah="jual", aliran=f.name)
    return out


def neraca_tabel(b: Book, scenario: str, m, id_, year) -> dict:
    """Neraca semua alat di satu lembar, untuk dibaca atau disalin ke Excel."""
    s = lembar(b, id_)
    d = pfd.hitung(b, s, m, year)
    nama = {n["id"]: n["nama"] for n in s["alat"]}
    status = {pfd.SEIMBANG: T("Seimbang"), pfd.SELISIH: T("Tidak seimbang"), pfd.SEPIHAK: T("Hanya satu sisi"), pfd.KURANG: T("Angka belum lengkap"), pfd.KOSONG: ""}
    cols = [[T("Alat"), "text"]]
    for q, kata in (("massa", T("Massa")), ("energi", T("Energi"))):
        u = d["satuan"][q]
        cols += [[T("{0} masuk ({1})", kata, u), "num"], [T("{0} keluar ({1})", kata, u), "num"], [T("Kehilangan ({0})", u), "num"], [T("Selisih ({0})", u), "num"], [T("Selisih (%)"), "num"], [T("Keadaan"), "text"]]
    rows = []
    for x in d["alat"]:
        if x["batas"]:
            continue
        r = [nama[x["id"]]]
        for q in pfd.SATUAN:
            n = x["neraca"][q]
            r += [n["masuk"], n["keluar"], n["rugi"] or None, n["selisih"], n["persen"], status[n["status"]]]
        rows.append(r)
    return dict(title=T("Neraca alat, {0}", s["nama"]), sub=T("{0}, {1}", scenario, d["year"]) if d["year"] else scenario, cols=cols, rows=rows, bold=[])


__all__ = ["dari_model", "edit", "lembar", "letak", "neraca_tabel", "renamed", "tampil"]
