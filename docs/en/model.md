# Core formulas

This page contains the formulas used for every calculated year. Below each formula you find its origin and its place in the code.

**Origin of the formulas.** Equation numbers refer to Hanaoka et al. (2015), section I.2.1, pages 36–50; see [Sources](sources.md#reference-models). The notation on this page is Divo's own and shorter than the manual's. **Divo formula** means that the formula is not in the manual.

## Symbols

| Symbol | Meaning |
|---|---|
| $t$ | the year being calculated |
| $s$ | one capacity group: technology $l$, build year $b$, performance year $v$ |
| $k$ | a flow: energy, material, or product |
| $X_{s}$ | activity (production) of group $s$ during year $t$ |
| $S_{s}$ | capacity of group $s$ standing in year $t$ |
| $R_{l}$ | new capacity of technology $l$ |
| $M_{s,l}$ | capacity of $s$ retrofitted into technology $l$ |
| $F_{s,k}$ | part of a fuel mix filled by flow $k$ |
| $P_{j}$ | purchase from supplier $j$ |
| $D_{s}$, $E_{s}$ | capacity retired early and capacity whose life is extended |

The performance year $v$ equals the build year, except for capacity that has been retrofitted: there $v$ is the retrofit year. The solver searches for $X$, $R$, $M$, $F$, $P$, $D$, and $E$. None of them may be negative.

## Energy use

$$e_{s,k,t} = e_{l,k}(v) \cdot (1 - \xi_{l,t}) \cdot (1 + a_l)^{t - v}$$

*Origin: Hanaoka et al. (2015), equation 3. The factor $(1+a)^{t-v}$ is a Divo formula. Code: `physics.coef`*

$e_{l,k}(v)$ is the energy use per unit of product for a plant installed in year $v$. $\xi$ is the operational saving, and $a$ the yearly loss of performance through ageing. Material use (not energy) is not multiplied by these two factors.

Example: a kiln uses 3.2 GJ/t, saves 5%, and degrades 0.5% per year. In its tenth year it uses $3.2 \times 0.95 \times 1.005^{10} = 3.195$ GJ/t.

## CO2 emissions

The part of the fuel that is actually burned:

$$g_{s,k,t} = e_{s,k,t} \cdot (1 - U_{l,k})$$

*Origin: Hanaoka et al. (2015), equation 2. Code: `physics.coef`*

$U$ is the part used as feedstock, which does not become CO2.

Net CO2 of one capacity group:

$$Q_{s,t} = (1 - d_l)\left( f^{0}_{l} + \sum_k f_k \, g_{s,k,t} \right) X_{s} - d_l \left( \sum_k h_k \, g_{s,k,t} \right) X_{s}$$

*Origin: first term Hanaoka et al. (2015), equations 1 and 2. The second term (captured biogenic CO2) is a Divo formula. Code: `physics.net_co2`*

| Symbol | Meaning |
|---|---|
| $f^{0}_{l}$ | CO2 from process reactions per unit of product, such as calcination |
| $f_k$ | fossil emission factor of fuel $k$ |
| $h_k$ | biogenic emission factor of fuel $k$ |
| $d_l$ | share of CO2 captured |

Biogenic CO2 is not counted as an emission. When it is captured and stored, it reduces net emissions, so the result can be negative.

## Greenhouse gases other than CO2

Counted only when the project's gas coverage is **CO2e**.

$$E_{s,t} = Q_{s,t} + \sum_g \text{GWP}_g \left( \sum_k \phi_{g,k} \, g_{s,k,t} + \theta_{g,l} \right) X_{s}$$

*Divo formula. 100-year GWP values from the GHG Protocol table (AR4, AR5, or AR6; AR5 by default). Code: `physics.other_gases`*

| Symbol | Meaning |
|---|---|
| $\phi_{g,k}$ | mass of gas $g$ (CH4 or N2O) per unit of fuel $k$ burned; a figure per technology replaces the fuel's figure |
| $\theta_{g,l}$ | mass of process gas $g$ per unit of product |

These gases are not captured, and are counted for biomass too. Emission limits and the carbon price can apply to CO2 only or to CO2e.

## Emission limit

$$\sum_{s} Q_{s,t} + \text{Scope 2}_t \le \hat{Q}_t$$

*Origin: Hanaoka et al. (2015), equation 4. The option to include Scope 2 is a Divo formula. Code: `yearly.build_year`, `EmissionLimit`*

The limit can apply to the whole industry or to selected processes.

## Balance and demand

$$\sum_{s} o_{s,k} \, \eta_{k} \, X_{s} + \sum_{j} P_{j,k} \ge \sum_{s} e_{s,k,t} \, X_{s} + \sum_{s} F_{s,k} + D_{k,t}$$

*Origin: Hanaoka et al. (2015), equations 8 and 9. Code: demand and balance rows in `yearly.build_year`*

For every flow, what is produced and bought must cover what is used and demanded. $o_{s,k}$ is the output per unit of activity, and $\eta_k$ the share that arrives after distribution losses. $D_{k,t}$ is filled only for final products.

## Capacity

$$X_{s} \le S_{s,t} \cdot \Lambda_{l,t} \cdot A_{l,t}$$

*Origin: Hanaoka et al. (2015), equation 7. The availability factor $A$ is a Divo formula. Code: capacity rows in `yearly.build_year`*

$\Lambda$ is the operating rate. If a minimum load $\lambda$ is entered, this also applies:

$$X_{s} \ge S_{s,t} \cdot \Lambda_{l,t} \cdot \lambda_{l,t}$$

*Divo formula. Code: minimum load rows in `yearly.build_year`*

## Stock and retirement

Capacity left from last year, plus what is built and what enters through retrofit, minus what leaves:

$$S_{s,t} = r_{l}(t-b) \, S_{s,t-1} + R_{l,t} + M^{\text{in}}_{s,t} - M^{\text{out}}_{s,t} - D_{s,t} + E_{s,t}$$

*Origin: Hanaoka et al. (2015), equations 22, 23, 27, and 28. Early retirement $D$ and life extension $E$ are Divo formulas. Code: `physics.carry_over`, `YearModel.stock_after`*

$r_l$ is the share that survives. There are three ways to set it:

| Retirement method | Share surviving at age $n$ | Origin |
|---|---|---|
| By age (default) | 1 until the end of life, then 0 | Divo formula |
| Weibull | $1 - \beta \, n^{\beta-1} / T^{\beta}$ | Hanaoka et al. (2015), equation 26 |
| Even | $1 - 1/T$ | Even retirement, an older method |

$T$ is the plant life and $\beta$ the shape of the Weibull curve. Retrofit can use at most the remaining stock. The age of a retrofitted plant is still counted from its original build year.

## Construction

$$R^{\min}_{t} \le \sum_{l} R_{l,t} \le R^{\max}_{t}$$

$$(1 + \gamma^{\min}) \, R_{t-1} \le R_{t} \le (1 + \gamma^{\max}) \cdot \max(R_{t-1}, R^{0})$$

*Origin: Hanaoka et al. (2015), equations 16 to 19. Code: `BuildLimit` in `yearly.build_year`*

$\gamma$ is the growth rate of construction. $R^0$ is a starting point, so that a technology that has never been built can still begin.

## Shares, stock, and supply

The share of a group of technologies $G$ in the total supply of flow $k$:

$$\theta^{\min} \cdot Z_k \le \sum_{s \in G} o_{s,k} \, \eta_k \, X_s \le \theta^{\max} \cdot Z_k$$

*Origin: Hanaoka et al. (2015), equations 10 to 13. Code: `ShareLimit`*

$Z_k$ is the total supply of that flow, the left side of the balance above. The same limit can be placed on the fuel mix of one technology (`MixLimit`, a Divo formula).

$$S^{\min}_{t} \le \sum_{s \in G} S_{s,t} \le S^{\max}_{t}$$

*Origin: Hanaoka et al. (2015), equations 20 and 21. Code: `StockLimit`*

$$\sum_{j} P_{j,k} \le P^{\max}_{k,t} \qquad \sum_{s} e_{s,k,t} \, X_{s} \ge e^{\min}_{k,t}$$

*Origin: Hanaoka et al. (2015), equations 5 and 6. The upper limit applies to purchases and the lower limit to use. Code: `SupplyLimit`*

## Annualized investment

$$\phi(r, n) = \frac{r (1+r)^{n}}{(1+r)^{n} - 1}$$

*Origin: Hanaoka et al. (2015), equation 33. Code: `physics.crf`*

$$C^{\text{inv}}_{l,t} = I_{l,t} \, (1 - \sigma_l) \, \phi(r_l, n_l)$$

*Origin: Hanaoka et al. (2015), equations 32 and 34. Code: `physics.pay_factor`*

$I$ is the investment per unit of capacity, $\sigma$ the subsidized share, $r$ the discount rate of that technology, and $n$ its payment period. If $r = 0$, the annuity is $I/n$.

Example: an investment of 160 USD/t, a discount rate of 10%, and a life of 25 years. The factor is 0.1102, so the annuity is 17.63 USD/t per year.

Annuities from earlier years are still reported, but they do not influence this year's choice because they must be paid anyway.

## Objective function

For every year the solver looks for the decisions that minimize:

$$\min \; C^{\text{build}} + C^{\text{operate}} + C^{\text{buy}} + C^{\text{carbon}} + C^{\text{end}}$$

*Origin: Hanaoka et al. (2015), equations 37 and 39, extended. Code: `yearly.build_year`, `physics.evaluate`*

| Term | Contents |
|---|---|
| $C^{\text{build}}$ | $\sum R_l \, C^{\text{inv}}_l$, plus annuities for retrofit and life extension |
| $C^{\text{operate}}$ | $\sum X_s \, c_l (1 - \sigma^{c}_l)$ and fixed costs $\sum S_s \, c^{\text{fix}}_l$ |
| $C^{\text{buy}}$ | $\sum P_j (p_j + \text{tax}_j)$, demand charges, and RECs |
| $C^{\text{carbon}}$ | $\tau_t \cdot \sum Q_s$, plus Scope 2 if selected |
| $C^{\text{end}}$ | the interest difference of early retirement, see [Asset life and costs](assets.md) |

## Whole period

When a scenario uses the whole period, all years are solved in one model. The equations of each year are the same as above, linked by the capacity carried into the next year. The objective is:

$$\min \; \sum_{t} \frac{C_t}{(1 + r)^{t - t_0}}$$

*Divo formula: present value of the yearly costs. Code: `horizon.optimize_horizon`*

- $C_t$ is the reported cost of year $t$, with all payments still running, net of investment subsidies. $r$ is the social discount rate, and $t_0$ the base year.
- Investment enters as annual payments only for the years inside the period.
- A build-rate limit with a minimum base needs one yes-or-no choice per limit per year, which makes the model a mixed integer program.

A carbon budget $B$ for the years $a$ to $b$ becomes a single limit on the sum of their emissions:

$$\sum_{t = a}^{b} Q_t \le B$$

*Divo formula. Code: `horizon.optimize_horizon`*

The results are reported year by year through the same path as ordinary optimization, so the tables can be compared directly.

## Several factories

Each factory has its own model with its demand, capacity, and limits. Without a combined limit these models are solved separately, so the results of one factory are exactly those of a project holding that factory alone, and the total is their sum. A combined emission limit or carbon budget puts all factories into one model:

$$\min \; \sum_{p} C_{p,t} \quad \text{with} \quad \sum_{p} Q_{p,t} \le L_t$$

*Divo formula. Code: `plants.run`*

The reduction is therefore taken in the factory where it costs least. There are no material flows between factories.

## Manual equations that are not used

| Equations | Contents | Reason |
|---|---|---|
| 14, 15 | Shares between regions | Divo calculates one region |
| 29–31 | Average performance of all vintages | Replaced by calculation per vintage |
| 35, 36, 38 | Extra cost and energy of removal equipment | Entered directly as data of that technology |
| 40, 41 | Base-year calibration | Found in [Result analysis](analysis.md#calibration) |

## Deliberate differences from the manual

1. **Performance per vintage.** The manual uses the average performance of the stock. Divo calculates every vintage, so the most efficient plant can run first. The results are the same when all vintages perform alike. When they differ and some capacity is idle, Divo's cost can be lower.
2. **Operating subsidies** reduce only operating costs other than energy. In the manual they also reduce energy costs.
3. **Energy is paid for when it is bought**, not when it is used. Electricity from your own generator is therefore not paid for twice.
4. **Maximum supply limits** apply to purchases and minimum limits to use. If all of the energy is bought, both equal the manual.
5. **Captured biogenic CO2** reduces net emissions. The manual does not discuss it.
6. **The age of a retrofitted plant** follows its original build year, while its efficiency follows the retrofit year.
7. **Early retirement, life extension, and cost details** are not in the manual. Their formulas are in [Asset life and costs](assets.md).

Agreement with the manual is tested with a separately written comparison program; see [Testing](testing.md).
