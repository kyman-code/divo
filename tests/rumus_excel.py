"""Penghitung rumus Excel kecil untuk uji: cukup untuk fungsi yang dipakai lembar Keuangan Divo.

Gunanya memeriksa rumus yang diekspor tanpa Excel. Pemeriksaan dengan Excel sungguhan dilakukan terpisah saat rilis.
"""
import re

import openpyxl

TOKEN = re.compile(r"""\s*(?:
    (?P<ref>'(?:[^']|'')+'!\$?[A-Z]+\$?\d+(?::\$?[A-Z]+\$?\d+)?|\$?[A-Z]+\$?\d+(?::\$?[A-Z]+\$?\d+)?(?![\(A-Za-z0-9_]))|
    (?P<func>[A-Z][A-Z0-9\.]*)\(|
    (?P<num>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|
    (?P<text>"(?:[^"]|"")*")|
    (?P<op><=|>=|<>|[-+*/^&=<>(),:]))""", re.X)


class Salah(Exception):
    pass


def _pmt(rate, nper, pv):
    return -pv / nper if not rate else -pv * rate / (1 - (1 + rate) ** -nper)


def _ipmt(rate, per, nper, pv):
    owed, pay = -pv, _pmt(rate, nper, pv)
    for _ in range(int(per) - 1):
        owed -= pay - owed * rate
    return owed * rate


def _npv(rate, values):
    return sum(v / (1 + rate) ** (i + 1) for i, v in enumerate(values))


def _irr(values, guess=0.1):
    if not any(v > 0 for v in values) or not any(v < 0 for v in values):
        raise Salah("#NUM!")
    f = lambda r: sum(v / (1 + r) ** i for i, v in enumerate(values))
    r = guess                                            # Newton dari tebakan, seperti Excel
    for _ in range(100):
        y = f(r)
        slope = (f(r + 1e-7) - y) / 1e-7
        if not slope:
            break
        step = y / slope
        r -= step
        if r <= -1:
            break
        if abs(step) < 1e-11:
            return r
    raise Salah("#NUM!")


class Buku:
    def __init__(self, path):
        wb = openpyxl.load_workbook(path)
        self.cells = {ws.title: {(c.column, c.row): c.value for row in ws.iter_rows() for c in row if c.value is not None} for ws in wb.worksheets}
        self.cache = {}

    def set(self, sheet, ref, value):
        self.cells[sheet][_at(ref)] = value
        self.cache = {}

    def value(self, sheet, ref):
        return self._cell(sheet, _at(ref))

    def _cell(self, sheet, at):
        key = (sheet, at)
        if key not in self.cache:
            raw = self.cells[sheet].get(at)
            if isinstance(raw, str) and raw.startswith("="):
                try:
                    self.cache[key] = _Parser(self, sheet, raw[1:]).run()
                except Salah as e:
                    self.cache[key] = e
            else:
                self.cache[key] = raw
        got = self.cache[key]
        if isinstance(got, Salah):
            raise got
        return got


def _at(ref):
    col, row = re.fullmatch(r"\$?([A-Z]+)\$?(\d+)", ref).groups()
    n = 0
    for c in col:
        n = n * 26 + ord(c) - 64
    return n, int(row)


