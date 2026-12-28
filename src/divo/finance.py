"""Mode Keuangan (D5): siapa membayar, siapa mendapat apa, dan siapa menanggung risiko.

Lapisan di atas dua hasil hitung: skenario dan acuannya. Arus kas adalah selisih keduanya, tahunan dan nominal. Mesin hitung
tidak dipanggil lagi, jadi pilihan teknologi tidak berubah oleh pendanaan maupun oleh guncangan risiko.

Tanda: angka positif berarti uang masuk ke pihak itu. Penghematan positif berarti skenario lebih murah daripada acuan.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import analysis, units
from .bahasa import J, T
from .book import View
from .lembar import NOL, Angka, Baris, Buku, fungsi, jika, jumlah, maks
from .physics import unit_invest
from .schema import TECH, Addr

PARTIES = ("pabrik", "bank", "leasing", "esco", "pengembang", "hibah")
PARTY_NAMES = dict(pabrik=T("Pabrik"), bank=T("Bank"), leasing=T("Perusahaan leasing"), esco=T("ESCO"), pengembang=T("Pengembang"), hibah=T("Pemberi hibah"))
PARTS = dict(energi=T("Energi"), bahan=T("Bahan"), karbon=T("Harga karbon"), pajak_energi=T("Pajak energi"), operasi=T("Operasi"), penutupan=T("Bongkar dan nilai sisa"))
USE = ("energi", "bahan", "karbon", "pajak_energi")               # berubah bila kinerja atau produksi berubah
SCHEMES = dict(kredit=T("Kredit bank atau kredit hijau"), leasing=T("Leasing"), esco_bagi=T("ESCO bagi hasil"), ppa=T("PPA (kontrak beli energi)"), hibah=T("Hibah atau insentif"))
GUARANTEE = T("ESCO jaminan hemat")
FIELDS = dict(                                                    # {skema: {isian: (label, wajib, bawaan)}}
    kredit=dict(bunga=(T("bunga (% per tahun)"), True, None), tenor=(T("tenor (tahun)"), True, None), tenggang=(T("masa tenggang (tahun)"), False, 0)),
    leasing=dict(cicilan=(T("cicilan (% nilai aset per tahun)"), True, None), tenor=(T("lama leasing (tahun)"), True, None), opsi_beli=(T("opsi beli (% nilai aset)"), False, 0)),
    esco_bagi=dict(bagi=(T("porsi bagi hasil (%)"), True, None), kontrak=(T("lama kontrak (tahun)"), True, None)),
    ppa=dict(tarif=(T("tarif"), True, None), kenaikan=(T("kenaikan tarif (% per tahun)"), False, 0), kontrak=(T("lama kontrak (tahun)"), True, None),
             investasi=(T("investasi pengembang"), False, None)),
    hibah={},
    jaminan=dict(jaminan=(T("penghematan yang dijamin (% perkiraan)"), True, None), biaya=(T("biaya jasa per tahun"), False, 0), kontrak=(T("lama kontrak (tahun)"), True, None)))
WHOLE = ("tenor", "tenggang", "kontrak")                          # bilangan bulat tahun
RISKS = dict(investasi=(T("Investasi membengkak"), 20, "%"), terlambat=(T("Keterlambatan"), 1, T("tahun")), kinerja=(T("Kinerja teknologi"), -20, "%"),
             energi=(T("Harga energi"), -20, "%"), kurs=(T("Kurs"), 20, "%"), bunga=(T("Suku bunga"), 2, T("poin")), produksi=(T("Volume produksi"), -20, "%"),
             karbon=(T("Aturan karbon"), -100, "%"), gagal_bayar=(T("Pihak lawan gagal bayar"), None, ""))
MOST = 30                                                         # paket


class FinError(Exception):
    pass


# ---- Data dari dua hasil hitung ----------------------------------------------

@dataclass
class Data:
    scenario: str
    reference: str
    years: list                       # tahun awal sampai umur investasi tambahan habis
    end: int                          # tahun akhir model
    money: str
    base_money: str                   # mata uang tanpa "ribu" atau "juta"
    rates: dict
    social: float                     # tingkat diskonto sosial proyek
    saving: dict                      # {bagian: [nyata menurut tahun]}
    assets: list                      # (teknologi, tahun, investasi bersih selisih, umur)
    capex: dict                       # {teknologi: {tahun: selisih}}
    techs: list                       # teknologi yang investasinya bertambah
    share: dict                       # {teknologi: porsi valuta asing}
    output: dict                      # {teknologi: {tahun: hasil}} di skenario
    energy: dict                      # {teknologi: aliran hasilnya}
    suppliers: dict                   # {pemasok kontrak: {tahun: (jumlah, dibayar)}}
    contract: list                    # pembayaran kontrak acuan dikurangi skenario: harganya tetap
    supplier_flow: dict
    flows: dict                       # {aliran: (satuan, jenis, nilai kalor)}
    stale: list = field(default_factory=list)
    violations: list = field(default_factory=list)

    def ratio(self, year: int) -> float:
        """Bagian investasi tambahan tahun akhir yang masih berumur di `year` sesudahnya (D5-4)."""
        alive = lambda y: sum(v for _, t, v, life in self.assets if v > 0 and t <= y < t + life)
        top = alive(self.end)
        return alive(year) / top if top > 0 else 0.0


def _sides(m) -> tuple:
    """({bagian: {tahun: biaya}}, {(teknologi, tahun, umur): investasi bersih}, {pemasok kontrak: {tahun: (jumlah, dibayar)}}, hasil) satu skenario."""
    cost = {k: {} for k in PARTS}
    contracts = {}
    for r in m.tables["biaya"]:
        y = r["tahun"]
        cost["karbon"][y] = r["pajak_karbon"]
        cost["pajak_energi"][y] = r["pajak_energi"]
        cost["operasi"][y] = r["operasi"] + r.get("operasi_tetap", 0.0) - r["subsidi_operasi"]
        cost["penutupan"][y] = r.get("pembongkaran", 0.0) - r.get("nilai_sisa", 0.0)
        cost["energi"][y] = cost["bahan"][y] = 0.0
        for b in m.purchases(y):
            paid = b["belanja"] + b["biaya_beban"]
            kind = "energi" if m.p.flow[b["aliran"]].kind == "energi" else "bahan"
            cost[kind][y] += paid
            if b["jenis"] == "kontrak":
                q, p = contracts.setdefault(b["pemasok"], {}).get(y, (0.0, 0.0))
                contracts[b["pemasok"]][y] = (q + b["jumlah"], p + paid)
    invest = {}
    for r in m.tables["pembangunan"]:
        source = None if r["asal"] == "baru" else r["asal"]
        _, sub, life, _ = unit_invest(m.p, r["teknologi"], r["tahun"], source)
        key = (r["teknologi"], r["tahun"], life)
        invest[key] = invest.get(key, 0.0) + r["investasi"] * (1 - sub)
    for r in m.tables.get("perpanjangan", ()):
        key = (r["teknologi"], r["tahun"], r["sampai"] - r["tahun"])
        invest[key] = invest.get(key, 0.0) + r["investasi"]
    made = {}
    for r in m.tables["aliran_teknologi"]:
        if r["arah"] == "hasil":
            of = made.setdefault(r["teknologi"], {}).setdefault(r["aliran"], {})
            of[r["tahun"]] = of.get(r["tahun"], 0.0) + r["jumlah"]
    return cost, invest, contracts, made


def data(run_s, run_r) -> Data:
    m, base = analysis.model(run_s), analysis.model(run_r)
    if (m.years, m.book.money, m.book.emission_unit) != (base.years, base.book.money, base.book.emission_unit):
        raise FinError(T("Skenario '{0}' dan acuannya punya tahun atau satuan yang berbeda, jadi tidak bisa dibandingkan.", m.scenario))
    cost, invest, contracts, made = _sides(m)
    cost_r, invest_r, contracts_r, _ = _sides(base)
    years, end = list(m.years), m.years[-1]
    diff = {k: invest.get(k, 0.0) - invest_r.get(k, 0.0) for k in {*invest, *invest_r}}
    assets = sorted((t, y, v, life) for (t, y, life), v in diff.items() if abs(v) > 1e-7)
    order = [t.name for t in m.book.techs]
    capex = {}
    for t, y, v, _ in assets:
        of = capex.setdefault(t, {})
        of[y] = of.get(y, 0.0) + v
    view = View(m.book, m.scenario)
    d = Data(m.scenario, base.scenario, years, end, m.book.money, analysis._money(m.book)[0], m.book.rates(), m.p.social_discount,
             {}, assets, capex, [t for t in order if any(v > 0 for v in capex.get(t, {}).values())],
             {t: x for t in order if (x := view.scalar(Addr(TECH, t, "porsi valuta asing")))}, {}, {}, contracts, [], {},
             {f.name: (f.unit, f.kind, m.book.heat(f.name)) for f in m.book.flows}, violations=list(m.run.result["violations"]))
    for t, flows in made.items():
        energy = [f for f in flows if d.flows[f][1] == "energi"]
        if energy:                                       # hasil utamanya bila energi; kalau tidak, hasil energi pertamanya
            main = m.p.tech[t].output
            d.energy[t] = main if main in energy else energy[0]
            d.output[t] = dict(flows[d.energy[t]])
    d.supplier_flow = {s.name: s.flow for s in m.book.suppliers}
    horizon = max([end, *(y + life - 1 for _, y, v, life in assets if v > 0 and y <= end < y + life)])
    d.years = years + list(range(end + 1, horizon + 1))
    for part in PARTS:
        row = [cost_r[part][y] - cost[part][y] for y in years]
        d.saving[part] = row + [0.0 if part == "penutupan" else row[-1] * d.ratio(y) for y in d.years[len(years):]]
    paid = lambda of, y: sum(x.get(y, (0.0, 0.0))[1] for x in of.values())
    row = [paid(contracts_r, y) - paid(contracts, y) for y in years]
    d.contract = row + [row[-1] * d.ratio(y) for y in d.years[len(years):]]
    for y in d.years[len(years):]:
        k = d.ratio(y)
        for of in d.output.values():
            of[y] = of.get(end, 0.0) * k
        for of in d.suppliers.values():
            q, p = of.get(end, (0.0, 0.0))
            of[y] = (q * k, p * k)
    return d


# ---- Pengaturan ---------------------------------------------------------------

def _number(x, label, who, low=None, high=None, whole=False):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise FinError(T("{0}: {1} harus berupa angka.", who, label)) from None
    if v != v or v in (float("inf"), float("-inf")) or (low is not None and v < low) or (high is not None and v > high):
        raise FinError(T("{0}: {1} di luar batas yang wajar.", who, label))
    if whole and v != int(v):
        raise FinError(T("{0}: {1} harus bilangan bulat.", who, label))
    return int(v) if whole else v


def _blank(x) -> bool:
    return x is None or (isinstance(x, str) and not x.strip())


def _terms(kind, raw, who, needed):
    """Isian satu skema yang sudah dibaca. `needed`: porsinya di atas nol, jadi isian wajib harus ada."""
    out, missing = {}, []
    for key, (label, required, default) in FIELDS[kind].items():
        v = raw.get(key)
        if _blank(v):
            if required:
                missing.append(label)
            out[key] = default
            continue
        out[key] = _number(v, label, who, 0, 100 if key in WHOLE else 1e12 if key in ("tarif", "investasi", "biaya") else 500, key in WHOLE)
    if missing and needed:
        raise FinError(T("{0}: isi {1}.", who, J(", ", missing)))
    out["lengkap"] = not missing
    if not missing:
        if "tenor" in out and out["tenor"] < 1:
            raise FinError(T("{0}: {1} harus paling sedikit 1.", who, FIELDS[kind]["tenor"][0]))
        if "kontrak" in out and out["kontrak"] < 1:
            raise FinError(T("{0}: {1} harus paling sedikit 1.", who, FIELDS[kind]["kontrak"][0]))
        if kind == "kredit" and out["tenggang"] >= out["tenor"]:
            raise FinError(T("{0}: masa tenggang harus lebih pendek daripada tenor.", who))
    return out


def _pkg_capex(d, techs) -> float:
    return sum(v for t in techs for v in d.capex.get(t, {}).values() if v > 0)


def config(d: Data, raw: dict | None) -> dict:
    """Pengaturan yang lengkap dan sudah diperiksa. Teknologi yang tidak lagi bertambah investasinya diabaikan."""
    raw = raw or {}
    cfg = dict(inflasi=0.0 if _blank(raw.get("inflasi")) else _number(raw["inflasi"], T("inflasi (% per tahun)"), T("Keuangan"), -20, 100))
    tax = raw.get("pajak") or {}
    cfg["pajak"] = dict(aktif=bool(tax.get("aktif")), tarif=None if _blank(tax.get("tarif")) else _number(tax["tarif"], T("tarif pajak (%)"), T("Keuangan"), 0, 100))
    if cfg["pajak"]["aktif"] and cfg["pajak"]["tarif"] is None:
        raise FinError(T("{0}: isi {1}.", T("Pajak penghasilan"), T("tarif pajak (%)")))
    cfg["imbal"] = {p: _number(v, T("imbal hasil yang diminta (%)"), PARTY_NAMES[p], -50, 200)
                    for p, v in (raw.get("imbal") or {}).items() if p in PARTIES and not _blank(v)}
    packages, taken, total = [], {}, _pkg_capex(d, d.techs)
    listed = raw.get("paket") or []
    if len(listed) > MOST:
        raise FinError(T("Paling banyak {0} paket.", MOST))
    for n, p in enumerate(listed):
        name = str(p.get("nama") or "").strip() or str(T("Paket {0}", n + 1))
        if name in (x["nama"] for x in packages):
            raise FinError(T("Ada dua paket bernama '{0}'.", name))
        who = name
        techs = [t for t in p.get("teknologi") or [] if t in d.techs]
        for t in techs:
            if t in taken:
                raise FinError(T("Teknologi '{0}' ada di dua paket: {1} dan {2}.", t, taken[t], name))
            taken[t] = name
        out = dict(nama=name, teknologi=techs, porsi_isi=None if _blank(p.get("porsi")) else _number(p["porsi"], T("porsi penghematan (%)"), who, 0, 100), skema={}, jaminan=None)
        out["porsi"] = out["porsi_isi"] if out["porsi_isi"] is not None else (100 * _pkg_capex(d, techs) / total if total else 0.0)
        for kind, terms in (p.get("skema") or {}).items():
            if kind not in SCHEMES or terms is None:
                continue
            label = T("{0}, {1}", who, SCHEMES[kind])
            share = 100.0 if kind == "ppa" and _blank(terms.get("porsi")) else (0.0 if _blank(terms.get("porsi")) else _number(terms["porsi"], T("porsi (%)"), label, 0, 100))
            s = dict(porsi=share, **_terms(kind, terms, label, share > 0))
            if kind == "ppa":
                s |= _sources(d, techs, terms, label, share > 0 and s["lengkap"])
            out["skema"][kind] = s
        if (covered := sum(s["porsi"] for s in out["skema"].values())) > 100 + 1e-9:
            raise FinError(T("{0}: jumlah porsi skema {1}%, lebih dari 100%.", who, f"{covered:g}"))
        if p.get("jaminan"):
            g = _terms("jaminan", p["jaminan"], T("{0}, {1}", who, GUARANTEE), True)
            out["jaminan"] = g
        packages.append(out)
    if (most := sum(p["porsi"] for p in packages)) > 100 + 1e-6:
        raise FinError(T("Jumlah porsi penghematan semua paket {0}%, lebih dari 100%.", f"{most:.4g}"))
    cfg["paket"] = packages
    cfg["guncangan"] = {k: (v if _blank((raw.get("guncangan") or {}).get(k)) else _number(raw["guncangan"][k], name, T("Risiko"), -100, 500, k == "terlambat"))
                        for k, (name, v, _) in RISKS.items() if v is not None}
    if cfg["guncangan"]["terlambat"] < 0:
        raise FinError(T("{0}: {1} di luar batas yang wajar.", T("Risiko"), RISKS["terlambat"][0]))
    cfg["tanggung"] = {p: {k: v for k, v in of.items() if k in RISKS and v in PARTIES} for p, of in (raw.get("tanggung") or {}).items() if isinstance(of, dict)}
    return cfg


def _sources(d, techs, terms, who, needed) -> dict:
    """Sumber energi PPA: hasil teknologi paket, ditambah pemasok kontrak yang dipilih."""
    sellers = list(terms.get("pemasok") or [])
    for s in sellers:
        if s not in d.suppliers:
            raise FinError(T("{0}: pemasok kontrak '{1}' tidak ada di hasil skenario ini.", who, s))
    flows = {d.energy[t] for t in techs if t in d.energy} | {d.supplier_flow[s] for s in sellers}
    out = dict(pemasok=sellers, teknologi=[t for t in techs if t in d.energy], satuan=None, kali=0.0, aliran=None)
    if not needed:
        return out
    if len(flows) != 1:
        raise FinError(T("{0}: PPA butuh tepat satu jenis energi. Pilih teknologi penghasil energi atau pemasok kontrak.", who))
    flow = flows.pop()
    unit, _, heat = d.flows[flow]
    text = str(terms.get("satuan") or "").strip() or default_unit(d, flow)
    try:
        k = units.factor(text, [units.Slot(d.money, 1), units.Slot(unit, -1, flow.casefold(), heat)], d.rates)
    except units.UnitError as e:
        raise FinError(T("{0}: {1}", who, str(e))) from None
    if not techs and not sellers:
        raise FinError(T("{0}: PPA butuh tepat satu jenis energi. Pilih teknologi penghasil energi atau pemasok kontrak.", who))
    if _pkg_capex(d, techs) == 0 and _blank(terms.get("investasi")):
        raise FinError(T("{0}: isi {1}.", who, FIELDS["ppa"]["investasi"][0]))
    return out | dict(satuan=text, kali=float(k), aliran=flow)


def default_unit(d: Data, flow: str) -> str:
    unit, _, heat = d.flows[flow]
    try:
        units.factor("MWh", [units.Slot(unit, 1, flow.casefold(), heat)])
        return f"{d.base_money}/MWh"
    except units.UnitError:
        return f"{d.base_money}/{unit}"


# ---- Arus kas -----------------------------------------------------------------

@dataclass
class Result:
    years: list
    flows: dict                  # {pihak: [nominal]}
    packages: dict               # {paket: {pihak: [nominal]}}; "" = di luar paket
    saving: dict                 # {paket: [penghematan nominal]}
    debt: dict                   # {paket: [cicilan]}
    book: Buku
    rows: dict = field(default_factory=dict)      # {pihak: Baris jumlah}, untuk lembar Indikator
    refs: dict = field(default_factory=dict)      # {pihak: Angka imbal hasil}
    packrows: dict = field(default_factory=dict)  # {paket: (Baris penghematan, Baris cicilan)}
    year_row: Baris | None = None


def rate_of(d: Data, cfg: dict, party: str) -> float:
    """Imbal hasil yang diminta pihak itu, sebagai pecahan. Kosong: tingkat diskonto sosial proyek."""
    v = cfg["imbal"].get(party)
    return d.social if v is None else v / 100


def _last_year(d, cfg) -> int:
    """Tahun terakhir yang masih ada arus kasnya, termasuk kontrak yang lebih panjang daripada umur aset."""
    top = d.years[-1]
    for p in cfg["paket"]:
        years = [y for t in p["teknologi"] for y, v in d.capex.get(t, {}).items() if v > 0]
        if not years:
            continue
        for kind, s in p["skema"].items():
            if s["porsi"] > 0 and kind in ("kredit", "leasing"):
                top = max(top, max(years) + s["tenor"])
        if p["jaminan"]:
            top = max(top, min(years) + p["jaminan"]["kontrak"] - 1)
    return top


def evaluate(d: Data, cfg: dict, shock: dict | None = None, write: dict | None = None) -> Result:
    """Arus kas semua pihak. `shock`: {risiko: nilai}. `write`: nama lembar bila rumus Excel-nya juga diminta."""
    book = Buku(write is not None, write)
    shock = shock or {}
    Y = list(range(d.years[0], _last_year(d, cfg) + 1))
    n, y0 = len(Y), Y[0]
    pad = lambda row: list(row) + [0.0] * (n - len(row))

    # ---- Lembar Asumsi
    book.judul("asumsi", T("Guncangan risiko (0 = kasus dasar)"))
    s = {k: book.nilai("asumsi", T("{0} ({1})", RISKS[k][0], RISKS[k][2]), shock.get(k, 0)) for k in RISKS if RISKS[k][1] is not None}
    book.judul("asumsi", T("Umum"))
    inflation = book.nilai("asumsi", T("inflasi (% per tahun)"), cfg["inflasi"])
    tax_on = cfg["pajak"]["aktif"] and bool(cfg["pajak"]["tarif"])
    tau = book.nilai("asumsi", T("tarif pajak (%)"), cfg["pajak"]["tarif"] if tax_on else 0) if tax_on else NOL
    book.judul("asumsi", T("Imbal hasil yang diminta (%)"))
    refs = {p: book.nilai("asumsi", PARTY_NAMES[p], 100 * rate_of(d, cfg, p)) for p in PARTIES}

    # ---- Lembar Dasar: angka nyata dari dua hasil hitung
    year_d = book.baris("dasar", T("Tahun"), Y, "tahun")
    saving = {k: book.baris("dasar", T("Penghematan: {0}", PARTS[k]), pad(d.saving[k])) for k in PARTS}
    packages = [*cfg["paket"], dict(nama="", teknologi=[t for t in d.capex if not any(t in p["teknologi"] for p in cfg["paket"])], skema={}, jaminan=None)]
    named = lambda p: p["nama"] or T("Di luar paket")

    def series(pairs):                                   # [(tahun, nilai)] -> nilai menurut Y
        out = dict.fromkeys(Y, 0.0)
        for y, v in pairs:
            out[y] += v
        return [out[y] for y in Y]

    extra, valas, lives = {}, {}, {}
    for p in packages:
        mine = [(t, y, v, life) for t, y, v, life in d.assets if t in p["teknologi"] and v > 0]
        k = p["nama"]
        extra[k] = book.baris("dasar", T("Investasi tambahan: {0}", named(p)), series((y, v) for _, y, v, _ in mine))
        valas[k] = book.baris("dasar", T("Bagian valuta asing: {0}", named(p)), series((y, v * d.share.get(t, 0.0)) for t, y, v, _ in mine))
        lives[k] = {L: book.baris("dasar", T("Investasi umur {0} tahun: {1}", L, named(p)), series((y, v) for _, y, v, life in mine if life == L))
                    for L in sorted({a[3] for a in mine})}
    contract = book.baris("dasar", T("Penghematan dari harga kontrak tetap"), pad(d.contract))
    avoided_assets = [a for a in d.assets if a[2] < 0]
    avoided = book.baris("dasar", T("Investasi acuan yang dihindari"), series((y, v) for _, y, v, _ in avoided_assets))
    avoided_lives = {L: book.baris("dasar", T("Investasi dihindari umur {0} tahun", L), series((y, v) for _, y, v, life in avoided_assets if life == L))
                     for L in sorted({a[3] for a in avoided_assets})}

    # ---- Porsi penghematan, dan sumber PPA
    weight = {p["nama"]: book.nilai("asumsi", T("porsi penghematan (%): {0}", p["nama"]), p["porsi"]) for p in cfg["paket"]}
    weight[""] = jika(True, None, 100 - sum(p["porsi"] for p in cfg["paket"]), 0)
    if book.tulis:
        rest = 100 - sum(weight[p["nama"]] for p in cfg["paket"]) if cfg["paket"] else Angka(100)
        weight[""] = book.nilai("asumsi", T("porsi penghematan (%): {0}", T("Di luar paket")), rest.v)
        if rest.f:                                       # sisa porsi dihitung dari porsi paket, bukan diketik
            book.lembar["asumsi"][-1] = (T("porsi penghematan (%): {0}", T("Di luar paket")), "isian", [rest], "")
    terms = {}
    for p in cfg["paket"]:
        k = p["nama"]
        for kind, sc in p["skema"].items():
            if sc["porsi"] <= 0:
                continue
            book.judul("asumsi", T("{0}: {1}", k, SCHEMES[kind]))
            cells = dict(porsi=book.nilai("asumsi", T("porsi (%)"), sc["porsi"]))
            for key, (label, _, _) in FIELDS[kind].items():
                if sc.get(key) is not None:
                    cells[key] = book.nilai("asumsi", label, sc[key], sc.get("satuan") or "" if key == "tarif" else "")
            if kind == "ppa":
                cells["kali"] = book.nilai("asumsi", T("pengali satuan tarif"), sc["kali"])
            terms[k, kind] = cells
        if g := p["jaminan"]:
            book.judul("asumsi", T("{0}: {1}", k, GUARANTEE))
            terms[k, "jaminan"] = {key: book.nilai("asumsi", label, g[key]) for key, (label, _, _) in FIELDS["jaminan"].items()}
    replaced, quantity, qty_tech = {}, {}, {}
    for p in cfg["paket"]:
        k, sc = p["nama"], p["skema"].get("ppa")
        if not sc or sc["porsi"] <= 0:
            continue
        sellers = sc["pemasok"]
        of = lambda s, i, y: d.suppliers[s].get(y, (0.0, 0.0))[i]
        model_paid = book.baris("dasar", T("Pembayaran model ke pemasok yang diganti PPA: {0}", k), [sum(of(s, 1, y) for s in sellers) for y in Y])
        replaced[k] = [terms[k, "ppa"]["porsi"] / 100 * x for x in model_paid]
        qty_tech[k] = book.baris("dasar", T("Energi teknologi PPA: {0}", k), [sum(d.output.get(t, {}).get(y, 0.0) for t in sc["teknologi"]) for y in Y])
        quantity[k] = book.baris("dasar", T("Energi pemasok PPA: {0}", k), [sum(of(s, 0, y) for s in sellers) for y in Y])

    # ---- Lembar Arus kas
    year = book.baris("arus", T("Tahun"), Y, "tahun")
    nf = book.baris("arus", T("Pengali inflasi"), [(1 + inflation / 100) ** (Y[i] - y0) for i in range(n)])
    cum = lambda row, label: book.kumulatif("arus", label, row)
    every = jumlah([extra[p["nama"]] for p in packages], n)
    installed = {p["nama"]: cum(extra[p["nama"]], T("Investasi terpasang: {0}", named(p))) for p in cfg["paket"]}
    installed[""] = cum(book.baris("arus", T("Semua investasi tambahan"), every), T("Investasi terpasang: {0}", T("Di luar paket")))
    base_extra = {p["nama"]: extra[p["nama"]] for p in cfg["paket"]}
    base_extra[""] = book.baris("arus", T("Dasar keterlambatan di luar paket"), jumlah([extra[p["nama"]] for p in packages], n))
    late = {}
    for p in packages:
        k = p["nama"]
        inst = installed[k]
        row = []
        for i in range(n):
            if inst[i].v <= 0 and not book.tulis:
                row.append(Angka(1))
                continue
            part = book.sumif(year_d, "<=", year_d[i] - s["terlambat"], base_extra[k] if k else base_extra[""])
            value = part.v / inst[i].v if inst[i].v > 0 else 1.0
            row.append(Angka(value, f"IF({inst[i].rumus}>0,{part.rumus}/{inst[i].rumus},1)") if book.tulis else Angka(value))
        late[k] = book.baris("arus", T("Bagian yang sudah beroperasi: {0}", named(p)), row)

    perf, prod = s["kinerja"] / 100, s["produksi"] / 100
    back = jumlah(list(replaced.values()), n)
    energy = []                                          # harga kontrak tetap, jadi hanya sisanya yang ikut guncangan harga energi
    for i in range(n):
        energy.append((saving["energi"][i] - contract[i]) * (1 + s["energi"] / 100) + contract[i] + back[i])
    energy = book.baris("arus", T("Penghematan energi"), energy)

    def savings(with_perf):
        """Penghematan proyek menurut bagian, sesudah guncangan, masih nyata."""
        out = []
        for i in range(n):
            total = NOL
            for part in PARTS:
                x = energy[i] if part == "energi" else saving[part][i]
                if part == "karbon":
                    x = x * (1 + s["karbon"] / 100)
                if part in USE:
                    if with_perf:
                        x = x + perf * abs(x)            # kinerja buruk mengecilkan hemat dan membesarkan tambahan pakai
                    x = x * (1 + prod)
                total = total + x
            out.append(total)
        return out

    real = book.baris("arus", T("Penghematan proyek, nyata"), savings(True))
    expected = book.baris("arus", T("Penghematan proyek bila kinerja sesuai, nyata"), savings(False)) if any(p["jaminan"] for p in cfg["paket"]) else None

    flows, packs, out_saving, out_debt, packrows = {q: [NOL] * n for q in PARTIES}, {}, {}, {}, {}
    zero = [NOL] * n
    for p in packages:
        k = p["nama"]
        sc = {kind: x for kind, x in p["skema"].items() if x["porsi"] > 0}
        w = lambda kind: terms[k, kind]["porsi"] / 100 if kind in sc else NOL
        book.judul("arus", named(p))
        save = book.baris("arus", T("Penghematan"), [weight[k] / 100 * real[i] * late[k][i] * nf[i] for i in range(n)])
        planned = book.baris("arus", T("Investasi rencana"), [extra[k][i] * nf[i] for i in range(n)])
        over = [(extra[k][i] + valas[k][i] * (s["kurs"] / 100)) * (1 + s["investasi"] / 100) * nf[i] for i in range(n)]
        actual = book.baris("arus", T("Investasi sebenarnya"), over)
        first = next((i for i in range(n) if extra[k][i].v > 0), None)

        loan = book.baris("arus", T("Pinjaman cair"), [w("kredit") * planned[i] for i in range(n)]) if "kredit" in sc else zero
        debt, interest = zero, zero
        if "kredit" in sc:
            debt, interest = _loan(book, terms[k, "kredit"], s["bunga"], year, Y, loan, tax_on)
            debt = book.baris("arus", T("Cicilan kredit"), debt)
            interest = book.baris("arus", T("Bunga kredit"), interest) if tax_on else zero
        lease = book.baris("arus", T("Aset leasing"), [w("leasing") * planned[i] for i in range(n)]) if "leasing" in sc else zero
        rent = zero
        if "leasing" in sc:
            c = terms[k, "leasing"]
            option = c.get("opsi_beli", NOL)
            rent = book.baris("arus", T("Cicilan dan opsi beli leasing"),
                              [c["cicilan"] / 100 * (book.sumif(year, "<=", year[i] - 1, lease) - book.sumif(year, "<=", year[i] - c["tenor"] - 1, lease))
                               + option / 100 * book.sumif(year, "", year[i] - c["tenor"], lease) for i in range(n)])
        grant = book.baris("arus", T("Hibah"), [w("hibah") * planned[i] for i in range(n)]) if "hibah" in sc else zero
        esco = book.baris("arus", T("Investasi ESCO"), [w("esco_bagi") * actual[i] for i in range(n)]) if "esco_bagi" in sc else zero
        share = zero
        if "esco_bagi" in sc:
            c, inst = terms[k, "esco_bagi"], installed[k]
            covered = []
            for i in range(n):
                inside = book.sumif(year, "<=", year[i], extra[k]) - book.sumif(year, "<=", year[i] - c["kontrak"], extra[k])
                v = inside.v / inst[i].v if inst[i].v > 0 else 0.0
                covered.append(Angka(v, f"IF({inst[i].rumus}>0,{inside.rumus}/{inst[i].rumus},0)") if book.tulis else Angka(v))
            share = book.baris("arus", T("Bagian penghematan untuk ESCO"), [c["bagi"] / 100 * maks(save[i], 0) * covered[i] for i in range(n)])

        pay, developer = zero, zero
        theirs = [w("ppa") * actual[i] for i in range(n)] if "ppa" in sc else zero
        if "ppa" in sc:
            c = terms[k, "ppa"]
            start = first if first is not None else 0
            q = [(qty_tech[k][i] * late[k][i] + quantity[k][i] * late[""][i]) * (1 + perf) * (1 + prod) * w("ppa") for i in range(n)]
            q = book.baris("arus", T("Energi yang dibayar lewat PPA"), q)
            row = []
            for i in range(n):
                price = c["tarif"] * c["kali"] * (1 + c.get("kenaikan", NOL) / 100) ** (year[i] - Y[start])
                live = Y[start] <= Y[i] < Y[start] + sc["ppa"]["kontrak"]
                text = f"AND({year[i].rumus}>={Y[start]},{year[i].rumus}<{Y[start]}+{c['kontrak'].rumus})" if book.tulis else None
                row.append(jika(live, text, price * q[i], 0))
            pay = book.baris("arus", T("Pembayaran PPA"), row)
            if "investasi" in c:
                heavy = sum(x.v for x in valas[k]) / sum(x.v for x in extra[k]) if first is not None else 0.0
                own = c["investasi"] * nf[start] * (1 + s["investasi"] / 100) * (1 + heavy * (s["kurs"] / 100))
                developer = [own if i == start else NOL for i in range(n)]
            else:
                developer = theirs
            developer = book.baris("arus", T("Investasi pengembang"), developer)

        fee, comp = zero, zero
        if g := p["jaminan"]:
            c = terms[k, "jaminan"]
            start = first if first is not None else 0
            window = []
            for i in range(n):
                live = Y[start] <= Y[i] < Y[start] + g["kontrak"]
                text = f"AND({year[i].rumus}>={Y[start]},{year[i].rumus}<{Y[start]}+{c['kontrak'].rumus})" if book.tulis else None
                window.append((live, text))
            fee = book.baris("arus", T("Biaya jasa jaminan"), [jika(*window[i], c.get("biaya", NOL) * nf[i], 0) for i in range(n)])
            comp = book.baris("arus", T("Pembayaran jaminan dari ESCO"),
                              [_guarantee(book, window[i], c["jaminan"] / 100, weight[k] / 100 * expected[i] * late[k][i] * nf[i], save[i]) for i in range(n)])

        # Modal pabrik: sisa investasi sebenarnya sesudah dibayar pihak lain. Komitmen bank, leasing, dan hibah sebesar rencana.
        own = [actual[i] - loan[i] - lease[i] - grant[i] - esco[i] - theirs[i] for i in range(n)]
        if k == "":
            own = [own[i] + avoided[i] * nf[i] for i in range(n)]
        own = book.baris("arus", T("Modal sendiri"), own)

        taxes = {q: zero for q in PARTIES}
        if tax_on:
            left, right = 1 - w("esco_bagi") - w("ppa"), w("leasing") + w("hibah")
            factor = [actual[i] / planned[i] if planned[i].v > 0 else Angka(1) for i in range(n)]
            mine = []
            for L, row in lives[k].items():
                mine.append(_depreciation(book, year, L, book.baris("arus", T("Aset pabrik umur {0} tahun", L),
                                                                    [row[i] * nf[i] * (_factor(book, factor, i, actual, planned) * left - right) for i in range(n)])))
            if k == "":
                mine += [_depreciation(book, year, L, book.baris("arus", T("Aset dihindari umur {0} tahun", L), [row[i] * nf[i] for i in range(n)]))
                         for L, row in avoided_lives.items()]
            dep = jumlah(mine, n)
            rate = tau / 100
            taxable = dict(pabrik=[save[i] + comp[i] - fee[i] - interest[i] - rent[i] - share[i] - pay[i] - dep[i] for i in range(n)])
            if "kredit" in sc:
                taxable["bank"] = interest
            for who, kind, income in (("leasing", "leasing", rent), ("esco", "esco_bagi", [share[i] + fee[i] - comp[i] for i in range(n)])):
                if kind in sc or (who == "esco" and p["jaminan"]):
                    held = [_depreciation(book, year, L, book.baris("arus", T("Aset {0} umur {1} tahun", PARTY_NAMES[who], L),
                                                                    [row[i] * nf[i] * w(kind) * (_factor(book, factor, i, actual, planned) if kind == "esco_bagi" else 1) for i in range(n)]))
                            for L, row in lives[k].items()]
                    dep_q = jumlah(held, n)
                    taxable[who] = [income[i] - dep_q[i] for i in range(n)]
            if "ppa" in sc:
                life = max(lives[k], key=lambda L: sum(x.v for x in lives[k][L])) if lives[k] else sc["ppa"]["kontrak"]
                dep_q = _depreciation(book, year, life, developer)
                taxable["pengembang"] = [pay[i] - dep_q[i] for i in range(n)]
            for who, row in taxable.items():
                taxes[who] = book.baris("arus", T("Pajak: {0}", PARTY_NAMES[who]), [rate * row[i] for i in range(n)])

        mine = dict(
            pabrik=[save[i] - own[i] - debt[i] - rent[i] - share[i] - pay[i] + comp[i] - fee[i] - taxes["pabrik"][i] for i in range(n)],
            bank=[debt[i] - loan[i] - taxes["bank"][i] for i in range(n)],
            leasing=[rent[i] - lease[i] - taxes["leasing"][i] for i in range(n)],
            esco=[share[i] - esco[i] + fee[i] - comp[i] - taxes["esco"][i] for i in range(n)],
            pengembang=[pay[i] - developer[i] - taxes["pengembang"][i] for i in range(n)],
            hibah=[-grant[i] for i in range(n)])
        mine = {q: book.baris("arus", T("{0}: arus kas {1}", named(p), PARTY_NAMES[q]), row) if any(c.v or c.f for c in row) else Baris(row) for q, row in mine.items()}
        packs[k] = {q: [c.v for c in row] for q, row in mine.items()}
        out_saving[k], out_debt[k], packrows[k] = [c.v for c in save], [c.v for c in debt], (save, debt)
        for q in PARTIES:
            flows[q] = [a + b for a, b in zip(flows[q], mine[q])]

    book.judul("arus", T("Jumlah semua paket"))
    rows = {q: book.baris("arus", T("Arus kas {0}", PARTY_NAMES[q]), flows[q], "jumlah") for q in PARTIES}
    return Result(Y, {q: [c.v for c in rows[q]] for q in PARTIES}, packs, out_saving, out_debt, book, rows, refs, packrows, year)


def _guarantee(book, window, part, expected, got) -> Angka:
    """Kekurangan terhadap penghematan yang dijamin. Tanpa penghematan yang diharapkan, tidak ada yang dijamin."""
    live, text = window
    short = maks(part * expected - got, 0)
    test = f"AND({text},{expected.rumus}>0)" if book.tulis else None
    return jika(live and expected.v > 0, test, short, 0)


def _factor(book, factor, i, actual, planned) -> Angka:
    """Investasi sebenarnya per rencana di tahun itu; 1 bila tidak ada rencana."""
    if planned[i].v <= 0:
        return Angka(1)
    return actual[i] / planned[i]


def _loan(book, c, extra_rate, year, Y, loan, want_interest) -> tuple:
    """(cicilan, bunga) semua pencairan, satu baris per tahun pencairan."""
    n = len(Y)
    rate = (c["bunga"] + extra_rate) / 100
    grace, tenor = c.get("tenggang", NOL), c["tenor"]
    g, m, r = int(grace.v), int(tenor.v), rate.v
    debts, interests = [], []
    for j in range(n):
        if not loan[j].v:
            continue
        p = loan[j]
        pay_row, int_row = [], []
        left = m - g
        annual = p.v / left if not r else p.v * r / (1 - (1 + r) ** -left)
        owed = p.v
        for i in range(n):
            k = Y[i] - Y[j]
            early, late_ = 1 <= k <= g, g < k <= m
            pay_v = p.v * r if early else annual if late_ else 0.0
            int_v = p.v * r if early else owed * r if late_ else 0.0
            if late_:
                owed -= annual - owed * r
            if not book.tulis:
                pay_row.append(Angka(pay_v))
                int_row.append(Angka(int_v))
                continue
            kk = f"({year[i].rumus}-{year[j].rumus})"
            tg, tn = grace.rumus, tenor.rumus
            pay_row.append(Angka(pay_v, f"IF(AND({kk}>=1,{kk}<={tg}),{p.rumus}*{rate.rumus},IF(AND({kk}>{tg},{kk}<={tn}),PMT({rate.rumus},{tn}-{tg},-{p.rumus}),0))"))
            int_row.append(Angka(int_v, f"IF(AND({kk}>=1,{kk}<={tg}),{p.rumus}*{rate.rumus},IF(AND({kk}>{tg},{kk}<={tn}),IPMT({rate.rumus},{kk}-{tg},{tn}-{tg},-{p.rumus}),0))"))
        debts.append(book.baris("arus", T("Cicilan pencairan {0}", Y[j]), pay_row))
        if want_interest:
            interests.append(book.baris("arus", T("Bunga pencairan {0}", Y[j]), int_row))
    return jumlah(debts, n), jumlah(interests, n)


def _depreciation(book, year, life, assets) -> list:
    """Penyusutan garis lurus seumur aset, dari baris perolehan aset."""
    held = book.baris("arus", T("Perolehan yang disusutkan"), list(assets)) if book.tulis and assets and getattr(assets, "rentang", None) is None else assets
    return [(book.sumif(year, "<=", year[i], held) - book.sumif(year, "<=", year[i] - life, held)) / life for i in range(len(year))]


# ---- Indikator ----------------------------------------------------------------

def npv(flows: list, rate: float) -> float:
    return sum(v / (1 + rate) ** i for i, v in enumerate(flows))


def irr(flows: list) -> float | None:
    """Tingkat yang membuat NPV nol, yang paling dekat 10% seperti Excel. None bila arus kasnya tidak berganti tanda."""
    top = max((abs(v) for v in flows), default=0.0)
    flows = [0.0 if abs(v) <= 1e-9 * top else v for v in flows]
    if not any(v > 0 for v in flows) or not any(v < 0 for v in flows):
        return None
    start = next(i for i, v in enumerate(flows) if v)
    f = lambda r: npv(flows[start:], r)
    grid = [-0.9 + i * 0.01 for i in range(0, 91)] + [0.01 * i for i in range(1, 101)] + [1 + 0.25 * i for i in range(1, 37)]
    found = []
    for a, b in zip(grid, grid[1:]):
        x, y = f(a), f(b)
        if x == 0:
            found.append(a)
        elif x * y < 0:
            for _ in range(100):
                mid = (a + b) / 2
                z = f(mid)
                a, b, x = (a, mid, x) if x * z < 0 else (mid, b, z)
            found.append((a + b) / 2)
    return min(found, key=lambda r: abs(r - 0.1)) if found else None


def payback(years: list, flows: list) -> int | None:
    """Tahun sejak pengeluaran pertama sampai arus kumulatif tidak lagi negatif. None bila tidak pernah keluar uang atau tidak kembali."""
    top = max((abs(v) for v in flows), default=0.0)
    total, first, last = 0.0, None, None
    for y, v in zip(years, flows):
        total += v
        if first is None and v < -1e-9 * top:
            first = y
        if total < -1e-9 * top:
            last = y
    if first is None or last is None or last == years[-1]:
        return None
    return last + 1 - first


def indicators(out: Result, cfg: dict, paket: str | None = None, d: Data | None = None) -> dict:
    """NPV, IRR, dan lama balik modal setiap pihak, serta DSCR paket yang berutang."""
    flows = out.flows if paket is None else out.packages[paket]
    who = {}
    for p in PARTIES:
        row = flows[p]
        rate = out.refs[p].v / 100
        who[p] = dict(npv=npv(row, rate), irr=irr(row), balik=payback(out.years, row))
    cover = {}
    for k, debt in out.debt.items():
        ratios = [s / c for s, c in zip(out.saving[k], debt) if c > 0]
        if ratios and (paket is None or paket == k):
            cover[k] = dict(terendah=min(ratios), rata=sum(ratios) / len(ratios))
    return dict(pihak=who, dscr=cover)


# ---- Risiko, perbandingan, dan biaya modal ------------------------------------

def risks(d: Data, cfg: dict) -> dict:
    """Perubahan NPV setiap pihak untuk tiap risiko (D5-2, D5-3)."""
    base = evaluate(d, cfg)
    rates = {p: base.refs[p].v / 100 for p in PARTIES}
    value = lambda flows: {p: npv(flows[p], rates[p]) for p in PARTIES}
    rows = []
    for key, (name, default, unit) in RISKS.items():
        row = dict(risiko=key, nama=name, nilai=cfg["guncangan"].get(key), satuan=unit, npv=None, catatan=None,
                   penanggung={p["nama"]: cfg["tanggung"].get(p["nama"], {}).get(key) for p in cfg["paket"]})
        if default is None:
            row["catatan"] = T("Gagal bayar tidak dihitung. Kalau pihak lawan berhenti membayar atau berhenti melayani, arus kas sesudahnya tidak terjadi; periksa jaminan di kontraknya.")
            rows.append(row)
            continue
        alt = evaluate(d, cfg, {key: cfg["guncangan"][key]})
        n = max(len(base.years), len(alt.years))
        pad = lambda x: x + [0.0] * (n - len(x))
        total = {p: [0.0] * n for p in PARTIES}
        for k, now in alt.packages.items():
            was = base.packages[k]
            bearer = cfg["tanggung"].get(k, {}).get(key)
            if bearer is None:
                for p in PARTIES:
                    total[p] = [a + b for a, b in zip(total[p], pad(now[p]))]
                continue
            moved = [sum(pad(now[p])[i] - pad(was[p])[i] for p in PARTIES) for i in range(n)]
            for p in PARTIES:
                total[p] = [a + b + (moved[i] if p == bearer else 0.0) for i, (a, b) in enumerate(zip(total[p], pad(was[p])))]
        after, before = value(total), value(base.flows)
        row["npv"] = {p: (0.0 if abs(after[p] - before[p]) < 1e-7 * (1 + abs(before[p])) else after[p] - before[p]) for p in PARTIES}
        rows.append(row)
    return dict(baris=rows)


def _only(package: dict, kind: str | None) -> dict:
    skema = {k: s | dict(porsi=100.0 if k == kind else 0.0) for k, s in package["skema"].items()}
    return package | dict(skema=skema)


def compare(d: Data, cfg: dict) -> dict:
    """Untuk tiap paket: hasil bagi pabrik bila seluruh paket didanai satu skema saja, di samping campuran yang dipilih."""
    out = {}
    for n, p in enumerate(cfg["paket"]):
        ways = ["campuran", "modal", *(k for k, s in p["skema"].items() if s["lengkap"] and (k != "ppa" or s["aliran"] or s["teknologi"] or s["pemasok"]))]
        rows = []
        for way in ways:
            alt = p if way == "campuran" else _only(p, None if way == "modal" else way)
            if way == "ppa" and not p["skema"]["ppa"]["aliran"]:
                try:
                    alt = alt | dict(skema=alt["skema"] | dict(ppa=alt["skema"]["ppa"] | _sources(d, p["teknologi"], p["skema"]["ppa"], p["nama"], True)))
                except FinError:
                    continue
            one = cfg | dict(paket=[*cfg["paket"][:n], alt, *cfg["paket"][n + 1:]])
            res = evaluate(d, one)
            ind = indicators(res, one, paket=p["nama"])
            rows.append(dict(skema=way, **ind["pihak"]["pabrik"], dscr=ind["dscr"].get(p["nama"], {}).get("terendah")))
        out[p["nama"]] = rows
    return out


def capital_cost(d: Data, cfg: dict) -> dict:
    """Biaya modal campuran tiap paket, nyata (tanpa inflasi), untuk disalin ke tingkat diskonto teknologi (D5-8)."""
    tau = cfg["pajak"]["tarif"] / 100 if cfg["pajak"]["aktif"] and cfg["pajak"]["tarif"] else 0.0
    out = {}
    for p in cfg["paket"]:
        rate, covered = 0.0, 0.0
        for kind, s in p["skema"].items():
            w = s["porsi"] / 100
            if not w:
                continue
            covered += w
            if kind == "kredit":
                rate += w * s["bunga"] / 100 * (1 - tau)
            elif kind == "leasing":
                flows = [1.0] + [-s["cicilan"] / 100] * s["tenor"]
                flows[-1] -= s["opsi_beli"] / 100
                implied = irr(flows)
                rate += w * (0.0 if implied is None else implied) * (1 - tau)
            elif kind == "esco_bagi":
                rate += w * rate_of(d, cfg, "esco")
            elif kind == "ppa":
                rate += w * rate_of(d, cfg, "pengembang")
        rate += (1 - covered) * rate_of(d, cfg, "pabrik")
        out[p["nama"]] = (1 + rate) / (1 + cfg["inflasi"] / 100) - 1
    return out
