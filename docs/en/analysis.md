# Result analysis

Every analysis reads the stored result together with its copy of the data. None of them changes the result. Unless stated otherwise, the methods on this page are **Divo formulas** or common engineering economics.

## Balance

For every flow and year:

$$\text{production} + \text{purchases} + \text{shortage} = \text{use} + \text{demand} + \text{losses} + \text{surplus}$$

*Code: `analysis.balance`*

Energy is written in TJ through its calorific value, so fuels in different units can be added up.

## Sankey

Line widths come from the balance. If more energy enters a process than leaves it, the difference is drawn as "used and lost in the process". Code: `analysis.sankey`.

## Cost per unit of product

$$c_l = c^{\text{operate}} + \sum_k e_{l,k} \, \pi_k + \tau \, q_l + c^{\text{inv}} - \sum_k b_{l,k} \, \pi_k$$

*Divo formula. Code: `analysis.Costs`*

$\pi_k$ is the value of flow $k$, $q_l$ the emissions per unit of product, and $b_{l,k}$ the by-products.

- In **optimization**, $\pi_k$ is the **shadow price** from the solver: the cost of supplying one more unit.
- In **accounting**, $\pi_k$ is the average cost of supply, without crediting by-products.
- Standing plants carry no annuity, because it must be paid whatever is chosen.
- A binding emission limit is counted as an extra carbon price equal to its shadow price.

The **Technology choice** tab uses these numbers to explain why a technology was chosen or not.

## Abatement cost curve

$$\text{abatement cost} = \frac{c_{\text{step}} - c_{\text{reference}}}{q_{\text{reference}} - q_{\text{step}}}$$

*Common definition of a marginal abatement cost curve (MACC). The choice of cost and reference is a Divo formula. Code: `analysis.macc`*

- Costs use the social discount rate, without taxes and subsidies. The rate can be changed on screen.
- CO2 covers Scope 1, electricity, and the intermediate products used.
- The reference is the technology producing the most in that year, and it can be changed.
- The width of a bar is the potential, limited by share and capacity limits.

Each step is compared one by one with its reference. **The potentials of two steps that replace the same reference must not be added up.**

## Sequential abatement curve

The steps are the same as in the curve above, but they are applied one by one. Starting from the calculated state, Divo tries every remaining step, applies the one with the lowest cost per tonne as far as it can go, and then recalculates the remaining steps from the new state.

$$\text{cost}_i = \frac{H_i - H_{i-1}}{E_{i-1} - E_i}$$

*Divo formula. Code: `analysis.sequential`*

$H_i$ is the system cost of the whole plant after $i$ steps, and $E_i$ its emissions. Both follow the supply chain: a change in one process also changes the need, cost, and emissions of the intermediate products it uses. The potentials can therefore be added up, and their sum equals the starting emissions less the final emissions. The order is the order of application, so a step can cost less than the one before it.

## Causes of emission changes

The difference in emissions between two states, which are two scenarios in one year or two years, is split into six causes: production volume, energy use per product, fuel switching, electricity factor, process emissions, and CO2 capture. The emissions are net Scope 1 plus Scope 2 on the basis of the project. For process $p$ and fuel or electricity $j$, the emissions are written as a product:

$$v_{pj} = D \cdot \frac{E_p}{D} \cdot \frac{q_{pj}}{E_p} \cdot f_j$$

*The choice of factors is a Divo formula. Code: `decomposition.breakdown`*

$D$ is the production volume, $E_p$ the energy of process $p$, $q_{pj}$ the use of $j$ in that process, and $f_j$ its emission factor. The effect of factor $k$ on the difference is:

$$\Delta V_k = \sum_{p,j} \frac{v^{1}_{pj} - v^{0}_{pj}}{\ln v^{1}_{pj} - \ln v^{0}_{pj}} \ln \frac{x^{1}_{k,pj}}{x^{0}_{k,pj}}$$

*Origin: additive LMDI, Ang (2005); zero values handled after Ang and Liu (2007). Code: `decomposition.compare`*

$x_{k,pj}$ is factor $k$, and the superscripts 0 and 1 mark the first and the second state. The effects add up exactly to the difference in emissions, with no residual. Process emissions and captured CO2 are each split into production and amount per product. A material that cannot be converted to energy units has no share term. The references are in [Sources](sources.md).

