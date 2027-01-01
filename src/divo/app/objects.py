"""Pohon model dan perubahan objek (D-02, U-01): tambah, salin, ganti nama, hapus, dan pindah cabang.

Semua fungsi mengubah `Book` langsung. Data di semua skenario ikut berubah bersama objeknya.
Kunci cabang: "proyek", "modul:permintaan", "beli:Listrik" (pemasok Beli suatu aliran), "pasok:Listrik" (teknologi yang memasoknya), "bagian:energi", "kelompok:energi/Fosil", "proses:Kiln", "objek:Aliran/Batu bara", "acuan", "uang".
"""
from __future__ import annotations

import re
from copy import deepcopy

from ..bahasa import J, T, Unit, canon, cap, listed
from ..book import BASE, DEMAND_SIDE, HORIZONS, MODES, OPTIMIZE, SUPPLY_SIDE, Book, Currency, FlowInfo, LimitInfo, Scenario, SupplierInfo, TechInfo, assumptions_used, layer, unlayer, users
from ..fuels import Fuel
from ..model import BASES, PURCHASE
from ..gases import CO2E, SCOPES
from ..schema import ASSUMPTION, BUDGET, EMISSION_TYPES, FLOW, FLOW_KINDS, LIMIT, LIMIT_TYPES, PROJECT, SPEC, SUPPLIER, SUPPLIER_TYPES, TECH, Addr
from ..series import Value
from .. import references, units, variables

PROCESS = "Proses"
SECTIONS = {ASSUMPTION: T("Asumsi kunci"), "produk": T("Produk##bagian"), PROCESS: T("Proses dan teknologi"), "energi": T("Pasokan energi"),
            "bahan": T("Bahan##bagian"), "antara": T("Produk antara##bagian"), LIMIT: T("Batas##bagian")}
KIND_OF = {ASSUMPTION: ASSUMPTION, LIMIT: LIMIT, PROCESS: TECH, **{k: FLOW for k in FLOW_KINDS}}
WORD = {FLOW: T("aliran"), TECH: T("teknologi"), LIMIT: T("batas"), ASSUMPTION: T("asumsi"), SUPPLIER: T("pemasok")}


class EditError(ValueError):
    """Perubahan ditolak; pesannya ditampilkan ke pengguna. `at`: letak salahnya di rumus yang diketik (T6-4)."""
    at = None


# ---- Membaca pohon ----------------------------------------------------------

def assumptions(b: Book) -> list:
    return list(dict.fromkeys(a.name for cells in b.cells.values() for a in cells if a.kind == ASSUMPTION))


def processes(b: Book) -> list:
    return list(dict.fromkeys([*b.folders.get(PROCESS, []), *(t.process for t in b.techs)]))


def section_of(b: Book, kind: str, name: str) -> str:
    if kind == SUPPLIER:
        return section_of(b, FLOW, b.supplier(name).flow)
    if kind == FLOW:
        f = b.flow(name)
        return f.kind if f else ""
    return PROCESS if kind == TECH else kind


def members(b: Book, section: str) -> list:
    """Nama semua objek di satu bagian, sesuai urutan di layar."""
    if section == ASSUMPTION:
        return assumptions(b)
    if section == LIMIT:
        return [x.name for x in b.limits]
    if section == PROCESS:
        return [t.name for p in processes(b) for t in b.techs if t.process == p and not t.supply]
    return [f.name for f in b.flows if f.kind == section]


def group_of(b: Book, kind: str, name: str) -> str:
    if kind == TECH:
        return b.tech(name).process
    g = b.placed.get(f"{kind}/{name}", "")
    return g if g in b.folders.get(section_of(b, kind, name), []) else ""


def key(kind, name) -> str:
    return f"objek:{kind}/{name}"


def split_key(k: str) -> tuple:
    """(jenis cabang, bagian atau jenis objek, nama)."""
    what, _, rest = k.partition(":")
    if what in ("objek", "kelompok"):
        a, _, name = rest.partition("/")
        return what, a, name
    return what, "", rest


def bought(b: Book, flow: str) -> bool:
    """Aliran ini punya harga beli, di skenario mana pun."""
    return any(Addr(FLOW, flow, "harga") in cells for cells in b.cells.values())


def sellers(b: Book, flow: str) -> list:
    """Cabang di bawah satu aliran: pemasok "Beli", pemasok tambahan, lalu teknologi di modul Pasokan."""
    others = [s for s in b.suppliers if s.flow == flow]
    techs = [dict(k=key(TECH, t.name), n=t.name, i="teknologi") for t in b.techs if t.supply and t.output == flow]
    out = [dict(k=f"beli:{flow}", n=T("Beli##pemasok"), i="beli")] if bought(b, flow) and (others or techs or b.flow(flow).kind == "energi") else []
    out += [dict(k=key(SUPPLIER, s.name), n=s.name, i=s.kind) for s in others]
    return out + ([dict(k=f"pasok:{flow}", n=T("Teknologi pemasok"), i="proses", c=techs)] if techs else [])


def hidden_processes(b: Book) -> set:
    """Proses yang semua teknologinya sudah dipindahkan ke modul Pasokan; tidak perlu tampil dua kali di pohon."""
    of = {p: [t.supply for t in b.techs if t.process == p] for p in processes(b)}
    return {p for p, flags in of.items() if flags and all(flags)}


def tree(b: Book) -> list:
    """Cabang bersarang: {k: kunci, n: nama, i: ikon, c: [cabang]}."""
    def leaf(kind, name, icon):
        under = sellers(b, name) if kind == FLOW else []
        # Aliran yang hanya punya pemasok "Beli" tertutup dulu, supaya pohon proyek lama tidak bertambah panjang
        return dict(k=key(kind, name), n=name, i=icon) | (dict(c=under) if under else {}) | (dict(tutup=True) if len(under) == 1 and under[0]["i"] == "beli" else {})

    out, demand = [dict(k="proyek", n=b.name or T("Proyek"), i="proyek")], []
    gone = hidden_processes(b)
    for section, title in SECTIONS.items():
        kind, inside = KIND_OF[section], []
        if section == PROCESS:
            inside = [dict(k=f"proses:{p}", n=p or T("(tanpa proses)"), i="proses", c=[leaf(TECH, t.name, "teknologi") for t in b.techs if t.process == p and not t.supply])
                      for p in processes(b) if p not in gone]
        else:
            names = members(b, section)
            by = {n: group_of(b, kind, n) for n in names}
            for g in b.folders.get(section, []):
                inside.append(dict(k=f"kelompok:{section}/{g}", n=g, i="kelompok", c=[leaf(kind, n, section) for n in names if by[n] == g]))
            inside += [leaf(kind, n, section) for n in names if not by[n]]
        part = dict(k=f"bagian:{section}", n=title, i="bagian", c=inside)
        (out if section in (ASSUMPTION, LIMIT, "energi") else demand).append(part)
    out[2:2] = [dict(k=f"modul:{DEMAND_SIDE}", n=T("Permintaan##modul"), i="permintaan", c=demand)]
    out[3] |= dict(i="pasokan")
    return out + [dict(k="acuan", n=T("Bahan bakar acuan"), i="acuan"), dict(k="uang", n=T("Mata uang##bagian"), i="uang")]


