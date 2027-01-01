"""Pengaman v1.3: versi pustaka yang masuk rilis dikunci di requirements-rilis.txt."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import paket  # noqa: E402
from divo import store
from divo.app import table
from divo.app.objects import EditError
from divo.examples import EXAMPLES


def test_setiap_pustaka_yang_dikemas_dikunci_di_dua_versi_python():
    for version in ((3, 11), (3, 13)):
        assert set(paket.pinned(version)) == set(paket.PACKAGES), version
    assert paket.pinned((3, 13))["highspy"] == paket.pinned((3, 11))["highspy"]      # solver yang sama di semua Python


def test_pemaketan_berhenti_bila_versi_tidak_sesuai():
    good = paket.pinned(sys.version_info[:2])
    paket.check_versions(good.get)
    with pytest.raises(SystemExit) as e:
        paket.check_versions({**good, "highspy": "0.0.1"}.get)
    assert "highspy" in str(e.value) and "0.0.1" in str(e.value)


def test_uji_di_github_memakai_versi_yang_dikunci():
    assert "-c requirements-rilis.txt" in (ROOT / ".github/workflows/tests.yml").read_text("utf-8")


@pytest.mark.parametrize("daftar", ["acuan", "uang"])
def test_kembalikan_ke_induk_di_daftar_acuan_ditolak_tanpa_galat(daftar):
    """Daftar bahan bakar acuan dan mata uang tidak punya induk. Sampai 1.2.1 tombol itu membuat server galat."""
    book = EXAMPLES["semen"][2]()
    first = book.fuels[0].name if daftar == "acuan" else book.currencies[0].code
    before = store.to_dict(book)
    with pytest.raises(EditError, match="induk"):
        table.edit(book, daftar, "Acuan", [{"id": first, "col": "cara", "v": None}])
    assert store.to_dict(book) == before
