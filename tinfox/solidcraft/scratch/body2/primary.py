from cad import *
def shell():
    # The cut body and cavity use the same guide geometry offset by the wall.
    # End meridians round the axial caps. The reduced cavity round preserves the wall.
    c=[]
    for n,t in [('Exterior',0),('Interior',WALL)]:
        c+=hull(n,t)
        c.append(C('solid.fillet',body=n,faces=[[A+t,0,75],[TIP-t,0,75]],radius=4.49-t,name=n+'Rim'))
    c.append(C('solid.combine',target='Exterior',tools=['Interior'],operation='cut',name='ContinuousSkin'))
    return c
if __name__=='__main__':build('shell',shell())