def inside(b: Book, k: str) -> list:
    """[(jenis, nama)] semua objek di bawah satu cabang."""
    what, a, name = split_key(k)
    if what == "objek":
        return [(a, name)]
    if what == "beli":
        return [(FLOW, name)]
    if what == "pasok":
        return [(TECH, t.name) for t in b.techs if t.supply and t.output == name]
    if what == "modul":
        return [(FLOW, n) for n in members(b, "produk")]
    if what == "proses":
        return [(TECH, t.name) for t in b.techs if t.process == name]
    if what == "kelompok":
        return [(KIND_OF[a], n) for n in members(b, a) if group_of(b, KIND_OF[a], n) == name]
    if what == "bagian":
        return [(KIND_OF[name], n) for n in members(b, name)]
    return []


def exists(b: Book, k: str) -> bool:
    what, a, name = split_key(k)
    if what == "objek":
        return a in WORD and name in (assumptions(b) if a == ASSUMPTION else [x.name for x in _list(b, a)])
    if what == "beli":
        return b.flow(name) is not None and bought(b, name)
    if what == "pasok":
        return bool(inside(b, k))
    if what == "modul":
        return name == DEMAND_SIDE
    if what == "proses":
        return name in processes(b)
    if what == "kelompok":
        return name in b.folders.get(a, [])
    return k in ("proyek", "acuan", "uang") or (what == "bagian" and name in SECTIONS)


# ---- Pembantu ---------------------------------------------------------------

def _list(b, kind):
    return {FLOW: b.flows, TECH: b.techs, LIMIT: b.limits, SUPPLIER: b.suppliers}[kind]


def _names(b, kind):
    """Nama yang sudah dipakai. Teknologi dan pemasok berbagi nama, karena keduanya bisa mengisi pangsa aliran yang sama."""
    if kind in (TECH, SUPPLIER):
        return [x.name for x in (*b.techs, *b.suppliers)]
    return assumptions(b) if kind == ASSUMPTION else [x.name for x in _list(b, kind)]


def clean_name(name, taken=(), what=T("Nama")) -> str:
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    if not name:
        raise EditError(T("{0} belum diisi.", T(what)))
    if len(name) > 100:
        raise EditError(T("{0} terlalu panjang; paling banyak 100 huruf.", T(what)))
    if any(c in name for c in ";[]") or name in (BASE, PURCHASE):
        raise EditError(T("{0} '{1}' tidak bisa dipakai. Hindari titik koma dan kurung siku.", T(what), name))
    if name.casefold() in {t.casefold() for t in taken}:
        raise EditError(T("'{0}' sudah ada.", name))
    return name


def _free(name, taken) -> str:
    out, n = T("{0} (salinan)", name), 1
    low = {t.casefold() for t in taken}
    while out.casefold() in low:
        n += 1
        out = T("{0} (salinan {1})", name, n)
    return out


def _swap(a: Addr, kind, change) -> Addr | None:
    """Alamat baru setelah nama objek diubah oleh `change`; None bila objeknya dihapus."""
    spec, parts = SPEC.get((a.kind, a.var)), list(a)
    refs = {FLOW: ("aliran",), TECH: ("teknologi", "pemasok"), SUPPLIER: ("pemasok",)}.get(kind, ())
    for i, hit in ((1, a.kind == kind), (3, spec and spec.item in refs), (4, spec and spec.sub in refs)):
        if hit:
            parts[i] = change(parts[i])
            if parts[i] is None:
                return None
    return Addr(*parts)


def _relabel(unit, old, new="") -> str:
    """Keterangan produk di dalam satuan ikut berganti: "GJ/t klinker" menjadi "GJ/t terak". Tanpa `new`: dibuang."""
    if old.casefold() not in unit.casefold():
        return unit
    out = []
    for piece in unit.split("/"):
        head, label = re.match(r"(\s*(?:(?:ribu|juta|miliar|triliun|thousand|million|billion|trillion)\s+)*\S+)\s*(.*)$", piece, re.I | re.S).groups() if piece.strip() else (piece, "")
        if label.strip().casefold() == old.casefold():
            label = "" if any(c in new for c in "()/") else new if label.strip() == old else new.lower()
        out.append(f"{head} {label}".rstrip() if label else head.rstrip())
    return "/".join(out)


def _follow(b: Book, change=lambda a: a, unit=None, scenario=lambda s: s) -> None:
    """T6-1: rujukan di semua rumus mengikuti nama yang baru. Dipanggil sebelum datanya sendiri berganti nama."""
    for cells in b.cells.values():
        for a, v in cells.items():
            if v.way == "rumus":
                v.text = references.rewrite(b, a, v.text, change, unit or (lambda u: u), scenario)


def _rewrite(b: Book, kind, change) -> int:
    """Menerapkan `change` ke semua alamat data dan rincian salinan. Mengembalikan jumlah data yang hilang."""
    lost = 0
    for s, cells in b.cells.items():
        out = {}
        for a, v in cells.items():
            new = _swap(a, kind, change)
            if new is None:
                lost += 1
            else:
                out[new] = v
        b.cells[s] = out
    t = change if kind == TECH else lambda x: x
    f = change if kind == FLOW else lambda x: x
    for s in b.scenarios:
        if not s.detail or kind not in (TECH, FLOW):
            continue
        state = lambda rows: [[t(r[0]), *r[1:]] for r in rows if t(r[0]) is not None]
        d = s.detail
        s.detail = dict(
            vintages=[[t(r[0]), r[1], state(r[2])] for r in d["vintages"] if t(r[0]) is not None],
            state_mix=[[t(r[0]), *r[1:5], {f(k): v for k, v in r[5].items()}, *r[6:]] for r in d["state_mix"]
                       if t(r[0]) is not None and all(f(k) is not None for k in r[5])],
            surplus=[[f(r[0]), *r[1:]] for r in d["surplus"] if f(r[0]) is not None],
            retrofits=[[t(r[0]), t(r[1]), r[2], state(r[3])] for r in d["retrofits"] if t(r[0]) is not None and t(r[1]) is not None],
            mixes=[[t(r[0]), r[1], f(r[2]), *r[3:]] for r in d["mixes"] if t(r[0]) is not None and f(r[2]) is not None],
            **{part: [[t(r[0]), r[1], state(r[2])] for r in d[part] if t(r[0]) is not None] for part in ("early", "longer") if part in d})
    return lost


