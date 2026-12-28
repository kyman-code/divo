"""Penghitung neraca pembanding untuk gambar pabrik. Tidak memakai apa pun dari `divo.pfd` atau `divo.units`.

Bekerja dengan pecahan (Fraction) dari baris hasil mentah, dan mengubah satuan lewat tabel yang ditulis tangan di bawah.
"""
from fractions import Fraction as F

KE_T = {"kt": 1000, "t": 1}
KE_GJ = {"TJ": 1000, "GWh": 3600}
PER = {"kt": ("t", 1000), "TJ": ("GJ", 1000), "GWh": ("MWh", 1000)}
KETIK = {"t/jam": ("t", 1, True), "kg/jam": ("t", F(1, 1000), True), "t/tahun": ("t", 1, False), "kt/tahun": ("t", 1000, False),
         "GJ/jam": ("GJ", 1, True), "MW": ("GJ", F(36, 10), True), "GJ/tahun": ("GJ", 1, False), "TJ/tahun": ("GJ", 1000, False), "MWh/tahun": ("GJ", F(36, 10), False), "GWh/tahun": ("GJ", 3600, False)}


def jumlah(tabel, x, tahun):
    """Jumlah setahun dalam satuan alirannya (CO2 dalam kt)."""
    dari, nama, arah, aliran = x["dari"], x.get("nama", ""), x["arah"], x.get("aliran", "")
    if arah == "CO2 proses":
        return sum(F(r["co2_proses"]) for r in tabel["emisi"] if r["tahun"] == tahun and r[dari] == nama)
    if arah == "CO2 ditangkap":
        return sum(F(r["ditangkap"]) for r in tabel["emisi"] if r["tahun"] == tahun and r[dari] == nama)
    if arah == "jual":
        return sum(F(r["permintaan"]) for r in tabel["neraca"] if r["tahun"] == tahun and r["aliran"] == aliran)
    if arah == "beli":
        return sum(F(r["beli"]) for r in tabel["neraca"] if r["tahun"] == tahun and r["aliran"] == aliran)
    return sum(F(r["jumlah"]) for r in tabel["aliran_teknologi"] if r["tahun"] == tahun and r[dari] == nama and r["arah"] == arah and r["aliran"] == aliran)


def garis(isi, besaran, tabel, tahun, satuan, kalor, jam):
    """(jumlah setahun dalam t atau GJ, boleh dihitung). None bila tidak diisi."""
    cara = isi.get("cara")
    if not cara:
        return None, True
    if cara == "ketik":
        if isi["nilai"] is None:
            return None, False
        _, k, perjam = KETIK[isi["satuan"]]
        return F(isi["nilai"]) * k * (F(jam) if perjam else 1), True
    x = isi["aliran"]
    v, u = jumlah(tabel, x, tahun), "kt" if x["arah"].startswith("CO2") else satuan[x["aliran"]]
    if cara == "rasio":
        if isi["nilai"] is None:
            return None, False
        return v * PER[u][1] * F(isi["nilai"]), True
    massa, energi = KE_T.get(u), KE_GJ.get(u)
    k = massa if besaran == "massa" else energi
    if k is None:                                       # massa dari bahan bakar yang diukur dengan energi, atau sebaliknya
        h = None if x["arah"].startswith("CO2") else kalor.get(x["aliran"])
        if h is None:
            return None, False
        k = F(energi) / F(h) if besaran == "massa" else F(massa) * F(h)
    return v * k * F(isi.get("bagian", 100)) / 100, True


def neraca(lembar, tabel, tahun, satuan, kalor, batas=()):
    """{(alat, besaran): (masuk, keluar, selisih, keadaan)} dalam jumlah setahun."""
    out = {}
    for q in ("massa", "energi"):
        nilai = {g["id"]: garis(g[q], q, tabel, tahun, satuan, kalor, lembar["jam"]) for g in lembar["garis"]}
        for n in lembar["alat"]:
            sisi = [[nilai[g["id"]] for g in lembar["garis"] if g[ujung] == n["id"]] for ujung in ("b", "a")]
            m, k = ([v for v, _ in x if v is not None] for x in sisi)
            kurang = any(not boleh for x in sisi for _, boleh in x)
            if n["alat"] in batas or q in n.get("lewati", ()):
                keadaan, d = "kosong", None
            elif kurang or not m or not k:
                keadaan, d = "kurang" if kurang else "sepihak" if m or k else "kosong", None
            else:
                d = sum(m) * (1 - F(n.get(f"rugi_{q}", 0)) / 100) - sum(k)
                besar = max(abs(sum(m)), abs(sum(k)))
                keadaan = "selisih" if abs(d) * 100 > F(lembar["toleransi"]) * besar + F(1, 10**6) * besar else "seimbang"
            out[n["id"], q] = (sum(m) if m else None, sum(k) if k else None, d, keadaan)
    return out
