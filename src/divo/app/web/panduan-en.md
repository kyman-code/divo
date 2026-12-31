# Divo guide

Press F1 in the app to open the part that matches the screen you are on. First time here? Start with the [tutorial](tutorial-en.md).

## Start page

Begin with **New project**, **Open project**, or **Start from Excel**, which reads a template that you filled in. You get an empty template by exporting a new project.

**Explore the examples** shows Divo's own results for every example project: cement, steel, supply and demand, pulp and paper, ammonia and fertilizer, textiles, and food and beverages. Choose a scenario, then slide the year or press **Play**; the plant and the chart change with it. **Open this example** opens the project with that scenario selected. Changing an example does not damage it: each time it is opened it starts from the original contents.

**Unsaved work** appears if the app closed before you saved. Press **Restore** to continue with it.

Using Divo for the first time? Follow the [tutorial](tutorial-en.md), about an hour and a half.

## Data

Select a branch in the tree on the left, then fill in its data in the table. Each row is one data item; the columns are the entry method, value, unit, and years.

| Colour | Meaning |
|---|---|
| Blue | Entered in the selected scenario |
| Black | Follows the parent scenario |
| Grey | Calculated from other entries, or a default value |
| Yellow | Differs from its parent |

- First choose the **Scenario** in the button row. Data that are the same for all scenarios are entered in **Base data**.
- **Add row** adds energy use, by-products, a fuel mix, existing capacity, or a retrofit.
- **Layout** arranges the data groups as stacked tabs, a single row, or a list. **Variables** hides data that you do not need; hidden data are still calculated.
- The **Properties** panel explains the selected cell and where its value comes from.
- Right-click in the table or the tree for more options.

The **Role** column says who decides the number in the mode of the selected scenario:

| Role | Meaning |
|---|---|
| You enter | The number is used as it is |
| Limit | The solver must respect it. In accounting mode it is only checked |
| Set by optimization | Filled in by the solver. This row cannot be typed in; to restrict it, add a limit |

After a calculation, the optimized shares appear in that row and directly below their limit. Plans that optimization mode does not use are hidden, but their values are kept.

