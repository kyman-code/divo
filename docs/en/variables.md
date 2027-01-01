# Variables

Every number that can be entered, grouped by its place in the model tree. The Unit column shows the kind of unit; the exact unit is chosen in the project.

"Base" means that it can only be entered in Base data and is the same in every scenario.

<!-- tabel:variabel -->

### Project

| Variable | Unit | Default | Meaning |
|---|---|---|---|
| **Carbon price** | currency per CO2 | 0 | Carbon price or tax. |
| **Carbon price on Scope 2** | – | `no` | Whether CO2 from grid electricity also pays the carbon price. Options: `yes`, `no`. |
| **Scope 2 basis for the carbon price** | – | `location` | location = uses the grid emission factor; market = uses contract emission factors, so RECs reduce the cost too. Options: `location`, `market`. |
| **Social discount rate** | – | 5% | Discount rate for reporting programme costs. |
| **Gas coverage** (Base) | – | `CO2` | Which greenhouse gases are counted. CO2e adds CH4, N2O, and process gases, converted to CO2 equivalent. Options: `CO2`, `CO2e`. |
| **GWP edition** (Base) | – | `AR5` | IPCC edition for global warming potentials. AR5 matches Indonesia's GHG inventory. Options: `AR4`, `AR5`, `AR6`. |
| **Gases for carbon price** | – | `CO2` | CO2: the carbon price applies to CO2 only. CO2e: other gases are charged too. Options: `CO2`, `CO2e`. |
| **Scope 1 emission statistic** (Base) | CO2 | empty | Base year emissions according to official records, for calibration. Not part of the calculation. |
| **Scope 2 emission statistic** (Base) | CO2 | empty | Base year electricity emissions according to official records, for calibration. Not part of the calculation. |

### Assumption

| Variable | Unit | Default | Meaning |
|---|---|---|---|
| **Value** | free | empty | A number used by many data items through formulas. Its unit is only a note. |

### Flow

| Variable | Unit | Default | Meaning |
|---|---|---|---|
| **Demand** | flow unit | 0 | Final demand per year. |
| **Price** | currency per flow unit | empty | Purchase price from outside. Empty means it cannot be bought. |
| **Energy tax** | currency per flow unit | 0 | Tax per unit purchased. |
| **Heating value** (Base) | energy per mass | empty | Net heating value, for converting tonnes into energy. |
| **Fossil emission factor** | CO2 per flow unit | 0 | Fossil CO2 per unit burned. |
| **Biogenic emission factor** | CO2 per flow unit | 0 | Biogenic CO2 per unit burned. |
| **Scope 2 emission factor** | CO2 per flow unit | 0 | CO2 per unit purchased, for grid electricity. |
| **Market-based Scope 2 emission factor** | CO2 per flow unit | empty | CO2 per unit purchased according to its contract (market-based). Empty means equal to the Scope 2 emission factor. |
| **CH4 emission factor** | kg CH4 per flow unit | 0 | CH4 per unit burned. Used only when gas coverage is CO2e. |
| **N2O emission factor** | kg N2O per flow unit | 0 | N2O per unit burned. Used only when gas coverage is CO2e. |
| **Demand charge** | currency per MW | 0 | Cost per MW of connected power per year. A tariff per kVA per month can be entered as it is, for example Rp/kVA/month. |
| **Connected power** | MW | 0 | Power that is paid for even when use is lower. Above it, power follows purchases. |
| **Power limit** | MW | empty | The largest connected power. Empty means no limit. |
| **Load factor** | – | 100% | Average use divided by connected power. If the power is in kVA, multiply by the power factor as well. |
| **Delivery rate** | – | 100% | The part of production that reaches the user. |
| **Share** | – | empty | Accounting: the share of each supplier. They add up to 100%; one supplier may be 'remainder'. |
| **Use statistic** (Base) | flow unit | empty | Base year purchases according to official records, for calibration. Not part of the calculation. |
| **Calibration factor** (Base) | – | 100% | Multiplies the use of this flow in all technologies, so that the base year matches the statistics. |

### Technology

