HARD RULES (read first)
- Write only under /home/sunil/git/oddstride/tinfox/solidcraft/releases/quote-frames/ (deliverables) and .../scratch/quote/ (working files). Do NOT run ./build.py or ./assemble.py and do not edit parts/, build/, params.json: another agent is rebuilding the shared build now. Build what you need by running part scripts with bin/sc into scratch/quote/ exactly as the first drop did (see the scripts already in scratch/quote/).
- No git commits or pushes. Never touch Fusion or fusion_native/. Do not edit ../../electronics or AGENTS.md. No sudo. CAD CLI only through bin/sc. No accounts or sign-ins. Do not delegate further. No design-company brand names in any text.
- Fundamentals, not brute force: every flat-pattern dimension comes from the part's own geometry via the native flat pattern or a stated derivation; never trace a mesh outline. State only what the model or its generator records; mark anything else "unrecorded".

TASK: second drop of quote shop files for the Tinfox frames. The first drop is in releases/quote-frames/ (README.md, NOTES.txt, TABLE.txt, A/, B/); its method and checks are in scratch/quote/ (read check.txt and the scripts there first, then releases/quote-frames/README.md). Follow the same method and formats.

Changes since the first drop: parts/deck.json and parts/a_deck.json changed (four M4 taps for tray bolts at X -40 and -25, Y +-62; outer board posts removed; lead slots kept), and there is a new part parts/upper_tray.json (6061 laser-cut plate 4.76 mm = 3/16 in, flat, common to both frames, 1 per robot).

Do
1. Re-export A/a_deck.dxf + .png and B/b_deck.dxf + .png from the current part scripts (DXF 1:1 mm, cut and bend lines on separate layers, tapped holes at tap-drill size, marked PNG keyed as in the first drop).
2. Add common/upper_tray.dxf + .png (laser cut; state hole types and counts: which are tapped, which plain; no bends).
3. Update README.md (rows for the decks; a new "Common to both frames" section with the tray row and its bought hardware: 4 x M4 x 70 ISO 4762 bolts, 4 sleeves 62.3 mm, 18 M3 spacers 6 mm, as recorded in the part/notes), NOTES.txt and TABLE.txt. Change the README title line from "first drop, current deck" to say the decks and tray are current as of this drop. Keep every other row as is.
4. One check at the end: re-import each new DXF (sketch.drawing_bounds or insert_dxf) and compare bounds and hole count with the part; append to scratch/quote/check.txt.

Final report under 200 words: files written, the three table rows, hole counts by type, anything unrecorded or that failed.