## Monte Carlo simulation

The uncertain figures you choose, from the same list as the sensitivity test, are changed at once. Each run draws one value for each figure, independently: uniform between the lower bound $a$ and the upper bound $b$, or triangular when a most likely value is given. For a random number $u$ between 0 and 1:

$$x = a + u \, (b - a)$$

*Common statistical formula. The triangular form uses the inverse of its distribution. Code: `montecarlo.quantile`*

P10, P50, and P90 are percentiles of all successful runs. Links between figures, such as gas and coal prices, are not modeled. The same seed gives the same results. The default is 500 runs, with at most 10,000.

## Cost-benefit

Differences from the reference scenario are discounted to the base year:

$$\text{NPV} = - \sum_{t} \frac{C_t - C^{\text{ref}}_t}{(1 + r)^{t - t_0}}$$

*Common present-value formula. Code: `analysis.cost_benefit`*

$$\text{cost per tonne} = \frac{\sum_t (C_t - C^{\text{ref}}_t) / (1+r)^{t-t_0}}{\sum_t (Q^{\text{ref}}_t - Q_t)}$$

*Emissions are not discounted. Code: `analysis.cost_benefit`*

- Investment is counted as annuities within the simulation years. Assets living beyond the end year therefore do not carry their full cost.
- Taxes and subsidies only move money around, so they are shown separately.
- Health or climate benefits are not calculated.

## Calibration

The base-year result is compared with statistics. The suggested factor for each kind of energy:

$$k^{\text{new}} = k \cdot \frac{E^{\text{stat}} - E^{\text{model}} + E^{\text{process}}}{E^{\text{process}}}$$

*Origin: Hanaoka et al. (2015), equations 40 and 41, adapted for energy produced on site. Code: `analysis.calibration`*

If the energy is fully purchased and used only by processes, the formula becomes statistics divided by the model result. Energy use in every process is multiplied by this factor, for all years. Emission statistics are only compared, not turned into a factor.

## Equipment balance in plant drawings

For every item of equipment in a process flow diagram (PFD), for mass and for energy:

$$\Delta = m_{\text{in}} (1 - w) - m_{\text{out}} \qquad \Delta_{\%} = \frac{100 \, \Delta}{\max(m_{\text{in}}, m_{\text{out}})}$$

*Divo formula, from the conservation of mass and energy. Code: `pfd.neraca`*

$w$ is the normal loss. An item is flagged when the percentage exceeds the tolerance of its sheet, 2% by default. A line without a number gives the balance the status "missing data", not zero. No PFD number is ever sent to the solver.

## Your own variables

You can write indicators based on results, such as emissions per tonne of cement. They are calculated from each year's results and never enter the calculation.

## Sensitivity

Each tested number is changed in a copy of the project and the scenario is calculated again in full; there is no linear approximation. In an optimization scenario the technology choice may change; in accounting the plan stays. What can be tested and how to read it are in the [Screen guide](guide.md#sensitivity).

## Finance

Finance mode takes the difference between two calculated scenarios and shares it among the parties according to the financing scheme. The technical results do not change.

Savings in year $t$, in money of the year:

$$H_t = \left( C^{\text{ref}}_t - C^{\text{scen}}_t \right) (1 + \pi)^{t - t_0}$$

Level installment after the grace period:

$$A = \frac{P \, r}{1 - (1 + r)^{-n}}$$

Indicators for each party and debt service cover:

$$\text{NPV} = \sum_t \frac{F_t}{(1 + d)^{t - t_0}} \qquad \text{DSCR}_t = \frac{S_t}{B_t}$$

*General finance formulas, not from the reference manual. Code: `finance.evaluate`, `finance.npv`*

| Symbol | Meaning |
|---|---|
| $C$ | cost of energy, materials, carbon price, energy tax, operation, and dismantling |
| $\pi$ | inflation |
| $P$, $r$, $n$ | loan principal, interest rate, and tenor less the grace period |
| $F_t$, $d$ | a party's cash flow and its required return |
| $S_t$, $B_t$ | the package's savings and its debt service in that year |

The rules of each scheme, the nine risks, and the Excel export are in the [Screen guide](guide.md#finance). The figures are not investment advice.