# ---- Menambah ---------------------------------------------------------------

def add(b: Book, kind: str, name: str, /, **p) -> str:
    """Menambah objek, proses, kelompok, atau skenario. Mengembalikan kunci cabangnya."""
    if kind == PROCESS:
        name = clean_name(name, processes(b), T("Nama proses"))
        b.folders[PROCESS] = processes(b) + [name]
        return f"proses:{name}"
    if kind == "kelompok":
        section = p["section"]
        if section not in SECTIONS or section == PROCESS:
            raise EditError(T("Kelompok tidak bisa dibuat di bagian ini."))
        name = clean_name(name, b.folders.get(section, []), T("Nama kelompok"))
        if "/" in section:
            raise EditError(T("Bagian tidak dikenal."))
        b.folders.setdefault(section, []).append(name)
        return f"kelompok:{section}/{name}"
    name = clean_name(name, _names(b, kind), T("Nama {0}", WORD[kind]))
    if kind == FLOW:
        kind_of = p.get("kind") or "bahan"
        unit = p.get("unit") or {"energi": "TJ"}.get(kind_of, "kt")
        _check_unit(unit)
        b.flows.append(FlowInfo(name, kind_of, unit, p.get("fuel") or "", p.get("note") or ""))
    elif kind == TECH:
        process = clean_name(p.get("process"), (), "Proses")
        if b.flow(p.get("output") or "") is None:
            raise EditError(T("Pilih produk utama teknologi ini. Bila belum ada, tambahkan dulu produknya."))
        if process not in processes(b):
            b.folders[PROCESS] = processes(b) + [process]
        if p.get("supply"):
            _check_supply(b, p["output"])
        b.techs.append(TechInfo(name, process, p["output"], p.get("capacity_unit") or "", supply=bool(p.get("supply"))))
    elif kind == SUPPLIER:
        x = SupplierInfo(name, p.get("flow") or "", p.get("kind") or "beli")
        _check_supplier(b, x)
        b.suppliers.append(x)
    elif kind == LIMIT:
        x = LimitInfo(name, p.get("type") or "emisi", list(p.get("techs") or []), p.get("flow") or "", p.get("mix") or "",
                      list(p.get("processes") or []))
        b.limits.append(x)
        _check_limit(b, x)
    elif kind == ASSUMPTION:
        b.cells[BASE][Addr(ASSUMPTION, name, "nilai")] = Value("tetap", 0.0, unit=p.get("unit") or "")
    group = p.get("group")
    if group and kind not in (TECH, SUPPLIER):
        b.placed[f"{kind}/{name}"] = group
    return key(kind, name)


# Bentuk yang ditawarkan dialog Tambah pemasok: {kode: (nama, arti)}
OFFERS = {
    "jaringan": (T("Beli dari jaringan (PLN)"), T("Tarif, biaya beban, batas daya, dan faktor emisi jaringan. Satu aliran punya satu pembelian utama, bernama Beli.")),
    "kontrak": (T("Kontrak listrik (PPA)"), T("Harga, volume minimum dan maksimum, masa kontrak, serta faktor emisinya sendiri.")),
    "rec": (T("Sertifikat (REC)"), T("Harga per MWh dan volume maksimum. Hanya mengurangi Scope 2 berbasis pasar.")),
    "beli": (T("Pemasok lain"), T("Pembelian kedua untuk aliran yang sama, misalnya tambang batu bara lain. Solver memilih yang termurah dalam batasnya.")),
    "captive": (T("Pembangkit captive"), T("Investasi, efisiensi, bahan bakar, umur, dan stok awal, seperti teknologi proses.")),
    "plts": (T("PLTS atap"), T("Daya maksimum atau luas atap, faktor kapasitas (tingkat operasi), investasi, dan batas pangsa listrik yang bisa diserap.")),
    "boiler": (T("Boiler"), T("Uap dari bahan bakar. Efisiensinya energi uap dibagi energi bahan bakar.")),
    "pompa": (T("Pompa panas"), T("Uap atau panas dari listrik. Efisiensi 300% berarti COP 3.")),
}


def offer(b: Book, what: str, flow: str, name: str = "", fuel: str = "", efficiency=None, price=None, unit: str = "", scale: str = "", factor=None,
          most=None, share=None, green=False, note: str = "", decimal: str = ",", process: str = "") -> str:
    """Dialog Tambah pemasok: satu pemasok atau teknologi pasokan beserta isian pertamanya."""
    from . import table
    if what not in OFFERS:
        raise EditError(T("Perintah tidak dikenal."))
    f = b.flow(flow)
    if f is None:
        raise EditError(T("Pilih energi atau bahan yang dipasok."))
    if what == "jaringan":
        if bought(b, flow):
            raise EditError(T("{0} sudah punya pembelian utama. Pakai 'Pemasok lain' atau 'Kontrak listrik' untuk menambah.", flow))
        if price in (None, ""):
            raise EditError(T("Isi harganya dulu. Harga nol berarti gratis."))
        table.put(b, BASE, Addr(FLOW, flow, "harga"), "nilai", price, decimal)
        if unit:
            table.put(b, BASE, Addr(FLOW, flow, "harga"), "satuan", unit, decimal)
        return f"beli:{flow}"
    if what in SUPPLIER_TYPES:
        k = add(b, SUPPLIER, name, flow=flow, kind=what)
        own = split_key(k)[2]
        if price not in (None, ""):
            table.put(b, BASE, Addr(SUPPLIER, own, "harga"), "nilai", price, decimal)
            if unit:
                table.put(b, BASE, Addr(SUPPLIER, own, "harga"), "satuan", unit, decimal)
        if what == "kontrak" and green:                  # berbasis pasar nol; berbasis lokasi tetap mengikuti jaringan
            a = Addr(SUPPLIER, own, "faktor emisi Scope 2 pasar")
            b.set(a, 0.0, table.hint(b, a), "", note)
        return k
    blank = lambda x: x is None or not str(x).strip()
    if what != "plts":
        if b.flow(fuel) is None or fuel == flow:
            raise EditError(T("Pilih energi yang dipakainya."))
        if b.energy(fuel) is None or b.energy(flow) is None:
            raise EditError(T("Nilai kalor {0} belum diisi, jadi efisiensinya belum bisa dipakai. Isi dulu nilai kalornya.", fuel if b.energy(fuel) is None else flow))
        if blank(efficiency):
            raise EditError(T("Isi efisiensinya."))
    elif blank(factor):
        raise EditError(T("Isi faktor kapasitasnya, yaitu produksi setahun dibagi produksi bila berjalan penuh 8.760 jam."))
    k = add(b, TECH, name, process=process or f"{T('Pasokan')} {flow}", output=flow, capacity_unit=scale, supply=True)
    own = split_key(k)[2]
    if fuel:
        table.add_item(b, k, BASE, "efisiensi", fuel, "", efficiency, decimal)
    for var, value in (("tingkat operasi", factor), ("kapasitas maksimum", most), ("pangsa pasokan maksimum", share)):
        if not blank(value):
            table.put(b, BASE, Addr(TECH, own, var), "nilai", value, decimal)
    if any(p.addr == Addr(TECH, own, "tingkat operasi") for p in b.check(BASE)):
        raise EditError(T("Tingkat operasinya lebih dari 100%, padahal setahun hanya 8.760 jam."))
    return k


