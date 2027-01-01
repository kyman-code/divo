"""Memeriksa kelengkapan dua bahasa (T11-8).

    python tools/bahasa.py            daftar kunci yang belum punya padanan Inggris, dan padanan yang tidak lagi dipakai

Kunci dikumpulkan dari T("...") di Python, tr('...') di layar, dan daftar kode yang diterjemahkan saat ditampilkan.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
SRC, WEB = ROOT / "src" / "divo", ROOT / "src" / "divo" / "app" / "web"
sys.path.insert(0, str(ROOT / "src"))
WORD = re.compile(r"[^\W\d_]{2,}")
SHOWN = {"head", "put", "listed", "Rejected", "section", "sheet"}          # pembantu yang memanggil T untuk teks biasa


def _constants(node):
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


# Teks yang sampai ke T lewat tabel atau peubah, jadi tidak terbaca dari kodenya
EXTRA = """Di modul Pasokan|Jenis pemasok|Data dasar|Nilai bawaan|kosong|sisanya|tidak berlaku|ya|tidak|ikuti induk|(beli)|optimasi|accounting|salah|periksa|tambah|hapus|ubah|nama|sumber|keterangan|satuan|cara|bebas|mode hitung
Rumus '{0}': tulis nama variabel di dalam kurung siku, misalnya [{1}].|Rumus '{0}' berisi hal yang tidak didukung. Pakai + - * / ^, kurung, min, max, tahun, dan [nama].
Rincian salinan|Susunan pohon|Cara|Nama yang tampil di semua hasil.|Tahun mulai skenario|Tahun terakhir yang dihitung.|Catatan bebas.|Baja|Batu bara|Tanur A|Hijau|Gabungan dari|satuan aliran|satuan Rincian|satuan Rincian 2|sesuai jenis batas|Jenis batas
CO2 fosil (t CO2/GJ)|CO2 biogenik (t CO2/GJ)|Nilai dalam mata uang utama|Data emisi|Data biaya|Data neraca|Data aktivitas|Data pembangunan|Asal nilai|Dibanding induknya
Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember|Tambah variabel {0}|Ubah variabel {0}|Hapus variabel {0}
membuat template Excel|memeriksa dan menghitung semua skenario|melihat dan menerapkan perubahan dari Excel atau CSV|menulis proyek ke Excel atau CSV|menyalin hasil optimasi menjadi skenario accounting|menghitung ulang semua hasil yang tersimpan
menggandakan proyek|Divo v{0}: data, skenario, perhitungan, dan analisis.|bahasa pesan dan berkas yang ditulis|nama berkas .xlsx|berisi contoh semen|berisi contoh baja|berisi contoh pasokan dan permintaan|template .xlsx atau proyek .divo|langsung membuka hasilnya|.xlsx atau .csv
menulis perubahan ke proyek|CSV untuk Excel berbahasa Indonesia|mengganti berkas tujuan yang sudah ada|skenario optimasi|membuat laporan PDF dan Word dari hasil yang tersimpan|nama berkas .pdf; bawaannya sama dengan nama proyek
mengganti laporan yang sudah ada|membuka aplikasi|hanya mencetak alamatnya|Memuat Python…|Memuat solver HiGHS…|Memuat Divo…|Siap|Kode Divo tidak ditemukan|diisi|ton|laju|/satuan aliran|GJ/t atau kcal/kg|/satuan produk utama|/satuan campuran, atau %|/satuan kapasitas|satuan kapasitas
co2 proses|co2 energi|co2 biogenik|ditangkap|cicilan baru|cicilan semua|cicilan sosial|energi bahan|pajak karbon|beli|pakai|dibangun|kapasitas|aktivitas|asal|baru|awal
Data pensiun|Data perpanjangan umur|kapasitas pensiun|sisa umur|sisa nilai|pembongkaran|operasi tetap|cicilan alat|cicilan pemasangan|cicilan infrastruktur|cicilan bunga|cicilan retrofit|cicilan perpanjangan|sampai|alat|pemasangan|infrastruktur|kinerja
Data pembelian|scope2|scope2 pasar|beban daya|rec|pemasok|jenis|jumlah|belanja|pajak|daya|kontrak|Salinan Excel|Berkas dan rentang|Dibaca"""


def python_keys() -> dict:
    out = {}
    for p in sorted(SRC.rglob("*.py")):
        for n in ast.walk(ast.parse(p.read_bytes())):
            if not isinstance(n, ast.Call) or not n.args:
                continue
            name = getattr(n.func, "id", getattr(n.func, "attr", ""))
            if name == "T":
                got = _constants(n.args[0]) if not isinstance(n.args[0], (ast.Subscript, ast.Call)) else []
            elif name in SHOWN:
                got = [c for a in n.args if isinstance(a, (ast.Constant, ast.List, ast.Tuple)) for c in _constants(a) if re.match(r"[A-Z][a-z]", c) and "/" not in c[:4]]
            else:
                continue
            for k in got:
                out.setdefault(k, p.name)
    return out


def js_keys() -> dict:
    out = {}
    for p in sorted(WEB.glob("*.js")):
        s = p.read_text("utf-8")
        for m in re.finditer(r"""\btr\((?:\w[\w.]* [=!]== '[^']*' \? tr\()?('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")""", s):
            out.setdefault(ast.literal_eval(m[1]), p.name)
        for m in re.finditer(r"^const (?:VIEWS|SUSUNAN|BILAH|PANELS|STAT|SAY|WHAT|WAYS)\b.*|\bKIND = \{.*|^const MENUS = \{[\s\S]*?^\};?", s, re.M):
            body = m[0]
            if body.startswith("const MENUS"):
                found = re.findall(r"^  (\w+): \(\)", body, re.M)
            elif re.match(r"const (SUSUNAN|BILAH|WAYS)", body):
                found = re.findall(r"\['\w+', '([^']+)'\]", body)
            else:
                found = re.findall(r": '([^']+)'", body)
            for k in found:
                out.setdefault(k, p.name)
    return out


