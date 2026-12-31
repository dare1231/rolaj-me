"""Sopstvena muzika (sintetizovana ovdje, bez tuđih uzoraka => nema autorskih prava trećih lica)."""
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
SR=44100; BPM=120; B=60/BPM
def lp(x,f,o=2): return sosfilt(butter(o,f,'lp',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'hp',fs=SR,output='sos'),x)
f=lambda m:440*2**((m-69)/12)
def saw(fr,n,det=(0,)):
    t=np.arange(n)/SR; y=np.zeros(n)
    for d in det:
        fd=fr*(1+d); 
        for k in range(1,int(min(24,9000/fd))+1): y+=np.sin(2*np.pi*fd*k*t+k*d*900)/k
    return y/len(det)
PROG=[[57,53,60,55],[52,48,55,50],[50,46,53,48],[55,51,58,53]]   # i-VI-III-VII u četiri tonaliteta
def napravi(trajanje,rezovi,seme=0):
    """rezovi: sekunde na kojima počinje nova scena (udar)."""
    rng=np.random.default_rng(seme); N=int((trajanje+1)*SR); pr=PROG[seme%4]
    mix=np.zeros((2,N)); suv=np.zeros(N); pad=np.zeros((2,N))
    def dodaj(buf,t,x,g=1.):
        i=int(t*SR)
        if 0<=i<N: x=x[...,:N-i]; buf[...,i:i+x.shape[-1]]+=g*x
    n=int(.32*SR); t=np.arange(n)/SR
    kick=np.sin(2*np.pi*(46*t+(120/28)*(1-np.exp(-28*t))))*np.exp(-9*t); kick[:60]*=np.linspace(0,1,60)
    n=int(.22*SR); t=np.arange(n)/SR
    clap=hp(lp(rng.standard_normal(n),7000),900)*(np.exp(-22*t)+.6*(t<.012)+.5*((t>.014)&(t<.026)))
    hat=lambda d:hp(rng.standard_normal(int(d*SR)),7500)*np.exp(-np.arange(int(d*SR))/SR*(5/d))
    n=int(1.6*SR); t=np.arange(n)/SR
    udar=np.sin(2*np.pi*(34*t+6*(1-np.exp(-9*t))))*np.exp(-3*t)+.25*lp(rng.standard_normal(n),1600)*np.exp(-5*t)
    n=int(B*2*SR); t=np.arange(n)/SR
    whoosh=hp(lp(rng.standard_normal(n),6000),700)*(t/t[-1])**3
    prvi=rezovi[1] if len(rezovi)>1 else 0; zadnji=rezovi[-1]
    nb=int(trajanje/B)+1
    for b in range(nb):
        tb=b*B; m=pr[(b//4)%4]; mol=(b//4)%4==0
        if b%4==0:
            L=int(4*B*SR); env=np.minimum(1,np.arange(L)/SR/.08)*np.minimum(1,(L-np.arange(L))/SR/.08)
            for k,iv in enumerate((0,3 if mol else 4,7,12)):
                l=lp(saw(f(m+iv),L,(-.004,.001)),1500)*env; r=lp(saw(f(m+iv),L,(.004,-.001)),1500)*env
                dodaj(pad,tb,np.stack([l,r]),.05)
        puno=tb>=prvi-1e-6 and tb<zadnji-1e-6
        if puno or b%2==0: dodaj(suv,tb,kick,.85)
        if puno and b%2==1: dodaj(suv,tb,clap,.30)
        for h in range(4 if puno else 2):
            s=B/(4 if puno else 2); dodaj(suv,tb+h*s,hat(.11 if h==2 else .045),(.10 if h%2==0 else .055))
        uzorak=(0,.75,1.5) if b%2==0 else (.5,)
        for u in uzorak:
            L=int(B*.42*SR); e=np.exp(-np.arange(L)/SR*7); e[:80]*=np.linspace(0,1,80)
            if tb>=prvi-1e-6: dodaj(suv,tb+u*B,lp(saw(f(m-24),L,(0,)),420)*e,.42)
        if puno:                                                      # kratki motiv
            for h,iv in zip((0,.5,.75),((12,19,15),(19,24,22),(12,15,19),(24,19,15))[b%4]):
                L=int(.3*SR); e=np.exp(-np.arange(L)/SR*13); e[:60]*=np.linspace(0,1,60)
                x=lp(saw(f(m+iv),L,(-.002,.002)),2600)*e; g=.075
                dodaj(pad,tb+h*B,np.stack([x*(1.2 if b%2 else .7),x*(.7 if b%2 else 1.2)]),g)
    for i,r in enumerate(rezovi):
        dodaj(suv,r,udar,.75 if i else .95)
        if i: dodaj(suv,r-2*B,whoosh,.16)
    pump=np.ones(N); L=int(B*SR)                                       # pad diše sa bubnjem
    for b in range(nb): i=int(b*B*SR); e=pump[i:i+L]; e[:]=np.minimum(1,.35+np.arange(len(e))/L*1.3)
    pad*=pump
    n=int(1.1*SR); ir=rng.standard_normal((2,n))*np.exp(-np.arange(n)/SR*5); ir=np.stack([lp(c,5000) for c in ir]); ir/=np.sqrt((ir**2).sum(1,keepdims=True))
    rev=np.stack([fftconvolve(pad[c],ir[c])[:N] for c in (0,1)])
    mix=pad+.35*rev+suv
    mix=np.tanh(mix*1.25); L=int(1.0*SR); K=int(trajanje*SR); mix=mix[:,:K]; mix[:,-L:]*=np.linspace(1,0,L)
    return (mix/np.abs(mix).max()*.9).T