def _check_supplier(b, x):
    if b.flow(x.flow) is None:
        raise EditError(T("Pilih energi atau bahan yang dipasok."))
    if x.kind not in SUPPLIER_TYPES:
        raise EditError(T("Jenis pemasok '{0}' tidak dikenal.", T(x.kind)))
    if x.kind == "rec" and b.flow(x.flow).kind != "energi":
        raise EditError(T("REC hanya untuk energi yang dibeli, biasanya listrik."))


def _check_supply(b, flow):
    if b.flow(flow).kind != "energi":
        raise EditError(T("Modul Pasokan berisi energi. '{0}' berjenis {1}; ubah jenisnya menjadi energi dulu di Properti.", flow, T(b.flow(flow).kind)))


def switch(b: Book, k: str, to: str) -> str:
    """T10-2: memindahkan satu teknologi, atau semua teknologi satu proses, ke modul lain. Datanya tidak berubah."""
    what, a, name = split_key(k)
    if to not in (DEMAND_SIDE, SUPPLY_SIDE):
        raise EditError(T("Perintah tidak dikenal."))
    names = [n for kind, n in inside(b, k) if kind == TECH] if what in ("proses", "pasok") or a == TECH else []
    if not names:
        raise EditError(T("Hanya teknologi, atau proses yang berisi teknologi, yang bisa dipindahkan ke modul lain."))
    for n in names:
        if to == SUPPLY_SIDE:
            _check_supply(b, b.tech(n).output)
    b.folders[PROCESS] = processes(b)                    # urutannya tetap walau prosesnya sementara tidak tampil
    for n in names:
        b.tech(n).supply = to == SUPPLY_SIDE
    if what == "objek":
        return k
    return f"pasok:{b.tech(names[0]).output}" if to == SUPPLY_SIDE else f"proses:{b.tech(names[0]).process}"


def _check_unit(unit):
    try:
        units.dimension(unit)
    except units.UnitError as e:
        raise EditError(str(e)) from None


def _check_limit(b, x):
    if x.type not in LIMIT_TYPES:
        raise EditError(T("Jenis batas '{0}' tidak dikenal.", T(x.type)))
    needs = LIMIT_TYPES[x.type][1]
    if "aliran" in needs and b.flow(x.flow) is None:
        raise EditError(T("Pilih aliran untuk batas ini."))
    if "teknologi" in needs and not x.techs:
        raise EditError(T("Pilih minimal satu teknologi untuk batas ini."))
    if x.type == "retrofit" and len(x.techs) != 2:
        raise EditError(T("Batas retrofit membutuhkan dua teknologi: asal, lalu tujuan."))
    if x.type == "pangsa campuran" and (len(x.techs) != 1 or not x.mix):
        raise EditError(T("Batas pangsa campuran membutuhkan satu teknologi dan nama campurannya."))


# ---- Menyalin ---------------------------------------------------------------

def copy(b: Book, k: str) -> str:
    what, a, name = split_key(k)
    if what == "proses":
        new = _free(name, processes(b))
        order = processes(b)
        order.insert(order.index(name) + 1, new)
        b.folders[PROCESS] = order
        for t in [t for t in b.techs if t.process == name]:
            b.tech(split_key(_copy_object(b, TECH, t.name))[2]).process = new
        return f"proses:{new}"
    if what == "objek":
        return _copy_object(b, a, name)
    raise EditError(T("Cabang ini tidak bisa disalin. Pilih objek atau proses."))


def _copy_object(b, kind, name) -> str:
    new = _free(name, _names(b, kind))
    if kind != ASSUMPTION:
        xs = _list(b, kind)
        i = next(i for i, x in enumerate(xs) if x.name == name)
        x = deepcopy(xs[i])
        x.name = new
        xs.insert(i + 1, x)
    for cells in b.cells.values():                       # pangsa di aliran tidak ikut, supaya jumlahnya tetap 100%
        for a, v in list(cells.items()):
            if a.kind == kind and a.name == name and not (kind == FLOW and a.var == "pangsa"):
                item = new if kind == TECH and a.var == "hasil" and a.item == name else a.item
                v = deepcopy(v)
                if kind == FLOW:
                    v.unit = _relabel(v.unit, name)
                cells[Addr(kind, new, a.var, item, a.sub)] = v
    if f"{kind}/{name}" in b.placed:
        b.placed[f"{kind}/{new}"] = b.placed[f"{kind}/{name}"]
    return key(kind, new)


# ---- Mengganti nama ---------------------------------------------------------

