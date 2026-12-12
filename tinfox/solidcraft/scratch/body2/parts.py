from cad import *
PZ=82.425
SEAM=196.5
CX=244.
def params(c,m):
    for s in c:
        p=s['params']
        if s['command']=='parameters.add' and p['name'] in m:p['expression']=m[p['name']]
    return c
def pack12():
    c=read(ROOT/'parts/m18_pack.json')
    # Case-front datum stays at the back of the head. Below the common T-head
    # the twelve pack adds 15 mm; the extra case length goes toward the hump.
    length=147.32; head_end=length-17; head_start=head_end-64.5
    for s in c:
        p=s['params'];n=p.get('name')
        if n=='Body':p.update(length=94,width=length,height=81.8,center=[0,length/2,40.9])
        elif n in ('Neck','Head'):p['center'][1]=head_start+32.25;p['center'][2]+=15
        elif n=='Hump':p.update(length=94,width=head_start,height=104.14-81.8,center=[0,head_start/2,(81.8+104.14)/2])
        elif n in ('NoseNotch','FrontRecess'):p['center'][1]+=head_end-118.4;p['center'][2]+=15
    return c
def receiver():
    c=params(par_source('pack_receiver'),{'rc_c':'57 mm','rc_kp_hx':'86.2 mm','rc_ks_x':'80 mm'})
    c=[s for s in c if s['params'].get('name') not in ('Fin','FinSketch','FinTop','InsFinTop','InsDoorTop','InsDoorBot')]
    # Remove the orphaned fin sketch and its finish at source.
    raw=params(par_source('pack_receiver'),{'rc_c':'57 mm','rc_kp_hx':'86.2 mm','rc_ks_x':'80 mm'})
    out=[];skip=False
    for s in raw:
        p=s['params']
        if p.get('name')=='FinSketch':skip=True
        if skip:
            if s['command']=='sketch.finish':skip=False
            continue
        if p.get('name') not in ('Fin','InsFinTop','InsDoorTop','InsDoorBot'):out.append(s)
    # Extend the inter-pack finger lane through the central stop web. The
    # two rail stops at X ±57 keep their original bearing surfaces.
    out += [box('PackReceiver','FingerOpening',[-10,-70,-70],[10,60,20],'cut'),
            cylinder('PackReceiver','FingerCrown',[0,-70,20],20,130,'Y')]
    return out
def end_frame():
    return [q for q in params(par_source('end_frame'),{'frame_z0':'-63 mm'}) if q['params'].get('name') not in ('CradlePad','LugReliefL','LugReliefR','RootTap','RootTaps')]
def floor():
    # Same 48 mm tongue interfaces, longer at each end. The floor supports
    # the rail-hung load after its 2 mm displacement allowance.
    c=params(par_source('floor'),{'floor_z':'-63 mm','sheet_t':'2 mm','floor_half_x':'109 mm','frame_face_x':'171.45 mm','plate_half_y':'84 mm','fl_hole_x0':'144 mm','fl_hole_x1':'165 mm'})
    for x in (-75,75):c.append(cylinder('Floor','WebMount'+str(x),[x,-75,-67],4.5,7))
    for x in (-113,113):
        # integral floor ears outside the case projection locate the service door
        c+=[box('Floor','DoorFoot'+str(x),[x-5,77,-65],[x+5,99,-63],'join'),cylinder('Floor','DoorFootTap'+str(x),[x,91,-66],2.5,5)]
    for x in (-113,113):
        c += [box('Floor','LowerTab'+str(x),[x-5,88,-63.5],[x+5,97,-52.5],'join'),
              cylinder('Floor','DoorThread'+str(x),[x,88,-57],2.5,10,'Y')]
    return c
def clip(name,lo,hi):
    return [box('Exterior','PartingCuts',lo,hi,'intersect'),C('body.rename',body='Exterior',name=name)]
