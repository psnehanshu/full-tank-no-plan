"""The screams of people who get hit: short recordings, levelled, as game/assets/hit/man0.wav ... and woman0.wav ...
usage: screams.py <folder with sounds/chars/die of github.com/cxong/cdogs-sdl> game/assets/hit
From freesound.org, collected in C-Dogs SDL. Men: 0 "Helmut Scream" by creativeheroes (CC BY 4.0), 1-3 "human male scream multi" by JohnsonBrandEditing (CC0).
Women: 0 "women_scream_AAA" by thanvannispen (CC BY 4.0), 1 "Girl_Scream" by tcrocker68 (CC0), 2 "WomanScream" by Archeos (CC0)."""
import sys,numpy as np,soundfile as sf
from math import gcd
from scipy.signal import resample_poly
SRC,OUT=sys.argv[1:3];R=32000
for who,pick in(('man',(0,3,4,7)),('woman',(0,2,4))):
    for n,i in enumerate(pick):
        x,r=sf.read(f'{SRC}/{who}/{i}.ogg',always_2d=True);g=gcd(r,R);x=resample_poly(x.mean(1),R//g,r//g);e=np.abs(x);on=np.flatnonzero(e>.03*e.max());x=x[max(0,on[0]-60):on[-1]+200];x=x-x.mean()
        w=int(.02*R);en=np.sqrt(np.convolve(x*x,np.ones(w)/w,'same'));x=x*.24/np.sqrt(np.mean(x[en>.25*en.max()]**2));x=np.where(np.abs(x)>.7,np.sign(x)*(.7+.25*np.tanh((np.abs(x)-.7)/.25)),x)   # equally loud, without clipping
        a,z=int(.002*R),int(.09*R);x[:a]*=np.linspace(0,1,a);x[-z:]*=np.cos(np.linspace(0,np.pi/2,z))**2;sf.write(f'{OUT}/{who}{n}.wav',x,R,subtype='PCM_16');print(who,n,'%.2f s, peak %.2f'%(len(x)/R,np.abs(x).max()))
