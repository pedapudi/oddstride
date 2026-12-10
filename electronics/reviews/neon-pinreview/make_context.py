"""Write REVIEW-CONTEXT.md for one board: purpose, subsystems with their goals, and every part with its pins and nets."""
import csv, sys, collections
from pathlib import Path

root, board = Path(sys.argv[1]), sys.argv[2]
bdir = {'pdn': 'electronics/pdn', 'pdn2': 'electronics/pdn2', 'logic': 'electronics/logic',
        'breakout6': 'electronics/pdn/breakout6'}[board]
E = root / bdir

PURPOSE = {
 'pdn': "The motor core (board 1, six layers, about $800 an order). It takes two M18 packs in series (10S, 28-42 V; "
        "the board is rated for 10S-14S, 28-58.8 V, D1a/D96) on two M5 posts, protects against reversal and plug-in spikes, "
        "switches the pack onto the motor rail through a hot-swap controller with current limit and a precharge stage, "
        "arms only through the arm/E-stop loop, cuts off at undervoltage (main cutoff by the INA237 BUVL written from BAT_ID; "
        "analog per-pack and whole-pack guards as backup, P60-P62), absorbs motor regeneration with a brake chopper, "
        "makes the auxiliary 5 V and master-power logic, and reports current, voltage, temperature and IO to the supervisor "
        "over an I2C link (through pdn2) on J_LINK_SIG. Motor power leaves to breakout6 through link pads; no CAN on this board (D74).",
 'pdn2': "Board 2. It takes battery power over the XT30(2+2) link from the core and makes 12 V with a non-isolated 100 V buck "
         "(LM5146) for the computers and the logic board, with overvoltage protection on the 12 V rail so a failed buck cannot "
         "put battery voltage on the computers, high-side enable (D81). It carries the 12V EXT outlet behind an electronic fuse "
         "(EXT12), and the I2C level shifters (BSS138) between the supervisor's 3.3 V bus and the core's 5 V link (pdn2 P23, D112).",
 'logic': "The logic board. 12 V in from pdn2; two 5 V buck banks and a 3.3 V LDO; the supervisor XIAO module with buttons, "
          "I2C to pdn2/core and an internal classic CAN bus (D83); four limb XIAO STM32C5 modules on spring contacts, each with "
          "its own motor CAN-FD transceiver and header (D73, D74, no isolation D81); a USB hub path for the Orange Pi computer "
          "(one-cable USB-C power and data) and two downstream USB-C ports; a 1 kHz sync fan-out; RGB data buffer; two PWM fan "
          "headers (D106). Pin use of the modules is in electronics/reviews/readiness/MCU-PINS.md.",
 'breakout6': "The motor breakout (board 4). Six XT30(2+2) motor power ports, each behind its own fuse, fed from the core "
              "through power link pads, with a far-end bulk capacitor. Power only: CAN runs from the logic board through the "
              "motors' own two ports (D73, D74). Boards are common to all robots (D43).",
}
GOALS = {  # what each subsystem must achieve; numbers live in the decision rows named
 'pdn': {
  'BATIN': "Bring pack power in on the M5 posts; block reversed polarity (LM5050 ideal-diode controller with TOLL FETs); clamp plug-in spikes so nothing downstream (notably the INA237, 85 V abs max) is exceeded (P08); bring in the middle wire and BAT_ID from the adapter on J_BAT_MID.",
  'HOTSWAP': "TPS48111 hot-swap controller with three HYG015 FETs and the 0.2 mOhm ASR shunt: switch the pack onto the motor rail, trip on overload after its timer and on short circuit at once, latch off; the trip levels and wait are pdn P36, P51, P56, P58 and D79.",
  'SEQ': "Arm/E-stop loop, precharge sequencing (DONE/ready signal, arm window P61), undervoltage cutoffs, and the per-pack (middle-wire) guards of P59-P62 including the REF3425 reference, LM2903B comparators, LM358B upper-pack level shifter and Q_LWEAK presence logic. Must never let the motors arm with a fault present, and must stop them at the guard levels.",
  'PRECHARGE': "Charge the motor-rail capacitance through resistors before the main FETs close, within the ready timing (sim7_precharge.py, revb REPORT section 5).",
  'MOTORBUS': "Motor-rail bulk capacitance, clamp and bleed; hold the rail during load steps and bleed it safely when off.",
  'LIMB': "Three power link pads to breakout6 (D62); carry the motor current.",
  'CHOPPER': "Brake chopper (rev B, P59): relative trigger (fires a set margin above the pack using DMMT5401 matched pairs) and an absolute backup level (LM4040A REF_CHOP, 0.1 % divider), LM2903B comparators, UCC27517 driver, HYG015 switch into the brake resistor bank; must clamp regeneration below the actuators' 60 V trip.",
  'AUX': "Auxiliary 5 V buck (+5V_PRI), master power switch and soft power logic, and the power/signal link to board 2 (pdn2).",
  'MONITOR': "INA237 current/voltage monitor (with BUVL undervoltage alert to FAULT_N), temperature sensor, TCA9534 IO expander, indicators; all on the I2C link to the supervisor.",
  'CAN': "Empty on purpose: motor CAN and its supply are on the logic board (D74, D81).",
  'MOUNT': "Mounting and heatsink holes.",
 },
 'pdn2': {
  'POWER': "From the link input (battery voltage, up to 58.8 V) make 12 V with the LM5146 buck; overvoltage protection on 12 V; high-side enable; the I2C level shifters and link connectors (J_LINK_SIG, J_PDN_TELEM_QWIIC).",
  'EXT12': "Electronic fuse and the 12V EXT computer outlet (XT30PW-F): current limit, fault behaviour, polarity.",
  'MOUNT': "Mounting holes.",
 },
 'logic': {
  'POWER_IN': "12 V input and wire taps; input protection.",
  'BUCK1': "5 V bank 1 buck: output level, current, stability, enable.",
  'BUCK2': "5 V bank 2 buck: output level, current, stability, enable.",
  'LDO': "3.3 V supply for the logic that needs it.",
  'USB_UP': "Orange Pi one-cable USB-C: power to the computer and hub upstream data; CC/role resistors correct.",
  'USB_PORT1': "Downstream USB-C port 1: VBUS switch/limit, CC resistors, data pair to the hub.",
  'USB_PORT2': "Downstream USB-C port 2: as port 1.",
  'USB_HUBS': "USB hub ICs: strapping, crystal/clock, supplies, port mapping to the limb modules, ports and upstream.",
  'SUPERVISOR': "Supervisor XIAO module: pin use per MCU-PINS.md, buttons, I2C pull-ups and link connector to pdn2/core.",
  'RGB': "External RGB data buffer: level and drive.",
  'SUP_CAN': "Supervisor internal classic CAN at 1 Mbit/s (D83): transceiver pins, standby, termination.",
  'SYNC': "1 kHz sync fan-out from the supervisor to the four limb modules.",
  'LIMB1': "Limb 1 STM32C5 module on spring contacts, its motor CAN-FD transceiver, supply, reset/boot, and USB to the hub.",
  'LIMB2': "Limb 2: as limb 1.",
  'LIMB3': "Limb 3: as limb 1.",
  'LIMB4': "Limb 4: as limb 1.",
  'CAN_OUT': "Motor CAN connectors (D74): pinout to the motor harness, one per independent bus.",
  'FANS': "Two 4-pin PWM fan headers each behind a PTC (D106): PWM switch, tach pull-up and series resistor, supervisor pins.",
 },
 'breakout6': {
  'LIMB': "Six motor ports XT30(2+2), power pins only, each behind its own fuse sized to the motor (D67 onward); polarity to the RobStride lead.",
  'LINK': "Power link pads to the core.",
  'FEED': "Far-end bulk capacitor on the feed (D54).",
  'MOUNT': "Board holes.",
 },
}

