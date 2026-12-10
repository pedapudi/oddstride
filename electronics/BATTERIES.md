# M18 FORGE and EGO battery facts

Web research, 2026-12-02. No pack was tested.

**Verified**: we opened the source and it says this. It can still be wrong. **Reported**: we saw only a search summary. **Our math**: we calculated it.

## What we can rely on

- Both packs are lithium-ion, 18 V nominal. Milwaukee sizes and weights are below. No source says how size was measured, so keep a margin.
- Neither pack fits the Tinfox space in any position. Both are too heavy.
- Milwaukee sells a mower that needs two M18 packs and recommends both FORGE packs for it. This does not prove that a pair without a Milwaukee tool is safe.
- Charge at 5 to 40 °C. Store below 50 °C.
- A hobby project's lookup table, not Milwaukee, gives these cells: 8.0 is 5 in series × 2 side by side; 12.0 is 5 × 3. Both tabless 21700, verified [44][44]. FORGE 6.0 uses flat pouch cells, reported [4][4]; do not use its tests for these packs.
- M18 packs can deliver tens of amps. One FORGE 8.0 owner's pack log shows 725 s in total above 60 A and 171 s above 100 A. These are added-up times, not one run. See Current.

## Design current we recommend

Per pack, either model, including both packs in series: **30 A continuous, 60 A for 10 s**, then back to 30 A or less. No test has confirmed these. They assume:

- A real Milwaukee terminal block, or an adapter heat-tested at these currents. A lower-rated adapter sets the limit.
- A low-voltage cutoff on each pack, a suitable fuse, and case temperature below 60 °C.

Why:

- **Cells:** if they are the JP40, 30 A is 15 A per cell in the 8.0 and 10 A in the 12.0. 60 A is 30 A and 20 A. The cell sheet allows 45 A, so the cells are probably not the limit. In a hot pack they can do less than one cell alone.
- **Pack:** the log above shows more than 60 A through Milwaukee contacts, in a chainsaw.
- **Contacts:** owners report melted M18 terminals, with no current given. No test found shows how hot a contact gets over time. Heat grows with current squared, so 30 A makes a quarter of the heat of 60 A. That is why we set continuous low.
- **Same for both packs:** they share the M18 connection, and no contact test separates them.

**What would raise it:** run test 10 below on the real adapter, for one full discharge at 40 A, then 60 A. Accept the higher number if contacts stay below 70 °C and stop rising, the case stays below 60 °C, and the voltage lost across the contacts does not grow. For the short limit, then try 100 A for 10 s. These pass limits are our choice.

## What we cannot rely on

- **A pack does not protect itself on a bare adapter.** The manual says the pack "will turn OFF the tool": the pack decides and the tool switches. A FORGE 12.0 teardown found no switch in the discharge path, only a MOSFET on the charge pin and a 15 A fuse [60][60], and an older pack drained to zero on a resistor [58][58] (hobby sources, high confidence). The robot must provide each pack's low-voltage cutoff and fuse. The pack's J2 stop signal reflects its weakest cell group and could serve as that cutoff (`reviews/bench-research/M18-SIGNALS.md`).
- Milwaukee gives no current limit, pack resistance, cutoff voltage or upper discharge temperature. Do not read the cell's rating as the pack's rating.
- No teardown text names the JP40. Only blogs do. One owner who opened FORGE packs names the maker, Ampace. The one teardown video we found could not be read.
- **Do not count on the pack to stop a short circuit.** Genuine M18 packs (model not named) "tried to power through a dead short for 14 to 17 seconds before failing", verified [45][45]. Fit a fuse.
- Full charge is likely 21 V per pack (5 cells × 4.2 V), so 42 V for two. Milwaukee does not publish this for FORGE.
- Rail dimensions, slide direction and adapter height: not found.
- Adapter ratings are seller claims. Only one listed adapter claims more than 30 A and could be opened; none is tested.

## Identity

