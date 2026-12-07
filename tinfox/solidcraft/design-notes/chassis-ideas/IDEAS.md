# Tinfox chassis concepts

**Recommendation.** Build the rounded tray first. It brings the roof down 37 mm from round 3, preserves the flat working surface, and isolates the L2 on a removable mount. Develop the end-frame breakout layout alongside the breakout board revision. Adopt it if the installed fuses can be pulled through the belly opening and both carriers clear the roll motors. The upright PDN2 needs a larger electrical and thermal redesign.

All dimensions are in mm. The sketches hold DL at 56.7 and show the current RS06 legs at stand. Bare-body length is about 382, from the rear closure near x = −191 to the camera nose at +190.5. The removable L2 reaches x ≈ 378. The x = 0 sections cut the chassis and project the aft legs and packs. Board and shell outlines are packaging proposals. The dashed C1 and flush cap replace the entire L2 module.

## Rounded tray

A flat roof runs forward from the exposed packs over a broad shoulder and a lower tray that rounds into a narrow belly. A straight reveal at z = 49.25 meets the rear pack-bridge datum. The section is **200.6 wide × 164.6 high** at midbody, with an R18 shoulder, R8 secondary blends and R0.8 edge breaks. The fan outer edges at |y| = 97.9 plus 2.4 wall set the broad band. Existing breakout capacitors at z = −71.45 set the −76.625 floor and 100-wide flat belly. A roof at z = 88 depends on moving the track over lower component bands. Preserve the four mounting levels. Move logic 6 aft and 5 left provisionally, move the Orange Pi 5 inboard, and trim the front plate and web to the resulting mount pattern. The 194-wide frame and pack bridge remain local to their joints.

The neck leaves the front face with a 68-wide root and tapers to 40 between the front limbs. In the C1 build a flush cap closes the root and C1 sits on the right shoulder at z = 88. The separate pack docks leave the battery sides and latches exposed. Bolt the board carriers and pack bridge to the frames, connect the internal harness, then fit the skins, belly and roof. The L2 load goes into the front frame through its mount. The principal limits are the fan width and breakout depth. Verify the revised logic mounts against the sweep and measure the track fastener and header extraction space.

[Side](rounded_tray_side.svg) · [Plan](rounded_tray_plan.svg) · [Middle section](rounded_tray_section.svg)

## End-frame breakouts

A raised central belly leaves the lower part of the body shallow between its end frames. Rotate the two identical breakouts to face inward on transverse carriers just inboard of the roll cans. Each occupied zone is about **25 along x × 93 across y × 76 high**, at |x| = 90–115 and z = −57 to +19. The 91-wide PCB fits across the central bay, and the proposed 74 board dimension sets pocket height. The layout retains the upper boards and uses one side fan for intake and one opposite for exhaust. Their 25 depth and the PDN's 130 width set the **190-wide** section. The core's z = −57.45 lower extent sets the **−62.625** middle floor. With roof z = 88, middle height is **150.6**, with a local drop to the existing camera at the front. Use a flat roof, R16 shoulder, R7 secondary blends, R0.8 edge breaks and a 116-wide belly. The straight side split is at z = 18.

The L2 neck extends from the same frame land, with a 65-wide root and 38-wide waist. C1 and the blank use the rounded tray interfaces. The packs overhang the narrower body by about 2.4 per side on the fixed docks. Fit both carriers and thread the short leg harnesses before closing the skins. Withdraw the belly panel to pull fuses toward the center. Unbolt a leg to draw out slack for plug removal. The hard limit is the connector, fuse and cable volume at the inboard ends of the roll cans. Cutting the wheelbase would also bring the front leg sweep into the upper logic bay, so leave frame spacing fixed for this comparison.

[Side](end_breakouts_side.svg) · [Plan](end_breakouts_plan.svg) · [Middle section](end_breakouts_section.svg)

## Upright PDN2

