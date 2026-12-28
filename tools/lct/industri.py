"""Data mentah empat industri v1.2: pulp dan kertas, amonia dan pupuk, tekstil, makanan dan minuman.

Setiap angka diketik seperti tercetak di dokumennya; `bangun.py` mencocokkannya dengan halaman aslinya. Halaman di sini
adalah nomor halaman PDF, dan nomor tercetaknya = PDF - selisih. Yang tidak ada di sumber dibiarkan kosong.
"""
E, L, P_ = "efisiensi energi", "pemanfaatan panas buang", "bahan bakar rendah karbon"

# ---- Pulp dan kertas: LBNL-6107E (2013) Tabel 2; USD 2010; investasi per ton kapasitas per tahun
# (id, nama id, nama en, proses, dasar, listrik kWh/t, bahan bakar GJ/t, energi akhir GJ/t, investasi USD/t, operasi USD/t, umur, halaman PDF, awal baris)
MASAK, KIMIA, MEKANIK, PUTIH, KERTAS_, UMUM = "pembuatan pulp", "pemulihan bahan kimia", "pembuatan pulp", "pembuatan pulp", "pembuatan kertas", "seluruh pabrik"
KERTAS = [
    ("kertas-digester-batch", "Perbaikan digester batch", "Batch digester modifications", MASAK, "pulp", 0, 3.20, 3.20, 6.60, .49, 20, 24, "Batch digester modifications"),
    ("kertas-digester-kontinu", "Perbaikan digester kontinu", "Continuous digester modifications", MASAK, "pulp", 0, .97, .97, 1.25, .16, 20, 24, "Continuous digester modifications"),
    ("kertas-evaporator-film", "Evaporator lindi hitam film jatuh", "Falling film black liquor evaporation", KIMIA, "pulp", 0, .80, .80, 90.00, 0, 25, 24, "Falling film black liquor evaporation"),
    ("kertas-lindi-pekat", "Pemekatan lindi hitam", "Black liquor concentration", KIMIA, "pulp", 0, .76, .76, 31.76, 0, 20, 24, "Black liquor concentration"),
    ("kertas-kiln-kapur", "Perbaikan tanur kapur", "Lime kiln modifications", KIMIA, "pulp", 0, .46, .46, 2.50, 0, 15, 24, "Lime kiln modifications"),
    ("kertas-refiner-ubah", "Perbaikan refiner pulp mekanis", "Refiner improvements", MEKANIK, "pulp", 305, 0, 1.10, 7.70, 2.60, 25, 24, "Refiner improvements"),
    ("kertas-panas-tmp", "Pemanfaatan panas pabrik pulp termomekanis", "Heat recovery in TMP mill", MEKANIK, "pulp", -149, 3.20, 2.66, 21.00, 18.00, 25, 24, "Heat recovery in TMP mill"),
    ("kertas-klorin-panas", "Pemanasan awal klorin dioksida", "Chlorine dioxide preheating", PUTIH, "pulp", 0, .59, .59, 2.06, 0, 15, 24, "Chlorine dioxide preheating"),
    ("kertas-refiner-cakram", "Refiner cakram ganda efisien", "High-efficiency double-disc refiners", KERTAS_, "kertas", 17, 0, .06, .89, 0, 20, 24, "High-efficiency double-disc refiners"),
    ("kertas-shoe-press", "Pengepres sepatu (shoe press)", "Shoe press", KERTAS_, "kertas", -17.63, 1.56, 1.49, 30.24, .75, 25, 24, "Shoe press"),
    ("kertas-sifon", "Sifon diam di silinder pengering", "Stationary siphons", "pengering", "kertas", 0, .89, .89, .05, 0, 20, 24, "Stationary siphons"),
    ("kertas-turbulator", "Batang turbulator di silinder pengering", "Turbulent bars", "pengering", "kertas", 0, .59, .59, .50, 0, 20, 24, "Turbulent bars"),
    ("kertas-tudung", "Tudung tertutup mesin kertas", "Enclosed paper machine hood", "pengering", "kertas", 7.44, 1.56, 1.59, 7.93, 0, 25, 24, "Enclose paper machine hood"),
    ("kertas-udara", "Optimasi sistem udara pengering", "Air system optimization", "pengering", "kertas", 0, .20, .20, 1.68, .07, 15, 24, "Air system optimization"),
    ("kertas-panas-buang", "Pemanfaatan panas buang mesin kertas", "Paper machine waste heat recovery", "pengering", "kertas", 0, .50, .50, 17.6, 1.60, 20, 25, "Waste heat recovery"),
    ("kertas-anaerobik", "Pengolahan air limbah anaerobik dengan pemanfaatan metana", "Anaerobic wastewater treatment and methane utilization", UMUM, "kertas", -2.52, .21, .20, 3.72, .22, 20, 25, "Anaerobic wastewater treatment"),
    ("kertas-lumpur", "Pemanfaatan lumpur sebagai bahan bakar", "Sludge recovery and utilization", UMUM, "kertas", .65, .28, .28, 1.26, 0, 20, 25, "Sludge recovery and utilization"),
    ("kertas-vakum", "Optimasi sistem vakum", "Vacuum system optimization", KERTAS_, "kertas", 5.56, 0, .02, 0, 0, 15, 25, "Vacuum system optimization"),
    ("kertas-vsd", "Penggerak kecepatan variabel pabrik kertas", "Adjustable-speed drives, paper mill", "motor dan pompa", "kertas", 10.5, 0, .04, .95, 0, 15, 25, "Adjustable-speed drives"),
    ("kertas-lampu", "Penerangan hemat energi pabrik kertas", "Energy-efficient lighting, paper mill", UMUM, "kertas", 14, 0, .05, 1.20, .01, 10, 25, "Energy-efficient lighting"),
    ("kertas-steam-trap", "Perawatan steam trap pabrik kertas", "Steam trap maintenance, paper mill", "boiler dan uap", "kertas", 0, 1.79, 1.79, 1.24, .06, 15, 25, "Steam traps maintenance"),
    ("kertas-kondensat", "Pengembalian kondensat pabrik kertas", "Condensate return, paper mill", "boiler dan uap", "kertas", 0, .21, .21, 1.18, 0, 15, 25, "Condensate return"),
    ("kertas-ems", "Manajemen energi waktu nyata pabrik kertas", "Real-time energy management system, paper mill", UMUM, "kertas", 0, .40, .40, 4.41, 0, 20, 25, "Real-time energy management system"),
]