| | XC8.0, 48-11-1881 | HD12.0, 48-11-1813 |
|---|---|---|
| Capacity and type | 8 Ah lithium-ion, verified [1][1] | 12 Ah lithium-ion, verified [1][1] |
| Nominal voltage | 18 V, verified [2][2] | 18 V, verified [3][3] |
| Cells | Tabless, reported [4][4]; 21700, verified [44][44]. One blog says "Stacked Pouch / Tabless", verified [5][5] | Tabless, reported [4][4]; 15 × 21700, verified [5][5], [44][44] |
| Cell model | Ampace JP40, verified blog [6][6]. An owner who opened packs: Ampace, verified [7][7]. Teardown: not found | same |
| Layout | 5 in series × 2, verified [44][44] | 5 in series × 3, verified [44][44] |
| Energy | 144 Wh, our math | 216 Wh, our math |
| Full voltage | not found | not found |

A hobby M18 tool lists 12.5 to 21 V for M18 packs, verified [8][8]. A blog's 8.0 started its test at 20.79 V, verified [9][9]. An older 3 Ah pack is 5 groups of 2 cells, verified [10][10]. Exact lithium chemistry: not found.

## Size and weight (length × width × height)

| Source | XC8.0 | HD12.0 |
|---|---|---|
| **Milwaukee US**, undated, verified [1][1] | 5.3 × 3.4 × 3.5 in = 135 × 86 × 89 mm; 2.38 lb = 1.08 kg | 5.8 × 3.4 × 4.1 in = 147 × 86 × 104 mm; 3.3 lb = 1.50 kg |
| Milwaukee Australia, verified [11][11], [12][12] | 135 × 86 × 89 mm; 1.1 kg | 147 × 86 × **147** mm; 1.5 kg |
| Milwaukee EU sheets, verified [13][13], [14][14] | 1.08 kg | 1.51 kg |
| Milwaukee EU release, 2024, reported [15][15] | 1.05 kg | 1.51 kg |
| Retailers | 138 × 84 mm, no height, verified [16][16] | 152 × 86 mm, reported [17][17]; 85 × 200 × 175 mm, 3.4 lb, reported [18][18] |
| Blogs, 2026 | 1.185 kg, verified [6][6] | 3.48 lb = 1.58 kg, verified [5][5]; about 1.50 kg, our math from [6][6] |

Milwaukee Australia's 147 mm height repeats the length, so it may be an error. Milwaukee US says the 8.0, against the older 12.0, is "20% smaller and 30% lighter", verified [19][19]; the UK page says "30% smaller and 20% lighter", verified [20][20].

Mounting: the pack slides on, verified [3][3]. Latch, direction, rail size, allowed angle in use: not found. "Store batteries upright", verified [21][21]. A 3D-printed holder is 75 × 83 × 25.4 mm overall, reported [22][22].

## Electrical

"Maker" means Milwaukee.

| Item | Finding |
|---|---|
| Terminals | B+ and B−: pack power. C: charging. J1 and J2 change roles with the mode (hobby sources, medium confidence; `reviews/bench-research/M18-SIGNALS.md`). On a tool: a pulse of at least 12.7 V for 20–40 ms on J1 wakes the pack, which then holds J2 near 3 V for go and pulls it to 0 V for stop (weakest cell group low, or hot); J2 sources only about 20 µA [58][58]. On a charger or reader: a 4800 baud serial link that the reader starts, J2 the pack's input (0–12 V) and J1 its 3.3 V output [59][59], [8][8] |
| Signal needed to discharge | None: the pack has no switch in its discharge path (FORGE 12.0 teardown: one MOSFET, on the charge pin only, and a 15 A fuse) [60][60]. The tool reads J2 and stops itself; on High Output 21700 packs the stop came when the weakest group reached 2.5 V [58][58]. Not measured on FORGE |
| Pack current | See Current below. Milwaukee: not found |
| Voltage drop under load (sag) | At 40 A: FORGE 12.0 17.4 V; older High Output 12.0 17.2 V, 8.0 16.4 V. Load bank; charge level and time not stated, verified [5][5]. FORGE 8.0: 20.79 V start, never below 19 V, current not stated, verified [9][9] |
| Pack resistance, cutoff voltage, current limit | not found |
| Too much current | Pack "will turn OFF the tool"; release and restart, verified [21][21] |
| Too hot | "Product will not run" until cool; no temperature, verified [21][21] |
| Empty | One light flashes; "the tool will not run", verified [21][21] |
| Shared internals | not found; one blog says same cell [6][6] |

