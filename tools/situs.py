"""Menyusun situs Divo: halaman unduhan, dokumentasi dua bahasa, dan demo di browser. Hasilnya berkas biasa untuk GitHub Pages.

    python tools/situs.py folder-tujuan
    python tools/situs.py --buka           (membuat di rilis/situs, lalu membukanya di komputer ini)

Tidak memakai pustaka tambahan. Pembuatan berhenti bila ada rumus yang tidak dikenal, gambar yang hilang, atau tautan yang putus.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

import demo

ROOT = Path(__file__).resolve().parents[1]
SITUS, WEB = ROOT / "situs", ROOT / "src" / "divo" / "app" / "web"
REPO = "https://github.com/kyman-code/divo"
GROUPS = [(("Mulai", "Getting started"), ["intro", "install", "tutorial"]),
          (("Memakai Divo", "Using Divo"), ["guide", "expression", "files", "python"]),
          (("Metode dan rumus", "Method and formulas"), ["concepts", "model", "assets", "supply", "accounting", "analysis", "solver"]),
          (("Data dan sumber", "Data and sources"), ["data", "technologies", "variables", "sources"]),
          (("Pengembangan", "Development"), ["testing", "changes"])]
esc = lambda s: html.escape(s, quote=False)


# ---- Rumus: sebagian kecil LaTeX yang dipakai di docs/, diubah menjadi MathML
GREEK = dict(alpha="α", beta="β", gamma="γ", delta="δ", epsilon="ϵ", varepsilon="ε", eta="η", theta="θ", kappa="κ", lambda_="λ", xi="ξ", pi="π", sigma="σ", tau="τ", phi="ϕ",
             ell="ℓ", Delta="Δ", Lambda="Λ")
GREEK["lambda"] = GREEK.pop("lambda_")
OPS = {"le": "≤", "ge": "≥", "cdot": "⋅", "times": "×", "in": "∈", "to": "→"}
SPACE = {",": ".17em", ";": ".28em", "quad": "1em", "qquad": "2em"}
TOKEN = re.compile(r"\s+|\\[A-Za-z]+|\\.|\d+(?:\{,\}\d+|[.,]\d+)*|.", re.S)


class Tex:
    def __init__(self, s, block):
        self.t, self.i, self.block, self.src = [t for t in TOKEN.findall(s) if t.strip()], 0, block, s
        self.raw = s

    def fail(self, why):
        raise ValueError(f"rumus tidak dikenal ({why}): {self.src}")

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self, want=None):
        t = self.peek()
        if t is None or want and t != want:
            self.fail(f"seharusnya {want or 'ada lanjutannya'}")
        self.i += 1
        return t

    def row(self, stop=None):
        out = []
        while self.peek() != stop:
            if self.peek() is None:
                self.fail(f"{stop} tidak ditutup")
            out.append(self.scripts())
        return "".join(out)

    def group(self):
        if self.peek() == "{":
            self.take()
            r = self.row("}")
            self.take("}")
            return f"<mrow>{r}</mrow>"
        return self.atom()[0]

    def scripts(self):
        base, limits = self.atom()
        sub = sup = None
        while self.peek() in ("_", "^", "'"):
            k = self.take()
            if k == "'":
                sup = (sup or "") + "<mo>′</mo>"
            elif k == "_":
                sub = self.group()
            else:
                sup = (sup or "") + self.group()
        if sup and sup.count("<mo>′</mo>") and sup != "<mo>′</mo>":
            sup = f"<mrow>{sup}</mrow>"
        u, o = ("munder", "mover") if limits and self.block else ("msub", "msup")
        if sub and sup:
            return f"<{u}{'over' if u == 'munder' else 'sup'}>{base}{sub}{sup}</{u}{'over' if u == 'munder' else 'sup'}>"
        return f"<{u}>{base}{sub}</{u}>" if sub else f"<{o}>{base}{sup}</{o}>" if sup else base

    def words(self):
        """Isi \\text{…}: dibaca apa adanya, termasuk spasinya."""
        self.take("{")
        n = sum(1 for t in self.t[:self.i] if t == "\\text")
        inner = re.findall(r"\\text\{([^}]*)\}", self.src)[n - 1]
        while self.take() != "}":
            pass
        return inner

    def atom(self):
        t = self.take()
        if t[0].isdigit():
            return f"<mn>{t.replace('{,}', ',')}</mn>", False
        if t.isalpha():
            return f"<mi>{t}</mi>", False
        if t == "{":
            self.i -= 1
            return self.group(), False
        if t in "+-=/()[]<>,:|%":
            attr = ' stretchy="false"' if t in "()[]|" else ""
            return f"<mo{attr}>{esc('−' if t == '-' else t)}</mo>", False
        if t[0] != "\\":
            self.fail(t)
        c = t[1:]
        if c in GREEK:
            return f"<mi>{GREEK[c]}</mi>", False
        if c in OPS:
            return f"<mo>{OPS[c]}</mo>", False
        if c in SPACE:
            return f'<mspace width="{SPACE[c]}"/>', False
        if c == "%":
            return "<mo>%</mo>", False
        if c == "sum":
            return "<mo>∑</mo>", True
        if c in ("max", "min"):
            return f"<mi>{c}</mi>", True
        if c == "ln":
            return "<mi>ln</mi>", False
        if c == "text":
            w = esc(self.words())
            return f"<mtext>{w.replace(' ', chr(160))}</mtext>", False
        if c == "mathbf":
            w = re.sub("<.*?>", "", self.group())
            return "<mi>" + "".join(chr(ord(x) - 65 + 0x1D400) if x.isupper() else chr(ord(x) - 97 + 0x1D41A) if x.islower() else x for x in w) + "</mi>", False
        if c == "hat":
            return f'<mover accent="true">{self.group()}<mo>^</mo></mover>', False
        if c == "frac":
            return f"<mfrac>{self.group()}{self.group()}</mfrac>", False
        if c == "left":
            a = self.take()
            r = self.row("\\right")
            self.take()
            return f"<mrow><mo>{a}</mo>{r}<mo>{self.take()}</mo></mrow>", False
        self.fail(t)


def mathml(s, block=False):
    p = Tex(s, block)
    body = p.row()
    return f'<math{" display=" + chr(34) + "block" + chr(34) if block else ""}><mrow>{body}</mrow></math>'


# ---- Markdown: bagian yang dipakai di docs/
def slug(text, seen):
    s = re.sub(r"[^\w\- ]", "", re.sub(r"[`*]", "", text).lower().strip()).replace(" ", "-")
    n = seen.get(s, 0)
    seen[s] = n + 1
    return f"{s}-{n}" if n else s


class Page:
    def __init__(self, text, href):
        self.href, self.seen, self.heads, self.anchors, self.links, self.sections, self.title = href, {}, [], set(), [], [], ""
        text = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)
        self.html = self.blocks(text.split("\n"))

    def inline(self, s):
        box = []

        def keep(h):
            box.append(h)
            return f"\x00{len(box) - 1}\x00"

        s = re.sub(r"(`+)(.+?)\1", lambda m: keep(f"<code>{esc(m[2])}</code>"), s)
        s = re.sub(r"\$([^$\n]+)\$", lambda m: keep(mathml(m[1])), s)
        s = re.sub(r"\\([\\|*_$])", lambda m: keep(esc(m[1])), s)

        def anchor(m):
            self.anchors.add(m[1])
            return keep(f'<a id="{m[1]}"></a>')

        s = re.sub(r'<a id="([\w-]+)"></a>', anchor, s)
        s = re.sub(r"<(https?://[^>]+)>", lambda m: keep(f'<a href="{esc(m[1])}">{esc(m[1])}</a>'), s)

        def link(m):
            url = self.href(m[2])
            self.links.append(url)
            return keep(f'<a href="{html.escape(url)}">') + m[1] + keep("</a>")

        s = re.sub(r"\[([^\[\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)", link, s)
        s = re.sub(r"(?<![\w\x00/(\"=])(https?://[^\s<>)]+[\w/])", lambda m: keep(f'<a href="{esc(m[1])}">{esc(m[1])}</a>'), s)
        s = esc(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", s)
        while "\x00" in s:
            s = re.sub("\x00(\\d+)\x00", lambda m: box[int(m[1])], s)
        return s

    def note(self, md):
        """Teks untuk pencarian. Rumus ditulis tanpa perintah LaTeX."""
        if self.sections:
            md = re.sub(r"\$([^$\n]+)\$", lambda m: re.sub(r"\\(?:text|mathbf)|[{}\\]|\\[a-z]+", "", m[1]), md)
            self.sections[-1][2].append(re.sub(r"\s+", " ", re.sub(r"[*`$|]|<.*?>|\]\([^)]*\)|\[", " ", md)).strip())

    def blocks(self, L):
        out, i = [], 0
        while i < len(L):
            s = L[i]
            if not s.strip():
                i += 1
            elif m := re.match(r"(`{3,})(\w*)", s):
                j = next(k for k in range(i + 1, len(L)) if L[k].startswith(m[1]))
                code = "\n".join(L[i + 1:j])
                out.append(f'<pre tabindex="0"{" data-salin" if m[2] in ("powershell", "python", "bibtex") else ""}><code>{esc(code)}</code></pre>')
                self.note(code)
                i = j + 1
            elif s.startswith("$$"):
                j = i
                while not (L[j].rstrip().endswith("$$") and (j > i or len(s.strip()) > 2)):
                    j += 1
                tex = "\n".join(L[i:j + 1]).strip()[2:-2]
                i, cap = j + 1, ""
                k = i
                while k < len(L) and not L[k].strip():
                    k += 1
                if k < len(L) and re.fullmatch(r"\*[^*].*[^*]\*", L[k].strip()) and re.search(r"(Kode|Code): ", L[k]):       # baris asal di bawah rumus
                    c = L[k].strip()[1:-1]
                    kind = "manual" if re.match(r"(Asal|Origin): .*Hanaoka", c) else "divo" if re.match(r"(Rumus|Cara|Metode) Divo|Divo('s)? ", c) else "umum"
                    cap, i = f'<figcaption class="{kind}">{self.inline(c)}</figcaption>', k + 1
                    self.note(c)
                out.append(f'<figure class="rumus"><div tabindex="0">{mathml(tex, True)}</div>{cap}</figure>')
            elif m := re.match(r"(#{1,6}) (.+)", s):
                n, text = len(m[1]), m[2].strip()
                a = slug(text, self.seen)
                self.anchors.add(a)
                plain = re.sub(r"[`*]", "", text)
                self.sections.append([plain, a, []])
                if n == 1:
                    self.title = plain
                    out.append(f"<h1>{self.inline(text)}</h1>")
                else:
                    self.heads.append((n, plain, a))
                    out.append(f'<h{n} id="{a}">{self.inline(text)}<a class="jangkar" href="#{a}" aria-label="#{esc(plain)}">#</a></h{n}>')
                i += 1
            elif re.fullmatch(r"-{3,}", s.strip()):
                out.append("<hr>")
                i += 1
            elif s.startswith("|") and i + 1 < len(L) and re.fullmatch(r"[|:\- ]+", L[i + 1]):
                j = i
                while j < len(L) and L[j].startswith("|"):
                    j += 1
                cells = lambda r: [c.strip() for c in re.split(r"(?<!\\)\|", r.strip().strip("|") if not r.rstrip().endswith("\\|") else r.strip()[1:])]
                head, body = cells(L[i]), [cells(r) for r in L[i + 2:j]]
                assert all(len(r) == len(head) for r in body), f"jumlah kolom tidak sama: {L[i]}"
                num = [all(re.match(r"[−-]?[\d.,]*\d|–$|$", r[c]) for r in body) and any(r[c] for r in body) and not any(re.search("[A-Za-z]{4}", r[c]) for r in body) for c in range(len(head))]
                cls = lambda c: ' class="ka"' if num[c] and c else ""
                out.append('<div class="tabel" tabindex="0"><table><thead><tr>' + "".join(f"<th{cls(c)}>{self.inline(x)}</th>" for c, x in enumerate(head)) + "</tr></thead><tbody>"
                           + "".join("<tr>" + "".join(f"<td{cls(c)}>{self.inline(x)}</td>" for c, x in enumerate(r)) + "</tr>" for r in body) + "</tbody></table></div>")
                self.note(" ".join(" ".join(r) for r in body))
                i = j
            elif s.startswith(">"):
                j = i
                while j < len(L) and L[j].startswith(">"):
                    j += 1
                out.append(f"<blockquote>{self.blocks([re.sub('^> ?', '', x) for x in L[i:j]])}</blockquote>")
                i = j
            elif m := re.match(r"([-*]|(\d+)\.) +", s):
                tag, items, j = "ol" if m[2] else "ul", [], i
                pat = r"\d+\. +" if m[2] else r"[-*] +"
                while j < len(L):
                    if q := re.match(pat, L[j]):
                        items.append([L[j][q.end():]])
                        w = q.end()
                    elif L[j].startswith(" " * 2) and L[j].strip():
                        items[-1].append(re.sub(rf"^ {{1,{w}}}", "", L[j]))
                    elif not L[j].strip() and j + 1 < len(L) and (L[j + 1].startswith("  ") or re.match(pat, L[j + 1])):
                        items[-1].append("")
                    elif L[j].strip() and not re.match(r"[-*#>|`$]|\d+\.", L[j]) and L[j - 1].strip():
                        items[-1].append(L[j])
                    else:
                        break
                    j += 1
                body = ""
                for it in items:
                    h = self.blocks(it)
                    h = re.sub(r"^<p>(.*?)</p>", r"\1", h, count=1, flags=re.S)
                    body += f"<li>{h}</li>"
                out.append(f"<{tag}{f' start={chr(34)}{m[2]}{chr(34)}' if m[2] and m[2] != '1' else ''}>{body}</{tag}>")
                i = j
            else:
                j = i
                while j < len(L) and L[j].strip() and not (j > i and re.match(r"#{1,6} |```|\||>|\$\$|[-*] |\d+\. ", L[j])):
                    j += 1
                para = " ".join(x.strip() for x in L[i:j])
                self.note(para)
                out.append(f"<p>{self.inline(para)}</p>")
                i = j
        return "\n".join(out)


# ---- Halaman
def pick(text, en):
    """[[Indonesia||English]] menjadi salah satunya."""
    out = re.sub(r"\[\[(.*?)\|\|(.*?)\]\]", lambda m: m[2 if en else 1], text, flags=re.S)
    assert "||" not in out and "[[" not in out, "pasangan bahasa tidak lengkap"
    return out


def fill(text, **kw):
    out = re.sub(r"\{\{(\w+)\}\}", lambda m: str(kw[m[1]]), text)
    return out


def number(x, en):
    s = f"{x:,.10g}"
    return s if en else s.translate(str.maketrans(",.", ".,"))


def lct_entry(en):
    """Satu entri LCT untuk halaman unduhan, dibaca dari paket data yang sama dengan aplikasinya."""
    d = json.loads((ROOT / "src/divo/data/lct.json").read_text("utf-8"))
    t = next(x for x in d["teknologi"] if x["id"] == "ccs-semen-dea")
    names = {"investasi": ("Investasi", "Investment"), "tetap": ("Biaya tetap per tahun", "Fixed cost per year"), "umur": ("Umur", "Lifetime"), "tangkap": ("CO2 yang ditangkap", "CO2 captured")}
    rows = []
    for a in t["angka"]:
        if a["jenis"] in names:
            v = f"{a['nilai']:.3g}" if a["nilai"] < 1000 else f"{a['nilai']:.0f}"
            unit = a["satuan"].replace("jam", "h").replace("tahun", "years") if en else a["satuan"]
            page = a["hal"].split(";")[0].replace("baris", "row" if en else "baris")
            rows.append(f"<tr><th>{names[a['jenis']][en]}</th><td>{number(float(v), en)}{'' if unit == '%' else ' '}{esc(unit)}</td><td>{esc(page)}</td></tr>")
    src = d["sumber"]["dea"]
    return dict(lct_nama=esc(t["nama"]["en" if en else "id"]), lct_baris="".join(rows), lct_tautan=src["tautan"])


def art():
    """Gambar alat diambil dari halaman awal aplikasi, supaya situs dan aplikasi memakai gambar yang sama."""
    src = (WEB / "beranda.js").read_text("utf-8")
    a, z = src.index("const E = "), src.index("let D = null")
    part = src[a:z]
    assert "const ART" in part and "const PUFF" in part
    return "// Dibuat oleh tools/situs.py dari src/divo/app/web/beranda.js\n" + part + "\nexport {ART, PUFF};\n"


def build(out: Path) -> Path:
    if out.exists():
        assert not any(out.iterdir()) or (out / ".nojekyll").exists(), f"{out} berisi berkas lain; pilih folder kosong"
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / ".nojekyll").write_text("")
    demo.build(out / "demo")
    shutil.copytree(SITUS / "gambar", out / "gambar")
    for n in ("situs.css", "situs.js", "penjelajah.js", "docs.css", "docs.js"):
        shutil.copyfile(SITUS / n, out / n)
    for n in ("logo.svg", "logo-terang.svg", "divo.png", "contoh.json"):
        shutil.copyfile(WEB / n, out / n)
    (out / "alat.js").write_text(art(), "utf-8", newline="\n")
    # Bilah atas berwarna hijau merek, jadi di sana daun logonya dibuat putih
    (out / "logo-hijau.svg").write_text((WEB / "logo.svg").read_text("utf-8").replace("#A3E635", "#FFFFFF"), "utf-8", newline="\n")
    dl = json.loads((SITUS / "unduhan.json").read_text("utf-8"))
    aim = (ROOT / "docs/id/model.md").read_text("utf-8")

    pages = {}                                   # alamat -> (html, jangkar, tautan)
    # Halaman unduhan
    raw = (SITUS / "index.html").read_text("utf-8")
    for en in (False, True):
        up = "../" if en else ""
        v = dict(akar=up, docs=f"{up}docs/{'en' if en else 'id'}/", repo=REPO, versi=dl["versi"], rilis=f"{REPO}/releases/download/v{dl['versi']}/", exe=dl["exe"], zip=dl["zip"],
                 sha=dl["sha256"], mb=round(dl["ukuran"] / 1e6), rumus=mathml(RUMUS, True), **lct_entry(en))
        h = fill(pick(raw, en), **v)
        pages["en/index.html" if en else "index.html"] = (h, set(re.findall(r'\bid="([^"]+)"', h)), re.findall(r'(?:href|src|data-gambar)="([^"]*)"', h))
    assert f"$${RUMUS}$$" in aim

    # Dokumentasi
    shell = (SITUS / "docs.html").read_text("utf-8")
    for lang, en in (("id", False), ("en", True)):
        src = ROOT / "docs" / lang
        order = [s for _, x in GROUPS for s in x]
        have = {p.stem for p in src.glob("*.md")}
        assert have == set(order), f"docs/{lang}: {have ^ set(order)}"

        def href(u):
            if u.startswith("../../"):
                return f"{REPO}/blob/main/{u[6:]}"
            return re.sub(r"^([\w-]+)\.md", r"\1.html", u)

        doc = {s: Page((src / f"{s}.md").read_text("utf-8"), href) for s in order}
        index = []
        for s in order:
            p, k = doc[s], order.index(s)
            nav = "".join(f"<h2>{g[en]}</h2><ul>" + "".join(f'<li><a href="{x}.html"{" aria-current=" + chr(34) + "page" + chr(34) if x == s else ""}>{esc(doc[x].title)}</a></li>' for x in m) + "</ul>" for g, m in GROUPS)
            heads = [h for h in p.heads if h[0] == 2]
            toc = "".join(f'<li><a href="#{a}">{esc(t)}</a></li>' for _, t, a in heads) if len(heads) > 1 else ""
            near = [(order[k + d], w) for d, w in ((-1, "sebelum"), (1, "sesudah")) if 0 <= k + d < len(order)]
            foot = "".join(f'<a class="{w}" href="{x}.html"><small>{(("Sebelumnya", "Previous") if w == "sebelum" else ("Berikutnya", "Next"))[en]}</small>{esc(doc[x].title)}</a>' for x, w in near)
            h = fill(pick(shell, en), judul=esc(p.title), isi=p.html, nav=nav, daftar=toc, lanjut=foot, halaman=f"{s}.html", akar="../../", beranda="../../en/" if en else "../../", repo=REPO, sumber=f"{REPO}/blob/main/docs/{lang}/{s}.md",
                     versi=dl["versi"], bahasa=lang, kosong="" if toc else " tanpa-daftar")
            pages[f"docs/{lang}/{s}.html"] = (h, p.anchors | set(re.findall(r'\bid="([^"]+)"', h)), re.findall(r'(?:href|src)="([^"]*)"', h))
            index += [[s, p.title, t, a if t != p.title else "", " ".join(x)] for t, a, x in p.sections]
        (out / "docs" / lang).mkdir(parents=True)
        (out / "docs" / lang / "cari.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8", newline="\n")
        (out / "docs" / lang / "index.html").write_text('<!doctype html><meta charset="utf-8"><title>Divo</title><meta http-equiv="refresh" content="0;url=intro.html"><a href="intro.html">Divo</a>', "utf-8")

    for name, (h, _, _) in pages.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(h, "utf-8", newline="\n")
    (out / "404.html").write_text('<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Divo</title><link rel="stylesheet" href="/divo/situs.css">'
                                  '<main class="hilang"><img src="/divo/logo.svg" alt="Divo" width="180"><h1>Halaman tidak ditemukan</h1><p>Page not found</p><p><a href="/divo/">Bahasa Indonesia</a> · <a href="/divo/en/">English</a></p></main>', "utf-8")

    # Semua tautan di dalam situs harus ada tujuannya
    bad = []
    for name, (_, own, links) in pages.items():
        base = (out / name).parent
        for u in links:
            u = html.unescape(u)
            if re.match(r"https?:|mailto:|data:", u):
                continue
            path, _, frag = u.partition("#")
            path = path.partition("?")[0]
            to = (base / path).resolve() if path else (out / name).resolve()
            if to.is_dir():
                to /= "index.html"
            key = to.relative_to(out.resolve()).as_posix() if to.is_relative_to(out.resolve()) else ""
            if not to.is_file() or frag and key in pages and frag not in pages[key][1]:
                bad.append(f"{name}: {u}")
    if bad:
        raise SystemExit("Tautan putus:\n" + "\n".join(sorted(set(bad))))
    return out


RUMUS = r"X_{s} \le S_{s,t} \cdot \Lambda_{l,t} \cdot A_{l,t}"      # rumus kapasitas di docs/id/model.md

if __name__ == "__main__":
    if "--buka" in sys.argv:
        demo.show(build(ROOT / "rilis" / "situs"))
        raise SystemExit
    print(build(Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "rilis" / "situs")))
