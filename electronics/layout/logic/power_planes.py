#!/usr/bin/env python3
"""Build the logic power regions and calculate their pad-to-plane fan-outs."""
import math
from collections import defaultdict

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from route_cuts import E, Contract, pcb, F, IN1, IN2, IN3, IN4, B
from route_cuts import HIGH_SPEED, add_zone, dump, engine, position, segment, new_via, via_ok, save
from common import vec
from power_check import pad_poly, polys

LAYOUT = E/'layout/logic'
ARCHIVE = LAYOUT/'ref/before-plane-layout/logic.kicad_pcb'
CHECKS = LAYOUT/'plane-checks'
GND, VIN, B1, B2, VIO = 'LOGIC_GND', '+12V_LOGIC', '+5V_SYS', '+5V_USBC_BANK2', '+3V3_CLEAN'
ORIN_IN, ORIN_OUT = '+12V_ORIN_IN', '+12V_ORIN_OUT'
AUX, BAT, VBAT = '+5V_AUX', 'LIPO_IN', 'LIPO_UPS_VBAT_BUS'
SW1, SW2 = 'BUCK5_B1_SW', 'BUCK5_B2_SW'
VBUS = 'USB_HOST_VBUS_RAW', 'USBC_DATA_15W_1_VBUS', 'USBC_DATA_15W_2_VBUS'
POWER = {GND,VIN,B1,B2,VIO,ORIN_IN,ORIN_OUT,AUX,BAT,VBAT,SW1,SW2,*VBUS}
BOARD = box(.33,.33,109.67,111.67)
MOVES = {'TP_TAP_5V': (50,109), 'TP_TAP_GND_2': (55.5,109.75),
         'TP_TAP_12V': (3,17.75), 'TP_TAP_GND_1': (3,12.6),
         'F_AUX_5V': (87.6,74)}


def band(width, *points):
    return LineString(points).buffer(width/2, join_style=2)