# ---- Amonia: LBNL-183064 (2015) Tabel 7; RMB 2012 (6,31 RMB per USD menurut laporannya); umur tidak diberikan
# (id, nama id, nama en, proses, listrik kWh/t, bahan bakar GJ/t, investasi RMB/t, operasi RMB/t, halaman PDF, awal baris)
SINTESIS, GAS_, MURNI, GESER = "sintesis amonia", "gasifikasi dan reforming", "pemurnian gas", "konversi geser"
AMONIA = [
    ("amonia-katalis", "Katalis sintesis amonia baru", "New ammonia synthesis catalyst", SINTESIS, 0, .38, 280.5, 0, 22, "New catalyst for ammonia synthesis"),
    ("amonia-menara", "Menara sintesis aksial dan radial skala besar", "Large axial and radial synthesis tower", SINTESIS, 20.0, 3.22, 225.0, 0, 22, "Large-scale axial and radial ammonia"),
    ("amonia-internal-jr", "Internal menara sintesis tipe JR", "JR type synthesis tower internals", SINTESIS, 73.3, 0, 165.0, 0, 22, "internals with multi-stage"),
    ("amonia-tanpa-daya", "Pemulihan amonia tanpa daya", "Unpowered ammonia recovery", SINTESIS, 0, .94, 8.0, 0, 22, "Unpowered ammonia-recovery"),
    ("amonia-pengering-sintesis", "Pengering saringan molekul gas sintesis", "Synthesis gas molecular sieve dryer", SINTESIS, 0, .67, 57.6, 0, 22, "Synthesis-gas molecular sieve dryer"),
    ("amonia-kendali-suhu", "Kendali otomatis suhu reaktor sintesis", "Automatic synthesis reactor temperature control", SINTESIS, 40.0, .51, 5.0, 0, 22, "Automatic control and optimization of"),
    ("amonia-tungku-limbah", "Tungku pembakaran unggun fluida tiga limbah", "Three-waste fluidized-bed combustion furnace", GAS_, 0, 2.32, 65.0, 0, 22, "Three-waste fluidized-mix combustion"),
    ("amonia-panas-reformer", "Pemanfaatan panas gas buang reformer", "Reformer flue gas heat recovery", GAS_, 0, .17, 3.5, 0, 22, "Heat recovery from re-former flue gas"),
    ("amonia-reforming-rendah", "Teknologi reforming gas alam hemat energi", "Low-energy natural gas reforming", GAS_, -250.0, 3.31, 1100.0, 0, 22, "Low-energy natural-gas re-forming"),
    ("amonia-pre-reformer", "Pre-reformer adiabatik", "Adiabatic pre-reformer", GAS_, 58.10, 0, 67.7, 0, 22, "Adiabatic pre-re-former"),
    ("amonia-gasifikasi-tekanan", "Gasifikasi batu bara bertekanan tinggi", "High-pressure coal gasification", GAS_, 27.80, 0, 60.0, 0, 22, "High-pressure coal-gasification"),
    ("amonia-gasifikasi-nozel", "Gasifikasi bubur batu bara multi-nozel", "Multi-nozzle coal-water slurry gasification", GAS_, 0, 6.44, 925.0, 0, 23, "Multi-nozzle opposed coal-water slurry"),
    ("amonia-gasifikasi-serbuk", "Gasifikasi serbuk batu bara bertekanan", "Pulverized coal pressure gasification", GAS_, 0, 6.44, 900.0, 0, 23, "Pulverized coal pressure-gasification"),
    ("amonia-gasifikasi-slag", "Gasifikasi bubur batu bara slag dan non-slag", "Slag and non-slag coal-water slurry gasification", GAS_, 0, 6.44, 800.0, 0, 23, "Slag and non-slag coal-water slurry"),
    ("amonia-panas-gas-reformer", "Pemanfaatan panas buang gas reformer untuk listrik", "Waste heat recovery from reformer flue gas", GAS_, 13.90, .05, 8.5, 0, 23, "Recovering waste heat from reformer"),
    ("amonia-mdea", "Penghilangan CO2 dengan larutan MDEA", "CO2 removal with MDEA solution", MURNI, 0, 3.52, 28.0, 0, 23, "CO2 removal system using N-"),
    ("amonia-psa", "Penghilangan CO2 dengan PSA dua tahap", "Two-stage PSA CO2 removal", MURNI, 0, 1.86, 200.0, 65, 23, "adsorption) CO2 removal"),
    ("amonia-nhd", "Penghilangan CO2 hemat energi (NHD)", "Low-energy CO2 removal (NHD)", MURNI, 0, 5.80, 310.0, 140, 23, "e.g., NHD"),
    ("amonia-rectisol", "Absorpsi metanol suhu rendah (Rectisol)", "Low-temperature methanol absorption (Rectisol)", MURNI, 0, .57, 370.0, 120, 23, "Low-temperature methanol absorption"),
    ("amonia-metanolisasi-autotermik", "Metanolisasi dan metanasi autotermik", "Autothermal methanolizing and methanation", MURNI, 0, 1.13, 250.0, 0, 23, "Full autothermic non-constant pressure"),
    ("amonia-metanolisasi-pemurnian", "Pemurnian metanolisasi-hidrokarbilasi", "Methanolization-hydrocarbylation purification", MURNI, 50.00, .88, 140.0, 0, 23, "Methanolization-hydrocarbylation"),
    ("amonia-geser-rendah", "Konversi geser suhu rendah penuh", "All low-temperature shift conversion", GESER, 0, .45, 100.0, 0, 23, "All low-temperature conversion"),
    ("amonia-geser-menengah", "Konversi geser suhu menengah dan rendah", "Medium-low-low temperature shift conversion", GESER, 0, 1.50, 60.0, 0, 23, "Medium-low-low temperature"),
    ("amonia-siklus-gabungan", "Siklus gabungan pabrik amonia", "Combined cycle, ammonia plant", "pembangkit di lokasi", 0, 2.32, 250.0, 0, 24, "Combined-cycle technology"),
    ("amonia-kondensor", "Kondensor evaporatif", "Evaporative condenser cooling", "pendingin", 25.00, 0, 15.0, 0, 24, "Evaporative condenser cooling"),
    ("amonia-rotor", "Rotor efisiensi tinggi", "High-efficiency rotor", "motor dan pompa", 1.22, 0, 2.0, 0, 24, "High-efficiency rotor technology"),
]

