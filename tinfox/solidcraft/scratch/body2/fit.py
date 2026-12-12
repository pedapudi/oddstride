from scenes import *
def run():
    q=json.loads((D/'proposal_placements.json').read_text());names={k['name']:k['bodies'] for k in q}
    parts=['Logic','Core','RearBreakout','FrontBreakout','Power']
    roof=[n for k in ('Cover','Neck','Scanner','CameraHead') for n in names[k]]
    c=[C('inspect.clearance',bodies=names[k],against=roof,clearance=1,nearest=1) for k in parts]
    # The inverted capacitor hangs toward the metal carrier. Brick-to-pad
    # contact is intentionally on the registered thermal face.
    c.append(C('inspect.clearance',bodies=names['Power'],against=names['Carrier'],clearance=1,nearest=1))
    cli('fit',['run',save('fit',c),'--in',D/'proposal.sc','--results','--quiet','--json-out',D/'fit_out.json'],105)
    for s,j in zip(parts+['Power to carrier'],json.loads((D/'fit_out.json').read_text())):
        print(s,len(j['overlaps']),len(j['unchecked']),len(j['near']),str(j['nearest'])[:500])
if __name__=='__main__':run()
