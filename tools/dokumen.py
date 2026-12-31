"""Mengisi bagian dokumentasi yang berasal dari kode dan data Divo, dalam kedua bahasa.

    python tools/dokumen.py            menulis ulang
    python tools/dokumen.py --periksa  gagal bila ada yang tidak sesuai dengan kode

Tutorial, panduan layar, dan Expression disalin dari bantuan di aplikasi. Di halaman lain, tabel di antara tanda
`<!-- tabel:nama -->` dan `<!-- akhir -->` diisi dari data yang dipakai aplikasi.
"""
import json
import re
import sys
from copy import copy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from divo.bahasa import T, cap, say, unit                                 # noqa: E402
from divo.examples import english_fuel                               # noqa: E402
from divo.fuels import TANGGAL, VERSI, esdm_fuels, ipcc_fuels                                     # noqa: E402
from divo.lct import lengkap                                          # noqa: E402
from divo.schema import KINDS, LIMIT_TYPES, SUPPLIER_TYPES, VARS      # noqa: E402

WEB, DATA, DOCS = ROOT / "src/divo/app/web", ROOT / "src/divo/data", ROOT / "docs"
SALINAN = {"tutorial": "tutorial", "panduan": "guide", "expression": "expression"}
BAGIAN = {"uang": ("mata uang", "currency"), "co2": ("CO2", "CO2"), "ch4": ("kg CH4", "kg CH4"), "n2o": ("kg N2O", "kg N2O"), "gas": ("kg gas", "kg gas"), "aliran": ("satuan aliran", "flow unit"), "kapasitas": ("kapasitas", "capacity"), "utama": ("produk utama", "main product"),
          "polos": ("angka", "number"), "daya": ("MW", "MW"), "tahun": ("tahun", "year"), "batas": ("menurut batasnya", "depends on the limit"), "luas": ("luas", "area"), "bebas": ("bebas", "free"),
          "kalor": ("energi per massa", "energy per mass"), "campuran": ("panas campuran", "mix heat"), "aliran:item": ("satuan aliran", "flow unit"), "aliran:sub": ("satuan aliran", "flow unit")}


def tabel(head, rows) -> str:
    sel = lambda x: str(x).replace("|", "\\|").replace("\n", " ")
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(sel, r)) + " |" for r in rows)])