**Bare adapter evidence conflicts.**
- Forum, 2020, older packs: "The main leads are direct to the cells"; one user killed two 9.0 packs left on a speed controller, verified [23][23].
- A Milwaukee patent describes an electronic discharge switch inside a pack, verified [24][24]. Nothing found shows FORGE uses it.

## Current

**One cell (Ampace JP40).** The sheet is Ampace's document 21700A, revision A, 2023-06-19, hosted by a seller that calls it JP40, verified [46][46].

| Item | Ampace sheet | Sellers and others |
|---|---|---|
| Continuous, 80 °C cut not reached | 45 A | 60 A, verified [47][47] |
| Continuous, stopping at 80 °C surface | 60 A | 70 A, verified [47][47], [48][48] |
| Continuous, condition not stated | none | 60 A, verified [49][49], [50][50] |
| Pulse | 140 A for 5 s at 25 °C | 140 A, verified [47][47], [48][48], [49][49] |
| Resistance | 4 mΩ or less (AC). DC not given | 4 mΩ AC, verified [48][48], [49][49] |
| Surface temperature, discharging | −30 to 75 °C; restart below 60 °C | same range, verified [47][47], [49][49] |
| Voltage | 4.2 V full, 2.5 V empty | same, verified [47][47], [49][49] |

A hobby test held one JP40 at 40 A: 59.4 °C outside at most, 2024, verified [51][51]. Its own forum questioned the voltage readings.

**Whole pack and tools**

| Evidence | Result and method |
|---|---|
| FORGE 8.0 log, dual-battery chainsaw, "run hard" | 1,119 s recorded: 894 s above 50 A, 725 s above 60 A, 171 s above 100 A, 20 s above 140 A. Read from the pack's memory, verified [52][52]; sums are our math. Bin labels are reverse-engineered; a second table in the same log reads higher. Data block not labelled with the pack |
| FORGE 12.0 | 40 A load bank, 17.4 V. Ten saw cuts in a row: +14 °F; not the same test, verified [5][5] |
| FORGE 8.0 and 12.0 | Owner: over "100amps continuous (30 seconds or so)"; no method, verified [7][7] |
| FORGE, seller table | "70 – 85+ Amps" continuous; no test shown, verified [5][5] |
| Older High Output, seller table | 50 to 60 A continuous; no test shown, verified [5][5] |
| FORGE 6.0 (pouch) on a 6 in grinder | 1110 W output, against 970 W on High Output 12.0, reported [53][53]. At 18 V, 970 W takes at least 54 A and 1110 W at least 62 A (our math; real current is higher because motors lose power) |
| 18 V grinder, 4 Ah pack, brand unclear | 6 A idle, 36–37 A until stall. Clamp meter, 2018, verified [54][54] |
| 18 V drill, same tester | Nearly 40 A, clamp meter, verified [54][54] |
| Saw, grinder, rotary hammer | 40 to 70 A, seller claim, verified [5][5] |
| 9 in M18 grinder, High Output 12.0 | 170 A, forum claim, no method, reported [55][55] |
| M18 grinder 2785 | Milwaukee says "15 Amp corded" power, verified [56][56]. This is output power, not battery amps |

**What can hold a pack below its cells**

| Part | Finding |
|---|---|
| Contacts | Melted terminals on 5, 8, 9 and 12 Ah packs, 2020–2022, mostly string trimmers, some negative terminals. Causes are guesses: vibration, weak springs, poor contact. No FORGE pack and no current named, verified [57][57] |
| Rail blades, internal fuse, wire | not found |
| Pack electronics | Can turn the tool off; trip current not found, verified [21][21]. The log has an "Overcurrent?" counter, verified [44][44] |
| Cell protection | The cell sheet requires a 2.5 V cutoff and current control on every cell, verified [46][46] |
| Adapter | Seller ratings only; see Adapters |

## Two in series

| Topic | Finding |
|---|---|
| Maker use | Mower needs two packs; unequal capacity allowed, verified [25][25]. Series wiring: forum, verified [26][26] |
| Users | One ran M18 packs at 36 V "without issues" but strongly advised battery protection, verified [27][27] |
| Weaker pack | not found for FORGE. The same current flows through both, so the weaker one empties first. With no cutoff it can be pushed too low (reasoning, not a test) |
| Turn-off under load | not found for M18. Other brands: when one pack switches off, the other pack's voltage can damage its electronics, reported [28][28] |
| Removal under load | not found. The manual warns of sparks when inserting or removing, verified [21][21]. Braking motors then have nowhere to send power |
| Charging | Use separate charger bays. Manual requires Milwaukee chargers for M18 packs, verified [21][21]. No source found that allows charging a joined pair |

