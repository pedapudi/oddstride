# breakout6 bring-up plan (repeat for each of the two boards)

breakout6 is passive: link posts, six fused outlets, capacitors and the blown-fuse indicators. There is nothing to sequence. Bring-up proves that every outlet has the right polarity, that every fuse path conducts, that each indicator lights only when its fuse is open, and that the board holds current without heating.

## Equipment
- Bench supply: 0–60 V, current-limited.
- DMM.
- One XT30(2+2)-F or plain XT30-F lead with bare tails.
- A 1 kΩ / 5 W resistor as a dummy motor load.
- A spare ATO fuse of each rating fitted (20 A and 40 A).
- Optional: a 10–20 A electronic load and an IR thermometer.

## Probe points
| Net | Where |
|---|---|
| VBUS_MOTOR | the P_IN_PLUS post, or C_BRK_BULK + leg |
| PWR_GND | P_IN_MINUS or P_IN_MINUS_2 post, or any C_OUT - leg |
| VBUS_X30_k | outlet k pin 1, or C_OUT_k + leg |
| FLED_X30_k | the R_FUSE_X30_k pad toward the LED |

## 0. Unpowered checks, fuses removed
1. Check the marks against the silk:
   - every polymer capacitor's stripe (-) on the PWR_GND pad;
   - LED and 1N4148W cathode marks as placed by JLC;
   - fuse clips seated with their closed backs outward.
2. Measure resistance, P_IN_PLUS to P_IN_MINUS: open, apart from the capacitor charge ramp. It must not be a short. P_IN_MINUS to P_IN_MINUS_2: below 1 Ω.
3. Check each outlet k with fuses removed:
   - pin 1 to pin 2: open (C_OUT charge only);
   - pin 2 to P_IN_MINUS: below 1 Ω;
   - pin 1 to P_IN_PLUS: open;
   - pins 3 and 4: open to everything (D74).
4. Fit the fuses (20 A on RS02 outlets, 40 A on the others, per the legend). Outlet pin 1 to P_IN_PLUS must then read below 1 Ω on all six.

## 1. First power, current-limited
1. Mark the link cable or bench leads: + to P_IN_PLUS only (see breakout6-findings.md item 1). Check this with the meter before you bolt anything down.
2. Set the supply to 30 V with a 50 mA limit. Ramp it up.
   - Steady current: about 0 mA. The only DC path is the capacitor leakage; the indicator strings carry nothing while the fuses are intact.
   - At every outlet, pin 1 to pin 2 must read +30 V: the meter's + lead on pin 1 reads positive.
   - Every LED must be dark.
3. Raise the supply to 42 V, then to 58.8 V. The current must stay at about 0 and no LED may light.

## 2. Blown-fuse indicators
For each outlet k, with the supply at 30 V:
1. Pull fuse F_X30_k. Plug the 1 kΩ dummy load into outlet k (pin 1 to pin 2).
2. LED_FUSE_X30_k must light. The current is (30 - Vf - V_load)/100 kΩ, about 0.27 mA, rising to 0.57 mA at 58.8 V. VBUS_X30_k reads about 0.3 V, because nearly all the voltage drops across the 100 kΩ.
3. Unplug the load. The LED goes dark once C_OUT_k charges, because there is no current path. This is expected: the indicator works only with a motor plugged in.
4. Refit the fuse. The LED must stay dark, and the 1N4148W keeps its reverse voltage below 1 V when the outlet jumps back up.
5. Only outlet k may change; the other five LEDs must stay dark.

## 3. Current path, optional
Apply 10 A from P_IN_PLUS/P_IN_MINUS through each outlet in turn into the electronic load, at a low voltage (12 V is enough).
- The drop from P_IN_PLUS to outlet pin 1 is mostly the fuse: a few tens of mV at 10 A.
- After 5 minutes the clip and outlet temperatures must be stable.

The heat case (`layout/breakout6/NOTES.md`, 50 A even split, 18.7 K rise) needs the full motor set. Check it on the robot, not on the bench.

## 4. On the robot
Before connecting any motor, connect the link to the core's P_OUT posts (+ to +) and repeat step 1 from the core side. Then plug one motor and confirm that it powers.
