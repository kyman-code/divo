<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="src/divo/app/web/logo-terang.svg">
    <img src="src/divo/app/web/logo.svg" alt="Divo" width="220">
  </picture>
</p>
<p align="center"><b>Industrial Decarbonization Modeling Platform</b></p>
<p align="center">
  <a href="https://kyman-code.github.io/divo/en/">Website</a> ·
  <a href="https://github.com/kyman-code/divo/releases/latest">Download for Windows</a> ·
  <a href="https://kyman-code.github.io/divo/demo/?bahasa=en">Try it in your browser</a> ·
  <a href="docs/en/intro.md">Documentation</a> ·
  <a href="README.id.md">Bahasa Indonesia</a>
</p>

Divo is a free desktop application that calculates how an industry can cut its greenhouse gas emissions, and what that costs. It finds the cheapest technology pathway, year by year or over the whole period, or shows the outcome of a plan you set yourself.

![The Divo start page: a small cement plant and its emission pathway to 2050](situs/gambar/awal-en.webp)

## What you can do with it

- **Model a plant or a sector**: products, equipment, energy, materials, and the age of every asset.
- **Optimize or account**: let the solver find the least-cost mix, or enter the shares yourself. Both use the same formulas.
- **Keep several factories in one project**: results per factory and in total, and emission limits per factory or combined.
- **Plan year by year or over the whole period**: chosen per scenario, with an optional carbon budget over several years.
- **See why emissions fall**: the difference between two scenarios or two years split into six causes (LMDI, no residual), and a wedge chart by process.
- **Stress the result**: sequential abatement curve, sliders that recompute, and Monte Carlo with P10, P50, and P90.
- **Present it**: PDF, Word, and PowerPoint with editable charts, with your notes on key years.
- **Plan supply and demand together**: grid power, rooftop solar, PPAs, RECs, and cogeneration next to plant technologies, with location-based and market-based Scope 2.
- **Apply low-carbon technologies** from a built-in list of 186 entries for cement, steel, pulp and paper, ammonia and fertilizer, textiles, food and beverages, and general utilities. Every number names its source and page.
- **Count more than CO2**: CH4, N2O, HFC, PFC, and SF6 in CO2e, with Indonesian fuel factors (ESDM) and biodiesel blends.
- **Test what matters**: tornado and two-way sensitivity on prices, investment, energy use, production, carbon price, exchange rate, and discount rate.
- **Work out the financing**: loans, leasing, ESCO, PPAs, and grants; cash flow, NPV, IRR, and debt cover for each party, the risks and who bears them, and an Excel export with live formulas.
- **Draw the plant**: process flow diagrams with 61 equipment items and an automatic mass and energy balance.
- **Explain the result**: charts, balances, Sankey, abatement curves, cost-benefit, and the reason each technology was chosen.
- **Work in English or Indonesian**, switching at any time.

## Get started

| Option | What you need |
|---|---|
| [Installer](https://github.com/kyman-code/divo/releases/download/v2.0.0/Divo-2.0.0-pasang.exe) | Windows 10 or 11, 64-bit. No Python, administrator rights, or internet |
| [Portable zip](https://github.com/kyman-code/divo/releases/download/v2.0.0/Divo-2.0.0-tanpa-pasang.zip) | The same, for computers where programs cannot be installed |
| [Browser demo](https://kyman-code.github.io/divo/demo/?bahasa=en) | A browser. It runs on your own computer; nothing you type is sent anywhere |
| From source | Python 3.11 or later: `python -m pip install -e ".[test,excel]"`, then `divo` |

The installer is not digitally signed yet, so Windows shows an "unknown publisher" warning. [How to check the file first](docs/en/install.md#the-unknown-publisher-warning).

New here? The [tutorial](docs/en/tutorial.md) takes about an hour and a half, from opening an example to building your own model.

## Where the formulas come from

The core formulas follow a published modeling manual, and every formula names the equation it comes from. Divo's own formulas are marked. The problem is solved with [HiGHS](https://highs.dev). All of Divo's code was written independently; the bibliography is in [Sources](docs/en/sources.md).

The interface is inspired by LEAP. Divo is an independent project and is not affiliated with its makers.

| Read | About |
|---|---|
| [Core formulas](docs/en/model.md) | Energy, emissions, capacity, stock, cost, and the objective, with equation numbers |
| [Asset life and costs](docs/en/assets.md), [Energy supply](docs/en/supply.md) | What Divo adds to the manual |
| [Solving](docs/en/solver.md) | Scaling, ties, and what happens when a target is impossible |
| [Testing](docs/en/testing.md) | How the results are checked against separately written programs |
| [Sources](docs/en/sources.md) | Full bibliography, and how to cite Divo |

## Use it from Python

```python
import divo

project = divo.cement_book()                       # or divo.open_project("plant.divo")
result = project.run("Harga karbon")               # the "Carbon price" scenario
print(result.series("emisi_total", "scope1"))      # net Scope 1 CO2 per year
```

More in [Python and terminal commands](docs/en/python.md).

## Known limits of v2.0

- Factories have one common list of scenarios, and there are no material flows between them.
- Year-by-year optimization does not look ahead; the whole-period option assumes all future prices and limits are certain.
- Energy is calculated per year: no hourly electricity, no batteries.
- One region. Whole-number decisions are used only for construction rate limits with a rate base in whole-period runs.
- No market interest rates or tariffs are bundled, and the finance figures are not investment advice.
- Technology prices come from the United States and Europe, some from 2008 and 2009. Enter a location factor before using them for decisions.
- Numbers in the built-in examples are illustrative.
- Tested on Windows only.

## Project layout

| Folder | Contents |
|---|---|
| `src/divo` | Calculation engine: `model.py`, `physics.py`, `yearly.py`, `run.py`; data and scenarios: `book.py`, `schema.py`, `expression.py`; analysis: `analysis.py` |
| `src/divo/app` | Local server and screens, in plain HTML, CSS, and JavaScript |
| `src/divo/data` | Low-carbon technology and equipment packages with their sources |
| `tests` | Automatic tests, including the separate comparison programs |
| `docs` | Documentation in [English](docs/en/intro.md) and [Indonesian](docs/id/intro.md) |
| `situs` | The website |
| `tools` | Builders for the website, the demo, and the Windows release |

Comments and names in the code are in Indonesian. Questions, bug reports, and contributions are welcome in either language; see [CONTRIBUTING.md](CONTRIBUTING.md).

## Author

Vicky Firmansyah ([@kyman-code](https://github.com/kyman-code)). AI-assisted with Claude Code.

## Licence

[Apache 2.0](LICENSE). Terms for third-party data and software are in [NOTICE](NOTICE).