## Temperature, shipping, safety

| Item | Finding |
|---|---|
| Charging | 5 to 40 °C, verified [21][21]. Safety data sheet (2018, before FORGE): 0 to 45 °C, verified [29][29] |
| Discharge | Below freezing allowed, verified [21][21]. "Operate at -18°C", verified [30][30]. Upper limit not found |
| Storage | Below 50 °C, dry, verified [21][21]. The 2018 data sheet says 125 °C, verified [29][29]; use 50 °C |
| Shipping | Class UN 3480 alone, UN 3481 with equipment. Both packs exceed 100 Wh (our math). US ground exceptions may apply under 300 Wh, verified [21][21] |
| Recall | No FORGE entry on Milwaukee's notice page, 2026-12-02, verified [31][31] |

## Adapters

No rating below is tested. Shipping and stock unchecked. Some pages show two unclear prices.

| Adapter | Rating and wire | Size and mount | Cost |
|---|---|---|---|
| VXB two-pack A [32][32] verified | 55.6 A, 12 AWG | 80 × 70 × 25 mm; screw holes | $88.88 or $150 |
| VXB two-pack B [33][33] verified | 30 A fuse, 12 AWG | two screw holes, latch; size not found | $59.99 or $88 |
| VXB with switch [34][34] verified | 18 A, fuse | four screw holes; size not found | $88.88 or $150 |
| Tindie clip-on board pair [35][35] verified | not found; spade tabs, no battery cutoff | needs printed clip | $6 |
| Daier jump cable [36][36] reported | 100 A, 8 or 10 AWG | not found | not found |

The three VXB adapters have screw holes. None is proven against robot shock. The 25 mm is the adapter's thickness. How much height it adds to a pack: not found. Amazon refused access. Our searches found none from McMaster or Milwaukee.

## EGO 56 V

| Item | Finding |
|---|---|
| Cells | 14 per row, 1 to 4 rows, "50.4V - 56V", verified [37][37] |
| Full voltage | EGO: 56 V, verified [37][37]. Forum: 57.x V, reported, exact thread not confirmed. 14 × 4.2 = 58.8 V, our math |
| Weight | BA2800T (5 Ah): 2.25 kg, verified [39][39]; 4.9 lb, verified [40][40]. BA4200T (7.5 Ah): 2.90 kg, verified [39][39]; 6.3 lb, verified [41][41] |
| Size | Official not found. BA2800T: 193 × 193 × 89 mm, reported [42][42]; another seller 260 × 260 × 121 mm, reported [43][43] |
| Connector | not found |
| Discharge protection | Manual: circuitry "will turn off the battery pack" on overload or above 70 °C, and protects from over-discharge, verified [39][39]. Forum: main terminals bypass the electronics, reported [38][38] (page not confirmed). Test it |

## Measure this

Use a fuse, a fire-safe area and a remote switch. Start with one pack. Log voltage, current and temperature.

1. **Size, weight, rail:** calipers, scale and a 3D scan; measure with and without adapter. Record slide direction and latch travel.
2. **Full voltage and energy:** charge, rest one hour, measure. Discharge at 5 A with an electronic load; stop at 15.0 V.
3. **Bare-terminal output:** measure B+ to B− with J1, J2 and C open.
4. **Cutoff voltage:** discharge at 2 A. Stop yourself at 15.0 V (3.0 V per cell if 5 series). If it has not cut off by then, assume it never will.
5. **Sag and resistance:** step 5, 20, 40, 60 A for 10 s; resistance = voltage drop ÷ current change.
6. **Turn-off:** after test 10 passes, raise current in steps to 1.2 times the robot's planned peak, never past the adapter limit. Record if and when the pack turns off, and what turns it back on.
7. **Heat:** hold planned average current; stop at 60 °C case.
8. **Series pair:** charge one pack 20% less than the other. Discharge at 5 A, logging each pack. Stop when either reaches 15 V.
9. **Removal under load:** first open one lead with a rated switch into a dummy load; record the spike. Never begin by pulling a pack.
10. **Adapter and contacts:** tape temperature sensors to both power contacts, the case and the wires. Hold 30 A until the pack reaches 15.0 V, or stop at 70 °C contacts or 60 °C case. Log voltage lost across each contact. Repeat while shaking it, then at higher current.

