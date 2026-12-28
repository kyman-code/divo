"""Expression: pembaca rumus milik Divo dan semua fungsinya (T6).

Rumus diurai di sini, huruf demi huruf, menjadi pohon `Node`. Tidak ada bagian rumus yang dijalankan sebagai kode, jadi rumus
tidak bisa memerintah komputer (T6-6). Nilainya dihitung lewat `Scope`, yaitu sel tempat rumus itu berada.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from .bahasa import T


class SeriesError(ValueError):
    pass


class FormulaError(SeriesError):
    """`at` = (awal, akhir) letak salahnya di dalam teks rumus, untuk disorot di layar (T6-4)."""

    def __init__(self, text, at=None):
        super().__init__(text)
        self.at = at


class CycleError(FormulaError):
    """Rujukan melingkar."""


class PlaceError(FormulaError):
    """Fungsi yang tidak bisa dipakai di tempat ini, misalnya Growth di Data dasar."""


@dataclass
class Node:
    kind: str                       # angka | tahun | kata | rujukan | hitung | fungsi
    value: object = None
    parts: list = field(default_factory=list)
    at: tuple = (0, 0)


# ---- Daftar fungsi ---------------------------------------------------------------------------------
# Isian: (nama isian, contoh isinya). Dipakai pemilih fungsi, pesan kesalahan, dan uji; penjelasan lengkapnya di panduan.

GROUPS = {"pertumbuhan": T("Pertumbuhan"), "deret": T("Deret waktu"), "proyeksi": T("Proyeksi data lama"), "nilai": T("Nilai lain"), "cabang": T("Antar cabang"),
          "logika": T("Logika"), "hitungan": T("Hitungan"), "berkas": T("Satuan dan file")}
_YEAR, _VALUE, _RATE, _REF, _NUMBER, _TEST = T("Tahun"), T("Nilai##isian fungsi"), T("Laju per tahun"), T("Cabang dan variabelnya"), T("Angka##isian fungsi"), T("Syarat")


@dataclass
class Fn:
    group: str
    about: str
    first: list = field(default_factory=list)       # isian wajib
    again: list = field(default_factory=list)       # kelompok isian yang boleh diulang
    last: list = field(default_factory=list)        # isian pilihan di belakang
    least: int = 1                                  # banyaknya ulangan paling sedikit
    bare: bool = False                              # boleh ditulis tanpa kurung
    ready: int = 0                                  # banyaknya ulangan yang diisikan pemilih fungsi; 0 = sebanyak `least`

    def example(self, name) -> str:
        n = self.ready or self.least
        turn = lambda x, i: x[i] if isinstance(x, tuple) else x
        args = [x for _, x in self.first] + [turn(x, i) for i in range(n) for _, x in self.again]
        return f"{name}({', '.join(args)})" if args or not self.bare else name


_PAIR = [(_YEAR, ("2030", "2050", "2060", "2070", "2080")), (_VALUE, ("50", "80", "85", "88", "90"))]
_PAST = [(_YEAR, ("2018", "2020", "2023", "2025", "2026")), (_VALUE, ("90", "96", "105", "111", "115"))]
FUNCTIONS = {
    "Growth": Fn("pertumbuhan", T("Tumbuh dari nilai tahun dasar dengan laju tetap, atau laju yang berganti di tahun tertentu."), [(_RATE, "3%")], [(T("Mulai tahun"), ("2035", "2040", "2045", "2050")), (_RATE, ("1%", "0%", "0%", "0%"))], least=0),
    "GrowthAs": Fn("pertumbuhan", T("Tumbuh secepat variabel lain, misalnya permintaan yang mengikuti PDB."), [(_REF, "[PDB]")], last=[(T("Elastisitas"), "0.8")]),
    "Interp": Fn("deret", T("Garis lurus dari nilai tahun dasar ke nilai yang Anda tulis untuk tahun tertentu."), again=_PAIR, last=[(T("Laju sesudahnya"), "1%")], ready=2),
    "Step": Fn("deret", T("Berganti nilai sekaligus di tahun yang ditulis, lalu tetap sampai pergantian berikutnya."), again=_PAIR, ready=2),
    "Smooth": Fn("deret", T("Kurva mulus lewat titik-titik yang ditulis. Butuh paling sedikit tiga titik."), again=_PAIR, least=2),
    "Data": Fn("deret", T("Data per tahun apa adanya. Tahun yang tidak ditulis bernilai nol."), again=_PAIR, ready=2),
    "LinForecast": Fn("proyeksi", T("Garis tren lurus dari data lama."), again=_PAST, least=2, ready=3),
    "ExpForecast": Fn("proyeksi", T("Tren yang tumbuh dengan persentase tetap, dari data lama."), again=_PAST, least=2, ready=3),
    "LogisticForecast": Fn("proyeksi", T("Tren berbentuk huruf S dari data lama. Butuh paling sedikit empat titik."), again=[(_YEAR, ("2010", "2015", "2020", "2025", "2030")), (_VALUE, ("5", "15", "40", "60", "70"))], least=4),
    "BaseYearValue": Fn("nilai", T("Nilai di tahun dasar, untuk sel ini atau variabel lain."), last=[(_REF, "[PDB]")], bare=True),
    "PrevYearValue": Fn("nilai", T("Nilai tahun sebelumnya, untuk sel ini atau variabel lain."), last=[(_REF, "[PDB]")], bare=True),
    "Value": Fn("nilai", T("Nilai sel ini atau variabel lain di satu tahun tertentu."), [(_REF, "[PDB]"), (_YEAR, "2030")]),
    "BaselineValue": Fn("nilai", T("Nilai di skenario acuan, yaitu skenario yang langsung berinduk ke Data dasar."), last=[(_REF, "[PDB]")], bare=True),
    "ScenarioValue": Fn("nilai", T("Nilai sel ini di skenario lain."), [(T("Nama skenario"), "Acuan")], last=[(_YEAR, "2030")]),
    "Remainder": Fn("cabang", T("Sisa supaya jumlah sel ini dan tetangganya sama dengan total."), [(T("Total##isian fungsi"), "100")]),
    "Sum": Fn("cabang", T("Jumlah semua tetangga, atau jumlah sebuah variabel sejak tahun dasar."), last=[(_REF, "[PDB]")], bare=True),
    "Share": Fn("cabang", T("Pangsa sebuah variabel dari jumlahnya bersama tetangganya, dalam persen."), [(_REF, "[Produksi pabrik A]")]),
    "Parent": Fn("cabang", T("Nilai di cabang induknya, misalnya harga di aliran sebuah pemasok."), last=[(T("Variabel"), "harga")], bare=True),
    "If": Fn("logika", T("Memilih nilai menurut syarat."), [(_TEST, "Year < 2030"), (T("Bila benar"), "10"), (T("Bila salah"), "20")]),
    "And": Fn("logika", T("Benar bila semua syaratnya benar."), again=[(_TEST, ("Year >= 2030", "Year < 2040"))], least=2),
    "Or": Fn("logika", T("Benar bila salah satu syaratnya benar."), again=[(_TEST, ("Year < 2030", "Year >= 2040"))], least=2),
    "Not": Fn("logika", T("Membalik syarat."), [(_TEST, "Year < 2030")]),
    "Between": Fn("logika", T("Benar bila sebuah angka berada di antara dua batas."), [(_NUMBER, "Year"), (T("Batas bawah"), "2030"), (T("Batas atas"), "2040")]),
    "Choose": Fn("logika", T("Mengambil nilai ke-n dari sebuah daftar."), [(T("Urutan"), "2")], [(_VALUE, ("10", "20", "30"))], ready=3),
    "Lookup": Fn("logika", T("Membaca tabel: nilai yang bergantung pada variabel lain."), [(T("Cara"), "Linear"), (_NUMBER, "[PDB]")], [(T("Bila bernilai"), ("100", "200", "300")), (T("Hasilnya"), ("10", "20", "25"))], ready=2),
    "Min": Fn("hitungan", T("Angka terkecil."), again=[(_NUMBER, ("50", "80"))], ready=2),
    "Max": Fn("hitungan", T("Angka terbesar."), again=[(_NUMBER, ("50", "80"))], ready=2),
    "Constrain": Fn("hitungan", T("Menahan angka di antara dua batas."), [(_NUMBER, "120"), (T("Batas bawah"), "0"), (T("Batas atas"), "100")]),
    "Abs": Fn("hitungan", T("Angka tanpa tanda minus."), [(_NUMBER, "-5")]),
    "Round": Fn("hitungan", T("Membulatkan ke bilangan bulat, atau ke pangkat sepuluh yang dipilih."), [(_NUMBER, "12.345")], last=[(T("Pangkat sepuluh"), "-2")]),
    "Floor": Fn("hitungan", T("Membulatkan ke bawah."), [(_NUMBER, "2.8")]),
    "Ceil": Fn("hitungan", T("Membulatkan ke atas."), [(_NUMBER, "2.2")]),
    "Int": Fn("hitungan", T("Membuang angka di belakang koma."), [(_NUMBER, "2.8")]),
    "Sqrt": Fn("hitungan", T("Akar kuadrat."), [(_NUMBER, "16")]),
    "Ln": Fn("hitungan", T("Logaritma natural."), [(_NUMBER, "10")]),
    "Log": Fn("hitungan", T("Logaritma basis 10."), [(_NUMBER, "100")]),
    "Exp": Fn("hitungan", T("Bilangan e dipangkatkan."), [(_NUMBER, "1")]),
    "ConvUnits": Fn("berkas", T("Pengali untuk mengubah satu satuan ke satuan lain."), [(T("Dari satuan"), "GWh"), (T("Ke satuan"), "GJ")]),
    "Excel": Fn("berkas", T("Membaca satu sel dari berkas Excel. Divo menyimpan salinannya di proyek."), [(T("Nama berkas"), "data.xlsx"), (T("Sel"), "Sheet1!B2")]),
}
SERIES = ("Interp", "Step", "Smooth", "Data", "LinForecast", "ExpForecast", "LogisticForecast")
WORDS = {"baseyear": "BaseYear", "firstscenarioyear": "FirstScenarioYear", "lasthistoricalyear": "LastHistoricalYear", "endyear": "EndYear", "true": "True", "false": "False"}
YEAR = ("tahun", "year")
_BY = {n.lower(): n for n in FUNCTIONS}
_COMPARE = {"<>": lambda a, b: not _equal(a, b), "!=": lambda a, b: not _equal(a, b), "<=": lambda a, b: a <= b or _equal(a, b), ">=": lambda a, b: a >= b or _equal(a, b),
            "==": lambda a, b: _equal(a, b), "=": lambda a, b: _equal(a, b), "<": lambda a, b: a < b and not _equal(a, b), ">": lambda a, b: a > b and not _equal(a, b)}
RESERVED = {*_BY, *WORDS, *YEAR, "and", "or", "not"}


def _equal(a, b) -> bool:
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


# ---- Membaca rumus ---------------------------------------------------------------------------------

_NUM = re.compile(r"(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")
_COMMA = re.compile(r"(?:\d+(?:,\d+)?|,\d+)(?:[eE][+-]?\d+)?")
_WORD = re.compile(r"[^\W\d]\w*")
_BRANCH = re.compile(r"[^\W\d][\w .&-]*?\s*:\s*[^\W\d]\w*")
_RANGE = re.compile(r"\s*(?:\"|(?:[^,;()]*!)?\$?[A-Za-z]{1,3}\$?\d+:\$?[A-Za-z]{1,3}\$?\d+\s*[,;)])")
_FILE = re.compile(r"""\s*("[^"]+"|[^,;()"\[\]]+?\.xls[xm])\s*[,;]""", re.I)


class _Reader:
    def __init__(self, text, known=None):
        self.raw = str(text)
        self.text, self.i, self.known, self.swaps, self.depth = self.raw, len(self.raw) - len(self.raw.lstrip().lstrip("=").lstrip()), known, [], 0
        if len(self.raw) > 2000:
            raise FormulaError(T("Rumus terlalu panjang."))
        self.semi = ";" in re.sub(r"\[[^\]]*\]|\"[^\"]*\"", "", self.raw)         # titik koma sebagai pemisah: koma menjadi tanda desimal

    def wrong(self, says, at=None, example=""):
        at = at or (min(self.i, len(self.text)), min(self.i + 1, len(self.text)))
        return FormulaError(J2(says, near(self.text, at), example), at)

    def space(self):
        while self.i < len(self.text) and self.text[self.i].isspace():
            self.i += 1
        return self.i

    def peek(self, *marks):
        self.space()
        return next((m for m in marks if self.text.startswith(m, self.i)), "")

    def word(self):
        self.space()
        m = _WORD.match(self.text, self.i)
        return m[0] if m else ""

    def read(self) -> Node:
        if not self.text[self.i:].strip():
            raise FormulaError(T("Rumusnya masih kosong. Contoh: {0}", "Interp(2030, 50, 2050, 80)"), (0, len(self.text)))
        n = self.either()
        if self.space() < len(self.text):
            raise self.stray()
        return n

    def stray(self):
        c = self.text[self.i]
        if c == ")":
            return self.wrong(T("Kurung tutupnya kelebihan satu."))
        if c in ",;":
            before = re.search(r"\d\s*$", self.text[:self.i]) and re.match(r"[,;]\d", self.text[self.i:])
            return self.wrong(T("Rumus '{0}' memakai koma. Tulis desimal dengan titik, misalnya 0.5.", self.text) if before else T("Koma hanya dipakai di dalam kurung sebuah fungsi."))
        if _WORD.match(c) or c.isdigit() or c in "([":
            return self.wrong(T("Ada tanda hitung yang kurang di sini, misalnya + atau *."))
        return self.wrong(T("Tanda '{0}' tidak didukung di dalam rumus.", c))

    def chain(self, below, words):
        self.depth += 1
        if self.depth > 60:
            raise FormulaError(T("Kurung di rumus ini bertumpuk terlalu banyak."))
        a = below()
        while True:
            w = self.word()
            if w.lower() not in words:
                self.depth -= 1
                return a
            self.i += len(w)
            b = below()
            a = Node("hitung", w.lower(), [a, b], (a.at[0], b.at[1]))

    def either(self):
        return self.chain(self.both, ("or",))

    def both(self):
        return self.chain(self.negate, ("and",))

    def negate(self):
        at, w = self.space(), self.word()
        if w.lower() == "not" and not self.bare_name():
            self.i += len(w)
            a = self.negate()
            return Node("hitung", "not", [a], (at, a.at[1]))
        return self.compare()

    def compare(self):
        a = self.add()
        op = self.peek(*_COMPARE)
        if op:
            self.i += len(op)
            b = self.add()
            a = Node("hitung", op, [a, b], (a.at[0], b.at[1]))
            if self.peek(*_COMPARE):
                raise self.wrong(T("Bandingkan dua angka saja, lalu gabungkan dengan And."), None, "Year >= 2030 And Year < 2040")
        return a

    def add(self):
        a = self.times()
        while op := self.peek("+", "-"):
            self.i += 1
            b = self.times()
            a = Node("hitung", op, [a, b], (a.at[0], b.at[1]))
        return a

    def times(self):
        a = self.sign()
        while (op := self.peek("**", "*", "/")) and op != "**":
            self.i += 1
            b = self.sign()
            a = Node("hitung", op, [a, b], (a.at[0], b.at[1]))
        return a

    def sign(self):
        at, op = self.space(), self.peek("+", "-")
        if op:
            self.i += 1
            self.depth += 1
            if self.depth > 60:
                raise FormulaError(T("Kurung di rumus ini bertumpuk terlalu banyak."))
            a = self.sign()
            self.depth -= 1
            return Node("hitung", "0" + op, [a], (at, a.at[1]))
        return self.power()

    def power(self):
        a = self.percent()
        if op := self.peek("**", "^"):
            self.i += len(op)
            b = self.sign()
            a = Node("hitung", "^", [a, b], (a.at[0], b.at[1]))
        return a

    def percent(self):
        a = self.atom()
        while self.peek("%"):
            self.i += 1
            a = Node("hitung", "%", [a], (a.at[0], self.i))
        return a

    def atom(self):
        at = self.space()
        if at >= len(self.text):
            raise self.wrong(T("Rumusnya tidak bisa dibaca sampai selesai, masih ada yang kurang di ujungnya."), (max(0, at - 1), at))
        c = self.text[at]
        if c == "(":
            self.i += 1
            a = self.either()
            if not self.peek(")"):
                raise self.stray() if self.space() < len(self.text) and self.text[self.i] not in ",;" else self.wrong(T("Kurung ini belum ditutup."), (at, at + 1))
            self.i += 1
            return a
        if c == "[":
            end = self.text.find("]", at)
            if end < 0:
                raise self.wrong(T("Kurung siku ini belum ditutup."), (at, at + 1), "[Harga karbon] * 0.5")
            self.i, inner = end + 1, self.text[at + 1:end].strip()
            if not inner or "[" in inner:
                raise self.wrong(T("Tulis satu nama di dalam kurung siku."), (at, end + 1), "[Harga karbon] * 0.5")
            return Node("rujukan", inner, at=(at, end + 1))
        m = (_COMMA if self.semi else _NUM).match(self.text, at)
        if m:
            self.i = m.end()
            if self.semi and "," in m[0]:
                self.swaps.append((at, self.i, m[0].replace(",", ".")))
            return Node("angka", float(m[0].replace(",", ".")), at=(at, self.i))
        name = self.bare_name()
        if name:
            self.i += name[0]
            self.swaps.append((at, self.i, f"[{name[1]}]"))
            return Node("rujukan", name[1], at=(at, self.i))
        if self.known and (m := _BRANCH.match(self.text, at)):       # nama cabang yang salah ketik: dijelaskan saat rujukannya dicari
            self.i = m.end()
            self.swaps.append((at, self.i, f"[{m[0]}]"))
            return Node("rujukan", m[0], at=(at, self.i))
        w = self.word()
        if not w:
            raise self.wrong(T("Di sini seharusnya ada angka, nama, atau fungsi."), (at, at + 1))
        self.i += len(w)
        low, at = w.lower(), (at, self.i)
        if low in YEAR:
            self.swaps.append((*at, "tahun"))
            return Node("tahun", at=at)
        if low in WORDS:
            self.swaps.append((*at, WORDS[low]))
            return Node("kata", WORDS[low], at=at)
        if low in _BY:
            return self.function(_BY[low], at)
        if self.peek("("):
            from difflib import get_close_matches
            like = get_close_matches(low, _BY, 1, .6)
            raise self.wrong(T("Fungsi '{0}' tidak didukung. Mungkin maksudnya {1}?", w, _BY[like[0]]) if like else T("Fungsi '{0}' tidak didukung. Tombol fx menampilkan semua fungsi yang ada.", w), at)
        raise FormulaError(T("Rumus '{0}': tulis nama asumsi di dalam kurung siku, misalnya [{1}].", self.text, w), at)

    def bare_name(self):
        """Nama cabang atau asumsi yang ditulis tanpa kurung siku: (panjang, isi kurung sikunya)."""
        if not self.known:
            return None
        self.space()
        got = self.known(self.text, self.i)
        return got if got and self.text[self.i:self.i + got[0]].lower() not in RESERVED else None

    def function(self, name, at):
        f = FUNCTIONS[name]
        self.swaps.append((*at, name))
        if not self.peek("("):
            if f.bare:
                return Node("fungsi", name, [], at)
            raise self.wrong(T("{0} harus diikuti kurung berisi isiannya.", name), at, f.example(name))
        open_ = self.space()
        self.i += 1
        if name in ("ConvUnits", "Excel", "ScenarioValue"):
            args = self.plain(name, open_)
        else:
            args, kind = [], None
            if name in SERIES and (m := _FILE.match(self.text, self.i)):
                args.append(Node("teks", m[1].strip().strip('"'), at=(m.start(1), m.end(1))))
                self.i = m.end(1)
                kind = "excel"
            elif name == "Lookup":
                w, start = self.word(), self.space()
                if w.lower() not in ("linear", "step"):
                    raise self.wrong(T("Isian pertama Lookup adalah caranya: Linear atau Step."), (start, start + max(1, len(w))), f.example(name))
                self.i += len(w)
                self.swaps.append((start, self.i, w.capitalize()))
                args.append(Node("teks", w.lower(), at=(start, self.i)))
            while not (self.peek(")") and not args):
                if args:
                    if self.peek(")"):
                        break
                    if not self.peek(",", ";"):
                        raise self.wrong(T("Kurung ini belum ditutup."), (open_, open_ + 1), f.example(name)) if self.space() >= len(self.text) else self.stray()
                    self.comma()
                if self.peek(",", ";", ")"):
                    raise self.wrong(T("Isian {0} ke-{1} masih kosong.", name, len(args) + 1), None, f.example(name))
                text = name == "Parent" or kind and (len(args) == 1 or len(args) == 2 and _RANGE.match(self.text, self.i))
                args.append(self.raw_arg(open_, name) if text else self.either())
        self.i += 1
        node = Node("fungsi", name, args, (at[0], self.i))
        self.count(node, f)
        return node

    def comma(self):
        if self.text[self.i] == ";":
            self.swaps.append((self.i, self.i + 1, ","))
        self.i += 1

    def raw_arg(self, open_, name):
        """Isian yang bukan angka: satuan, nama berkas, rentang, atau nama skenario."""
        at = self.space()
        if self.text[at:at + 1] in ('"', "["):
            end = self.text.find({'"': '"', "[": "]"}[self.text[at]], at + 1)
            if end < 0:
                raise self.wrong(T("Kurung ini belum ditutup."), (at, at + 1))
            self.i = end + 1
            return Node("teks", self.text[at + 1:end].strip(), at=(at, self.i))
        depth = 0
        while self.i < len(self.text) and not (depth == 0 and self.text[self.i] in ",;)"):
            depth += {"(": 1, ")": -1}.get(self.text[self.i], 0)
            self.i += 1
        if self.i >= len(self.text):
            raise self.wrong(T("Kurung ini belum ditutup."), (open_, open_ + 1), FUNCTIONS[name].example(name))
        end = at + len(self.text[at:self.i].rstrip())
        return Node("teks", self.text[at:end], at=(at, end))

    def plain(self, name, open_):
        args = []
        while True:
            args.append(self.either() if name == "ScenarioValue" and args else self.raw_arg(open_, name))
            if args[-1].kind == "teks" and not args[-1].value:
                raise self.wrong(T("Isian {0} ke-{1} masih kosong.", name, len(args)), args[-1].at, FUNCTIONS[name].example(name))
            if not self.peek(",", ";"):
                break
            self.comma()
        if not self.peek(")"):
            raise self.wrong(T("Kurung ini belum ditutup."), (open_, open_ + 1), FUNCTIONS[name].example(name))
        return args

    def count(self, node, f):
        """Banyaknya isian setiap fungsi, dan isian yang harus berupa rujukan."""
        name, a, n = node.value, node.parts, len(node.parts)
        bad = lambda says, at=node.at: self.wrong(says, at, f.example(name))
        ref = lambda i: i < n and a[i].kind == "rujukan"
        if name in SERIES:
            if a and a[0].kind == "teks":
                if not 2 <= n <= (4 if name == "Interp" else 3):
                    raise bad(T("{0} dari Excel membutuhkan nama berkas dan rentangnya.", name))
                return
            if n == 1 and ref(0):
                return
            pairs, extra = divmod(n, 2)
            if pairs < f.least:
                raise bad(T("{0} membutuhkan paling sedikit {1} pasang tahun dan nilai.", name, f.least))
            if extra and name == "Interp" and a[-1].kind == "angka" and 1800 <= a[-1].value <= 2500:
                raise bad(T("Tahun {0} belum punya nilai.", format(a[-1].value, "g")), a[-1].at)
            if extra and name != "Interp":
                raise bad(T("{0} berisi pasangan tahun dan nilai, jadi isiannya harus genap. Yang terakhir belum punya pasangan.", name), a[-1].at)
        elif name == "Growth":
            if n % 2 == 0:
                raise bad(T("Growth berisi satu laju, lalu boleh ditambah pasangan tahun mulai dan laju barunya."))
        elif name == "If":
            if n < 3 or n % 2 == 0:
                raise bad(T("If berisi pasangan syarat dan nilai, lalu satu nilai bila tidak ada syarat yang benar."))
        elif name == "Lookup":
            if n < 4 or n % 2:
                raise bad(T("Lookup berisi cara, angka yang dicari, lalu pasangan angka dan hasilnya."))
        elif name == "Value":
            if not 1 <= n <= 2 or n == 2 and not ref(0):
                raise bad(T("Value berisi tahun, atau cabang dan variabelnya lalu tahun."))
        elif name == "Sum":
            if n > 3 or n and not ref(0):
                raise bad(T("Sum berisi cabang dan variabelnya, lalu boleh ditambah tahun. Untuk menjumlahkan tetangga, tulis Sum tanpa isian."))
        else:
            lo = len(f.first) + f.least * len(f.again)
            hi = 99 if f.again else lo + len(f.last)
            if name == "Constrain":
                lo, hi = 2, 3
            if not lo <= n <= hi:
                raise bad(T("{0} membutuhkan {1} isian, tetapi yang tertulis {2}.", name, lo if lo == hi else T("{0} sampai {1}", lo, hi) if hi < 99 else T("paling sedikit {0}", lo), n))
            if name in ("GrowthAs", "Share", "BaseYearValue", "PrevYearValue", "BaselineValue") and n and not ref(0):
                raise bad(T("Isian pertama {0} harus cabang dan variabelnya, di dalam kurung siku.", name), a[0].at)


def near(text, at) -> str:
    """Potongan rumus di sekitar letak yang salah."""
    a, z = at
    if z - a < 12:
        a, z = max(0, a - 8), min(len(text), z + 8)
    return ("…" if a > 0 else "") + text[a:min(z, a + 50)].strip() + ("…" if min(z, a + 50) < len(text) else "")


def J2(says, where, example=""):
    says = T("{0} Letaknya di '{1}'.", says, where) if where and where not in str(says) else says
    return T("{0} Contoh: {1}", says, example) if example else says


def compile_formula(text: str, known=None) -> Node:
    """Mengurai rumus menjadi pohon. Yang tidak dikenal ditolak dengan letak salahnya; tidak ada yang dijalankan sebagai kode."""
    return _Reader(text, known).read()


def tidy(text: str, known=None) -> tuple:
    """(rumus dalam tulisan baku, pohonnya): nama diberi kurung siku, nama fungsi seperti di daftar, dan pemisah serta desimal seragam."""
    r = _Reader(text, known)
    tree, out = r.read(), r.text
    for a, z, new in sorted(set(r.swaps), reverse=True):
        out = out[:a] + new + out[z:]
    out = out.strip().lstrip("=").strip()
    return out, compile_formula(out)


def walk(node):
    yield node
    for p in node.parts:
        yield from walk(p)


def formula_names(text: str) -> list:
    return [m.strip() for m in re.findall(r"\[([^\[\]]*)\]", str(text))]


# ---- Menghitung ------------------------------------------------------------------------------------

class Scope:
    """Tempat rumus berada. Kelas ini cukup untuk rumus yang hanya berisi angka, tahun, dan nama; `book.CellScope` untuk data di pohon."""
    base = start = end = None       # tahun dasar, tahun skenario pertama, tahun akhir
    implicit = False                # nilai tahun dasar otomatis menjadi titik awal: hanya di skenario

    def __init__(self, lookup=None, root=None):
        self.lookup, self.memo, self.root = lookup, {}, root

    def ref(self, inner, year):
        if self.lookup is None:
            raise SeriesError(T("[{0}] tidak dikenal. Pilih namanya dari daftar.", inner))
        return self.lookup(inner, year)

    def _cell(self, *_):
        raise SeriesError(T("Fungsi ini hanya bisa dipakai di data, bukan di rumus ini."))
    own = own_base = points = neighbors = share = parent = baseline = other = excel = convert = _cell


def _eval(tree, year, lookup):
    return evaluate(tree, year, Scope(lookup))


def evaluate(n: Node, y, s: Scope) -> float:
    try:
        out = _value(n, y, s)
    except FormulaError as e:
        if e.at is None:                                 # kesalahan yang ditemukan di luar pengurai belum tahu letaknya
            e.at = n.at
        raise
    except ZeroDivisionError:
        raise FormulaError(T("Rumus membagi dengan nol di tahun {0}.", y), n.at) from None
    except OverflowError:
        raise FormulaError(T("Hasil rumus terlalu besar di tahun {0}.", y), n.at) from None
    except SeriesError as e:
        raise FormulaError(e.args[0], n.at) from None
    if isinstance(out, complex) or out != out or out in (math.inf, -math.inf):
        raise FormulaError(T("Rumus tidak menghasilkan angka di tahun {0}.", y), n.at)
    return out


def _value(n, y, s):
    if n.kind == "angka":
        return n.value
    if n.kind == "tahun":
        return float(y)
    if n.kind == "rujukan":
        return s.ref(n.value, y)
    if n.kind == "kata":
        if n.value in ("True", "False"):
            return float(n.value == "True")
        if s.base is None:
            s._cell()
        return float({"BaseYear": s.base, "FirstScenarioYear": s.start, "LastHistoricalYear": s.start - 1, "EndYear": s.end}[n.value])
    if n.kind == "hitung":
        op, a = n.value, evaluate(n.parts[0], y, s)
        if len(n.parts) == 1:
            return -a if op == "0-" else a if op == "0+" else a / 100 if op == "%" else float(a == 0)
        if op in ("and", "or"):                          # sisi kanan tidak dihitung bila sudah pasti
            return float(bool(a and evaluate(n.parts[1], y, s))) if op == "and" else float(bool(a or evaluate(n.parts[1], y, s)))
        b = evaluate(n.parts[1], y, s)
        if op in _COMPARE:
            return float(_COMPARE[op](a, b))
        return a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else a / b if op == "/" else a ** b
    return _CALL[n.value](n, y, s) if n.value in _CALL else _series(n, y, s)


def _args(n, y, s):
    return [evaluate(p, y, s) for p in n.parts]


def _whole_year(p, y, s) -> int:
    """Isian tahun: bilangan bulat antara 1800 dan 2500."""
    x = evaluate(p, y, s)
    if x != int(x) or not 1800 <= x <= 2500:
        raise FormulaError(T("'{0}' bukan tahun. Isian ini harus berupa tahun, misalnya 2030.", format(x, "g")), p.at)
    return int(x)


def _need_scenario(n, s):
    if s.base is None:
        s._cell()
    if not s.implicit:
        raise PlaceError(T("{0} berangkat dari nilai tahun dasar, jadi hanya bisa dipakai di skenario. Di Data dasar, tulis titiknya sendiri, misalnya Interp({1}, 100, 3%).", n.value, s.base), n.at)


def _base_value(n, s) -> float:
    x = s.own_base()
    if x is None:
        raise FormulaError(T("{0} membutuhkan nilai tahun dasar. Isi dulu data ini di Data dasar.", n.value), n.at)
    return x


def _growth(n, y, s):
    _need_scenario(n, s)
    out, p = _base_value(n, s), n.parts
    turns = [_whole_year(x, y, s) for x in p[1::2]]
    if sorted(set(turns)) != turns:
        raise FormulaError(T("Tahun di Growth harus berurutan dan tidak berulang."), n.at)
    for t in range(s.base + 1, y + 1):
        i = sum(t >= at for at in turns)
        out *= 1 + evaluate(p[2 * i], t, s)
    return out


def _growth_as(n, y, s):
    _need_scenario(n, s)
    start, now, e = evaluate(n.parts[0], s.base, s), evaluate(n.parts[0], y, s), evaluate(n.parts[1], y, s) if len(n.parts) > 1 else 1.0
    if not start or now / start <= 0 and e != 1:
        raise FormulaError(T("GrowthAs tidak bisa menghitung laju: nilai rujukannya nol atau berganti tanda."), n.at)
    return _base_value(n, s) * (now / start) ** e


def _points(n, s) -> dict:
    """{tahun: nilai} yang ditulis di fungsi deret waktu, dari isiannya, dari Excel, atau dari variabel lain."""
    if id(n) in s.memo:
        return s.memo[id(n)]
    p = n.parts
    if p[0].kind == "teks":
        last = p[-1].kind != "teks"
        pts = s.excel(p[0].value, *(x.value for x in p[1:len(p) - last]), pairs=True)
    elif len(p) == 1:
        pts = s.points(p[0].value)
    else:
        pts, before = {}, None
        for a, b in zip(p[::2], p[1::2]):
            t = _whole_year(a, s.base or 0, s)
            if before is not None and t <= before:
                raise FormulaError(T("Tahun {0} harus sesudah {1}. Tulis tahunnya berurutan.", t, before), a.at)
            pts[t] = evaluate(b, t, s)
            before = t
    s.memo[id(n)] = pts
    return pts


def _start(n, y, s) -> dict:
    """Titik-titik beserta titik awalnya. Di skenario, nilai tahun dasar selalu menjadi titik awal bila fungsinya berdiri sendiri."""
    pts = _points(n, s)
    if not s.implicit or not pts:
        return pts
    if n is s.root:
        first = s.own_base()
        if first is None:
            return pts
        return {s.base: first} | {t: x for t, x in pts.items() if t > s.base}
    if y < min(pts):
        raise FormulaError(T("Di dalam rumus lain, {0} harus dimulai dari tahun dasar. Tulis titik awalnya, misalnya {0}(BaseYear, BaseYearValue, {1}, …).", n.value, min(pts)), n.at)
    return pts


def _series(n, y, s):
    name = n.value
    if name == "Data":
        return _points(n, s).get(y, 0.0)
    if name in _FORECAST:
        key = (id(n), "tren")
        if key not in s.memo:
            s.memo[key] = _FORECAST[name](n, _points(n, s))
        return s.memo[key](y)
    pts = _start(n, y, s)
    ts = sorted(pts)
    if name == "Smooth":
        return _smooth(n, pts, ts, y, s)
    if y <= ts[0]:
        return pts[ts[0]]
    if y >= ts[-1]:
        out = pts[ts[-1]]
        rate = len(n.parts) > 1 and n.parts[-1].kind != "teks" and (n.parts[0].kind == "teks" or len(n.parts) % 2 == 1)
        if name == "Interp" and rate:
            for t in range(ts[-1] + 1, y + 1):
                out *= 1 + evaluate(n.parts[-1], t, s)
        return out
    a = max(t for t in ts if t <= y)
    if name == "Step" or a == y:
        return pts[a]
    z = min(t for t in ts if t > y)
    return pts[a] + (pts[z] - pts[a]) * (y - a) / (z - a)


def _smooth(n, pts, ts, y, s):
    if len(ts) < 3:
        raise FormulaError(T("Smooth membutuhkan paling sedikit tiga titik, termasuk nilai tahun dasar."), n.at)
    if y <= ts[0] or y >= ts[-1]:                        # di luar titik-titiknya kurva pangkat tinggi bisa melonjak, jadi ditahan
        return pts[ts[0] if y <= ts[0] else ts[-1]]
    key = (id(n), "kurva")
    if key not in s.memo:
        import numpy as np
        mid, wide = (ts[0] + ts[-1]) / 2, (ts[-1] - ts[0]) / 2
        s.memo[key] = np.polyfit([(t - mid) / wide for t in ts], [pts[t] for t in ts], min(len(ts) - 1, 4)), mid, wide
    c, mid, wide = s.memo[key]
    out = 0.0
    for k in c:
        out = out * ((y - mid) / wide) + float(k)
    return out


def _line(xs, ys) -> tuple:
    """Regresi garis lurus: (kemiringan, nilai di x = 0)."""
    mx, my = math.fsum(xs) / len(xs), math.fsum(ys) / len(ys)
    m = math.fsum((x - mx) * (v - my) for x, v in zip(xs, ys)) / math.fsum((x - mx) ** 2 for x in xs)
    return m, my - m * mx


def _enough(n, pts, least):
    if len(pts) < least:
        raise FormulaError(T("{0} membutuhkan paling sedikit {1} pasang tahun dan nilai.", n.value, least), n.at)


def _linear(n, pts):
    _enough(n, pts, 2)
    m, c = _line(list(pts), list(pts.values()))
    return lambda y: m * y + c


def _exponential(n, pts):
    _enough(n, pts, 2)
    if min(pts.values()) <= 0:
        raise FormulaError(T("ExpForecast membutuhkan nilai yang semuanya lebih dari nol."), n.at)
    t0 = min(pts)
    m, c = _line([t - t0 for t in pts], [math.log(v) for v in pts.values()])
    return lambda y: math.exp(m * (y - t0) + c)


def _logistic(n, pts):
    _enough(n, pts, 4)
    ts = sorted(pts)
    a, b, mid = pts[ts[0]], pts[ts[-1]], ts[1:-1]
    if not all(min(a, b) < pts[t] < max(a, b) for t in mid):
        raise FormulaError(T("LogisticForecast membutuhkan nilai yang naik atau turun terus; semua nilai di tengah harus berada di antara nilai pertama dan terakhir."), n.at)
    m, c = _line([t - ts[0] for t in mid], [math.log((b - a) / (pts[t] - a) - 1) for t in mid])

    def out(y):
        e = m * (y - ts[0]) + c
        return a if e > 700 else a + (b - a) / (1 + math.exp(e))
    return out


_FORECAST = {"LinForecast": _linear, "ExpForecast": _exponential, "LogisticForecast": _logistic}


def _if(n, y, s):
    p = n.parts
    for test, then in zip(p[:-1:2], p[1::2]):
        if evaluate(test, y, s):
            return evaluate(then, y, s)
    return evaluate(p[-1], y, s)


def _between(n, y, s):
    x, lo, hi = _args(n, y, s)
    if hi < lo:
        raise FormulaError(T("Batas atasnya lebih kecil daripada batas bawah."), n.at)
    return float(lo <= x <= hi)


def _constrain(n, y, s):
    x, *b = _args(n, y, s)
    lo, hi = b if len(b) == 2 else (-b[0], b[0])
    if hi < lo:
        raise FormulaError(T("Batas atasnya lebih kecil daripada batas bawah."), n.at)
    return min(max(x, lo), hi)


def _choose(n, y, s):
    k = int(evaluate(n.parts[0], y, s))
    if k < 1:
        raise FormulaError(T("Urutan di Choose dimulai dari 1."), n.parts[0].at)
    return evaluate(n.parts[min(k, len(n.parts) - 1)], y, s)


def _lookup(n, y, s):
    x, p = evaluate(n.parts[1], y, s), [evaluate(q, y, s) for q in n.parts[2:]]
    xs, vs = p[::2], p[1::2]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise FormulaError(T("Angka di tabel Lookup harus berurutan dari kecil ke besar."), n.at)
    if x <= xs[0]:
        return vs[0]
    if x >= xs[-1]:
        return vs[-1]
    i = max(j for j, v in enumerate(xs) if v <= x)
    return vs[i] if n.parts[0].value == "step" else vs[i] + (vs[i + 1] - vs[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])


def _round(n, y, s):
    x, *d = _args(n, y, s)
    if not d:
        return float(round(x))                           # tepat di tengah: ke bilangan genap
    d = int(d[0])
    if not -37 <= d <= 37:
        raise FormulaError(T("Pangkat sepuluh di Round antara -37 dan 37."), n.parts[1].at)
    return float(Decimal(repr(x)).scaleb(-d).quantize(Decimal(1), ROUND_HALF_UP).scaleb(d))


def _real(says, f, ok):
    def go(n, y, s):
        x = evaluate(n.parts[0], y, s)
        if not ok(x):
            raise FormulaError(says(format(x, "g")), n.at)
        return f(x)
    return go


def _optional_ref(whole, other):
    return lambda n, y, s: other(s, n.parts[0].value, y) if n.parts else whole(n, y, s)


def _own_base(n, y, s):
    if s.base is None:
        s._cell()
    return _base_value(n, s) if s.implicit else s.own(s.base)


def _previous(n, y, s):
    if n.parts:
        return s.ref(n.parts[0].value, y - 1)
    _need_scenario(n, s)
    return s.own(y - 1)


def _value_at(n, y, s):
    t = _whole_year(n.parts[-1], y, s)
    return s.ref(n.parts[0].value, t) if len(n.parts) == 2 else s.own(t)


def _sum(n, y, s):
    if not n.parts:
        return math.fsum(s.neighbors(y))
    if s.base is None:
        s._cell()
    years = [_whole_year(p, y, s) for p in n.parts[1:]]
    a, z = (s.base, y) if not years else (s.base, years[0]) if len(years) == 1 else years
    return math.fsum(s.ref(n.parts[0].value, t) for t in range(a, z + 1))


_CALL = {
    "Growth": _growth, "GrowthAs": _growth_as, "If": _if, "Between": _between, "Constrain": _constrain, "Choose": _choose, "Lookup": _lookup, "Round": _round,
    "And": lambda n, y, s: float(all(evaluate(p, y, s) for p in n.parts)), "Or": lambda n, y, s: float(any(evaluate(p, y, s) for p in n.parts)),
    "Not": lambda n, y, s: float(evaluate(n.parts[0], y, s) == 0),
    "Min": lambda n, y, s: min(_args(n, y, s)), "Max": lambda n, y, s: max(_args(n, y, s)), "Abs": lambda n, y, s: abs(evaluate(n.parts[0], y, s)),
    "Floor": lambda n, y, s: float(math.floor(evaluate(n.parts[0], y, s))), "Ceil": lambda n, y, s: float(math.ceil(evaluate(n.parts[0], y, s))),
    "Int": lambda n, y, s: float(int(evaluate(n.parts[0], y, s))), "Exp": lambda n, y, s: math.exp(evaluate(n.parts[0], y, s)),
    "Sqrt": _real(lambda x: T("Akar kuadrat dari {0} tidak ada. Angkanya harus nol atau lebih.", x), math.sqrt, lambda x: x >= 0),
    "Ln": _real(lambda x: T("Logaritma dari {0} tidak ada. Angkanya harus lebih dari nol.", x), math.log, lambda x: x > 0),
    "Log": _real(lambda x: T("Logaritma dari {0} tidak ada. Angkanya harus lebih dari nol.", x), math.log10, lambda x: x > 0),
    "BaseYearValue": lambda n, y, s: s.ref(n.parts[0].value, s.base) if n.parts and s.base is not None else _own_base(n, y, s),
    "PrevYearValue": _previous, "Value": _value_at,
    "BaselineValue": lambda n, y, s: s.baseline(n.parts[0].value if n.parts else None, y),
    "ScenarioValue": lambda n, y, s: s.other(n.parts[0].value, _whole_year(n.parts[1], y, s) if len(n.parts) > 1 else y),
    "Remainder": lambda n, y, s: evaluate(n.parts[0], y, s) - math.fsum(s.neighbors(y, True)),
    "Sum": _sum, "Share": lambda n, y, s: s.share(n.parts[0].value, y), "Parent": lambda n, y, s: s.parent(n.parts[0].value if n.parts else None, y),
    "ConvUnits": lambda n, y, s: s.convert(n.parts[0].value, n.parts[1].value), "Excel": lambda n, y, s: s.excel(n.parts[0].value, n.parts[1].value),
}
