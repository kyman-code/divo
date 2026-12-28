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
