# Follow-up: exterior form language for the chosen internals

The hard rules from the first brief still apply: write only in `out/`, no SolidCraft, KiCad or heavy jobs, no git changes, no network, and no robot or brand names. Write early and update as you go.

Your three plans differ mainly inside. Their exteriors look alike: a rounded tray with the same tapered neck. The owner's complaint is how the body looks: "boxy and bulky", "not elegant". So, with the internals of your recommended plan (the rounded tray, with end-frame breakouts as an option), ideate the outside.

1. **Three to four distinct exterior form languages**, each a coherent family across body, pack dock, neck and head. Make them genuinely different in primary gesture, for example:
   - a continuous side "keel" line from the tail to the head;
   - a body that reads as two volumes (pack dock and fore-body) joined by one shoulder line;
   - a crowned roof with a strong lower chine and a recessed belly;
   - a family whose neck and head grow out of the body's shoulder rather than its front face.

   For each one:
   - draw a side elevation, a plan view, a front three-quarter outline (a simple isometric projection of the key section curves is enough) and the front view, to the same scale as before. Name them `out/form_<name>_{side,plan,iso,front}.svg`;
   - state the master profile, the radius family (R1/R2/R3) and the section language;
   - say how the packs are made to belong: shoulder lines meeting the pack faces, a pack-dock collar, reveals;
   - say where the split lines go for the top shell and the bottom panel;
   - describe the head as a crowned collar holding only the L2 base, with an air gap;
   - describe how the C1 build closes the front.

   Keep the flat T-track top band, though its edges may crown slightly. No saddle: nothing dips and rises again between the packs and the head.
2. **The neck.** Two or three neck variants for the preferred family:
   - root position and section;
   - how it carries the load into the front end frame;
   - how it stays clear of the front leg sweep;
   - how its section transitions into the collar as one guided loft.

   Sketch them in `out/neck_<name>_side.svg` and `out/neck_<name>_plan.svg`.
3. **Ranking.** Rank the families for elegance (one clear gesture, consistent section, calm transitions), utility (flat surfaces, service access) and build effort (pieces, prints, no undercuts). Recommend one, and give the CAD parameter table for it.

Add these as a new section, "Exterior form", at the end of `out/IDEAS.md`, under 1200 more words. Final message: under 200 words, with the families in one line each, the recommendation and the new file paths.
