"""Halaman utama situs: setiap contoh bisa diputar, dan fitur 2.0 tampil dengan gambarnya dalam dua bahasa."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import situs  # noqa: E402
from divo.examples import EXAMPLES  # noqa: E402

GAMBAR = {"pfd", "data", "lct", "penyebab", "kurva", "penggeser", "montecarlo", "pabrik", "keuangan", "stok", "sankey", "ppt"}
FITUR = dict(id=["seluruh periode", "lebih dari satu pabrik", "penyebab", "abatement berurutan", "Geser", "Monte Carlo", "PowerPoint"],
             en=["whole period", "more than one factory", "causes", "sequential abatement", "Drag", "Monte Carlo", "PowerPoint"])


@pytest.fixture(scope="module")
def halaman(tmp_path_factory):
    out = situs.build(tmp_path_factory.mktemp("halaman") / "hasil")
    return {"id": (out / "index.html").read_text("utf-8"), "en": (out / "en" / "index.html").read_text("utf-8")}


@pytest.mark.parametrize("lang", ["id", "en"])
def test_setiap_contoh_punya_kartu_yang_bisa_diputar(halaman, lang):
    h = halaman[lang]
    assert re.findall(r'class="kartu" data-k="(\w+)"', h) == list(EXAMPLES)
    assert h.count('class="main-kartu"') == len(EXAMPLES) and h.count('class="lihat"') == len(EXAMPLES)
    assert 'class="semua"' in h and 'id="jelajah"' in h


@pytest.mark.parametrize("lang", ["id", "en"])
def test_fitur_terbaru_disebut(halaman, lang):
    text = re.sub(r"<[^>]+>", " ", halaman[lang]).lower()
    assert [f for f in FITUR[lang] if f.lower() not in text] == []


@pytest.mark.parametrize("lang", ["id", "en"])
def test_setiap_fitur_punya_gambar_dalam_bahasanya(halaman, lang):
    seen = re.findall(r'<img[^>]+src="[^"]*gambar/([a-z]+)-(id|en)\.webp"', halaman[lang])
    assert GAMBAR <= {name for name, _ in seen}
    assert {x for _, x in seen} == {lang}


def test_dokumentasi_serupa_dengan_halaman_utama(tmp_path):
    out = situs.build(tmp_path / "hasil")
    warna = lambda h: re.search(r'<meta name="theme-color" content="(#\w+)">', h)[1]
    logo = lambda h: re.search(r'class="logo"[^>]*><img src="[./]*([\w-]+\.svg)"', h)[1]
    utama = (out / "index.html").read_text("utf-8")
    for lang in ("id", "en"):
        h = (out / "docs" / lang / "model.html").read_text("utf-8")
        assert (warna(h), logo(h)) == (warna(utama), logo(utama))
    judul = lambda css: re.search(r"--judul:\"([^\"]+)\"", (out / css).read_text("utf-8"))[1]
    assert judul("docs.css") == judul("situs.css")


def test_logo_di_bidang_hijau_daunnya_putih(tmp_path):
    out = situs.build(tmp_path / "hasil")
    for f in ("index.html", "en/index.html", "docs/id/model.html", "docs/en/model.html"):
        src = re.search(r'class="logo"[^>]*><img src="([^"]+)"', (out / f).read_text("utf-8"))[1]
        svg = ((out / f).parent / src).read_text("utf-8").upper()
        assert "#FFFFFF" in svg and "#A3E635" not in svg, (f, src)      # daun hijau tidak terlihat di bidang hijau


def test_menu_dokumentasi_punya_jalan_ke_halaman_utama(tmp_path):
    out = situs.build(tmp_path / "hasil")               # di ponsel logonya disembunyikan, jadi menunya yang mengantar pulang
    for lang, home in (("id", "../../"), ("en", "../../en/")):
        menu = re.search(r'<nav id="menu".*?</nav>', (out / "docs" / lang / "model.html").read_text("utf-8"), re.S)[0]
        assert f'<a class="pulang" href="{home}">' in menu
