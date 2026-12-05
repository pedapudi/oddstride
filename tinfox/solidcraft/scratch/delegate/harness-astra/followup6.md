# Follow-up 6: mechanical release (coordinator, 2026-12-05)

Same hard rules. The re-check found real failures; fix them at their cause and keep the harness passing.

1. **Thigh pockets: remove them.** The thigh is a structural leg part (46.1 MPa against 15 MPa print allowance). Restore the thigh to its stock geometry and give the cable route the space instead (anchor, bow or exit change), then re-run the harness checks.
2. **Pan raceway: make it add section, not remove it.** Form the raceway with walls standing up from the pan floor (or a rib along each side of the groove) so the pan's section modulus at the raceway is at least the original; show the 80 N handling stress ≤ 27 MPa (through-layer) and the stiffness.
3. **Crown vs thigh in 14 curb-transfer poses (353.86 mm³ overlap; fork plates touch the crown in 7):** these are real collisions. Trim the crown/pack-support edge to the thigh's and fork plate's swept envelope over all 698 poses plus 2 mm, and check the pack supports' load path after the trim (6 g bridge and finger stresses). Show 0 body-vs-leg overlap and the minimum gap.
4. **Part count 27 → close to the 12-piece DFMA body:** merge combs, clips and glands into the printed pan/cover/receiver parts they mount to (printed-in clips, combs and split-gland halves), keeping undercut-free prints and replaceable wear items only where needed. Report the count and screws.
5. Crown 21.8/27 MPa at 40 N: fine; keep.
Re-run: 698-pose leg sweep vs body, harness checks (standing, tucks, sweep), stresses. Update CHASSIS-D.md. Write `report-7.md` yourself if -o fails. Final message under 200 words.
