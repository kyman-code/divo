# Asset life and costs

The reference manual uses one investment figure and one way to retire. Real plants are more complicated: there are installation costs, interest during construction, dismantling, and the option to extend the life of equipment. All formulas on this page are **Divo formulas** unless stated otherwise. If the inputs are left empty, the problem being solved is exactly the same as with the core formulas.

Symbols: $t$ the year being calculated, $v$ the installation year, $t_0$ the base year, $r$ the discount rate, $n$ the life.

## Investment breakdown

$$I(v) = \left( I^{\text{equip}} + I^{\text{install}} + I^{\text{infra}} \right) (1 - \ell)^{v - t_0}$$

*Divo formula. Code: `physics.build_cost`*

$\ell$ is the yearly price decline, for example 2% for a technology that is getting cheaper.

## Construction time

Construction money is assumed to be spent evenly over $m$ years, on average in the middle of each year. The interest adds to the annuity:

$$B(r, m) = \frac{1}{m} \sum_{i=0}^{m-1} (1+r)^{i + 0.5}$$

*Divo formula. Code: `physics.building`*

The yearly annuity becomes $I(v) \, (1-\sigma) \, \phi(r,n) \, B(r,m)$. The first operating year does not move.

Example: three years of construction at 10% interest give $B = 1.157$, an annuity 15.7% higher.

## Fixed operating cost

$$c^{\text{fix}}_{s,t} = c^{\text{cap}}_{l,t} + q_{l,t} \, I(v)$$

*Divo formula. Code: `physics.fixed_cost`*

This cost is paid for every unit of standing capacity, used or not. $c^{\text{cap}}$ is a cost per unit of capacity and $q$ a percentage of the investment.

## Three ways to replace

You choose one for each technology:

| Method | What happens |
|---|---|
| **Natural** | Stops at the end of its life |
| **May retire early** | The solver may stop it earlier if that saves money |
| **May be extended** | At the end of its life it can be extended once, at a given cost |

### Early retirement

Stopping one unit of capacity early is valued at:

$$c^{D}_{s,t} = r_l \left( K_{l,t} - V_{l,t} \right) - c^{\text{fix}}_{s,t}$$

*Divo formula. Code: `physics.early_cost`*

$K$ is the dismantling cost and $V$ the salvage value. Both will come anyway at the end of the plant's life, so early retirement only brings them forward. What is weighed is therefore one year of interest, minus the fixed cost that no longer has to be paid. Remaining annuities are not weighed because they must still be paid off.

The base-year stock is data, so early retirement is possible only after that year. Early retirement that saves nothing does not happen.

### Life extension

$$c^{E}_{s,t} = I^{E}_{l,t} \, \phi(r_l, n^{E}_l) + c^{\text{fix}}_{s,t}$$

*Divo formula, using the annuity factor of Hanaoka et al. (2015), equation 33. Code: `yearly.build_year`*

$I^E$ is the extension cost and $n^E$ its duration. At most the capacity reaching the end of its life in that year can be extended.

## Retrofit

A retrofit turns a standing plant into another technology, for example by adding CCS to an old kiln. Its cost:

$$c^{M}_{s \to l,t} = I^{M}_{l,t} (1 - \sigma^{M}) \, \phi(r_l, n^{M}) + c^{\text{fix}}_{l,t} - c^{\text{fix}}_{s,t}$$

*Origin: retrofit in Hanaoka et al. (2015), equations 27, 28, and 34. The difference in fixed costs is a Divo formula. Code: `yearly.build_year`*

## System cost and residual value

The **system cost** of a year is annuities + operation + fixed costs + energy and materials + dismantling − salvage value. Dismantling and salvage are booked in full in the retirement year.

The **residual value** of an asset stopped early is a straight line:

$$W_{s,t} = I(v) \cdot \frac{\text{remaining life}}{n}$$

*Divo formula, straight-line depreciation. Code: `physics.evaluate`*

This number is only reported, to show how much value is stranded. The solver does not weigh it.
