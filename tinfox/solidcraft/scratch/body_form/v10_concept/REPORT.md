# Round 3 Concept Report

**Images:** `round3/studio.png`, `round3/side.png`, `round3/front.png`, `round3/top.png`, `round3/rear.png`, `round3/lowfront.png`.

**`ZT`:** `124.93 mm` (`L2_PITCH=10.0°`, `S_FACE=35.5`, `L2_PROUD=29.5`, `R_E=8.0`).

**Changes (items 1–3):**
1. **Vertical sides:** Removed `KZ_TAP` diagonal bevel. Above `Z_TOP_STEP=78.0`, `Skin` and `Shell` follow vertical plan `(X_TAP0=102.0, YS=100.3)→(XN=173.8, NHW=54.0)`. Between `Z_BOT_STEP=34.0` and `Z_TOP_STEP=78.0`, one horizontal flat step relieves vertically along `(X_LO=66.0, YS)→(XN, NHW)`; below `34.0`, full-width vertical `YS`.
2. **One shell line:** Extended `Shell` (`ZSB=84.0..ZT=124.93`) seamlessly to the raked nose face (`ShellCav` hollowing), with dark lower `Cowl` (`Z=37.5..ZSK=83.6`) below—one unbroken horizontal `ZSB=84.0` line from packs to nose face.
3. **Rear closure:** Added `RearCover` (`X=-190.5..-174.6`, `R47` arcs, `RearPadTop`+`RearPadLip` over rear cradle pad) and `RearStopCap` (`X=-207.2..-205.4`); verified in `rear.png`.

**Sweep clearances (`free9.npz`, target `≥5.25 mm`):** `Shell` `7.85`, upper `Skin` (`≥78`) `6.21`, mid `Skin` (`34–78`) `5.35`, lower `Skin` (`≤34`) `6.32`, `Cowl` `5.38`, `L2` `7.84`, `FrontCover` `6.35`, `CamHousing` `6.55`, `StopCap` `7.70`, `RearCover` `5.36`, `RearStopCap` `7.03 mm`.

**Body parts list:** `Shell` (ASA, 1), `Cowl` (ASA, 1), `SkinL`/`SkinR` (ASA, 2), `BottomPanel` (5052-H32 Al, 1), `FrontCover`/`RearCover`/`StopCap`/`RearStopCap` (ASA, 4), `TrackL`/`TrackR` (Al, 2), `RadioBlock`/`GnssBlock`/`KnobRadio`/`KnobGnss` (ASA, 4), `InletMesh`/`ExhMesh` (2), `CamPane` (glass, 1), `Grommets`/`GrommetB` (3), `L2Bracket` (Al, 1; `BlankCap` ASA, 1 in C1 build).

**SolidCraft errors (`render.sh`):** None.
