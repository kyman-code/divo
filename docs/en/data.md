# Data, units, and fuels

## Ways to fill in values over the years

| Way | Meaning |
|---|---|
| Constant | One number for all years |
| Interpolation | Fill in some years. Straight lines in between; the value stays flat after the last year |
| Growth | A percentage per year from the last known point |
| By year | Only the years filled in apply, all others are zero. For construction plans |
| Formula | An expression, such as `Growth(3%)` or `[Carbon price] * 0.5` |
| Remainder | For shares: fills what is missing up to 100% |

Interpolation between two points:

$$y(t) = y_1 + (y_2 - y_1) \, \frac{t - t_1}{t_2 - t_1}$$

*Linear interpolation. Code: `model.at`, `series.expand`*

Growth:

$$y(t) = y_0 (1 + g)^{t - t_0}$$

*Compound growth. Code: `series.expand`, `expression._growth`*

## Formulas behind the projection functions

| Function | Calculation |
|---|---|
| `GrowthAs` | $y(t) = y_0 \left( z(t) / z_0 \right)^{\epsilon}$, with $z$ the reference data and $\epsilon$ the elasticity |
| `Smooth` | A polynomial of degree number of points minus one, at most 4 |
| `LinForecast` | A straight line from least-squares regression |
| `ExpForecast` | $y = e^{a + bt}$, least-squares regression on the logarithm of the values |
| `LogisticForecast` | An S-curve between the first and the last value |

*Common projection formulas. Code: `expression.py`*

All functions are explained with examples in [Expression](expression.md).

## Units

You may enter each number in the unit used by its source. Divo converts it to the unit of the model with exact conversion fractions:

| Unit | Value |
|---|---|
| 1 calorie | 4.1868 J |
| 1 toe | 41.868 GJ |
| 1 BTU | 1,055.05585262 J |
| 1 kWh | 3.6 MJ |

Mass or volume of fuel is converted to energy through its calorific value. Doubtful units, such as "mt", are rejected and Divo asks for clarification. Exchange rates are constant for all years.

## Doubtful numbers are rejected

`1.250` can mean one thousand two hundred and fifty or one point two five. Divo does not guess: such numbers are rejected and you are asked to write them without a thousands separator. Numbers above $10^{15}$ are rejected as well.

## Fuels

New projects use the **Indonesia set (ESDM)**: national factors for oil fuels, gas, and coal, plus the other fuels from IPCC 2006. The bundled examples and existing projects keep the **IPCC 2006** set. All figures can be changed, and the Source column says where each one comes from.

On the **Reference fuel** screen, the **Use the set** buttons move a project to the other set. Same-named fuels take the figures of that set, so results can change. Figures you changed or created yourself are kept, and the action can be undone.

### Biodiesel blends

The **Biodiesel blend** button calculates B35, B40, or any other percentage from a diesel in the list. The percentage is by volume. Fossil and biogenic CO2 are split by **energy share**, where $v$ is the volume share and $r = 119\,550 / 128\,488$ is the energy per litre of biodiesel relative to diesel:

$$s = \frac{v\,r}{v\,r + (1 - v)}$$

Fossil CO2 of the blend = $(1 - s)$ x the diesel factor, and biogenic CO2 = $s$ x 70.8 kg/GJ. The calorific value uses a density of 837.5 kg/m3 for diesel and 870 kg/m3 for biodiesel (middle of the SNI range). Example, B40 from Gas oil CN 48: 41.42 GJ/t, 45.23 fossil and 27.10 biogenic kg/GJ.

### Alternative fuels

Palm kernel shell, rice husk, and sawdust carry generic IPCC values. Replace them with your laboratory results. **RDF, waste tyres, and sludge are left empty on purpose**, because their fossil share and calorific value vary widely and there is no official source yet. While they are empty, Divo warns that their emissions are counted as zero.

Grid emission factors by interconnection system are not bundled yet. Enter them on the electricity supplier.

<!-- tabel:bahan-bakar -->

### Indonesia set (ESDM), version 1.0.0 (2026-12-28)

