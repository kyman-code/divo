# Divo tutorial

About an hour and a half. Every step works in the app and in the web demo, except those that save files. The numbers in the examples are illustrative.

## Finding your way around

In this step you open an example, calculate it, and see your first results.

1. Open the **File** menu and choose **Cement example**.
2. Look at the tree in the **Model** panel on the left. It holds products, processes and technologies, energy, materials, and limits.
3. Click **Efficient kiln** under Processes and technologies. Its data appear in the middle.
4. Open **Diagram** to see the process chain. Click one of the boxes to return to its data.
5. Press the **Calculate** button at the top, or F9.
6. Open **Results**. In the row of options above the chart, the first list (**Show**) says **Net Scope 1 CO2 emissions**. In the second list (**Split by**) choose **Scenario**.

> What you should see: in 2050 the Reference scenario emits 925.5 kt CO2, while Carbon price only is down to 75.0 kt CO2. The message "Scenarios to check: 1" is expected: the scenario Target too strict was made impossible on purpose, so that you can read its explanation under Calculation.

You can move a panel by dragging its title. If the layout gets messy, open **View**, then **Reset panel layout**.

## Changing one number

Now see what happens if the carbon price does not rise as high as planned.

1. In the tree, open **Key assumptions** and click **Indonesian carbon price**.
2. Make sure the **Scenario** choice at the top is **Base data**, because this number is entered there.
3. Click the cell in the **2050** column, type `60`, and press Enter. The years between 2030 and 2050 are calculated along a straight line.
4. Press F9. Only the scenarios that use the carbon price are recalculated.
5. Open **Results** again.

> What you should see: the 2050 emissions of Carbon price only become 883.7 kt CO2. At a price of 60 USD per tonne, CCS is no longer chosen.

6. Press Ctrl+Z to bring back the number 110. Every change can be undone.

## Creating a scenario

A scenario stores only what differs from its parent. Everything else follows.

1. Open the **Scenario** menu and choose **Add scenario…**
2. Enter the name `Expensive coal`, choose the parent **Reference** and the mode **Cost optimization**, then press **Add**.
3. In the tree, open **Energy supply** and click **Coal**.
4. In the **Price** row, enter `12` in the **2050** column. Scroll the table to the right if you cannot see that column yet. It turns yellow because it differs from Reference.
5. Press F9.
6. Open **Scenario** and click the row Expensive coal. The lower part shows the data that differ from Reference.

> What you should see: the 2050 emissions of Expensive coal are 883.7 kt CO2, down from 925.5 in Reference, because the plant uses less clinker.

Two scenarios can be combined with **Scenario**, then **Combine scenarios…**. This example already contains one: Carbon price.

## Deciding for yourself with accounting

In optimization mode the solver finds the cheapest combination. In accounting mode you set the shares.

1. In the **Scenario** choice at the top, choose **Analyst's plan**. Its mode is already accounting.
2. In the tree, open **Intermediate products** and click **Clinker**.
3. Find the row **Share: Kiln with CCS**. Enter `80` in the **2050** column. Efficient kiln says "remainder", so it adjusts itself.
4. Press F9, then open **Results**.

> What you should see: the 2050 Scope 1 emissions of Analyst's plan fall from 409.8 to 150.4 kt CO2.

Optimization results can also be a starting point: choose an optimization scenario, then **Scenario**, **Copy results into accounting…**

## Reading the reasons behind the results

1. Open **Results**, then **Technology choice**. Choose the product **Clinker**, the scenario **Carbon price only**, and the year **2050**. The table explains why each kiln is used or not, and what it costs per tonne.
2. Open **Abatement curve**, and choose the scenario **Reference** and the year **2050**. The width of a bar is its emission reduction potential, the height is its cost per tonne.
3. Open **Cost-benefit** with **Reference** as the reference scenario.
4. Open **Sankey** to see the energy flows of one year. Slide the year.

> What you should see: in the abatement curve, Kiln with CCS costs 51.3 USD per tonne of CO2. That is why CCS is chosen at a carbon price of 110 but not at 60: the solver uses the company's discount rate of 10%, not 5%, so its threshold is higher.

## Applying a low-carbon technology

Divo comes with a collection of low-carbon technologies (LCT) with their costs, performance, and sources. In this step you fit one of them to a kiln.

1. Open **LCT**, search for `Kiln shell insulation`, and click its row. The panel on the right shows its numbers and their sources.
2. Press **Apply to model…** Under **Fitted to**, choose **Efficient kiln**.
3. Check the original and the converted numbers, then press **Apply**. The new technology appears in the tree.
4. Press F9, then open **Results** and choose **Chart**.

> What you should see: the 2050 emissions of Reference fall from 925.5 to 897.1 kt CO2, because the insulated kiln uses less coal.

5. Press Ctrl+Z to remove the technology again, so that the numbers in the next steps match.

Prices in the pack come from the United States and Europe. Before you use them for a decision, adjust the location factor under **Key assumptions**.

## Checking the plant drawing

