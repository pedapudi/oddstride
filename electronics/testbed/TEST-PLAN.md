# Test board ("testbed"): status

**On hold, 2026-12-09 (D116).** The bench tests are retired. Their plan assumed two adjustable 0–60 V supplies, a 0.05 % meter, a scope, freeze spray and hot air. The owner has a fixed 36 V supply and a generic meter. On review, the tests either repeated datasheet facts (`reviews/bench-research/TPS48111-WAVEFORMS.md`), measured bands that closed-form analysis and the makers' models already give (the rev B and P62 sense stages), or answered questions that normal running on Tinfox answers (actuator regeneration).

The owner still wants small, cheap boards ordered ahead of the main boards "if we can learn something from them in order to ensure the expensive PCB orders are going to work the first time". What this board should become, or whether other cheap boards serve better, is being worked out from the main boards' first-order failure risks. Do not order this board until that is settled.

Retired plan and its tools: `superseded/bench-plan/` (TEST-PLAN.md, PROCEDURES.md, predict_revb.py, predictions/). The board files (`parts.csv`, `netlist.csv`, layout) and the ESP-IDF firmware are unchanged.
