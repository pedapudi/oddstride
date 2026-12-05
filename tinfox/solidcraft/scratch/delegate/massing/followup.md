# Follow-up: use the space under the lidar

The owner: "the space under the lidar should not be dead space. can you extend the lidar platform to reach the shoulders / width of the chassis so things can be carried in there?"

Apply to every variant (A, B, C), and add it as a parameter block in massing.py:
- Widen the forward lidar platform (deck extension) to the full body width at the front shoulders, as far forward as the front hip and roll-motor clearances allow.
- Enclose the volume between that platform and the front of the body as a usable bay: open or with a lid from above. State its usable size (L x W x H, litres) and what sets each side: roll-motor and thigh sweep at +/-62 deg roll, head and neck, lidar seat, and the scan plane.
- Show it as a light, distinct volume in the renders.
- Say whether moving one board into this bay (for example the Orange Pi or the computer power board) would bring the electronics to one level in a variant that needed two. Don't move anything; just report the fit.
- Re-render massing_studio.png, massing_side.png and massing_section.png, and add massing_plan.png (top view showing the bay, the packs and the boards). Report as before, adding a bay row to the table.

Also (coordinator): A, B and C each lengthened the wheelbase by 129 mm to fit the boards on one level. That is a major change the owner has not asked for. Re-derive with **today's wheelbase held**, and report the board levels needed: use the forward bay under the widened lidar platform for boards first, then two levels if still needed. Note that the logic board is being cut by about 20%, so report the area margin with today's logic board outline. Show the lengthened version only as a single extra panel labelled "+129 mm wheelbase", for comparison.