def rename(b: Book, k: str, new: str) -> str:
    from . import board, gambar
    what, a, old = split_key(k)
    if what == "proyek":
        b.name = clean_name(new, (), T("Nama proyek"))
        return k
    if what == "proses":
        new = clean_name(new, [p for p in processes(b) if p != old], T("Nama proses"))
        b.folders[PROCESS] = [new if p == old else p for p in processes(b)]
        for t in b.techs:
            t.process = new if t.process == old else t.process
        for x in b.limits:
            x.processes = [new if p == old else p for p in x.processes]
        board.renamed(b, PROCESS, old, new)
        gambar.renamed(b, PROCESS, old, new)
        return f"proses:{new}"
    if what == "kelompok":
        names = b.folders[a]
        new = clean_name(new, [n for n in names if n != old], T("Nama kelompok"))
        for x in inside(b, k):
            b.placed["/".join(x)] = new
        names[names.index(old)] = new
        return f"kelompok:{a}/{new}"
    if what != "objek":
        raise EditError(T("Nama cabang ini tetap."))
    new = clean_name(new, [n for n in _names(b, a) if n != old], T("Nama {0}", WORD[a]))
    if new == old:
        return k
    change = lambda x: new if x == old else x
    _follow(b, lambda x: _swap(x, a, change), (lambda u: _relabel(u, old, new)) if a == FLOW else None)
    _rewrite(b, a, change)
    if a != ASSUMPTION:
        next(x for x in _list(b, a) if x.name == old).name = new
    if a == FLOW:
        for cells in b.cells.values():
            for v in cells.values():
                v.unit = _relabel(v.unit, old, new)
        for t in b.techs:
            t.output = change(t.output)
        for x in (*b.limits, *b.suppliers):
            x.flow = change(x.flow)
    if a in (TECH, SUPPLIER):
        for x in b.limits:
            x.techs = [change(t) for t in x.techs]
        for x in b.lct if a == TECH else []:
            x["teknologi"], x["asal"] = change(x["teknologi"]), change(x["asal"])
    if f"{a}/{old}" in b.placed:
        b.placed[f"{a}/{new}"] = b.placed.pop(f"{a}/{old}")
    from . import keuangan
    variables.renamed(b, a, old, new)
    board.renamed(b, a, old, new)
    gambar.renamed(b, a, old, new)
    keuangan.renamed(b, a, old, new)
    return key(a, new)


# ---- Menghapus --------------------------------------------------------------

def delete(b: Book, k: str) -> list:
    """Menghapus cabang beserta datanya. Mengembalikan keterangan tentang akibat ikutannya."""
    what, a, name = split_key(k)
    if what == "kelompok":                               # isinya tetap ada, hanya kelompoknya bubar
        for x in inside(b, k):
            b.placed.pop("/".join(x), None)
        b.folders[a].remove(name)
        return [T("Isi kelompok tetap ada.")]
    if what == "proses":
        said = [s for t in [t.name for t in b.techs if t.process == name] for s in _delete_object(b, TECH, t)]
        b.folders[PROCESS] = [p for p in processes(b) if p != name]
        for x in list(b.limits):
            if name in x.processes:
                x.processes.remove(name)
                if not x.processes:                      # kosong berarti seluruh model, jadi artinya akan berubah
                    said += _delete_object(b, LIMIT, x.name) + [T("Batas '{0}' ikut terhapus karena hanya berlaku untuk proses ini.", x.name)]
        return said
    if what != "objek":
        raise EditError(T("Cabang ini tidak bisa dihapus."))
    return _delete_object(b, a, name)


def _delete_object(b, kind, name) -> list:
    said = []
    if kind == FLOW:
        makers = [t.name for t in b.techs if t.output == name]
        if makers:
            raise EditError(T("'{0}' masih menjadi produk utama {1}. Hapus atau ubah dulu teknologinya.", name, ', '.join(makers)))
        for s in [s.name for s in b.suppliers if s.flow == name]:
            said += _delete_object(b, SUPPLIER, s) + [T("Pemasok '{0}' ikut terhapus.", s)]
    if kind == ASSUMPTION:
        said_ = [a for _, a in assumptions_used(b, name) if a.name != name or a.kind != ASSUMPTION]
        if said_:
            raise EditError(T("Asumsi '{0}' masih dipakai rumus di {1}. Ubah dulu rumusnya.", name, J("; ", said_[:3])))
    else:
        gone = [a for _, a in users(b, kind, name) if a.name != name and name not in a[3:]]
        if gone:
            raise EditError(T("'{0}' masih dipakai rumus di {1}. Ubah dulu rumusnya.", name, J("; ", dict.fromkeys(gone[:3]))))
    own = sum(1 for cells in b.cells.values() for a in cells if a.kind == kind and a.name == name)
    lost = _rewrite(b, kind, lambda x: None if x == name else x)
    if lost > own:
        said.append(T("{0} data di objek lain yang menyebut '{1}' ikut terhapus.", lost - own, name))
    if kind != ASSUMPTION:
        xs = _list(b, kind)
        xs[:] = [x for x in xs if x.name != name]
    if kind == TECH:
        b.lct = [x for x in b.lct if x["teknologi"] != name]
    for x in list(b.limits) if kind in (FLOW, TECH, SUPPLIER) else []:
        if kind != FLOW and name in x.techs:
            if x.type == "retrofit":
                x.techs = []
            x.techs = [t for t in x.techs if t != name]
        if (kind == FLOW and x.flow == name) or (kind != FLOW and not x.techs and "teknologi" in LIMIT_TYPES.get(x.type, ((), ()))[1]):
            _delete_object(b, LIMIT, x.name)
            said.append(T("Batas '{0}' ikut terhapus karena tidak punya isi lagi.", x.name))
    b.placed.pop(f"{kind}/{name}", None)
    return said


# ---- Memindahkan ------------------------------------------------------------

