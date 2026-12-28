"""Ringkasan persoalan yang dihitung: yang diminimalkan, keputusan solver, dan batas yang aktif (T7-3)."""
from __future__ import annotations

from ..analysis import number
from ..bahasa import J, T, Unit, cap
from ..book import ACCOUNT, BASE, DEMAND_SIDE, FREE_SUPPLY, SUPPLY_SIDE, Book, View
from ..model import DataError, at, values
from ..physics import initial_stock
from ..schema import FLOW, LIMIT, SUPPLIER, TECH, Addr
from ..yearly import build_year
from . import table


def spans(years) -> str:
    """[2030, 2031, 2032, 2040] menjadi 2030–2032, 2040."""
    out, run_ = [], []
    for y in sorted(set(years)):
        if run_ and y != run_[-1] + 1:
            out.append(run_)
            run_ = []
        run_.append(y)
    return ", ".join(str(r[0]) if len(r) == 1 else f"{r[0]}–{r[-1]}" for r in [*out, run_] if r)


def summary(b: Book, scenario: str, run=None, stale=False) -> dict:
    if scenario == BASE and b.scenarios:
        return dict(empty=T("Data dasar tidak dihitung tersendiri. Pilih salah satu skenario di bilah atas."))
    hand, mixed = b.mode(scenario) == ACCOUNT, b.planned(scenario) and b.mode(scenario) != ACCOUNT
    try:
        view = View(b, scenario)
        p, _, problems = view.build()
        if p is None or any(x.level == "salah" for x in problems):
            raise DataError([])
        first = build_year(p, p.base_year, initial_stock(p), None)
    except (DataError, KeyError):
        return dict(empty=T("Persoalannya belum bisa disusun karena masih ada data yang salah. Lihat panel Pesan."), hand=hand)
    names = lambda ts: J(", ", [t if isinstance(t, str) else t.name for t in ts])
    free = lambda kind, name: not mixed or not b.planned(scenario, kind, name)
    techs = [t for t in p.techs if free(TECH, t.name)]
    if hand:
        aim = T("Tidak ada yang diminimalkan. Divo menghitung mundur dari permintaan memakai pangsa dan rencana yang Anda isi, lalu memeriksa apakah batasnya terlampaui.")
        chosen = [(T("Kapasitas baru"), T("Kekurangan kapasitas dibangun otomatis di luar rencana Anda"), names(t for t in techs if t.buildable))]
    else:
        costs = [T("cicilan investasi tahun itu"), T("biaya operasi"), T("energi dan bahan")]
        costs += [T("pajak energi")] if any(any(values(f.tax)) for f in p.flows) else []
        costs += [T("harga karbon")] if any(values(p.carbon_price)) else []
        aim = T("Jumlah biaya setiap tahun dibuat serendah mungkin, dihitung satu per satu dari {0} sampai {1}: {2}. Investasi tahun sebelumnya sudah menjadi kewajiban, jadi tidak ikut ditimbang lagi.", p.base_year, p.end_year, J(", ", costs))
        if mixed:
            one, two = (SUPPLY_SIDE, DEMAND_SIDE) if b.mode(scenario) == FREE_SUPPLY else (DEMAND_SIDE, SUPPLY_SIDE)
            aim = T("Solver hanya memilih di modul {0}. Pangsa dan rencana di modul {1} mengikuti isian Anda. {2}", cap(T(one)), cap(T(two)), aim)
        mixes = [T("{0} di {1}", m.name, t.name) for t in techs for m in t.mixes if len(m.options) > 1]
        moves = [T("{0} menjadi {1}", r.source, t.name) for t in techs for r in t.retrofits]
        build = [t.name if t.start is None or t.start <= p.base_year else T("{0} (mulai {1})", t.name, t.start) for t in techs if t.buildable]
        chosen = [x for x in (
            (T("Produksi setiap teknologi"), T("Pangsa teknologi mengikuti dari sini"), names(techs)),
            (T("Kapasitas baru"), T("Berapa yang dibangun setiap tahun"), names(build)),
            (T("Retrofit"), T("Pabrik lama yang diubah menjadi teknologi lain"), names(moves)),
            (T("Campuran bahan bakar"), T("Porsi setiap bahan bakar di dalam pilihan yang diizinkan"), names(mixes)),
            (T("Pembelian"), T("Energi dan bahan yang dibeli dari luar"), names([f.name for f in p.flows if f.price is not None and free(FLOW, f.name)] + [s.name for s in p.suppliers if s.kind != "rec" and free(SUPPLIER, s.name)])),
            (T("REC##hasil"), T("Berapa sertifikat yang dibeli untuk mengurangi Scope 2 berbasis pasar"), names([s.name for s in p.suppliers if s.kind == "rec" and free(SUPPLIER, s.name)])),
            (T("Pensiun dini"), T("Dinilai dari penghematan tahun itu saja, bukan dari seluruh sisa umur"), names(t for t in techs if t.replace == "dini")),
            (T("Perpanjangan umur"), T("Berapa dari yang umurnya habis tetap dipakai"), names(t for t in techs if t.replace == "perpanjang"))) if x[2]]
    return dict(empty="", hand=hand, mode=f"{b.mode(scenario)}##mode" if not mixed else b.mode(scenario), aim=aim, keputusan=[dict(nama=a, arti=b_, isi=c) for a, b_, c in chosen], batas=_limits(b, view, scenario, run, hand), tetap=_always(b, p),
                ukuran=T("Persoalan tahun {0}: {1} keputusan dan {2} batas.", p.base_year, len(first.cost), len(first.rows)) if not hand else "", dihitung=run is not None, usang=stale)


