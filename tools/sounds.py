"""Synthesises the collision sound: python tools/sounds.py game/assets/crash.wav
or pads a seamless one-second loop with a quarter second of itself on both sides: python tools/sounds.py loop <in> <out>
or the slow beat of a big single cylinder as such a loop: python tools/sounds.py thump game/assets/thump.wav
or the quick purr of a scooter: python tools/sounds.py purr game/assets/more/purr.wav"""
import sys,wave,numpy as np
if sys.argv[1]=='loop':
    w=wave.open(sys.argv[2]);q=w.getparams();x=np.frombuffer(w.readframes(q.nframes),'<i2');n=q.framerate//4;assert len(x)==q.framerate
    w=wave.open(sys.argv[3],'wb');w.setparams(q);w.writeframes(np.concatenate([x[-n:],x,x[:n]]).tobytes());w.close();sys.exit()
if sys.argv[1] in('thump','purr'):   # 24 firings in the second, 46 for the small engine; long, soft and overlapping, so that it rumbles and never ticks
    SR=22050;t=np.arange(SR)/SR;g=np.random.default_rng(3);small=sys.argv[1]=='purr';N=46 if small else 24;K=1.75 if small else 1;x=np.zeros(SR)
    def soft(lo,hi):
        F=np.fft.rfft(g.standard_normal(SR));f=np.fft.rfftfreq(SR,1/SR);F*=1/(1+(lo/np.maximum(f,1))**4)/(1+(f/hi)**4);y=np.fft.irfft(F,SR);return y/y.std()
    air,metal=soft(160,700),soft(300,1500)
    for k in range(N):
        u=(t-(k+.06*g.uniform(-1,1))/N)%1;a=1+.10*g.uniform(-1,1);w=2*np.pi;e=1-np.exp(-u*420)
        x+=a*e*(np.exp(-u*30*K)*np.sin(w*58*K*u)+.75*np.exp(-u*38*K)*np.sin(w*116*K*u+.5)+.50*np.exp(-u*46*K)*np.sin(w*205*K*u+1.1)+.26*np.exp(-u*55*K)*np.sin(w*330*K*u+.3)+.16*np.exp(-u*42*K)*air)
    x+=(.13*metal+.09*air) if small else (.05*metal+.05*air);x=np.tanh(1.1*x/np.abs(x).max()*1.6);x-=x.mean();x*=.30/x.std();x=np.clip(x,-.98,.98);n=SR//4;x=np.concatenate([x[-n:],x,x[:n]])
    w=wave.open(sys.argv[2],'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close();print('loudness %.3f peak %.2f'%(x.std(),np.abs(x).max()));sys.exit()
SR=22050;t=np.arange(int(SR*.95))/SR;g=np.random.default_rng(7);n=g.standard_normal(t.size)
def band(x,lo,hi):
    F=np.fft.rfft(x);f=np.fft.rfftfreq(x.size,1/SR);F*=1/(1+(lo/np.maximum(f,1))**6)/(1+(f/hi)**6);y=np.fft.irfft(F,x.size);return y/np.abs(y).max()
thud=np.sin(2*np.pi*(48*t+3.2*(1-np.exp(-t*22))))*np.exp(-t*11)                              # body
crunch=band(n,250,2600)*(np.exp(-t*17)+.35*np.exp(-((t-.085)/.03)**2)+.22*np.exp(-((t-.19)/.045)**2))   # sheet metal folding, with two after-crumples
ring=sum(a*np.sin(2*np.pi*f*t+p)*np.exp(-t*d) for f,a,p,d in((317,.5,0,9),(523,.4,1,11),(811,.35,2,14),(1370,.22,.5,18),(2140,.12,1.5,24)))
bits=np.zeros_like(t)
for k in range(16):                                                                          # loose bits landing
    s=.10+.55*g.random()**1.4;u=np.clip(t-s,0,None);bits+=(t>s)*np.sin(2*np.pi*g.uniform(2300,5600)*u)*np.exp(-u*g.uniform(55,120))*g.uniform(.2,1)*(1-s)
x=np.tanh(1.5*(1.0*thud+.95*crunch+.30*ring+.13*bits));x*=np.minimum(1,t/.0015)*np.minimum(1,(t[-1]-t)/.08);x*=.9/np.abs(x).max()
w=wave.open(sys.argv[1],'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
print('peak %.2f, loudness by tenth of a second'%np.abs(x).max(),[round(float(x[i:i+2205].std()),2) for i in range(0,x.size-2204,2205)])
