"""Nominal-width sensitivity, load-path hand estimates and pose clearance."""
import math
from concurrent.futures import ThreadPoolExecutor
from study import *
from model import build
def pull_both(v):
    pack(v)
    pack(v,nominal=True)
def run_pulls():
    j=read(ROOT/'parts/m18_pack.json')
    for step in j:
        p=step['params']
        if p.get('length')==86.4:p['length']=94
    build('pack94',j)
    with ThreadPoolExecutor(2) as ex:list(ex.map(pull_both,[1,2]))
def hand():
    from model import KEEL,SHEET,DECK
    # V1: ideal closed rectangular cell, mid-surfaces. Lid and the channel
    # use 1/8-inch 6061. Small corner rounds and end access ports are omitted.
    b,h,t=48-SHEET,(-46-KEEL)-SHEET,SHEET
    A=b*h; P=2*(b+h); torque=33800; G=26000
    theta=lambda L,A,P,t:math.degrees(torque*L*P/(4*A*A*G*t))
    # V2: circular segment, medial arc and a chord, bonded along both seams.
    r=DECK-1.5; d=81.5-68; alpha=math.acos(d/r)
    A2=r*r*alpha-d*math.sqrt(r*r-d*d)
    P2=2*r*alpha+2*math.sqrt(r*r-d*d)
    for v,span,a,per,wall in [(1,277.9,A,P,t),(2,138,A2,P2,3)]:
        print(f'V{v}: L={span:g}, Am={a:.2f}, perimeter={per:.2f}, t={wall}, ideal theta={theta(span,a,per,wall):.4f} deg at 33.8 Nm')
    # Compute orientation of the ground plane in the body frame by putting
    # both fore and aft spherical toes on it. Side-to-side poses are symmetric.
    poses=json.loads((ROOT/'checks/pose_sweep-B-results.json').read_text())['rows']
    sit=next(p['joints_deg'] for p in poses if p['motion']=='sit')
    def foot(hipx,q):
        roll,hip,knee=map(math.radians,q)
        x=hipx-170*math.sin(hip)-148*math.sin(hip+knee)
        z=-170*math.cos(hip)-148*math.cos(hip+knee)
        return x,71*math.sin(roll)+z*math.cos(roll)
    for pose,f,rq in [('Tucked',(0,80,-150),(0,80,-150)),('Sit 1.3',sit['FL'],sit['RL'])]:
        front,rear=foot(221.9,f),foot(-221.9,rq)
        dx,dz=front[0]-rear[0],front[1]-rear[1]
        nx,nz=-dz/math.hypot(dx,dz),dx/math.hypot(dx,dz)
        plane=nx*front[0]+nz*front[1]-22
        # Existing Ø7 ISO 4762 M4 screw-head perimeters at X=+-139 are
        # lower than door hooks, and farther outboard at the pitched pose.
        # The keel reaches its full depth all the way to its end face.
        before=-abs(nx)*(139+3.5)+nz*(-49.175-4)-plane
        keel=-abs(nx)*145.45+nz*KEEL-plane
        print(f'{pose}: body pitch={math.degrees(math.atan2(nx,nz)):.3f} deg; baseline={before:.2f}, V1={keel:.2f} (delta {keel-before:.2f}), V2={before:.2f} (delta 0) mm')
if __name__=='__main__':
    if sys.argv[-1]=='pull':run_pulls()
    else:hand()