parts = list(csv.DictReader(open(E / 'parts.csv')))
subs = list(csv.DictReader(open(E / 'subsystems.csv')))
pins = collections.defaultdict(list)
for r in csv.DictReader(open(E / 'netlist.csv')):
    pins[r['ref']].append(r)
cols = [c for c in parts[0].keys()]

out = [f"# Review context: {board} ({bdir})", "", "## Board purpose", "", PURPOSE[board], "",
       "## Subsystems and what each must achieve", "",
       "| Subsystem | Title | Parts | Goal |", "|---|---|---|---|"]
count = collections.Counter(p['subsystem'] for p in parts)
for s in subs:
    out.append(f"| {s['subsystem']} | {s['title']} | {count.get(s['subsystem'], 0)} | {GOALS[board].get(s['subsystem'], '')} |")
out += ["", "## Every part, grouped by subsystem, with its pins and nets", "",
        f"Columns of parts.csv: {', '.join(cols)}. Pins are pad number -> pin name (from netlist.csv, if given) -> net.", ""]
for s in subs:
    out += [f"### {s['subsystem']}: {s['title']}", ""]
    for p in [p for p in parts if p['subsystem'] == s['subsystem']]:
        head = f"- **{p['ref']}**: {p.get('value','')} | MPN {p.get('mpn', p.get('part',''))} | LCSC {p.get('lcsc','')} | footprint {p.get('footprint','')}"
        out.append(head)
        if p.get('notes'):
            out.append(f"  - notes: {p['notes']}")
        pl = sorted(pins.get(p['ref'], []), key=lambda r: (len(r['pad']), r['pad']))
        if pl:
            pn = 'pin_name' if 'pin_name' in pl[0] else None
            out.append("  - pins: " + "; ".join(f"{r['pad']}{('/' + r[pn]) if pn and r.get(pn) else ''} -> {(r['net'] or '(no connect)')}" for r in pl))
        else:
            out.append("  - pins: none in netlist.csv")
    out.append("")
(root / 'REVIEW-CONTEXT.md').write_text("\n".join(out))
print(board, len(parts), 'parts,', sum(len(v) for v in pins.values()), 'pin rows ->', root / 'REVIEW-CONTEXT.md')
