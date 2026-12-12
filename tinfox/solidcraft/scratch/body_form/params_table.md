| Parameter | Expression | Reason |
|---|---|---|
| roll_y | 78 mm | roll axis /Y/ (owner decision); legs roll +-62 deg about X at Z 0 |
| bf_rb | 36.5 mm | barrel about each roll axis: leg r_min 43.0 (X 60-140) less 6.5 (r_min does not depend on the roll range) |
| bf_kap | 42 deg | keel slope, tangent to the barrel: the steepest line that stays inside the free boundary left by the -45 deg inward stop (freelow.py: 42.6; the boundary runs at ~45 deg, Y 66 at Z -62.2 to 106 at Z -25) |
| bf_beta | 28 deg | side lean from vertical at chest and nose: +62 deg limit face of the tucked thigh |
| bf_gam | 20 deg | chest facet yaw in plan: the tucked thigh tapers 20 deg toward the knee |
| bf_yc | roll_y - 11 mm | chest facet Y at X 145, Z 60 (guarded envelope) |
| bf_yn | roll_y - 24 mm | nose side plane Y at Z 60 between the hips (X 182-300) |
| bf_xm | 100 mm | skin ends: roll-motor can rear face (can r 39 at X 100-143, legs pass at r 43) |
| bf_xs | bf_xm + 1 mm | hood / nose split: just ahead of the bulkhead, on the flat 112 crown |
| bf_xa | 27 mm | shoulder start: ruled loft to the facet stays inside the 20 deg envelope taper |
| bf_xk | 145 mm + (bf_yc - bf_yn)/tan(bf_gam) | facet meets the nose plane |
| bf_znf | 81 mm | nose floor over the frames: roll-fold reserve top 73.7 + 7 |
| bf_zc | 112 mm | crown (RectBay lid); swept leg top 109 at X 200-220 incl. guard |
| bf_zs | 121.29 mm | lidar seat |
| bf_B | 100 mm | torso half width: packs 97.4 + 2.6 |
| bf_zb | -64.2 mm + 2 mm | belly flat: 2 mm over the -64.2 depth limit; wear strips stand 1 mm below it, and the rest-pose legs (lowest -60) stay above |
| bf_bw | 40 mm | belly flat half width: carries the two wear strips (/Y/ 29-37) |
| bf_rbel | (cos(bf_kap)*(bf_zb + bf_rb/cos(bf_kap) + roll_y*tan(bf_kap)) - sin(bf_kap)*bf_bw)/(1 - cos(bf_kap)) | belly round: tangent to the flat at bf_bw and to the keel (62.3) |
| bf_xp | -26 mm | crown rear face: pack front -28.05 + 2 |
| bf_zd | 47.2 mm | rear deck: pack-bridge top |
| bf_xb | -61 mm | pack-bridge front face: the deck slab spans from here to the crown rear face |
| bf_tilt | 19 deg | camera pitch: lower 29 deg FOV edge meets ground 0.34 m ahead (ground Z -297.4) |
| bf_t | 2.4 mm | printed wall |
| hd_w | bf_t + 1 mm | wall + 1 mm air round the camera reserve |
| bf_r1 | hd_w + 30 mm*sin(bf_tilt)/(1 + sin(bf_tilt)) | R1 primary round = the face rounds: the arc tangent to the head top that keeps one wall + 1 mm round the reserve top edge (10.8). Open: its concave 1.5 R1 leaves 5.00 (guard 5.25) at the hood end waist X 100, /Y/ 80, Z 47; R1 10 clears it but the kernel then fails the face edge round |
| bf_rc | 1.5*bf_r1 | concave blend = 1.5 R1 |
| hd_xL | 233.12 mm | [derived] lens X: max of legs 150.2 (reserve keeps guard + wall over the roll window), view 196.6 (standing legs out of the depth field), fold 233.1 (reserve underside over the fold-lane floor) |
| hd_zL | bf_zs - hd_w - 15 mm*cos(bf_tilt) - 30 mm*sin(bf_tilt) | lens Z: reserve top-rear edge one wall + 1 mm under the head top (= lidar seat) |
| hd_c1x | hd_xL + (hd_w - bf_r1)*cos(bf_tilt) + 15 mm*sin(bf_tilt) | upper face round centre X; the round meets the head top here |
| bf_xl | (bf_xs + hd_c1x)/2 | lidar centre: middle of the head-top flat (split to the upper face round) |
| bf_lb | 39 mm | lidar cable bore radius (inside the 45 mm puck) |
| bf_cw | 60 mm | camera reserve half width: body 100 + USB end 20, centred (body Y -40..60) |
| bf_fx | 6 mm | fan centre X: straddles the pdn2 plate (X 3-8) |
| bf_fz | 61 mm | fan centre Z: pdn2 plate and logic top within the 60 mm stream |
| bf_zh | 52 mm | front bulkhead lower edge: end-frame top 49.25 + 2.75 |
| bf_hw | 40 mm | harness slot half width in the bulkhead (fold corridor 160 wide, slot inside it) |
| bf_hz | 20 mm | harness slot height above the bulkhead edge (corridor 31.7 tall to the nose floor) |
| bf_zf | 49.25 mm | end-frame top flange |
| bf_px | 138.7 mm | nose posts X: middle of the end-frame top flange (X 132.4-145, Z 49.2; probed) |
| bf_py | 54 mm | nose posts /Y/: on the flange, outboard of the lidar puck and the harness slot |
| bf_fx2 | 118 mm | pan screws X: end-frame bottom tab, inner face 112 + 6 |
| bf_fz2 | -46 mm | end-frame bottom tab underside |
| bf_hx | -80 mm | hood rear screws X: pack-bridge side wall |
| bf_hz2 | 38 mm | hood rear screws Z: flat side land and bridge side wall overlap (Z 31-47) |
| bf_yb2 | 80 mm | pack-bridge side wall /Y/ |
| bf_r2 | 4.5 mm | R2 feature blend, 0.42 R1 (largest that turns the A nose floor edge at the facet seam: 4.9) |
| bf_r3 | 0.8 mm | R3 edge break |
| bf_lr | 45.5 mm + bf_t | collar outer radius at its top: lidar base R45 + 0.5 gap + wall |
| hd_ch | 8 mm | collar height = the lidar's stationary base height; the R38 scan head stays uncovered |
| bf_lc | 45 deg | collar flank; with the root blend the footprint is R62.6, inside the head-top flat (half length 65) |
| bf_nl | 40 mm | nose screw length, ISO 4762 M4 (common stock) |
| bf_sy | 33 mm | wear strip /Y/: on the belly flat, outer edge 37 (the swept legs allow 66 at the contact plane) |
| bf_sx | 88 mm | wear strip half length (inside the pan screw tongues) |
| bf_sw | 4 mm | wear strip half width |
| lg_z | 23.5 mm | logic board bottom |
| lg_face | lg_z - 0.75 mm | sink face: compresses the 1.0 mm pad 25 % |
| lg_fin | 7.25 mm | fin tips |

