"""Solve the mounted PCB and finite 6061 bay cooling path at each load."""
import json
from functools import cache
from math import hypot, pi, sqrt
from pathlib import Path
import sys

import numpy as np
from shapely.ops import unary_union

from buck_analysis import BUCK_SHUNT_OHM, FSW, FSW_LO_RATIO, L_TOL, L_TYP, VOUT, losses
from protection import PRECISION_STOP_DIVIDER_TOL, brake_thresholds, thresholds
import d84_thermal as thermal
from d84_thermal import AMBIENT, BOARD_MAX as SURFACE_MAX, FET_MAX as FET_JUNCTION_MAX
from d84_thermal import LAMINATE_TG, LOADS, PlateModel, hashfile, pcb, post
from bay_board import CONTACTS
from input_ripple import BULK_ESR, bulk_current
from pd_stage_loss import PROFILE, heat_terms
from ramped_input import POLYMER_CURRENT, THERMAL_RESISTORS, input_heat, switching

AIR_DENSITY = 1.13
AIR_HEAT_CAPACITY = 1007
BAY_AIRFLOW = .00168
AIR_RISE_K_W = 1/(2*AIR_DENSITY*AIR_HEAT_CAPACITY*BAY_AIRFLOW)
# The upper end of the chassis estimate includes heating of the mean duct air.
PLATE_TO_INLET_K_W = 1.9
PLATE_TO_BAY_AIR_K_W = PLATE_TO_INLET_K_W-AIR_RISE_K_W
GUARANTEED_LOAD = 14.65   # D84 with the 45 W Jetson cap: 5.61 + 5.04 + 4.00 A
MAX_BRAKE_V = 58.8
PD_STAGES = ('U_PDN_PD_1','U_PDN_PD_2')
PD_MAX_JUNCTION_C = 135.
POLYMER_MAX = 105.
# Voltage rating and mounted winding temperature are different constraints.
# Coilcraft: 20 A for 20 °C and 28 A for 40 °C self-heating at 25 °C.
WINDING_TO_LAND_K_W = 18.
WINDING_MAX_C = 125.
WINDING_MARGIN_K = 10.
# Winding face through the insulated copper strap and its plate attachment.
# The assembly drawing sets a maximum resistance for this complete path.
WINDING_STRAP_K_W = 35.
RAW_CAPS = ('C_RAW_1','C_RAW_2','C_RAW_3','C_RAW_4')
SERVICE_CASES = ('Orange Pi','Jetson','Normal-line current trip','Rated with USB-C off',
                 'Brake-shed edge','Braking with USB-C off')


# Subtract the bulk term from the 1.016 mm TGP 5000 D5470 measurement.
# Hold that interface allowance for the 1.016 mm TGP 10000ULM until measured.
CONTACT_IMPEDANCE = .41*.0254**2-.001016*.90/5
BUCK_IMPEDANCE = CONTACT_IMPEDANCE+.001016*.90/10
# The added spreaders use 2.2 mm 6061 and 0.10 mm of 2 W/(m K) bondline.
SHOE_IMPEDANCE = BUCK_IMPEDANCE+.0001/2+.0022/167
WINDOWS = [(rect,BUCK_IMPEDANCE if i<3 else SHOE_IMPEDANCE)
           for i,rect in enumerate(CONTACTS)]


def scenarios(trips):
    at_threshold=trips['trip_a'][1]
    return {
        **LOADS,
        'Normal-line current trip': (42.,at_threshold,10.65,2.,at_threshold-GUARANTEED_LOAD),
        'Brake-shed edge': (trips['brake_rise_v'][1],at_threshold,10.65,2.,at_threshold-GUARANTEED_LOAD),
        'Rated at minimum pack': (30.,20.,10.65,2.,20.-GUARANTEED_LOAD),
        'Rated with USB-C off': (42.,GUARANTEED_LOAD,10.65,2.,0.),
        'Braking with USB-C off': (MAX_BRAKE_V,GUARANTEED_LOAD,10.65,2.,0.),
    }


