"""Daftar semua data yang bisa diisi: letak, satuan, nilai bawaan, dan artinya.

Setiap data punya alamat (objek, nama, variabel, rincian, rincian 2), misalnya
("Teknologi", "Kiln lama", "pemakaian", "Batu kapur", "").
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from .bahasa import J, T
from .gases import DEFAULT_GWP, GWP, SCOPES
from .model import BASES
from .series import Value

PROJECT, ASSUMPTION, FLOW, TECH, LIMIT, SUPPLIER = "Proyek", "Asumsi", "Aliran", "Teknologi", "Batas", "Pemasok"
KINDS = (PROJECT, ASSUMPTION, FLOW, TECH, LIMIT, SUPPLIER)
INF = float("inf")


class Addr(NamedTuple):
    kind: str
    name: str
    var: str
    item: str = ""
    sub: str = ""

    def __str__(self):
        return J(" / ", [x for x in (T(self.kind), self.name, T(self.var), self.item, self.sub) if x])


@dataclass(frozen=True)
class Var:
    kind: str
    name: str
    unit: tuple                     # kode bagian satuan; lihat Book.target
    help: str
    default: Value | None = None
    lo: float = 0.0
    hi: float = INF
    form: str = "deret"             # deret | angka | bulat | pilihan
    item: str = ""                  # isi kolom Rincian: aliran | campuran | teknologi | tahun | pemasok
    sub: str = ""                   # isi kolom Rincian 2
    choices: tuple = ()
    decision: bool = False          # keputusan untuk mode accounting, bukan data
    base_only: bool = False         # hanya bisa diisi di Data dasar
    advise: bool = False            # beri tahu bila nilai bawaannya yang terpakai


def _n(x, unit=""):
    return Value("tetap", float(x), unit=unit)


def _c(x):
    return Value("pilihan", text=x)


def _power(kind):
    """Biaya beban dan daya tersambung: untuk pemasok "Beli" di alirannya, dan untuk pemasok tambahan."""
    return (
        Var(kind, "biaya beban", ("uang", "/daya"), T("Biaya per MW daya tersambung per tahun. Tarif per kVA per bulan boleh ditulis apa adanya, misalnya Rp/kVA/bulan."), _n(0, "*")),
        Var(kind, "daya tersambung", ("daya",), T("Daya yang tetap dibayar walau pemakaiannya lebih rendah. Di atasnya, daya mengikuti pembelian."), _n(0, "*")),
        Var(kind, "batas daya", ("daya",), T("Daya tersambung paling besar. Kosong berarti tidak dibatasi.")),
        Var(kind, "faktor beban", (), T("Pemakaian rata-rata dibagi daya tersambung. Bila dayanya dalam kVA, kalikan juga dengan faktor daya."), _n(100, "%"), lo=1e-6, hi=1.0))


VARS = [
    Var(PROJECT, "harga karbon", ("uang", "/co2"), T("Harga atau pajak karbon."), _n(0, "*")),
    Var(PROJECT, "harga karbon untuk Scope 2", (), T("Apakah CO2 listrik jaringan ikut dikenai harga karbon."), _c("tidak"),
        form="pilihan", choices=("ya", "tidak")),
    Var(PROJECT, "basis Scope 2 untuk harga karbon", (), T("lokasi = memakai faktor emisi jaringan; pasar = memakai faktor emisi kontrak, sehingga REC ikut mengurangi biayanya."), _c("lokasi"),
        form="pilihan", choices=BASES),
    Var(PROJECT, "diskonto sosial", (), T("Tingkat diskonto untuk melaporkan biaya program."), _n(5, "%"), form="angka"),
    Var(PROJECT, "cakupan gas", (), T("Gas rumah kaca yang dihitung. CO2e menambahkan CH4, N2O, dan gas proses, lalu menyetarakannya dengan CO2."), _c("CO2"),
        form="pilihan", choices=tuple(SCOPES), base_only=True),
    Var(PROJECT, "edisi GWP", (), T("Edisi IPCC untuk nilai pemanasan global. AR5 sama dengan inventarisasi GRK Indonesia."), _c(DEFAULT_GWP),
        form="pilihan", choices=tuple(GWP), base_only=True),
    Var(PROJECT, "gas untuk harga karbon", (), T("CO2: harga karbon hanya mengenai CO2. CO2e: gas lain ikut dikenai."), _c("CO2"), form="pilihan",
        choices=tuple(SCOPES)),
    Var(PROJECT, "statistik emisi Scope 1", ("co2",), T("Emisi tahun dasar menurut catatan resmi, untuk kalibrasi. Tidak ikut dihitung."), form="angka", base_only=True),
    Var(PROJECT, "statistik emisi Scope 2", ("co2",), T("Emisi listrik tahun dasar menurut catatan resmi, untuk kalibrasi. Tidak ikut dihitung."), form="angka",
        base_only=True),
    Var(ASSUMPTION, "nilai", ("bebas",), T("Angka yang dipakai banyak data lewat rumus. Satuannya hanya keterangan."), lo=-INF),

    Var(FLOW, "permintaan", ("aliran",), T("Permintaan akhir per tahun."), _n(0, "*")),
    Var(FLOW, "harga", ("uang", "/aliran"), T("Harga beli dari luar. Kosong berarti tidak bisa dibeli.")),
    Var(FLOW, "pajak energi", ("uang", "/aliran"), T("Pajak per satuan yang dibeli."), _n(0, "*")),
    Var(FLOW, "nilai kalor", ("kalor",), T("Nilai kalor bersih, untuk mengubah ton menjadi energi."), form="angka", base_only=True),
    Var(FLOW, "faktor emisi fosil", ("co2", "/aliran"), T("CO2 fosil per satuan yang dibakar."), _n(0, "*")),
    Var(FLOW, "faktor emisi biogenik", ("co2", "/aliran"), T("CO2 biogenik per satuan yang dibakar."), _n(0, "*")),
    Var(FLOW, "faktor emisi Scope 2", ("co2", "/aliran"), T("CO2 per satuan yang dibeli, untuk listrik jaringan."), _n(0, "*")),
    Var(FLOW, "faktor emisi Scope 2 pasar", ("co2", "/aliran"), T("CO2 per satuan yang dibeli menurut kontraknya (berbasis pasar). Kosong berarti sama dengan faktor emisi Scope 2.")),
    Var(FLOW, "faktor emisi CH4", ("ch4", "/aliran"), T("CH4 per satuan yang dibakar. Dipakai hanya bila cakupan gas CO2e."), _n(0, "*")),
    Var(FLOW, "faktor emisi N2O", ("n2o", "/aliran"), T("N2O per satuan yang dibakar. Dipakai hanya bila cakupan gas CO2e."), _n(0, "*")),
    *_power(FLOW),
    Var(FLOW, "tingkat pasokan", (), T("Bagian produksi yang sampai ke pemakai."), _n(100, "%"), lo=1e-9),
    Var(FLOW, "pangsa", (), T("Accounting: pangsa setiap pemasok. Jumlahnya 100%; satu pemasok boleh 'sisanya'."), hi=1.0,
        item="pemasok", decision=True),
    Var(FLOW, "statistik pemakaian", ("aliran",), T("Pembelian tahun dasar menurut catatan resmi, untuk kalibrasi. Tidak ikut dihitung."), form="angka", base_only=True),
    Var(FLOW, "faktor kalibrasi", (), T("Pengali pemakaian aliran ini di semua teknologi, supaya tahun dasar cocok dengan statistik."), _n(100, "%"), lo=1e-9,
        form="angka", base_only=True),

    Var(TECH, "hasil", ("aliran:item", "/utama"), T("Hasil per satuan produk utama. Produk utama sendiri 1."), item="aliran"),
    Var(TECH, "pemakaian", ("aliran:item", "/utama"), T("Pemakaian energi atau bahan per satuan produk utama."), item="aliran"),
    Var(TECH, "porsi bahan baku", (), T("Bagian yang tidak dibakar, jadi tidak menghasilkan CO2."), _n(0, "%"), hi=1.0, item="aliran"),
    Var(TECH, "efisiensi", (), T("Pilihan selain pemakaian: energi hasil dibagi energi masuk. Divo menghitung pemakaiannya. Pakai salah satu saja."), lo=1e-6,
        item="aliran"),
    Var(TECH, "penurunan kinerja", (), T("Tambahan pemakaian energi setiap tahun umur alat, sejak dibangun atau diretrofit."), _n(0, "%"), hi=1.0, form="angka"),
    Var(TECH, "kebutuhan campuran", ("campuran", "/utama"), T("Kebutuhan yang boleh dipenuhi beberapa bahan bakar."), item="campuran"),
    Var(TECH, "pilihan campuran", ("aliran:sub", "/campuran"), T("Bahan bakar yang boleh dipakai. 100% berarti sama efisiennya."),
        lo=1e-12, item="campuran", sub="aliran"),
    Var(TECH, "pangsa campuran", (), T("Accounting: pangsa setiap bahan bakar dalam campuran."), hi=1.0, item="campuran",
        sub="aliran", decision=True),
    Var(TECH, "CO2 proses", ("co2", "/utama"), T("CO2 bukan dari pembakaran, misalnya kalsinasi."), _n(0, "*")),
    Var(TECH, "tingkat penangkapan", (), T("Bagian CO2 yang ditangkap."), _n(0, "%"), hi=1.0),
    Var(TECH, "faktor CH4 pembakaran", ("ch4", "/aliran:item"), T("Menggantikan faktor CH4 bahan bakar itu khusus di teknologi ini, misalnya karena jenis tungkunya."),
        item="aliran"),
    Var(TECH, "faktor N2O pembakaran", ("n2o", "/aliran:item"), T("Menggantikan faktor N2O bahan bakar itu khusus di teknologi ini."), item="aliran"),
    Var(TECH, "gas proses", ("gas", "/utama"), T("Gas rumah kaca dari proses, bukan pembakaran, misalnya N2O asam nitrat atau PFC peleburan aluminium. Tidak ikut ditangkap."),
        item="gas"),
    Var(TECH, "investasi", ("uang", "/kapasitas"), T("Investasi per satuan kapasitas tahunan. Bila pemasangan dan infrastruktur diisi terpisah, di sini cukup alatnya."), _n(0, "*"), advise=True),
    Var(TECH, "investasi pemasangan", ("uang", "/kapasitas"), T("Biaya pemasangan, ditambahkan ke investasi."), _n(0, "*")),
    Var(TECH, "investasi infrastruktur", ("uang", "/kapasitas"), T("Biaya infrastruktur pendukung, misalnya gardu atau pipa. Ditambahkan ke investasi."), _n(0, "*")),
    Var(TECH, "penurunan investasi", (), T("Penurunan investasi setiap tahun sesudah tahun dasar, mengikuti tahun pasang. Berlaku untuk ketiga bagian investasi."), _n(0, "%"),
        hi=1.0, form="angka"),
    Var(TECH, "masa bangun", ("tahun",), T("Lama pembangunan. Menambah bunga selama pembangunan; tidak menunda tahun mulai beroperasi."), _n(0, "tahun"), form="bulat"),
    Var(TECH, "subsidi investasi", (), T("Bagian investasi yang ditanggung subsidi."), _n(0, "%"), hi=1.0),
    Var(TECH, "porsi valuta asing", (), T("Bagian biaya investasi yang dibayar menurut harga luar negeri. Diisi 100% saat harga dari paket LCT dipakai. Dipakai uji kurs di layar Sensitivitas."), _n(0, "%"),
        hi=1.0, form="angka"),
    Var(TECH, "biaya operasi", ("uang", "/utama"), T("Biaya operasi variabel di luar energi dan bahan. Dibayar sesuai produksi."), _n(0, "*"), advise=True),
    Var(TECH, "biaya operasi tetap", ("uang", "/kapasitas"), T("Dibayar setiap tahun selama alatnya berdiri, dipakai atau tidak. Bisa menjadi alasan pensiun dini."), _n(0, "*")),
    Var(TECH, "biaya operasi tetap dari investasi", (), T("Seperti biaya operasi tetap, tetapi diisi sebagai persen dari investasi per tahun. Bila keduanya diisi, keduanya dijumlahkan."),
        _n(0, "%")),
    Var(TECH, "subsidi operasi", (), T("Bagian biaya operasi yang ditanggung subsidi."), _n(0, "%"), hi=1.0),
    Var(TECH, "tingkat operasi", ("utama", "/kapasitas"), T("Pemakaian kapasitas paling tinggi dalam setahun."), _n(100, "%"), lo=1e-9),
    Var(TECH, "faktor ketersediaan", (), T("Bagian tahun saat alat bisa dipakai, sisanya untuk perawatan. Mengalikan tingkat operasi."), _n(100, "%"), lo=1e-9, hi=1.0),
    Var(TECH, "beban minimum", (), T("Produksi paling rendah selama alatnya berdiri, dalam persen dari kapasitas."), _n(0, "%"), hi=1.0),
    Var(TECH, "penghematan operasi", (), T("Penghematan energi dari perbaikan operasi."), _n(0, "%"), hi=1.0),
    Var(TECH, "tingkat diskonto", (), T("Biaya modal teknologi ini, yaitu tingkat pengembalian yang diminta investor. Menghitung cicilan tahunannya."), _n(10, "%"), form="angka", advise=True),
    Var(TECH, "umur", ("tahun",), T("Umur pakai, dalam tahun."), _n(20, "tahun"), lo=1, form="bulat", base_only=True, advise=True),
    Var(TECH, "kapasitas awal", ("kapasitas",), T("Stok di tahun dasar menurut tahun pasang. Rincian = tahun pasang."),
        form="angka", item="tahun", base_only=True),
    Var(TECH, "boleh dibangun", (), T("Apakah kapasitas baru boleh dibangun."), _c("ya"), form="pilihan", choices=("ya", "tidak"),
        base_only=True),
    Var(TECH, "tahun tersedia", ("polos",), T("Tahun pertama teknologi ini boleh dibangun. Kosong berarti sudah tersedia."), lo=1, form="bulat"),
    Var(TECH, "TRL", ("polos",), T("Tingkat kesiapan teknologi, 1 sampai 9. Hanya untuk menyaring tabel; tidak ikut dihitung."), lo=1, hi=9, form="bulat", base_only=True),
    Var(TECH, "cara pensiun", (), T("umur = utuh sampai umur habis; rata = 1/umur tiap tahun; weibull = bertahap."), _c("umur"),
        form="pilihan", choices=("umur", "rata", "weibull"), base_only=True),
    Var(TECH, "cara pergantian", (), T("alami = menunggu umurnya habis; dini = boleh dipensiunkan lebih awal; perpanjang = umurnya boleh diperpanjang dengan biaya."),
        _c("alami"), form="pilihan", choices=("alami", "dini", "perpanjang")),
    Var(TECH, "biaya perpanjangan", ("uang", "/kapasitas"), T("Biaya memperpanjang umur, dibayar sekali saat umurnya habis dan dicicil selama masa perpanjangan."), _n(0, "*")),
    Var(TECH, "lama perpanjangan", ("tahun",), T("Tambahan umur setelah diperpanjang. Setiap alat hanya bisa diperpanjang satu kali."), _n(10, "tahun"), lo=1, form="bulat"),
    Var(TECH, "biaya pembongkaran", ("uang", "/kapasitas"), T("Dibayar saat alatnya pensiun."), _n(0, "*")),
    Var(TECH, "nilai sisa", ("uang", "/kapasitas"), T("Diterima saat alatnya pensiun, misalnya dari penjualan besi tua."), _n(0, "*")),
    Var(TECH, "bentuk Weibull", ("polos",), T("Bentuk kurva pensiun Weibull."), _n(3), lo=1, form="angka", base_only=True),
    Var(TECH, "biaya retrofit", ("uang", "/kapasitas"), T("Biaya mengubah teknologi asal (Rincian) menjadi teknologi ini."),
        item="teknologi"),
    Var(TECH, "subsidi retrofit", (), T("Bagian biaya retrofit yang ditanggung subsidi."), _n(0, "%"), hi=1.0, item="teknologi"),
    Var(TECH, "umur cicilan retrofit", ("tahun",), T("Kosong berarti umur teknologi ini."), lo=1, form="bulat",
        item="teknologi", base_only=True),
    Var(TECH, "rencana pembangunan", ("kapasitas",), T("Accounting: kapasitas baru di tahun tertentu. Kekurangannya dibangun otomatis."),
        _n(0, "*"), decision=True),
    Var(TECH, "rencana retrofit", ("kapasitas",), T("Accounting: kapasitas teknologi asal (Rincian) yang diubah di tahun tertentu."),
        item="teknologi", decision=True),
    Var(TECH, "rencana pensiun dini", ("kapasitas",), T("Accounting: kapasitas yang dipensiunkan lebih awal di tahun tertentu. Yang tertua lebih dulu."), _n(0, "*"), decision=True),
    Var(TECH, "rencana perpanjangan", ("kapasitas",), T("Accounting: kapasitas habis umur yang diperpanjang di tahun tertentu."), _n(0, "*"), decision=True),

    Var(TECH, "kapasitas maksimum", ("kapasitas",), T("Kapasitas terpasang paling besar, misalnya karena lahan atau izin. Kosong berarti tidak dibatasi.")),
    Var(TECH, "luas tersedia", ("luas",), T("Luas atap atau lahan yang bisa dipakai. Dibagi kebutuhan luas menjadi kapasitas maksimum.")),
    Var(TECH, "kebutuhan luas", ("luas", "/kapasitas"), T("Luas yang dibutuhkan setiap satuan kapasitas, misalnya m2/kW untuk PLTS.")),
    Var(TECH, "pangsa pasokan maksimum", (), T("Bagian paling besar dari pasokan aliran yang dihasilkannya, misalnya batas serapan listrik PLTS."), hi=1.0),

    Var(LIMIT, "minimum", ("batas",), T("Batas bawah. Kosong berarti tidak ada.")),
    Var(LIMIT, "maksimum", ("batas",), T("Batas atas. Kosong berarti tidak ada. Batas emisi boleh negatif."), lo=-INF),
    Var(LIMIT, "laju minimum", (), T("Pertumbuhan paling rendah kapasitas baru terhadap tahun lalu."), lo=-1.0),
    Var(LIMIT, "laju maksimum", (), T("Pertumbuhan paling tinggi kapasitas baru terhadap tahun lalu."), lo=-1.0),
    Var(LIMIT, "dasar laju", ("batas",), T("Kapasitas baru terkecil yang dipakai sebagai dasar laju."), _n(0, "*"), form="angka"),

    Var(SUPPLIER, "harga", ("uang", "/aliran"), T("Harga beli per satuan. Kosong berarti pemasok ini belum dipakai. Untuk REC, harga per MWh yang ditutup.")),
    Var(SUPPLIER, "pajak energi", ("uang", "/aliran"), T("Pajak per satuan yang dibeli."), _n(0, "*")),
    Var(SUPPLIER, "faktor emisi Scope 2", ("co2", "/aliran"), T("CO2 per satuan menurut jaringan tempatnya mengalir (berbasis lokasi). Kosong berarti sama dengan alirannya.")),
    Var(SUPPLIER, "faktor emisi Scope 2 pasar", ("co2", "/aliran"), T("CO2 per satuan menurut kontraknya (berbasis pasar). Kosong berarti sama dengan yang berbasis lokasi.")),
    Var(SUPPLIER, "volume minimum", ("aliran",), T("Volume per tahun yang wajib dibeli selama masa kontrak.")),
    Var(SUPPLIER, "volume maksimum", ("aliran",), T("Volume paling banyak per tahun. Kosong berarti tidak dibatasi.")),
    Var(SUPPLIER, "tahun mulai", ("polos",), T("Tahun pertama bisa dibeli. Kosong berarti sejak tahun dasar."), lo=1, form="bulat"),
    Var(SUPPLIER, "tahun selesai", ("polos",), T("Tahun terakhir bisa dibeli. Kosong berarti sampai tahun akhir."), lo=1, form="bulat"),
    *_power(SUPPLIER),
    Var(SUPPLIER, "rencana pembelian", ("aliran",), T("Accounting: listrik yang ditutup REC ini per tahun, paling banyak sebesar pembeliannya."), _n(0, "*"), decision=True),
]
SPEC = {(v.kind, v.name): v for v in VARS}
STATS = ("statistik emisi Scope 1", "statistik emisi Scope 2", "statistik pemakaian")      # pembanding saja, tidak memengaruhi hasil

LIMIT_TYPES = {
    "pangsa teknologi": (T("Pangsa satu atau beberapa teknologi terhadap pasokan suatu aliran."), ("aliran", "teknologi"), ("minimum", "maksimum")),
    "pangsa campuran": (T("Pangsa satu bahan bakar dalam campuran suatu teknologi."), ("aliran", "teknologi", "campuran"), ("minimum", "maksimum")),
    "pembangunan": (T("Kapasitas baru per tahun."), ("teknologi",), ("minimum", "maksimum", "laju minimum", "laju maksimum", "dasar laju")),
    "stok": (T("Kapasitas terpasang."), ("teknologi",), ("minimum", "maksimum")),
    "pasokan": (T("Maksimum membatasi pembelian; minimum mewajibkan pemakaian."), ("aliran",), ("minimum", "maksimum")),
    "emisi": (T("CO2 bersih seluruh model, atau proses tertentu."), (), ("maksimum",)),
    "anggaran karbon": (T("Jumlah CO2 bersih beberapa tahun sekaligus. Hanya optimasi seluruh periode yang memakainya."), (), ("maksimum",)),
    "retrofit": (T("Kapasitas yang diretrofit per tahun. Teknologi diisi asal; tujuan."), ("teknologi",), ("maksimum",)),
}
BUDGET = "anggaran karbon"
EMISSION_TYPES = ("emisi", BUDGET)          # batas yang menghitung emisi
SUPPLIER_TYPES = {                      # {jenis: (nama, arti, variabelnya)}
    "beli": (T("Pembelian"), T("Dibeli dari luar tanpa ikatan volume, misalnya pemasok bahan bakar kedua atau golongan tarif lain."),
             ("harga", "pajak energi", "faktor emisi Scope 2", "faktor emisi Scope 2 pasar", "volume minimum", "volume maksimum", "tahun mulai", "tahun selesai",
              "biaya beban", "daya tersambung", "batas daya", "faktor beban")),
    "kontrak": (T("Kontrak"), T("Pembelian dengan masa kontrak serta volume minimum dan maksimum, misalnya PPA."),
                ("harga", "pajak energi", "faktor emisi Scope 2", "faktor emisi Scope 2 pasar", "volume minimum", "volume maksimum", "tahun mulai", "tahun selesai",
                 "biaya beban", "daya tersambung", "batas daya", "faktor beban")),
    "rec": (T("REC"), T("Sertifikat listrik terbarukan. Hanya mengurangi Scope 2 berbasis pasar, tidak menambah listrik."),
            ("harga", "volume minimum", "volume maksimum", "tahun mulai", "tahun selesai", "rencana pembelian")),
}
OPEN = ("volume minimum", "volume maksimum", "batas daya", "kapasitas maksimum", "luas tersedia", "pangsa pasokan maksimum")      # batas: boleh kosong di tahun historis
PLANS = ("rencana pembangunan", "rencana retrofit", "rencana pensiun dini", "rencana perpanjangan")      # diisi per tahun
NEEDS = {"rencana pensiun dini": "dini", "biaya perpanjangan": "perpanjang", "lama perpanjangan": "perpanjang", "rencana perpanjangan": "perpanjang"}      # hanya dipakai pada cara pergantian itu
FLOW_KINDS = ("energi", "bahan", "antara", "produk")
