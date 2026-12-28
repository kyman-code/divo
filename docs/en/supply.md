# Energy supply

The reference manual knows one price and one emission factor for each kind of energy. Divo extends this: one flow, such as electricity, may come from several suppliers with their own prices, contracts, and emissions. Unless stated otherwise, all formulas on this page are **Divo formulas**.

## Kinds of supplier

| Kind | Example | What is special |
|---|---|---|
| Purchase | The grid, coal purchases | Price, tax, demand charge, emission factor |
| Contract | A solar or wind PPA | Minimum and maximum volume, contract years |
| REC | Renewable energy certificates | Carries no electricity, only changes market-based Scope 2 |
| Own technology | Rooftop solar, cogeneration | Modelled as a technology with investment, life, and capacity |

## Supplier balance

$$\sum_{j} P_{j,k} + \sum_{s} o_{s,k} \, \eta_k \, X_s \ge \text{use}_k + D_{k,t}$$

*Origin: Hanaoka et al. (2015), equations 8 and 9, with purchases split by supplier. Code: `yearly.build_year`*

## Volume and contract years

$$P^{\min}_{j,t} \le P_{j,t} \le P^{\max}_{j,t} \quad \text{while the contract is valid}$$

*Divo formula. Code: volume rows in `yearly.build_year`*

Outside the contract years the purchase is zero.

## Connected power and demand charges

Industrial electricity tariffs usually consist of a price per kWh and a charge for the size of the connection. The power paid for:

$$C_{j,t} \cdot 8760 \cdot \kappa_{j} \ge P_{j,t} \qquad C_{j,t} \ge C^{0}_{j,t}$$

*Divo formula. Code: connected power rows in `yearly.build_year`, `physics.Buy.power`*

$C$ is the connected power in MW, $\kappa$ the load factor (average divided by peak), and $C^0$ the power already connected. The charge is the tariff per MW per year times $C$. A maximum $C \le C^{\max}$ can be entered.

Example: buying 52,560 MWh a year at a load factor of 0.75 needs a connection of $52560 / (8760 \times 0.75) = 8$ MW.

## Rooftop solar and available area

Your own generating capacity is limited by the available area:

$$S_{l,t} \le \frac{L^{\text{available}}}{L^{\text{per MW}}}$$

*Divo formula, using the stock limit of Hanaoka et al. (2015), equation 21. Code: `StockLimit`*

Its maximum share of the total electricity supply can also be limited, for example because of grid rules.

## RECs

$$\sum_{c} z_{c,j,t} \le P_{j,t}$$

*Divo formula. Code: `yearly._green`*

$z_{c,j}$ is the amount of certificate $c$ covering purchase $j$. It can be at most the size of that purchase. The cost is the certificate price times $z$.

## Scope 2 on two bases

$$\text{Scope 2}^{\text{location}} = \sum_{j} \varepsilon^{\text{loc}}_{j} \, P_{j}$$

$$\text{Scope 2}^{\text{market}} = \sum_{j} \varepsilon^{\text{mkt}}_{j} \, \left( P_{j} - z_{j} \right)$$

*Origin: the two reporting bases of the [GHG Protocol Scope 2 Guidance](sources.md#standards-and-emission-factors). Their form in the model is a Divo formula. Code: `physics.evaluate`*

- $z_j$ is the part of the purchase covered by RECs.
- An empty market factor follows the supplier's location factor. An empty location factor follows the factor of the flow.
- Electricity from your own technology is counted through the Scope 1 emissions of its fuel.
- Emission limits and the carbon price use the basis you choose. The default is location.

## Optimizing one side only

| Mode | What you set | What the solver chooses |
|---|---|---|
| Cost optimization | Nothing | Everything |
| Supply optimization | Plant technologies and fuel mixes | Where the energy comes from |
| Demand optimization | The share of each supplier | Plant technologies |
| Accounting | Everything | Nothing |

Comparing them shows the value of planning both sides together. The **Supply and demand** example in the application already contains this comparison.

Not available yet: hourly electricity, batteries, and peak-hour tariffs. All energy is calculated per year.
