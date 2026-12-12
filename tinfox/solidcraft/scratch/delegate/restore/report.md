Restored the six shared parts, removed the upper tray, and rebuilt the lite Frame B assembly. The rejected files are preserved in `scratch/h63_reference/`.

| File | Restored from | Confirmation |
|---|---|---|
| `enclosure.json` | Release archive, matching `today.json` | H 0, apex Z 113.0 mm, 310.8 g from measured STEP volume at the source PLA density |
| `head_cradle.json` | Release archive, matching `head_today.json` | 267.6 g, rounding to 268 g |
| `lidar_puck.json` | `before_lidar_puck.json`, matching the release | Z 100 mm seat, matches the reference view |
| `board_stack.json` | Release archive | Core and logic under the cover, computer power and bracket in the bay |
| `deck.json` | Release archive | 39 holes, Y ±100 mm |
| `a_deck.json` | Release archive, reproduced by the corrected `gen_parts.py` | 33 holes including both tabs |
| `upper_tray.json`, `frames/A.json`, `frames/B.json` | Saved frame lists with the tray entry removed | Tray and hardware absent from the rebuilt Frame B |

The body, cover, head, and lidar match visually. The front view auto-centers on the revised legs. [Side-by-side render](/home/sunil/git/oddstride/tinfox/solidcraft/renders/restore_side.png) · [Restore note](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/phase2-notes.txt:127)