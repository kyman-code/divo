# Divo documentation

Divo is modelling software built to answer one question: **how can an industry cut its emissions, and what does it cost?** This documentation covers everything from installation to the origin of every formula.

## Choose where to start

| You want to | Open |
|---|---|
| Install Divo | [Installation](install.md) |
| Learn how to use it | [Tutorial](tutorial.md), twelve steps, about an hour and a half |
| Look up how a screen works | [Screen guide](guide.md) |
| Write formulas in cells | [Expression](expression.md), 39 functions |
| Understand the calculation | [Basic concepts](concepts.md), then [Core formulas](model.md) |
| Check where formulas and data come from | [Sources](sources.md) |
| Cite Divo in a report | [How to cite](sources.md#how-to-cite-divo) |

## What it can do

- Model the process chain of one plant or a whole sector: products, equipment, energy, materials, and equipment age.
- Find the cheapest technology mix, year by year or over the whole period, or calculate the outcome of a plan you set yourself.
- Compare scenarios: carbon prices, emission limits, energy prices, technology availability.
- Choose where electricity comes from: the grid, rooftop solar, power purchase agreements (PPA), renewable energy certificates (REC), and cogeneration.
- Apply low-carbon technologies from a built-in list in which every number has a source.
- Draw a process flow diagram of the plant and check its mass and energy balance.
- Read results as charts, balances, Sankey diagrams, cost-benefit tables, and abatement curves, then create a report in PDF, Word, or PowerPoint.
- Keep several factories in one project, with emission limits per factory or combined.
- Split the causes of a change in emissions.
- Count greenhouse gases other than CO2, in CO2e.
- Test which numbers matter most for the result, also with a Monte Carlo simulation.
- Work out who pays, who gets what, and who bears the risk of an investment.

## What it cannot do yet

- Hourly electricity, batteries, and peak-hour tariffs.
- Several regions at once.
- Material flows between factories.
- Whole-number decisions, such as "build one kiln or two".

## Where it comes from

The core formulas follow a published modeling manual (Hanaoka et al., 2015), and the problem is solved with HiGHS. Divo's code was written independently. Every formula in this documentation names its origin, and the bibliography is in [Sources](sources.md).

Divo is not affiliated with or endorsed by any of these institutions.

## Licence

Divo is free and open source under the Apache 2.0 licence. You may use it for commercial work, change it, and share it, as long as the licence is included. Terms for third-party data are in [NOTICE](../../NOTICE).
