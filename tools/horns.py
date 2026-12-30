"""Synthesises the horns of the traffic and the spit: python tools/horns.py game/assets   -> h_*.wav, spit.wav"""
import sys,wave,numpy as np
SR=22050;OUT=sys.argv[1];rng=np.random.default_rng(11)
def tone(f,n,rich,bend=0.,rough=0.):   # a buzzing diaphragm: many harmonics with a hump at `rich` hertz
    t=np.arange(n)/SR;ph=2*np.pi*np.cumsum(f*(1+bend*np.exp(-t*30)))/SR;x=np.zeros(n);k=1
    while k*f<8500:x+=np.sin(k*ph+.7*k)*(1/k**.6)*np.exp(-((np.log(k*f/rich))/.85)**2);k+=1
    x*=1+rough*np.sin(2*np.pi*31*t);return x/np.abs(x).max()
def env(n,a=.008,r=.035):t=np.arange(n)/SR;return np.minimum(1,t/a)*np.minimum(1,(n/SR-t)/r)
def save(k,x,peak=.8):
    x=np.r_[np.zeros(64),x,np.zeros(300)];x=np.tanh(1.3*x/np.abs(x).max());x*=peak/np.abs(x).max();w=wave.open(f'{OUT}/{k}.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close();print(k,'%.2f s, loudness %.2f'%(len(x)/SR,x.std()))
def horn(k,fs,sec,rich,**q):n=int(sec*SR);save(k,sum(tone(f,n,rich*(1+.1*i),**q) for i,f in enumerate(fs))*env(n))
horn('h_car',(415,522),.30,1500)                    # everyday car, two notes
horn('h_long',(398,500),.95,1400)                   # the same in a hurry
horn('h_bike',(690,),.20,2600,bend=-.08,rough=.2)   # thin and nasal
horn('h_auto',(355,),.27,1150,bend=-.12,rough=.35)  # hoarse
horn('h_truck',(233,294,349),.85,900,rough=.08)     # air horn
n=int(.11*SR);b=np.concatenate([tone(1050,n,1700)*env(n),np.zeros(int(.06*SR))]);save('h_erick',np.r_[b,b],.6)   # electronic double beep
N=[466,587,698,587,698,880,698];d=int(.125*SR);save('h_bus',np.concatenate([(tone(f,d if i<6 else d*3,1300,rough=.05)+.6*tone(f*1.26,d if i<6 else d*3,1500))*env(d if i<6 else d*3,.006,.02) for i,f in enumerate(N)]))   # the little tune of a private bus
n=int(.20*SR);t=np.arange(n)/SR;F=np.fft.rfft(rng.standard_normal(n));f=np.fft.rfftfreq(n,1/SR);F*=np.exp(-((np.log(np.maximum(f,1)/2300))/.55)**2);x=np.fft.irfft(F,n);x/=np.abs(x).max();save('spit',x*np.exp(-((t-.035)/.03)**2)+.9*np.sin(2*np.pi*150*t)*np.exp(-t*70),.5)

n=3*SR;t=np.arange(n)/SR;f=640+760*(.5-.5*np.cos(2*np.pi*np.minimum(t/1.15,1)/2))**.8*np.where(t<1.15,1,(.5+.5*np.cos(np.pi*(t-1.15)/1.85)));c=np.cumsum(f)/SR;c*=round(c[-1])/c[-1];x=np.tanh(1.8*np.sin(2*np.pi*c))+.35*np.sin(4*np.pi*c)+.25*np.sin(6*np.pi*c)   # the wail of an ambulance, three seconds that join without a click
w=wave.open(f'{OUT}/siren.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x/np.abs(x).max()*.6*32767).astype('<i2').tobytes());w.close();print('siren',n/SR)
