"""Where the two roads of the map meet: every piece of ground, house and tree belongs to the nearer one.  AT Road begins at the east end
of the Jalukbari interchange (x = -4847 on the local map); everything west of that is the highway's, see jalukbari.py."""
import json,os,numpy as np
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__));_A=json.load(open(HERE+'/corridor_at.json'));O=np.array(_A['O']);AX=np.array(_A['mid'])-O;NX=np.array(json.load(open(HERE+'/corridor.json'))['mid'])-O
X0=-4847.;KA=cKDTree(AX);KN=cKDTree(NX)
def at(p):   # does AT Road own these places?
    p=np.atleast_2d(np.asarray(p,float));return (p[:,0]>X0)&(KA.query(p)[0]<KN.query(p)[0])
FIRST=59   # the sections of AT Road are numbered from here on
