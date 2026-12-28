"""Pembaca rumus v1.0.0 apa adanya, sebagai pembanding: rumus lama harus memberi nilai yang sama persis (P-3)."""
import ast
import operator
import re


class SeriesError(ValueError):
    pass


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUNCS = {"min": min, "max": max}


def compile_formula(text: str):
    """Mengurai rumus. Hanya operasi hitung, min, max, `tahun`, dan [nama asumsi]; kode lain ditolak."""
    names = []

    def hold(m):
        names.append(m[1].strip())
        return f" _{len(names) - 1}_ "

    body = re.sub(r"\[([^\[\]]*)\]", hold, str(text).strip().lstrip("=").replace("^", "**"))
    if len(body) > 1000:
        raise SeriesError("Rumus terlalu panjang.")
    try:
        tree = ast.parse(body.strip(), mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        raise SeriesError(f"Rumus '{text}' tidak bisa dibaca. Contoh: [Harga karbon] * 0.5") from None

    def check(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return ("c", float(n.value))
        if isinstance(n, ast.Name) and n.id == "tahun":
            return ("y",)
        if isinstance(n, ast.Name) and re.fullmatch(r"_\d+_", n.id) and int(n.id[1:-1]) < len(names):
            return ("a", names[int(n.id[1:-1])])
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return ("o", _OPS[type(n.op)], check(n.left), check(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return ("o", _OPS[type(n.op)], check(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FUNCS and n.args and not n.keywords:
            return ("o", lambda *a, f=_FUNCS[n.func.id]: f(a), *map(check, n.args))
        if isinstance(n, ast.Tuple):
            raise SeriesError(f"Rumus '{text}' memakai koma. Tulis desimal dengan titik, misalnya 0.5.")
        if isinstance(n, ast.Name):
            raise SeriesError(f"Rumus '{text}': tulis nama asumsi di dalam kurung siku, misalnya [{n.id}].")
        raise SeriesError(f"Rumus '{text}' berisi hal yang tidak didukung. Pakai + - * / ^, kurung, min, max, tahun, dan [asumsi].")
    return check(tree)


def formula_names(text: str) -> list:
    return [m.strip() for m in re.findall(r"\[([^\[\]]*)\]", str(text))]


def _eval(node, year, lookup):
    kind = node[0]
    if kind == "c":
        return node[1]
    if kind == "y":
        return float(year)
    if kind == "a":
        return lookup(node[1], year)
    try:
        out = node[1](*(_eval(n, year, lookup) for n in node[2:]))
    except ZeroDivisionError:
        raise SeriesError(f"Rumus membagi dengan nol di tahun {year}.") from None
    except OverflowError:
        raise SeriesError(f"Hasil rumus terlalu besar di tahun {year}.") from None
    if isinstance(out, complex) or out != out or out in (float("inf"), float("-inf")):
        raise SeriesError(f"Rumus tidak menghasilkan angka di tahun {year}.")
    return out