## v3 (gen_body_b.py, body_b.sc)

| Parameter | Expression | Reason |
|---|---|---|
| `roll_y` | `78 mm` | roll axis |Y| (owner decision); hard stops inward -45, outward +60 deg |
| `bf_rb` | `36.5 mm` | barrel about each roll axis (concentric with the hip drums): leg r_min 43.0 (X 60-140) less 6.5 |
| `bf_kap` | `42 deg` | keel slope, tangent to the barrel: steepest line inside the free boundary of the -45 deg stop (freelow.py: 42.6) |
| `bf_beta` | `28 deg` | chest facet lean from vertical: +60 deg limit face of the tucked thigh |
| `bf_gam` | `20 deg` | chest facet yaw in plan: the tucked thigh tapers 20 deg toward the knee |
| `bf_yc` | `roll_y - 11 mm` | chest facet Y at X 145, Z 60 (guarded envelope) |
| `bf_yn` | `roll_y - 24 mm` | nose side plane Y at Z 60 between the hips |
| `bf_xm` | `100 mm` | band ends: roll-motor can rear face (can r 39 at X 100-143, legs pass at r 43) |
| `bf_xs` | `bf_xm + 1 mm` | crown / nose split: one reveal across the flat crown |
| `bf_xa` | `27 mm` | chest facet start: ruled loft to the facet stays inside the 20 deg envelope taper |
| `bf_xk` | `145 mm + (bf_yc - bf_yn)/tan(bf_gam)` | facet meets the nose plane |
| `bf_znf` | `90 mm` | nose floor over the front hips: >= cap rear round top (68.7) + the R15 concave tangent length (20.6 x cos tilt); also R70 fold lane top 68.6 + 2 moving + 1 air + wall (75), hip modules (free half width 66 at Z 80); the cap below it is the camera housing |
| `bf_zc` | `112 mm` | crown, one level from the face to the pack dock: pdn2 board top 108.2 + 1.4 + wall; = sensor plate top + 0.5 + wall |
| `bf_t` | `2.4 mm` | printed wall |
| `sp_t` | `6.35 mm` | sensor plate: 5052-H32 0.250 in; the 3 g extrinsic check with the deck narrowed to +-39 by the R28 crown shoulder sets it (plate_calc.py) |
| `bf_zs` | `bf_zc - bf_t - 0.5 mm` | lidar seat = sensor plate top (109.1) |
| `bf_B` | `100 mm` | torso half width: packs 97.4 + 2.6 |
| `bf_zb` | `-64.2 mm + 2 mm` | belly flat: 2 mm over the -64.2 depth limit |
| `bf_bw` | `40 mm` | belly flat half width: carries the two wear strips |
| `bf_rbel` | `(cos(bf_kap)*(bf_zb + bf_rb/cos(bf_kap) + roll_y*tan(bf_kap)) - sin(bf_kap)*bf_bw)/(1 - cos(bf_kap))` | belly round tangent to the flat and the keel |
| `bf_xp` | `-26 mm` | crown rear face = pack dock: pack front -28.05 + 2 |
| `bf_zd` | `47.2 mm` | band top = parting line: pack-bridge top, just above the hip drums (r 43.5) |
| `bf_xb` | `-61 mm` | pack-bridge front face: the crown deck slab spans from here to the crown rear face |
| `hd_xL` | `289.7 mm` | [derive_cam.py] lens X: smallest over lens height (min at Z 66) of legs (reserve keeps guard + wall over the motion set at roll -45..+60), sphinx and tuck, R70 lane, view |
| `hd_zL` | `66 mm` | [derive_cam.py] lens Z that minimises the lens X (sphinx binds above, legs below) |
| `bf_tilt` | `17.9 deg` | camera pitch: lower 29 deg FOV edge meets the ground 340 mm ahead from lens height 66 + 297.4 |
| `hd_w` | `bf_t + 1 mm` | wall + 1 mm air round the camera reserve |
| `hd_f` | `sp_t + 0.5 mm + bf_t` | face skin ahead of the lens plane: camera flange + air + wall |
| `bf_r1` | `2*5 mm` | R1 primary round: 2 x the limb r1 (5) |
| `bf_r2` | `2*3.2 mm` | R2 feature blend: 2 x the limb r2 (3.2) |
| `bf_rc` | `1.5*bf_r1` | concave blend = 1.5 R1 |
| `bf_r3` | `0.8 mm` | R3 edge break |
| `hd_rg` | `4 mm` | gap behind the camera reserve: the inner R1 - wall round must clear its square rear-bottom corner (needs >= 3.9) |
| `hd_zk` | `92 mm` | cap knee: the cavity stays vertical (|Y| 61) up to the R2 knee centre (Z 90), above the camera reserve top-rear edge (Z 89.5) |
| `hd_phi` | `38 deg` | cap upper facet lean: the sphinx foot (roll 40, hip -90, knee -154) at Z 101 needs the wall <= 58 (>= 32 deg); 38 adds 1 mm |
| `hd_lo` | `15 mm + 0.5 mm + bf_t - bf_r1` | chin and lower face round centres below the camera axis: reserve half height + gap + wall - R1 |
| `bf_cw` | `60 mm` | camera reserve half width: body 100 + USB end 20 |
| `hd_xt` | `hd_xL - 30 mm*cos(bf_tilt) - hd_w - 20 mm` | face cap starts: the nose turns from the leaned facet sides to vertical sides (camera half width + wall) 20 mm behind the camera reserve |
| `bf_xl` | `170 mm` | lidar centre: base rear (X 125) on the deck flat behind the riser bend (126.7 - 1.7 overhang); collar root front (X 223) ahead of the cap facet loft |
| `bf_fx` | `6 mm` | fan centre X: straddles the pdn2 plate |
| `bf_fz` | `21 mm` | fan centre Z: logic layer Z 2.6..40 (fins 7.25..22.75), the 76 % branch of the parallel duct |
| `bf_zf` | `49.25 mm` | end-frame top flange |
| `bf_zh` | `52 mm` | crown front tab top: end-frame top 49.25 + 2.75 |
| `bf_hw` | `40 mm` | harness slot half width in the crown bulkhead |
| `bf_hz` | `20 mm` | harness slot height |
| `bf_px` | `138.7 mm` | plate foot screws X: middle of the end-frame top flange (X 132.4-145) |
| `bf_py` | `40 mm` | plate foot screws |Y|: inside the plate half width; the harness passes outboard of the riser (|Y| 56-80) |
| `bf_fx2` | `118 mm` | band bottom screws X: end-frame bottom tab, inner face 112 + 6 |
| `bf_fz2` | `-46 mm` | end-frame bottom tab underside |
| `bf_hx` | `-80 mm` | band / crown rear screws X: pack-bridge side wall |
| `bf_hzt` | `sqrt((bf_rb + bf_rc)^2 - (bf_B + bf_rc - roll_y)^2)` | band side flat starts here (barrel concave tangent, 35.8) |
| `bf_hz2` | `(bf_zd + bf_hzt)/2` | band / crown rear screws Z: middle of the band side flat (41.5) |
| `bf_yb2` | `80 mm` | pack-bridge side wall |Y| |
| `bf_lr` | `45.5 mm + bf_t` | collar outer radius at its top: lidar base R45 + 0.5 gap + wall |
| `hd_ch` | `8 mm` | lidar stationary base height; the collar top meets the base top (seat + 8) |
| `bf_lc` | `45 deg` | collar flank |
| `vz_w` | `52 mm` | visor half width: lens window 92 (stereo baseline 50 + lens fields) + 2 x 6 land |
| `vz_h` | `13 mm` | visor half height: lens window 20 + 2 x 3 |
| `gr_n` | `8` | slots per flank |
| `gr_p` | `8 mm` | slot pitch |
| `gr_h` | `2.25 mm` | slot half height (4.5 slot, 3.5 bar): 8 x 4.5 x 170 = 6,120 mm2 free per side >= 6,000 (duct.py) |
| `gr_x` | `85 mm` | slot half length: clear of the shoulder loft and the rear screws (X -80, counterbore Z 38.3) |
| `tg_y` | `bf_yb2 + 6 mm` | tongue outer face |Y|: 5.5 mm tongue on the bridge wall (|Y| 80) |
| `bf_sy` | `33 mm` | wear strip |Y| on the belly flat |
| `bf_sx` | `88 mm` | wear strip half length |
| `bf_sw` | `4 mm` | wear strip half width |
| `sp_w` | `56 mm` | plate half width: lidar base R45, camera body 100; inside the face cap walls (61) |
| `sp_xr` | `bf_xm + 14 mm` | riser rear face X: over the end-frame body, ahead of the crown bulkhead |
| `sp_xf` | `bf_px + 11.3 mm` | foot front edge |
| `sp_zf` | `bf_zh + 0.05 mm` | foot underside on the crown tabs |
| `sp_zd` | `bf_zs - sp_t` | deck underside |
| `sp_lo` | `9 mm` | flange below the lens axis: inside the lower face round (cavity at -10.6 there); the window leaves an open notch |
| `sp_wd` | `39 mm` | deck half width: inside the crown shoulder cavity at Z bf_zs (40.4) less 1.4 air |
| `lg_z` | `23.5 mm` | logic board bottom |
| `lg_face` | `lg_z - 0.75 mm` | sink face: compresses the 1.0 mm pad 25 % |