A 170-wide section carries a flat roof at z = 70, leaving the rear packs visibly wider than the body below. Turn a shortened PDN2 up on a longitudinal plate along the right side. Its 121 × 76 PCB occupies x = −118 to +3 and z = −28 to +48, with a roughly 41-deep fitted envelope across y. Mount logic at x = 6–118, PCB face z = 33, and place the Orange Pi crosswise just ahead of the packs beside PDN2. Keep the end breakouts horizontal and shift the core face down to z = −43 so it clears the upright assembly. Width comes from 60 × 25 fans ending at |y| = 81 plus wall, with about 1 of spare width per side. Height is **146.6** to the existing belly floor. Use a flat roof, R14 shoulder, R6 secondary blends, R0.8 edge breaks and a 100-wide belly. The side split is at z = 35.

The neck starts below the roof, with a 60-wide root and 36-wide waist. For C1, the flush front cap pairs with a local 18-high shoulder seat. The pack bridge carries a 12.4 overhang per side and leaves both pack release paths open. Fit the upright plate from below before the belly closes. The roof lifts for logic, compute and peripherals. The hard limits are 1.25 below the rear deck, 3.15 to the rear roll can in x, and live-terminal, plug and fin clearance. Put frequently accessed PDN2 interfaces in the portion ahead of the packs, or face them into the belly opening. Reroute the heat sink fins across the duct and move the old outboard mounting ears into the PCB footprint. Confirm clearance around the core's brake heat sink and logic supports using populated geometry.

[Side](upright_pdn2_side.svg) · [Plan](upright_pdn2_plan.svg) · [Middle section](upright_pdn2_section.svg)

## Common interfaces and CAD starting values

| Parameter | Value and basis |
|---|---|
| Frame and sweep | `DL=56.7`, `hip_x=±250.25`, `roll_y=±68`, `frame_inner_x=±160.8`, `frame_outer_x=±173.8`. Check ≥5.25 against `free9.npz` and the continuous pose sweep. |
| Pack limits | `pack_x=[−190.95,−56.35]`, `pack_abs_y=[11,97.4]`, `pack_z=[51.9,140.8]` from the existing docks and 134.6 × 86.4 × 88.9 envelope. Keep both top-access hot-swap paths. Verify the real latch and extraction travel. |
| Roof and track | Start with `roof_z=88`, `skin_t=2.4`, `reveal=0.8`, `track_y=±32`, `track_x=[−49,106]`, and a 19.45 × 9.725 open dado for 19.05 × 9.525 flush 1/4-20 track. Local parts under these track bands rise to about z = 71 before plug reserves. Place bosses outside pull paths. The legacy z ≈ 96 rail envelope is optional. |
| Neck and L2 | `root_x=174`, `L2_seat=(314,0,54)`, `pitch=15°`. Start with four ISO 4762 M4 fasteners on a metal-backed frame land, 12.7 cable bore subject to connector fit, and two future M4 guard lands. Ø75 × 24 base, 65 overall, recessed 32-wide U-window, 3 radial air gap to an open collar. Mount via four M3 screws on Ø51 with ≤6 engagement. Keep the rotor and window exposed. |
| C1 and camera | `C1_seat=(145,−42,88)`, level, with 55.6 square base, Ø50 rotor and scan at z = 117.8. Use the 43 square M2.5 pattern with ≤4 engagement. `camera_lens=(184,0,−59.8)` denotes the stereo midpoint. Reserve 85 × 24 × 18, pitch down 5.38°, and ray-check both lenses through the belly window. |

Loft each visible part from one tangent master profile using two to four linked sections. Start with a pack-bridge section, the x = 0 master and a narrow front section with local relief for the roll cans. Round the continuous perimeter before shelling. Use flat print faces and straight-tool access to cavities and track dados. The roughly 322-long side pieces need a long bed or a split at an end closure. Seat ISO 4762 heads on flat lands with metal backing at structural joints. The round 3 exterior list has ten primary fabricated pieces, including its sensor bracket or cap. On that scope the tray uses eight in L2 or seven in C1, by combining the end covers with their stop closures and dropping the separate cowl. The end-breakout version adds two carriers. The upright version replaces the flat PDN2 carrier one for one. These estimates assume one piece per side and exclude common frames, accessory mounts, track, pane, mesh and fasteners.

