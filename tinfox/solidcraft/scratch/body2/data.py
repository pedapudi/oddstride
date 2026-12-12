from scenes import *
def write():
    m=lambda n:json.loads((D/(n+'_measure.json')).read_text())['total']['mass_g']
    ref={i['name']:i['mass_g'] for i in json.loads((D/'before_mass.json').read_text())[0]['bodies']}
    ref['Enclosure with control']=json.loads((BASE/'today_measure.json').read_text())['total']['mass_g']
    baseline=ref['Deck']+ref['Floor']+2*(ref['EndFrame']+ref['SideDoor'])
    now=sum(m(n) for n in ['carrier','floor','frame','frame','door','spar','web'])
    fab=[
        ('floor',1,'6061-T6','Face and profile ±Z, cross-drill the integral door ears along +Y. The 2 mm floor field rests on the 48 mm end tongues.'),
        ('carrier',1,'6061-T6','Mill the thermal land, pillars, windows and frame pads from +Z. Mill integral open-ended fins and finish the web from −Z. Drill door and cover cross-taps along ±Y. Use a 2 mm straight cutter for the 2.1 mm fin gaps.'),
        ('frame',2,'6061-T6','Opposed X setups for windows, hip bores, sleeve seats, and original stop bar. Opposed Z setups for deck and floor pads and tapped end connections. Hip service remains axial.'),
        ('spar',1,'6061-T6','Mill open channel and M3 lands from +Y. Finish the outside from −Y and ±Z. End rims are open to ±X. Seam taps open along +Y.'),
        ('web',1,'6061-T6','Mill opposed Y faces, retaining four integral pads. Drill the two seam rows along Y. Tap the four M4 load pads from ±Z.'),
        ('door',1,'PETG-CF','Print on a flat X-end, with removable internal supports. Four M3 screws enter from +Y and the door lifts free before pack withdrawal.'),
        ('cover',2,'PETG-CF shell, PETG control','Print skirt down on the Z46.8 parting rim with removable inner roof supports. Cap prints face down. One-piece shell requires a bed at least 368 × 235 mm plus brim.'),
        ('neck',1,'PETG-CF','Print carrier-face down. Internal supports withdraw through the open underside. Scanner screws enter from below before fixing the hood. Fascia uses its original two axial screws.')]
    x={n:dict(quantity=c,material=mat,process=proc,mass_g_per_saved_design=m(n)) for n,c,mat,proc in fab}
    x['cover']['mass_includes_two_parts']=True
    origin='https://images.thdstatic.com/catalog/pdfImages/2a/2a30f90b-8887-4fbc-90cf-78532c0bcd4f.pdf#page=20'
    src={'published':dict(source=origin,order='L × W × H in mm',pack12=[147.32,86.36,104.14],pack8=[134.62,86.36,88.9],pack12_lb=3.3,pack8_lb=2.4),
      'third_party_receivers':dict(sources=['https://hackaday.io/project/190764-soldering-station-for-milwaukee-m18-batteries','https://github.com/retrobuiltRyan/M18-Battery-Clip'],scope='Caliper-derived tool-side receivers for older packs. Dimensions selected from several receivers and printed files.',slot_mm=47,lip_opening_mm=38.5,tool_roof_to_lip_mm=7.2,latch_from_stop_mm=57.3,adopted_receiver_roof_to_lip_mm=9.2),
      'rail_height_estimate':dict(sources=['https://www.milwaukeetool.com/products/48-11-1813','https://www.milwaukeetool.com/products/48-11-1881'],method='Side photos scaled by published length. Bottom to rail head 94.5 ±1 and 79.5 ±1 mm. Stop-to-case-nose 17.0 and 16.2 mm. Opposed release buttons visible. Their coordinates and depressed travel are unknown.'),
      'finger_access':dict(axis='Y',centres_x=[-114,0,114],approach_y=[-48.92,131.08],z=20,diameter_mm=18,minimum_radial_clearance_mm=1,physical_release_unverified=True)}
    dim={'bay_X':'248 mm between motor backs = 2 × 94 mm packs + 3 × 20 mm finger lanes. ±57 pack centres. Motor backs at ±124 give 20 mm axial case clearance. Each pitch/roll module moves outward 26 mm along X.',
         'bay_Y':'147.32 mm straight case length, Y −48.92..98.40. Receiver head stop at −31.92. Door clears by removal along +Y.',
         'bay_Z':'112.25 mm from floor top −63 to carrier underside 49.25. Conservative installed 12 Ah case Z −61..43.14. Shared rail head Z33.5. Floor gap 2 mm, carrier-field gap 6.11 mm, local door-tab clearance along withdrawal 4 mm.',
         'belly':'R49.25 is centred on Y ±68, Z0 at the constant roll section, clearing the R43.5 housing. R4.5 lower supports clear the pack corner and admit a 2 mm wall. A deliberate gap exposes the roll housings/fasteners.',
         'cover':'R820 crown at Z113 is H0 above Z52.425 deck. R20 shoulders are G1 to the crown and vertical flank. At the deck datum and skirt split both parent faces are the same straight flank (common tangent and zero transverse curvature). At Z46.1/46.8 a 0.7 mm service reveal clears the belly. Shell lifts in +Z after four lateral M3s. The fixed hood begins 0.7 mm ahead of the forward lid edge at X196.5 and carries the scanner.',
         'nose':'Carrier reaches X288. A 76 mm PDN plus 12 mm clearance at each end of its transverse span sets the narrow 100 mm interior ahead of the roll mounts. Seat centre X244 and Z115. Scan Z136.5 above fixed fascia max Z117. Margins apply to fixed head and cover.',
         'area':'87596 mm² is the projected inner mother section at board height. Logic 110×112, core 116×130, PDN 76×142 and two breakout reservations of 91×119 consume 59850 mm². Each breakout has 25 mm outside each long edge for a 10 mm plug and 15 mm wiring allowance, exceeding the separate 20 mm grip requirement. Logic/core and each breakout use distinct lateral bands; the two breakouts also separate along X.',
         'construction':'A common transverse master and two tangent guides set the forward contraction. Longitudinal end radius 4.49 mm, R9 local relief and R0.8 finishing breaks. Cover and door main fields use four 0.5 mm print lines; allow local 1 mm spotfaces with integral backing. Metal shell 2 mm and 1.6 mm web. The 0.05° central twist allocation requires ≥1.62 mm outer shell at the selected web gauge. At 40 mm pitch the coupled-frame result gives 305.5 N per M3. With an 80 MPa design bearing limit, the required sheet is 1.28 mm. A 1.6 mm pocket floor gives machining allowance. Carrier retains 3.175 mm end lands and 2 mm ribs.'}
    count={'scope':'Frame, panels, cover including control, cradle. Includes four lid and cradle-root screws. Common two fascia, four lidar screws, rail receiver, keeper, board hardware, sensors, packing, inserts and wiring excluded both sides.',
    'today':dict(fabricated=9,screws=38,breakdown='28 end/plate + 4 panels + 4 cover + 2 cradle root'),
    'proposal':dict(fabricated=10,screws=54,breakdown='28 end/plate + 4 beam load pads + 10 web + 4 door + 4 lift cover + 4 fixed hood'),
    'both_plus_fascia_and_lidar_screws':[44,60],
    'additional_placement_hardware':'Provision for 33 ordinary M3 PCB standoffs. Private models use solid cylindrical envelopes. Receiver and keeper are printed deck-face down. Their study masses are 217.1 g and 35.7 g outside the body-only table. Carrier has four neck-root holes and two tapped door tabs. Commercial screws and inserts are represented by bores and keep-outs.'}
    fit=json.loads((D/'fit_out.json').read_text());results={label:min(v[0]['distance_mm'] for v in j['nearest'].values() if v) for label,j in zip(['Logic','Core','RearBreakout','FrontBreakout','Power'],fit)}
    f=json.loads((D/'engineering.json').read_text());power=json.loads((D/'performance.json').read_text())
    data=dict(pack_sources=src,dimension_drivers=dim,materials_and_setups=x,today_unit_masses_g=ref,totals_g=dict(today_bay=baseline,proposal_bay=now,today_body=baseline+ref['HeadCradle']+ref['Enclosure with control'],proposal_body=now+m('neck')+m('cover')),
    count=count,roof_clearance_mm=results,installed_boards_xy=LAY,component_side='All PCB reference planes at Z82.425. PDN components down. Capacitor clears metal by 3.4 mm. 0.5 mm pad separates the supply case and the raised heat land.',
    beam=f['D_section'],frame_ground_and_thermal=power,whole_twist=json.loads((D/'whole_twist.json').read_text()),
    twist_scope='The flange/shear beams span the end clamps; the D cell connects their four intermediate pads. K u=T e, theta=e-transpose u. Cell compliance = L/(GJ) + 4/(kM4 h²) + (2L/p) p²/(4 Am² kM3). Seam force F=q p, q=Tcell/(2 Am). End-frame bands 6.45 to 12 mm give 0.236 to 0.207 degrees. Peak floor end moment 19.8 Nm against 39.9 Nm estimated slip capacity. Without the spar the floor clamp would slip. Assumed stick stiffness 50000 N/mm for M4 and 28125 N/mm for M3. Peak 305.5 N per M3, 382.4 N per M4. Minimum friction preloads at mu=0.3 are 1.02 and 1.28 kN. Model assumes 1.4 and 1.9 kN respectively, verified neither by assembly nor test.',
    thermal_formula='24 fins × 125 × 5.8 mm. h=3.66 k_air/Dh. Rconv=1/(hAeff). Rspread=ln(sqrt(Acollector/Apad))/(2 pi kAl tdeck). Tcase=40+30/(rho cp Q)+30 Rconv+21(Rpad+Rland+Rspread). 80 C design target at 40 C air. 3.087 L/s minimum, 3.4 L/s design delivery. Assumes shrouded channels, 0.97 fin efficiency, 30 W into fins. Fan, duct, 9 W collection path and duty point unbuilt.',
    gate=dict(overlaps_by_pose=f['leg_overlaps_by_pose'],uncertified_pairs=2,roll_limits_deg=[-62,62],standing_hip_knee=[30,-60],tuck_hip_knee=[80,-150],physical_prototype=False))
    (D/'design_data.json').write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':write()
