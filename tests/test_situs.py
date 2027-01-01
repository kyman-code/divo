"""Situs dan dokumentasi: tabelnya sama dengan kode, tautannya lengkap, dan contoh Python-nya berjalan."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import situs  # noqa: E402


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return situs.build(tmp_path_factory.mktemp("situs") / "hasil")      # berhenti sendiri bila ada tautan putus


def test_tabel_dokumentasi_sama_dengan_kode():
    r = subprocess.run([sys.executable, "tools/dokumen.py", "--periksa"], cwd=ROOT, capture_output=True)
    assert r.returncode == 0, r.stdout.decode("utf-8", "replace")


def test_dua_bahasa_punya_bagian_yang_sama():
    for p in sorted((ROOT / "docs" / "id").glob("*.md")):
        a, b = (re.sub(r"```.*?```", "", x.read_text("utf-8"), flags=re.S) for x in (p, ROOT / "docs" / "en" / p.name))
        count = lambda t: [len(m) for m in re.findall(r"^(#+) ", t, re.M)]
        assert count(a) == count(b), p.name
        assert a.count("$$") == b.count("$$") and len(re.findall(r"persamaan \d", a)) == len(re.findall(r"equations? \d", b)) or p.stem in ("tutorial", "guide", "expression"), p.name


def test_situs_lengkap(site):
    for lang in ("id", "en"):
        assert len(list((site / "docs" / lang).glob("*.html"))) == 21
        index = json.loads((site / "docs" / lang / "cari.json").read_text("utf-8"))
        assert len(index) > 150 and not any("\\frac" in x[4] for x in index)
    for f in ("index.html", "en/index.html"):
        h = (site / f).read_text("utf-8")
        assert "{{" not in h and "releases/download/v2.0.0/Divo-2.0.0-pasang.exe" in h
    assert (site / "demo" / "kode.json").is_file()


def test_rumus_yang_salah_ditolak():
    assert "<mfrac>" in situs.mathml(r"\frac{a}{b_{t-1}}")
    for bad in (r"\tidakada", r"\frac{a}{b", r"x_{a"):
        with pytest.raises((ValueError, IndexError)):
            situs.mathml(bad)


def test_tautan_putus_menghentikan_pembuatan(tmp_path, monkeypatch):
    href = situs.Page("[a](tidakada.md) dan [b](#kosong)", lambda u: u.replace(".md", ".html")).links
    assert href == ["tidakada.html", "#kosong"]
    raw = situs.Path.read_text
    monkeypatch.setattr(situs.Path, "read_text", lambda self, *a, **k: raw(self, *a, **k) + ("\n[x](model.md#tidak-ada)\n" if self.name == "intro.md" else ""))
    with pytest.raises(SystemExit, match="tidak-ada"):
        situs.build(tmp_path / "hasil")


@pytest.mark.parametrize("name", ["docs/id/python.md", "docs/en/python.md", "README.md", "README.id.md"])
def test_contoh_python_berjalan(name, tmp_path):
    code = re.findall(r"```python\n(.*?)```", (ROOT / name).read_text("utf-8"), re.S)
    assert code
    for c in code:
        r = subprocess.run([sys.executable, "-c", c], cwd=tmp_path, capture_output=True, timeout=120, env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"})
        assert r.returncode == 0 and r.stdout.strip(), (c, r.stderr.decode("utf-8", "replace")[-800:])
        print(r.stdout.decode("utf-8", "replace"))
