"""v1.1 tahap 5: bab Expression di panduan. Setiap contohnya dihitung ulang (T6-10), dan setiap fungsi punya halaman."""
import json
import re

import pytest

import bahasa as alat
from divo.app.server import WEB
from divo.bahasa import say
from divo.expression import FUNCTIONS
from divo.practice import cells, run

BAB = {"id": "expression.md", "en": "expression-en.md"}
text = lambda n: (WEB / n).read_text("utf-8")
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
contoh = lambda lang: [(m[1] or "latihan", m[2], m[3]) for m in re.finditer(r"^```coba ?(\w*)\n(.+)\n(.+)\n```$", text(BAB[lang]), re.M)]


def bagian(lang):
    t = re.sub(r"```.*?```", lambda m: m[0].replace("\n#", "\n "), text(BAB[lang]), flags=re.S)
    return {m[1]: m[2] for m in re.finditer(r"^### (.+?)\n(.*?)(?=^##|\Z)", t, re.M | re.S)}


@pytest.mark.parametrize("lang", BAB)
def test_t610_setiap_contoh_memberi_angka_yang_tertulis(lang):
    semua = contoh(lang)
    assert len(semua) == text(BAB[lang]).count("```coba") >= len(FUNCTIONS)
    for sel, rumus, angka in semua:
        assert sel in cells(lang), rumus
        r = run(rumus, sel, lang)
        assert "values" in r, (rumus, say(r.get("error"), lang))
        for y, v in (x.split(":") for x in angka.split("|")):
            got = r["values"][r["years"].index(int(y))]
            assert got == pytest.approx(float(v), rel=6e-6, abs=1e-9), (rumus, y)


@pytest.mark.parametrize("lang", BAB)
def test_setiap_fungsi_punya_halaman_yang_lengkap(lang):
    isi = bagian(lang)
    salah = "Kesalahan yang sering terjadi:" if lang == "id" else "Common mistakes:"
    for n in FUNCTIONS:
        assert n in isi, n
        b = isi[n]
        assert re.match(r"\n[^`#\n]", b) and b.count("```coba") >= 1 and re.search(r"^```\n" + n, b, re.M), n
        assert any(n.lower() in f.lower() for _, f, _ in re.findall(r"^```(coba)[^\n]*\n(.+)\n(.+)\n```$", b, re.M)), n
        assert re.search(r"^- ", b.split(salah)[1], re.M), n


@pytest.mark.parametrize("lang", BAB)
def test_t67_tabel_saya_ingin_bisa_dihitung(lang):
    t = text(BAB[lang])
    kepala = re.findall(r"^## (.+)$", t, re.M)
    assert kepala[0] == ("Saya ingin…" if lang == "id" else "I want to…")
    baris = re.findall(r"^\| ([^|]+) \| `([^`]+)` \|", t.split("\n## ")[1], re.M)
    assert len(baris) >= 12
    for ingin, rumus in baris:
        r = run(rumus, "latihan", lang)
        assert "values" in r, (ingin, rumus, say(r.get("error"), lang))


def test_dua_bahasa_sejajar_dan_tautannya_ada():
    a, b = text(BAB["id"]), text(BAB["en"])
    kepala = lambda t: [m for m in re.findall(r"^(##|###) (.+)$", t, re.M)]
    x, y = kepala(a), kepala(b)
    assert [m for m, _ in x] == [m for m, _ in y]
    assert [n for _, n in x if n in FUNCTIONS] == [n for _, n in y if n in FUNCTIONS] == list(FUNCTIONS)
    assert [z for _, _, z in contoh("id")] == [z for _, _, z in contoh("en")]
    for t, h in ((a, x), (b, y)):
        ada = [slug(n) for _, n in h]
        assert len(ada) == len(set(ada)), "dua judul memakai alamat yang sama"
        assert set(re.findall(r"\]\(#([^)]+)\)", t)) <= set(ada)
    for berkas in ("panduan", "tutorial"):
        for akhir, t in (("", a), ("-en", b)):
            tuju = re.findall(r"\]\(expression(-en)?\.md(?:#([^)]+))?\)", text(f"{berkas}{akhir}.md"))
            assert all(e == akhir and (not s or f"### {s}".lower() in t.lower() or slug(s) in [slug(n) for _, n in kepala(t)]) for e, s in tuju)
    assert alat.leftovers([re.sub(r"```.*?```|`[^`]*`", "", b, flags=re.S)]) == []


def test_nama_di_kotak_latihan_sesuai_dengan_yang_ditulis_panduan():
    """Tabel isi proyek latihan harus cocok dengan proyeknya."""
    from divo.practice import KATA, WORDS
    for lang, n in (("id", KATA), ("en", WORDS)):
        t = text(BAB[lang])
        for k in ("latihan", "gas", "biomassa", "pdb", "karbon"):
            if k in n:
                assert n[k] in t, (lang, n[k])
        for rumus, y, nilai in (("BaseYearValue", 2025, 40), (f"[{'PDB' if lang == 'id' else 'GDP'}]", 2050, 200), (f"[{'Harga karbon' if lang == 'id' else 'Carbon price'}]", 2050, 50)):
            r = run(rumus, "latihan", lang)
            assert r["values"][r["years"].index(y)] == pytest.approx(nilai)


def test_daftar_layar_menyebut_semua_fungsi_dan_kunci_bahasanya_ada():
    from divo.app import fx
    d = json.loads(text("bahasa-en.json"))
    f = fx.functions()["fungsi"]
    assert [x["n"] for x in f] == list(FUNCTIONS)
    for x in f:
        assert x["t"].key in d and "values" in run(x["contoh"], "pemasok" if x["n"] == "Parent" else "latihan")
