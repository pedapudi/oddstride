# Chassis D motor tail fit

The supplied RS02 STEP, `purchased/RS02.stp`, locates two opposed radial ports. Their axes are 14.322° from vendor X, the power contacts are 5.00 mm apart, and the contact plane is 37.40 mm behind the output face. The port seating planes are at radial distances of 30.89 and 31.44 mm. The model registers these datums to the installed output axis and the nine stator taps. The knee pair follows the existing thigh openings and the roll power pair faces the fixed raceway. Those clocks use the existing 40° stator index. [STEP datum measurements](TerminalDatums.json)

## Cable geometry

| Location | Section | Centreline radius |
| --- | --- | ---: |
| Motor tails | Ø2.34 mm individual 16 AWG conductors, 5× OD | 11.70 mm |
| Motor tails | Ø2.60 mm twisted CAN pair, 5× OD | 13.00 mm |
| Roll and hip pitch crossings | Individual power wires and CAN pair, 15× OD design rules | 35.10 and 39.00 mm required |
| Rear carrier bypass | Two separate power conductors tangent to a helix outside the knee ring | 53.54 mm minimum |

The two front knee guides move from R51 to R54.64 for power and R55.94 for CAN. The 78 mm guide spacing along the hip pitch axis lets the moving bow clear the lower pitch section. Each fixed terminal tail follows a tangent line and circle into the modelled mate. The rear power leads pass in front of the R44 knee ring. The cylinder used to derive the bypass has radius 47.42 mm, from the ring, 2 mm separation, 1.17 mm wire radius and 0.25 mm allowance. Unrolling that cylinder gives a tangent–helix–tangent path. The design uses analytic curves for clearance and uses a spline through that helix in the cutaway.

The front knee power leads measure 369.7–371.7 mm. The rear leads measure 529.5–549.5 mm, leaving 0.5 mm before D86’s 550 mm maximum. These are nominal candidate lengths including the modelled breakout and motor terminations. Front and rear limits remain 400 and 550 mm respectively. The rear bypass clears the knee motor and comes within 0.4 mm of the roll retainer. The front-left outbound hip CAN tail still lacks a qualifying terminal approach. [Length ledger](TerminalCandidateLengths.json)

## Hip mating clearance

The test represents the catalog female mate by its 11.80 × 13.30 × 4.20 mm bounding envelope from the seating plane. The catalogue drawing does not establish the installed radial projection after mating and strain relief. At the selected clock the blocked envelope intersects each native carrier by 177.31 mm³. The opposite envelope clears by 0.40 mm. The two knee envelopes clear their own thigh openings by 1.57 and 1.78 mm. [Female connector dimensions](https://www.china-amass.com/public/upload/20240608/620cb74a2ec5ac9f10e5a10cba8aa3e8.pdf#page=1) · [Native standing interference](TerminalNativeStanding_out.json)

Both hip ports are required to carry the CAN chain. The two rear lead windows are 90° apart around the cup, so an opposed pair cannot use both. The front window starts 1.0 mm inboard of the contact centre when measured toward the cup’s back rim. The published envelope extends 2.1 mm in that direction. For a side-exit mate inside the unbroken portion of the R39.6 bore, the far port allows at most 5.51 mm of installed radial projection at full catalogue width, including the backed-up wire exit. This value follows from a maximum radius of 37.6 mm around the complete plug envelope. It is a limit for a new mate or a measured existing one.

The upper rear roll ports also need a side exit. The modelled radial cable exits are at Z43.27 and Z42.72 beneath the brake and pack bridge at Z44.05. An upward 90° CAN turn needs 16.30 mm from the cable centre to that bridge, including the R13 bend, the 1.30 mm cable radius and 2 mm clearance. A horizontal cable exit under the same bridge has a maximum centre Z of 40.75 mm.

## Pose checks

| Case | Cable overlap rows | Cable gap below 2 mm, including overlaps |
| --- | ---: | ---: |
| Standing, roll 0° | 22 | 40 |
| Level tuck, roll −62° | 22 | 41 |
| Level tuck, roll +62° | 26 | 45 |
| 698 kit poses | 16,574 across 41 distinct cable-to-part pairs | 29,870 |

The front knee tails maintain at least 4.03 mm from nearby solids. The smallest gap is from the left return conductor to the inner thigh at kit pose 521. That check excludes the end face of the mate attached to the tail. The separate mate fit has a 1.57 mm minimum at the knee. The tightest rear bypass gap is 0.384 mm from the right knee positive conductor to the roll retainer at pose 446. In the full sweep, the front roll CAN returns intersect their motor housings and the rear roll CAN returns intersect the pack supports. Hip tails also contact the carriers. The candidate fails the 2 mm assembly gate. [Pose records](TerminalAsRoutedSweep.json)

## Bench measurements

| Item | Measurement that closes it |
| --- | --- |
| Pack capture | Measure engaged latch overlap with the actual rail, engagement under 63.6 N per pack, release travel at both buttons, and clear 135 mm extraction. |
| Split seal | Measure free lip and installed gland height around the whole perimeter. Confirm the specified 0.20 mm compression and inspect for dust after opening and reseating. |
| Side-exit mates | Measure insertion stroke, seated projection and wire exit direction with strain relief. Check the breakout’s Y41 exit and the hip cup limit above. With the longest rear lead, measure 40 A peak motor drop and breakout turn-off overshoot. |