def move(b: Book, k: str, target: str, where: str = "dalam") -> str:
    """Menyeret cabang `k` ke `target`. `where`: "dalam", "sebelum", atau "sesudah"."""
    if k == target:
        return k
    what, a, name = split_key(k)
    to, ta, tname = split_key(target)
    if what == "proses":
        if to != "proses" or where == "dalam":
            raise EditError(T("Proses hanya bisa diurutkan di antara proses lain."))
        order = [p for p in processes(b) if p != name]
        order.insert(order.index(tname) + (where == "sesudah"), name)
        b.folders[PROCESS] = order
        return k
    if what == "kelompok":
        if to != "kelompok" or ta != a:
            raise EditError(T("Kelompok hanya bisa diurutkan di bagiannya sendiri."))
        names = b.folders[a]
        names.remove(name)
        names.insert(names.index(tname) + (where != "sebelum"), name)
        return k
    if what != "objek":
        raise EditError(T("Cabang ini tidak bisa dipindahkan."))
    if a == SUPPLIER:
        if to != "objek" or ta != SUPPLIER or b.supplier(tname).flow != b.supplier(name).flow:
            raise EditError(T("Pemasok hanya bisa diurutkan di alirannya sendiri. Alirannya diganti di Properti."))
        _reorder(b, a, name, tname, where)
        return k
    if a == TECH and (to == "pasok" or (to in ("objek", "bagian") and (ta == FLOW or tname == "energi"))):
        return switch(b, k, SUPPLY_SIDE)
    if to == "objek" and ta == TECH and b.tech(tname).supply:
        if a != TECH:
            raise EditError(T("Cabang ini tidak bisa menerima objek lain."))
        switch(b, k, SUPPLY_SIDE)
        _reorder(b, a, name, tname, where)
        return k
    if to == "objek":
        section, group = section_of(b, ta, tname), group_of(b, ta, tname)
    elif to == "proses":
        section, group = PROCESS, tname
    elif to == "kelompok":
        section, group = ta, tname
    elif to == "bagian":
        section, group = tname, ""
    else:
        raise EditError(T("Cabang ini tidak bisa menerima objek lain."))
    if KIND_OF[section] != a:
        raise EditError(T("{0} tidak bisa dipindahkan ke {1}.", cap(WORD[a]), SECTIONS[section]))
    if a == TECH:
        if not group:
            raise EditError(T("Letakkan teknologi di salah satu proses."))
        order = processes(b)
        b.tech(name).process, b.tech(name).supply = group, False
        b.folders[PROCESS] = order
    else:
        if a == FLOW:
            b.flow(name).kind = section
        b.placed.pop(f"{a}/{name}", None)
        if group:
            b.placed[f"{a}/{name}"] = group
    if to == "objek" and tname != name:
        _reorder(b, a, name, tname, where)
    return k


def _reorder(b, kind, name, other, where):
    if kind == ASSUMPTION:
        names = [n for n in assumptions(b) if n != name]
        names.insert(names.index(other) + (where == "sesudah"), name)
        rank = {n: i for i, n in enumerate(names)}
        for s, cells in b.cells.items():
            b.cells[s] = dict(sorted(cells.items(), key=lambda c: rank[c[0].name] if c[0].kind == ASSUMPTION else -1))
        return
    xs = _list(b, kind)
    x = next(x for x in xs if x.name == name)
    xs.remove(x)
    xs.insert(next(i for i, y in enumerate(xs) if y.name == other) + (where == "sesudah"), x)


# ---- Sifat objek ------------------------------------------------------------

def properties(b: Book, k: str) -> list:
    """Isi panel Properti: [{key, label, value, type, options, help}]."""
    what, a, name = split_key(k)
    text = lambda key_, label, value, help_="", **x: dict(key=key_, label=label, value=value, type="text", help=help_) | x
    pick = lambda key_, label, value, options, help_="", **x: dict(key=key_, label=label, value=value, type="pick", options=options, help=help_) | x
    if what == "proyek":
        return [text("name", T("Nama"), b.name), text("region", T("Wilayah"), b.region, T("Negara, perusahaan, atau pabrik yang dihitung.")),
                text("boundary", T("Batas model"), b.boundary, T("Proses yang masuk hitungan, dengan kata-kata sendiri."), long=True),
                text("first_year", T("Tahun data pertama"), str(b.first_year), T("Awal data historis.")),
                text("base_year", T("Tahun dasar"), str(b.base_year), T("Perhitungan mulai di sini. Kapasitas awal adalah keadaan tahun ini.")),
                text("start_year", T("Skenario mulai"), str(b.start_year), T("Sebelum tahun ini, semua skenario memakai Data dasar.")),
                text("end_year", T("Tahun akhir"), str(b.end_year)),
                text("money", T("Satuan uang"), Unit(b.money), T("Satuan hasil biaya, misalnya ribu USD.")),
                text("emission_unit", T("Satuan emisi"), b.emission_unit, T("Satuan hasil emisi, misalnya kt CO2.")),
                text("note", T("Keterangan"), b.note, long=True)]
    if what != "objek" or not exists(b, k):
        return []
    if a == ASSUMPTION:
        return []
    x = next(x for x in _list(b, a) if x.name == name)
    note = text("note", T("Keterangan"), x.note, long=True)
    flows = [f.name for f in b.flows]
    if a == FLOW:
        out = [pick("kind", T("Jenis"), x.kind, [[k_, cap(T(k_))] for k_ in FLOW_KINDS]), text("unit", T("Satuan"), x.unit, T("Satuan hasil perhitungan. Data boleh diisi dalam satuan lain."))]
        if x.kind == "energi" or x.fuel:
            out.append(pick("fuel", T("Bahan bakar acuan"), x.fuel, [["", T("(tidak ada)")]] + [[f.name, f.name] for f in b.fuels],
                            T("Nilai kalor dan faktor emisi diambil dari sini selama belum diisi sendiri.")))
        return out + [note]
    if a == TECH:
        return [pick("process", T("Proses"), x.process, [[p, p] for p in processes(b)]),
                pick("supply", T("Modul"), SUPPLY_SIDE if x.supply else DEMAND_SIDE, [[DEMAND_SIDE, cap(T(DEMAND_SIDE))], [SUPPLY_SIDE, cap(T(SUPPLY_SIDE))]],
                     T("Teknologi di Pasokan memasok energi untuk semua proses. Hasil hitungannya tidak berubah.")),
                pick("output", T("Produk utama"), x.output, [[f, f] for f in flows], T("Semua angka per satuan mengacu ke produk ini.")),
                text("capacity_unit", T("Satuan kapasitas"), x.capacity_unit, T("Kosong berarti satuan produk utama per tahun.")), note]
    if a == SUPPLIER:
        return [pick("flow", T("Aliran"), x.flow, [[f, f] for f in flows]), pick("kind", T("Jenis"), x.kind, [[k_, v[0]] for k_, v in SUPPLIER_TYPES.items()], SUPPLIER_TYPES[x.kind][1]), note]
    out, needs = [pick("type", T("Jenis"), x.type, [[t, T(t)] for t in LIMIT_TYPES], LIMIT_TYPES[x.type][0] if x.type in LIMIT_TYPES else "")], LIMIT_TYPES.get(x.type, ((), ()))[1]
    if "aliran" in needs:
        out.append(pick("flow", T("Aliran"), x.flow, [[f, f] for f in flows]))
    if "teknologi" in needs:
        extra = [PURCHASE, *(s.name for s in b.suppliers if s.flow == x.flow and s.kind != "rec")] if x.type == "pangsa teknologi" else []
        out.append(dict(key="techs", label=T("Teknologi"), value=x.techs, type="many", options=[t.name for t in b.techs] + extra,
                        help=T("Asal, lalu tujuan.") if x.type == "retrofit" else ""))
    if "campuran" in needs:
        out.append(pick("mix", T("Campuran"), x.mix, [[m, m] for m in dict.fromkeys(mixes(b, x.techs[0] if x.techs else None) + [x.mix])]))
    if x.type == BUDGET:
        out.append(text("first", T("Dari tahun"), str(x.first or ""), T("Kosong berarti tahun dasar.")))
        out.append(text("last", T("Sampai tahun"), str(x.last or ""), T("Kosong berarti tahun akhir.")))
    if x.type in EMISSION_TYPES:
        if b.plants:
            out.append(pick("joint", T("Cakupan pabrik"), "gabungan" if x.joint else "tiap", [["tiap", T("Tiap pabrik")], ["gabungan", T("Gabungan semua pabrik")]],
                            T("Tiap pabrik: setiap pabrik punya batasnya sendiri. Gabungan: satu batas untuk jumlah semua pabrik, dengan angka pabrik pertama, dan emisinya diturunkan di pabrik yang paling murah.")))
        out.append(dict(key="processes", label=T("Proses"), value=x.processes, type="many", options=processes(b), help=T("Kosong berarti seluruh model.")))
        out.append(pick("scope2", T("Termasuk Scope 2"), "ya" if x.scope2 else "tidak", [["ya", T("ya")], ["tidak", T("tidak")]]))
        if x.scope2:
            out.append(pick("basis", T("Basis Scope 2"), x.basis, [[k_, cap(T(k_))] for k_ in BASES], T("Lokasi memakai faktor emisi jaringan. Pasar memakai faktor emisi kontrak, dan hanya di sini REC berpengaruh.")))
        if x.gas == CO2E or b.co2e():
            out.append(pick("gas", T("Gas yang dibatasi"), x.gas, [[c, name] for name, c in SCOPES.items()], T("CO2e menambahkan CH4, N2O, dan gas proses ke CO2 yang dibatasi.")))
    return out + [note]