class Isi:
    def __init__(self, lang):
        self.lang, self.en = lang, lang == "en"
        self.lct, self.alat = (json.loads((DATA / f"{n}.json").read_text("utf-8")) for n in ("lct", "alat"))

    def pilih(self, i, e):
        return e if self.en else i

    def kata(self, x):
        """Teks aplikasi dalam bahasa halaman ini."""
        return say(T(x), self.lang) if x else ""

    def paket(self, x, d):
        """Teks dari paket LCT atau alat: berupa {id, en}, atau dicari di kamus paketnya."""
        if isinstance(x, dict):
            return x[self.lang]
        return d["inggris"].get(x, None) or self.kata(x) if self.en else x

    def angka(self, x):
        s = f"{x:,.6g}" if abs(x) < 1e6 else f"{x:,.0f}"
        return s if self.en else s.translate(str.maketrans(",.", ".,"))

    def satuan(self, u):
        if not u:
            return "–"
        out = [BAGIAN[x.lstrip("/")][self.en] for x in u]
        return out[0] + "".join(" per " + x if u[i + 1].startswith("/") else " " + x for i, x in enumerate(out[1:]))

    # ---- Tabel

    def tabel_variabel(self):
        out = []
        for k in KINDS:
            out += [f"### {self.kata(k)}", "", tabel([self.pilih("Variabel", "Variable"), self.pilih("Satuan", "Unit"), self.pilih("Bawaan", "Default"), self.pilih("Arti", "Meaning")], [
                (f"**{cap(self.kata(v.name))}**" + (self.pilih(" (Basis)", " (Base)") if v.base_only else ""), self.satuan(v.unit), self.bawaan(v),
                 self.kata(str(v.help)) + (" " + self.pilih("Pilihan: ", "Options: ") + ", ".join(f"`{self.kata(c)}`" for c in v.choices) + "." if v.choices else "")) for v in VARS if v.kind == k]), ""]
        return "\n".join(out).strip()

    def bawaan(self, v):
        d = v.default
        if d is None:
            return self.pilih("kosong", "empty")
        if d.way == "pilihan":
            return f"`{self.kata(d.text)}`"
        if d.number is None:
            return self.kata(d.way)
        return self.angka(d.number) + ("%" if d.unit == "%" else "")

    def tabel_batas(self):
        return tabel([self.pilih("Jenis", "Type"), self.pilih("Yang dibatasi", "What it limits"), self.pilih("Isian", "Inputs")],
                     [(f"**{cap(self.kata(k))}**", self.kata(str(h)), ", ".join(self.kata(x) for x in v)) for k, (h, _, v) in LIMIT_TYPES.items()])

    def tabel_pemasok(self):
        return tabel([self.pilih("Jenis", "Type"), self.pilih("Arti", "Meaning")], [(f"**{self.kata(str(n))}**", self.kata(str(h))) for n, h, _ in SUPPLIER_TYPES.values()])

    def tabel_bahan_bakar(self):
        def baris(daftar):
            rows = []
            for f in daftar:
                nama = english_fuel(copy(f)).name if self.en else f.name
                rows.append((nama, "–" if f.heat is None else self.angka(f.heat), "–" if f.ef_fossil is None else self.angka(round(f.ef_fossil * 1000, 4)), "–" if f.ef_bio is None else self.angka(round(f.ef_bio * 1000, 4)),
                             self.angka(f.ef_ch4), self.angka(f.ef_n2o)))
            head = [self.pilih("Bahan bakar", "Fuel"), self.pilih("Nilai kalor (GJ/t)", "Net calorific value (GJ/t)"), self.pilih("CO2 fosil (kg/GJ)", "Fossil CO2 (kg/GJ)"), self.pilih("CO2 biogenik (kg/GJ)", "Biogenic CO2 (kg/GJ)"), "CH4 (kg/TJ)", "N2O (kg/TJ)"]
            return tabel(head, rows)
        baru = esdm_fuels()
        diganti = [f for f in ipcc_fuels() if f.name not in {x.name for x in baru}]
        return "\n\n".join([
            self.pilih(f"### Set Indonesia (ESDM), versi {VERSI} ({TANGGAL})", f"### Indonesia set (ESDM), version {VERSI} ({TANGGAL})"), baris(baru),
            self.pilih("### Yang berbeda di set IPCC 2006", "### What differs in the IPCC 2006 set"),
            self.pilih("Enam jenis ini menggantikan jenis per mutu di atas. Bahan bakar lain sama, tetapi CO2 biogenik hanya terisi untuk kayu.",
                       "These six replace the graded fuels above. All other fuels are the same, but biogenic CO2 is filled in for wood only."), baris(diganti),
            self.pilih("*Sumber: CO2 dan nilai kalor dari ESDM dan Peraturan (EU) 2018/2066, Lampiran VI Tabel 1; CH4 dan N2O dari IPCC 2006 Jilid 2 Bab 2 Tabel 2.3. Lihat [Sumber](sources.md#standar-dan-faktor-emisi).*",
                       "*Sources: CO2 and calorific values from ESDM and Regulation (EU) 2018/2066, Annex VI Table 1; CH4 and N2O from IPCC 2006 Vol. 2 Ch. 2 Table 2.3. See [Sources](sources.md#standards-and-emission-factors).*")])

    def tabel_lct(self):
        d, out, urut = self.lct, [], {}
        for t in d["teknologi"]:
            urut.setdefault(t["kategori"], []).append(t)
        jumlah = sum(map(lengkap, d["teknologi"]))
        out += [self.pilih(f"Paket versi {d['versi']} berisi {len(d['teknologi'])} teknologi; {jumlah} di antaranya siap diterapkan.", f"Package version {d['versi']} contains {len(d['teknologi'])} technologies; {jumlah} of them are ready to apply."), ""]
        for k, L in urut.items():
            out += [f"### {cap(self.paket(k, d)) if not k.startswith('CCS') else k}", "", tabel(
                [self.pilih("Teknologi", "Technology"), self.pilih("Industri", "Industry"), self.pilih("Pemasangan", "Installation"), self.pilih("Investasi", "Investment"), self.pilih("Harga tahun", "Price year"), self.pilih("Siap", "Ready"), self.pilih("Sumber", "Source")],
                [(self.paket(t["nama"], d), ", ".join(self.paket(x, d) for x in t["industri"]), self.paket(t["pasang"], d), self.invest(t), t.get("tahun_harga", "–"), self.pilih("ya", "yes") if lengkap(t) else self.pilih("belum", "not yet"),
                  ", ".join(dict.fromkeys(f"[{x['sumber']}](#{x['sumber']})" for x in t["angka"] if x.get("sumber") in d["sumber"]))) for t in L]), ""]
        return "\n".join(out).strip()

    def invest(self, t):
        x = next((x for x in t["angka"] if x["jenis"] == "investasi"), None)
        return "–" if x is None else f"{self.angka(x['nilai'])} {unit(x['satuan'], self.lang)}"

    def tabel_alat(self):
        d, urut = self.alat, {}
        for a in d["alat"]:
            urut.setdefault(a["kelompok"], []).append(a)
        out = [self.pilih(f"Paket versi {d['versi']} berisi {len(d['alat'])} alat.", f"Package version {d['versi']} contains {len(d['alat'])} equipment items."), ""]
        for k, L in urut.items():
            out += [f"### {cap(self.paket(k, d))}", "", tabel([self.pilih("Alat", "Equipment"), self.pilih("Industri", "Industry"), self.pilih("Fungsi", "Function")],
                                                            [(self.paket(a["nama"], d), ", ".join(self.paket(x, d) for x in a["industri"]), self.paket(a["fungsi"], d)) for a in L]), ""]
        return "\n".join(out).strip()

    def tabel_sumber(self):
        rows, ada = [], set()
        for d in (self.lct, self.alat):
            for k, s in d["sumber"].items():
                if k not in ada:
                    ada.add(k)
                    more = f" ([{self.pilih('data', 'data')}]({s['tautan2']}))" if s.get("tautan2") else ""
                    rows.append((f'<a id="{k}"></a>`{k}`', f"[{self.paket(s['judul'], d)}]({s['tautan']}){more}", self.paket(s.get("wilayah", "–"), d), self.paket(s.get("lisensi", "–"), d)))
        return tabel([self.pilih("Kode", "Code"), self.pilih("Sumber", "Source"), self.pilih("Wilayah", "Region"), self.pilih("Ketentuan", "Terms")], rows)

    # ---- Halaman

    def salinan(self, asal) -> str:
        """Bantuan di aplikasi menjadi halaman dokumentasi. Kotak latihan menjadi rumus dan tabel hasilnya."""
        s = (WEB / f"{asal}{'-en' if self.en else ''}.md").read_text("utf-8")
        s = re.sub(r"\]\((tutorial|panduan|expression)(?:-en)?\.md", lambda m: f"]({SALINAN[m[1]]}.md", s)

        def coba(m):
            *rumus, nilai = m[1].strip().splitlines()
            isi = [x.split(": ", 1) for x in nilai.split(" | ")]
            return "```\n" + "\n".join(rumus) + "\n```\n\n" + tabel([a.strip() for a, _ in isi], [[b.strip() for _, b in isi]])
        s = re.sub(r"```coba[^\n]*\n(.*?)```", coba, s, flags=re.S)
        note = self.pilih("Halaman ini sama dengan bantuan di dalam aplikasi (tekan F1).", "This page is the same as the help inside the application (press F1).")
        head, _, body = s.partition("\n")
        return f"{head}\n\n<!-- {self.pilih('Dibuat oleh tools/dokumen.py dari', 'Generated by tools/dokumen.py from')} src/divo/app/web/{asal}{'-en' if self.en else ''}.md -->\n\n*{note}*\n{body.rstrip()}\n"

    def isi_tabel(self, text) -> str:
        return re.sub(r"<!-- tabel:([\w-]+) -->\n.*?<!-- akhir -->", lambda m: f"<!-- tabel:{m[1]} -->\n\n{getattr(self, 'tabel_' + m[1].replace('-', '_'))()}\n\n<!-- akhir -->", text, flags=re.S)


def halaman() -> dict:
    """{berkas: isi yang seharusnya}."""
    out = {}
    for lang in ("id", "en"):
        x = Isi(lang)
        for asal, jadi in SALINAN.items():
            out[DOCS / lang / f"{jadi}.md"] = x.salinan(asal)
        for p in sorted((DOCS / lang).glob("*.md")):
            if p not in out and "<!-- tabel:" in (s := p.read_text("utf-8")):
                out[p] = x.isi_tabel(s)
    return out


def main(argv=None) -> int:
    periksa, beda = "--periksa" in (argv or sys.argv[1:]), []
    for p, s in halaman().items():
        if not p.exists() or p.read_text("utf-8") != s:
            beda.append(p.relative_to(ROOT).as_posix())
            if not periksa:
                p.write_text(s, "utf-8", newline="\n")
    print(("Berbeda dari kode: " if periksa else "Ditulis: ") + (", ".join(beda) or "tidak ada"))
    return int(periksa and bool(beda))


if __name__ == "__main__":
    sys.exit(main())
