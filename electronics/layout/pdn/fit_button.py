"""Fit the ground-contact button onto the D88 board without changing any power via."""
import argparse
from pathlib import Path
from common import Contract, pcb, vec, fill
from finish_pdn import xy, Copper
from soft_adopt import update_parts
from gen import schematic

POSITIONS = {
    'C_BTN_EDGE': (123.3, 77.5, 180),
    'R_BTN_BIAS': (122.7, 76.02, 180),
    'C_BTN_FILTER': (87.0, 62.15, 180),
    'C_BTN_TIME': (94.7, 76.85, 180),
    'U_BTN_RESET': (91.81, 62.7, 180),
    'R_BTN_DIS': (92.45, 65.55, 180),
    'R_OFF_TH_HI': (97.84, 72.45, 0),
    'R_BTN_FB': (126.05, 77.1, 90),
    'R_OFF_TH_LO': (100.15, 69.0, 0),
}
RENAME = {'OFF_REQ_N':'BUTTON_PRESSED','OFF_MOTOR_RC':'BUTTON_RC',
          'MASTER_OFF':'BUTTON_SENSE','OFF_AUX_HOLD_N':'BUTTON_HOLD_N',
          'OFF_PC_DRV':'BUTTON_RC','OFF_PC_RC':'BUTTON_RC'}

def prepare(board, contract):
    root, symbols = schematic(contract)
    update_parts(board, contract, POSITIONS, root, symbols, contract.nc_names)
    for f in board.GetFootprints():
        if f.GetReference() in POSITIONS:
            x,y,angle=POSITIONS[f.GetReference()]
            f.SetPosition(vec(x,y))
            f.SetOrientationDegrees(angle)
    for label in board.GetDrawings():
        if isinstance(label, pcb.PCB_TEXT):
            legend = {'MASTER': 'RUN  LOCK', 'MASTER PWR': 'PWR BTN'}.get(label.GetText())
            if legend:
                label.SetText(legend)
    for ref in ('SW_ONBOARD_MASTER_PWR', 'J_MASTER_PWR_SCREW'):
        footprint = next(f for f in board.GetFootprints() if f.GetReference()==ref)
        for pad in footprint.Pads():
            pad.SetPinFunction(contract.pins[ref,pad.GetNumber()]['pin_name'])
    for t in list(board.GetTracks()):
        net=t.GetNetname()
        a,b=xy(t.GetStart()),xy(t.GetEnd())
        ends=(a,b)
        via=isinstance(t,pcb.PCB_VIA)
        top=not via and t.GetLayer()==pcb.F_Cu
        discard = not net or net not in contract.nets and net not in RENAME
        if net=='MASTER_CONTACT' and min(a[0],b[0])<60.2 and max(a[1],b[1])>110:
            discard=True
        if net=='MASTER_OFF' and not via and t.GetLayer()==pcb.B_Cu and (115.85,79.1) in ends:
            board.RemoveNative(t)
            continue
        if net=='MASTER_OFF' and min(a[0],b[0])>110:
            # The old R_OFF_PULL node is now the edge side of the starting capacitor.
            t.SetNet(board.FindNet('BUTTON_EDGE'))
            continue
        if net=='OFF_REF' and any(p in ends for p in ((93.525,68.4),(92.55,75.575))):
            discard=True
        if net=='+5V_PRI' and (91.875,68.4) in ends:
            discard=True
        if net=='OFF_REF' and top and a==(90.025,72.635) and b==(94.975,72.635):
            t.SetEnd(vec(93.525,72.635))
        if net=='OFF_PC_RC' and top:
            discard=True
        if net=='FAULT_N' and (88.86,70.52) in ends and (via or top):
            t.SetNet(board.FindNet('BUTTON_FB'))
            continue
        if net=='OFF_PC_DRV' and top:
            discard=True
        if net in ('FAULT_N','WIN','AUX_EN') and any(pt in ends for pt in (
                (90.35,72.01),(90.15,68.1875),(90.15,68.187499),
                (85.6525,97.9),(86.25,96.55),(86.3,96.5))):
            discard=True
        if net=='PWR_GND' and not via and any(pt in ends for pt in (
                (52.0,113.2),(85.15,75.9),(90.8625,62.7),(92.1,62.7),(92.1,61.75),(92.1,63.65),
                (84.875,73.8),(93.1375,63.65),(93.275,65.55),(93.975,76.9),(92.55,77.225))):
            discard=True
        # Remove the dead ends that previously terminated at a timer or its clamp.
        if net=='WIN' and any(pt in ends for pt in ((90.85,67.099999),(89.9,66.15),(89.9,65.5),(88.35,63.95),(88.35,59.8))):
            discard=True
        if net=='AUX_EN' and any(pt in ends for pt in ((90.45,96.5),(93.0,99.05),(97.35,99.05))):
            discard=True
        if net=='FAULT_N' and (via and a==(90.35,83.25) or t.GetLayer()==pcb.In4_Cu and
                any(pt in ends for pt in ((90.35,83.25),(88.0,85.6),(86.2,85.6),(84.2,87.6),(84.2,91.45)))):
            discard=True
        if net=='PWR_GND' and top and (94.05,64.775) in ends:
            discard=True
        if net=='+5V_PRI' and via and a==(91.25,68.35):
            discard=True
        if net=='OFF_MOTOR_RC' and (87.95,75.1875) in ends:
            discard=True
        if discard:
            board.RemoveNative(t)
        elif net in RENAME:
            t.SetNet(board.FindNet(RENAME[net]))
    for t in board.GetTracks():
        if isinstance(t,pcb.PCB_VIA) and t.GetNetname() in {'VBAT_RAW','VBAT_PROT','HS_DRAIN_NODE','VBUS_MOTOR','PWR_GND'}:
            t.SetIsFree(True)