# ---- Asam nitrat: US EPA (2010) Tabel 3; hanya persen pengurangan N2O (biayanya per ton CO2e, tidak bisa dipakai per kapasitas)
# (id, nama id, nama en, pengurangan % (tengah), rendah, tinggi, yang dicari)
NITRAT = [
    ("nitrat-primer", "Pengurangan N2O primer (katalis oksidasi amonia)", "Primary N2O control (ammonia oxidation catalyst)", 57.5, 30, 85, ["30", "85"]),
    ("nitrat-sekunder", "Katalis dekomposisi N2O sekunder", "Secondary N2O decomposition catalyst", 80, 70, 90, ["70", "90"]),
    ("nitrat-tersier", "Reaktor katalitik N2O tersier", "Tertiary catalytic N2O reactor", 80, 0, 0, ["80"]),
    ("nitrat-nscr", "Reduksi katalitik non-selektif (NSCR)", "Non-selective catalytic reduction (NSCR)", 80, 0, 0, ["80"]),
]

# ---- Tekstil: LBNL-3970E (2010); angka per ton benang atau kain
# (id, nama id, nama en, proses, dasar, hemat bahan bakar, hemat listrik, investasi USD/t, halaman PDF, catatan)
# bahan bakar/listrik: (tengah, rendah, tinggi, satuan tercetak, yang dicari) atau None
PINTAL, CELUP, FINIS = "pemintalan", "pencelupan dan penyelesaian", "pencelupan dan penyelesaian"
TEKSTIL = [
    ("tekstil-pita-spindel", "Pita spindel sandwich sintetis", "Synthetic sandwich spindle tapes", PINTAL, "benang", None, (92.5, 0, 0, "kWh/t", ["92.5"]), None, 25, ""),
    ("tekstil-panas-cuci", "Pemanfaatan panas mesin cuci kontinu", "Heat recovery on continuous washing machines", CELUP, "kain", (5, 0, 0, "GJ/t", ["5"]), None, None, 36, ""),
    ("tekstil-air-pendingin", "Pemanfaatan air pendingin mesin celup batch", "Cooling water recovery in batch dyeing machines", CELUP, "kain", (1.85, 1.6, 2.1, "GJ/t", ["1.6", "2.1"]), None, None, 36, ""),
    ("tekstil-pad-batch", "Pencelupan cold-pad-batch", "Cold-pad-batch dyeing", CELUP, "kain", (16.3, 0, 0, "GJ/t", ["16.3"]), None, None, 36, "Per ton kain yang dicelup."),
    ("tekstil-air-bilas", "Pemanfaatan panas air bilas", "Heat recovery from hot rinse water", CELUP, "kain", (4.45, 1.4, 7.5, "GJ/t", ["1.4", "7.5"]), None, None, 37, ""),
    ("tekstil-gelombang-mikro", "Pengering bobin gelombang mikro tekanan rendah", "Low-pressure microwave bobbin dryer", "pengering", "benang", None, (107, 0, 0, "kWh/t", ["107"]), None, 37, ""),
    ("tekstil-frekuensi-tinggi", "Pengering bobin frekuensi tinggi tekanan rendah", "High-frequency reduced-pressure bobbin dryer", "pengering", "benang", None, (200, 0, 0, "kWh/t", ["200"]), None, 37, ""),
    ("tekstil-kondensat", "Pengembalian kondensat di pencelupan", "Condensate recovery in wet processing", "boiler dan uap", "kain", (1.65, 1.3, 2, "GJ/t", ["1.3", "2"]), None, None, 38, ""),
    ("tekstil-penukar-limbah", "Penukar panas air limbah proses basah", "Wastewater heat exchangers in wet processing", CELUP, "kain", (1.25, 1.1, 1.4, "GJ/t", ["1.1", "1.4"]), None, None, 38, ""),
    ("tekstil-isolasi", "Penguatan isolasi mesin dan sistem uap", "Reinforced insulation of machines and steam systems", CELUP, "kain", (4, 0, 0, "GJ/t", ["4"]), (6.3, 0, 0, "kWh/t", ["6.3"]), (5.2, ["5.2"]), 46,
     "Investasinya disebut per ton kain yang diproses; Divo membacanya sebagai per ton kapasitas per tahun."),
    ("tekstil-bocor-udara", "Perbaikan kebocoran udara tekan", "Compressed air leak repair", "udara tekan", "kain", None, (30.7, 2.3, 59.1, "kWh/t", ["2.3", "59.1"]), None, 98, ""),
    ("tekstil-saringan-batu-bara", "Saringan batu bara spiral untuk ketel", "Spiral coal screen for boilers", "boiler dan uap", "kain", (1.8, 0, 0, "GJ/t", ["1.8"]), None, None, 110, "Hanya untuk ketel batu bara."),
    ("tekstil-ekonomiser", "Ekonomiser gas buang ketel tekstil", "Stack gas economizer, textile boiler", "boiler dan uap", "kain", (1.5, 0, 0, "GJ/t", ["1.5"]), None, None, 111, ""),
    ("tekstil-pipa-uap", "Isolasi pipa, katup, dan flensa uap", "Insulation of steam pipes, valves, and flanges", "boiler dan uap", "kain", (.4445, .005, .884, "GJ/t", ["5", "884"]), None, None, 112,
     "Sumbernya memberi 5 sampai 884 MJ per ton; rentangnya sangat lebar."),
]