## What Tinfox needs to change

The current space is 125 × 85 × 65 mm per pack, two side by side, with 0.70 kg per pack **and adapter**. Excess over those limits, using Milwaukee US numbers and no adapter (our math):

| | Length | Width | Height | Weight, pack alone |
|---|---|---|---|---|
| XC8.0 | +9.6 mm | +1.4 mm | +23.9 mm | +0.38 kg |
| HD12.0 | +22.3 mm | +1.4 mm | +39.1 mm | +0.80 kg |

- Turning either pack does not help: no orientation fits.
- Two packs side by side need 172.7 mm, against 170 mm. This leaves out gaps, adapters, plugs, latches and slide-out room.
- Weight for two packs, no adapters: 2.16 kg (8.0) or 2.99 kg (12.0), against 1.40 kg.
- If Australia's 147 mm height is right, the 12.0 is 82 mm too tall.
- A shallow battery arrangement improved skid clearance. Both packs are taller than the space allows.

## Sources

Each number links to its source. Dates: [5][5] 2026-09-08; [6][6] and [9][9] 2026-10-02; [7][7] 2024-10-22; [10][10] updated 2025-04-14; [26][26] 2023-02-06; [27][27] 2024-12-19; [3][3] 2026-07-15; [39][39] 2022; [47][47] 2025-08-19; [52][52] 2025-09-27; [51][51] 2024-08-08; [54][54] 2018-09. Other pages: undated; read 2026-12-02.

