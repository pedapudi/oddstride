import subprocess, time, json, sys, pathlib
SC="../../bin/sc"
src=sys.argv[1]; edits=sys.argv[2:]
for e in edits:
    out=f"pe_{e.replace('=','_').replace(' ','')}.sc"
    t=time.time()
    r=subprocess.run([SC,"run","--in",src,"--param",e,"--save",out,"--quiet"],capture_output=True,text=True)
    dt=time.time()-t
    msg=r.stderr.strip().splitlines()[-1][:300] if r.returncode else ""
    vol=""
    if r.returncode==0:
        m=json.loads(subprocess.run([SC,"eval",out,"--quiet","--json-out","/dev/stdout"],capture_output=True,text=True).stdout)
        vol="; ".join(f"{b['name']} {b['volume_mm3']:.0f} faces {b['faces']} closed {b['closed']} bbox {[round(v,2) for v in b['bbox']['min']]}..{[round(v,2) for v in b['bbox']['max']]}" for b in m['bodies'])
    print(f"{e}: {'ok' if r.returncode==0 else 'FAIL'} {dt:.1f}s {vol} {msg}")
