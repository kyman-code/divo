# Basic concepts

This page explains how Divo looks at an industry. After reading it, the terms on screen and the formulas on the next pages will be easy to follow.

## An industry as a network of flows

Divo describes an industry with three things:

| Term | Meaning | Example |
|---|---|---|
| **Flow** | Something used or produced | Clinker, cement, coal, electricity, steam, waste heat |
| **Technology** | Equipment that turns flows into other flows | Old kiln, efficient kiln, kiln with CCS |
| **Process** | A group of technologies doing the same job | Kiln, grinding, utilities |

The chain forms by itself: if the kiln produces clinker and grinding uses it, the two are connected through the clinker flow. Flows may form a loop. Waste heat from the kiln, for example, can become electricity that the kiln uses again.

Demand is entered for the final product. The need for every flow behind it is calculated from there. In this view, what must be met is the demand for a service, and what is chosen is the equipment that meets it.

## Base year, simulation years, and vintages

- The **base year** is the first year calculated. Capacity standing in that year is data, not a decision.
- The **end year** is the last. Divo calculates every year in between, without skipping any.
- A **vintage** is capacity built in the same year. A plant from 2010 and a plant from 2030 may differ in efficiency, cost, and remaining life, so Divo calculates them separately.

## Two ways to calculate

| | Cost optimization | Accounting |
|---|---|---|
| The question | Which mix is cheapest? | What happens if the plan looks like this? |
| Who sets technology shares | The solver | You |
| Limits (emissions, supply, shares) | Must be met | Checked, and reported if violated |
| Missing capacity | Built if that is cheapest | Built automatically if the technology may be built |
| Good for | Finding a pathway, testing carbon prices | Company plans, projections, reproducing reported numbers |

Both use the same energy, emission, and cost formulas. An optimization result can be copied into an accounting plan, and its numbers stay the same until you change them.

There are also two mixed modes: **supply optimization** (you set the plant technologies, the solver picks the energy sources) and **demand optimization** (the reverse).

## Year by year

By default, Divo optimizes one year at a time. 2031 is calculated after 2030 is finished, with the capacity left over from 2030. The solver does not know the prices or limits of later years.

The reference manual works the same way, and it resembles investment decisions based on today's conditions. Keep the consequence in mind: if an emission limit suddenly tightens in 2040, the solver does not prepare for it in 2035. Divo shows a note when this may happen.

Each scenario can also use the **whole period**: all years are chosen at once, so the solver prepares for later limits and prices. The formulas are in [Core formulas](model.md#whole-period).

## Scenarios inherit

**Base data** holds what applies to every scenario. Each scenario stores only what differs from its parent. If the coal price changes in Base data, every scenario that does not override it changes too.

Values are looked up in this order:

1. the scenario itself;
2. the scenarios merged into it, starting with the first one named;
3. its parent, then the parent's parent;
4. Base data.

## Supply and demand modules

The model has two sides. **Demand** holds the plant: products, processes, and technologies. **Energy supply** holds where the energy comes from: the grid, rooftop solar, power purchase agreements (PPA), renewable energy certificates (REC), cogeneration, or purchased fuel. Both are solved together as one problem, so saving electricity and buying clean electricity are weighed on the same scale.

## Scope 1 and Scope 2

- **Scope 1**: CO2 released by the plant itself, from combustion and chemical reactions.
- **Location-based Scope 2**: CO2 from purchased electricity, using the emission factor of the grid.
- **Market-based Scope 2**: CO2 from purchased electricity according to its contracts. Only this basis falls because of RECs.

This split and the two Scope 2 bases follow the [GHG Protocol](sources.md#standards-and-emission-factors). By default only CO2 is counted. When the project's gas coverage is set to CO2e, CH4, N2O, HFC, PFC, and SF6 are counted too; see [Greenhouse gases other than CO2](model.md#greenhouse-gases-other-than-co2).

## Where this approach comes from

The core formulas follow a published modeling manual, and the solver is HiGHS. Anything not found in that manual is marked as Divo's own formula. The full list is in [Sources](sources.md).
