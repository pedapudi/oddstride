# Power board, round 3

Owner: drop the separate 24 V supply, keep USB-C Power Delivery. Follow LOOP.md; batch these together, then freeze.

| # | Item | What is wanted |
|---|---|---|
| T1 | Remove `U_ISO_24V` and everything only it needs | Two USB-C PD ports stay. Compare at least: (a) buck-boost PD from the isolated 12 V supply; (b) PD straight from the 30-58.8 V battery path; (c) one larger isolated supply for both. For each: watts per port alone and together, profiles offered, part count, types, price, stock, area, heat, and what happens when a PD-powered accessory also has a data cable to the logic board |
| T2 | Isolation | A PD accessory with a data link must not join motor ground to logic ground. Option (b) fails this unless it is isolated some other way: show it, do not assume it |
| T3 | 12 V budget | Loads already reach 248 W on a 150 W supply, and PD from 12 V adds to that. Give one honest budget, with a hardware limit that cannot be exceeded, and the smallest supply that covers the owner's wants (Jetson port, 5 V bank, two 3 A fans, PD) |
| T4 | Size | Must fit inside 130 x 135 mm, leaving room for the logic board (100 x 90 mm). Say which arrangement works (stacked with spacers and height, two smaller boards, or both sides) and the area per block |
| T5 | Parts | Fewer fitted parts and fewer extended types than round 2 (268 and 44). Name each part removed |
| T6 | Margins below target | Plugs at 1.33x-1.83x against 2x: fix where a part exists at no extra type, otherwise list for the owner with the price of fixing |
| T7 | Open items | Close what can be closed without a bench test; keep the rest listed |

## Round 3 return (arbiter)

| # | Item | What is wanted |
|---|---|---|
| T8 | Fans | D16 is an owner decision: two fans at 3 A each, 6 A together. Round 3 gives fans and USB-C 4.3-5.4 A in total, so it fails D16. Put the fan protection back, one fault must not stop the other fan, and USB-C must never stop the fans |
| T9 | Shedding | USB-C gives way first when the 12 V budget runs short. Limit USB-C in hardware on its own branch. If a hard whole-supply limit then cannot be kept, say so plainly; do not trade away the fans for it |
| T10 | 12 V supply | Compare real 200 W and 300 W class parts, or two smaller ones: price, stock, height, heat, heat path. Do not pick one with no confirmed seller |
| T11 | Height | 32.2 mm before plugs does not fit 32 mm. Show right-angle plugs or side-by-side boards, using datasheet heights |