def lid():
    b='LiftCover';c=clip(b,[A-1,-130,46.8],[SEAM-.35,130,118])
    # Clear the two fixed end-frame lands behind the descending cover skirt.
    # The +Z deck plane is now inside this continuous outer wall.
    for sx in (-1,1):
        c.append(box(b,'FrameLandRelief'+str(sx),[sx*(FRAME-6.5)-6.7,-98,44],[sx*(FRAME-6.5)+6.7,98,DECK+.25],'cut'))
    # Four lateral cap screws remain reachable above the roll housings.
    for x in (-138,83):
        for sy in (-1,1):
            y0,y1=sorted((sy*112.5,sy*116.7))
            c.append(box(b,'SeamLug'+str(len(c)),[x-5,y0,55],[x+5,y1,65],'join'))
            c.append(cylinder(b,'SkinPass'+str(len(c)),[x,110 if sy>0 else -120,60],3.4,10,'Y'))
            c.append(cylinder(b,'HeadLand'+str(len(c)),[x,116.25 if sy>0 else -120,60],6.5,3.75,'Y'))
    # Flow leaves the open rear panel slots under the crown.
    for y in (-67,-48,-29,-10,9,28,47,66):
        c.append(box(b,'RearVent'+str(y),[A-2,y-6,73],[A+6,y+6,83],'cut'))
    # Retain the display, button and roof intake from the accepted H0 cover.
    # Its 2 mm outer wall leaves 1.4 mm beneath the flat display rim.
    c += rr(b,'DisplayRim',29,-15.5,75,15.5,112.4,4,6,'cut')
    c += rr(b,'DisplayWindow',32,-12.5,72,12.5,109.5,6,3,'cut')
    c += [cylinder(b,'ButtonRecess',[14,0,111.8],10,4),cylinder(b,'ButtonStem',[14,0,109],6,7)]
    c.append(sk('AirInlet','XY',105))
    for i in range(14):
        y=(i-6.5)*5
        c.append(C('sketch.rectangle.rounded',p0=[-118,y-1.1],p1=[-62,y+1.1],radius=1.05))
    c += [end(),ext('AirInletSlots',b,11,'cut')]
    c+= [cylinder('ControlCap','ButtonHead',[14,0,112],9.4,.85,op='new'),
         cylinder('ControlCap','ButtonStem',[14,0,110.4],5.4,1.7,op='join')]+color('ControlCap',False,'#c4622d')
    return c+color(b)
def nose():
    b='NoseCradle';c=clip(b,[SEAM+.35,-125,DECK],[TIP+1,125,118])
    # Central annulus transfers lidar load into the forward hood; front end
    # opens from below to connect its stock camera fascia.
    # Face the roof flat first; the annulus bears on a straight, open land.
    c.append(box(b,'SeatPlane',[SEAM-1,-60,108],[TIP+1,60,125],'cut'))
    c+=rr(b,'BearingDeck',SEAM+.35,-44,TIP-2,44,106,2,9,'join')
    c.append(cylinder(b,'SeatBlank',[CX,0,107.5],90,7.5,op='join'))
    c.append(cylinder(b,'CablePassage',[CX,0,99],52,20))
    for sx in (-1,1):
        for sy in (-1,1):
            j=41/math.sqrt(2);c.append(cylinder(b,'LidarMount'+str(len(c)),[CX+sx*j,sy*j,104],3.4,14))
    for x in (211,275):
        for s in (-1,1):
            c.append(box(b,'CarrierPad'+str(len(c)),[x-5,s*46-5.5,DECK],[x+5,s*46+5.5,DECK+7],'join'))
            c.append(cylinder(b,'RootInsert'+str(len(c)),[x,s*46,DECK-.3],4.,7))
    for z in (54,110):
        c.append(box(b,'FasciaLand'+str(z),[TIP-8,-6,z-3],[TIP,6,z+3],'join'))
        c.append(cylinder(b,'FasciaM4'+str(z),[TIP-9,0,z],4.5,11,'X'))
    return c+color(b)
def belt():
    # The raised curb belongs to the carrier, between gear bays and the
    # removable lid. Only its inside is milled away, from +Z.
    b='CarrierCurb';c=clip(b,[A-1,-130,DECK],[SEAM-.35,130,SPLIT-.35])
    return c+color(b,True)
def back():
    b='RearSkin';c=clip(b,[A-.1,-135,DECK],[A+4.5,135,SPLIT-.35])
    return c+color(b,True)
def door():
    b='PackDoor';c=clip(b,[-M+.8,88,-68],[M-.8,125,46.1])
    for x in (-113,113):
        # Broad internal pads are faced square to the pull. Their rearward
        # ends bear against the integrated metal tabs; inserts stay in metal.
        # Face the pad and shell together after the boss meets the full skin.
        # The land lies inside the flank over the complete head diameter.
        for z,face,inner in [(41,113 if x<0 else 111,107),(-57,101 if x<0 else 100,97)]:
            c.append(cylinder(b,'DoorPad'+str(len(c)),[x,inner,z],18,125-inner,'Y','join'))
            c.append(cylinder(b,'HeadLand'+str(len(c)),[x,face,z],12,26,'Y'))
            c.append(cylinder(b,'DoorClear'+str(len(c)),[x,inner-.5,z],3.4,32,'Y'))
    c += [insert(D/'Exterior.sc','OuterLimit'), C('solid.combine',target=b,tools=['Exterior'],operation='intersect',name='TrimToMaster'),
          box(b,'TopClear',[-130,85,46.1],[130,130,60],'cut')]
    return c+color(b)