class Plan:
    def __init__(self, contract, board):
        self.c, self.b = contract, board
        self.moved = {}
        for ref, xy in MOVES.items():
            fp = board.FindFootprintByReference(ref)
            self.moved[ref] = {'old': position(fp), 'new': xy}
            fp.SetPosition(vec(*xy))
            if ref=='F_AUX_5V':
                fp.SetOrientationDegrees(180)
            self.moved[ref]['rotation']=fp.GetOrientationDegrees()
        self.pads = defaultdict(list)
        self.areas = defaultdict(list)
        self.drop_log = {}
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                if pad.GetNetname() in POWER:
                    self.pads[(fp.GetReference(),pad.GetNumber())].append(pad)
        self.xy = {key: position(p[0]) for key,p in self.pads.items()}

    def pour(self, net, layer, shape, priority=30):
        self.areas[net,layer,priority].append(shape.intersection(BOARD))

    def rail(self, net, layer, width, *points, priority=30):
        self.pour(net,layer,band(width,*points),priority)

    def regions(self):
        # In3 primary supply polygons. B.Cu parallels the trunk where copper
        # exceeds the capacity of a 35 um foil or crosses another In3 region.
        self.rail(VIN, IN3, 8.0, (12.2,8.1),(17,15),(22.8,28),(22.8,60))
        self.rail(VIN, IN3, 7.5, (20.6,72),(21.3,82),(22.2,96),(24,104),priority=48)
        self.pour(VIN,IN3,box(2,9,23,27))
        self.pour(VIN,F,box(8.0,5.7,17.7,17.45),45)
        self.rail(VIN,F,6.7,(12.2,8.1),(12.7,14.1),(9.5,17.5),(3,17.75),priority=45)
        self.rail(GND,F,7.5,(5,8.1),(3.9,10.6),(3,12.6),priority=49)
        self.rail(VIN,F,6.0,(11.1,11),(15.0,17),(19.25,24.65),priority=45)
        self.pour(VIN,B,box(8.2,4.6,22.5,27.85),25)
        # The northwest regulator mounting hole splits both straight 12 V
        # regions at y=62.8. Go round the east side on B.Cu.
        self.rail(VIN,B,4.7,(20.9,25),(22.8,31),(22.8,53.9),(23.5,56.2),
                  (29.65,60.3),(29.65,65.35),(23.3,70.2),(20.7,74),(20.3,78.4),priority=76)
        self.rail(VIN, IN2, 3.4, (5.6,61),(13.7,64),(17,67),(20,72),priority=43)
        self.rail(VIN, IN2, 2.0, (14.5,77.6),(18.6,78.4),(20.5,76.9),priority=43)
        self.rail(VIN, IN3, 4.0, (14,100),(23,102),(29,104))
        self.rail(VIN, IN2, 1.1, (18,20),(27,15),(39,11),(46,11),priority=35)
        self.rail(VIN,F,1.35,(22.25,97.28),(22.23,99.03),(22.75,101.05),priority=70)
        self.rail(VIN, F,1.2,(14.45,77.60),(16.15,78.68),(19.93,78.12),priority=68)
        self.rail(VIN, IN3,3.0,(14.45,77.60),(19.05,78.45),(22.0,80.0),priority=42)
        self.rail(VIN, IN2,1.3,(21.7,84.90),(21.7,80),(20.4,78.2),priority=45)

        self.pour(B2,IN3,box(1.4,28,17.8,89),32)
        self.rail(B2,IN3,14.0,(10,73),(11,84),(25,86.2),(36,89.4),(41,94.5),priority=32)
        self.rail(B2,IN3,7.0,(5,84),(4.3,98.9),priority=32)
        self.rail(B2,IN3,3,(10,91),(16,94.5),priority=33)
        self.rail(B2,B,5.5,(16.5,29),(15.5,47),(15.0,70),(15.1,83),(28,88),(36,89.2),priority=46)
        self.pour(B2,B,box(2.2,76,17.3,89),24)
        self.pour(B2,F,box(25.5,83.2,41.7,95.2),32)
        self.pour(B2,F,box(12.7,46.3,18.55,51.3),35)
        self.pour(B2,F,box(11,55.5,15.16,60.2),35)
        self.pour(B2,F,box(7.5,78.5,12.1,82.0),35)

        self.pour(B1,IN3,box(27,25,52,81),26)
        self.rail(B1,IN3,8.0,(34,33),(47,18),(51,6),(61,2),priority=26)
        self.rail(B1,IN3,5.5,(87.6,17),(87.6,85),priority=29)
        self.pour(B1,B,box(24.5,1,108.8,111),12)
        self.pour(B1,F,box(24.75,63,40,73.35),31)
        self.rail(B1,B,9.0,(29.5,68.75),(36,71),(44.5,79),(46,91),(48,99),(50,109),priority=22)
        self.rail(B1,IN3,11.0,(31,69),(40,76),(46,91),(49,99),(50,109),priority=34)
        self.rail(B1,IN2,1.8,(15.45,42.52),(16,34.3),(21.3,33.5),(25.5,34.9),(30,38),priority=40)
        self.pour(B1,IN3,box(26,51,43.7,66),27)
        self.rail(B1,B,4.5,(15.4,42.52),(18.24,41.0),(27,41.0),(34.5,41.0),priority=37)
        self.rail(B1,B,2.1,(23.25,37.66),(27.25,37.66),(31.5,39),(34.4,42),(35,47),priority=54)
        self.rail(B1,B,2.6,(29.0,56),(32.15,56.22),(36,58.2),priority=42)
        self.rail(B1,IN2,2.1,(22.8,37.6),(26,37.45),(33,40.0),(35,41.0),priority=40)
        self.rail(B1,IN2,2.4,(12.15,76.28),(16,71.4),(19.98,68.5),(29.23,67.0),priority=48)
        self.rail(B1,B,4.0,(55,62.6),(65.2,62.6),(68.5,62.6),(70,65.05),(75,65.0),priority=45)

        self.rail(VIO,IN3,13.0,(48,10),(61,22),(70,50),(71.5,70),(69.5,98),(63,103),priority=30)
        self.rail(VIO,IN3,7.4,(54,41),(65,49),(74,55),(94,56),priority=30)
        self.pour(VIO,IN3,box(55.2,47.25,74.2,64.2),30)
        self.rail(VIO,IN2,1.8,(44,38),(51,38),(59,46),(68,49),priority=45)
        for yy in (14.54,39.49,56.65,79.64):
            self.rail(VIO,IN2,1.6,(85.08,yy),(90,yy),(95.5,yy+2),priority=45)
        self.rail(VIO,IN3,7.0,(95,16),(95,87),priority=30)
        self.rail(VIO,IN3,6.0,(69,76),(68,104),(47,108),(18,108),priority=30)
        self.rail(VIO,IN2,1.6,(49,11),(46,14),(37,16),(25,15.9),(11,22),priority=44)
        self.rail(VIO,IN2,1.8,(52,43),(38,44),(23,45.5),(7.28,45.95),priority=34)
        self.rail(VIO,IN2,1.8,(64,86),(56,98),(43,103),(36,106),(19,108),(13,105),(5.4,101),priority=44)
        self.rail(VIO,IN3,3.3,(63,103),(61,97.5),(67,94.0),priority=35)
        self.rail(VIO,IN2,2.1,(62.5,97.6),(57.9,98.1),(57.9,101.3),(53.5,103.7),priority=67)
        self.rail(VIO,IN2,2.0,(11.4,20.6),(22,20.2),(35.5,17),(45.8,7.75),priority=55)
        self.rail(VIO,IN2,2.0,(17.75,108.7),(32,108.5),(43.3,106),(50.5,103),(57,101.5),(62.9,103.2),priority=56)
        self.rail(VIO,IN2,1.4,(95,21),(94,8),(81.7,1.7),priority=34)
        self.rail(VIO,IN3,1.9,(69.5,59),(57,64),(48,74),(42.2,83.1),(45,90.7),priority=30)
        self.pour(VIO,F,box(67.7,54.4,77.2,62.0),40)

        self.rail(ORIN_IN,F,3.9,(25.45,15.25),(26.2,15.3),(28.8,18),(32.75,23),(32.75,26.3),priority=57)
        self.pour(ORIN_IN,F,box(22.8,15.08,26.15,15.43),60)
        self.rail(ORIN_IN,F,1.2,(24.0,15.25),(22.15,15.25),(20.98,18.75),priority=57)
        self.rail(ORIN_IN,IN3,7.8,(27.7,17.8),(31,21),(32.75,26.4),priority=42)
        self.rail(ORIN_OUT,IN3,7.8,(26.4,13.4),(28,10),(29.8,7.9),priority=44)
        self.rail(ORIN_IN,B,4.0,(26.7,16.8),(31,20.6),(32.75,26.4),priority=44)
        self.rail(ORIN_OUT,B,4.0,(26.4,13.25),(29.8,7.9),priority=44)
        self.rail(ORIN_IN,IN2,1.3,(32.7,25),(24.5,23),(19.0,19),(12.68,16.15))

        # The RGB fuse is next to its header. Cross over the other
        # header contacts on In2 and enter pin 1 at its plated hole.
        self.rail(AUX,IN2,4.5,(86.1,74),(84,71.75),(81,71.65),(79.5,74),priority=61)
        self.pour(B1,F,box(88.1,71.9,92.75,76.1),64)
        self.pour(B1,B,box(88.0,71.8,93.0,76.2),46)
        self.rail(AUX,B,3.2,(86.1,74),(84,71.75),(81,71.65),(79.5,74),priority=62)
        self.rail(BAT,IN2,3.3,(25.5,109.5),(31,106),(43.3,95),(43.3,91.6),priority=49)
        self.pour(VBAT,IN2,box(34.1,87.5,39.9,92.95),61)
        self.rail(VBAT,IN2,3.5,(37.5,90.2),(39.4,84),(40,73),(45.22,61.07),priority=57)

        for n,ox,oy in ((SW1,0,0),(SW2,2.3,20.9)):
            pts=[(21.05+ox,75+oy),(23.2+ox,75+oy),(27+ox,77.75+oy),(29.23+ox,80.25+oy)]
            self.pour(n,F,band(6.2,*pts).intersection(box(21.1+ox,72.7+oy,32.2+ox,83.5+oy)),53)
            self.pour(n,F,box(20.84+ox,74.51+oy,22.25+ox,75.49+oy),78)
            self.rail(n,F,3.0,(22.45+ox,75.05+oy),(23.9+ox,75.05+oy),priority=76)
            self.rail(n,F,.19,(17.125+ox,75.125+oy),(20.95+ox,75.30+oy),priority=79)

        port_paths = (
            ((13.95,28.7),(11.0,30),(10.7,33.55),(10.7,38.45),(11.75,41.04)),
            ((16.3,78.6),(12.0,75.8),(10.6,74.45),(10.6,69.55)),
            ((3.3,78),(3.2,63),(7.2,58),(10.35,56.45),(10.35,51.55)),
        )
        for n,pts in zip(VBUS,port_paths):
            self.rail(n,B,4.6,*pts,priority=39)
        self.rail(VBUS[0],B,2.0,(11,30),(6,29),(5.85,29.1),priority=39)
        self.rail(VBUS[0],B,1.6,(11.7,41),(1.27,42.3),priority=39)
        self.rail(VBUS[0],B,1.8,(10.7,36),(13.98,36),priority=39)
        self.rail(VBUS[1],B,1.8,(10.7,72),(13.98,72),priority=39)
        self.rail(VBUS[2],B,1.8,(10.7,54),(13.98,54),priority=39)
        self.rail(VBUS[1],B,3.4,(16.3,78.6),(17.75,79.15),(18.95,83.9),priority=44)
        self.rail(VBUS[1],IN2,2.5,(17.8,79),(17.9,93),(19.07,103.25),priority=50)
        self.rail(VBUS[2],IN2,2.0,(3.2,78),(3.6,82),(7.7,84.55),priority=51)
        self.rail(VBUS[0],B,2.5,(2.75,40.5),(1.4,42.05),priority=48)
        self.rail(VBUS[1],IN2,1.7,(17,80),(19,93),(19.07,103.25),priority=40)
        self.rail(VBUS[2],IN2,1.8,(5.4,80.55),(2,88),(1.8,96.08),priority=40)
        self.rail(VBUS[2],B,2.0,(3.3,78),(6,83),(7.7,84.55),priority=39)
        self.pour(GND,F,BOARD,0)
        self.pour(GND,B,BOARD,0)
        for layer in (IN1,IN4):
            self.pour(GND,layer,BOARD,0)

    def collector(self, ref, num, amps, bounds, path=(), layers=(), priority=67):
        n = self.pads[ref,num][0].GetNetname()
        land = box(*bounds)
        if path:
            land = land.union(band(.26,*path))
        self.pour(n,F,land,priority)
        for layer in layers:
            self.pour(n,layer,box(*bounds).buffer(.35),priority)
        self.arrays.append((ref,num,n,amps,box(*bounds),land))

    def fields(self):
        self.arrays = []
        cut = self.collector
        cut('TP_TAP_12V','1',17.5,(.52,15.5,13.5,20.25),layers=(IN3,B))
        cut('TP_TAP_GND_1','1',17.5,(.52,8.8,8.05,14.95),layers=(B,IN2))
        self.rail(GND,IN2,15,(5.1,8.1),(4.5,15.8),priority=56)
        cut('TP_TAP_GND_2','1',17.5,(53.7,101.0,60.65,111.65),layers=(B,))
        self.rail(GND,B,12,(56.8,109),(62,97),(67,84),(68,66),(67,45),priority=36)
        cut('TP_TAP_5V','1',17.5,(44.6,102.2,55.5,111.45),layers=(B,IN3))
        cut('TP_TAP_3V3','1',1.7,(16.68,106.2,20.0,111.35),layers=(IN3,))
        cut('L_BUCK5_B1','2',17.5,(24.7,62.7,40.4,73.4),layers=(B,IN3))
        cut('L_BUCK5_B2','2',10.572,(24.7,83.8,40.5,93.25),layers=(B,IN3))
        for index, y, amps, x, upper, lower in (
            (1,75,1.07,19.95,(20.23,71.88),(19.93,78.12)),
            (2,95.9,4.54,22.25,(22.52,92.78),(22.23,99.03)),
        ):
            converter=f'U_BUCK_5V_BANK{index}'
            up = self.xy[converter,'11']
            down = self.xy[converter,'2']
            # The adjacent VIN bypass pad shares the copper tongue. The
            # array sits beyond the package lead, beside the capacitors.
            cut(converter,'11',amps/2,(x-1.25, upper[1]-3.3,x+2.8,upper[1]+.65),
                (up,(x,upper[1]+.27),upper),(B,IN3),priority=70)
            cut(converter,'2',amps/2,(x-1.8, lower[1]+.25,x+3.4,lower[1]+4.35),
                (down,(x,lower[1]+.25),lower),(B,IN3),priority=70)
            for pin,sign in (('4',1),('9',-1)):
                at=self.xy[converter,pin]
                strip=box(x+.75,min(at[1]-.23,y+sign*3.25),x+4.8,max(at[1]+.23,y+sign*3.25))
                self.pour(GND,F,strip,65)
                self.arrays.append((converter,pin,(GND),(.8 if index==1 else 2.24),strip,strip))
        # Both Orin power paths are continuous outer pours. The clip and XT60
        # plated lands tie their In3 and B regions at the far ends.
        self.rail(ORIN_IN,F,.31,(24,15.25),(25.62,15.25),(25.95,15.61),(27.28,17.16),priority=75)
        for zone in self.b.Zones():
            if not zone.GetIsRuleArea() and zone.IsOnLayer(pcb.F_Cu) and zone.GetNetname()==ORIN_OUT:
                self.pour(ORIN_OUT,F,polys(zone.GetFilledPolysList(pcb.F_Cu)),74)
        for t in self.b.GetTracks():
            if t.GetNetname()==ORIN_OUT and t.GetLayer()==pcb.F_Cu and t.Type()==pcb.PCB_TRACE_T:
                self.pour(ORIN_OUT,F,band(t.GetWidth()/1e6,*segment(t)),74)
        cut('U_EFUSE_SBC_HDR','5',4.56,(13.82,32.7,19.65,35.9),((14.45,31.1),(14.45,32.5),(15.04,33.09)),(IN3,))
        cut('U_EFUSE_SBC_HDR','6',4.56,(6.2,25.75,14.32,29.65),((13.95,31.1),(13.95,29.45),(13.5,29.0)),(B,IN3))
        cut('U_EFUSE_PORT_1','5',4.56,(17.7,82.8,22.6,87.5),((16.2,82.85),(17.5,82.85),(18.3,83.5)),(IN3,))
        cut('U_EFUSE_PORT_1','6',4.56,(15.65,76.1,20.5,82.12),((16.2,82.35),(17.6,82.35),(18.3,81.4)),(B,IN3))
        cut('U_EFUSE_PORT_2','5',4.56,(5.75,81.4,10.0,86.15),((5.4,81.05),(6.7,81.05),(7.5,81.85)),(IN3,))
        cut('U_EFUSE_PORT_2','6',4.56,(.75,73.5,4.2,80.65),((5.4,80.55),(3.75,80.55)),(B,IN3))
        for n,y in (('J_USBC_UPSTREAM_DATA',36),('J_USBC_DATA_15W_1',72),('J_USBC_DATA_15W_2',54)):
            for pin,s in (('A4',-1),('A9',1)):
                at = self.xy[n,pin]
                yy=at[1]
                outer=(yy+.62,yy+1.92) if s<0 else (yy-1.92,yy-.62)
                # Pass on the inboard side of the locating drill, then
                # turn under the connector between the two drill clearances.
                turn=(yy-.72*s)
                neck=(at,(7.93,yy),(7.77,yy-.24*s),(7.55,turn),(6.45,turn))
                cut(n,pin,2.28,(2.05,outer[0],7.68,outer[1]),neck,(B,),priority=72)
                self.rail(self.pads[n,pin][0].GetNetname(), B,2.4,(5.6,at[1]),(10.5,at[1]),priority=39)
            for pin,s in (('A1',1),('A12',-1)):
                x,yy = self.xy[n,pin]
                cut(n,pin,2.28,(x-.2,min(yy-.27, yy+2.0*s),x+4.4,max(yy+.27,yy+2.0*s)))
                self.rail(GND,F,1.0,(x,yy),(7.75,yy+.45*s),(7.73,yy+1.07*s),priority=71)
        cut('U_LDO_3V3_CLEAN','2',1.7,(71.35,57.25,77.65,62.53),layers=(IN3,))
        cut('F_AUX_5V','2',3.0,(83.95,71.85,86.92,76.1),layers=(IN2,B),priority=70)
        cut('F_AUX_5V','1',3.0,(88.2,71.8,92.65,76.25),layers=(B,),priority=71)
        cut('J_LIPO_UPS_BACKUP','1',1.5,(24.6,108.55,31.7,111.45))
        cut('J_LIPO_UPS_BACKUP','2',1.5,(25.5,105.0,29.5,108.14),((24.95,107.775),(26.3,107.775)))
        cut('F_LIPO','1',1.5,(42.7,90.45,48.4,96.0))
        cut('F_LIPO','2',1.5,(34.3,87.7,39.6,92.65))
        cut('POGO_SUP_VBAT','1',1.5,(42.6,58.65,49.9,64.3))

    def zone_shapes(self):
        # Resolve overlaps by the designed collector priority, then merge the
        # pieces of each supply. Keep holes in the native outlines so a
        # priority cut leaves a continuous region around the other rail.
        result = defaultdict(list)
        occupied = defaultdict(dict)
        for (n,l,p),gs in sorted(self.areas.items(),key=lambda row:(-row[0][2],row[0][0])):
            shape=unary_union(gs).buffer(0)
            other=unary_union([area for net,area in occupied[l].items() if net!=n])
            keep=shape.difference(other.buffer(.165))
            if not keep.is_empty:
                result[n,l].append(keep)
                occupied[l][n]=keep.union(occupied[l].get(n, Polygon()))
        return {key:unary_union(gs) for key,gs in result.items()}

    def draw(self):
        for z in list(self.b.Zones()):
            if not z.GetIsRuleArea():
                self.b.RemoveNative(z)
        # Keep signal copper outside the reserved lanes, including the critical
        # pairs. Regenerate signal copper crossing the power plane or arrays.
        top = {n:unary_union([g for (nn,l,p),gs in self.areas.items() if nn==n and l==F and p>=31 for g in gs])
               for n in POWER}
        reserved = unary_union([x for n,x in top.items() if n != GND])
        drops = [Point(44.55,29.21), Point(31.48,56.39)]
        vertical_fields = unary_union([area for _,_,_,_,area,_ in self.arrays]+drops).buffer(.49)
        for t in list(self.b.GetTracks()):
            n=t.GetNetname()
            if n in HIGH_SPEED:
                continue
            if n in POWER:
                self.b.RemoveNative(t)
                continue
            if t.Type()==pcb.PCB_VIA_T:
                at=Point(*position(t))
                blocked=vertical_fields.covers(at) or reserved.distance(at)<.43
            else:
                l=t.GetLayer()
                line=LineString(segment(t))
                blocked=l in (pcb.In1_Cu,pcb.In3_Cu,pcb.In4_Cu) or vertical_fields.intersects(line) or (
                    l==pcb.F_Cu and reserved.distance(line)<.20
                    and not n.endswith(('_FB','_BOOT','_XI','_XO')))
            if blocked:
                self.b.RemoveNative(t)
        self.reference_corridor = unary_union([
            LineString(segment(t)) for t in self.b.GetTracks()
            if t.GetNetname() in HIGH_SPEED and t.Type()==pcb.PCB_TRACE_T
        ]).buffer(.82)
        self.engr = engine(self.c,self.b)
        self.added=[]
        self.vias=defaultdict(list)
        for ref,num,n,i,a,land in sorted(self.arrays,key=lambda e:-e[3]):
            self.array(ref,num,n,i,a)
        self.branch_drops()
        self.pad_drops()
        self.engr.close()
        for (n,l),result in sorted(self.zone_shapes().items()):
            for poly in ([result] if result.geom_type=='Polygon' else getattr(result,'geoms',())):
                if poly.geom_type=='Polygon' and not poly.is_empty:
                    zone=add_zone(self.b,self.c,n,l,poly,0,minw=.16)
                    outline=zone.Outline()
                    for ring in poly.interiors:
                        hole=outline.NewHole(0)
                        for x,y in list(ring.coords)[:-1]:
                            outline.Append(vec(x,y),0,hole)
                    zone.SetLocked(True)
        for (ref,num), pads in self.pads.items():
            if ref.startswith(('XF_ORIN','J_UMBILICAL','J_ORIN')):
                for pad in pads:
                    pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)

    def place_via(self, n, site):
        nc=self.c.classes[n]
        v=new_via(self.b,self.engr,n,nc,*site,self.added)
        v.SetLocked(True)
        self.vias[n].append(site)

    def array(self,ref,num,n,amps,area):
        pads=self.pads[ref,num]
        target=math.ceil(amps/(.20 if n in (BAT,VBAT) else .255))
        nc=self.c.classes[n]
        area=area.intersection(BOARD.buffer(-.35)).buffer(-.23)
        area=area.difference(self.reference_corridor)
        if area.is_empty:
            self.drop_log[f'{ref}.{num}']=dict(net=n,amps=amps,target=target,placed=0)
            return
        # 0.66 mm pitch leaves 0.36 mm between the 0.30 mm bores. The
        # committed drill-to-drill minimum is 0.25 mm. Check the field
        # against pre-existing copper before adding its same-net barrels.
        pitch=.66
        x0,y0,x1,y1=area.bounds
        shell=unary_union([pad_poly(p,pcb.F_Cu) for p in pads])
        grid=[(round(x0+i*pitch+(pitch/2)*(j%2),4),round(y0+j*pitch,4))
              for j in range(1+int((y1-y0)/pitch)) for i in range(1+int((x1-x0)/pitch))]
        accepted=[]
        for xy in sorted(grid,key=lambda t:shell.distance(Point(*t))):
            spot=Point(*xy)
            if not area.covers(spot) or spot.distance(shell)<.32:
                continue
            if any(math.dist(xy,old)<.61 for old in self.vias[n]):
                continue
            if via_ok(self.engr,pads[0].GetNetCode(),nc,*xy):
                accepted.append(xy)
                if len(accepted)==target:
                    break
        for xy in accepted:
            self.place_via(n,xy)
        self.drop_log[f'{ref}.{num}']=dict(net=n,amps=amps,target=target,placed=len(accepted),sites=accepted)

    def branch_drops(self):
        # The USB hubs carry only 100 mA each. Bring each individual pad
        # out along a local breakout lane to a dedicated supply via.
        links = (
            ('U_USB_HUB_1','12', IN2, ((22.58,36.9825),(23.25,37.66)), (25.7,35.5)),
            ('U_USB_HUB_2','12', IN3, ((30.84,56.2175),(31.48,56.39)), (35.0,55.65)),
            ('R_XIAO_BOOT0_PD_4','2', IN1, ((44.55,29.21),), None),
            ('R_REC_BOOT_PU','1', IN2, ((60.99,97.59),(61.51,97.59)), (58.4,98.2)),
            ('J_EXP_A_4','2', IN2, ((11.12,20.91),(11.38,20.45)), (11.9,21.6)),
            ('C_USB_HUB1_V5','1', IN2, ((15.44,43.63),(15.9,44.08)), (15.65,42.0)),
        )
        for ref,num,layer,path,collector in links:
            pad=self.pads[ref,num][0]
            net=pad.GetNetname()
            cls=self.c.classes[net]
            pts=(position(pad),*path)
            if self.reference_corridor.covers(Point(*pts[-1])) or not via_ok(self.engr,pad.GetNetCode(),cls,*pts[-1]):
                continue
            if not all(self.engr.clear(pad.GetNetCode(),F,.19,.171,a,b) for a,b in zip(pts,pts[1:])):
                continue
            self.place_via(net,pts[-1])
            shape=band(.21,*pts).union(Point(*pts[-1]).buffer(.37))
            self.pour(net,F,shape,74)
            self.engr.poly(shape,pad.GetNetCode(),F,.16)
            if collector:
                self.rail(net,layer,1.25,pts[-1],collector,priority=54)

    def pad_drops(self):
        # A lead leaves along its long axis before spreading into a via land.
        # Through-hole pads already contact the planes at their solder lands.
        planes=defaultdict(list)
        for (n,l),area in self.zone_shapes().items():
            if l!=F:
                planes[n].append(area)
        planes={n:unary_union(gs) for n,gs in planes.items()}
        for key,pads in sorted(self.pads.items()):
            for pad in pads:
                n=pad.GetNetname()
                if n not in planes or pad.GetDrillSize().x or n in (SW1,SW2,ORIN_IN,ORIN_OUT):
                    continue
                if f'{key[0]}.{key[1]}' in self.drop_log:
                    continue
                at=position(pad)
                if any(math.dist(at,v)<1.0 for v in self.vias[n]):
                    continue
                if n==GND and key[0].startswith('J_USBC'):
                    continue
                shell=pad_poly(pad,pcb.F_Cu)
                cx,cy=position(pad.GetParentFootprint())
                dx,dy=at[0]-cx,at[1]-cy
                sx,sy=(1 if dx>=0 else -1),(1 if dy>=0 else -1)
                x0,y0,x1,y1=shell.bounds
                axes=[(sx,0),(-sx,0),(0,sy),(0,-sy)] if x1-x0>y1-y0 else [(0,sy),(0,-sy),(sx,0),(-sx,0)]
                cls=self.c.classes[n]
                for u,v in axes:
                    r=(x1-x0)/2 if u else (y1-y0)/2
                    for extra in (.31,.60,1.03):
                        end=tuple(round(a+d*(r+extra),4) for a,d in zip(at,(u,v)))
                        spot=Point(*end)
                        if not BOARD.buffer(-.35).covers(spot) or not planes[n].covers(spot) or self.reference_corridor.covers(spot):
                            continue
                        if any(math.dist(end,old)<.61 for old in self.vias[n]):
                            continue
                        if not via_ok(self.engr,pad.GetNetCode(),cls,*end):
                            continue
                        if not self.engr.clear(pad.GetNetCode(),F,.18,cls['clearance']+.012,at,end):
                            continue
                        self.place_via(n,end)
                        bridge=band(.20,at,end).union(spot.buffer(.34))
                        self.pour(n,F,bridge,66)
                        self.engr.poly(bridge,pad.GetNetCode(),F,cls['clearance'])
                        break
                    else:
                        continue
                    break


if __name__=='__main__':
    board=pcb.LoadBoard(str(ARCHIVE))
    candidate=Plan(Contract(E/'logic'),board)
    candidate.regions()
    candidate.fields()
    candidate.draw()
    save(board,CHECKS/'logic.kicad_pcb')
    dump(CHECKS/'collectors.json',candidate.drop_log)
    dump(CHECKS/'placement.json',candidate.moved)
