"""Yang disusun pengguna di atas hasil: dasbor (U-06), variabel sendiri (U-07), kalibrasi (H-06), dan diagram proses (D-08).

Semua fungsi mengubah atau membaca `Book`, jadi ikut tersimpan, bisa diurungkan, dan ikut berganti nama.
"""
from __future__ import annotations

from ..bahasa import T, formula as words, result_name
from .. import variables
from ..book import BASE, Book, UserVar, View
from ..schema import FLOW, PROJECT, SUPPLIER, TECH, Addr
from ..series import Value
from . import objects, results, table
from .objects import EditError
from .views import NAMES

SCENARIO, VARIABLE = "Skenario", "Variabel"
HEIGHTS = (160, 900)


# ---- Dasbor -----------------------------------------------------------------

def _tile(b, i):
    if not isinstance(i, int) or not 0 <= i < len(b.board):
        raise EditError(T("Gambar itu sudah tidak ada di dasbor."))
    return b.board[i]


def _size(w, h):
    return max(1, min(3, int(w))), max(HEIGHTS[0], min(HEIGHTS[1], int(h)))


def edit(b: Book, do: str, i: int | None = None, **p) -> int:
    """`do`: tambah, ubah, pindah, salin, atau hapus. Mengembalikan nomor gambarnya."""
    if do == "tambah":
        if p.get("what") not in NAMES:
            raise EditError(T("Tampilan ini tidak bisa disimpan ke dasbor."))
        w, h = _size(p.get("width", 1), p.get("height", 320))
        b.board.append(dict(title=str(p.get("title") or "").strip(), width=w, height=h, what=p["what"], choice=dict(p.get("choice") or {})))
        return len(b.board) - 1
    x = _tile(b, i)
    if do == "ubah":
        w, h = _size(p.get("width", x["width"]), p.get("height", x["height"]))
        x |= dict(width=w, height=h, title=str(p.get("title", x["title"])).strip()) | ({"choice": dict(p["choice"])} if "choice" in p else {})
    elif do == "pindah":
        to = max(0, min(len(b.board) - 1, int(p["to"])))
        b.board.insert(to, b.board.pop(i))
        return to
    elif do == "salin":
        b.board.insert(i + 1, x | dict(choice=dict(x["choice"])))
        return i + 1
    elif do == "hapus":
        b.board.pop(i)
        return min(i, len(b.board) - 1)
    else:
        raise EditError(T("Perintah dasbor tidak dikenal."))
    return i


def renamed(b: Book, kind: str, old: str, new: str) -> None:
    """Pilihan setiap gambar di dasbor mengikuti nama baru."""
    swap = lambda x: new if x == old else x
    part = {FLOW: "aliran", TECH: "teknologi", SUPPLIER: "pemasok", objects.PROCESS: "proses"}.get(kind)
    for t in b.board:
        c = t["choice"] = dict(t["choice"])
        if part and part in c.get("filters", {}):
            c["filters"] = c["filters"] | {part: swap(c["filters"][part])}
        if kind == SCENARIO:
            c |= {k: swap(c[k]) for k in ("scenario", "reference") if k in c}
            if "scenarios" in c:
                c["scenarios"] = [swap(s) for s in c["scenarios"]]
        if kind == VARIABLE and "measure" in c:
            c["measure"] = f"{results.OWN}{new}" if c["measure"] == f"{results.OWN}{old}" else c["measure"]
        if kind == FLOW:
            if "product" in c:
                c["product"] = swap(c["product"])
            if "refs" in c:
                c["refs"] = {swap(k): v for k, v in c["refs"].items()}
        if kind == TECH and "refs" in c:
            c["refs"] = {k: swap(v) for k, v in c["refs"].items()}


# ---- Variabel sendiri -------------------------------------------------------