1. Choose the scenario **Reference**, and press F9 if its results are not up to date.
2. Open **Diagram** and choose **PFD**. This example already contains a drawing of a cement plant.
3. Choose the year 2050 and click the kiln. The panel on the right shows its results and its balance.

> What you should see: 216.1 t/hour of mass enters the kiln and 217.8 t/hour leaves it. The difference is below 1%, so its state is **Balanced**.

4. Click an empty spot and change **Acceptable difference (%)** to `0.5`. The kiln and the preheater turn red because their difference is now outside the limit. Press Ctrl+Z.
5. Drag the kiln somewhere else. Its lines follow, and **Auto-arrange** restores the layout.

The drawing never changes the optimization results.

## Dashboard and report

1. In **Results**, set up a chart that you need, then press **To dashboard**. Give it a title and choose its width.
2. Repeat this for two or three other views, for example the abatement curve and the Sankey diagram.
3. Open **Dashboard**. Drag the title of a picture to arrange it, drag the bottom right corner to resize it.
4. Open the **Results** menu and choose **Extract data…** to take the raw numbers of several variables and scenarios at once.
5. In the desktop app, open the **Results** menu and choose **Create PDF and Word report…**

## Saving and version history

The steps that save files exist only in the desktop app. You can try the version history in the demo, but it is lost when the tab closes.

1. Press Ctrl+S and choose where to save. One project is one `.divo` file with its data, scenarios, results, dashboard, and versions.
2. Open **File** and choose **Version history…**
3. Enter a name, for example `Before the meeting`, then press **Save current version**.
4. Close the box, change any number, then open **Version history…** again. The lower part shows what has changed since that version.
5. Press **Restore** on that version. If that was a mistake, press Ctrl+Z.

## Optimizing supply and demand

The third example is a food plant that chooses its sources of electricity and steam together with its process technologies. Save your work first if you need it.

1. Open the **File** menu, choose **Supply and demand example**, then press F9.
2. Open **Results** and choose **Chart**. Under **Show** choose **Net Scope 1 CO2 emissions**, and under **Split by** choose **Scenario**.

> What you should see: 2050 emissions of 16.08 kt CO2 in Demand only and 2.13 in Supply only. When both are optimized together, emissions are zero.

3. Under **Show** choose **Purchases by supplier**, then choose the scenario **Supply and demand**. In 2050 the plant buys 22.49 GWh of grid electricity and the same amount of REC.
4. In the tree, open **Energy supply**, **Electricity**, then click **REC**. With the scenario **Base data**, change its price from 3 to `40`, then press F9.

> What you should see: purchases of grid electricity and REC in 2050 drop to zero. Without cheap REC, grid electricity is exposed to the carbon price, so other sources cost less.

5. Open **Diagram** and choose **RES** to see the energy routes. Press Ctrl+Z to restore the price of REC.

## Building your own model: data

Now from a blank page: a brick factory with two furnace options. The numbers were chosen so that you can check them with a calculator. Leave the default units as they are; `thousand USD/TJ` equals USD/GJ, and `TJ/kt` equals GJ/t.

1. Open **File** and choose **New project…** Enter the name `Brick factory`, base year `2025`, end year `2050`, then press **Create**. The list of steps on the screen guides the order.
2. Open **Model**, **Add product…** Enter the name `Brick` and the unit `kt`. In the **Demand** row enter `100` in the 2025 column and `150` in the 2050 column.
3. Open **Model**, **Add energy…** Choose the reference fuel **Bituminous coal** and change the name to `Coal`. Its emission factor is filled in for you. In the **Price** row enter `4` in the Value column.
4. Open **Model**, **Add technology…** Enter the name `Old furnace`, the process `Firing`, and the main product **Brick**.
5. Press **Add row**, choose **Energy or material use**, **Coal**. Enter the value `3`. In the **Investment** row enter `50`.
6. Press **Add row** again, choose **Existing capacity**, installation year `2015`. Enter the value `100`. The default lifetime is 20 years, so this furnace is gone before 2035.
7. Add a second technology, `Efficient furnace`, in the same process. Coal use `2`, investment `100`, no existing capacity.

> The Messages panel below marks data that still use a default value with "Check". That does not stop the calculation. What is marked "Error" has to be fixed first.

## Building your own model: results

1. Press F9, then open **Results**.

> What you should see: emissions of 28.38 kt CO2 in 2025 and 42.57 in 2050. Check it yourself: 150 kt × 3 GJ/t × 0.0946 t CO2/GJ = 42.57.

2. Add a scenario `Carbon price` with the parent **Reference**.
3. In the tree, click the project name in the top row. With the scenario Carbon price selected, enter `60` for **Carbon price** in the Value column.
4. Press F9, then look at the emissions and at **Technology choice** for 2030 and 2050.

> What you should see: emissions of 22.70 in 2035 and 28.38 in 2050. In 2030 the old furnace is still running because it costs 29.0 USD/t, cheaper than building a new one. Once its lifetime is over, the efficient furnace (31.1) beats a new old-type furnace (34.9).

You have been through the whole workflow. Next: [entering numbers](panduan-en.md#entering-numbers), [limits](panduan-en.md#limits), or [filling in with Excel](panduan-en.md#import-and-export).
