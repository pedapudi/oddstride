# Desk research in place of bench tests

The owner has a fixed 36 V supply and a generic multimeter, and asked (2026-12-09) for "more research to avoid needing to do so much bench testing". These notes record what published sources settle, so the test board's plan (`testbed/TEST-PLAN.md`) can drop the tests they cover.

| File | Question | Replaces |
|---|---|---|
| `TPS48111-WAVEFORMS.md` | Do TI's published measurements validate the hot-swap model's enable level, short-trip delay, turn-off and BST behaviour? | Test board H1, H4, H5 (scope and adjustable supply) |
| `M18-SIGNALS.md` | What do an M18 pack's J1/J2 contacts carry; does the pack cut itself off; is FORGE discharge data published? | The J1/J2 probe and the pair discharge to 2.5 V per cell |

Both were written by research agents on 2026-12-09 from the sources cited, and reviewed by the coordinator. Hobby sources are marked as such. No file in the repository was used as a source beyond the design files named.
