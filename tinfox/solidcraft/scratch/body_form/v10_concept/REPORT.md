# Tinfox Body v10 — Round 4

**Form brief**
- **Gesture:** Low, board-height fuselage with low chine crease, inward-leaning flanks, flat utility deck, sculpted forward neck.
- **Datums:** `Y=0`, `ZF=-76.63`, packs `PF=-56.35/PT=140.8`, front bulkhead `X=168`, `free9.npz≥5.25 mm`.
- **Section:** `R14` bilge/45° keel to crease `Z=16`, `4.2°` tumblehome, continuous `R1=18` shoulder, flat top; G1 S-curve plan (`R_S=91.5`, `X=52..164` to `Y=62`).
- **Radii:** `R1=18` shoulder, `R2=8–16` neck/cap/pad, `R3=1–3.5` breaks.
- **Splits:** Horizontal `0.4 mm` reveal `Z=72.0/72.4` (`Skin`/`Shell`); vertical `0.8 mm` front bulkhead `X=168` (`Cowl`).

**`ZT`:** `95.98 mm` (44.8 below packs), set by `layout_belly_top.json` `top_profile` (clears Orange Pi pull `86.0`; dado floor `80.26>77.45`).

**Width by height (mm):** `-77..-62` bottom `128.9`; `-62..16` fans (`97.9+2.4`) set crease `200.6` at `Z=16`; `16..51` `UpperPlate` (`95`) allows `4.2°` lean (`200.6→195.5`); `51..72` PCBs (`195.5→192.4`); `72..96` lean+`R1=18` (`192.3→152.8` deck).

**L2 head & neck:** Base `(320,53.5)`, `L2_PITCH=15°`, collar top `95.6≤ZT`, `3 mm` air gap on base (`s=0..24`), head/window (`24..65`) and `-6°` cone clear. Optical center `(363.0,42.0)` (`339.4` above ground `-297.4`) sees ground from `X=232.7` (`-6°`, `6.5` behind feet `239.25`) and `X=272.0` (`0°`). Lofted 4-section neck bolts at `X=168` (`4×M4` ISO 4762, `Ø12.7` grommeted port); collar has two M4 guard lands.

**C1 build:** Level shoulder pad `(140,-39,95.98)`, scan `125.78`. Blocked: `50.9°` (`PackLeft 26.2°`, `PackRight 24.7°`); tracks/blocks `0°`; `309.1°` clear. Two-tone flush cap closes `X=168`.

**Sweep clearances (`≥5.25 mm`):** Skin `6.03`, LowerSkin `10.00`, Shell `13.7`, Neck `7.44`, L2Cup `8.00`, C1/Pad `13.88`, NoseCap `10.05`, FrontCover `6.35`, CamBox `6.55`, StopCap `7.67`, RearCover `10.35`, RearPad `7.79`, RearStopCap `7.03`.

**Parts:** `Shell` ASA(1), `SkinL/R` ASA(2), `Cowl` ASA(1) (+`NoseCapLow` ASA(1) C1), `BottomPanel` Al-5052(1), `Front/RearCover+StopCaps` ASA(4), `Inlet/ExhMesh` SS(2), `TrackL/R` Al-6063(2), `Radio/GnssBlock+Knobs` ASA(4), `CamPane` PC(1), `Grommets` EPDM(3–4), `L2Bracket` Al(1).

**Unmet/notes:** 0 SolidCraft errors; vents `13,877`/`9,453 mm²`. Logic PCB corner `(134.7,-76.5,58.5)` sits at bare `D=4.35 mm`, so its tip remains exposed under the skirt to keep `≥5.25 mm`.