def spar():
    b='ServiceRail';c=clip(b,[-FRAME+13+.8,-123,-67],[M-.8,-83,46.1])
    # Continuous top return and two backing lands. The inside faces are
    # accessible to a straight tool from +Y. Short spans outside the web
    # end leave the fixed motors open.
    c+=[box(b,'UpperReturn',[-98,-116.6,44.15],[98,-81,46.1],'join'),
        box(b,'UpperScrewLand',[-98,-89,39.1],[98,-81,46.1],'join')]
    # Lower tangent of the profile, exactly evaluated at the beam chord.
    normal=nt((-68,0,49.25),(-48.92,-61,4.5))
    def level(y):return (49.25-normal[0]*(y+68))/normal[1]
    lo,hi=-90,-81
    c += [sk('LowerLand','YZ',-98),C('sketch.line',points=[[lo,level(lo)+.8],[hi,level(hi)+.8],[hi,level(lo)+11.0],[lo,level(lo)+11.0]],closed=True),end(),ext('LowerScrewLand',b,196,'join')]
    return c+seam_holes(b,False)+color(b,True,'#e9e2d0')
def seam_holes(b,clear):
    c=[]
    for x in (-80,-40,0,40,80):
        for z in (-47,42.45):
            c.append(cylinder(b,'WebScrew'+str(len(c)),[x,-89,z],3.4 if clear else 2.5,12,'Y'))
    return c
def web():
    b='Web';c=[box(b,'Sheet',[-98,-81,-54],[98,-79.4,49.25])]+seam_holes(b,True)
    # The mounting pads are milled integral from one blank; the web field
    # pockets from the pack side to its 1.6 mm finish thickness.
    for x in (-75,75):
        c.append(box(b,'LowerLoadPad'+str(x),[x-5.5,-80.4,FLOOR],[x+5.5,-69.6,-51.5],'join'))
        c.append(box(b,'UpperLoadPad'+str(x),[x-5.5,-80.4,38],[x+5.5,-69.6,49.25],'join'))
        for z in (FLOOR-1,40):
            c.append(cylinder(b,'M4Tap'+str(len(c)),[x,-75,z],3.3,11))
    return c+color(b,True)
def rounded_plan(b,n,z,h,op='new'):
    # Tangent plan surface derived from the same S curve as the outer skin.
    # The frame screw row at |Y|88 retains a 9 mm land in the tapered zone
    # by separate integral local tabs.
    y0=W-2.2;y1=NW-2.2;r=((NECK-BEND)**2+(y0-y1)**2)/(4*(y0-y1))
    mid=[(NECK+BEND)/2,(y0+y1)/2]
    c=[sk(n+'Plan','XY',z),C('sketch.line',points=[[A+2,-y0],[A+2,y0],[BEND,y0]]),
       C('sketch.arc.center_point',center=[BEND,y0-r],start=[BEND,y0],end=mid,clockwise=True),
       C('sketch.arc.center_point',center=[NECK,y1+r],start=mid,end=[NECK,y1],clockwise=False),
       C('sketch.line',points=[[NECK,y1],[TIP-2,y1],[TIP-2,-y1],[NECK,-y1]]),
       C('sketch.arc.center_point',center=[NECK,-y1-r],start=[NECK,-y1],end=[mid[0],-mid[1]],clockwise=False),
       C('sketch.arc.center_point',center=[BEND,-y0+r],start=[mid[0],-mid[1]],end=[BEND,-y0],clockwise=True),
       C('sketch.line',points=[[BEND,-y0],[A+2,-y0]]),end(),ext(n,b,h,op)];return c
# All board frames referenced to local published PCB corners.
LAY={'Logic':(-149.45,-95,0),'Core':(-30.95,19,-90),'RearBreakout':(-128.95,111,-90),'FrontBreakout':(-.45,113,-90),'Power':(103.05,-38,90)}
def holes():
    out=[]
    for n,(x,y,a) in LAY.items():
        if n=='Logic':pts=[(4.2,4.2),(105.8,4.2),(27.5,68),(69,36),(102,104.5),(21,107.5),(19.5,50.5)]
        elif n=='Core':pts=[(u,v) for v in (10,126) for u in (4,58,112)]+[(4,65),(112,65)]
        elif n=='Power':pts=[(4,4),(72,4),(3.5,80),(72.5,115),(4,110),(46.8,138)]
        else:pts=[(3.7,18),(3.7,51),(87.3,18),(87.3,51),(47.38,18),(43.62,51)]
        for u,v in pts:
            if n=='Power':out.append((n,x+v,y+u))
            else:
                m=mtx(x,y,0,a);out.append((n,x+m[0]*u+m[1]*v,y+m[4]*u+m[5]*v))
    return out