def load_terms(vin, current, logic, fan, usb, *, slow_miller=False, damped=False):
    terms = losses(current,vin,slow_miller=slow_miller,winding_c=WINDING_MAX_C)
    terms.update(input_heat(vin,current) if damped else {'C_BUCK_IN':bulk_current(vin,current)**2*BULK_ESR})
    # Bound the raw-bank dissipation by the magnitude of the three
    # parallel polymers at the switching fundamental. Allocate the
    # entire estimate to the capacitor nearest the protected switches.
    clock = FSW*FSW_LO_RATIO
    capacitor_impedance = hypot(.045/3,1/(2*pi*clock*3*220e-6*.8))
    ripple_pp = VOUT*(1-VOUT/vin)/(clock*L_TYP*(1-L_TOL)*.9)
    terms['C_RAW_2'] = ripple_pp**2/12*capacitor_impedance
    terms.update(U_LOGIC_EFUSE=logic**2*.0045,
                 U_FAN_EFUSE_1=fan**2*.0325,U_FAN_EFUSE_2=fan**2*.0325,
                 U_USBC_EFUSE=usb**2*.0183)
    allocation=(usb/2,usb/2) if usb==4.3 else (0.,usb)
    for port,amps in enumerate(allocation,1):
        if not amps:
            continue
        # Bound delivery by the input allocation without taking efficiency
        # credit. Use the hot 12 V curve model for each offered profile.
        profiles=[]
        for volts,current,eta in PROFILE.values():
            current=min(current,12*amps/volts)
            profiles.append(heat_terms(volts,current,eta,PD_MAX_JUNCTION_C,125.,0.,False))
        bound=max(profiles,key=lambda profile:profile['package_w'])
        terms.update({f'U_PDN_PD_{port}':bound['package_w'],
                      f'L_PD_{port}':bound['dc_coil_w'],
                      f'R_PD{port}_CS':bound['shunt_w']})
    return terms


def coupled(model, watts, plate_input=0.):
    rise = model.solver.solve(watts)
    total_w = float(watts.sum())+plate_input
    bay_air = AMBIENT+AIR_RISE_K_W*total_w
    plate_w_at_bay_air = float(model.plate_g@rise)+plate_input
    back_conductance = float(model.plate_g@(1-model.plate_fraction))
    plate_rise = PLATE_TO_BAY_AIR_K_W*plate_w_at_bay_air/(1+PLATE_TO_BAY_AIR_K_W*back_conductance)
    plate = bay_air+plate_rise
    temp = bay_air+rise+model.plate_fraction*plate_rise
    plate_w = float(model.plate_g@(temp-plate))+plate_input
    assert abs(plate_w+float(model.air_g@(temp-bay_air))-total_w)<1e-6
    return temp,plate,bay_air,plate_w


def path_currents(args, damped=False):
    vin,load,logic,fan,usb=args
    # Bound feed power with modeled converter loss and 3 W for general
    # PCB loss, then include the damping loss and link current harmonics.
    dissipation=sum(losses(load,vin,slow_miller=True,winding_c=WINDING_MAX_C).values())+3
    if damped:
        dissipation+=sum(input_heat(vin,load).values())
    link=(VOUT*load+dissipation)/vin
    if damped:
        link=sqrt(link**2+switching(vin,load)['link_ac_a']**2)
    duty=VOUT/vin
    ripple=VOUT*(1-duty)/(FSW*L_TYP)
    rms=sqrt(load**2+ripple**2/12)
    port=(usb/2,usb/2) if usb==4.3 else (0.,usb)
    amps={'link-to-buck':link,'buck-to-link':link,'switch-to-inductor':rms,
          'low-side-to-shunt':rms*sqrt(1-duty),'inductor-to-disconnect':load,
          'between-disconnect-fets':load,'disconnect-to-shunt':load,
          'supply-to-logic-fuse':logic,'supply-to-usb-fuse':usb,
          'logic-return':logic,'logic-fuse-to-xt60':logic}
    for n,a in enumerate(port,1):
        amps.update({f'supply-to-fan{n}-fuse':fan,f'fan{n}-return':fan,
                     f'fan{n}-fuse-to-header':fan,f'usb-stage{n}-return':a,
                     f'usb-fuse-to-stage{n}':a,f'stage{n}-to-shunt':4. if a else 0.,
                     f'shunt-to-usb{n}':4. if a else 0.,
                     f'stage{n}-sw1-to-inductor':6. if a else 0.,
                     f'stage{n}-sw2-to-inductor':6. if a else 0.})
    return amps