Round 4 correctly separates the roof and lidar heights. Its full-width fan band leaves most of the central side silhouette in place. Its generator joins the neck loft to a separately rounded cup and guard ears, which risks a visible discontinuity. Use a single guided loft into the collar and check the end-frame load path. The v9 clearance report already flags the upper plate and a logic corner, so a shell-only clearance pass is insufficient.

With the 15° L2 pitch the theoretical lowest ray in −6° mode crosses stand ground at x ≈ 227, about 12 behind the front feet. Ray-check the collar, neck and legs before quoting coverage. The packs alone occlude about 50° of C1 azimuth at the proposed seat. Include rail-mounted accessories, antenna and legs in the CAD check. Run the fan pressure and temperature check with seals and mesh fitted. Verify two CSI routes to the Orange Pi, one sub-GHz radio, GNSS and a spare compute route. Keep frequent connectors and fuses reachable with one access panel off. Use pliers for power-board plugs. The compact reference packing density is 0.308 on 6.27 L net. Recompute it for each revised usable bay after subtracting ducts and keep-outs.

## Exterior form

Keep the rounded-tray internals, 60 × 25 fans, pack receivers and belly camera. The drawings retain DL = 56.7 and the stand geometry. Where a fan reaches |y| = 97.9, the shell still needs about 200.6 overall width. The upper flanks and the area below the fans provide room to change the silhouette. All four tops carry the same flush tracks. The exposed packs step down to the flat roof at z = 88. The upper neck rail descends from the roof to the collar crown. Each collar supports the L2 base only and leaves a 3 mm radial air gap around it.

### Continuous keel

Use the side silhouette as the master. A line at z ≈ 15 under the packs and fans rises to z ≈ 46 at the front and continues into the deep neck root. Use a flat upper band, sloping flanks and a rounded turn under the fan. R1/R2/R3 are 16/7/0.8. The pack dock is a thin continuation of the flank beneath the exposed latches. Run the lid split above the keel line at z = 54 and the belly split on the recessed perimeter. The neck carries the rising lower edge into a long-backed crowned collar. A C1 cap closes the neck foot with the same rising line across its face.

[Side](form_keel_side.svg) · [Plan](form_keel_plan.svg) · [Three-quarter](form_keel_iso.svg) · [Front](form_keel_front.svg)

### Pack dock and foredeck

Use two plan profiles linked by the shoulder datum at z ≈ 52. A shallow collar ends under the pack faces at z ≈ 55. A vertical 0.8 reveal at x ≈ −56 separates it from the broad foredeck. Keep the foredeck section flat and fuller across its upper shoulders. R1/R2/R3 are 16/7/0.8. Split the removable lid at z = 53 and close the belly along its flat perimeter. Continue the broad upper plane into a shallow visor with a short crowned collar. A flush oblong blank takes the visor's place for C1. Verify that the pack latches and both removal paths clear the collar before fixing its lips.

[Side](form_dock_side.svg) · [Plan](form_dock_plan.svg) · [Three-quarter](form_dock_iso.svg) · [Front](form_dock_front.svg)

### Crowned shoulders

Use the plan perimeter and a transverse master with a 110-wide flat track band. Roll the broad shoulder into a horizontal chine at z ≈ 15. Below the fan band the side turns into a 100-wide recessed belly. R1/R2/R3 are 20/9/0.8. Carry the shoulder tangent into the pack dock at the receiver height. Let the rectangular packs read as removable from that ledge. Put the lid split at z = 47 below the turn of the shoulder and recess the bottom split above the belly rim. The neck picks up the shoulder crown and ends in a round-backed collar. A shallow cap restores the closed front for C1.

[Side](form_crown_side.svg) · [Plan](form_crown_plan.svg) · [Three-quarter](form_crown_iso.svg) · [Front](form_crown_front.svg)

