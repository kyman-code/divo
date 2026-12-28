"""Layar bisa mengirim nama yang baru saja dihapus. Jawabannya penolakan biasa (400), bukan galat program (500)."""
import json

import pytest

from divo.app.server import Api
from divo.app.session import Session
from divo.book import DataError
from divo.app.table import EditError


def api():
    a = Api(Session())
    a.s.settings.data["bahasa"] = "id"
    a.s.example("pasokan")
    return a


@pytest.mark.parametrize("alamat, objek", [
    (["Teknologi", "Pengering pompa panas", "investasi", "", ""], ("objek:Teknologi/Pengering pompa panas", "Pengering pompa panas")),
    (["Pemasok", "Kontrak PLTS (PPA)", "harga", "", ""], ("objek:Pemasok/Kontrak PLTS (PPA)", "Kontrak PLTS (PPA)")),
])
def test_rumus_untuk_cabang_yang_sudah_dihapus_ditolak_dengan_pesan(alamat, objek):
    a, ident = api(), json.dumps(alamat)
    assert a.fx_names("Data dasar", ident)["nama"]                       # sebelum dihapus: jalan
    a.branch("delete", objek[0])
    with pytest.raises(EditError, match=objek[1].replace("(", r"\(").replace(")", r"\)")):
        a.fx_names("Data dasar", ident)


def test_ringkasan_persoalan_untuk_skenario_yang_tidak_ada_ditolak_dengan_pesan():
    with pytest.raises(DataError, match="Tidak ada"):
        api().problem("Tidak ada")