def route(c):
    def point(x):
        return c.at(*x.split('.')) if isinstance(x,str) else x
    def wire(net,layer,*points):
        c.track(net,layer,list(map(point,points)))
    def via(k,pt,*turns):
        c.stub(*k.split('.'),pt,turns)
    # Keep the original through-via apertures over the protected feed.
    # Long connections in this area use its two signal layers.
    wire('SYS_PWR_EN',3,'SW_ONBOARD_MASTER_PWR.2',(54.0,112.0),(52.9,110.9),(52.9,106.76),(53.51,106.15),(55.77,106.15),(56.3,105.62),(56.3,105.0))
    via('Q_PCOFF.3',(83.31,97.90))
    wire('SYS_PWR_EN',2,(83.31,97.90),(85.36,99.95))
    wire('PWR_GND',0,'Q_OFF_SENSE.3','Q_OFF_SENSE.4')
    # Left side of the reset switch faces the pull-up, input filter and supply.
    wire('BUTTON_PRESSED',0,'C_BTN_FILTER.1',(87.9375,62.3125),(87.9375,63.1))
    wire('PWR_GND',0,'C_BTN_FILTER.2',(85.82,62.55),(85.82,63.37),(86.5,64.05))
    wire('BUTTON_PRESSED',0,'U_BTN_RESET.4',(90.02,61.75),(89.46,62.31),(88.0,62.31),'C_BTN_FILTER.1')
    wire('PWR_GND',0,'U_BTN_RESET.3',(93.1375,59.4625),'C_OFF_PC_BYP.2')
    wire('PWR_GND',0,'R_BTN_DIS.2',(90.55,65.65))
    wire('BUTTON_DIS',0,'U_BTN_RESET.1',(93.1375,65.4125),'R_BTN_DIS.1')
    wire('BUTTON_RC',0,'U_BTN_RESET.2',(94.075,62.7))
    via('U_BTN_RESET.5',(90.84,64.38))
    c.track('+5V_PRI', 1, [(90.84,64.38),(91.42,65.14),(91.42,68.18),(91.25,68.35)], width=.55)
    # existing VCC bypass
    wire('+5V_PRI',0,'C_OFF_PC_BYP.1',(90.825,59.55),(89.84,60.535),(88.6,60.535),(87.9375,61.2))
    # Comparator reference and positive feedback use opposite sides of the package.
    wire('+5V_PRI',0,'R_OFF_TH_HI.1',(97.65,71.315),'C_OFF_BYP.1')
    wire('OFF_REF',0,'R_OFF_TH_HI.2',(98.165,73.14),(97.845,73.46),(96.745,73.46),(96.30,73.905),'U_OFF_CMP.5')
    wire('OFF_REF',0,(93.525,72.635),(93.525,73.155),(94.275,73.905),'U_OFF_CMP.5')
    wire('BUTTON_FB',0,'U_OFF_CMP.1',(91.8,70.095),(94.34,72.635),'U_OFF_CMP.6')
    wire('OFF_REF',0,'R_OFF_TH_HI.2',(98.75,71.865),(98.75,69.575),'R_OFF_TH_LO.1')
    wire('PWR_GND',0,'C_BTN_TIME.2',(92.65,77.9),(93.05,78.3))
    wire('BUTTON_RC',0,'C_BTN_TIME.1',(97.85,77.7))
    wire('BUTTON_RC',0,(97.45,74.35),(97.0,74.8),(97.0,76.6),'C_BTN_TIME.1')
    wire('BUTTON_RC',0,(87.825,73.8),(86.9,74.725),(86.9,75.25),(85.9,76.25),(85.9,77.75),(86.425,78.275),(87.5,78.275),(88.25,77.525),(88.25,77.1))
    # The existing signal-layer trunks reach the latch alongside the link.
    wire('BUTTON_FB',1,(88.86,70.52),(89.2,70.18),(92.4,70.18),(96.65,74.43),(96.65,77.9),(97.8,79.05),(104.0,79.05),(105.0,78.65),(105.62,78.28),(106.0,78.05),(106.6,77.65),(107.38,76.91),(107.9,76.18),(108.35,75.3),(110.35,73.3),(124.7,73.3),(125.4,74.0),(125.4,75.5))
    via('R_BTN_FB.2',(125.4,75.5))
    via('R_BTN_FB.1',(125.85,78.8))
    wire('SYS_PWR_EN',1,(112.55,75.85),(113.2,76.5),(122.7,76.5),(123.7,77.5),(124.55,77.5),(125.85,78.8))
    via('C_BTN_EDGE.1',(124.10,78.50))
    wire('BUTTON_SENSE',5,(114.2,77.45),(116.7,74.95),(120.7,74.95),(122.5,76.75),(123.5,76.75),(124.10,77.35),(124.10,78.50))
    wire('BUTTON_EDGE',0,'C_BTN_EDGE.2',(121.5,77.5),(120.675,76.675),'R_OFF_PULL.2')
    via('R_BTN_BIAS.2',(119.65,74.275),(121.875,74.65),(121.5,74.275))
    wire('BUTTON_SENSE',5,(119.65,74.275),(119.65,74.70),(119.65,74.95))
    via('R_BTN_BIAS.1',(124.25,75.15))
    wire('MASTER_SRC',2,(120.3,79.1),(121.7,77.7),(123.1,77.7),(124.25,76.55),(124.25,75.15))



