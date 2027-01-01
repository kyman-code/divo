"""Angka hasil untuk data yang ditentukan solver, supaya tampil di cabang yang sama dengan isian dan batasnya (T7-4)."""
from __future__ import annotations

from collections import defaultdict

from ..analysis import model
from ..gases import CO2E
from ..model import PURCHASE, State
from ..physics import coef
from ..schema import BUDGET, EMISSION_TYPES, LIMIT, Addr
from ..store import Run


class Outcome:
    """`series(alamat)`: {tahun: nilai} dalam satuan model, atau None bila hasilnya tidak ada."""

    def __init__(self, run: Run):
        self.m, self.t, self.years, self._mix = model(run), run.result["tables"], [r["tahun"] for r in run.result["tables"]["biaya"]], {}

    def series(self, a: Addr, limit=None) -> dict | None:
        try:
            if a.kind == LIMIT:
                return self._limit(limit)
            if a.var == "pangsa":
                return self._share(a.name, [a.item], main=True)
            if a.var == "pangsa campuran":
                return self._mixed(a.name, a.item).get(a.sub)
            rows = {"rencana pembangunan": ("pembangunan", lambda r: r["asal"] == "baru"), "rencana retrofit": ("pembangunan", lambda r: r["asal"] == a.item),
                    "rencana pembelian": ("pembelian", None), "rencana pensiun dini": ("pensiun", lambda r: r["cara"] == "dini"), "rencana perpanjangan": ("perpanjangan", lambda r: True)}[a.var]
            if a.var == "rencana pembelian":
                return self._sum("pembelian", "jumlah", lambda r: r["pemasok"] == a.name)
            return self._sum(rows[0], "kapasitas", lambda r: r["teknologi"] == a.name and rows[1](r))
        except KeyError:                                 # objeknya belum ada saat dihitung
            return None

    def _sum(self, table, col, fits) -> dict:
        out = dict.fromkeys(self.years, 0.0)
        for r in self.t.get(table, ()):
            if fits(r):
                out[r["tahun"]] += r[col]
        return out

    def _share(self, flow, names, main=False) -> dict:
        """Pangsa pasokan `flow`. `main`: hanya di antara pemasok utamanya, seperti pangsa di rencana analis."""
        out_of = {t.name: t.output for t in self.m.book.techs}
        raw, bal = defaultdict(lambda: defaultdict(float)), {r["tahun"]: r for r in self.t["neraca"] if r["aliran"] == flow}
        for r in self.t["aliran_teknologi"]:
            if r["aliran"] == flow and r["arah"] == "hasil" and (not main or out_of[r["teknologi"]] == flow):
                raw[r["tahun"]][r["teknologi"]] += r["jumlah"]
        every = self._sum("aliran_teknologi", "jumlah", lambda r: r["aliran"] == flow and r["arah"] == "hasil")
        out, bought = {}, {y: {r["pemasok"]: r["jumlah"] for r in self.m.purchases(y, flow) if r["jenis"] != "rec"} for y in bal}
        for y, b in bal.items():
            k = b["produksi"] / every[y] if every[y] else 0.0            # yang hilang di penyaluran
            parts = {n: v * k for n, v in raw[y].items()} | (bought[y] or {PURCHASE: b["beli"]})
            total = sum(parts.values())
            out[y] = sum(parts.get(n, 0.0) for n in names) / total if total > 0 else None
        return out

    def _mixed(self, tech, mix) -> dict:
        """{bahan bakar: {tahun: pangsa}} di satu campuran."""
        if (tech, mix) not in self._mix:
            p, got = self.m.p, defaultdict(dict)
            opts = next(m.options for m in p.tech[tech].mixes if m.name == mix)
            used = defaultdict(float)
            for r in self.t["aliran_teknologi"]:
                if r["teknologi"] == tech and r["arah"] == "pakai":
                    used[r["tahun"], r["aliran"]] += r["jumlah"]
            states = defaultdict(list)
            for r in self.t["aktivitas"]:
                if r["teknologi"] == tech and r["aktivitas"] > 0:
                    states[r["tahun"]].append((r["aktivitas"], coef(p, State(tech, r["dibangun"], r["kinerja"], r.get("sampai", 0)), r["tahun"])))
            for y in self.years:
                part = {}
                for k in opts:
                    if not states[y]:
                        continue
                    other = sum(a * c.inputs[k].qty for a, c in states[y] if k in c.inputs)
                    part[k] = max(0.0, used[y, k] - other) / states[y][0][1].mixes[mix][1][k].qty
                total = sum(part.values())
                for k in opts:
                    got[k][y] = part[k] / total if total > 1e-12 else None
            self._mix[tech, mix] = got
        return self._mix[tech, mix]

    def _limit(self, x) -> dict | None:
        """Besaran yang dibatasi, sehingga bisa dibandingkan langsung dengan minimum dan maksimumnya."""
        if x.type == "pangsa teknologi":
            return self._share(x.flow, x.techs)
        if x.type == "pangsa campuran":
            return self._mixed(x.techs[0], x.mix).get(x.flow)
        if x.type == "pembangunan":
            return self._sum("pembangunan", "kapasitas", lambda r: r["asal"] == "baru" and r["teknologi"] in x.techs)
        if x.type == "retrofit":
            return self._sum("pembangunan", "kapasitas", lambda r: [r["asal"], r["teknologi"]] == list(x.techs))
        if x.type == "stok":
            return self._sum("aktivitas", "kapasitas", lambda r: r["teknologi"] in x.techs)
        if x.type == "pasokan":
            return self._sum("neraca", "beli", lambda r: r["aliran"] == x.flow)
        if x.type in EMISSION_TYPES:
            col = "co2e" if x.gas == CO2E and any("co2e" in r for r in self.t["emisi"]) else "bersih"
            out = self._sum("emisi", col, lambda r: not x.processes or r["proses"] in x.processes)
            if x.scope2:
                out = {y: v + s for (y, v), s in zip(out.items(), self._sum("emisi_total", "scope2_pasar" if x.basis == "pasar" else "scope2", lambda r: True).values())}
            if x.type == BUDGET:                   # dibandingkan dengan anggaran: jumlah berjalan sejak tahun awalnya
                years = [y for y in out if (not x.first or y >= x.first) and (not x.last or y <= x.last)]
                return {y: sum(out[z] for z in years if z <= y) if y in years else None for y in out}
            return out
        return None
