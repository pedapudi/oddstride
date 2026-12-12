"""Plug access classes for the opus2 route: the shared service_check with the occupied knee port set to the stock
lower port (depth 13.7) and outputs redirected here. The knee elastic-draw model (old upper-port service tail)
is replaced by the cable-reach row, since the lower-port transition is a fixed thigh-frame run."""
import sys, pathlib; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
sys.path.insert(0,'build/chassis_d_upper_release')
import service_check as sc, grip
OUT=pathlib.Path('scratch/delegate/harness-opus2/work/access'); OUT.mkdir(exist_ok=True)
sc.here=OUT; grip.here=OUT
acc=sc.access
old_prepare=grip.prepare
def prepare(k,raw):
    acc.configure_upper(); acc.static_segments=route.static; acc.flex_segments=route.flex
    acc.frontrear=route.motion_check.frontrear; acc.plug_depth=knee_depth
    w=route.world(k,raw); p=acc.plug_list(k,w); return w,p
sc.prepare=prepare
sc.knee_draw=lambda p,k,q,D,others,runs,opts: dict(model='fixed thigh-frame transition; see terminal-reach')
sc.main()
