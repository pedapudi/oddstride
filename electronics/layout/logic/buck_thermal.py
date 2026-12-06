"""Estimate steady buck junction temperatures from the filled six-layer copper."""
from finish_layout import *
from power_check import B1 as LOAD1, B2 as LOAD2, LDO_LOAD
from post import Board
from thermal_sheet import solve_sheet
from functools import lru_cache
import hashlib
import numpy as np

@lru_cache(maxsize=1)
def geometry(path):
    return Board(path,.25)

def evaluate(path,power_json,efficiency=.93,radiation=True,convection=10,
             output_volts=(5.223,5.223), winding_temperature=50):
    b=geometry(path)
    results={r['case']:r for r in json.loads(power_json.read_text())}
    sources=[]
    def watts(ref,w):sources.append({'ref':ref,'w':w})
    # Maximum rail voltage, with the selected stage-efficiency assumption.
    # Correct the typical winding resistance to the specified winding
    # temperature. Assign all unallocated stage loss
    # (including core and capacitor loss) to the IC.
    stage=[]
    for k,(load,voltage) in enumerate(zip((LOAD1,LOAD2),output_volts),1):
        ripple=(12.6-voltage)*voltage/(12.6*4.7e-6*400e3)
        winding=.007*(1+.00393*(winding_temperature-25))*(load*load+ripple*ripple/12)
        switch_copper=results[f'bank {k} switch node']['heat_mW']/1000
        total=load*voltage*(1/efficiency-1);die=total-winding-switch_copper
        watts(f'U_BUCK_5V_BANK{k}',die);watts(f'L_BUCK5_B{k}',winding)
        stage.append(dict(bank=k,load_A=load,output_V=voltage,loss_W=total,ic_W=die,inductor_W=winding,switch_copper_W=switch_copper))
    watts('U_EFUSE_SBC_HDR',3**2*.045)
    for ref in ('U_USBC_PORT_1','U_USBC_PORT_2'):watts(ref,3**2*.055)   # camera ports: TPS25810 OUT switch, 55 mOhm max at TJ <= 125 C
    watts('U_EFUSE_ORIN',3.91**2*.0084)   # 45 W at 11.53 V
    # 95 mV at 10 A for the TAC reference blade. Its two clips receive
    # the entire estimated loss through the blade ends.
    for ref in ('XF_ORIN_1','XF_ORIN_2'):watts(ref,3.91**2*.0095/2)
    watts('U_USBC_UP_CC',.007*5.223)
    for ref in ('R_UP_VBUS_BLEED',):
        footprint=b.b.FindFootprintByReference(ref)
        if footprint is not None:
            ohms=1e3*float(footprint.GetValue().split()[0].rstrip('k'))
            watts(ref,5.223**2/ohms)
    watts('U_LDO_3V3_CLEAN',LDO_LOAD*(5.223-3.3))
    for k in range(1,5):
        watts(f'U_CAN_PHY_{k}',.07*5.223+.0003*3.3)
        # Each limb exports 50 mA at 3.3 V via its B connector. Charge
        # conversion and diode losses to the board at the socket.
        watts(f'U_XIAO_{k}',.20*5.223-.050*3.3)
    # The supervisor budget includes the 50 mA external display. Charge
    # the smaller telemetry and remaining supervisor loads to the PCB.
    watts('U_XIAO_SUP_5',.37*5.223-.050*3.3);watts('U_SUP_CANFD_PHY',.07*5.223)
    for k in (1,2):watts(f'U_USB_HUB_{k}',.1*5.223)
    # Only simultaneous steady cases contribute board copper loss.
    cases={'12 V in, all loads','Orin fuse to eFuse','Orin eFuse to output','5 V bank 1','5 V bank 2, Orange Pi USB-C',
           'Orange Pi USB-C','camera port 1','camera port 2','5 V RGB header','bank 1 switch node','bank 2 switch node',
           '3.3 V','ground, all loads, Orange Pi USB-C'}
    # Apply each copper loss at its highest-current location for the local estimate.
    missing=[]
    for key in sorted(cases):
        r=results[key]
        if 'heat_mW' not in r:
            missing.append(key);continue
        peak=r.get('pin_neck',{}).get('at') or r.get('wide',{}).get('near')
        if peak and r['heat_mW']>0:
            x,y=peak; sources.append(dict(rect_mm=[x-1,y-1,x+1,y+1],w=r['heat_mW']/1000))
    emissivity=.9 if radiation else 0
    therm,T=solve_sheet(b,sources,emissivity,convection)
    for row in stage:
        f=b.b.FindFootprintByReference('U_BUCK_5V_BANK'+str(row['bank']))
        x,y=xy(f);ix=int((x-b.x0)/.5);iy=int((y-b.y0)/.5)
        # The board temperature for Psi_JB is measured on a trace at the
        # package perimeter. Use the hottest cell within 1 mm outside the body.
        outlines=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==pcb.F_Fab and v.Type()==pcb.PCB_SHAPE_T]
        body=box(min(mm(v.GetLeft()) for v in outlines),min(mm(v.GetTop()) for v in outlines),
                 max(mm(v.GetRight()) for v in outlines),max(mm(v.GetBottom()) for v in outlines))
        adjacent=body.buffer(1).difference(body);temps=[]
        for j in range(iy-6,iy+7):
            for i in range(ix-6,ix+7):
                if adjacent.covers(Point(*b.xy_of(j,i,.5))):temps.append(T[j,i])
        rise=float(np.max(temps))
        board_limit=150-8.6*row['ic_W']
        row.update(board_rise_K=round(rise,2),junction_C_at_50C=round(50+rise+8.6*row['ic_W'],2),
                   maximum_adjacent_board_C=round(board_limit,2),margin_to_limit_K=round(board_limit-50-rise,2))
        if not radiation:
            # Under convection alone, a change in the common ambient translates
            # every temperature by the same amount for this fixed power budget.
            row['maximum_ambient_at_stated_convection_C']=round(board_limit-rise,2)
    return dict(board_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),ambient_C=50,convection_per_face_W_m2K=convection,surface_emissivity=emissivity,radiation_model='Stefan–Boltzmann, view factor 1 on both faces' if radiation else 'zero radiative heat rejection',
                efficiency=efficiency,output_V=output_volts,psi_JB_K_W=8.6,junction_limit_C=150,total_W=therm['total_heat_w'],
                sheet_model='0.5 mm cells with the occupied copper area from all six layers at a common local board temperature',
                junction_reference='Hottest board cell within 1 mm of the package perimeter, plus IC watts times Psi_JB',
                inductor_DCR_typical_25C_ohm=.007,inductor_DCR_temperature_C=winding_temperature,
                offboard_3V3_load_W=5*.05*3.3,
                component_data=['https://www.ti.com/lit/ds/symlink/tps56c215.pdf',
                                'https://www.ti.com/lit/an/spra953d/spra953d.pdf',
                                'https://www.bourns.com/docs/product-datasheets/srp1265a.pdf',
                                'https://www.mouser.com/datasheet/2/240/Littelfuse-Automotive-Blade-Fuse-TAC-ATO-58V-23798.pdf'],
                unresolved_steady_copper=missing,sources=sources,banks=stage,heat_balance=therm)
if __name__=='__main__':
    board,loss,result=map(Path,sys.argv[1:4])
    out={'open_view':evaluate(board,loss),'blocked_view':evaluate(board,loss,radiation=False),
         'budget_efficiency':evaluate(board,loss,efficiency=.91),
         'budget_blocked_view':evaluate(board,loss,efficiency=.91,radiation=False),
         'forced_convection':evaluate(board,loss,efficiency=.91,radiation=False,convection=25)}
    result.write_text(json.dumps(out,indent=2)+'\n')
    for k,v in out.items(): print(k,v['banks'],'unresolved copper',v['unresolved_steady_copper'])
