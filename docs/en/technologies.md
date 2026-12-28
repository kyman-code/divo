# Low-carbon technologies

Divo ships with a list of low-carbon technologies (LCT) and plant equipment. Every number states its source, page, price year, and region.

> Prices come from the United States and Europe, some of them from 2008 and 2009. Use them as a first estimate, enter a location factor, and replace them with supplier quotes before deciding on an investment.

## How prices are adjusted

$$I^{\text{model}} = I^{\text{source}} \cdot \frac{\text{CPI}_{t_0}}{\text{CPI}_{t_s}} \cdot L \cdot x$$

*Divo formula. Code: `lct.Penerap`*

| Symbol | Meaning | Default |
|---|---|---|
| $\text{CPI}$ | Consumer price index of the currency's home region, in the base year of the project and in the price year of the source | CPI-U (USD) or HICP (EUR) |
| $L$ | Location factor: prices where you are compared with the source country | 1 |
| $x$ | Exchange rate to the project currency | 1 EUR = 1.13 USD, average of 2025 |

All three are written as a formula in the cell, not as a finished number. You can always see the original number and change the adjustment. Prices per hourly capacity are converted with operating hours, 8,000 hours a year by default. Heat needs are converted into fuel with a gas boiler efficiency of 93%.

The indices: [CPI-U, Federal Reserve Bank of Minneapolis](https://www.minneapolisfed.org/about-us/monetary-policy/inflation-calculator/consumer-price-index-1913-), [HICP, Eurostat](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_aind), and the exchange rate from [Eurostat](https://ec.europa.eu/eurostat/databrowser/view/ert_bil_eur_a).

## Four ways to install

| Way | What happens in the model |
|---|---|
| Retrofit | Equipment is added to an existing technology; its energy use falls |
| Capture retrofit | CO2 capture is added to an existing technology, including its extra energy |
| Replacement | A new technology producing the same product |
| Added equipment | A new technology for utilities, such as rooftop solar or a heat pump |

## List of technologies

Technologies marked "not yet" lack some numbers in their source. Divo shows them but asks you to fill in what is missing.

<!-- tabel:lct -->

Package version 1.0.0 contains 101 technologies; 93 of them are ready to apply.

### Energy efficiency

| Technology | Industry | Installation | Investment | Price year | Ready | Source |
|---|---|---|---|---|---|---|
| Mechanical raw meal conveyor | cement | retrofit | 4.1 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Belt conveyors and bucket elevators | cement | retrofit | 3.43 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Gravity-type blending silos | cement | retrofit | 5 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Improved raw meal blending | cement | retrofit | 2.5 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| High-efficiency raw roller mill | cement | retrofit | 7.6 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Vertical raw roller mill | cement | retrofit | 33 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| High-efficiency raw classifier | cement | retrofit | 3 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Kiln process control | cement | retrofit | 0.3 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Kiln combustion improvement | cement | retrofit | 0.8 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Kiln shell insulation | cement | retrofit | 0.21 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Kiln and preheater refractories | cement | retrofit | 0.5 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Reciprocating grate cooler | cement | retrofit | 8 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Low pressure drop cyclones | cement | retrofit | 2.9 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Multistage preheater | cement | retrofit | 23 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| One additional preheater stage | cement | retrofit | 12.8 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Long dry kiln to preheater kiln | cement | retrofit | 88 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Long dry kiln to preheater and precalciner | cement | retrofit | 96 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Roller press pre-grinding | cement | retrofit | 4.8 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Vertical roller mill for cement | cement | retrofit | 35 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| High-efficiency cement classifier | cement | retrofit | 2 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| High-efficiency motors | cement | retrofit | 0.67 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| High-efficiency fans | cement | retrofit | 0.46 USD/(ston/year) | 2009 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Deeper sinter bed | steel | retrofit | 0 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Sinter process control | steel | retrofit | 0.21 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Coal moisture control | steel | retrofit | 76.6 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Programmed coke heating | steel | retrofit | 0.37 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pulverized coal injection, 130 kg/t | steel | retrofit | 11 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pulverized coal injection, 225 kg/t | steel | retrofit | 8.1 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Natural gas injection, 140 kg/t | steel | retrofit | 7.8 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Hot-blast stove automation | steel | retrofit | 0.47 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Blast furnace control system | steel | retrofit | 0.56 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Variable speed ventilation fans | steel | retrofit | 0.31 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Efficient ladle and tundish heating | steel | retrofit | 0.09 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Thin slab casting | steel | retrofit | 234.9 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Energy-efficient rolling drives | steel | retrofit | 0.3 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Hot strip mill process control | steel | retrofit | 1.1 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Reheat furnace insulation | steel | retrofit | 15.6 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Oxygen control and combustion fan drives | steel | retrofit | 0.79 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Pickling line steam savings | steel | retrofit | 4.4 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Automated monitoring and targeting | steel | retrofit | 1.7 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Preventive maintenance, integrated mill | steel | retrofit | 0.02 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Energy management system, integrated mill | steel | retrofit | 0.23 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| EAF neural network control | steel | retrofit | 1.5 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| EAF ultra-high-power transformer | steel | retrofit | 4.3 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| EAF foamy slag | steel | retrofit | 15.6 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| EAF oxy-fuel burners | steel | retrofit | 7.5 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| DC arc furnace | steel | retrofit | 6.1 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| EAF flue gas monitoring and control | steel | retrofit | 3.1 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Eccentric bottom tapping (EBT) | steel | retrofit | 5 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Preventive maintenance, EAF mill | steel | retrofit | 0.02 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Energy management system, EAF mill | steel | retrofit | 0.23 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Combined heat and power, steel mill | steel | retrofit | 22.7 USD/(t/year) | 2008 | not yet | [epa-baja](#epa-baja) |
| Variable speed pumps and fans | steel | retrofit | 2 USD/(t/year) | 2008 | not yet | [epa-baja](#epa-baja) |
| EAF adjustable speed drives | steel | retrofit | 2 USD/(t/year) | 2008 | not yet | [epa-baja](#epa-baja) |
| Airtight EAF operation | steel | retrofit | – | 2008 | not yet | [epa-baja](#epa-baja) |
| Contiarc furnace | steel | retrofit | – | 2008 | not yet | [epa-baja](#epa-baja) |
| EAF engineered refractories | steel | retrofit | – | 2008 | not yet | [epa-baja](#epa-baja) |
| Rolling lubrication system | steel | retrofit | – | 2008 | not yet | [epa-baja](#epa-baja) |
| New dry kiln with preheater and precalciner | cement | replacement | 1,462,704 EUR/(t/hour) | 2025 | yes | [jrc](#jrc), [ipcc](#ipcc), [epa-semen](#epa-semen) |
| Gas turbine CHP | general utilities | replacement | 768.087 EUR/kW | 2025 | yes | [dea](#dea) |

### Waste heat recovery

| Technology | Industry | Installation | Investment | Price year | Ready | Source |
|---|---|---|---|---|---|---|
| Kiln waste heat power generation | cement | retrofit | 3 USD/(ston/year) | 2008 | yes | [epa-semen](#epa-semen), [lbnl-semen](#lbnl-semen) |
| Sinter plant heat recovery | steel | retrofit | 4.7 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Coke dry quenching (CDQ) | steel | retrofit | 109.5 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Top pressure recovery turbine (TRT) | steel | retrofit | 31.3 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Blast furnace gas recovery | steel | retrofit | 0.47 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Hot-blast stove recuperator | steel | retrofit | 2.2 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| BOF gas and sensible heat recovery | steel | retrofit | 34.4 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Hot charging | steel | retrofit | 23.5 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Recuperative and regenerative burners | steel | retrofit | 3.9 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Cooling-water heat recovery | steel | retrofit | 1.3 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Annealing line heat recovery | steel | retrofit | 4.2 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Scrap preheating, tunnel furnace (Consteel) | steel | retrofit | 7.8 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Scrap preheating, shaft furnace (Fuchs) | steel | retrofit | 9.4 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| DC twin-shell with scrap preheating | steel | retrofit | 9.4 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Heat pump on excess heat, 10 MW | general utilities | replacement | 889.604 EUR/kW | 2025 | yes | [dea](#dea) |
| ORC power from waste heat | cement, steel, general utilities | added equipment | 1,730.09 EUR/kW | 2025 | yes | [orc](#orc) |

### Low-carbon fuel

| Technology | Industry | Installation | Investment | Price year | Ready | Source |
|---|---|---|---|---|---|---|
| Waste fuels in sintering | steel | retrofit | 0.29 USD/(t/year) | 2008 | yes | [epa-baja](#epa-baja), [lbnl-baja](#lbnl-baja) |
| Biomass steam boiler | general utilities | replacement | 765.437 EUR/kW | 2025 | yes | [dea](#dea) |
| Direct firing of solid biomass | general utilities | replacement | 278.55 EUR/kW | 2025 | yes | [dea](#dea) |
| Biomass CHP | general utilities | replacement | 4,597.92 EUR/kW | 2025 | yes | [dea](#dea) |
| Waste-to-energy CHP | general utilities | replacement | 11,146 EUR/kW | 2025 | yes | [dea](#dea) |

### CCS/CCUS

| Technology | Industry | Installation | Investment | Price year | Ready | Source |
|---|---|---|---|---|---|---|
| Post-combustion CO2 capture on a cement kiln | cement | capture retrofit | 3,520,537 EUR/(t CO2/hour) | 2025 | yes | [dea](#dea) |
| Cement kiln CO2 capture, United States data | cement | capture retrofit | 3,253,639 USD/(t CO2/hour) | 2025 | yes | [npc](#npc) |
| Post-combustion CO2 capture on a large boiler | general utilities | capture retrofit | 3,143,337 EUR/(t CO2/hour) | 2025 | yes | [dea](#dea) |
| Biomass steam boiler with CO2 capture | general utilities | replacement | 1,290.81 EUR/kW | 2025 | yes | [dea](#dea) |
| SMR with CO2 capture | steel, general utilities | added equipment | 764.648 EUR/kW | 2025 | yes | [dea](#dea), [iea](#iea) |

### Hydrogen

| Technology | Industry | Installation | Investment | Price year | Ready | Source |
|---|---|---|---|---|---|---|
| Hydrogen direct reduction and electric arc steel | steel | replacement | 574 EUR/(t/year) | 2018 | yes | [vogl](#vogl) |
| Hydrogen fuel cell power | general utilities | added equipment | 1,602.96 EUR/kW | 2025 | yes | [dea](#dea) |
| Alkaline electrolyser, 100 MW | steel, general utilities | added equipment | – | 2025 | not yet | [dea](#dea) |
| Alkaline electrolyser, 10 MW | steel, general utilities | added equipment | 1,760.27 EUR/kW | 2025 | yes | [dea](#dea) |

### Reference technology

| Technology | Industry | Installation | Investment | Price year | Ready | Source |
|---|---|---|---|---|---|---|
| Gas steam boiler | general utilities | replacement | 63.3068 EUR/kW | 2025 | yes | [dea](#dea) |
| Gas hot-water boiler | general utilities | replacement | 73.4692 EUR/kW | 2025 | yes | [dea](#dea) |
| Direct gas firing | general utilities | replacement | 18.992 EUR/kW | 2025 | yes | [dea](#dea) |
| Steam methane reforming (SMR) | steel, general utilities | added equipment | 659.179 EUR/kW | 2025 | yes | [dea](#dea), [iea](#iea) |

### Electrification

| Technology | Industry | Installation | Investment | Price year | Ready | Source |
|---|---|---|---|---|---|---|
| Electric steam boiler | general utilities | replacement | 94.9602 EUR/kW | 2025 | yes | [dea](#dea) |
| Industrial heat pump up to 125 °C | general utilities | replacement | 1,044.56 EUR/kW | 2025 | yes | [dea](#dea) |
| Industrial heat pump up to 150 °C | general utilities | replacement | 1,253.47 EUR/kW | 2025 | yes | [dea](#dea) |
| Air-source heat pump, 3 MW | general utilities | replacement | 1,270.86 EUR/kW | 2025 | yes | [dea](#dea) |
| Electric hot-water boiler | general utilities | replacement | 86.8272 EUR/kW | 2025 | yes | [dea](#dea) |

### On-site renewable energy

| Technology | Industry | Installation | Investment | Price year | Ready | Source |
|---|---|---|---|---|---|---|
| Industrial rooftop solar | cement, steel, general utilities | added equipment | 904.098 EUR/kW | 2025 | yes | [dea](#dea), [bankdunia](#bankdunia) |
| Ground-mounted solar on site | cement, steel, general utilities | added equipment | 594.865 EUR/kW | 2025 | yes | [dea](#dea), [bankdunia](#bankdunia) |

<!-- akhir -->

## List of plant equipment

This equipment is available for plant drawings (PFD). You can also add your own.

<!-- tabel:alat -->

Package version 1.0.0 contains 61 equipment items.

### Plant boundary

| Equipment | Industry | Function |
|---|---|---|
| Source | general | Where material or energy enters the drawing. Its balance is not checked. |
| Destination | general | Where product, waste or energy leaves the drawing. Its balance is not checked. |
| Stack | general | Releases flue gas to the air. Its balance is not checked. |
| Junction | general | Joins or splits streams. |
| Process unit | general | Equipment, or a group of it, that is not in the list. |

### Material handling

| Equipment | Industry | Function |
|---|---|---|
| Silo | general | Stores bulk material. |
| Stockpile | general | Stores material in the yard and evens out its quality. |
| Conveyor | general | Moves solid material. |
| Packing plant | cement | Fills cement into bags or bulk trucks. |

### Grinding

| Equipment | Industry | Function |
|---|---|---|
| Crusher | general | Breaks rock to the size a mill can take. |
| Screen | general | Separates material by size. |
| Vertical roller mill | cement | Grinds and dries raw material or cement in one machine. |
| Ball mill | cement | Grinds with steel balls in a rotating tube. |
| Roller press | cement | Presses material between two rolls before fine grinding. |
| Separator | cement | Separates fine powder from what must be ground again. |
| Coal mill | cement, steel | Grinds and dries coal for the burners. |

### Reaction and separation

| Equipment | Industry | Function |
|---|---|---|
| Mixer | general | Mixes several materials. |
| Reactor | general | Where a chemical reaction takes place. |
| Distillation column | general | Separates a mixture by boiling point. |
| Electrolyzer | general | Makes hydrogen from water and electricity. |

### Liquid

| Equipment | Industry | Function |
|---|---|---|
| Tank | general | Stores liquid. |
| Pump | general | Moves liquid. |
| Wastewater treatment | general | Cleans wastewater before discharge or reuse. |

### Steam and heat

| Equipment | Industry | Function |
|---|---|---|
| Boiler | general | Makes steam or hot water from fuel. |
| Waste heat boiler | general | Makes steam from flue gas that is still hot. |
| Heat pump | general | Raises low-temperature heat to a useful temperature with electricity. |
| Heat exchanger | general | Moves heat between two streams without mixing them. |
| Dryer | general | Evaporates water from material. |

### Combustion and furnaces

| Equipment | Industry | Function |
|---|---|---|
| Furnace | general | Heats or melts material. |
| Preheater tower | cement | Heats raw meal with kiln gas through several cyclones. |
| Calciner | cement | Decomposes most of the limestone before the kiln. |
| Rotary kiln | cement | Burns raw meal into clinker. |
| Sinter plant | steel | Fuses fine ore into furnace feed. |
| Coke oven | steel | Heats coal without air into coke. |
| Blast furnace | steel | Reduces iron ore to hot metal. |
| Hot blast stove | steel | Heats the blast for the blast furnace. |
| Basic oxygen furnace | steel | Blows oxygen into hot metal to make steel. |
| Electric arc furnace | steel | Melts scrap or sponge iron with electricity. |
| Ladle furnace | steel | Adjusts the temperature and chemistry of liquid steel. |
| Direct reduction furnace | steel | Reduces solid iron ore with natural gas or hydrogen. |
| Reheating furnace | steel | Heats slabs before rolling. |

### Electricity and generation

| Equipment | Industry | Function |
|---|---|---|
| Electric motor | general | Drives another machine with electricity. |
| Steam turbine | general | Turns steam pressure into shaft power. |
| Gas turbine | general | Burns gas for shaft power; its exhaust is still hot. |
| Generator | general | Turns shaft power into electricity. |
| Transformer and switchboard | general | Distributes electricity to the plant. |
| Solar PV | general | Makes electricity from sunlight. |
| Top gas recovery turbine | steel | Makes electricity from blast furnace gas pressure. |

### Air and exhaust gas

| Equipment | Industry | Function |
|---|---|---|
| Fan | general | Moves air or flue gas. |
| Air compressor | general | Makes compressed air. |
| Bag filter | general | Filters dust from flue gas with fabric bags. |
| Electrostatic precipitator | general | Catches dust from flue gas with an electric field. |
| CO2 capture unit | general | Absorbs CO2 from flue gas with a solvent. |
| CO2 compressor | general | Raises CO2 pressure for transport or storage. |
| Gas holder | steel | Holds process gas before it is used again. |

### Cooling

| Equipment | Industry | Function |
|---|---|---|
| Cooling tower | general | Cools water by evaporation. |
| Chiller | general | Makes chilled water for process or buildings. |
| Clinker cooler | cement | Cools clinker and returns hot air to the kiln. |

### Forming

| Equipment | Industry | Function |
|---|---|---|
| Continuous caster | steel | Solidifies liquid steel into slabs or billets. |
| Hot rolling mill | steel | Thins hot slabs into sheet or bar. |
| Cold rolling mill | steel | Thins sheet at room temperature. |

<!-- akhir -->

## Data sources

<!-- tabel:sumber -->

| Code | Source | Region | Terms |
|---|---|---|---|
| <a id="epa-semen"></a>`epa-semen` | [US EPA (2010), Available and Emerging Technologies for Reducing Greenhouse Gas Emissions from the Portland Cement Industry](https://www.epa.gov/sites/default/files/2015-12/documents/cement.pdf) | United States | United States government document |
| <a id="epa-baja"></a>`epa-baja` | [US EPA (2012), Available and Emerging Technologies for Reducing Greenhouse Gas Emissions from the Iron and Steel Industry](https://www.epa.gov/sites/default/files/2015-12/documents/ironsteel.pdf) | United States | United States government document |
| <a id="lbnl-baja"></a>`lbnl-baja` | [Lawrence Berkeley National Laboratory, LBNL-4314E (2010), energy saving cost curves for the United States steel industry](https://www.osti.gov/biblio/1008330) | United States | United States government research report; figures quoted one by one |
| <a id="lbnl-semen"></a>`lbnl-semen` | [Lawrence Berkeley National Laboratory, LBNL-4395E (2010), energy saving cost curves for the United States cement industry](https://www.osti.gov/biblio/1011103) | United States | United States government research report; figures quoted one by one |
| <a id="dea"></a>`dea` | [Danish Energy Agency, Technology Data, via the PyPSA technology-data collection (file costs_2025.csv)](https://ens.dk/technologydata) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | Denmark | CC BY 4.0 |
| <a id="jrc"></a>`jrc` | [European Commission JRC, JRC-EU-TIMES (2019), via the PyPSA technology-data collection (file costs_2025.csv)](https://zenodo.org/records/3544900) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | European Union | CC BY 4.0 |
| <a id="npc"></a>`npc` | [National Petroleum Council (2019), Meeting the Dual Challenge, via the PyPSA technology-data collection (file costs_2025.csv)](https://dualchallenge.npc.org/files/CCUS-Chap_2-030521.pdf) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | United States | Figures quoted one by one |
| <a id="orc"></a>`orc` | [Tartière and Astolfi (2017); Aghahosseini and Breyer (2020), via the PyPSA technology-data collection (file costs_2025.csv)](https://doi.org/10.1016/j.egypro.2017.09.159) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | World | Figures quoted one by one |
| <a id="iea"></a>`iea` | [IEA (2019), hydrogen production cost by energy source, via the PyPSA technology-data collection (file costs_2025.csv)](https://www.iea.org/data-and-statistics/charts/global-average-levelised-cost-of-hydrogen-production-by-energy-source-and-technology-2019-and-2050) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | World | Figures quoted one by one |
| <a id="ipcc"></a>`ipcc` | [IPCC (2006), Guidelines for National Greenhouse Gas Inventories, Vol. 3 chapter 2, via the PyPSA technology-data collection (file costs_2025.csv)](https://www.ipcc-nggip.iges.or.jp/public/2006gl/vol3.html) ([data](https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_2025.csv)) | World | Figures quoted one by one |
| <a id="vogl"></a>`vogl` | [Vogl, Åhman, and Nilsson (2018), Assessment of hydrogen direct reduction for fossil-free steelmaking, Journal of Cleaner Production 203](https://doi.org/10.1016/j.jclepro.2018.08.279) | Europe | CC BY 4.0 |
| <a id="bankdunia"></a>`bankdunia` | [World Bank/ESMAP (2020), Global Photovoltaic Power Potential by Country, section 3.2](https://documents1.worldbank.org/curated/en/466331592817725242/pdf/Global-Photovoltaic-Power-Potential-by-Country.pdf) | Indonesia | Copyright World Bank; one figure quoted |

<!-- akhir -->
