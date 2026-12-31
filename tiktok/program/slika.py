"""Priprema slika: isječen igrač, boja kluba iz grba, zamagljene i obojene pozadine."""
import os,colorsys,urllib.request
import numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageChops
H=os.path.dirname(os.path.abspath(__file__))
MODEL='https://github.com/danielgatis/rembg/releases/download/v0.0.0/%s.onnx'
BOJE={'Mornar':(18,62,158)}   # ručno: grb na FSCG ima drugačiju nijansu od dresa
def _mreza(im,ime,vel,sred,dev):
    import onnxruntime as ort
    p=f'{H}/modeli/{ime}.onnx'
    if not os.path.exists(p): os.makedirs(H+'/modeli',exist_ok=True); urllib.request.urlretrieve(MODEL%{'isnet':'isnet-general-use','ljudi':'u2net_human_seg'}[ime],p+'.d'); os.rename(p+'.d',p)
    o=ort.SessionOptions(); o.intra_op_num_threads=2; s=ort.InferenceSession(p,o,providers=['CPUExecutionProvider'])
    a=(np.asarray(im.resize((vel,vel),Image.LANCZOS),np.float32)/255-np.float32(sred))/np.float32(dev)
    y=s.run(None,{s.get_inputs()[0].name:a.transpose(2,0,1)[None]})[0][0,0]; y=(y-y.min())/(y.max()-y.min()+1e-6)
    return np.asarray(Image.fromarray((y*255).astype('uint8')).resize(im.size,Image.BICUBIC),float)/255
def maska(im):
    """'ljudi' zna šta je čovjek, 'isnet' daje oštru ivicu."""
    l=_mreza(im,'ljudi',320,[.485,.456,.406],[.229,.224,.225]); i=_mreza(im,'isnet',1024,[.5]*3,[1]*3)
    m=np.where((i>.85)|(i<.15),i,l); m=np.where(l>.9,1,np.where(l<.08,0,m)); return Image.fromarray((m*255).astype('uint8'))
def isjeci(im):
    """Vraća (RGBA isječak, kutija) ili None ako izrez nije čist."""
    from scipy import ndimage as nd
    m=np.asarray(maska(im)).astype(float)/255; l,n=nd.label(m>.5)
    if not n: return None
    v=nd.sum(m>.5,l,range(1,n+1)); k=[i+1 for i in range(n) if v[i]>=.45*v.max()]
    z=nd.binary_dilation(np.isin(l,k),iterations=6); m=np.clip((m-.12)/.76,0,1)*z; u=(m>.5).mean()
    if not .05<u<.62 or len(k)>3: return None
    ys,xs=np.where(m>.3); b=(xs.min(),ys.min(),xs.max()+1,ys.max()+1)
    if (b[3]-b[1])<.45*im.height: return None
    al=Image.fromarray((m*255).astype('uint8')).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
    r=im.convert('RGBA'); r.putalpha(al); return r.crop(b),[int(x) for x in b]
def boja(grb):
    """Najjača boja grba, potamnjena toliko da bijeli tekst bude čitljiv."""
    if not grb: return (190,16,38)
    a=np.asarray(Image.open(grb).convert('RGBA').resize((90,90)),float).reshape(-1,4); a=a[a[:,3]>200][:,:3]/255
    h={}
    for r,g,b in a:
        x,s,v=colorsys.rgb_to_hsv(r,g,b)
        if s>.35 and v>.2: q=h.setdefault(int(x*18)%18,[0,0,0,0]); w=s*v; q[0]+=w;q[1]+=r*w;q[2]+=g*w;q[3]+=b*w
    if not h: return (34,40,56)
    q=max(h.values(),key=lambda q:q[0]); x,s,v=colorsys.rgb_to_hsv(*(c/q[0] for c in q[1:]))
    c=colorsys.hsv_to_rgb(x,min(1,max(.72,s)),.72); L=.2126*c[0]**2.2+.7152*c[1]**2.2+.0722*c[2]**2.2
    f=min(1,(.13/max(L,1e-3))**(1/2.2)); return tuple(int(k*f*255) for k in c)
def pokrij(im,W,Hh,fx=.5,fy=.4):
    z=max(W/im.width,Hh/im.height); im=im.resize((int(im.width*z+.99),int(im.height*z+.99)),Image.LANCZOS); x=int(np.clip(fx*im.width-W/2,0,im.width-W)); y=int(np.clip(fy*im.height-Hh/2,0,im.height-Hh)); return im.crop((x,y,x+W,y+Hh))
def zrno(im,j=7):
    a=np.asarray(im,float); g=np.random.default_rng(1).normal(0,j,a.shape[:2])[...,None]; return Image.fromarray(np.clip(a+g,0,255).astype('uint8'))
def podloge(im,c,d,fok):
    """bg0: jaka boja kluba sa zamagljenom fotkom; bg1: tamna verzija."""
    W,Hh=1188,2112; T=Image.new('RGB',(W,Hh),c)
    if im: g=pokrij(im,W//4,Hh//4,*fok).filter(ImageFilter.GaussianBlur(7)).resize((W,Hh)).convert('L')
    else: g=Image.new('L',(W,Hh),120)
    a=np.asarray(g,float)/255; a=(a-a.min())/(np.ptp(a)+1e-6); a=.42+.75*a if im else a*0+1
    yy,xx=np.mgrid[0:Hh,0:W]; sv=np.clip(1.25-np.hypot((xx-W/2)/W,(yy-Hh*.33)/Hh)*1.25,.3,1.3)
    C=np.array(c,float); b0=C*(a*sv)[...,None]+18*np.clip(sv-.8,0,1)[...,None]*4
    zrno(Image.fromarray(np.clip(b0,0,255).astype('uint8'))).save(d+'/bg0.jpg',quality=92)
    b1=np.array([14,15,19])+C*.42*(a*np.clip(sv-.25,0,1))[...,None]; zrno(Image.fromarray(np.clip(b1,0,255).astype('uint8')),5).save(d+'/bg1.jpg',quality=92)