def label(b: Book) -> str:
    """Tanda untuk layar, gambar, dan kaki laporan bila keterangan proyek menyebut datanya ilustrasi."""
    return T("Angka ilustrasi") if re.search("ilustra(si|tion|tive)|illustra(tion|tive)", (b.note or "").casefold()) else ""


def _convert_surplus(b, f, unit):
    """Kelebihan produksi di salinan optimasi tersimpan dalam satuan alirannya, jadi ikut dikonversi."""
    if not any(r[0] == f.name for s in b.scenarios if s.detail for r in s.detail["surplus"]):
        return
    try:
        k = float(units.factor(f.unit, [units.Slot(unit, 1, f.name.casefold(), b.heat(f.name))]))
    except units.UnitError:
        return                                           # satuannya sejenis pun tidak; data lain akan ditandai salah
    for s in b.scenarios:
        if s.detail:
            s.detail["surplus"] = [[n, y, v * k if n == f.name else v] for n, y, v in s.detail["surplus"]]


def mixes(b: Book, tech=None) -> list:
    return list(dict.fromkeys(a.item for cells in b.cells.values() for a in cells
                              if a.kind == TECH and a.var in ("kebutuhan campuran", "pilihan campuran") and tech in (None, a.name)))


def set_property(b: Book, k: str, prop: str, value) -> str:
    what, a, name = split_key(k)
    if prop in ("name", T("Nama")):
        return rename(b, k, value)
    if what == "proyek":
        _set_project(b, prop, value)
        return k
    if prop not in {p["key"] for p in properties(b, k)}:
        raise EditError(T("Sifat ini tidak bisa diubah."))
    x = next(x for x in _list(b, a) if x.name == name)
    if prop == "scope2":
        value = value in (True, "ya")
    if prop == "joint":
        value = value in (True, "gabungan")
    value = value.strip() if isinstance(value, str) else value
    if prop in ("first", "last"):
        try:
            value = int(str(value or 0))
        except ValueError:
            raise EditError(T("'{0}' bukan tahun.", value)) from None
    if prop == "gas" and value not in SCOPES.values():
        raise EditError(T("'{0}' bukan pilihan. Pilihannya: {1}.", value, ", ".join(SCOPES)))
    if a == TECH and prop == "supply":
        return switch(b, k, value)
    if a == SUPPLIER and prop in ("flow", "kind"):
        _check_supplier(b, SupplierInfo(name, *((value, x.kind) if prop == "flow" else (x.flow, value))))
        for cells in b.cells.values():
            if prop == "flow":
                cells.pop(Addr(FLOW, x.flow, "pangsa", name), None)
            for c in [c for c in cells if c.kind == SUPPLIER and c.name == name and prop == "kind" and c.var not in SUPPLIER_TYPES[value][2]]:
                del cells[c]
    if prop in ("unit", "capacity_unit") and value:
        value = str(value).strip()
        _check_unit(value)
    if prop == "unit" and not value:
        raise EditError(T("Satuan belum diisi."))
    if a == FLOW and prop == "kind":
        b.placed.pop(f"{FLOW}/{name}", None)
    if a == TECH and prop == "process":
        b.folders[PROCESS] = processes(b)
    if a == TECH and prop == "output" and value != x.output:       # pangsa di produk lama tidak berlaku lagi
        for cells in b.cells.values():
            cells.pop(Addr(FLOW, x.output, "pangsa", name), None)
            main = cells.pop(Addr(TECH, name, "hasil", x.output), None)      # produk utama yang lama tidak menjadi hasil samping
            if main is not None:
                cells.setdefault(Addr(TECH, name, "hasil", value), main)
            for c, v in cells.items():
                if c.kind == TECH and c.name == name:
                    v.unit = _relabel(v.unit, x.output)
    if a == FLOW and prop == "unit":
        _convert_surplus(b, x, value)
    setattr(x, prop, value)
    if a == LIMIT:
        if prop == "type":
            valid = LIMIT_TYPES[value][2]
            for cells in b.cells.values():
                for c in [c for c in cells if c.kind == LIMIT and c.name == name and c.var not in valid]:
                    del cells[c]
        elif prop != "note":
            _check_limit(b, x)
    return k