class _Parser:
    def __init__(self, book, sheet, text):
        self.book, self.sheet, self.tokens, self.i = book, sheet, [], 0
        pos, text = 0, text.strip()
        while pos < len(text):
            m = TOKEN.match(text, pos)
            if not m or m.end() == pos:
                raise AssertionError(f"rumus tidak dikenal: {text[pos:]!r}")
            self.tokens.append((m.lastgroup, m.group(m.lastgroup)))
            pos = m.end()

    def run(self):
        out = self.compare()
        assert self.i == len(self.tokens), self.tokens[self.i:]
        return self.scalar(out)

    def peek(self):
        return self.tokens[self.i][1] if self.i < len(self.tokens) and self.tokens[self.i][0] == "op" else None

    def take(self):
        self.i += 1
        return self.tokens[self.i - 1]

    def scalar(self, x):
        assert not isinstance(x, list), "rentang dipakai sebagai angka"
        return x

    def number(self, x):
        x = self.scalar(x)
        if x is None:
            return 0.0
        if isinstance(x, str):
            raise Salah("#VALUE!")
        return float(x)

    def compare(self):
        a = self.join()
        while self.peek() in ("=", "<>", "<", ">", "<=", ">="):
            op = self.take()[1]
            b = self.join()
            x, y = self.number(a), self.number(b)
            a = {"=": x == y, "<>": x != y, "<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]
        return a

    def join(self):
        a = self.add()
        while self.peek() == "&":
            self.take()
            b = self.scalar(self.add())
            a = str(self.scalar(a)) + (repr(b) if isinstance(b, float) else str(b))
        return a

    def add(self):
        a = self.mul()
        while self.peek() in ("+", "-"):
            op = self.take()[1]
            b = self.mul()
            a = self.number(a) + self.number(b) if op == "+" else self.number(a) - self.number(b)
        return a

    def mul(self):
        a = self.power()
        while self.peek() in ("*", "/"):
            op = self.take()[1]
            b = self.number(self.power())
            if op == "/" and not b:
                raise Salah("#DIV/0!")
            a = self.number(a) * b if op == "*" else self.number(a) / b
        return a

    def power(self):
        a = self.unary()
        while self.peek() == "^":
            self.take()
            a = self.number(a) ** self.number(self.unary())
        return a

    def unary(self):
        if self.peek() == "-":
            self.take()
            return -self.number(self.unary())
        return self.atom()

    def atom(self):
        kind, text = self.take()
        if kind == "num":
            return float(text)
        if kind == "text":
            return text[1:-1].replace('""', '"')
        if kind == "ref":
            return self.ref(text)
        if kind == "func":
            return self.call(text)
        assert text == "(", text
        out = self.compare()
        assert self.take()[1] == ")"
        return out

    def ref(self, text):
        sheet = self.sheet
        if "!" in text:
            sheet, text = text.rsplit("!", 1)
            sheet = sheet[1:-1].replace("''", "'")
        ends = [_at(x) for x in text.split(":")]
        if len(ends) == 1:
            return self.book._cell(sheet, ends[0])
        (c1, r1), (c2, r2) = ends
        return [self.book._cell(sheet, (c, r)) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]

    def args(self):
        """Argumen sebagai teks token, supaya IF dan IFERROR hanya menghitung cabang yang dipakai."""
        parts, start, depth = [], self.i, 0
        while True:
            kind, text = self.tokens[self.i]
            if kind == "func" or (kind == "op" and text == "("):
                depth += 1
            elif kind == "op" and text == ")":
                if not depth:
                    parts.append((start, self.i))
                    self.i += 1
                    return parts
                depth -= 1
            elif kind == "op" and text == "," and not depth:
                parts.append((start, self.i))
                start = self.i + 1
            self.i += 1

    def at(self, part):
        back, self.i = self.i, part[0]
        try:
            out = self.compare()
            assert self.i == part[1], self.tokens[part[0]:part[1]]
            return out
        finally:
            self.i = back                                # juga bila cabangnya galat, supaya IFERROR bisa lanjut

    def call(self, name):
        parts = self.args()
        if name == "IF":
            return self.at(parts[1]) if self.number(self.at(parts[0])) else self.at(parts[2])
        if name == "IFERROR":
            try:
                return self.at(parts[0])
            except Salah:
                return self.at(parts[1])
        args = [self.at(p) for p in parts]
        flat = [v for a in args for v in (a if isinstance(a, list) else [a])]
        numbers = [float(v) for v in flat if isinstance(v, (int, float))]
        if name == "SUM":
            return sum(numbers)
        if name == "MAX":
            return max(numbers, default=0.0)
        if name == "MIN":
            return min(numbers, default=0.0)
        if name == "AVERAGE":
            return sum(numbers) / len(numbers)
        if name == "ABS":
            return abs(self.number(args[0]))
        if name == "AND":
            return all(self.number(a) for a in args)
        if name == "OR":
            return any(self.number(a) for a in args)
        if name == "PMT":
            return _pmt(*(self.number(a) for a in args))
        if name == "IPMT":
            return _ipmt(*(self.number(a) for a in args))
        if name == "NPV":
            return _npv(self.number(args[0]), [float(v or 0) for a in args[1:] for v in (a if isinstance(a, list) else [a])])
        if name == "IRR":
            return _irr([float(v or 0) for v in args[0]], *(self.number(a) for a in args[1:]))
        if name in ("SUMIF", "COUNTIF"):
            crit = self.scalar(args[1])
            if isinstance(crit, str):
                op, x = re.fullmatch(r"(<=|>=|<>|<|>|=)?(.*)", crit).groups()
                x = float(x)
            else:
                op, x = "=", float(crit or 0)
            test = {"<=": lambda v: v <= x, ">=": lambda v: v >= x, "<": lambda v: v < x, ">": lambda v: v > x, "<>": lambda v: v != x}.get(op or "=", lambda v: v == x)
            picked = [i for i, v in enumerate(args[0]) if isinstance(v, (int, float)) and test(v)]
            return float(len(picked)) if name == "COUNTIF" else sum(float(args[2][i] or 0) for i in picked)
        raise AssertionError(f"fungsi belum dikenal: {name}")