def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('target',type=Path)
    p.add_argument('--contract',type=Path,default=Path('pdn'))
    p.add_argument('--placement',action='store_true')
    args=p.parse_args()
    c=Contract(args.contract)
    c.out=args.target.resolve().parent
    b=pcb.LoadBoard(str(args.source))
    power_vias = {t.m_Uuid.AsString(): (t.GetNetname(), t.GetIsFree())
                  for t in b.GetTracks() if isinstance(t,pcb.PCB_VIA) and t.GetNetname()
                  in {'PWR_GND','VBAT_RAW','VBAT_PROT','HS_DRAIN_NODE','VBUS_MOTOR',
                      'VBAT_AUX','BRAKE_DRAIN','BRAKE_FEED','BRAKE_POS','PCH_DRAIN'}}
    prepare(b,c)
    if not args.placement:
        route(Copper(c,b))
    fill(b)
    for t in b.GetTracks():
        if isinstance(t,pcb.PCB_VIA) and t.m_Uuid.AsString() in power_vias:
            name, free = power_vias.pop(t.m_Uuid.AsString())
            if t.GetNetname() != name:
                raise ValueError(f'power via at {xy(t.GetPosition())} changed net')
            t.SetIsFree(free)
    if power_vias:
        raise ValueError('power via removed')
    if not pcb.SaveBoard(str(args.target),b):
        raise OSError(args.target)

if __name__=='__main__':
    main()
