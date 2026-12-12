# Studio renders: sensor fascia moved up and compact with the lidar body (owner request, 2026-12-05)

Owner, verbatim: "generate studio renders with codex moving the sensor fascia higher up and more compact with the lidar body".

**Hard rules:** no git commands; no sudo; stop processes only by PIDs you started; do not write `parts/`, `frames/`, `assemblies/`, `params.json`, `build/` or other agents' scratch folders (`scratch/delegate/harness-opus2/` is in use; read only). Write only `scratch/fascia_high/` and `renders/fascia_high_*.png`. Never touch `fusion_native/`, `/home/sunil/git/oddstride/electronics/`, `AGENTS.md`. No design-brand names. Keep it short: images for the owner to judge the look, not new analysis.

Project `/home/sunil/git/oddstride/tinfox/solidcraft` (SolidCraft, CLI via `bin/sc`, see GUIDE.md). Parts: `parts/sensor_fascia.json` (fascia, bezel, camera window), `parts/chassis_d_optics_carrier.json` (holds the cameras), `parts/head_cradle.json`, `parts/lidar_puck.json` (lidar seat Z 121.29 mm). The previous fascia study is in `scratch/fascia_alts/` with renders `renders/fascia_alt_*.png`; reuse its private-assembly method, camera, lighting and materials so the images compare directly with `renders/fascia_alt_a_studio.png` (current).

**Keep the body form unchanged** (rectangular bay, lid Z 112, lidar seat Z 121.29, legs, packs). Move only the sensor fascia with its cameras (and the optics carrier as needed to hold them) upward so it sits directly with the lidar body as one compact sensor group at the front of the lid: the fascia's top close under or around the lidar's base, cameras facing forward, the window unobstructed by the lid, packs and lidar. Keep the fascia's face shape and edge radii (same form language); shrink its width only if the higher position allows (state the half-width). Two variants:
- **H1:** fascia directly below the lidar puck, its top edge meeting the lidar base, centred on it.
- **H2:** fascia and lidar as one compact stack: the fascia wraps the front of the lidar base (a short collar), lidar on top.
The cameras' forward view must not be blocked by the lid or the front legs; state the camera height above ground in standing and the downward view angle to the ground ahead, if the camera model gives a vertical FOV.

Render for each: the three-quarter studio view (same as `fascia_alt_a_studio.png`), a straight front view, and a side view. Then `renders/fascia_high_compare.png` with columns current (A, from `fascia_alt_a_*`), H1, H2 and rows for the views, labelled with fascia height and half-width. Open each image yourself and confirm it shows the intended geometry.

Final message under 120 words: image paths, camera heights, fascia sizes, anything not produced.
