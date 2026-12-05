# Follow-up 7: bay and lidar head as one form; a sculpted, cohesive body; wiring (owner, 2026-12-05)

Same hard rules as before. Owner: "The chassis mostly looks good. Can you let the front bay merge with the lidar pod better? Like a rectangle with a head which serves as the base for the lidar? And try to let the body look sculpted and cohesive in the design. Think through wiring considerations, too."

## Form
- **Bay + head = one part.** The rectangular front bay rises at its front end into a head that is the lidar's base: the lidar seat on the head's top at the Z the scan plane needs, the sensor fascia (cameras) on the head's front face. Plan stays rectangular with straight sides, the same width as the packs; no taper, wedge or triangle. The step from the bay's lid up to the head is a deliberate, tangent-blended rise in side view (a shoulder, not a separate pod), and the existing neck, collar and separate fascia parts go away where the head replaces them.
- **Cohesive body.** One master layout for the whole body: the tube's roll-centred section, the bay/head plan and side profile, the pack receivers and the belly pan all draw from shared construction geometry (common widths, a shared top line where it reads well, the same section language). One radius family across every exterior part: R1 shoulder, R2 blends, R3 edge breaks, stored as parameters. Split lines on flat boundaries or in reveals, never across a crown. Fasteners on flat lands. Colour for function only (body one colour, packs their own, lidar and sensors their own).
- Build each exterior part as one primary solid from a tangent master profile with one continuous R1 perimeter round before shelling and cuts. Do not join boxes, discs or bosses onto the exterior. If a round fails, fix the profile.
- Keep the bay's tuck fix from your last run (or redo it): the leg swept envelope + 2 mm bounds the lower outboard edges.

## Wiring
- Lidar (power and data cable to the Orange Pi) and the cameras in the fascia: route from the head down through the bay into the body to their board connectors, with bend radii, plug access, and a removable lid that doesn't trap cables.
- Re-check the harness from your last run wherever the bay/head change touches it (front breakout leads, front roll-joint loops, board positions in the bay).
- Cable exits through the body for every leg: grommets or glands at flat lands, sized to the bundle, sealed against dust.

## Checks
- Re-run the 698-pose sweep (`scratch/sweepD/joint_range.json`) on the final assembly, including harness loops modelled as bodies. Report contacts and the minimum gap.
- Mass, pieces and screws for the body against today's (the body only).

## Output
`renders/chassisD_studio.png` (today left, proposal right, same camera), `chassisD_side.png`, `chassisD_front.png` (head and fascia), `chassisD_open.png` (bay lid off, cables shown), `chassisD_harness.png`. Final message under 300 words: radius family, master-layout parameters, what changed, wiring routes, sweep result, mass/pieces/screws.
