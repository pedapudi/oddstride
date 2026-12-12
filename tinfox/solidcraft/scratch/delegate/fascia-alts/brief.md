# Studio renders of the front sensor fascia alternatives (coordinator, 2026-12-05)

**Hard rules:** no git commands; no sudo; stop processes only by PIDs you started; do not write `parts/`, `frames/`, `assemblies/`, `params.json`, `build/` or any other agent's scratch folder (another agent is working in `scratch/delegate/harness-opus2/`; read only). Write only `scratch/fascia_alts/` and `renders/fascia_alt_*.png`. Never touch `fusion_native/`, `/home/sunil/git/oddstride/electronics/`, `AGENTS.md`. No design-brand names. Keep this short: the owner wants images to judge the look, not new analysis.

Project: `/home/sunil/git/oddstride/tinfox/solidcraft` (SolidCraft; CLI through `bin/sc`; see GUIDE.md). The fascia part is `parts/sensor_fascia.json`; the current studio render is `renders/chassisD_studio.png` (reuse its camera, lighting and materials so the images compare directly). Context for the alternatives: `scratch/delegate/harness-opus/notes.md` lines 16, 41-42, 73, 96-108 (the knee-plug cable bend at the front hip needs the fascia's lateral end at body |y| <= 85.16 mm near its back rim, x about 274, around the front pitch axis, in tucked poses).

Build each alternative as a private copy of the fascia in `scratch/fascia_alts/` (do not edit the shared part), install it in a private lite assembly (env `TINFOX_ASM_TAG=fascia_<x>`), and render:
- **A: current** fascia (half-width 100 mm, bezel 89, window 84), as the reference.
- **B: uniform trim**: half-width 83 mm, crown radius held at 629 mm (fs_rh fixed, not recomputed from the half-width), 24 mm edge radius kept, bezel and window moved inside (window about 74 mm half-width).
- **C: local relief**: keep the visible face at half-width 100; remove material only at the lower-rear lateral ends where the cable passes (the band |y| > 85.16 near the back rim, about r 50–58 from the front pitch axis), as a smooth scallop blended with the existing edge radius, on the hidden inner/back side as far as the geometry allows. No undercut, straight-tool or print-friendly.

For each: one studio three-quarter front view (same as chassisD_studio), one straight front view, and one low side close-up of the lateral end at the front hip, with the knee cable shown if the harness candidate geometry is readable from `scratch/topD/port_harness/` (otherwise without it, and say so). Then one comparison sheet `renders/fascia_alt_compare.png` (A, B, C in columns, views in rows, each labelled with its half-width and window width). Open each image yourself and confirm it shows the intended geometry before finishing.

Final message under 120 words: the image paths, the dimensions of each option, and any view that could not be produced.
