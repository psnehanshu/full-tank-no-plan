"""Pads a seamless one-second loop with a quarter second of itself on both sides: python tools/sounds.py loop <in> <out>
or the slow beat of a big single cylinder as such a loop: python tools/sounds.py thump game/assets/thump.wav
or the quick purr of a scooter: python tools/sounds.py purr game/assets/more/purr.wav
or the whirr of an electric motor with its gears: python tools/sounds.py whine game/assets/more/whine.wav"""
import sys,wave,numpy as np
if sys.argv[1]=='loop':
    w=wave.open(sys.argv[2]);q=w.getparams();x=np.frombuffer(w.readframes(q.nframes),'<i2');n=q.framerate//4;assert len(x)==q.framerate
    w=wave.open(sys.argv[3],'wb');w.setparams(q);w.writeframes(np.concatenate([x[-n:],x,x[:n]]).tobytes());w.close();sys.exit()
if sys.argv[1]=='whine':
    SR=22050;t=np.arange(SR)/SR;g=np.random.default_rng(5);w=2*np.pi
    def soft(lo,hi):
        F=np.fft.rfft(g.standard_normal(SR));f=np.fft.rfftfreq(SR,1/SR);F*=1/(1+(lo/np.maximum(f,1))**4)/(1+(f/hi)**4);y=np.fft.irfft(F,SR);return y/y.std()
    wob=.35*np.sin(w*3*t)+.2*np.sin(w*7*t+1);x=sum(a*np.sin(w*f*t+p+wob*f/240)*(1+.18*np.sin(w*b*t+p)) for f,a,p,b in((60,.30,0,2),(120,.34,1,3),(240,.55,2,5),(241,.22,.4,4),(480,.34,.7,3),(486,.16,2.2,6),(720,.13,1.4,5),(1080,.10,.2,8),(1092,.07,1.1,4),(2160,.018,2.,7)))
    x+=.20*soft(90,420)+.05*soft(700,2400);x-=x.mean();x*=.22/x.std();x=np.tanh(x*1.1)/1.1;n=SR//4;x=np.concatenate([x[-n:],x,x[:n]])
    f=wave.open(sys.argv[2],'wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes((x*32767).astype('<i2').tobytes());f.close();print('loudness %.3f peak %.2f'%(x.std(),np.abs(x).max()));sys.exit()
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
