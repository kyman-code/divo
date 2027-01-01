# Solving

This page explains how the problem in [Core formulas](model.md) is solved, and what happens when it has no answer.

## The solver

Every year is one linear program (LP), solved with [HiGHS](sources.md#solver). There are no whole-number decisions: Divo may choose 37% of a new kiln. For a single plant with a few large machines, read the result as a direction and round it yourself in accounting mode.

| Setting | Value |
|---|---|
| Primal and dual feasibility tolerance | $10^{-9}$ |
| Threads | 1, so results can be repeated |
| Fallbacks on failure | no presolve, then no scaling, then interior point |

## Scaling

A solver ignores very small coefficients, so results could depend on the units chosen. To prevent this, every decision, limit, and cost is first divided by its natural size. That size is estimated from demand and the process chain, then rounded to a power of two so that division changes no digits. If the estimate turns out to be far from the amounts actually used, the problem is solved again.

*Divo's method. The equations do not change. Code: `YearModel.refit`, `yearly.solve`*

The cement and steel examples are recalculated in several sets of units, and the results must be the same.

## When two options cost the same

Without an extra rule the solver may pick either one, and the following years change with it. Divo adds a very small difference to the calculation, but not to the reported cost:

- retrofits take the youngest plants first;
- early retirement takes the plants with the shortest remaining life first.

## When a target is impossible

Demand must be met and limits must be kept. Sometimes both cannot be done. Divo does not stop with an error; it does two things.

**1. Find the smallest violation.** Every limit that may be relaxed gets a violation variable $\delta_i$ and a weight:

$$\min \sum_{i} w_i \, \delta_i$$

*Divo formula, using constraint relaxation, a common technique in linear programming. Code: `yearly.solve`*

| What is relaxed | Weight $w_i$ |
|---|---|
| Emission limits | 1 |
| Other limits | 10 |
| Plans you have fixed | 100 |
| Demand | 1,000 |

Emission limits are given up first and demand last. Once the smallest violation is found, cost is minimized without adding to it.

**2. Find the cause.** Limits are removed one by one. Those without influence are discarded, until a small set remains that conflicts with itself: remove any one of them and the problem has an answer. That set is what you see in the **Calculation** tab.

*A deletion filter, a common technique in linear programming. Code: `yearly.conflict`*

The cement example contains the scenario **Target too strict** to demonstrate this.

## Shadow prices

The solver also puts a price on every limit: how much cost would fall if that limit were relaxed by one unit. Divo uses this in two places: to value intermediate products in the [cost per unit of product](analysis.md#cost-per-unit-of-product), and to show which limit is the most expensive.

## Limitations

- Year by year, decisions are taken without looking ahead. The whole period assumes that all future prices and limits are certain.
- Whole-number decisions are used only for build-rate limits with a minimum base in the whole period.
- All relations are linear. Economies of scale (large equipment being cheaper per tonne) are not calculated.
- Uncertainty is not part of the optimization. Use the sensitivity test, the Monte Carlo simulation, or several scenarios.
