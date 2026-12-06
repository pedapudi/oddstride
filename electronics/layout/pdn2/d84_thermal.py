"""Compute mounted-board temperatures from actual copper, barrels and mask openings."""
import csv
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from shapely.geometry import box

from build_noiso import mm, pcb, hashfile
from d84_circuit import ROOT_DIR, SRC, WORK
import post

sys.path.insert(0, str(SRC))
from buck_analysis import losses
from protection import thresholds

result_path = WORK

AMBIENT = 40.0
LAMINATE_TG = 155.0
BOARD_MAX = LAMINATE_TG-25.
FET_MAX = 125.0
K_CU = 390.0
K_FR4 = .30
# Henkel TGP 5000 silicone/fibreglass pad, 0.508 mm uncompressed and 5 W/mK.
# Henkel publishes 0.41 °C in²/W at 10% compression for the 1.016 mm pad.
# Preserve its measured contact term and subtract the bulk thickness difference.
TIM_IMPEDANCE = .41*.0254**2 - (.001016-.000508)*.9/5
FET_JC = {'Q_BUCK_HS': 1.5, 'Q_BUCK_LS': .7, 'Q_OVP': .7, 'Q_OVP_FWD': .7}
FET_DRAIN = {'Q_BUCK_HS':'5', 'Q_BUCK_LS':'5', 'Q_OVP':'5', 'Q_OVP_FWD':'5'}
LOADS = {
    'Orange Pi': (42., 8.6, 3.7, .30, 4.3),
    'Jetson': (42., 12.6, 7.7, .30, 4.3),
    'Rated before USB-C shed': (42., 20., 10.65, 2., 5.35),
    '58.8 V brake upper bound': (58.8, 20., 10.65, 2., 5.35),
}