class CopperCases:
    """Reuse the DC solver's voltage basis for load-dependent I²R heat maps."""
    def __init__(self, spec, cases, damped=False):
        self.spec={entry['net']:entry['paths'] for entry in spec['dc']}
        self.amps={name:path_currents(args,damped) for name,args in cases.items()}
        self.maps={}
        self.solve=post.Network.solve

    def add(self, network, weights, rhs, ground):
        voltage=self.solve(network,weights,rhs,ground)
        paths=self.spec[network.net]
        edge=network.lk!=3
        a,b=network.li[edge],network.lj[edge]
        basis=np.nan_to_num(voltage[a,1:]-voltage[b,1:])
        shape=network.cov[0].shape
        assert len(paths)==basis.shape[1]
        y=np.maximum(0,((network.y-network.B.y0)/network.B.h).astype(int)).clip(0,shape[0]-1)
        x=np.maximum(0,((network.x-network.B.x0)/network.B.h).astype(int)).clip(0,shape[1]-1)
        # Allocate barrel losses to the barrel coordinates on the hot face,
        # as for the rated check. Keep copper at the 100 °C resistivity.
        for case,amps in self.amps.items():
            factors=np.array([amps[p['name']]/p['amps'] for p in paths])
            power=weights[edge]*np.einsum('ij,j->i',basis,factors)**2/2
            grid=self.maps.setdefault(case,np.zeros(shape))
            for end in (a,b):
                np.add.at(grid,(y[end],x[end]),power)
        return voltage


def winding_contact(model):
    # Temperature response to diverting 1 W of winding heat from the
    # PCB to the plate. Total bay dissipation and airflow stay fixed.
    board,plate,_,plate_w = coupled(model,model.source({'L_BUCK':-1.},None),plate_input=1.)
    cover,_ = model.part_cells('L_BUCK')
    return board-AMBIENT,plate-AMBIENT,plate_w,cover>0


def evaluate(model, copper, case_args, *, slow_miller=False, damped=False):
    diagnostics, temperatures={}, {}
    board_delta,plate_delta,plate_w_delta,winding_cells = winding_contact(model)
    for name,args in case_args.items():
        terms=load_terms(*args,slow_miller=slow_miller,damped=damped)
        q_dc=copper[name]
        copper_and_parts = model.source(terms,q_dc)
        base,plate_base,air,plate_w_base = coupled(model,copper_and_parts)
        # Equate the heat through the strap to the winding-to-plate
        # temperature difference. Each land cell gives an affine
        # temperature with diverted watts. Take the hottest cell.
        coil_w = terms['L_BUCK']
        winding_at_land = base[:model.n][winding_cells]+WINDING_TO_LAND_K_W*coil_w
        path_resistance = WINDING_STRAP_K_W+WINDING_TO_LAND_K_W+plate_delta-board_delta[:model.n][winding_cells]
        bridge_w = float(np.max((winding_at_land-plate_base)/path_resistance))
        bridge_w = min(coil_w,max(0.,bridge_w))
        temp = base + bridge_w*board_delta
        plate = plate_base + bridge_w*plate_delta
        plate_w = plate_w_base + bridge_w*plate_w_delta

        def land_temperature(ref):
            coverage,area=model.part_cells(ref)
            return float(temp[:model.n][coverage>0].max()),area

        pd_junction={}
        for ref in PD_STAGES:
            pd_land,area=land_temperature(ref)
            pd_junction[ref]=pd_land+terms.get(ref,0.)*(9+100e-6/(50*area*1e-6))
        winding=land_temperature('L_BUCK')[0]+WINDING_TO_LAND_K_W*(coil_w-bridge_w)
        temperatures[name]=temp
        diagnostics[name]=dict(input_v=args[0],output_a=args[1],usb_input_a=args[4],
                               supply_loss_w=sum(terms[k] for k in losses(args[1],args[0])),
                               copper_loss_w=float(q_dc.sum()),board_heat_w=float(q_dc.sum())+sum(terms.values()),
                               plate_c=plate,bay_air_c=air,plate_heat_w=plate_w,
                               board_hot_c=float(max(temp[:model.n].max(),temp[-model.n:].max())),
                               ntc_c=model.ntc(temp),reservoir_land_c=land_temperature('C_BUCK_IN')[0],
                               fet_junction_c=model.junctions(temp,terms),
                               pd_junction_c=pd_junction,inductor_winding_c=winding,
                               inductor_loss_w=coil_w,inductor_strap_w=bridge_w,
                               raw_bank_land_c=max(land_temperature(ref)[0] for ref in RAW_CAPS),
                               buck_shunt=dict(land_c=land_temperature('R_BUCK_CS')[0],
                                               loss_w=terms['R_BUCK_CS']))
        if damped:
            diagnostics[name]['reservoir_rms_a']=switching(*args[:2])['polymer_a']
            diagnostics[name]['damper']={ref:dict(land_c=land_temperature(ref)[0],loss_w=terms[ref])
                                         for ref in THERMAL_RESISTORS}
        print(name,diagnostics[name],flush=True)
    return diagnostics,temperatures