| Variable | Unit | Default | Meaning |
|---|---|---|---|
| **Output** | flow unit per main product | empty | Output per unit of the main product. The main product itself is 1. |
| **Use** | flow unit per main product | empty | Energy or material use per unit of the main product. |
| **Feedstock portion** | – | 0% | The part that is not burned, so it produces no CO2. |
| **Efficiency** | – | empty | An alternative to energy use: energy out divided by energy in. Divo calculates the use. Fill in only one of the two. |
| **Performance decline** | – | 0% | Extra energy use for every year of age, since construction or retrofit. |
| **Mix requirement** | mix heat per main product | empty | A requirement that several fuels may meet. |
| **Mix option** | flow unit per mix heat | empty | The fuels that may be used. 100% means the same efficiency. |
| **Mix share** | – | empty | Accounting: the share of each fuel in the mix. |
| **Process CO2** | CO2 per main product | 0 | CO2 that does not come from combustion, for example calcination. |
| **Capture rate** | – | 0% | The part of CO2 that is captured. |
| **CH4 combustion factor** | kg CH4 per flow unit | empty | Replaces that fuel's CH4 factor for this technology only, for example because of its furnace type. |
| **N2O combustion factor** | kg N2O per flow unit | empty | Replaces that fuel's N2O factor for this technology only. |
| **Process gas** | kg gas per main product | empty | Greenhouse gases from the process rather than combustion, for example N2O from nitric acid or PFC from aluminium smelting. Not captured. |
| **Investment** | currency per capacity | 0 | Investment per unit of annual capacity. If installation and infrastructure are entered separately, enter only the equipment here. |
| **Installation investment** | currency per capacity | 0 | Installation cost, added to the investment. |
| **Infrastructure investment** | currency per capacity | 0 | Cost of supporting infrastructure, such as a substation or pipeline. Added to the investment. |
| **Investment cost decline** | – | 0% | Yearly decline of the investment after the base year, by installation year. Applies to all three parts of the investment. |
| **Construction time** | year | 0 | Time needed for construction. Adds interest during construction; it does not delay the first year of operation. |
| **Investment subsidy** | – | 0% | The part of the investment paid by a subsidy. |
| **Foreign currency share** | – | 0% | Share of the investment cost paid at foreign prices. Set to 100% when a price from the LCT pack is used. Used by the exchange-rate test on the Sensitivity screen. |
| **Operating cost** | currency per main product | 0 | Variable operating cost excluding energy and materials. Paid according to production. |
| **Fixed operating cost** | currency per capacity | 0 | Paid every year while the equipment stands, used or not. It can be a reason for early retirement. |
| **Fixed operating cost as a share of investment** | – | 0% | Like the fixed operating cost, but entered as a percentage of the investment per year. If both are filled in, they are added together. |
| **Operating subsidy** | – | 0% | The part of the operating cost paid by a subsidy. |
| **Operating rate** | main product per capacity | 100% | The highest use of capacity within a year. |
| **Availability factor** | – | 100% | The part of the year in which the equipment can be used; the rest is maintenance. Multiplies the operating rate. |
| **Minimum load** | – | 0% | The lowest production while the equipment stands, as a percentage of capacity. |
| **Operational savings** | – | 0% | Energy saved by better operation. |
| **Discount rate** | – | 10% | Cost of capital of this technology: the return that investors ask for. Used to calculate the annualized investment. |
| **Lifetime** (Base) | year | 20 | Service life, in years. |
| **Initial capacity** (Base) | capacity | empty | Stock in the base year by installation year. Detail = installation year. |
| **May be built** (Base) | – | `yes` | Whether new capacity may be built. Options: `yes`, `no`. |
| **First available year** | number | empty | The first year in which this technology may be built. Empty means it is already available. |
| **TRL** (Base) | number | empty | Technology readiness level, 1 to 9. Only for filtering tables; it is not used in the calculation. |
| **Retirement method** (Base) | – | `lifetime` | lifetime = whole until the lifetime ends; even = 1/lifetime each year; weibull = gradual. Options: `lifetime`, `even`, `weibull`. |
| **Replacement method** | – | `natural` | natural = wait for the end of life; early = may be retired early; extend = life may be extended at a cost. Options: `natural`, `early`, `extend`. |
| **Extension cost** | currency per capacity | 0 | Cost of extending the life, incurred once at the end of life and annualized over the extension period. |
| **Extension period** | year | 10 | Extra life after the extension. Each piece of equipment can be extended only once. |
| **Dismantling cost** | currency per capacity | 0 | Paid when the equipment retires. |
| **Salvage value** | currency per capacity | 0 | Received when the equipment retires, for example from selling scrap. |
| **Weibull shape** (Base) | number | 3 | The shape of the Weibull retirement curve. |
| **Retrofit cost** | currency per capacity | empty | The cost of changing the original technology (Detail) into this technology. |
| **Retrofit subsidy** | – | 0% | The part of the retrofit cost paid by a subsidy. |
| **Retrofit payment period** (Base) | year | empty | Empty means the lifetime of this technology. |
| **Construction plan** | capacity | 0 | Accounting: new capacity in certain years. Any shortage is built automatically. |
| **Retrofit plan** | capacity | empty | Accounting: capacity of the original technology (Detail) that is changed in certain years. |
| **Early retirement plan** | capacity | 0 | Accounting: capacity retired early in a given year. The oldest goes first. |
| **Extension plan** | capacity | 0 | Accounting: capacity at the end of its life that is extended in a given year. |
| **Maximum capacity** | capacity | empty | The largest installed capacity, for example because of land or permits. Empty means no limit. |
| **Available area** | area | empty | Usable roof or land area. Divided by the area requirement, it gives the maximum capacity. |
| **Area requirement** | area per capacity | empty | Area needed per unit of capacity, for example m2/kW for solar. |
| **Maximum share of supply** | – | empty | The largest share of the supply of the flow it produces, for example how much solar electricity can be absorbed. |

