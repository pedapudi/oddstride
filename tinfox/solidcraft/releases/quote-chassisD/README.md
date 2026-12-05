# Chassis D fabrication quote

Quote one robot using the quantities below. All dimensions are millimetres. The crown, access door and board rack STLs include corrected seating clearances. [Shared-model checks](../../REPORT.md#phase-2-chassis-d)

## Metal parts

| Files | Qty. | Material and operation |
|---|---:|---|
| [End frame](end_frame.step) | 2 identical | CNC 6061-T6. The rear frame is the front part rotated 180° about Z. |
| [Spine hat flat](spine_hat_flat.dxf) and [formed reference](spine_hat_formed.step) | 1 | 5052-H32, 2.50 mm. Two 90° bends down, R3 inside. Formed section is 50 mm wide. |
| [Spine closure flat](spine_closure_flat.dxf) and [formed reference](spine_closure_formed.step) | 1 | 5052-H32, 2.50 mm. Two 90° end flanges up, R3 inside for the quote. Formed height is 24 mm. |
| [Pack bridge flat](pack_bridge_flat.dxf) and [formed reference](pack_bridge_formed.step) | 1 | 5052-H32, 3.175 mm. Two opposing 90° bends on the 47 mm central tongue, R3.175 inside for the quote. The two outer rail fingers stay flat. |
| [Pack capture](pack_capture.step) | 2 gates and 2 pins | Cut 2.8 mm 301 stainless gates with Ø1.70 mm bores. Pins are Ø1.68 × 6.30 mm stainless. Gauge swing and capture with the pack installed. |

The end-frame STEP includes fitted X-axis M4 clearances and socket seats, Ø4 mm dowel bores, and the original roll interfaces. Quote the two X-normal and two Z-normal setups. Preserve the bearing and roll-stop datums. Include the spine seam fixture and joining operation as separate quote lines.

The flat DXFs use the listed inside radii and a provisional neutral-axis K-factor of 0.42. CUT contains the outline and flat cuts. BEND_UP and BEND_DOWN are centre lines viewed from the top of the flat as drawn. POST_BEND shows hole locations for quotation. Keep that layer out of the laser toolpath. The lower closure holes approach the bend and the first bridge M4 row meets its lower bend. Confirm post-form drill and screw seating access, the closure-to-hat corner fit and the bridge tongue reliefs with the brake supplier. The formed closure and bridge references show the nominal sharp-corner envelope. Re-develop for the selected tools and stock before cutting. The two bridge gate-pin seats are blind Ø1.70 mm features drilled from above. [Flat generator](make_flats.py)

## Hip carrier

The [hip carrier STEP](hip_carrier.step) is a separate limb quote item. Quote four identical parts in CNC 6061-T6. Use the stock journal, bore and flange setups. Contour the eccentric saddle allowance from the outside. Open the common windows from the four radial sketch directions with straight tools. The main port corners are R4. The upper CAN exits use an R3.15 scallop. The stock bolt pattern takes ISO 4762 M3 screws. The model retains both RS02 clockings on that pattern. This part is outside the 17-piece body count.

## Printed parts

Each STL contains one closed solid oriented at Z = 0. Print one of each. The dimensions show the occupied X × Y bed area before brims or supports.

| STL | Qty. | Material | Orientation |
|---|---:|---|---|
| [Pan](pan.stl) | 1 | ASA | Parting rim down, integral races toward the bed. About 308 × 235 mm. Support the comb overhangs with removable supports. |
| [Crown](crown.stl) | 1 | ASA | Lower seam and gland lands toward the bed. About 229 × 235 mm. Use removable support at the relieved wings and preserve the door pilots. |
| [Access door](access_door.stl) | 1 | ASA | Inner flange toward the bed, curved face up. About 183 × 84 mm. Check the four seated screws after support removal. |
| [Bay shell](bay_shell.stl) | 1 | ASA | Pocket up. About 122 × 195 mm. Support the shoulder wherever the shell extends beyond the lower well. |
| [Bay lid](bay_lid.stl) | 1 | ASA | Rim down. About 121 × 194 mm. Clear the two socket lands. |
| [Optics carrier](optics_carrier.stl) | 1 | ASA | Lidar seat down, arm length in the layer plane. About 158 × 96 mm. Support the arm and preserve the seat datum. |
| [Pack receiver](pack_receiver.stl) | 1 | PETG-CF | Flat, rail span parallel to the layers. About 65 × 156 mm. Gauge both rails with actual packs. |
| [Board rack](board_rack.stl) | 1 | PAHT-CF | Base down. About 142 × 142 mm. Clear the terminal and fastener openings after printing. |

The body has 17 fabricated pieces plus 44 ISO 4762 socket-head screws, 26 M3 × 10 and 18 M4 × 16, and four locating dowels. Reuse the sensor fascia and existing sensor hardware. Packs, boards, limbs and wiring sit outside this body quote.