def brake_transition(model, cases, case_args, damped=False):
    # Bound the short cutoff delay by putting the entire additional board
    # dissipation into the high-side drain land. Allow the full steady
    # junction-to-land resistance for the incremental FET dissipation.
    ref='Q_BUCK_HS'
    edge='Brake-shed edge'
    peak='58.8 V brake upper bound'
    pads=model.board.b.FindFootprintByReference(ref).Pads()
    drain_area=unary_union([post.pad_shape(p,pcb.F_Cu) for p in pads
                           if p.GetNumber()=='5' and p.IsOnLayer(pcb.F_Cu)]).area*1e-6
    solder_k_w=100e-6/(50*drain_area)
    copper_capacity=drain_area*model.board.st['t_mm'][0]*1e-3*8960*385
    fet_step=load_terms(*case_args[peak],slow_miller=True,damped=damped)[ref]-load_terms(
        *case_args[edge],slow_miller=True,damped=damped)[ref]
    heat_step=cases[peak]['board_heat_w']-cases[edge]['board_heat_w']
    start=cases[edge]['fet_junction_c'][ref]+fet_step*(model.fet_jc[ref]+solder_k_w)
    budget=min(FET_JUNCTION_MAX-start,SURFACE_MAX-cases[edge]['board_hot_c'])
    return dict(upper_initial_fet_c=start,drain_land_heat_capacity_j_k=copper_capacity,
                added_power_w=heat_step,allowed_cutoff_us=1e6*budget*copper_capacity/heat_step)


def run(board,spec,q_dc,copper,trips,case_args,damped=False):
    source_pads={'L_BUCK':{'1','2'},**{ref:{'1','2','3','12','14'} for ref in PD_STAGES}}
    model=PlateModel(board,spec,mask_impedance=WINDOWS,source_pads=source_pads,fet_jc={'Q_OVP':.9})
    # Each case uses the same pad geometry and source cell weights.
    model.part_cells = cache(model.part_cells)
    fitted,_=evaluate(model,copper,case_args,damped=damped)
    corner,temperatures=evaluate(model,copper,case_args,slow_miller=True,damped=damped)
    bare={}
    for ref in model.fet_jc:
        rise=model.plate_only.solve(model.source({ref:1.},None))
        bare[ref]=model.junctions(rise,{r:float(r==ref) for r in model.fet_jc})[ref]
    steady=(*SERVICE_CASES,'Rated before USB-C shed','Rated at minimum pack')
    def temperatures_pass(t):
        return t['board_hot_c']<=SURFACE_MAX and max(t['fet_junction_c'].values())<=FET_JUNCTION_MAX
    worst=max(steady,key=lambda k:corner[k]['board_hot_c'])
    rated=corner[worst]
    temp=temperatures[worst]
    checks={
        'all_steady_cases_under_board_and_fet_limit':all(temperatures_pass(corner[k]) for k in steady),
        'computer_loads_retain_usb':all(corner[k]['ntc_c']<trips['usb_hot'][0] for k in steady[:2]),
        'guaranteed_branches_stay_on':all(corner[k]['ntc_c']<trips['all_hot'][0] for k in SERVICE_CASES),
        'usb_junctions_below_datasheet_limit':all(max(corner[k]['pd_junction_c'].values())<=PD_MAX_JUNCTION_C for k in steady),
        'inductor_winding_below_design_limit':all(corner[k]['inductor_winding_c']<=WINDING_MAX_C-WINDING_MARGIN_K for k in steady),
        'raw_capacitors_within_rating':all(corner[k]['raw_bank_land_c']<=POLYMER_MAX for k in steady),
        'buck_shunt_within_rating':all(d['loss_w']<=3*min(1.,(170-d['land_c'])/100)
                                       for d in (corner[k]['buck_shunt'] for k in steady)),
        'brake_after_shed_under_temperature_limit':temperatures_pass(corner['Braking with USB-C off']),
        'brake_comparator_trips_before_58v8':trips['brake_rise_v'][1]<MAX_BRAKE_V,
    }
    if damped:
        checks.update(input_reservoir_within_rating=all(corner[k]['reservoir_rms_a']<=POLYMER_CURRENT
                         and corner[k]['reservoir_land_c']<=POLYMER_MAX for k in steady),
                      input_damper_within_rating=all(d['loss_w']<=3*min(1.,(170-d['land_c'])/100)
                         for k in steady for d in corner[k]['damper'].values()))
    transient=brake_transition(model,corner,case_args,damped)
    checks['positive_braking_cutoff_time_budget']=bool(transient['allowed_cutoff_us']>0)
    result=dict(board_sha256=hashfile(board.path),ambient_c=AMBIENT,
                plate_to_ambient_k_w=PLATE_TO_INLET_K_W,
                plate_face_to_mean_air_k_w=PLATE_TO_BAY_AIR_K_W,
                air_rise_k_w=AIR_RISE_K_W,airflow_m3_s=BAY_AIRFLOW,
                contacts=WINDOWS,winding_strap_k_w=WINDING_STRAP_K_W,buck_shunt_ohm=BUCK_SHUNT_OHM,
                fet_junction_to_plate_k_w=bare,thresholds=trips,
                cases=fitted,max_miller_charge_cases=corner,brake_transition=transient,checks=checks,
                limits=dict(laminate_tg_c=LAMINATE_TG,board_surface_c=SURFACE_MAX,
                            fet_junction_c=FET_JUNCTION_MAX),damped_input=damped)
    (thermal.result_path/'thermal.json').write_text(json.dumps(result,indent=2)+'\n')
    return dict(peak_rise_c=rated['board_hot_c']-AMBIENT,mean_rise_c=float(temp.mean()-AMBIENT),
                at_mm=list(board.xy_of(*np.unravel_index(np.nanargmax(model.heat_map(temp)), (model.ny,model.nx)),model.h)),
                total_heat_w=rated['board_heat_w'],cell_mm=model.h,
                h_w_m2k=spec['thermal']['h_w_m2k'],k_fr4=thermal.K_FR4,k_cu=thermal.K_CU,
                plate_temperature_c=rated['plate_c'],
                full_load_junction_max_c=max(max(corner[k]['fet_junction_c'].values()) for k in steady),
                copper_loss_w=float(q_dc.sum()),sources=[],
                heatsinks=[dict(type='6061 bay plate',temperature_c=rated['plate_c'])]),model.heat_map(temp)