def _limits(b, view, scenario, run, hand) -> list:
    out = []
    names = [x.name for x in b.limits]
    # Nama "X (laju)" menunjuk batas X, kecuali memang ada batas bernama persis begitu
    owner = lambda n: n if n in names else n[:-7] if n.endswith(" (laju)") else n
    years = range(b.base_year, b.end_year + 1)
    for x in b.limits:
        def shown(var):
            a = Addr(LIMIT, x.name, var)
            v = b.find(scenario, a)[0]
            s = view.series(a) if v is not None else None
            if s is None:
                return None
            unit = v.unit if v.unit != "*" else table.hint(b, a)
            k = float(table._scale(b, a, v) or 1)
            got = [(y, z / k) for y in years if (z := at(s, y)) is not None]
            if not got:
                return None
            text = lambda z: T("{0}%", number(z, 4)) if unit == "%" else T("{0} {1}", number(z, 4), Unit(unit))
            lo, hi = got[0], got[-1]
            return text(lo[1]) if all(abs(z - lo[1]) <= 1e-9 * max(1, abs(z)) for _, z in got) else T("{0} ({1}) → {2} ({3})", text(lo[1]), lo[0], text(hi[1]), hi[0])
        parts = [(w, shown(v)) for w, v in ((T("paling sedikit"), "minimum"), (T("paling banyak"), "maksimum"), (T("naik paling sedikit"), "laju minimum"), (T("naik paling banyak"), "laju maksimum"))
                 if v in table.LIMIT_TYPES[x.type][2]] if x.type in table.LIMIT_TYPES else []
        said = [T("{0} {1}", w, s) for w, s in parts if s is not None]
        if not said:
            continue
        broken = spans(r["tahun"] for r in run.result["violations"] if owner(r["batas"]) == x.name) if run else ""
        tight = spans(r["tahun"] for r in run.result.get("active", ()) if owner(r["batas"]) == x.name and (r["harga"] is None or r["harga"] > 0)) if run else ""
        state = ("langgar", T("Dilanggar {0}", broken)) if broken else ("belum", T("Belum dihitung")) if not run else \
            ("mentok", T("Tepat di batas {0}", tight) if hand else T("Menahan solver {0}", tight)) if tight else ("longgar", T("Terpenuhi") if hand else T("Tidak menahan"))
        out.append(dict(nama=x.name, jenis=T("{0} ({1})", cap(T(x.type)), x.covers) if x.covers else cap(T(x.type)), isi=cap(J("; ", said)), kunci="objek:Batas/" + x.name, status=state[0], teks=state[1]))
    return out


def _always(b, p) -> list:
    """Batas yang melekat pada model, supaya pengguna tahu bahwa isian teknologinya ikut membatasi."""
    pick = lambda fits: [t.name for t in p.techs if fits(t)]
    out = [T("Permintaan {0} terpenuhi setiap tahun.", J(", ", [f.name for f in p.flows if any(values(f.demand))])), T("Pasokan setiap energi, bahan, dan produk antara mencukupi pemakaiannya."),
           T("Produksi tidak melebihi kapasitas terpasang.")]
    bought = lambda f: [T("{0} dibeli", x.name) for x in p.flows if f(x)] + [x.name for x in p.suppliers if f(x)]
    for got, text in ((bought(lambda x: getattr(x, "min", None) is not None or getattr(x, "max", None) is not None), T("Volume pembelian dibatasi untuk {0}.")),
                      (bought(lambda x: getattr(x, "power_max", None) is not None), T("Daya tersambung dibatasi untuk {0}.")),
                      ([x.name for x in p.suppliers if x.kind == "rec"], T("REC paling banyak sebesar listrik yang dibeli: {0}.")),
                      ([t.name for t in p.techs if any(n in (f"Kapasitas maksimum {t.name}", f"Pangsa pasokan {t.name}") for n in (x.name for x in p.limits)) and b.limit(f"Kapasitas maksimum {t.name}") is None],
                       T("Kapasitas atau pangsa pasokan dibatasi untuk {0}."))):
        if got:
            out.append(T(text.key, J(", ", got)))
    lists = ((lambda t: any(v < 1 for v in values(t.available)), T("Faktor ketersediaan membatasi {0}.")), (lambda t: any(v > 0 for v in values(t.least)), T("Beban minimum berlaku untuk {0}.")),
             (lambda t: t.start is not None and t.start > p.base_year, T("Belum boleh dibangun sampai tahun tersedianya: {0}.")), (lambda t: not t.buildable, T("Tidak boleh dibangun baru: {0}.")))
    for fits, text in lists:
        if got := pick(fits):
            out.append(T(text.key, J(", ", got)))
    return out
