# Test board ("testbed"): status

**Dropped, 2026-12-09 (D116; owner: "dropping the old test board is fine").** Do not order it; the files stay as a reference. The order files in `tools/out/testbed/` are kept but are not to be uploaded. The one cheap board found worth ordering ahead of the main boards is a limb-socket coupon for the logic board's spring contacts, held until the logic board's pin-by-pin review is in.

Earlier status, on hold (D116): The bench tests are retired. Their plan assumed two adjustable 0–60 V supplies, a 0.05 % meter, a scope, freeze spray and hot air. The owner has a fixed 36 V supply and a generic meter. On review, the tests either repeated datasheet facts (`reviews/bench-research/TPS48111-WAVEFORMS.md`), measured bands that closed-form analysis and the makers' models already give (the rev B and P62 sense stages), or answered questions that normal running on Tinfox answers (actuator regeneration).

The owner still wants small, cheap boards ordered ahead of the main boards "if we can learn something from them in order to ensure the expensive PCB orders are going to work the first time". What this board should become, or whether other cheap boards serve better, is being worked out from the main boards' first-order failure risks. 

Retired plan and its tools: `superseded/bench-plan/` (TEST-PLAN.md, PROCEDURES.md, predict_revb.py, predictions/). The board files (`parts.csv`, `netlist.csv`, layout) and the ESP-IDF firmware are unchanged.