def carrier():
    b='Carrier';c=rounded_plan(b,'TopCarrier',49.25,3.175)
    # Open CNC pockets under boards reduce nonworking plate mass. The edge
    # rails, end crossmembers, heat path and board screw pads remain full gauge.
    # End crossmembers, a central longitudinal rail and 13 mm outer rails
    # carry shear. Local integral strips connect the standoff pads to them.
    for x0,x1 in [(-150,-8),(8,115)]:
        for y0,y1 in [(-103,-7),(7,103)]:
            c+=rr(b,'BayWindow'+str(len(c)),x0,y0,x1,y1,48,6,9,'cut')
    # Leave uncut bearing strips only beneath actual attachments. They can
    # be machined with a straight tool while facing the open windows.
    support=[(x,y,4) for _,x,y in holes() if x<115]
    support += [(x,y,5) for x,y in [(-75,-75),(75,-75),(-80,-43.92),(80,-43.92),(0,-43.92),(-57,24.08),(57,24.08)]]
    for x,y,r in support:
        if abs(y)<7 or abs(y)>103:continue
        lo,hi=(min(y-4,-5),max(y+4,5)) if abs(y)<57 else ((min(y-4,104),max(y+4,104)) if y>0 else (min(y-4,-104),max(y+4,-104)))
        c.append(box(b,'MountRib'+str(len(c)),[x-r,lo,50.425],[x+r,hi,DECK],'join'))
    for sx in (-1,1):
        for sy in (-1,1):
            x=sx*(FRAME-6.5)
            if sx==1:c.append(box(b,'EndLand'+str(sy),[x-6.5,sy*83-14,49.25],[x+6.5,sy*83+14,DECK],'join'))
            for y in (56,72,88):c.append(cylinder(b,'FrameM4'+str(len(c)),[x,sy*y,48],4.5,7))
    for x in (-75,75):c.append(cylinder(b,'SparM4'+str(x),[x,-75,48],4.5,7))
    for x,y in ((-80,-43.92),(80,-43.92),(0,-43.92),(-57,24.08),(57,24.08)):
        c.append(cylinder(b,'ReceiverM4'+str(len(c)),[x,y,48],4.5,7))
    for x in (211,275):
        for s in (-1,1):c.append(cylinder(b,'NoseM3'+str(len(c)),[x,s*46,48],3.4,7))
    for n,x,y in holes():c.append(cylinder(b,'BoardPilot'+str(len(c)),[x,y,48],2.5,7))
    # Inverted supply, down-facing brick lid 65.925, pad 0.5. The
    # pad lies only on the metal supply face, inside its footprint.
    c+=rr(b,'ThermalLand',131.5,-.75,189.9,36.05,DECK,65.425-DECK,3,'join')
    for k in range(24):
        yy=-37+k*3.15
        c.append(box(b,'AirFin'+str(k),[118,yy,43.45],[243,yy+1.05,49.3],'join'))
    for x in (-113,113):
        c += [box(b,'UpperDoorTab'+str(x),[x-5,97,36.5],[x+5,107,50],'join'),
              cylinder(b,'DoorThread'+str(x),[x,97,41],2.5,11,'Y')]
    # Inside the lift-off skirt. All four screws enter from outside, ±Y,
    # above the motor OD. Pillar faces register the four inner cover lands.
    for x in (-138,83):
        for sy in (-1,1):
            y0,y1=sorted((sy*102.5,sy*112.5))
            c.append(box(b,'CoverPillar'+str(len(c)),[x-5,y0,DECK-.1],[x+5,y1,65.5],'join'))
            c.append(cylinder(b,'CoverM3'+str(len(c)),[x,y0-.5,60],2.5,11,'Y'))
    return c+color(b,True)
def common():
    return [('pack12',pack12(),None),('receiver',receiver(),None),('keeper',params(par_source('block_keeper'),{'kp_c':'57 mm','kp_hx':'86 mm','kp_sx':'80 mm'}),None),('frame',end_frame(),None),('floor',floor(),None),('carrier',carrier(),None),('web',web(),None)]
def skins():return [(n,f(),D/'shell.sc') for n,f in [('cover',lid),('neck',nose),('curb',belt),('door',door),('spar',spar)]]
def jobs(items):
    def go(q):
        try:build(*q);print(q[0],flush=True)
        except Exception as e:print(str(e),flush=True)
    with ThreadPoolExecutor(3) as ex:list(ex.map(go,items))
if __name__=='__main__':jobs(common()+skins())