if __name__=='__main__':
    def argument(name):
        return Path(sys.argv[sys.argv.index(name)+1])
    destination=argument('--out')
    thermal.result_path=destination.resolve().parent
    parts=argument('--parts') if '--parts' in sys.argv else None
    if parts is not None:
        index=sys.argv.index('--parts')
        del sys.argv[index:index+2]
    resistors=thermal.resistor_values(parts)
    trips=thresholds(resistors,stop_divider_tolerance=PRECISION_STOP_DIVIDER_TOL) | brake_thresholds(resistors)
    case_args=scenarios(trips)
    pcb_path=argument('--pcb') if '--pcb' in sys.argv else Path(sys.argv[1])
    candidate=pcb.LoadBoard(str(pcb_path))
    shunt=post.parse_value(candidate.FindFootprintByReference('R_BUCK_CS').GetValue())
    if shunt != BUCK_SHUNT_OHM:
        sys.exit('Buck loss model shunt differs from the fitted board')
    reservoir=candidate.FindFootprintByReference('C_BUCK_IN')
    damped=any(p.GetNumber()=='2' and p.GetNetname()=='BUCK_DAMP_LOW' for p in reservoir.Pads())
    copper=CopperCases(json.loads(argument('--spec').read_text()),case_args,damped)
    post.Network.solve=lambda network,weights,rhs,ground: copper.add(network,weights,rhs,ground)
    post.fill=lambda board:None
    ambient_solver=post.thermal_check
    copper_only=None

    def check(board,spec,q,part_heat):
        global copper_only
        post.Network.solve=copper.solve
        copper_only,_=ambient_solver(board,dict(spec,thermal=dict(spec['thermal'],sources=[])),q,[])
        copper_only['pass']=copper_only['peak_rise_c']<=20
        return run(board,spec,q,copper.maps,trips,case_args,damped)

    post.thermal_check=check
    status=post.main()
    report=json.loads(destination.read_text())
    report['copper_only_thermal']=copper_only
    case_checks=json.loads((thermal.result_path/'thermal.json').read_text())['checks']
    report['thermal']['pass']=all(case_checks.values())
    destination.write_text(json.dumps(report,indent=2)+'\n')
    sys.exit(status or not report['thermal']['pass'])