class PlateModel:
    def __init__(self, board, spec, *, mask_impedance=None, source_pads=None, fet_jc=None):
        self.board = board
        self.source_pads = {ref:{pad} for ref,pad in FET_DRAIN.items()} | (source_pads or {})
        self.fet_jc = FET_JC | (fet_jc or {})
        self.factor = round(spec['thermal']['cell_mm']/board.h)
        self.h = self.factor*board.h
        self.ny = math.ceil(board.ny/self.factor)
        self.nx = math.ceil(board.nx/self.factor)
        self.area = (self.h*1e-3)**2
        self.frac = self.raster([board.outline], [], holes=False)
        self.domain = self.frac > .01
        self.n = int(self.domain.sum())
        self.idx = np.full(self.domain.shape,-1, dtype=int)
        self.idx[self.domain] = np.arange(self.n)
        cu = [self.raster(board.net_geoms(i,None,('zone',)),
                          board.net_geoms(i,None,('pad','track','via'))) for i in range(6)]
        mask = []
        for d in board.b.GetDrawings():
            if isinstance(d,pcb.PCB_SHAPE) and d.GetLayer()==pcb.B_Mask and d.IsFilled():
                s,t = d.GetStart(),d.GetEnd()
                mask.append(box(mm(s.x),mm(s.y),mm(t.x),mm(t.y)))
        if not mask:
            raise RuntimeError('The PCB has no exposed thermal contact windows')
        self.contact = np.minimum(cu[5],self.raster(mask,[],holes=False))
        # Full-layer copper sheets joined by FR-4 and actual plated-through
        # barrels. Model barrel conductance end-to-end to avoid granting
        # a joint to copper separated from the barrel by an antipad.
        gap = board.st['gap_mm']*1e-3
        sheet = board.st['t_mm']*1e-3
        dielectric_sheet = np.r_[gap,0]/2 + np.r_[0,gap]/2
        gxy = [K_CU*t*c+K_FR4*d for t,c,d in zip(sheet,cu,dielectric_sheet)]
        gs = [[],[],[]]

        def connect(a,b,g):
            gs[0].append(np.asarray(a).ravel())
            gs[1].append(np.asarray(b).ravel())
            gs[2].append(np.broadcast_to(g,np.shape(a)).ravel())

        for layer,k in enumerate(gxy):
            for a,b in ((np.s_[:,:-1],np.s_[:,1:]),(np.s_[:-1,:],np.s_[1:,:])):
                both = self.domain[a]&self.domain[b]
                ka,kb = k[a][both],k[b][both]
                connect(self.idx[a][both]+layer*self.n,self.idx[b][both]+layer*self.n,
                        2*ka*kb/(ka+kb))
        ix=self.idx[self.domain]
        for layer,d in enumerate(gap):
            connect(ix+layer*self.n,ix+(layer+1)*self.n,K_FR4*self.area*self.frac[self.domain]/d)
        for barrel in board.barrels:
            if barrel['span']!=(0,5):
                continue
            iy,ix = self.cell_at(barrel['x'],barrel['y'])
            i = self.idx[iy,ix]
            if i < 0:
                continue
            area = math.pi*barrel['d_mm']*spec['plating_um']*1e-9
            conductance = K_CU*area/(board.st['thickness_mm']*1e-3)
            connect(i,i+5*self.n,conductance)
        i,j,w = [np.concatenate(g) for g in gs]
        size = 6*self.n
        M = sparse.csr_matrix((np.r_[w,w],(np.r_[i,j],np.r_[j,i])),shape=(size,size))
        self.air_g = np.zeros(size)
        self.plate_g = np.zeros(size)
        self.air_g[:self.n] = spec['thermal']['h_w_m2k']*self.frac[self.domain]*self.area
        self.plate_g[-self.n:] = self.contact[self.domain]*self.area/TIM_IMPEDANCE
        if mask_impedance:
            # Each contact area may have a different pad and bond line.
            self.plate_g[-self.n:] = 0.
            for rectangle, impedance in mask_impedance:
                contact = np.minimum(self.contact,self.raster([box(*rectangle)],[],holes=False))
                self.plate_g[-self.n:] += contact[self.domain]*self.area/impedance
            self.contact[self.domain] *= self.plate_g[-self.n:] > 0
        laplacian = sparse.diags(np.asarray(M.sum(axis=1)).ravel())-M
        self.solver = splu((laplacian+sparse.diags(self.air_g+self.plate_g)).tocsc(),
                           permc_spec='MMD_AT_PLUS_A')
        self.plate_fraction = self.solver.solve(self.plate_g)
        self.plate_only = splu((laplacian+sparse.diags(self.plate_g)).tocsc(),
                               permc_spec='MMD_AT_PLUS_A')

    def cell_at(self,x,y):
        # post.Board cells use the outline's lower left bounding coordinates.
        xc,yc = self.board.xy_of(0,0,self.h)
        return (math.floor((y-yc)/self.h+.5),math.floor((x-xc)/self.h+.5))

    def raster(self,zones,others,**kwargs):
        return self.board.raster(zones,others,h=self.h,**kwargs)[:self.ny,:self.nx]

    def part_cells(self,ref):
        pads = self.board.b.FindFootprintByReference(ref).Pads()
        pads = [p for p in pads if p.IsOnLayer(pcb.F_Cu)
                and (ref not in self.source_pads or p.GetNumber() in self.source_pads[ref])]
        shapes = [post.pad_shape(p,pcb.F_Cu) for p in pads]
        coverage = self.raster([],shapes,holes=False)[self.domain]
        if not coverage.any():
            raise RuntimeError(f'{ref} has no thermal source cells')
        return coverage, sum(s.area for s in shapes)

    def source(self, loads, copper):
        heat = np.zeros(6*self.n)
        if copper is not None:
            qq = np.zeros((self.ny*self.factor,self.nx*self.factor))
            qq[:copper.shape[0],:copper.shape[1]] = copper
            cells = qq.reshape(self.ny,self.factor,self.nx,self.factor).sum((1,3))[self.domain]
            # post.dc_check sums the six layers. Inject that loss on the
            # top face, placing it farther from the plate.
            heat[:self.n] = cells
        for ref,power in loads.items():
            coverage,_ = self.part_cells(ref)
            heat[:self.n] += power*coverage/coverage.sum()
        return heat

    def junctions(self,temp,loads):
        points = {}
        for ref,rjc in self.fet_jc.items():
            cov,area = self.part_cells(ref)
            # 100 µm SAC305 attach layer, 50 W/mK, above the actual exposed land.
            solder = 100e-6/(50*area*1e-6)
            points[ref] = float(temp[:self.n][cov>0].max()+loads[ref]*(rjc+solder))
        return points

    def ntc(self,temp):
        cov,_=self.part_cells('RT_BUCK')
        return float(np.average(temp[:self.n],weights=cov))

    def temp_limit(self,rise,loads,ntc_limit):
        k = self.plate_fraction
        # Linear thermal network with fixed losses and fixed ambient.
        plane = AMBIENT + min((BOARD_MAX-AMBIENT-rise[k>0])/k[k>0])
        for ref,rjc in FET_JC.items():
            cov,area=self.part_cells(ref)
            attach = 100e-6/(50*area*1e-6)
            idx=np.flatnonzero(cov>0)
            p=AMBIENT+min((FET_MAX-AMBIENT-rise[idx]-loads[ref]*(rjc+attach))/k[idx])
            plane=min(plane,p)
        return min(plane, AMBIENT+(ntc_limit-AMBIENT-self.ntc(rise))/self.ntc(k))

    def heat_map(self,temp):
        grid=np.full(self.domain.shape,np.nan)
        grid[self.domain]=temp.reshape(6,self.n).max(0)-AMBIENT
        return grid


