"""Layar rumus (T6-2 sampai T6-5): daftar fungsi, saran nama saat mengetik, pratinjau, dan tautan Excel."""
from __future__ import annotations

from .. import links
from ..bahasa import J, T, Unit, english
from ..book import BASE, Book, View
from ..expression import FUNCTIONS, GROUPS
from ..schema import ASSUMPTION, PROJECT, SPEC, Addr
from . import table
from .table import title


def functions() -> dict:
    """Isi pemilih fungsi. Penjelasan lengkap setiap fungsi ada di panduan."""
    def args(f):
        turn = lambda x, i: x[i] if isinstance(x, tuple) else x
        out = [dict(n=n, x=x) for n, x in f.first]
        n = f.ready or f.least
        out += [dict(n=name, x=turn(x, i), ulang=True) for i in range(n) for name, x in f.again]
        return out + [dict(n=name, x=x, boleh=True) for name, x in f.last]
    return dict(kelompok=[[k, v] for k, v in GROUPS.items()],
                fungsi=[dict(n=name, k=f.group, t=f.about, isi=args(f), lagi=[dict(n=n, x=x if isinstance(x, str) else x[-1]) for n, x in f.again], polos=f.bare, contoh=f.example(name)) for name, f in FUNCTIONS.items()])


def names(b: Book, scenario: str, a: Addr, lang="id") -> list:
    """Yang bisa disisipkan ke rumus sel `a`: [teks di dalam kurung siku, jenis, cabang yang sama?]."""
    word = lambda v: (english(v) or v) if lang == "en" else v
    cap = lambda v: v[:1].upper() + v[1:]
    found = dict.fromkeys(x for cells in b.cells.values() for x in cells if SPEC.get((x.kind, x.var)) and SPEC[x.kind, x.var].form != "pilihan" and x != a)
    out = []
    for x in sorted(found, key=lambda x: (x.kind != ASSUMPTION, x[:2] != a[:2], x.kind != a.kind)):
        if x.kind == ASSUMPTION:
            out.append([x.name, T(x.kind), False])
        else:
            item = [word("Beli##pemasok").split("##")[0] if i == "(beli)" else i for i in (x.item, x.sub) if i]
            out.append([":".join([x.name or word(PROJECT), cap(word(x.var)), *item]), T(x.kind), x[:2] == a[:2]])
    return out


def now(b: Book, scenario: str, a: Addr) -> list | None:
    """Nilai sel itu sekarang, satu angka per tahun, dalam satuan yang tampil di tabel."""
    v, _ = b.find(scenario, a)
    got = View(b, scenario).series(a) if v is not None else None
    k = table._scale(b, a, v) if got else None
    return [got[y] / k if isinstance(got.get(y), (int, float)) else None for y in range(b.first_year, b.end_year + 1)] if k else None


def _follows(b: Book, name: str, scenario: str, a: Addr) -> bool:
    """Benar bila `name` mewarisi isi sel ini dari `scenario`, sehingga ScenarioValue ke sana akan berputar."""
    while name not in (BASE, scenario) and a not in b.cells.get(name, {}):
        name = b.scenario(name).parent
    return name == scenario


def options(b: Book, scenario: str, a: Addr, lang="id") -> dict:
    v, _ = b.find(scenario, a)
    unit = b.hint(a) if v is None or v.unit in ("", "*") and a.kind != ASSUMPTION else v.unit
    return dict(nama=names(b, scenario, a, lang), satuan=Unit(unit), judul=title(a), skenario=sorted((s.name for s in b.scenarios if s.name != scenario), key=lambda n: _follows(b, n, scenario, a)), dasar=scenario == BASE,
                deret=SPEC[a.kind, a.var].form == "deret", mulai=b.start_year, awal=b.first_year, akhir=b.end_year, sekarang=now(b, scenario, a))


def excel(b: Book) -> list:
    """Semua tautan ke Excel beserta sel yang memakainya."""
    where = {}
    for s, cells in b.cells.items():
        for a, v in cells.items():
            if v.way == "rumus" and ".xls" in v.text.lower():
                try:
                    for x in links.wanted(v.text):
                        where.setdefault(x, []).append(title(a))
                except ValueError:
                    pass
    return [dict(berkas=f, rentang=r, waktu=b.links.get(links.key(f, r), {}).get("waktu", ""), dipakai=J("; ", list(dict.fromkeys(w))[:3]), lagi=max(0, len(dict.fromkeys(w)) - 3)) for (f, r), w in where.items()]

