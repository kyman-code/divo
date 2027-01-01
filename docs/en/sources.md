# Sources

This list contains every reference behind the formulas, data, and software used by Divo.

## Reference models

### Core formulas

Divo's core formulas follow this manual. Equation numbers throughout the documentation refer to section I.2.1, pages 36–50.

> Hanaoka, T. (ed.), Masui, T., Matsuoka, Y., Hibino, G., Fujiwara, K., Motoki, Y., Oshiro, K. (2015). *AIM Enduse Model Manual*. AIM Interim Report 2015. National Institute for Environmental Studies, Japan.

Background on that model:

> Kainuma, M., Matsuoka, Y., Morita, T. (eds.) (2003). *Climate Policy Assessment: Asia-Pacific Integrated Modeling*. Springer. [doi:10.1007/978-4-431-53985-8](https://doi.org/10.1007/978-4-431-53985-8)

Further reading; no code was copied from it:

- [AIM/Technology core](https://github.com/KUAtmos/AIMTechnology_core), Kyoto University, Apache 2.0 licence.
- Oshiro, K., Fujimori, S. (2022). *Applied Energy* 313, 118803. [doi:10.1016/j.apenergy.2022.118803](https://doi.org/10.1016/j.apenergy.2022.118803)
- Oshiro, K. et al. (2021). *Energy* 227, 120464. [doi:10.1016/j.energy.2021.120464](https://doi.org/10.1016/j.energy.2021.120464)

### Interface

Divo's interface is inspired by LEAP (Stockholm Environment Institute). Divo is an independent project, is not affiliated with its makers, and contains none of its code, text, or icons.

### Which equations are used

| Equation in the manual | Contents | Page |
|---|---|---|
| 1, 2 | Emissions of each technology | [CO2 emissions](model.md#co2-emissions) |
| 3 | Energy use | [Energy use](model.md#energy-use) |
| 4 | Emission limit | [Emission limit](model.md#emission-limit) |
| 5, 6 | Energy supply limits | [Shares, stock, and supply](model.md#shares-stock-and-supply) |
| 7 | Capacity and operating rate | [Capacity](model.md#capacity) |
| 8, 9 | Demand and internal balance | [Balance and demand](model.md#balance-and-demand) |
| 10–13 | Share limits | [Shares, stock, and supply](model.md#shares-stock-and-supply) |
| 14, 15 | Shares between regions | Not used |
| 16–19 | Construction and its growth rate | [Construction](model.md#construction) |
| 20, 21 | Stock limits | [Shares, stock, and supply](model.md#shares-stock-and-supply) |
| 22, 23, 26–28 | Stock balance, retirement, retrofit | [Stock and retirement](model.md#stock-and-retirement) |
| 29–31 | Average performance of the stock | Replaced by calculation per vintage |
| 32–34 | Annualized investment | [Annualized investment](model.md#annualized-investment) |
| 35, 36, 38 | Removal equipment | Entered as technology data |
| 37, 39 | Operating cost and objective | [Objective function](model.md#objective-function) |
| 40, 41 | Calibration | [Calibration](analysis.md#calibration) |

### Decomposing emissions

- Ang, B. W. (2005). The LMDI approach to decomposition analysis: a practical guide. *Energy Policy*, 33(7), 867–871.
- Ang, B. W., & Liu, N. (2007). Handling zero values in the logarithmic mean Divisia index decomposition approach. *Energy Policy*, 35(1), 238–246.

Used for the [causes of emission changes](analysis.md#causes-of-emission-changes).

## Solver

> Huangfu, Q., Hall, J.A.J. (2018). Parallelizing the dual revised simplex method. *Mathematical Programming Computation* 10(1), 119–142. [doi:10.1007/s12532-017-0130-5](https://doi.org/10.1007/s12532-017-0130-5)

The software: [HiGHS](https://highs.dev), MIT licence.

## Standards and emission factors

| What was taken | Source |
|---|---|
| Calorific values and fossil emission factors of the IPCC 2006 set, and of the other fuels in the Indonesia set | [Regulation (EU) 2018/2066](https://eur-lex.europa.eu/eli/reg_impl/2018/2066/2024-07-01/eng/pdf), Annex VI Table 1, which cites the IPCC 2006 Guidelines |
| National CO2 emission factors and calorific values of oil fuels, gas, and coal | [ESDM, emission factors of oil fuels and coal](https://www.esdm.go.id/assets/media/content/content-faktor-emisi-bahan-bakar-minyak-bbm-dan-batubara.pdf) |
| Biogenic CO2 and calorific values of biomass, biodiesel, and biogas in the Indonesia set; diesel density 837.5 kg/m3 | [ESDM, GHG inventory guideline for the electricity sub-sector (2019 revision)](https://apple-gatrik.esdm.go.id/public/pdf/Pedoman_Penghitungan_dan_Inventarisasi_GRK_Sub_Bidang_Ketenagalistrikan%20_Revisi_Jan_2019.pdf), appendices 3 and 5 |
| Biodiesel density, range of SNI 04-7182-2006 | [Lemigas journal](https://journal.lemigas.esdm.go.id/index.php/LPMGB/article/view/148/136) |
| Energy per litre of biodiesel relative to diesel | [US DOE AFDC, Fuel Properties Comparison](https://afdc.energy.gov/fuels/properties) |
| Biogenic CO2 of wood in the IPCC set, 112 t CO2/TJ | [Brack, D. (2017), *Woody Biomass for Power and Heat*](https://www.chathamhouse.org/2017/02/woody-biomass-power-and-heat), Chatham House |
| Combustion CH4 and N2O factors of fuels, manufacturing industries and construction | IPCC (2006), *Guidelines for National Greenhouse Gas Inventories*, Vol. 2, Ch. 2, Table 2.3 |
| 100-year global warming potentials (GWP) of AR4, AR5, and AR6 | [GHG Protocol, IPCC Global Warming Potential Values](https://ghgprotocol.org/sites/default/files/2024-08/Global-Warming-Potential-Values%20%28August%202024%29.pdf), version 2.0 (August 2024) |
| Location-based and market-based Scope 2 | [GHG Protocol Scope 2 Guidance](https://ghgprotocol.org/sites/default/files/2023-03/Scope%202%20Guidance.pdf), WRI and WBCSD |

In the IPCC 2006 set, biogenic factors other than wood are left empty because its source does not contain them.

## Technology and equipment data

The source of every number in the low-carbon technology list and the equipment list is given in [Low-carbon technologies](technologies.md#data-sources), with links, regions, and terms of use.

## Divo's own formulas

These formulas are not in that manual. Some are common engineering economics, some are Divo design choices.

| Formula | Page |
|---|---|
| Ageing, availability factor, minimum load | [Core formulas](model.md) |
| Captured biogenic CO2 | [CO2 emissions](model.md#co2-emissions) |
| Interest during construction, fixed cost, dismantling, salvage | [Asset life and costs](assets.md) |
| Early retirement and life extension | [Asset life and costs](assets.md#three-ways-to-replace) |
| Contracts, connected power, RECs, two Scope 2 bases | [Energy supply](supply.md) |
| The share chain in accounting mode | [Accounting mode](accounting.md) |
| Whole period, carbon budget, several factories | [Core formulas](model.md#whole-period) |
| Sequential abatement curve | [Analysis](analysis.md#sequential-abatement-curve) |
| Relaxation order and the search for conflicting limits | [Solving](solver.md#when-a-target-is-impossible) |
| Adjustment of technology prices | [Low-carbon technologies](technologies.md#how-prices-are-adjusted) |

## Other software

| Package | Purpose | Licence |
|---|---|---|
| [NumPy](https://numpy.org) | Matrix calculation | BSD-3-Clause |
| [openpyxl](https://openpyxl.readthedocs.io) | Reading and writing Excel | MIT |
| [Pyodide](https://pyodide.org) | Python in the browser, for the demo only | MPL-2.0 |

## How to cite Divo

If you use Divo for a report or paper, state the version, and also cite Hanaoka et al. (2015) as the origin of its formulas:

> Firmansyah, V. (2027). *Divo: Industrial Decarbonization Modeling Platform*, version 2.0.0. https://github.com/kyman-code/divo

```bibtex
@software{divo2026,
  title   = {Divo: Industrial Decarbonization Modeling Platform},
  author  = {Firmansyah, Vicky},
  year    = {2027},
  version = {2.0.0},
  license = {Apache-2.0},
  url     = {https://github.com/kyman-code/divo}
}
```

Also name the sources of the data you entered yourself. Numbers in the built-in examples are illustrative and not meant to be cited.