def variable(b: Book, do: str, name: str = "", **p) -> str:
    x = next((v for v in b.variables if v.name == name), None)
    if do in ("ubah", "hapus") and x is None:
        raise EditError(T("Variabel '{0}' tidak ada.", name))
    if do == "hapus":
        users = [v.name for v in b.variables if v is not x and f"[{name}]" in v.formula]
        if users:
            raise EditError(T("'{0}' masih dipakai rumus {1}. Ubah dulu rumusnya.", name, ', '.join(users)))
        b.variables.remove(x)
        return ""
    if do not in ("tambah", "ubah"):
        raise EditError(T("Perintah variabel tidak dikenal."))
    new = objects.clean_name(p.get("new") or name, [v.name for v in b.variables if v is not x] + list(variables.names(b)), T("Nama variabel"))
    formula = words(str(p.get("formula") or "").strip(), "id", {v.name for v in b.variables} | {name})
    if not formula:
        raise EditError(T("Rumus belum diisi."))
    if x is None:
        b.variables.append(x := UserVar(new, "", "", ""))
    elif new != name:
        variables.renamed(b, "", name, new)
        formula = formula.replace(f"[{name}]", f"[{new}]")
        renamed(b, VARIABLE, name, new)
    x.name, x.formula, x.unit, x.note = new, formula, str(p.get("unit") or "").strip(), str(p.get("note") or "").strip()
    if wrong := variables.check(b, formula, new):
        raise EditError(wrong)
    return new


# ---- Kalibrasi --------------------------------------------------------------

def _factor(flow):
    return Addr(FLOW, flow, "faktor kalibrasi")


def calibrate(b: Book, do: str, rows: list, dec=",", name="", value="") -> None:
    """`do`: "statistik" menulis angka statistik `name`; "terapkan" memakai faktor yang disarankan; "lepas" kembali ke 100%."""
    if do == "statistik":
        name = name if b.flow(name) else result_name(name, "id")
        n = name.removeprefix("Emisi Scope ")
        a = Addr(PROJECT, "", f"statistik emisi Scope {n}") if name.startswith("Emisi Scope ") and b.flow(name) is None else Addr(FLOW, name, "statistik pemakaian")
        if a.kind == FLOW and b.flow(name) is None:
            raise EditError(T("'{0}' tidak ada.", name))
        if not str(value).strip():
            b.cells[BASE].pop(a, None)
            return
        table.edit(b, "proyek" if a.kind == PROJECT else objects.key(FLOW, name), BASE, [dict(id=table.row_id(a), col="nilai", v=value)], dec, 5)
        return
    if do not in ("terapkan", "lepas"):
        raise EditError(T("Perintah kalibrasi tidak dikenal."))
    done = 0
    for r in rows:
        if r["jenis"] == "aliran" and name in ("", r["nama"]):
            if do == "lepas":
                done += b.cells[BASE].pop(_factor(r["nama"]), None) is not None
            elif r["usulan"]:
                b.cells[BASE][_factor(r["nama"])] = Value("tetap", 100 * r["usulan"], unit="%", source=T("Kalibrasi terhadap statistik {0}", b.base_year))
                done += 1
    if not done:
        raise EditError(T("Belum ada faktor yang disarankan. Isi dulu angka statistiknya.") if do == "terapkan" else T("Belum ada faktor kalibrasi yang dipakai."))


# ---- Diagram proses ---------------------------------------------------------

def connections(b: Book, scenario: str) -> tuple:
    """(pemakaian, hasil): {teknologi: [aliran]} menurut data yang berlaku di satu skenario."""
    uses, makes, chain = {t.name: [] for t in b.techs}, {t.name: [t.output] for t in b.techs}, View(b, scenario).chain
    known = {f.name for f in b.flows}

    def put(where, tech, flow):
        if tech in where and flow in known and flow not in where[tech]:
            where[tech].append(flow)
    for s in reversed(chain):
        for a in b.cells.get(s, {}):
            if a.kind == TECH:
                if a.var in ("pemakaian", "efisiensi"):
                    put(uses, a.name, a.item)
                elif a.var == "pilihan campuran":
                    put(uses, a.name, a.sub)
                elif a.var == "hasil":
                    put(makes, a.name, a.item)
    return uses, makes


def diagram(b: Book, scenario: str) -> dict:
    """Proses, teknologi, dan aliran yang menghubungkannya."""
    uses, makes = connections(b, scenario)
    return dict(flows=[dict(n=f.name, kind=f.kind, unit=f.unit, k=objects.key(FLOW, f.name)) for f in b.flows],
                procs=[dict(n=p or T("(tanpa proses)"), p=p, k=f"proses:{p}", techs=[dict(n=t.name, k=objects.key(TECH, t.name), main=t.output, uses=uses[t.name], makes=makes[t.name])
                                                                    for t in b.techs if t.process == p]) for p in objects.processes(b)])
