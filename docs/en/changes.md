# Changes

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