def load_terms(vin, current, logic, fan, usb):
    terms = losses(current,vin)
    terms.update(U_LOGIC_EFUSE=logic**2*.0045,
                 U_FAN_EFUSE_1=fan**2*.0325,U_FAN_EFUSE_2=fan**2*.0325,
                 U_USBC_EFUSE=usb**2*.0183)
    # The operating budget uses 92% for 23.5 W per port. For the rating case
    # put the available charge power in the USB stage next to the hot zone
    # and use the 90% lower bound from the programmed power sharing check.
    if current < 20:
        terms.update(U_PDN_PD_1=23.5*(1/.92-1), U_PDN_PD_2=23.5*(1/.92-1))
    else:
        terms.update(U_PDN_PD_2=usb*12*(1-.90))
    return terms


def resistor_values(parts_path=None):
    with (parts_path or SRC/'parts.csv').open() as stream:
        values={r['ref']:r['value'] for r in csv.DictReader(stream)}

    def parse(ref):
        m=re.match(r'([0-9.]+)([kM]?)ohm',values[ref])
        return float(m[1])*{'':1,'k':1e3,'M':1e6}[m[2]]

    return parse


def evaluate(board,spec,q_dc,part_heat):
    model=PlateModel(board,spec)
    trips=thresholds(resistor_values())
    solutions={}
    for name,args in LOADS.items():
        vin,current,logic,fan,usb=args
        terms=load_terms(*args)
        # Keep the full-rated copper watts in all four spatial calculations.
        # This avoids removing dissipation from the hot copper at light load.
        heat=model.source(terms,q_dc)
        rise=model.solver.solve(heat)
        # The duration bound holds the pre-shed load through the entire
        # excursion. Thermal USB-C shedding may occur during that excursion.
        threshold = 'all_hot' if args[0]==58.8 else 'usb_hot'
        limit=model.temp_limit(rise,terms,trips[threshold][0])
        solutions[name]=(terms,rise,limit)
    rated=solutions['Rated before USB-C shed']
    braking=solutions['58.8 V brake upper bound']
    floor=math.floor(min(rated[2],braking[2]))
    rows={}
    for name,(terms,rise,limit) in solutions.items():
        temp=AMBIENT+rise+(floor-AMBIENT)*model.plate_fraction
        battery,current,*_=LOADS[name]
        rows[name]=dict(input_v=battery, output_a=current, buck_loss_w=sum(losses(current,battery).values()),
                        board_hot_c=float(temp.max()), junction_c=model.junctions(temp,terms),
                        thermistor_c=model.ntc(temp), max_plate_c=limit, board_heat_w=float(sum(terms.values())+q_dc.sum()),
                        plate_heat_w=float(model.plate_g@(temp-floor)))
    bare={}
    for ref in FET_JC:
        nt=model.plate_only.solve(model.source({ref:1.0},None))
        bare[ref]=model.junctions(nt,{r:1.0 if r==ref else 0.0 for r in FET_JC})[ref]
    terminal={}
    for ref in ('L_BUCK','R_BUCK_CS','R_OVP_CS'):
        nt=model.plate_only.solve(model.source({ref:1.0},None))
        cov,_=model.part_cells(ref)
        terminal[ref]=float(nt[:model.n][cov>0].max())
    result=dict(board_sha256=hashfile(board.path),ambient_c=AMBIENT,plate_temperature_c=floor,
                continuous_max_plate_c=rated[2], braking_max_plate_c=braking[2],
                contact_area_mm2=float(model.contact.sum()*model.area*1e6),
                pad_area_impedance_m2_k_w=TIM_IMPEDANCE, fet_junction_to_plate_k_w=bare,
                terminal_to_plate_k_w=terminal,
                cases=rows, thresholds=trips, thermal_uses='full-load copper loss in every case',
                pass_=floor>=AMBIENT and all(r['board_hot_c']<=BOARD_MAX and
                                            max(r['junction_c'].values())<=FET_MAX for r in rows.values()))
    (result_path/'thermal.json').write_text(json.dumps(result,indent=2)+'\n')
    for n,row in rows.items():
        print(n, row, flush=True)
    print('Plate specification',floor,'C at 40 C ambient',bare,flush=True)
    case_temp=AMBIENT+rated[1]+(floor-AMBIENT)*model.plate_fraction
    thermal=dict(peak_rise_c=float(case_temp.max()-AMBIENT),
                 mean_rise_c=float(np.mean(case_temp)-AMBIENT), at_mm=[0,0],
                 total_heat_w=rows['Rated before USB-C shed']['board_heat_w'],
                 cell_mm=model.h,h_w_m2k=spec['thermal']['h_w_m2k'],
                 k_fr4=K_FR4,k_cu=K_CU,copper_loss_w=float(q_dc.sum()),
                 full_load_junction_max_c=max(rows['Rated before USB-C shed']['junction_c'].values()),
                 plate_temperature_c=floor, sources=[{'ref':ref,'w':p} for ref,p in rated[0].items()],
                 heatsinks=[dict(type='6061 floor', temperature_c=floor)])
    k=np.argmax(case_temp) % model.n
    iy,ix=np.argwhere(model.domain)[k]
    thermal['at_mm']=list(board.xy_of(iy,ix,model.h))
    return thermal,model.heat_map(case_temp)


if __name__ == '__main__':
    post.fill=lambda board:None
    ambient_solver=post.thermal_check
    copper_only=None
    result_path=Path(sys.argv[sys.argv.index('--out')+1]).resolve().parent

    def check(board,spec,q,part_heat):
        global copper_only
        copper_only,_=ambient_solver(board,dict(spec,thermal=dict(spec['thermal'],sources=[])),q,[])
        copper_only['pass']=copper_only['peak_rise_c']<=20
        return evaluate(board,spec,q,part_heat)

    post.thermal_check=check
    status=post.main()
    destination=sys.argv[sys.argv.index('--out')+1]
    with open(destination) as f:
        report=json.load(f)
    report['copper_only_thermal']=copper_only
    with open(destination,'w') as f:
        json.dump(report,f,indent=2)
        f.write('\n')
    sys.exit(status)
