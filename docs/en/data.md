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

Starting values in every new project. All of them can be changed.

<!-- tabel:bahan-bakar -->

| Fuel | Net calorific value (GJ/t) | Fossil CO2 (kg/GJ) | Biogenic CO2 (kg/GJ) |
|---|---|---|---|
| Anthracite | 26.7 | 98.3 | – |
| Coking coal | 28.2 | 94.6 | – |
| Other bituminous coal | 25.8 | 94.6 | – |
| Sub-bituminous coal | 18.9 | 96.1 | – |
| Lignite | 11.9 | 101 | – |
| Patent fuel | 20.7 | 97.5 | – |
| Coke oven coke and lignite coke | 28.2 | 107 | – |
| Coal tar | 28 | 80.7 | – |
| Peat | 9.76 | 106 | – |
| Coke oven gas | 38.7 | 44.4 | – |
| Blast furnace gas | 2.47 | 260 | – |
| Oxygen steel furnace gas | 7.06 | 182 | – |
| Natural gas | 48 | 56.1 | – |
| Crude oil | 42.3 | 73.3 | – |
| Motor gasoline | 44.3 | 69.3 | – |
| Kerosene (other than jet kerosene) | 43.8 | 71.9 | – |
| Gas/Diesel oil | 43 | 74.1 | – |
| Residual fuel oil | 40.4 | 77.4 | – |
| Liquefied petroleum gases | 47.3 | 63.1 | – |
| Ethane | 46.4 | 61.6 | – |
| Naphtha | 44.5 | 73.3 | – |
| Petroleum coke | 32.5 | 97.5 | – |
| Refinery gas | 49.5 | 57.6 | – |
| Waste oils | 40.2 | 73.3 | – |
| Industrial wastes | – | 143 | – |
| Wood/wood waste | 15.6 | 0 | 112 |
| Other primary solid biomass | 11.6 | 0 | – |
| Charcoal | 29.5 | 0 | – |
| Biodiesels | 27 | 0 | – |
| Biogasoline | 27 | 0 | – |
| Other biogas | 50.4 | 0 | – |

*Source: Regulation (EU) 2018/2066, Annex VI Table 1; biogenic CO2 of wood from Brack (2017). See [Sources](sources.md#standards-and-emission-factors).*

<!-- akhir -->

## Built-in examples

| Example | Contents |
|---|---|
| Small cement plant | Three kilns, two grinding options, a waste-heat generator, six scenarios |
| Small steel plant | Blast furnace, direct reduction, electric arc furnace, five scenarios |
| Supply and demand | A food plant with grid power, rooftop solar, a PPA, RECs, and cogeneration, five scenarios |

**The numbers in all three examples are illustrative.** They were chosen to show every feature at work, not to describe a particular plant or policy. Do not cite them.
