import json, subprocess, time, sys, os
SC='../../bin/sc'; B='../../build/'
CASES=[('carrier','hip_px','221.9 mm','224.9 mm'),('end_frame','hip_px','221.9 mm','224.9 mm'),
       ('thigh_inner','thigh_len','170 mm','175 mm'),('pushrod','thigh_len','170 mm','175 mm'),
       ('roll_housing','brg_gap','7 mm','8 mm'),('enclosure','deck_z','49.25 mm','50.25 mm'),
       ('shin_inner','shin_len','148 mm','152 mm')]
def run(args,timeout=900):
    t=time.time(); p=subprocess.run(['taskset','-c','8-10',SC]+args,capture_output=True,text=True,timeout=timeout); return time.time()-t,p
def vol(path):
    t,p=run(['eval',path,'--json-out','pe/_v.json','--quiet'])
    if p.returncode!=0: return t,None,p.stderr[-300:]
    d=json.load(open('pe/_v.json')); return t,d['total']['volume_mm3'],d['body_count']
def params(path):
    pass
res=[]
for part,name,orig,new in (CASES if len(sys.argv)<2 else [c for c in CASES if c[0] in sys.argv[1:]]):
    r=dict(part=part,param=name,orig=orig,new=new)
    src=B+part+'.sc'
    t,v0,info=vol(src); r['t_eval_orig']=round(t,1); r['vol_orig']=v0; r['info']=info
    t,p=run(['run','--in',src,'--param',f'{name}={new}','--save',f'pe/{part}_edit.sc','--quiet']); r['t_edit_s']=round(t,1); r['edit_rc']=p.returncode; r['edit_err']=p.stderr[-300:] if p.returncode else ''
    if p.returncode==0:
        t,v1,_=vol(f'pe/{part}_edit.sc'); r['vol_edited']=v1
        t,p=run(['run','--in',f'pe/{part}_edit.sc','--param',f'{name}={orig}','--save',f'pe/{part}_back.sc','--quiet']); r['t_restore_s']=round(t,1); r['restore_rc']=p.returncode; r['restore_err']=p.stderr[-300:] if p.returncode else ''
        if p.returncode==0:
            t,v2,_=vol(f'pe/{part}_back.sc'); r['vol_restored']=v2
            if v0 and v2: r['rel_diff']=abs(v2-v0)/v0
    print(json.dumps(r),flush=True); res.append(r)
    json.dump(res,open('param_edit_%s.json'%('_'.join(sys.argv[1:]) or 'all'),'w'),indent=1)
