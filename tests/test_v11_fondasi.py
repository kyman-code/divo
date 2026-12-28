"""v1.1 tahap 1: berkas v1.0 tetap terbuka dan aslinya tersimpan (P-4), hasil lama dijaga (P-2, P-3), dan versi uji terpisah (P-8)."""
import shutil
import sqlite3
from pathlib import Path

import pytest

import divo
from divo import store
from divo.__main__ import main
from divo.app.server import Api
from divo.app.session import Session, home, projects_folder

HERE = Path(__file__).parent
EXAMPLES = ["semen", "baja"]


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVO_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("DIVO_PROYEK", str(tmp_path / "proyek"))
    a = Api(Session())
    yield a
    a.s.stopped.set()


@pytest.fixture
def old(tmp_path):
    """Salinan proyek yang benar-benar ditulis Divo 1.0.0, lengkap dengan hasilnya."""
    def get(name):
        return Path(shutil.copy2(HERE / f"proyek_v10_{name}.divo", tmp_path / f"{name}.divo"))
    return get


# ---- P-4: berkas lama ---------------------------------------------------------------

@pytest.mark.parametrize("contoh", EXAMPLES)
def test_p4_hasil_v10_masih_terkini_saat_dibuka(api, old, contoh):
    p = old(contoh)
    assert store.format_of(p) == 4
    api.open(str(p))
    assert {api.s.status(s) for s in api.s.scenarios()} == {"terkini"}


def test_p4_salinan_asli_dibuat_sebelum_format_berubah(api, old):
    p = old("semen")
    isi = p.read_bytes()
    api.open(str(p))
    assert p.read_bytes() == isi and len(list(p.parent.glob("*.divo"))) == 1      # membuka saja tidak mengubah apa pun
    api.scenario("catatan", "Acuan", note="diubah")
    api.save()
    spare = p.with_name("semen (asli, format 4).divo")
    assert spare.read_bytes() == isi and store.format_of(p) == store.FORMAT == 6
    assert spare.name in api.s.state()["notice"]
    api.scenario("catatan", "Acuan", note="diubah lagi")
    api.save()
    assert len(list(p.parent.glob("*.divo"))) == 2                                # hanya sekali


def test_p4_salinan_asli_tidak_menimpa_salinan_lain(old):
    p = old("semen")
    spare = p.with_name("semen (asli, format 4).divo")
    spare.write_bytes(b"milik pengguna")
    got = store.save_project(store.load(p), p)
    assert got == p and spare.read_bytes() == b"milik pengguna"
    assert store.format_of(p.with_name("semen (asli, format 4) 2.divo")) == 4


def test_p4_perintah_terminal_juga_menyimpan_aslinya(old, capsys):
    p = old("baja")
    isi = p.read_bytes()
    main(["hitung", str(p)])
    assert "asli" in capsys.readouterr().out
    assert p.with_name("baja (asli, format 4).divo").read_bytes() == isi


def test_p4_menyimpan_ke_tempat_lain_tidak_membuat_salinan(api, old, tmp_path):
    p = old("semen")
    api.open(str(p))
    api.save(str(tmp_path / "baru.divo"))
    assert store.format_of(p) == 4 and not list(tmp_path.glob("*asli*"))


def test_p4_format_bukan_proyek(tmp_path):
    p = tmp_path / "x.divo"
    assert store.format_of(p) is None
    p.write_text("bukan proyek")
    assert store.format_of(p) is None and store.keep_original(p) is None
    c = sqlite3.connect(tmp_path / "lain.db")
    c.execute("CREATE TABLE a (b)")
    c.commit()
    c.close()
    assert store.format_of(tmp_path / "lain.db") is None


# ---- P-3: hasil sama dengan yang dihitung Divo 1.0.0 ------------------------------------

@pytest.mark.parametrize("contoh", EXAMPLES)
def test_p3_hasil_contoh_sama_dengan_v10(old, contoh):
    p = old(contoh)
    for run in store.load_runs(p):
        assert run.versions["divo"] == "1.0.0"
        got = store.recompute(run)
        assert got["sama"] and got["selisih"] <= 1e-9, run.scenario


# ---- P-8: versi uji tidak menyentuh milik v1.0 ----------------------------------------------

def test_p8_versi_uji_punya_folder_sendiri(monkeypatch, tmp_path):
    monkeypatch.delenv("DIVO_DATA", raising=False)
    monkeypatch.delenv("DIVO_PROYEK", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    if divo.TRIAL:
        assert divo.APP == "Divo Uji" and home().name not in (".divo", ".divo-uji") and projects_folder().name == "Divo Uji"
    else:
        assert divo.APP == "Divo" and home().name == ".divo" and projects_folder().name == "Divo"