def _set_project(b, prop, value):
    if prop in ("first_year", "base_year", "start_year", "end_year"):
        try:
            year = int(str(value).strip())
        except ValueError:
            raise EditError(T("'{0}' bukan tahun.", value)) from None
        got = {p: getattr(b, p) for p in ("first_year", "base_year", "start_year", "end_year")} | {prop: year}
        if prop == "base_year":                          # skenario ikut mulai setahun sesudah tahun dasar yang baru
            got["first_year"] = min(got["first_year"], year)
            got["start_year"] = max(got["start_year"], year + 1)
        if not 1900 <= got["first_year"] <= got["base_year"] < got["start_year"] <= got["end_year"] <= 2200:
            raise EditError(T("Urutannya harus: tahun data pertama, tahun dasar, skenario mulai, lalu tahun akhir."))
        for p, v in got.items():
            setattr(b, p, v)
        return
    if prop in ("money", "emission_unit"):
        what, dim = ("uang", "uang") if prop == "money" else ("emisi", "massa")
        try:
            parts, _ = units.parse(value, b.rates())
        except units.UnitError as e:
            raise EditError(str(e)) from None
        if len(parts) != 1 or parts[0].dim != dim:
            raise EditError(T("'{0}' bukan satuan {1}. Contoh: {2}.", value, T(what), Unit("ribu USD") if prop == 'money' else "kt CO2"))
    elif prop not in ("region", "boundary", "note"):
        raise EditError(T("Sifat ini tidak bisa diubah."))
    setattr(b, prop, str(value).strip())


# ---- Bahan bakar acuan dan mata uang ----------------------------------------

def add_row(b: Book, k: str, name: str) -> str:
    if k == "acuan":
        b.fuels.append(Fuel(clean_name(name, [f.name for f in b.fuels], T("Nama bahan bakar")), None, None, None, ""))
    elif k == "uang":
        b.currencies.append(Currency(clean_name(name, [c.code for c in b.currencies], T("Kode mata uang")).upper(), 1.0))
    else:
        raise EditError(T("Baris tidak bisa ditambah di sini."))
    return name


def delete_row(b: Book, k: str, name: str) -> None:
    if k == "acuan":
        used = [f.name for f in b.flows if f.fuel == name]
        if used:
            raise EditError(T("'{0}' masih menjadi acuan {1}.", name, ', '.join(used)))
        b.fuels = [f for f in b.fuels if f.name != name]
    elif k == "uang":
        if len(b.currencies) == 1:
            raise EditError(T("Proyek membutuhkan minimal satu mata uang."))
        b.currencies = [c for c in b.currencies if c.code != name]


# ---- Skenario ---------------------------------------------------------------

def _refs(b, name):
    return [s.name for s in b.scenarios if s.parent == name or name in s.sources]


def scenario(b: Book, do: str, name: str = "", /, **p) -> str:
    """Tambah, salin, ganti nama, hapus, urutkan, atau ubah sifat skenario. Mengembalikan nama yang perlu dipilih."""
    taken = [s.name for s in b.scenarios]
    if do == "tambah":
        new = clean_name(name, taken, T("Nama skenario"))
        sources = list(p.get("sources") or [])
        b.add_scenario(new, p.get("parent") or BASE, sources, p.get("mode") or OPTIMIZE)
        return new
    s = b.scenario(name)
    if s is None:
        raise EditError(T("'{0}' tidak bisa diubah.", name) if name == BASE else T("Skenario '{0}' tidak ada.", name))
    if do == "salin":
        new = deepcopy(s)
        new.name = _free(name, taken)
        b.scenarios.insert(b.scenarios.index(s) + 1, new)
        b.cells[new.name] = deepcopy(b.cells.get(name, {}))
        b.cells |= {layer(new.name, plant): deepcopy(b.cells[k]) for plant in b.plants if (k := layer(name, plant)) in b.cells}
        return new.name
    if do == "nama":
        from . import board
        new = clean_name(p["new"], [n for n in taken if n != name], T("Nama skenario"))
        _follow(b, scenario=lambda x: new if x.casefold() == name.casefold() else x)
        s.name = new
        def moved(key):                                    # lapisan pabrik ikut berganti nama
            s_, plant = unlayer(key)
            return key if s_ != name else layer(new, plant) if plant else new
        b.cells = {moved(k): v for k, v in b.cells.items()}
        for x in b.scenarios:
            x.parent = new if x.parent == name else x.parent
            x.sources = [new if n == name else n for n in x.sources]
        board.renamed(b, board.SCENARIO, name, new)
        from . import keuangan
        keuangan.renamed(b, keuangan.SCENARIO, name, new)
        return new
    if do == "hapus":
        if _refs(b, name):
            raise EditError(T("'{0}' masih menjadi induk atau sumber {1}. Ubah atau hapus dulu skenario itu.", name, ', '.join(_refs(b, name))))
        if said := [a for t, cells in b.cells.items() if unlayer(t)[0] != name for a, v in cells.items() if v.way == "rumus" and name.casefold() in map(str.casefold, references.scenarios_used(v.text))]:
            raise EditError(T("Skenario '{0}' masih dipakai rumus di {1}. Ubah dulu rumusnya.", name, J("; ", said[:3])))
        b.scenarios.remove(s)
        b.cells = {k: v for k, v in b.cells.items() if unlayer(k)[0] != name}
        return s.parent
    if do == "urut":
        i = b.scenarios.index(s)
        j = max(0, min(len(b.scenarios) - 1, i + p["by"]))
        b.scenarios.insert(j, b.scenarios.pop(i))
        return name
    if do == "mode":
        if p["mode"] not in MODES:
            raise EditError(T("Mode hitung tidak dikenal."))
        s.mode = p["mode"]
    elif do == "periode":
        if p["horizon"] not in HORIZONS:
            raise EditError(T("Periode optimasi tidak dikenal."))
        s.horizon = p["horizon"]
    elif do == "induk":
        s.parent = p["parent"]
    elif do == "gabungan":
        s.sources = [n for n in dict.fromkeys(p["sources"]) if n not in (name, BASE)]
    elif do == "catatan":
        s.note = str(p["note"]).strip()
    else:
        raise EditError(T("Perintah skenario tidak dikenal."))
    b.order(name)                                        # menolak pewarisan yang berputar
    for x in b.scenarios:
        b.order(x.name)
    return name


__all__ = ["OFFERS", "offer", "switch", "EditError", "Scenario", "add", "add_row", "copy", "delete", "delete_row", "exists", "inside", "move", "properties",
           "rename", "scenario", "set_property", "tree"]
