# Accounting mode

In accounting mode you set the share of every technology, and Divo calculates the outcome. Nothing is optimized. The energy, emission, and cost formulas are the same as the [core formulas](model.md); what differs is how activity is found. The method on this page is a **Divo formula**.

## From shares to activity

The net need for flow $k$ is demand, plus what other processes use, minus by-products. Technology $l$ with share $\theta_l$ produces:

$$Y_{l,k} = \theta_{l} \left( D_{k} + \sum_{m} e_{m,k} \, X_{m} - B_{k} \right)$$

*Divo formula. Code: `run._solve_chain`*

$B_k$ is the by-product: $k$ coming out of technologies whose main product is not $k$. Because $X$ appears on both sides, all flows are solved at once as a system of linear equations:

$$(\mathbf{I} - \mathbf{A}) \, \mathbf{x} = \mathbf{d}$$

Loops, such as waste-heat electricity used again by the kiln, are therefore solved exactly in one step. If by-products already exceed the need, the rest is recorded as surplus and nothing is produced specifically for that flow.

## Rules for shares

- The shares of each flow must add up to 100%.
- One entry may be **remainder**, which fills what is missing.
- Purchases also count as a supplier and can be given a share.
- A flow with only one supplier needs no entry.

Fuel mixes follow the same rules.

## Dividing across vintages

The production of one technology is divided across its vintages in proportion to available capacity:

$$X_{s} = Y_{l} \cdot \frac{S_{s} \, \Lambda_{s}}{\sum_{s' \in l} S_{s'} \, \Lambda_{s'}}$$

*Divo formula. Code: `run._allocate`*

What exceeds the capacity of one vintage moves to vintages that still have room. If the plan was copied from an optimization result, the share of each vintage is copied too, so the result stays the same.

## When capacity is missing

1. Capacity you planned is built first.
2. The rest is built automatically if the technology may be built and is already available.
3. If not, Divo still calculates and shows a warning with the year and the size of the shortage.

## Limits in accounting mode

Emission, supply, and other limits do not change the result. Divo checks them and names which one is violated, in which year, and by how much. The limit rows are exactly those used in optimization.

## Copying an optimization result

**Scenario**, **Copy results into accounting…** turns the solver's decisions into shares and plans you can edit. This is a good way to start from the cheapest pathway and adapt it to the company's plan. Copied fuel shares per vintage are used only until you change the mix.