See also: [entering numbers](#entering-numbers), [limits](#limits), [costs and technology](#costs-and-technology), [units](#units).

## Diagram

The diagram has three views. The first two are laid out automatically from the data:

- **RES** (Reference Energy System) draws the energy system: sources, suppliers, final energy, demand, then products. Once the scenario has been calculated, line widths follow the flows in the selected year. Boxes with a green border are chosen by the solver; dashed boxes are not used in that year.
- **Process** draws how processes, technologies, and all their flows are connected, including materials.
- **PFD** is a plant drawing that you put together yourself from the equipment list. See [plant drawings](#plant-drawings).

In RES and Process:

- Click a technology box or a flow line to open its data.
- Right-click to add something new.
- A box marked in red has data with an error.

If a technology is not connected, check its main product and what it uses.

### Moving boxes and saving pictures

- Drag a box anywhere; its lines follow. Guides appear when a box lines up with another one. Hold Alt to ignore them.
- Select several boxes with Shift+click, or draw a frame on an empty spot, then drag one of them. Arrow keys move them step by step.
- Positions are saved in the project file. **Auto-arrange** restores the default layout, and you can undo it with Ctrl+Z.
- Ctrl and the mouse wheel zoom. Hold Space and drag to move the canvas.
- The picture button at the top right saves the diagram as PNG or SVG, with the boxes where you see them on screen.

### Plant drawings

The PFD view shows the equipment in a plant and the flows between items, and checks the mass and energy balance of each item. The drawing does not change the results. The cement example already contains one.

1. Press **Create a plant drawing…**, then choose the industry. It can start with the processes in the model, or empty.
2. Drag equipment from the list on the left to the canvas. Double-clicking works too.
3. Point at an item, then drag one of its dots to another item to draw a flow line.
4. Click the line, then fill in its mass or energy in the panel on the right.

The figure on a line comes from one of these:

- **From the results** takes a flow in the model for the scenario and year on screen. Set the share if only part of it passes through that line.
- **Typed** is for figures from measurements or the plant design.
- **Ratio to another flow**, for example 1.55 t of air per t of clinker.

Fill in **Link to the model** in the panel on the right to make an item show the results of that process or technology. An item without a link is still useful as a picture.

### Equipment balances

Divo adds up the lines that enter and leave each item. The difference is what goes in minus the expected loss minus what goes out. If it is larger than the limit in the sheet settings (2% by default), the item turns red and the difference is written below its name.

- A balance is checked only when both sides are filled in and every figure is complete.
- Fill in the expected loss, for example heat lost through a furnace wall.
- Turn the check off for items whose flows are not all drawn. In the cement example, the energy balance of the kiln is off because its reaction heat is not drawn.
- **All equipment balances** shows them in one table that you can copy to Excel.

### Equipment list and your own icons

The equipment list follows the industry of the sheet. The first pack covers cement, steel and common utilities. Click an item on the drawing to see what it does, its energy use range where a source exists, and the LCTs that match it.

The menu next to the equipment search box has:

- **Add your own equipment…** for equipment that is not listed, with an icon from the list or your own SVG file.
- **Equipment packs…** to install a new pack from a file, or to export your additions to another computer.

Equipment used on a drawing is saved in the project file, so the drawing stays complete on another computer.

## Energy supply

The data tree has two parts: **Demand** holds the processes and their technologies, **Energy supply** holds where electricity, steam, and fuels come from. Both are calculated in one optimization.

Every energy with a price already has one supplier called **Buy**. Older projects therefore need no changes, and their results stay the same. To add one, select the energy, then **Add supplier**:

| Type | Main inputs |
|---|---|
| Purchase from the grid (PLN) | Price, demand charge, load factor, power limit, emission factor |
| Power purchase agreement (PPA) | Price, minimum and maximum volume, start and end year, emission factor |
| Certificate (REC) | Price per MWh and maximum volume |
| Other supplier | Price and maximum volume. The solver chooses the cheapest |
| Captive power plant, boiler, heat pump | Fuel, efficiency, investment, lifetime, initial stock |
| Rooftop solar | Capacity factor, investment, maximum capacity or roof area, maximum share of supply |

The **demand charge** is paid for connected power, not for use. Enter the tariff as it is written, for example Rp/kVA/month.

- Connected power = yearly purchases / (8,760 hours × load factor).
- If **connected power** is filled in, at least that much is paid for.
- If the tariff is per kVA, multiply the load factor by the power factor.

Solar is calculated per year. Its capacity is limited by the **maximum capacity**, or by the **available area** divided by the **area requirement**. Daytime electricity that cannot be absorbed is not calculated by the hour yet, so limit it with the **maximum share of supply**.

Scope 2 is reported twice, following the GHG Protocol Scope 2 Guidance:

- **Location-based Scope 2** uses the grid emission factor. Contracts and RECs do not change it.
- **Market-based Scope 2** uses contract emission factors, and RECs reduce it. RECs can cover at most the electricity purchased.

An emission limit that includes Scope 2 always names its basis; choose it in **Properties**. The basis for the carbon price is chosen in the project branch.

Generators that used to sit in a process can be moved: right-click, then **Move to the Supply module**. The calculated results do not change, and Divo never moves them by itself.

Purchases by supplier, their cost, connected power, and both Scope 2 bases appear in **Results** once this module is used.

## Scenario

A scenario stores only the data that differ from its parent. Changing a parent changes everything below it too.

- **Add scenario** creates a child. **Combine** uses the changes of several scenarios at once; if they conflict, the top one is used.
- **Mode** decides how it is calculated: [optimization or accounting](#optimization-and-accounting).
- The lower part of the screen compares the data of two scenarios, with the reason for each difference.
- **Other actions…** contains copy, rename, change parent, copy results into accounting, and delete.

Historical years are entered only in Base data, so that all scenarios start from the same situation.

## Stock

The capacity of each technology by installation year. Choose one technology, or all technologies for one product, then slide the year.

- The chart shows the existing assets that remain, the new additions, and a line with the capacity needed.
- The first table shows the age, remaining life, and retirement year of each vintage. The second table sums them up per year.

The **Replacement method** is chosen for each technology:

| Method | What happens |
|---|---|
| Wait for the end of life | Default. Assets retire at the end of their life |
| May be retired early | Assets may stop before the end of their life. The rest of their annualized investment is still paid |
| Life may be extended at a cost | Assets at the end of their life may stay in use, once, for the extension period |

In optimization mode the solver decides the amounts. In accounting mode you enter them in the **Analyst's plan**.

Optimization runs year by year. Early retirement is therefore judged by the savings of that year only: the fixed operating cost that no longer has to be paid and cheaper operation, compared with the annualized investment of the replacement. The remaining life of the asset is not weighed.

## Calculation

**Problem summary** shows what is minimized, the decisions that the solver takes, and the limits that apply in the scenario. After a calculation each limit carries a status: it holds the solver back, it does not, or it is violated, with the years.

**Calculate what changed** (F9) skips scenarios whose data have not changed since they were calculated. **Recalculate everything** calculates all of them.

While it is calculating you can keep using the other screens or press **Stop**.

| Status | Meaning |
|---|---|
| Finished | All limits are met |
| Breaks a limit | The limits cannot all be met. The year, the limit, and the size of the gap are given |
| Data error | Cannot be calculated yet. Click the message to open the data |

**Calculation history** shows every calculation stored in the project file, with its messages.

## Results

Choose the type of view in the row of tabs, then set the scenarios, years, and units. **More options** contains filters and the form of the view.

- **To dashboard** saves the view with its settings.
- **Export…** writes the table to Excel or CSV, or the picture to PNG or SVG.
- If a message says that results no longer match the latest data, press F9.

### Chart

**Show** selects the quantity, **Split by** selects the detail. Choose **Scenario** to compare all scenarios in one chart.

Under **More options** you can show the difference from the reference, filter processes or technologies, and limit the years.

Costs are split in the same way as the inputs, for example annualized equipment, fixed operation, and dismantling. **Retired capacity**, **Average asset age**, and **Remaining value of assets retired early** show how assets are replaced.

**Own variables…** creates a new quantity from the results, for example emissions per tonne of product. Its formula never affects the calculation.

### Balance

What goes in and out for each flow in one year. Total in and total out are always equal.

### Sankey

The energy or material flows of one year. The width of a band is proportional to its amount. Energy that does not become an intermediate product is shown as a loss in that process.

Drag the boxes to place them; band widths do not change. The positions are also used in the Dashboard and the Report. Click a box or a band for details of what goes in and out.

### Cost-benefit

The difference between each scenario and the reference scenario: added cost, avoided emissions, and cost per tonne. Everything is discounted to the present with the social discount rate. Taxes and subsidies only transfer money, so they are shown separately.

### Abatement curve

Each measure is compared with the reference technology for the same product. The height of a bar is the cost per tonne of CO2, its width is the reduction potential.

- A negative cost means that the measure saves money.
- You can change the reference technology under **More options**, and switch measures off with their tick in the table.
- The costs use the social discount rate without taxes and subsidies, so they can differ from the choice of the solver, which uses the company's discount rate.

### Technology choice

Why each technology is used or not in a year: the cost per unit of product, the capacity available, and the binding limits. Intermediate products are valued at the cost of one additional unit.

### Calibration

Compares the base year results with statistics. Fill in the statistics column, then press **Apply** to save its multiplier in Base data. **Remove all factors** sets them back to 100%.

### Sensitivity

Shows which figures decide the result the most. This tab does not need **Calculate** first, and your project does not change.

1. Choose the **Scenario** to test, the **Reference scenario**, and the **Test type**: **Tornado** or **Two-way**.
2. For **Tornado**, open the list of figures to test, tick the ones you want, and set the **Lower bound** and **Upper bound**. For **Two-way**, choose two figures and the number of steps.
3. Press **Run test**. **Stop** cancels it at any time. The result can be exported with **Export…**.

What can be tested:

| Figure | What changes | Default bounds |
| --- | --- | --- |
| Energy and material prices | The price and demand charge of that flow, from all its suppliers | ±20% |
| Investment per technology | Investment, installation, infrastructure, and retrofit | ±20% |
| Energy use per technology | All of its energy use | ±10% |
| Production per product | Its demand | ±10% |
| Carbon price | The carbon price of the scenario | ±20% |
| Exchange rate | Investment, by its foreign currency share | ±20% |
| Discount rate | The rate of every technology and the social discount rate | ±2 points |

- Percent means a change from the figure in the project. The default bounds are only a starting point for testing, not data and not probability estimates.
- The exchange rate appears when a technology has its foreign currency share filled in. That share is set to 100% when a price from the LCT pack is used.
- For an LCT installed as a retrofit, the range of its saving, gas reduction, or investment comes from the source when it has one (marked **from source**).
- Changing the discount rate also changes how costs are added up, so its bar is often the longest.

There are three measures, all over the whole simulation period:

- **Total cost**: present value, at the social discount rate, of annualized investment, operation, energy and materials, carbon price, and energy tax, minus subsidies.
- **Cumulative emissions**: Scope 1 and 2 added up.
- **Cost per tonne**: as on Cost-benefit, against the reference scenario.

In an optimization scenario every test is optimized again; in an accounting scenario the plan stays. The ◆ mark means the choice changes: the share of a technology, a mixed fuel, or a supplier moves by more than 1 percentage point in some year. The ✕ mark means a limit is broken.

To check a row yourself: change that figure in Data by the same percentage, calculate, and compare the cost per tonne with the one on Cost-benefit; they must be the same. Other formulas that refer to the figure do not follow inside a test.

## Dashboard

A collection of views from the Results screen. Add them with the **To dashboard** button.

- Drag a title to move it, drag the bottom right corner to resize it.
- The **⋯** button on a picture contains change title, width, contents, copy, export, and remove.

The layout is saved in the project file and can be included in the [report](#report).

## LCT

A collection of low-carbon technologies (LCTs) for cement, steel, pulp and paper, ammonia and fertilizer, textiles, food and beverages, and general utilities, with the cost, performance, and source of every figure. Nothing enters the project until you apply it.

- **List**: filter by industry, process, or category, then select a technology. The panel on the right shows its figures, source pages, and links.
- **Compare**: tick two to six technologies to see them in one table, with prices of the same year.
- **Used in this project**: the LCTs already applied, their data version, and whether their figures differ from the current pack.
- **Data pack**: the pack version, its sources, installing a pack from a file, and your own LCTs.

**Apply to model…** shows the original and converted figures before anything changes. An energy saving, for example, becomes a retrofit option on the technology you choose. A new technology enters the tree as its own branch. If the result is not what you want, press Ctrl+Z.

Everything that changes a price stays visible in the **LCT** folder under Key assumptions: the price index from the source year to the base year, the location factor, and the operating hours. Exchange rates are on the Currencies page.

Check these before using the figures for a decision:

- Pack prices come from the United States, Europe, China, and worldwide case studies, not from Indonesia, and some are old. The location factor starts at 1, so enter your own if you know the difference.
- Those marked **no price** can only be applied after you enter a price. This covers almost every textile, beverage, and nitric acid technology.
- Prices from the Chinese source in yuan (2012) are converted at the source's exchange rate and are not adjusted for inflation, because the pack has no yuan price index.
- The source of the ammonia data gives no equipment lifetime. Divo does not guess it: the retrofit loan follows the lifetime of the equipment it is fitted to.
- The beverage data come from breweries, per kiloliter of product. Use them for other products only if the process is similar.
- Cutting N2O at a nitric acid plant needs an N2O **Process gas** on that technology, and only shows in the results when the project's gas coverage is CO2e.
- When a price from the pack is used, the technology's **Foreign currency share** is set to 100%. It does not change the results yet; lower it if part is bought locally.
- The CO2 transport and storage cost counts as zero until you enter it.
- For equipment with a shorter lifetime than the technology it is fitted to, the cost of replacing it is not counted.
- Several savings on the same technology cannot always be added up.
- Solar is calculated per year, without telling day from night. Enter its area or maximum capacity, and its [maximum share of supply](#energy-supply).
- Optimization runs year by year. A cheap LCT installed first can delay CCS on the same equipment, so the cost of a year or two after that goes up.

**Add your own LCT…** asks for a source for every figure. To add many at once, create the example Excel sheet, fill it in, then import it. **Export to propose…** writes your additions to Excel so you can send them to the pack's maintainer.

Installing a new pack never changes figures in a project. Divo only marks the LCT icon when some figures differ.

## Finance

Answers who pays, who gets what, and who bears the risk. Calculate two scenarios first, then open **Finance** (Ctrl+9).

1. Choose the **Scenario** to be financed and the **Reference scenario**. All figures are differences between the two, so choose a reference with the same carbon and energy prices, only without the investments.
2. Press **Add package**, give it a name such as Rooftop solar, then tick its technologies. The list only holds technologies that get more investment than in the reference.
3. Tick the **Financing schemes** and enter their terms. One package may use a mix; the rest is own equity.
4. Read the results on the **Cash flow**, **Risk**, and **Comparison** tabs.

The settings are saved in the project file and can be undone. The technical results do not change, and Divo gives no investment advice.

### Schemes

| Scheme | Pays up front | What you enter | Who bears performance risk by default |
|---|---|---|---|
| Own equity | Factory | Required return | Factory |
| Bank or green loan | Bank and factory | Share, interest, tenor, grace period | Factory |
| Leasing | Leasing company | Share, installment, lease term, purchase option | Factory |
| ESCO shared savings | ESCO | Share, savings split, contract length | ESCO |
| ESCO guaranteed savings | Factory or bank | Guaranteed savings, service fee, contract length | ESCO, up to the guarantee |
| PPA (power purchase agreement) | Developer | Tariff, escalation, contract length, developer's investment | Developer |
| Grant or incentive | Grant provider, in part | Share | Factory |

**ESCO guaranteed savings** is not a way of paying but an extra contract on top of the chosen funding.

### How the cash flows are worked out

For every year:

- **Savings** = the cost of the reference scenario less the cost of the scenario: energy, materials, carbon price, energy tax, operation, and dismantling and salvage value. It can be negative, for example when carbon capture uses more electricity.
- **Additional investment** = the scenario's investment less the reference's, after investment subsidy. A package finances the part that grows; the factory pays the rest.
- All figures are multiplied by inflation from the first year, and then installments and interest are worked out.
- After the model's end year, the last year's savings continue in proportion to the investment still within its life, until that life ends.
- A package's savings = its share times the savings of the whole project. The default share is in proportion to its investment; change it if the package clearly saves more or less.

| Scheme | Rule |
|---|---|
| Loan | Disbursed in the investment year. Interest only during the grace period, then a level installment until the tenor ends. The tenor includes the grace period |
| Leasing | Installment = a percentage of the asset value, from the following year. The purchase option is paid at the end of the lease |
| ESCO shared savings | The ESCO pays its share and receives a percentage of the package's positive savings during the contract, from the investment year |
| PPA | The factory pays the tariff times the energy from the package's technologies, from the investment year for the length of the contract. After that the asset belongs to the factory. Payments to the ticked contract suppliers are replaced by this tariff. The default developer investment is only the package technologies, so enter your own if the developer also builds the plant behind that contract |
| ESCO guaranteed savings | The ESCO pays the shortfall when savings are below the guaranteed percentage. The factory pays a service fee in every contract year |
| Grant | Covers its share in the investment year |

The commitments of the bank, the leasing company, and the grant provider are the planned amounts; if the investment overruns, the factory pays the difference. The ESCO and the developer pay their actual costs.

Income tax is off by default. When ticked, one rate applies to every party except the grant provider, depreciation is straight-line over the life of the asset, and losses reduce tax on other profits.

### Indicators

- NPV: the present value of a party's cash flow in the first year, at that party's required return. Blank means the project's social discount rate.
- IRR and **Payback (years)**: empty when the cash flow is never negative, or the money is never recovered.
- DSCR: the package's savings divided by that year's installment. Below 1 means the savings do not cover the installment.

### Risk

Each risk is shocked on its own, and the change in every party's NPV is shown. The default values are only test choices, not data; enter your own. **Delay** pushes the savings back while the investment is still paid on schedule. **Exchange rate** only affects technologies whose foreign currency share is filled in. Counterparty default is a note only.

Under **Who bears it**, choose a party when the contract moves that risk to them; **As contracted** follows how the scheme works.

### Export and cost of capital

**Export to Excel…** produces a workbook with live formulas: change the blue figures in the Assumptions sheet, or fill in the shock cells to test several risks at once. The Risk and Comparison sheets hold figures, not formulas.

**Copy cost of capital to discount rate…**, on the **Comparison** tab, writes each package's blended cost of capital (excluding inflation) into the discount rate of its technologies in that scenario. Calculate again afterwards; the technology choices may differ. This step can be undone.

## Entering numbers

| Method | What to enter |
|---|---|
| Constant | One number in the Value column for all years |
| Interpolation | Several year columns. The years in between are calculated along a straight line; after the last year the value stays the same |
| Growth | A yearly rate. Type `growth 2%` in the Value column |
| Per year | Only the years filled in apply. For construction plans |
| Formula | For example `Interp(2030, 50, 2050, 80)` or `[Gas price] * 1.1`. Click the fx button above the table to choose a function. All of them are explained in [Expression](expression-en.md) |
| Remainder | For shares: fills the rest up to 100% |

The entry method adjusts itself when you type a number, so you rarely need to choose it.

- Paste a block from Excel with Ctrl+V.
- Fill right with Ctrl+R, down with Ctrl+D.
- Formulas can read numbers from an Excel file. When the file has changed, choose **File**, then **Update from Excel…** The project keeps a copy of the numbers.
- Delete clears a cell. In a scenario, **Reset to parent** removes the entry of that scenario.

The decimal mark, comma or point, is chosen in **View**, **Colours, density, and numbers…**

## Units

Data may be entered in the unit of their source, for example USD/t, GJ/t, or MWh/t. Divo converts them to the model unit and rejects units that do not fit.

- Enter the number first, then change its unit. Changing the unit does not change the number.
- Other currencies can be used once their rate is entered in the **Currency** branch.
- Fuels bought in tonnes are converted to energy with their **Heating value**.

## Optimization and accounting

**Cost optimization**: for each year, the solver finds the combination of technologies, fuels, investment, and retrofits with the lowest cost that meets demand and all limits.

**Accounting**: you set the share of each technology and fuel. Missing capacity is built automatically. The shares of one flow must add up to 100%; one of them may be "remainder".

| Item | Accounting | Optimization |
|---|---|---|
| Demand, prices, technology data | You enter | You enter |
| Technology shares | You enter | Calculated; can be limited |
| Construction and retrofit | You enter | Calculated; can be limited |
| Fuel mix | You enter | Calculated within the allowed range |
| Early retirement | You enter | Calculated where allowed |
| Emission limits | Only checked | Must be met |

**Optimize supply only** lets the solver choose the energy suppliers, while technology shares in the processes follow your entries. **Optimize demand only** does the reverse.

All of them use the same data and formulas, so their results can be compared directly. Years are calculated one by one: the solver does not know future prices.

## Limits

Add one with **Model**, **Add limit…**, then enter its minimum or maximum.

| Type | Example |
|---|---|
| Emissions | Plant emissions at most 500 kt CO2 in 2035 |
| Technology share | Low-clinker cement at most 60% |
| Mix share | Biomass at most 30% of kiln heat |
| New construction | New furnaces at most 300 kt per year |
| Stock | CCS capacity at most 800 kt |
| Supply | Scrap available 700 kt per year |
| Retrofit | Kilns changed at most 200 kt per year |

A limit that cannot be met does not make the calculation fail. Divo reports which limits conflict and how large the gap is.

## Greenhouse gases other than CO2

A project counts CO2 only unless you choose otherwise. In the project branch, under **General**:

| Field | Choices |
|---|---|
| gas coverage | **CO2** (default), or **CO2e**: CH4, N2O, and process gases are counted too |
| GWP edition | **AR5** (default, the same as Indonesia's GHG inventory), AR4, or AR6 |
| gases for carbon price | **CO2**, or **CO2e** if the other gases also pay the carbon price |

While gas coverage is CO2, the screens and results are as before. After you choose CO2e:

- **Combustion.** Enter CH4 and N2O factors in the **Reference fuel** list (kg/TJ) or directly on a flow branch. A technology can use its own factor through **Add row**, for example because of its furnace type.
- **Process.** Add CH4, N2O, PFC, HFC, or SF6 to a technology through **Add row**, **Process gas**. The unit is mass of gas per unit of product.
- **Limits.** In the **Properties** of an emission limit, **Gases limited** chooses CO2 or CO2e.
- **Results.** Emission charts, reports, cost-benefit, and the abatement curve use CO2e, with a breakdown by gas. **Mass of non-CO2 gases** shows their mass in tonnes.

Built-in fuels already carry CH4 and N2O factors from IPCC 2006 Vol. 2 Ch. 2 Table 2.3, stationary combustion in manufacturing industries and construction. They are default factors for a fuel type, not for a particular furnace type; replace them if you have test results. An empty factor, for example on a fuel you added yourself, counts as zero, and the **Problems** list names the fuel.

Projects made before v1.2.1 keep their own fuel list, so they do not have these factors yet. To add them, open the **Reference fuel** list and apply the same set again, with **Use the Indonesia set (ESDM)…** or **Use the IPCC 2006 set…**. Numbers that you changed are not overwritten.

CH4 and N2O from biomass are still counted although its biogenic CO2 is kept apart. Carbon capture takes CO2 only. CH4 uses one GWP, that of non-fossil CH4 (AR5: 28), for both combustion and process. Scope 2 emission factors are used as you enter them.

## Costs and technology

These extra inputs are folded in each technology branch. All of them may stay empty; the results are then the same as without them.

| Input | Use |
|---|---|
| Installation and infrastructure investment | Break down the investment. The three parts are added together |
| Investment cost decline | Percent per year after the base year, for technologies that become cheaper |
| Construction time | Adds interest during construction. It does not delay the first year of operation |
| Fixed operating cost | Paid while the equipment stands, used or not. Enter it per capacity or as a percentage of the investment |
| Variable operating cost | Paid according to production |
| Dismantling cost, salvage value | Paid and received when the equipment retires |
| Availability factor | The part of the year in which the equipment can be used |
| Minimum load | The lowest production while the equipment stands |
| Efficiency | Replaces the energy use, for products in energy units such as steam |
| Performance decline | Extra energy use for every year of age |
| First available year | The first year in which the technology may be built |
| TRL | Readiness level 1 to 9. Only for filtering tables |

A minimum load can make other limits impossible to meet. Divo names it when that is the cause.

## Version history

Open **File**, **Version history…** One version is recorded automatically each time the project is saved, if its contents have changed. The last thirty automatic versions are kept; versions that you name are never removed automatically.

- **Compare** shows the data that were added, changed, and deleted.
- **Restore** returns the project to that version. You can undo this with Ctrl+Z.

What is stored is the data, scenarios, dashboard, and own variables. After restoring, recalculate the scenarios that are marked out of date.

## Import and export

**File**, **Export to Excel or CSV…** writes all project data. Change them in Excel, then use **Import from Excel or CSV…** to see the changes one by one before they are applied. Rows with errors are rejected with the reason; the other rows can still be applied.

**Results**, **Extract data…** takes inputs and results of several scenarios at once into one table.

Files can be written in Indonesian or English, see [language](#language). Divo reads both, whatever language the screen is in.

## Report

**Results**, **Create PDF and Word report…** Choose the title, language, scenarios, and sections. The report is made with the Microsoft Edge or Google Chrome that is already on your computer, without the internet.

If the project contains illustrative data, that mark is printed too.

## Language

Choose **ID** or **EN** at the top right. The screen changes at once; the project stays open and nothing that you entered is lost. The first time, Divo follows the language of Windows.

- Names, notes, and sources that you typed yourself are never translated.
- Files and reports can have a language of their own: **View**, **Colours, density, and numbers…**, **Language of files and reports**.
- The decimal mark follows the language, unless you choose one yourself in the same place.

## Appearance

The **View** menu holds the light and dark theme, the panels, and three choices of **Bar style**: a ribbon with large icons, icons on the left side, and classic tabs above the screen. **Colours, density, and numbers…** sets the accent colour and the row height.

Panels can be moved by dragging their title. When the Model panel is closed, the **Model** button at the left edge opens it again. **Reset panel layout** brings everything back.

## Your files and data

| Location | Contents |
|---|---|
| `Documents\Divo` | Projects that you save, unless you choose another folder |
| `.divo` in your user folder | Display settings, recovery copies, and the error log |

Divo does not send data anywhere and does not need the internet. Uninstalling the app does not delete your projects.

The web demo is different: its project exists only in that tab and is lost when the tab closes. Use the demo only for example data.

## Moving from v1.1

The v1.2 installer replaces v1.1 in the same folder. Your projects and settings are kept.

- **The results are the same.** A v1.1 project gives the same numbers in v1.2 as long as you do not use the new features.
- **The original file is copied.** The first time a v1.1 project is saved in v1.2, a copy of the original is made in the same folder. A file saved in v1.2 can no longer be opened in v1.1.
- **New projects use the Indonesia fuel set (ESDM).** Existing projects keep the set they have.

| What is new | Where |
|---|---|
| Greenhouse gases other than CO2 | [Greenhouse gases other than CO2](#greenhouse-gases-other-than-co2) |
| Four new industries and their technologies | [LCT](#lct) |
| Sensitivity test | [Sensitivity](#sensitivity) |
| Finance mode | [Finance](#finance) |

## Moving from v1.0

The v1.1 installer replaces v1.0 in the same folder. Your projects and settings are kept.

- **The results are the same.** A v1.0 project gives the same numbers in v1.1 as long as you have not filled in any of the new features. To prove it for your own project, run `divo-cli.cmd ulang project.divo` from the folder where Divo is installed.
- **The original file is copied.** The first time a v1.0 project is saved in v1.1, a copy of the original is made in the same folder. A file saved in v1.1 can no longer be opened in v1.0.
- **Old formulas still work.** For example, `growth 2%`.

| What is new | Where |
|---|---|
| Low-carbon technologies with sources | [LCT](#lct) |
| Grid, PPA, REC, rooftop solar, and own generation | [Energy supply](#energy-supply) |
| Asset age, early retirement, and life extension | [Stock](#stock) |
| Fixed costs, construction time, minimum load, and other inputs | [Costs and technology](#costs-and-technology) |
| What the solver decides | [Calculation](#calculation) |
| 39 formula functions | [Expression](expression-en.md) |
| Diagrams you can rearrange, plant drawings, and equipment balances | [Diagram](#diagram) |
| Two languages | [Language](#language) |

## Using it from Python

Everything that is calculated on the screen can be calculated with Python, with the same results. The codes in Python are Indonesian, in both languages.

```
import divo

project = divo.open_project(r"C:\Projects\plant.divo")
project.set(("Aliran", "Coal", "harga"), {2030: 6, 2050: 9}, "USD/GJ", scenario="Reference")
result, record = divo.calculate(project, "Reference")
print(result.series("emisi_total", "scope1"))
divo.save_project(project, r"C:\Projects\plant.divo", [record])
```

Close the project in the app before writing it from Python, so that one does not overwrite the other.

The desktop app brings its own Python. From the folder where Divo is installed:

```
python\python.exe my-script.py
python\python.exe -m divo --bahasa en hitung data.xlsx
```

`python\python.exe -m divo --bahasa en --help` shows all commands.

## Shortcuts

| Key | Use |
|---|---|
| F1 | Help for the open screen. In a cell that holds a function: the page of that function |
| Shift+F3 | Choose a function for this cell |
| F9 | Calculate scenarios whose data changed |
| Ctrl+S | Save |
| Ctrl+Z, Ctrl+Y | Undo, redo |
| Ctrl+H | Find and replace |
| Ctrl+F | Search branches in the tree |
| Ctrl+1 to 9 | Data, Diagram, Scenario, Stock, Calculation, Results, Dashboard, LCT, Finance |
| Arrows, Shift+arrows | In Diagram: move the selected boxes, a little or a lot |
| Ctrl+A, Esc | In Diagram: select all, clear the selection |
| F2, Delete | Edit, clear or delete |

## If something goes wrong

- **The Calculate button does nothing.** Open the Messages panel. Data marked Error have to be fixed first.
- **The results break a limit.** Open Calculation and read the message. Relax the limit it names, or add technology options.
- **A technology is never chosen.** Open Results, Technology choice. The reason is written there.
- **The app closed before you saved.** Open Divo again. The copy is offered on the start page.
- **The file has changed.** The same file was saved from another window since you opened it. Choose **Save as…** to keep both, or **Overwrite** to replace its contents with your work.
- **The file cannot be saved.** Close it in the other app first, or save in another folder.
- **The report cannot be created.** Install Microsoft Edge or Google Chrome.
- **A panel is missing.** Open View, then Reset panel layout.

The error log is `.divo\kesalahan.txt` in your user folder.
