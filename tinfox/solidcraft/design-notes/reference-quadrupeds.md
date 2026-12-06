# Reference quadrupeds: chassis notes (2026-12-06)

These are notes on how two commercial quadrupeds build their bodies, taken from public specifications and teardowns. They are facts and lessons for Tinfox, not an appearance reference. Tinfox's look is described by its own features (AGENTS.md).

Sources:
- [SPX] Simplexity teardown of the Go2: simplexitypd.com/blog/unitree-go2-quadruped-robot-dog-teardown (2025-07-17)
- [iFix] iFixit news teardown of the Go2: ifixit.com/News/109048 (2025-03-28)
- [UNI] Unitree Go2 product page: unitree.com/go2
- [BDA] Spot developer documentation, "About Spot": dev.bostondynamics.com/docs/concepts/about_spot
- [BDR] Spot developer documentation, mounting rails: dev.bostondynamics.com/docs/payload/robot_mounting_rails
- [BDS] Spot product page and spec sheet: bostondynamics.com/products/spot

## Unitree Go2 (about 15 kg, close to Tinfox's mass)

| Topic | What the sources say |
|---|---|
| Size | Standing 70 × 31 × 40 cm, crouching 76 × 31 × 20 cm, about 15 kg with battery [UNI] |
| Structure | "Aluminium alloy + High strength engineering plastic" [UNI]. A polymer chassis with dense ribs for stiffness, judged possibly under-designed for long-term high impact [SPX]. Machined aluminium motor housings [SPX]. Disassembly involves more than 60 fasteners plus glued and taped connections [SPX] |
| Neck | iFixit names it the weak point: the neck section is "fragile" and cracked inside during their stair test [iFix] |
| Actuators | Three per leg (roll, pitch, knee), the same motor model at all twelve joints, planetary reduction of about 6:1 [SPX]. Peak joint torque about 45 N·m [UNI]. Legs meet the hips metal on metal and are held by a plastic locking collar that is built to break first under overload [iFix] |
| Battery | 18650 pack, removed from the side by hand with a tool-free pinch-and-release double latch [SPX, iFix]. 8,000 mAh standard, 15,000 mAh optional [UNI] |
| Electronics | One main board covered in connectors and "buried beneath layers of armor" [iFix]. Connectors are glued and cables taped [SPX] |
| Cooling | Two axial fans blow across a central aluminium heat sink; the battery case has a mesh vent screen [SPX]. Heat-pipe cooling on the knee joints [UNI] |
| Sensors | Hemispherical lidar in the head ("chin"), held in a welded, anodized aluminium cage by a split collar with a spring washer for preload; the lidar is deep in the frame and hard to replace [SPX, iFix]. Wide-angle camera at the front [UNI] |
| Antennas | Wi-Fi and GNSS antennas sit at the board edge and radiate through the non-metallic chassis [SPX] |
| IP rating | Not stated |

## Boston Dynamics Spot (about 32.5 kg)

| Topic | What the sources say |
|---|---|
| Size | 1,100 × 500 mm, standing 840 mm, sitting 191 mm, 32.5 kg [BDA] |
| Actuators | Two per hip and one per knee [BDA]. The knee is driven from the hip by a ball screw and push rod (Boston Dynamics, quoted by IEEE Spectrum) |
| Sensors | No head and no lidar as standard. Five stereo camera pairs are built into the body ends and sides, giving 360° coverage to 4 m [BDA] |
| Payload | Aluminium rails along the left and right top edges take M5 T-slot nuts; an optional Ø4 keying pin fits at six positions [BDR]. Two payload ports, each a DB25 at up to 150 W [BDA]. 14 kg maximum payload; keep the payload's centre of mass between the hips; body-mounted payloads at most 190 mm wide [BDS] |
| Cladding | Much of the visible cladding is there to protect the robot while it moves through its surroundings (Boston Dynamics design talk) |
| Sealing | IP54, −20 to 45 °C [BDA] |
| Battery | 605 Wh, 58.8 V maximum [BDA]. How it inserts is not documented |

## Lessons for Tinfox

1. **Keep the head short and structural.** Go2's documented weak point is a slender neck. Neither robot carries its sensors on a long cantilever: Go2 puts its lidar in a compact nose just ahead of the front hips, and Spot builds its sensors into the body ends. A Tinfox head should continue the body shell's section, not hang off a thin neck between the legs.
2. **Mount payloads on standard rails, not custom bays.** Spot's two top-edge T-slot rails, with keyed positions and two power and data ports, carry every accessory. Tinfox could take its radio, GNSS, a later lidar guard and future modules on one common rail system with a single kind of fastener, instead of a dedicated pocket for each peripheral. This fits our DFMA and peripheral-routing rules.
3. **Service access is where Go2 falls down.** Its main board sits under layers of armour, with glued connectors and taped cables. Tinfox's rule (D40: plugs reachable with one panel off) is stricter, and it is the right one to keep.
4. **Batteries and cooling match.** Tool-free, hand-swappable packs (Go2 from the side, Tinfox's M18 packs from the top) and two fans over a central sink are already in the Tinfox design.
5. **Antennas behind plastic.** Go2 fits radios at the board edge and radiates through a non-metallic shell, the same rule as electronics/COMPUTE.md.
6. **Same actuator everywhere.** Go2 uses one motor model at all twelve joints, which supports the RS06 default on roll, pitch and knee: one spare-part type and one driver configuration.
7. **Make the joint, not the expensive part, fail first.** Go2's legs are held by a collar designed to break first. If Tinfox ever needs a fuse in a load path, put it in a cheap printed part rather than an actuator or frame.
