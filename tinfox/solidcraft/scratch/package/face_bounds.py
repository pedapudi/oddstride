"""Feasible camera-lens positions at the front of Tinfox (from body_form/derive_cam.json).
For each lens height Z, the lens must sit at or ahead of the largest lower bound in X:
folded front legs over roll -45..+60, the R70 harness fold lane, the view cone, and the static poses."""
import json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=json.load(open('body_form/derive_cam.json'))
z=[r['zL'] for r in d]; lx=[r['lens_x'] for r in d]; legs=[r['legs'] for r in d]; view=[r['view'] for r in d]
fig,ax=plt.subplots(figsize=(9,5.2),dpi=150)
ax.fill_betweenx(z,lx,340,color='#e8f1ea',step=None,label='feasible lens positions')
ax.plot(lx[:-1],z[:-1],'-o',color='#1f7a4d',lw=2,ms=4,label='lens X lower bound (all checks)')
ax.plot(lx[-2:],z[-2:],'--o',color='#1f7a4d',lw=1.5,ms=4,label='Z 80–94 not sampled (straight join)')
ax.plot(legs,z,'--',color='#999',lw=1,label='folded front legs only')
ax.plot(view,z,':',color='#999',lw=1,label='view cone only')
for x,lab,c in [(221.9,'front hip-pitch axis',"#2b5fd9"),(265,'front of thigh disc ≈',"#2b5fd9")]:
    ax.axvline(x,color=c,lw=1,alpha=.6); ax.text(x+1.5,4,lab,color=c,fontsize=8,rotation=90,va='bottom')
for (x,zz,lab) in [(233.1,93.9,'v2 lens'),(289.7,66,'v3 lens'),(198.5,94,'on-crown limit')]:
    ax.plot(x,zz,'s',color='#ec6a1c',ms=7); ax.annotate(lab,(x,zz),(6,6),textcoords='offset points',fontsize=9,color='#ec6a1c')
ax.axhline(112,color='#444',lw=1); ax.text(152,113.5,'crown Z 112',fontsize=8,color='#444')
ax.axhline(47.2,color='#444',lw=1,ls='--'); ax.text(152,48.5,'band top Z 47',fontsize=8,color='#444')
ax.set_xlim(145,330); ax.set_ylim(-2,120); ax.set_xlabel('lens X, mm forward of body centre'); ax.set_ylabel('lens Z, mm above roll axes')
ax.set_title('Where the camera can go: a low face must sit ~70 mm ahead of the hips; at lens Z 94 it can sit over the legs',fontsize=10,loc='left')
ax.legend(loc='upper right',fontsize=8,frameon=False); ax.grid(alpha=.25)
plt.tight_layout(); plt.savefig('../renders/package_face_bounds.png'); print('ok')