[1]: https://www.milwaukeetool.com/news/press-releases/milwaukee-unlocks-a-new-level-of-battery-power-for-the-m18-system
[2]: https://cdn.hoffmann-group.com/dsh/en-GB/dsh_en-gb_3648009.pdf
[3]: https://assets.hoffmann-group.com/3/9/7/4/3974fb1f-467d-4556-984f-83bd9a659601/dsh_en-gb_3648007.pdf
[4]: https://www.milwaukeetool.co.nz/innovation/forge/
[5]: https://valuetools.co/blogs/news/milwaukee-m18-battery-guide
[6]: https://www.zelpio.com/blog/milwaukee-m18-forge-battery-lineup-review/
[7]: https://slickdeals.net/f/17836182-milwaukee-m18-18v-redlithium-forge-hd-12ah-battery-xc-8ah-battery-249-free-store-pickup
[8]: https://github.com/fred314159265/m18-usb-interface
[9]: https://www.zelpio.com/blog/milwaukee-m18-battery-tiers-explained/
[10]: https://quagmirerepair.com/milwaukee-m18-battery-reverse-engineering
[11]: https://www.milwaukeetool.com.au/power-tools/batteries-and-chargers/m18-batteries/M18FB8.html
[12]: https://www.milwaukeetool.com.au/power-tools/batteries-and-chargers/m18-batteries/M18FB12.html
[13]: https://res.cloudinary.com/evoleska/image/upload/v1747762669/jojmyfm8etd2udaraaam.pdf
[14]: https://res.cloudinary.com/evoleska/image/upload/v1747763180/ry80dbnqnojzti6rsdf7.pdf
[15]: https://milwaukeetool.eu/header/news-media/press-releases/2024/milwaukee®-introduces-two-new-batteries-to-the-m18
[16]: https://www.globalindustrial.com/p/milwaukee-174-48-11-1880-m18-153-18v-8-0ah-extended-capacity-battery
[17]: https://www.globalindustrial.com/p/milwaukee-174-48-11-1812-m18-174-redlithium-174-high-output-12-0ah-battery-pack
[18]: https://www.homedepot.ca/product/1001863384
[19]: https://www.milwaukeetool.com/products/48-11-1881
[20]: https://uk.milwaukeetool.eu/en-gb/m18-forge-80-ah-battery/m18-fb8/
[21]: https://documents.milwaukeetool.com/58-22-1815D21.pdf
[22]: https://cults3d.com/en/3d-model/tool/milwaukee-m18-wall-mounted-battery-holder-and-battery-adapter
[23]: https://www.garagejournal.com/forum/threads/m18-over-discharge-protection.450891/
[24]: https://patents.google.com/patent/US10566810
[25]: https://www.milwaukeetool.com/products/2823-20
[26]: https://www.garagejournal.com/forum/threads/milwaukee-m18-dual-battery.510397/
[27]: https://www.garagejournal.com/forum/threads/wiring-2-m18-batteries-in-series.541164/
[28]: https://endless-sphere.com/sphere/threads/hooking-rigid-batteries-in-a-series-keeps-blowing-fuse-when-2nd-battery-hooked-up.129202/latest
[29]: https://documents.milwaukeetool.com/58-97-0500D13.pdf
[30]: https://www.milwaukeetool.com.au/innovation/forge/
[31]: https://www.milwaukeetool.com/News/Safety-Notices
[32]: https://vxb.com/products/2-pack-power-wheels-adapter-for-m18-18v-battery-do
[33]: https://vxb.com/products/two-pack-18v-battery-adapters-for-m18-compatible-p
[34]: https://vxb.com/products/secure-battery-adapter-with-fuse-and-switch-for-18
[35]: https://www.tindie.com/products/ryanbatesrbg/m18-battery-terminal-power-adapter-pcb-2-pack
[36]: https://www.daierswitches.com/products/milwaukee-m18-car-jump-starter-adapter
[37]: https://egopowerplus.co.uk/sites/default/files/2026-03/EGO%202026%20Battery%20FAQs%20-%20FINAL.pdf
[38]: https://endless-sphere.com/sphere/threads/understanding-and-using-ego-power-batteries.93563/page-5
[39]: https://egopowerplus.com/media/productattach/b/a/ba1400t-ba2242t-ba2800t-ba4200t-ba5600t-ba6720t_ego_g3-battery_220310_manual_78_.pdf
[40]: https://egopowerplus.com/battery-5-0-amp-fuel-gauge
[41]: https://egopowerplus.com/battery-7-5amp-fuel-gauge/
[42]: https://nfm.com/ego-power-5-0-amp-hour-battery-with-fuel-gauge-66219080/66219080.html
[43]: https://www.zoro.com/ego-battery-5-ah-li-ion-ba2800t/i/G3919579/
[44]: https://raw.githubusercontent.com/mnh-jansson/m18-protocol/master/m18.py
[45]: https://www.zelpio.com/blog/genuine-vs-counterfeit-power-tool-batteries/
[46]: https://ch-ampx.com/wp-content/uploads/2026/07/AMPACE-21700-JP40.pdf
[47]: https://cdn.shopify.com/s/files/1/0670/0125/3945/files/Ampace_JP40_21700_Li.pdf?v=1755641185
[48]: https://ch-ampx.com/product/ampace-jp40-21700-4000mah-70a/
[49]: https://www.batterydesign.net/ampace-jp40/
[50]: https://www.aboutenergy.io/voltt-battery-library/ampace-jp40
[51]: https://budgetlightforum.com/t/a-new-game-changing-cell-for-our-flashing-lights-jp40-lt21700a-40a-continuous-discharge-test/225129
[52]: https://github.com/mnh-jansson/m18-protocol/issues/34
[53]: https://toolguyd.com/milwaukee-m18-battery-guide/
[54]: https://forum.allaboutcircuits.com/threads/load-testing-of-power-tool-li-batteries.152024/
[55]: https://www.mig-welding.co.uk/forum/threads/battery-angle-grinder-recommendation.122180/page-3
[56]: https://www.milwaukeetool.com/products/2785-20
[57]: https://toolsinaction.com/forum/topic/16240-melted-battery-terminal/
[58]: https://www.youtube.com/watch?v=q7spzrIbdKY (Tool Scientist, 2023-10-26, scope measurements on older packs; also https://www.youtube.com/watch?v=UXM25F7FG38, 2023-07-12)
[59]: https://github.com/mnh-jansson/m18-protocol (hobby reverse engineering, 2024–2025)
[60]: https://www.youtube.com/watch?v=T_HrJB2KraE (Tool Scientist, FORGE 12.0 teardown, 2024-11-09)
