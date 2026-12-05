# Round 9: option A, generic fuses, serviceability

| # | Board | Item | Done when |
|---|---|---|---|
| M1 | pdn | Generic fuses (D37). Blow speed unknown: show each outlet against the slowest and fastest plausible fast-blow ceramic (UL 248-14: 135 % within 60 min, 200 % within 2 min) and against 6 x 30 mm fuses in 6.3 x 32 mm clips (do they fit, grip and stay cool). One value per outlet family where possible | Table; parts unchanged or fewer |
| M2 | pdn | Which shorts does each fuse itself have to break, and at what current, with the main switch working? Give the range, so the owner knows when the missing DC rating matters. A clip with a cover or insulator counts if it helps | Table |
| M3 | pdn | Drop every 'M18 packs give only 60 A' argument (owner: over 100 A). Reopen the K1 RS04 case: is the plug (XT30 or XT60) or the fuse the weaker part? State the answer; recompute the short-circuit estimate with tabless cells and the main fuse margin | Table |
| M4 | pdn, pdn2 | Serviceability (D40). Set and check in the files: finger and puller space around every fuse; plug spacing for a hand to grip and pull (XT30, XT60, USB-C, fans, links); board support near plugs so pulling does not bend the board; nothing tall in the way; cable bend room; label readable with the fuse in place. Cover the E-stop, link and battery plugs too. Use numbers from a source or a stated hand-size assumption. Include service order: which cover comes off first in Tinfox | Rules in `placement_notes.md` and a check; new board size if it grows |
| M5 | logic | The same D40 rules for its plugs | Same |