# ---- Makanan dan minuman: LBNL-50934 (2003) Tabel 8 dan 9, hemat energi primer pabrik bir dalam kBtu/barel.
# Hanya tindakan panas, sehingga energi primernya sama dengan bahan bakar. GJ/kL = kBtu/barel x 0,009 (faktor di sumbernya).
# (id, nama id, nama en, proses, rendah, tinggi (sama bila satu angka), yang dicari, halaman PDF, awal baris)
MINUM = "pengolahan minuman"
# (..., cara pdftotext: tabel 8 hanya terbaca berurutan dengan "-raw", baris pasteurisasi kilat dengan "-table")
BIR = [
    ("bir-kondensor-uap", "Kondensor uap ketel wort", "Wort kettle vapor condensers", MINUM, 1, 22, 53, "Vapor condensers"),
    ("bir-kompresi-termal", "Kompresi ulang uap secara termal", "Thermal vapor recompression", MINUM, 16, 18, 53, "Thermal vapor recompression"),
    ("bir-merlin", "Pendidihan wort sistem Merlin", "Merlin wort boiling system", MINUM, 31, 31, 53, "Steineker Merlin system"),
    ("bir-tekanan-rendah", "Pendidihan wort bertekanan rendah", "Low-pressure wort boiling", MINUM, 32, 40, 53, "Low pressure wort boiling"),
    ("bir-stripping", "Pelucutan wort (wort stripping)", "Wort stripping", MINUM, 20, 42, 53, "Wort stripping"),
    ("bir-pendingin-wort", "Pendinginan wort hemat energi", "Energy-efficient wort cooling", MINUM, 17, 17, 53, "Wort cooling"),
    ("bir-panas-pasteurisasi", "Pemanfaatan panas pasteurisasi", "Heat recovery at pasteurization", MINUM, 1, 1, 53, "Heat recovery-pasteurization"),
    ("bir-pasteurisasi-kilat", "Pasteurisasi kilat", "Flash pasteurization", MINUM, 6, 14, 53, "Flash pasteurization"),
    ("bir-panas-cuci", "Pemanfaatan panas pencucian kemasan", "Heat recovery on packaging washing", MINUM, 6, 6, 53, "Heat recovery washing"),
    ("bir-rawat-ketel", "Perawatan ketel pabrik minuman", "Boiler maintenance, brewery", "boiler dan uap", 4, 4, 54, "Maintenance <1"),
    ("bir-kendali-ketel", "Kendali proses ketel pabrik minuman", "Boiler process control, brewery", "boiler dan uap", 3, 3, 54, "Improved process control"),
    ("bir-gas-buang", "Pemanfaatan panas gas buang ketel", "Flue gas heat recovery, brewery boiler", "boiler dan uap", 2, 2, 54, "Flue gas heat recovery"),
    ("bir-blowdown", "Pemanfaatan uap blowdown ketel", "Blowdown steam recovery, brewery", "boiler dan uap", 2, 3, 54, "Blowdown steam recovery"),
    ("bir-steam-trap", "Perawatan steam trap pabrik minuman", "Steam trap maintenance, brewery", "boiler dan uap", 3.4, 3.4, 54, "Steam trap maintenance"),
    ("bir-kebocoran", "Perbaikan kebocoran uap", "Steam leak repair, brewery", "boiler dan uap", 6, 6, 54, "Leak repair"),
    ("bir-kondensat", "Pengembalian kondensat pabrik minuman", "Condensate return, brewery", "boiler dan uap", 19, 21, 54, "Condensate return"),
    ("bir-isolasi-pipa", "Isolasi pipa uap pabrik minuman", "Steam pipe insulation, brewery", "boiler dan uap", 6, 28, 54, "Insulation of steam pipes"),
]
BIR_CATATAN = "Angkanya dari pabrik bir: hemat energi primer tindakan panas per volume produk. Sumbernya hanya memberi lama balik modal, jadi harganya Anda isi sendiri."

# Kategori selain efisiensi energi
PANAS = {"kertas-panas-tmp", "kertas-panas-buang", "amonia-panas-reformer", "amonia-panas-gas-reformer", "tekstil-panas-cuci", "tekstil-air-pendingin",
         "tekstil-air-bilas", "tekstil-penukar-limbah", "tekstil-ekonomiser", "bir-panas-pasteurisasi", "bir-panas-cuci", "bir-gas-buang", "bir-blowdown"}
RENDAH = {"kertas-anaerobik", "kertas-lumpur", "amonia-tungku-limbah"}