| Fuel | Net calorific value (GJ/t) | Fossil CO2 (kg/GJ) | Biogenic CO2 (kg/GJ) |
|---|---|---|---|
| Gasoline RON 98 | 44.62 | 68.91 | – |
| Gasoline RON 92 | 44.61 | 69.04 | – |
| Gasoline RON 90 | 44.61 | 69.29 | – |
| Gasoline RON 88 | 44.61 | 69.67 | – |
| Aviation turbine fuel | 43.81 | 72.36 | – |
| Kerosene | 43.75 | 72.43 | – |
| Gas oil CN 53 | 43.55 | 72.85 | – |
| Gas oil CN 51 | 43.43 | 72.93 | – |
| Gas oil CN 48 | 43.27 | 73.28 | – |
| Industrial diesel oil | 42.63 | 74.52 | – |
| Fuel oil | 40.79 | 77.9 | – |
| LPG | 46.12 | 65.41 | – |
| Liquefied gas for vehicles | 46.29 | 64.89 | – |
| Natural gas | 45.22 | 57.64 | – |
| Liquefied natural gas | 47.12 | 57.27 | – |
| Indonesian coal, low rank | 14.8 | 106.476 | – |
| Indonesian coal, medium rank | 18.7 | 100.575 | – |
| Indonesian coal, high rank | 24.1 | 94.715 | – |
| Indonesian coal, very high rank | 28.5 | 95.062 | – |
| Indonesian coal, national average | 19.8 | 99.718 | – |
| Anthracite | 26.7 | 98.3 | – |
| Coking coal | 28.2 | 94.6 | – |
| Bituminous coal | 25.8 | 94.6 | – |
| Sub-bituminous coal | 18.9 | 96.1 | – |
| Lignite | 11.9 | 101 | – |
| Coal briquettes | 20.7 | 97.5 | – |
| Coke | 28.2 | 107 | – |
| Coal tar | 28 | 80.7 | – |
| Peat | 9.76 | 106 | – |
| Coke oven gas | 38.7 | 44.4 | – |
| Blast furnace gas | 2.47 | 260 | – |
| Oxygen furnace gas | 7.06 | 182 | – |
| Crude oil | 42.3 | 73.3 | – |
| Ethane | 46.4 | 61.6 | – |
| Naphtha | 44.5 | 73.3 | – |
| Petroleum coke | 32.5 | 97.5 | – |
| Refinery gas | 49.5 | 57.6 | – |
| Waste oil | 40.2 | 73.3 | – |
| Industrial waste | – | 143 | – |
| Wood and wood waste | 15.6 | 0 | 112 |
| Other solid biomass | 11.6 | 0 | 100 |
| Charcoal | 29.5 | 0 | – |
| Biodiesel | 27 | 0 | 70.8 |
| Bioethanol | 27 | 0 | – |
| Biogas | 50.4 | 0 | 54.6 |
| Palm kernel shell | 11.6 | 0 | 100 |
| Rice husk | 11.6 | 0 | 100 |
| Sawdust | 15.6 | 0 | 112 |
| RDF | – | – | – |
| Waste tyres | – | – | – |
| Sludge | – | – | – |

### What differs in the IPCC 2006 set

These six replace the graded fuels above. All other fuels are the same, but biogenic CO2 is filled in for wood only.

| Fuel | Net calorific value (GJ/t) | Fossil CO2 (kg/GJ) | Biogenic CO2 (kg/GJ) |
|---|---|---|---|
| Gasoline | 44.3 | 69.3 | – |
| Diesel | 43 | 74.1 | – |

*Sources: ESDM and Regulation (EU) 2018/2066, Annex VI Table 1. See [Sources](sources.md#standards-and-emission-factors).*

<!-- akhir -->

## Built-in examples

| Example | Contents |
|---|---|
| Small cement plant | Three kilns, two grinding options, a waste-heat generator, six scenarios |
| Small steel plant | Blast furnace, direct reduction, electric arc furnace, five scenarios |
| Supply and demand | A food plant with grid power, rooftop solar, a PPA, RECs, and cogeneration, five scenarios |

**The numbers in all the examples are illustrative.** They were chosen to show every feature at work, not to describe a particular plant or policy. Do not cite them.
