"""Rilis v2.0.0: yang baru harus bisa ditampilkan situs dokumentasi, dan nomor versinya sama di mana-mana."""
import re
from pathlib import Path

import divo
import situs

ROOT = Path(__file__).resolve().parent.parent


def test_rumus_logaritma_ditampilkan():
    out = situs.mathml(r"\frac{a - b}{\ln a - \ln b}")
    assert out.count("<mi>ln</mi>") == 2


def test_nomor_versi_sama_di_semua_berkas():
    v = divo.__version__
    assert f'version = "{v}"' in (ROOT / "pyproject.toml").read_text("utf-8")
    assert re.search(rf"^version: {re.escape(v)}$", (ROOT / "CITATION.cff").read_text("utf-8"), re.M)
    for lang in ("id", "en"):
        assert f"## v{v} (" in (ROOT / "docs" / lang / "changes.md").read_text("utf-8")
        assert f"Divo-{v}-pasang.exe" in (ROOT / "docs" / lang / "install.md").read_text("utf-8")
    for name in ("README.md", "README.id.md"):
        assert f"releases/download/v{v}/Divo-{v}-pasang.exe" in (ROOT / name).read_text("utf-8")