### Shoulder extension

Use an asymmetric master in plan. The left shoulder extends forward into the neck while the opposite edge closes around the C1 land. The offset start of the neck curves back to the centered head. R1/R2/R3 are 18/8/0.8. Keep the rear bilateral so the two receiver lips share one line across the pack faces. The section rolls off the flat track band into drafted flanks. Split the top at z = 48 and the belly at the lower rim. Carry the offset shoulder into the rear of the crowned collar. In the C1 build an asymmetric flush cap closes the left root and leaves the sensor on the right.

[Side](form_shoulder_side.svg) · [Plan](form_shoulder_plan.svg) · [Three-quarter](form_shoulder_iso.svg) · [Front](form_shoulder_front.svg)

### Neck options for crowned shoulders

The centered neck bolts into a metal-backed front-frame land. Its broad root puts the L2 load between the roll motors. The waist passes over the inboard part of the leg sweep. The left shoulder neck shares the same collar and sensor pose. It bolts to a left-biased metal saddle spanning the front frame. The offset adds torsion at the saddle and the curved rails keep the lower inboard corner above the sweep as the section moves to center. In both, loft four rounded sections along paired top and side rails into the collar as one solid. Open the cable route from the rear or base face. Fit the four base screws from that accessible face.

[Centered side](neck_center_side.svg) · [Centered plan](neck_center_plan.svg) · [Left shoulder side](neck_offset_side.svg) · [Left shoulder plan](neck_offset_plan.svg)

### Ranking and CAD starting values

| Rank | Elegance | Utility | Least build effort |
|---|---|---|---|
| 1 | Crowned shoulders | Pack dock and foredeck | Continuous keel |
| 2 | Continuous keel | Crowned shoulders | Crowned shoulders |
| 3 | Shoulder extension | Continuous keel | Pack dock and foredeck |
| 4 | Pack dock and foredeck | Shoulder extension | Shoulder extension |

**Choose crowned shoulders with the centered neck.** The shoulder rounds the fixed width into a single section while leaving both tracks accessible. Estimate eight primary fabricated pieces for the keel, crown and shoulder L2 builds, with one piece per side. The pack dock adds two trim pieces and latch access work. The keel has simpler side tooling. The crown lid prints from its flat rim with support inside the shoulder if needed. Machine the offset saddle from the front and top and check its torsional load. Use straight-tool access from the split faces and keep the neck independent of the lid.

| Parameter | Starting value in mm and basis |
|---|---|
| Body | `roof_z=88`, `roof_flat_w=110`, `fan_band_max_w=200.6`, `chine_z=15`, `belly_w=100`, `belly_z=−76.625`. Keep 2.4 skin at the fan and 3 over buried reinforcement. |
| Interfaces | `top_split_z=47`, `reveal=0.8`, `track_y=±32`, `track_x=[−49,106]`, `dado=19.45×9.725`. Recheck the lid against the mounted header and cable. |
| Center neck sections | `(x, y, width, z-low, z-high)` = (174,0,68,51,87), (227,0,40,58,86), (273,0,36,54,85), (296,0,58,40,84). Neck R1/R2/R3 = 10/4.5/0.8. |
| Left neck sections | (162,38,52,56,87), (213,21,44,62,86), (267,3,36,57,85), (296,0,58,40,84). Start both roots with four ISO 4762 M4 screws into a frame-backed land. |
| L2 and C1 | `L2_seat=(322,0,42)` at 15° down. Ø87 crowned collar, Ø81 opening around the Ø75 base, with the rim at most 12 forward of the seat. The window starts 24 forward and stays clear. `C1_seat=(145,−42,88)`, level, with a flush front blank. |

In the coarse `free9.npz` screen, the centered neck and collar sampled about 8 mm minimum and the left neck about 7 mm near its root. The map ends at x = 326. Check the complete loft, collar and sensor against the continuous 5.25 sweep requirement. Ray-check the lowered L2 and both belly camera lenses. Verify hot-swap clearance, track screw depth and air paths with the shell installed.
