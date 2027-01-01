# Changes

## v2.0.0 (January 2027)

This release replaces v1.2.1, and also holds everything prepared as v1.3, which was not released separately. A v1.2 project gives the same results as long as the new features are not used.

**Several factories**

- Several factories in one project. Each further factory only stores the data that differs from the first.
- Results per factory and in total, comparing the factories in charts, reports, and PowerPoint.
- Emission limits and carbon budgets per factory or combined. With a combined limit, emissions are cut in the factory where it is cheapest.
- The carbon price and other prices can be entered for one factory. Excel and CSV carry a Factory column.

**Planning and analysis**

- Whole-period optimization, chosen per scenario, with a carbon budget over several years. Year by year stays the default.
- The causes of an emission difference between two scenarios or two years, split into six (LMDI, no residual), and a wedge chart.
- A sequential abatement cost curve: the cheapest step is applied first. The one-by-one curve is still there.
- Sliders for six key figures that recompute at once and can be saved into a scenario.
- Monte Carlo simulation with ranges you enter: P10, P50, P90, an emission band per year, and how often each technology is installed.

**Reports**

- Export to PowerPoint with editable charts, for the report or for a single view.
- Year notes on charts, carried into the report and PowerPoint.

**Fixes**

- Reverting to the parent scenario in the fuel or currency list no longer causes an error.

**Project files.** A project that uses the whole period, a carbon budget, or year notes is saved in format 7. A project with more than one factory, or with a combined limit, is saved in format 8. Neither can be opened by v1.2.1, and the original file is copied first. Other projects stay in format 6.

## v1.2.1 (December 2026)

This release replaces v1.2.0. The project format is the same.

- Built-in fuels now carry combustion CH4 and N2O factors from IPCC 2006 Vol. 2 Ch. 2 Table 2.3 (manufacturing industries and construction). This applies to new projects. Existing projects get them by applying their fuel set again.
- CO2 factors are unchanged, so results that count CO2 only stay the same. The Ammonia and fertiliser example counts CO2e, so its numbers shift slightly.
- Fixed: CH4 or N2O factors that you entered in the fuel list are no longer overwritten when you switch fuel sets.

## v1.2.0 (December 2026)

This release replaces v1.1.0. A v1.1 project gives the same results as long as the new features are not used.

- New projects use the Indonesia fuel set (ESDM). Existing projects and the examples keep IPCC 2006, and their results do not change.
- Switch fuel sets on the Reference fuel screen.
- Biodiesel blends (B35, B40, or another percentage) with fossil and biogenic CO2 kept apart.
- Palm kernel shell, rice husk, sawdust, RDF, waste tyres, and sludge in the fuel list.
- Greenhouse gases other than CO2: CH4 and N2O from combustion, and CH4, N2O, PFC, HFC, and SF6 from processes, in CO2e with AR4, AR5, or AR6 GWP. Combustion CH4 and N2O factors are not prefilled yet.
- Emission limits and the carbon price can apply to CO2 or CO2e.
- Four new industries in LCT: pulp and paper, ammonia and fertilizer, textiles, and food and beverages. Each has technologies sourced to the page and one example project.
- LCT pack version 1.1.0: 186 technologies; 117 are ready to apply. The rest need a price or lifetime from you, because their sources give none.
- Savings per kiloliter for products measured by volume, and a retrofit that cuts process N2O.
- A foreign currency share per technology, used by the exchange-rate test.
- Finance mode: investment packages, loans, leasing, ESCO shared and guaranteed savings, PPA, grants, and mixes of them. NPV, IRR, payback, and DSCR for each party, nine risks with who bears them, scheme comparison, Excel export with live formulas, and a button that copies the cost of capital to the discount rate. Financing does not change the technical results.
- Fixed: opening the formula picker just after a technology or supplier was deleted, or the problem summary of a scenario that no longer exists, no longer raises a program error. Clicking the previous screen just as the Stock screen is opening no longer raises an error either.
- A sensitivity test on the Results screen: a tornado chart and a two-way table for total cost, cumulative emissions, and cost per tonne. You can test energy and material prices, investment, energy use, production, carbon price, exchange rate, and discount rate. A test that changes the choice of technology is marked, can be stopped, and does not change the project. The result exports to Excel or CSV.
- The project file format is now 6. The original is copied before an old file is overwritten, and v1.1.0 cannot open files in the new format.

## v1.1.0 (December 2026)

This release replaces v1.0.0. A v1.0 project gives the same result as long as the new features are left empty.

| Part | What is new |
|---|---|
| Look | New start page, toolbar, logo, and icon. The toolbar has three styles: ribbon, side, and classic |
| Two languages | English and Indonesian for screens, help, examples, reports, Excel, and the installer. Switch without closing the project |
| Data table | Every number states its role: you enter it, it is a limit, or the optimization calculates it |
| Costs and technology | Installation, infrastructure, construction time, fixed operating cost, dismantling, salvage, availability, minimum load, efficiency, and TRL |
| Stock | Age, remaining life, and retirement year of every asset. Assets can retire early or have their life extended |
| LCT | 101 low-carbon technologies for cement, steel, and general utilities, with sources and pages; 93 are ready to apply |
| Energy supply | Grid, PPA, REC, rooftop solar, and own generation in one calculation. Location-based and market-based Scope 2 |
| Formulas | 39 functions, an **fx** button, suggestions while typing, and references between branches |
| Diagram | Reference energy system, processes, and plant drawings (PFD). Boxes can be moved. 61 equipment items with a mass and energy balance |
| Examples | A third example: supply and demand optimized together |
| Help | A guide and a twelve-step tutorial in two languages, and one page for each formula function |

### Moving from v1.0.0

Run the new installer. v1.0.0 is replaced; your projects and settings stay. When an old project is saved for the first time, Divo copies the original file into the same folder. After that the project can no longer be opened in v1.0.

### Known limits

- Optimization runs year by year and does not look ahead. Early retirement is valued by the savings of that year only.
- Calculations use yearly totals. Hourly electricity, batteries, and selling electricity to the grid are not available.
- Gases other than CO2 and automatic sensitivity analysis are not available.
- Divo ships no electricity tariffs or REC prices. All numbers in the examples are illustrative.
- The installer is not digitally signed, so Windows shows a warning.

## v1.0.0 (December 2026)

First complete version: cost optimization and accounting, scenarios that inherit, process diagrams, result analysis, dashboards, reports, a Windows installer, and a browser demo.
