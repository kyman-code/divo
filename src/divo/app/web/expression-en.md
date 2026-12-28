# Expression

Fill a cell with a formula, not just a number.

## I want to…

| I want to… | Write | Function |
|---|---|---|
| enter a constant yearly growth | `Growth(3%)` | [Growth](#growth) |
| change the growth rate in a given year | `Growth(3%, 2035, 1%)` | [Growth](#growth) |
| follow the growth of GDP | `GrowthAs([GDP])` | [GrowthAs](#growthas) |
| rise gradually to a target | `Interp(2030, 50, 2050, 80)` | [Interp](#interp) |
| change at once in a given year | `Step(2030, 50, 2040, 80)` | [Step](#step) |
| extend the trend of past data | `LinForecast(2018, 90, 2020, 96, 2023, 105)` | [LinForecast](#linforecast) |
| be 10% below the baseline | `BaselineValue * 0.9` | [BaselineValue](#baselinevalue) |
| fill the share left up to 100% | `Remainder(100)` | [Remainder](#remainder) |
| use different values before and after 2030 | `If(Year < 2030, 10, 20)` | [If](#if) |
| use a number from another branch | `[New kiln:Investment] * 0.9` | [Referring to other branches](#referring-to-other-branches) |
| convert units | `250 * ConvUnits(GWh, GJ)` | [ConvUnits](#convunits) |
| take a number from Excel | `Excel(data.xlsx, Sheet1!B2)` | [Excel](#excel) |
| hold a value between two bounds | `Constrain([GDP], 0, 150)` | [Constrain](#constrain) |

Click the fx button above the table to choose a function, fill in its arguments, and see the chart before saving. While you type, Divo suggests functions and branches; press Tab to accept one. Press F1 in a cell that holds a function to open the page of that function.

## Writing a formula

- Arithmetic: `+ - * / ^`, parentheses, and percent. `5%` equals 0.05.
- Comparison: `=  <>  <  >  <=  >=`, joined with And, Or, and Not.
- Decimals use a point and arguments are separated by commas: `Interp(2030, 50.5)`. If you separate arguments with semicolons, decimals may use a comma: `Interp(2030; 50,5)`.
- Year is the year being calculated. BaseYear, FirstScenarioYear, LastHistoricalYear, and EndYear can be used too.
- Upper and lower case are the same. The = sign in front is optional.
- `growth 2%` and formulas from Divo v1.0 still mean the same.

### The base-year value

In a scenario, Interp, Step, Smooth, Growth, and GrowthAs always start from the base-year value in Base data. You do not need to write it, and pairs for the base year or earlier are ignored. Historical years are always read from Base data.

In Base data there is no starting point yet, so the points are used as written. Growth, BaselineValue, and ScenarioValue can only be used in a scenario.

### Referring to other branches

Write the name of the branch, a colon, then the variable: `New kiln:Investment`. Divo adds square brackets and the unit: `[New kiln:Investment, USD/t]`.

- For an assumption, the name is enough: `[Carbon price]`.
- A variable with details is written with its details: `[New kiln:Use:Electricity]`.
- The name of a branch alone means the same variable in that branch.
- The unit after the comma can be changed; the value is converted.
- When a branch is renamed, the formula follows. A branch still used by a formula cannot be deleted.
- A formula that ends up reading itself is refused, and Divo names the chain of branches.

```coba
[New kiln:Investment] * 0.5
2025: 40 | 2026: 99 | 2030: 95 | 2040: 85 | 2050: 75
```

### The practice box

Every example has a Try button. The examples are calculated in a small separate practice project, so your own project does not change. The formula sits in the Policy scenario, with a base-year value of 40.

| In the practice project | Value |
|---|---|
| Practice, in the Reference scenario | 40 in 2025, rising in a straight line to 90 in 2050 |
| Its neighbor: Gas share | 35 |
| Its neighbor: Biomass share | 25 in 2025, rising in a straight line to 50 in 2050 |
| GDP | 100 in 2025, rising in a straight line to 200 in 2050 |
| Carbon price | 0 in 2025, rising in a straight line to 50 in 2050 |
| Output plant A | 30 |
| Output plant B | 70 in 2025, rising in a straight line to 120 in 2050 |
| Old data | 50 in 2020, 56 in 2022, 65 in 2025 |
| Investment of New kiln | 200 in 2025, falling in a straight line to 150 in 2050 |
| Price of Electricity | 80 in 2025, rising in a straight line to 130 in 2050 |

## Growth rates

- [Growth](#growth): Grows from the base-year value at a constant rate, or at a rate that changes in a given year.
- [GrowthAs](#growthas): Grows as fast as another variable, for example demand that follows GDP.

### Growth

The value grows every year from the base-year value at a constant percentage. The rate can change in a given year.

```
Growth(rate, start year, new rate, …)
```

```coba
Growth(3%)
2025: 40 | 2026: 41.2 | 2030: 46.371 | 2040: 62.3187 | 2050: 83.7511
```

```coba
Growth(3%, 2035, 1%)
2025: 40 | 2026: 41.2 | 2030: 46.371 | 2040: 55.4017 | 2050: 61.198
```

Common mistakes:

- Writing `Growth(3)`. That means 300% a year. Write `Growth(3%)`.
- Using it in Base data. There is no base year to start from there, so Divo refuses it. Enter the base year in Base data, then write Growth in a scenario.

### GrowthAs

Grows as fast as another variable. Useful for demand that follows GDP or population. With an elasticity of 0.8, a 1% rise in GDP raises the value by about 0.8%.

```
GrowthAs(branch and variable, elasticity)
```

```coba
GrowthAs([GDP])
2025: 40 | 2026: 41.6 | 2030: 48 | 2040: 64 | 2050: 80
```

```coba
GrowthAs([GDP], 0.8)
2025: 40 | 2026: 41.275 | 2030: 46.2812 | 2040: 58.2581 | 2050: 69.644
```

Common mistakes:

- Expecting the value to equal the reference. Only the growth is followed; the starting point is still this cell's base-year value.

## Time series

- [Interp](#interp): A straight line from the base-year value to the value you write for a given year.
- [Step](#step): Changes value at once in the year written, then stays until the next change.
- [Smooth](#smooth): A smooth curve through the points written. Needs at least three points.
- [Data](#data): Yearly data as it is. Years not written are zero.

### Interp

A straight line from the base-year value to the target you write, then from target to target. After the last year the value stays the same, or grows at the rate written at the end.

```
Interp(year, value, year, value, …, rate afterwards)
```

```coba
Interp(2030, 50, 2050, 80)
2025: 40 | 2026: 42 | 2030: 50 | 2040: 65 | 2050: 80
```

```coba
Interp(2030, 50, 2040, 60, 1%)
2025: 40 | 2026: 42 | 2030: 50 | 2040: 60 | 2050: 66.2773
```

Common mistakes:

- Writing the base-year value in a scenario. It is ignored, because Interp always starts from Base data.
- Writing `50%` in a cell whose unit is already %. Write just 50.
- Using it inside another formula without a starting point. Write `Interp(BaseYear, BaseYearValue, 2030, 50) * 2`.

### Step

The value changes at once in the year you write, then stays until the next change. Useful for a rule that takes effect in a given year.

```
Step(year, value, year, value, …)
```

```coba
Step(2030, 50, 2040, 80)
2025: 40 | 2026: 40 | 2030: 50 | 2040: 80 | 2050: 80
```

Common mistakes:

- Expecting a gradual rise. Use [Interp](#interp) for that.

### Smooth

A smooth curve through the points you write and the base-year value. With more than five points the curve comes close to them and does not always pass exactly through them. After the last point the value stays the same.

```
Smooth(year, value, year, value, …)
```

```coba
Smooth(2035, 65, 2050, 80)
2025: 40 | 2026: 43.04 | 2030: 54 | 2040: 73 | 2050: 80
```

Common mistakes:

- Using points that jump up and down. The curve can go above the highest value you wrote. Check the chart, or use [Interp](#interp).

### Data

Yearly data as it is. Years you do not write are zero, not a straight line.

```
Data(year, value, year, value, …)
```

```coba
Data(2030, 50, 2050, 80)
2025: 40 | 2026: 0 | 2030: 50 | 2040: 0 | 2050: 80
```

Common mistakes:

- Using it for targets. The years in between become zero. Use [Interp](#interp).

## Projection of past data

- [LinForecast](#linforecast): A straight trend line from past data.
- [ExpForecast](#expforecast): A trend that grows at a constant percentage, from past data.
- [LogisticForecast](#logisticforecast): An S-shaped trend from past data. Needs at least four points.

### LinForecast

Extends past data along a straight trend line. The line is a regression, so it does not always pass through the last point.

```
LinForecast(year, value, year, value, …)
```

```coba
LinForecast(2018, 90, 2020, 96, 2023, 105)
2025: 40 | 2026: 114 | 2030: 126 | 2040: 156 | 2050: 186
```

```coba
LinForecast([Old data])
2025: 40 | 2026: 68 | 2030: 80 | 2040: 110 | 2050: 140
```

Common mistakes:

- Expecting the line to start at the base-year value. If the past data differ from the base-year value, there is a jump in the first scenario year.

### ExpForecast

Extends past data with the constant percentage growth that fits the data best.

```
ExpForecast(year, value, year, value, …)
```

```coba
ExpForecast(2018, 90, 2020, 96, 2023, 105)
2025: 40 | 2026: 115.236 | 2030: 130.321 | 2040: 177.247 | 2050: 241.07
```

Common mistakes:

- Using it far ahead without looking at the result. Constant growth becomes very large in 25 years.
- Entering a zero. All values must be above zero.

### LogisticForecast

An S-shaped trend: slow, fast, then flat. Useful for a technology whose market saturates. The lower limit is the first value and the upper limit the last value.

```
LogisticForecast(year, value, …), at least four pairs
```

```coba
LogisticForecast(2010, 5, 2015, 15, 2020, 40, 2025, 60, 2030, 70)
2025: 40 | 2026: 62.8902 | 2030: 68.021 | 2040: 69.9326 | 2050: 69.9978
```

Common mistakes:

- Ending with a value that is not saturated yet. The result never passes the last value, so write the saturation level as the last pair.

## Other values

- [BaseYearValue](#baseyearvalue): The value in the base year, for this cell or another variable.
- [PrevYearValue](#prevyearvalue): The value of the previous year, for this cell or another variable.
- [Value](#value): The value of this cell or another variable in one given year.
- [BaselineValue](#baselinevalue): The value in the baseline, the scenario directly under Base data.
- [ScenarioValue](#scenariovalue): The value of this cell in another scenario.

### BaseYearValue

The value in the base year, for this cell or another variable.

```
BaseYearValue or BaseYearValue(branch and variable)
```

```coba
BaseYearValue * 1.5
2025: 40 | 2026: 60 | 2030: 60 | 2040: 60 | 2050: 60
```

```coba
40 * [GDP] / BaseYearValue([GDP])
2025: 40 | 2026: 41.6 | 2030: 48 | 2040: 64 | 2050: 80
```

Common mistakes:

- Using it before the base year is entered in Base data.

### PrevYearValue

The value of the previous year. Used for formulas that move from year to year.

```
PrevYearValue or PrevYearValue(branch and variable)
```

```coba
PrevYearValue * 1.02 + 0.5
2025: 40 | 2026: 41.3 | 2030: 46.7653 | 2040: 62.4814 | 2050: 81.6394
```

Common mistakes:

- Writing this cell's own name, for example `[Practice] * 1.02`. That is a circular reference; use PrevYearValue.

### Value

The value of a variable in one given year, the same in every year.

```
Value(branch and variable, year)
```

```coba
Value([GDP], 2030)
2025: 40 | 2026: 120 | 2030: 120 | 2040: 120 | 2050: 120
```

Common mistakes:

- Writing a year not yet calculated for this cell itself, for example `Value(2040)`. For the cell itself, use a past year.

### BaselineValue

The value of this cell in the baseline, the scenario directly under Base data. When the baseline changes, this formula changes with it.

```
BaselineValue or BaselineValue(branch and variable)
```

```coba
BaselineValue * 0.9
2025: 40 | 2026: 37.8 | 2030: 45 | 2040: 63 | 2050: 81
```

```coba
BaselineValue * Interp(BaseYear, 1, 2050, 0.8)
2025: 40 | 2026: 41.664 | 2030: 48 | 2040: 61.6 | 2050: 72
```

Common mistakes:

- Using it in the baseline itself or in Base data. There is no baseline to read there.

### ScenarioValue

The value of this cell in another scenario that you name.

```
ScenarioValue(scenario name, year)
```

```coba
ScenarioValue(Reference)
2025: 40 | 2026: 42 | 2030: 50 | 2040: 70 | 2050: 90
```

```coba
ScenarioValue(Reference, 2030)
2025: 40 | 2026: 50 | 2030: 50 | 2040: 50 | 2050: 50
```

Common mistakes:

- Letting two scenarios read each other. Divo refuses this as a circular reference.

## Between branches

- [Remainder](#remainder): What is left so that this cell and its neighbors add up to the total.
- [Sum](#sum): The sum of all neighbors, or the sum of a variable since the base year.
- [Share](#share): The share of a variable in its total together with its neighbors, in percent.
- [Parent](#parent): The value in the parent branch, for example the price in the flow of a supplier.

### Remainder

What is left so that this cell and all its neighbors add up to exactly the total. Useful for shares that must add up to 100%.

```
Remainder(total)
```

```coba
Remainder(100)
2025: 40 | 2026: 39 | 2030: 35 | 2040: 25 | 2050: 15
```

Common mistakes:

- Using it in two neighboring cells. One is enough; fill in the others as usual.
- Forgetting that the remainder can be negative when the neighbors already exceed the total. Check the chart.

### Sum

Without arguments: the sum of all neighbors of this cell. With a reference: the running total of a variable over the years, from the base year to the year being calculated.

```
Sum or Sum(branch and variable, first year, last year)
```

```coba
Sum
2025: 40 | 2026: 61 | 2030: 65 | 2040: 75 | 2050: 85
```

```coba
Sum([GDP])
2025: 40 | 2026: 204 | 2030: 660 | 2040: 2080 | 2050: 3900
```

```coba
Sum([GDP], 2030)
2025: 40 | 2026: 660 | 2030: 660 | 2040: 660 | 2050: 660
```

Common mistakes:

- Writing `Sum(10, 20)`. Use the + sign to add numbers.

### Share

The share of a variable, in percent, of its total together with all its neighbors.

```
Share(branch and variable)
```

```coba
Share([Output plant A])
2025: 40 | 2026: 29.4118 | 2030: 27.2727 | 2040: 23.0769 | 2050: 20
```

Common mistakes:

- Taking the share of a cell in the same group as this one. That is circular, so Divo refuses it.

### Parent

The value in the parent branch. The parent of a supplier, a limit, or a technology is its flow; the parent of anything else is the project. This example uses the price of the Solar contract, whose parent is Electricity.

```
Parent or Parent(variable)
```

```coba pemasok
Parent * 0.9
2025: 60 | 2026: 73.8 | 2030: 81 | 2040: 99 | 2050: 117
```

Common mistakes:

- Using it for a variable the parent does not have. Write the variable in the parentheses, or use a full reference.

## Logic

- [If](#if): Chooses a value by a condition.
- [And](#and): True when all conditions are true.
- [Or](#or): True when one of the conditions is true.
- [Not](#not): Reverses a condition.
- [Between](#between): True when a number is between two bounds.
- [Choose](#choose): Takes the n-th value from a list.
- [Lookup](#lookup): Reads a table: a value that depends on another variable.

### If

Chooses a value by a condition. It can hold several conditions; the first one that is true is used.

```
If(condition, value if true, value if false)
```

```coba
If(Year < 2030, 10, 20)
2025: 40 | 2026: 10 | 2030: 20 | 2040: 20 | 2050: 20
```

```coba
If(Year < 2030, 10, Year < 2040, 15, 20)
2025: 40 | 2026: 10 | 2030: 15 | 2040: 20 | 2050: 20
```

Common mistakes:

- Forgetting the last value, used when no condition is true.

### And

True (1) when all conditions are true, otherwise 0. Used inside If. It can also be written between two conditions.

```
And(condition, condition, …) or condition And condition
```

```coba
If(And(Year >= 2030, Year < 2040), 1, 0)
2025: 40 | 2026: 0 | 2030: 1 | 2040: 0 | 2050: 0
```

```coba
If(Year >= 2030 And Year < 2040, 1, 0)
2025: 40 | 2026: 0 | 2030: 1 | 2040: 0 | 2050: 0
```

Common mistakes:

- Writing `2030 <= Year < 2040`. Write two conditions and join them with And.

### Or

True (1) when at least one condition is true, otherwise 0.

```
Or(condition, condition, …) or condition Or condition
```

```coba
If(Or(Year < 2030, Year >= 2045), 1, 0)
2025: 40 | 2026: 1 | 2030: 0 | 2040: 0 | 2050: 1
```

Common mistakes:

- Writing `Year = 2030 Or 2035`. Write each condition in full: `Year = 2030 Or Year = 2035`.

### Not

Reverses a condition: true becomes 0, false becomes 1.

```
Not(condition)
```

```coba
If(Not(Year < 2030), 1, 0)
2025: 40 | 2026: 0 | 2030: 1 | 2040: 1 | 2050: 1
```

Common mistakes:

- Using it when the condition can be written directly. `Year >= 2030` is the same as the example above.

### Between

True (1) when a number is between two bounds. Both bounds are included.

```
Between(number, lower bound, upper bound)
```

```coba
If(Between(Year, 2030, 2040), 1, 0)
2025: 40 | 2026: 0 | 2030: 1 | 2040: 1 | 2050: 0
```

Common mistakes:

- Swapping the bounds. The lower bound comes first.

### Choose

Takes the n-th value from a list. Useful for choosing a policy level from one assumption.

```
Choose(position, value 1, value 2, …)
```

```coba
Choose(2, 10, 20, 30)
2025: 40 | 2026: 20 | 2030: 20 | 2040: 20 | 2050: 20
```

Common mistakes:

- Starting at position 0. The first position is 1. A position beyond the list uses the last value.

### Lookup

Reads a table: the result depends on the value of another variable, not on the year. Linear takes a straight line between two points; Step uses the last point passed.

```
Lookup(Linear or Step, number, when it is, the result, …)
```

```coba
Lookup(Linear, [GDP], 100, 10, 200, 20)
2025: 40 | 2026: 10.4 | 2030: 12 | 2040: 16 | 2050: 20
```

```coba
Lookup(Step, [GDP], 100, 10, 150, 20)
2025: 40 | 2026: 10 | 2030: 10 | 2040: 20 | 2050: 20
```

Common mistakes:

- Writing the table out of order. The lookup numbers must go from small to large.

## Arithmetic

- [Min](#min): The smallest number.
- [Max](#max): The largest number.
- [Constrain](#constrain): Holds a number between two bounds.
- [Abs](#abs): The number without its minus sign.
- [Round](#round): Rounds to a whole number, or to the power of ten you choose.
- [Floor](#floor): Rounds down.
- [Ceil](#ceil): Rounds up.
- [Int](#int): Drops the decimals.
- [Sqrt](#sqrt): The square root.
- [Ln](#ln): The natural logarithm.
- [Log](#log): The base-10 logarithm.
- [Exp](#exp): The number e raised to a power.

### Min

The smallest of its arguments. Used to set an upper limit.

```
Min(number, number, …)
```

```coba
Min([GDP], 150)
2025: 40 | 2026: 104 | 2030: 120 | 2040: 150 | 2050: 150
```

Common mistakes:

- Confusing it with Max. Use Min for an upper limit and Max for a lower limit.

### Max

The largest of its arguments. Used to set a lower limit.

```
Max(number, number, …)
```

```coba
Max([GDP], 150)
2025: 40 | 2026: 150 | 2030: 150 | 2040: 160 | 2050: 200
```

Common mistakes:

- Confusing it with Min. Use Max for a lower limit.

### Constrain

Holds a number between two bounds. With one bound only, the number is held between minus that bound and that bound.

```
Constrain(number, lower bound, upper bound)
```

```coba
Constrain([GDP], 0, 150)
2025: 40 | 2026: 104 | 2030: 120 | 2040: 150 | 2050: 150
```

Common mistakes:

- Using it to hide wrong data. Correct the data first.

### Abs

The number without its minus sign.

```
Abs(number)
```

```coba
Abs([Carbon price] - 30)
2025: 40 | 2026: 28 | 2030: 20 | 2040: 0 | 2050: 20
```

Common mistakes:

- Using it on a negative cost. A saving would become a cost.

### Round

Rounds a number. The second argument is a power of ten: -2 means two decimals, 3 means thousands. Without it the number is rounded to a whole number; a number exactly halfway goes to the even one.

```
Round(number, power of ten)
```

```coba
Round([GDP] / 7, -1)
2025: 40 | 2026: 14.9 | 2030: 17.1 | 2040: 22.9 | 2050: 28.6
```

```coba
Round([GDP], 1)
2025: 40 | 2026: 100 | 2030: 120 | 2040: 160 | 2050: 200
```

Common mistakes:

- Writing 2 for two decimals, as in Excel. Here the sign is reversed: write -2.

### Floor

Rounds down.

```
Floor(number)
```

```coba
Floor([GDP] / 30)
2025: 40 | 2026: 3 | 2030: 4 | 2040: 5 | 2050: 6
```

Common mistakes:

- Using it to drop the decimals of a negative number. `Floor(-2.2)` gives -3; use [Int](#int).

### Ceil

Rounds up. Useful for a number of units that must be whole.

```
Ceil(number)
```

```coba
Ceil([GDP] / 30)
2025: 40 | 2026: 4 | 2030: 4 | 2040: 6 | 2050: 7
```

Common mistakes:

- Rounding too early. Round the final result, not every step.

### Int

Drops the decimals, toward zero.

```
Int(number)
```

```coba
Int([GDP] / 30)
2025: 40 | 2026: 3 | 2030: 4 | 2040: 5 | 2050: 6
```

Common mistakes:

- Expecting Int to round to the nearest number. Use [Round](#round) for that.

### Sqrt

The square root.

```
Sqrt(number)
```

```coba
10 * Sqrt([GDP] / 100)
2025: 40 | 2026: 10.198 | 2030: 10.9545 | 2040: 12.6491 | 2050: 14.1421
```

Common mistakes:

- Giving it a negative number. There is no result, so Divo refuses it.

### Ln

The natural logarithm, the opposite of Exp.

```
Ln(number)
```

```coba
100 * Ln([GDP] / 100)
2025: 40 | 2026: 3.92207 | 2030: 18.2322 | 2040: 47.0004 | 2050: 69.3147
```

Common mistakes:

- Confusing it with [Log](#log), which has base 10.

### Log

The base-10 logarithm.

```
Log(number)
```

```coba
Log([GDP])
2025: 40 | 2026: 2.01703 | 2030: 2.07918 | 2040: 2.20412 | 2050: 2.30103
```

Common mistakes:

- Confusing it with [Ln](#ln). In programming languages, log often means the natural logarithm.

### Exp

The number e (2.718…) raised to a power. Used for continuous growth or decay.

```
Exp(number)
```

```coba
40 * Exp(-0.05 * (Year - BaseYear))
2025: 40 | 2026: 38.0492 | 2030: 31.152 | 2040: 18.8947 | 2050: 11.4602
```

Common mistakes:

- Entering a large number. `Exp(1000)` is too large to calculate.

## Units and files

- [ConvUnits](#convunits): The factor that converts one unit to another.
- [Excel](#excel): Reads one cell from an Excel file. Divo keeps a copy in the project.

### ConvUnits

The factor that converts one unit to another. Currencies use the exchange rates of the project.

```
ConvUnits(from unit, to unit)
```

```coba
250 * ConvUnits(GWh, GJ)
2025: 40 | 2026: 900000 | 2030: 900000 | 2040: 900000 | 2050: 900000
```

Common mistakes:

- Converting the unit of a reference with ConvUnits when it can be done directly: `[New kiln:Investment, USD/kg]`.

### Excel

Reads one cell from an Excel file. Divo keeps a copy of the value in the project, so the project can still be calculated on another laptop. Interp, Step, Smooth, Data, and the trend functions can also read their years and values from an Excel range.

```
Excel(file name, cell)
```

```coba
Excel(data.xlsx, Sheet1!B2)
2025: 40 | 2026: 50 | 2030: 50 | 2040: 50 | 2050: 50
```

```coba
Interp(data.xlsx, Sheet1!A2:B4)
2025: 40 | 2026: 42 | 2030: 50 | 2040: 65 | 2050: 80
```

Common mistakes:

- Expecting the value to change by itself. After changing the Excel file, choose File, then Update from Excel.
- Keeping the file in another folder. A bare file name is looked up in the project folder; for another folder, write the full path.