### Limit

| Variable | Unit | Default | Meaning |
|---|---|---|---|
| **Minimum** | depends on the limit | empty | Lower limit. Empty means there is none. |
| **Maximum** | depends on the limit | empty | Upper limit. Empty means there is none. An emission limit may be negative. |
| **Minimum rate** | – | empty | The lowest growth of new capacity compared with the previous year. |
| **Maximum rate** | – | empty | The highest growth of new capacity compared with the previous year. |
| **Rate basis** | depends on the limit | 0 | The smallest new capacity used as the basis for the rate. |

### Supplier

| Variable | Unit | Default | Meaning |
|---|---|---|---|
| **Price** | currency per flow unit | empty | Purchase price per unit. Empty means this supplier is not used yet. For RECs, the price per MWh covered. |
| **Energy tax** | currency per flow unit | 0 | Tax per unit purchased. |
| **Scope 2 emission factor** | CO2 per flow unit | empty | CO2 per unit according to the grid it flows through (location-based). Empty means equal to its flow. |
| **Market-based Scope 2 emission factor** | CO2 per flow unit | empty | CO2 per unit according to its contract (market-based). Empty means equal to the location-based factor. |
| **Minimum volume** | flow unit | empty | Volume that must be purchased each year during the contract. |
| **Maximum volume** | flow unit | empty | The largest volume per year. Empty means no limit. |
| **Start year** | number | empty | First year it can be purchased. Empty means from the base year. |
| **End year** | number | empty | Last year it can be purchased. Empty means until the end year. |
| **Demand charge** | currency per MW | 0 | Cost per MW of connected power per year. A tariff per kVA per month can be entered as it is, for example Rp/kVA/month. |
| **Connected power** | MW | 0 | Power that is paid for even when use is lower. Above it, power follows purchases. |
| **Power limit** | MW | empty | The largest connected power. Empty means no limit. |
| **Load factor** | – | 100% | Average use divided by connected power. If the power is in kVA, multiply by the power factor as well. |
| **Purchase plan** | flow unit | 0 | Accounting: electricity covered by this REC per year, at most equal to purchases. |

<!-- akhir -->

## Types of limit

<!-- tabel:batas -->

| Type | What it limits | Inputs |
|---|---|---|
| **Technology share** | The share of one or several technologies in the supply of a flow. | minimum, maximum |
| **Mix share** | The share of one fuel in the mix of a technology. | minimum, maximum |
| **New construction** | New capacity per year. | minimum, maximum, minimum rate, maximum rate, rate basis |
| **Stock** | Installed capacity. | minimum, maximum |
| **Supply** | The maximum limits purchases; the minimum requires use. | minimum, maximum |
| **Emissions** | Net CO2 of the whole model, or of certain processes. | maximum |
| **Carbon budget** | Net CO2 added up over several years. Only whole-period optimization uses it. | maximum |
| **Retrofit** | Capacity retrofitted per year. Technology is entered as original; target. | maximum |

<!-- akhir -->

## Types of supplier

<!-- tabel:pemasok -->

| Type | Meaning |
|---|---|
| **Purchases** | Purchased from outside without a volume commitment, such as a second fuel supplier or another tariff class. |
| **Contract** | A purchase with a contract period and minimum and maximum volumes, such as a PPA. |
| **REC** | Renewable energy certificate. Only reduces market-based Scope 2, adds no electricity. |

<!-- akhir -->
