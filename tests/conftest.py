"""Uji v1.0 ditulis untuk versi Indonesia. Sejak v1.1 bahasa pertama mengikuti Windows, jadi di sini dikunci; uji bahasa Inggris memilihnya sendiri.

Folder data dan folder proyeknya selalu sementara, supaya uji tidak membaca atau mengubah pengaturan Divo milik pemakai komputer ini.
"""
import os
import tempfile

os.environ["DIVO_BAHASA"] = "id"
_sementara = tempfile.TemporaryDirectory(prefix="divo-uji-", ignore_cleanup_errors=True)
os.environ.setdefault("DIVO_DATA", os.path.join(_sementara.name, "data"))
os.environ.setdefault("DIVO_PROYEK", os.path.join(_sementara.name, "proyek"))
