# Python and terminal commands

Everything the screens do can be run without them.

## Commands

In the folder where Divo is installed, replace `divo` with `.\divo-cli.cmd`. Command names are Indonesian; for English messages, write `--bahasa en` before the command name: `divo --bahasa en hitung data.xlsx`.

| Command | Purpose |
|---|---|
| `divo` | Opens the application; `divo buka project.divo` opens a project directly |
| `divo baru data.xlsx` | Empty template; `--contoh`, `--contoh-baja`, or `--contoh-pasokan` for the cement, steel, or supply example |
| `divo hitung data.xlsx` | Checks and calculates all scenarios; `--buka` opens the result |
| `divo impor data.csv project.divo` | Shows old and new values; `--terapkan` writes them |
| `divo ekspor project.divo data.xlsx` | Writes the project to Excel or CSV; `--titik-koma` for semicolon CSV, `--timpa` to replace an existing file |
| `divo salin project.divo "Scenario" "New name"` | Copies an optimization result into an accounting plan |
| `divo laporan project.divo` | PDF and Word report from stored results |
| `divo ulang project.divo` | Recalculates all results and compares them |
| `divo gandakan a.divo b.divo` | Duplicates a project |

## Working with projects

Object and variable names inside a project address are Indonesian, whatever the language on screen.

```python
import divo

project = divo.cement_book()          # or divo.open_project("plant.divo")
project.add_scenario("Expensive coal", "Acuan")
project.set(("Aliran", "Batu bara", "harga"), {2030: 6, 2050: 9}, "USD/GJ",
            scenario="Expensive coal")

result = project.run("Expensive coal")
print(result.series("emisi_total", "scope1"))
print(project.diff("Acuan", "Expensive coal"))

divo.save_project(project, "plant.divo")
```

The address of every number is (kind, name, variable, detail): `Aliran` is a flow, `Teknologi` a technology, `Batas` a limit, `Pemasok` a supplier. The variables are listed in [Variables](variables.md).

## Result tables

`result.tables` holds a list of rows for every table, and `result.series(table, column, **filters)` adds up one column per year.

| Table | Contents |
|---|---|
| `aktivitas` | Capacity and production of every vintage |
| `aliran_teknologi` | Inputs and outputs of every technology |
| `emisi` | Process, combustion, biogenic, captured, and net CO2 |
| `emisi_total` | Scope 1, location-based and market-based Scope 2 |
| `neraca` | Production, purchases, use, and demand of every flow |
| `pembelian` | Amount, spending, power, and emissions of every supplier |
| `pembangunan`, `pensiun`, `perpanjangan` | Construction, retirement, life extension |
| `biaya` | Every cost term |

`result.violations` lists violated limits, and `result.conflicts` the sets of limits that conflict.

## Using the engine directly

For a small experiment, a model can be built without a project file:

```python
from divo import Flow, Project, Technology, optimize

p = Project("Trial", 2025, 2030,
    flows=[Flow("Steam", "GJ", "produk", demand=1000.0),
           Flow("Gas", "GJ", "energi", price=8.0, ef_fossil=0.0561),
           Flow("Electricity", "GJ", "energi", price=20.0)],
    techs=[Technology("Gas boiler", "Steam", "Steam", {"Steam": 1.0}, {"Gas": 1 / 0.9}, existing={2010: 1000.0}, life=30),
           Technology("Electric boiler", "Steam", "Steam", {"Steam": 1.0}, {"Electricity": 1 / 0.99}, invest=10.0, life=20)],
    carbon_price={2025: 0.0, 2030: 300.0})

r = optimize(p)
print(r.series("emisi_total", "scope1"))
```

## NumPy

If `divo` is imported before NumPy, NumPy uses one thread in that process to save memory. To change this, set `OPENBLAS_NUM_THREADS` before importing.