def table_keys() -> dict:
    from divo import bahasa, book, schema, series
    from divo.app import table
    out = [*schema.KINDS, *schema.LIMIT_TYPES, *series.WAYS, *table.LABEL.values(), *table.MADE.values(), *(g for d in table.GROUPS.values() for g in d), *schema.FLOW_KINDS, *book.HORIZONS]
    for v in schema.VARS:
        out += [v.name, *v.choices, v.item, v.sub]
    from divo import lct
    from divo.app import lct as layar
    out += [*lct.KATEGORI, *lct.PASANG, *lct.HASIL, *lct.YAKIN, *layar.INDUSTRI, *layar.PROSES, *layar.PERAN, *layar.DASAR, *layar.KET.values(), *layar.KOL_T, *layar.KOL_A, *layar.LEMBAR]
    out += [k for line in EXTRA.splitlines() for k in line.split("|")]
    return {k: "kode" for k in [*out, *bahasa.SOURCES, *bahasa.ROWS] if k}


def example_keys() -> dict:
    """Semua nama dan catatan di proyek contoh serta daftar bahan bakar bawaan yang belum bisa ditulis dalam bahasa Inggris."""
    from divo import examples
    from divo.bahasa import Msg, revive
    from divo.fuels import ipcc_fuels
    seen, real, english = {}, examples._english, {f.note for f in ipcc_fuels()}

    def note(text):
        if text and real(text) == text and text not in examples.names() and not isinstance(revive(text), Msg) and text not in english:
            seen.setdefault(text, "examples.py")
        return real(text)
    examples._english = note
    try:
        for k in examples.EXAMPLES:
            examples.example(k, "en")
    finally:
        examples._english = real
    return seen


def keys() -> dict:
    got = example_keys() | table_keys() | js_keys() | python_keys()
    return {k: p for k, p in got.items() if WORD.search(re.sub(r"\{\d+\}", "", k))}


def leftovers(texts, extra=()) -> list:
    """Teks yang masih memuat kata Indonesia: [(teks, kata)]. Kata yang juga dipakai di teks Inggris tidak dihitung."""
    words = lambda xs: {w for x in xs for w in re.findall(r"[a-z]{3,}", x.lower())}
    both = {n: json.loads((WEB / n).read_text("utf-8")) for n in ("bahasa-en.json", "contoh-en.json")}
    guide = [(WEB / n).read_text("utf-8") for n in ("panduan-en.md", "tutorial-en.md", "expression-en.md")]
    mine = words(k for d in both.values() for k in d) - words(v for d in both.values() for v in d.values()) - words(guide) - {"divo", "timpa", "terapkan", "buka", "indonesia", "motor", *extra}
    return [(x, sorted(hit)) for x in dict.fromkeys(map(str, texts)) if (hit := words([x]) & mine)]


def main():
    have = json.loads((WEB / "bahasa-en.json").read_text("utf-8"))
    need = keys()
    lower = {k[:1].lower() + k[1:] for k in have}
    miss = [k for k in need if k not in have and k[:1].lower() + k[1:] not in lower]
    for k in miss:
        print(f"{need[k]}: {k!r}")
    print(f"{len(need)} kunci, {len(miss)} belum punya padanan")
    return bool(miss)


if __name__ == "__main__":
    sys.exit(main())
