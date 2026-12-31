"""ROLaj ME -> TikTok klip 1080x1920.
python3 klip.py --broj 3            tri najnovije vijesti koje imaju dovoljno podataka, a nisu već urađene
python3 klip.py --id UUID           tačno ta vijest
Opcije: --izlaz folder  --glas NAZIV (bez toga nema glasa)  --slike (samo probne sličice)  --izvor api.json"""
import argparse,asyncio,json,os,re,subprocess,sys,tempfile,urllib.request,zlib,shutil
import numpy as np
from scipy.io import wavfile
from PIL import Image,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import tekst,muzika,slika
from brojevi import pretvori
FPS=30; B=muzika.B
def skini(u,p):
    if u.startswith('/'): u='https://rolaj-me.com'+u        # fotke iz panela idu preko sajta, umanjene (štedi Supabase)
    r=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}); open(p,'wb').write(urllib.request.urlopen(r,timeout=30).read()); return p
def ff(*a): subprocess.run(['ffmpeg','-y','-loglevel','error',*a],check=True)
def fokus(p):
    import cv2
    g=cv2.imread(p,0); h,w=g.shape; g=cv2.equalizeHist(g); m=[]
    for n in ('haarcascade_frontalface_alt2.xml','haarcascade_profileface.xml'):
        r=cv2.CascadeClassifier(cv2.data.haarcascades+n).detectMultiScale3(g,1.08,6,minSize=(int(h*.06),)*2,outputRejectLevels=True)
        m+=[(s*b[2],b) for b,s in zip(r[0],np.ravel(r[2])) if b[1]<h*.65]
    if not m: return [.5,.4]
    x,y,a,_=max(m,key=lambda q:q[0])[1]; return [float((x+a/2)/w),float((y+a*1.3)/h)]
def cirilica(s):
    for a,b in zip(['Lj','lj','Nj','nj','Dž','dž']+list('ABVGDĐEŽZIJKLMNOPRSTĆUFHCČŠabvgdđežzijklmnoprstćufhcčš'),['Љ','љ','Њ','њ','Џ','џ']+list('АБВГДЂЕЖЗИЈКЛМНОПРСТЋУФХЦЧШабвгдђежзијклмнопрстћуфхцчш')): s=s.replace(a,b)
    return s
async def _tts(t,mp3,g):
    import edge_tts; w=[]
    with open(mp3,'wb') as f:
        async for c in edge_tts.Communicate(t,g,rate='+4%',boundary='WordBoundary',proxy=os.environ.get('HTTPS_PROXY')).stream():
            if c['type']=='audio': f.write(c['data'])
            elif c['type']=='WordBoundary': w.append((c['offset']/1e7,c['text']))
    return w
def izgovori(t,d,i,g):
    t=pretvori(t)
    if g.startswith('sr-'): t=cirilica(t)              # srpski glas latinicu čita besmisleno
    mp3,wav=f'{d}/g{i}.mp3',f'{d}/g{i}.wav'
    for pok in range(4):
        try: w=asyncio.run(_tts(t,mp3,g)); break
        except Exception:
            if pok==3: raise
            import time; time.sleep(2)
    ff('-i',mp3,'-ac','1','-ar','44100','-af','areverse,silenceremove=start_periods=1:start_threshold=-48dB,areverse',wav)
    x=wavfile.read(wav)[1].astype(float)/32768; return x,len(x)/44100,w
def komadi(s,cilj=44):
    """Dijeli rečenicu na kratke cjeline, po mogućnosti iza zareza ili ispred veznika."""
    o=[]
    for r in re.split(r'(?<=[.!?])(?<!\b\d\.)(?<!\b\d\d\.)\s+(?=[%s„])'%tekst.V,s):
        w=r.split(); n=len(w); best=[(0,None)]+[(1e9,None)]*n
        for j in range(1,n+1):
            for i in range(j):
                l=len(' '.join(w[i:j])); c=((l-cilj)/16)**2+(6 if l>66 else 0)+(5 if l<16 else 0)+.6
                if j<n: c+=0 if w[j-1][-1] in ',;:' else (.7 if w[j].lower() in ('a','ali','jer','pa','koji','koja','koje','da','i','dok','ako','u','na','iz','za','sa','protiv') else 3)
                if j<n and w[j-1].lower() in ('i','a','u','na','iz','za','sa','od','do','je','se','po','pod','bez','oko','ali','da','jer','kod'): c+=8
                if j<n and re.fullmatch(r'\d{1,2}\.|\d[\d.,]*',w[j-1]): c+=30
                if best[i][0]+c<best[j][0]: best[j]=(best[i][0]+c,i)
        j=n; k=[]
        while j: i=best[j][1]; k.append(' '.join(w[i:j])); j=i
        o+=k[::-1]
    return o
def napravi(v,izlaz,glas=None,slike=False):
    s,razlog=tekst.scenario(v)
    if not s: print('PRESKAČEM:',v['title'][:70],'|',razlog); return None
    with tempfile.TemporaryDirectory() as d:
        os.symlink(H+'/fontovi',d+'/fontovi'); shutil.copy(H+'/sablon.html',d+'/k.html'); foto=[]; im0=None; fok=[.5,.4]; izrez=None
        for i,(u,kr) in enumerate(([(s['foto'],s['kredit'])]+s['foto2'])[:3] if s['foto'] else []):
            try: im=Image.open(skini(u,f'{d}/o{i}')).convert('RGB')
            except Exception: continue
            if im.width<600: continue
            z=max(1,1500/im.height); im=im.resize((int(im.width*z),int(im.height*z)),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2,70,2)); im.save(f'{d}/f{i}.jpg',quality=94); fk=fokus(f'{d}/f{i}.jpg')
            foto.append(dict(src=f'f{i}.jpg',fx=fk[0],fy=fk[1],kredit=kr,o=im.width/im.height)); 
            if im0 is None:
                im0,fok=im,fk; r=slika.isjeci(im)
                if r: r[0].save(d+'/i.png'); b=r[1]; izrez=dict(src='i.png',fy=min(max((fk[1]*im.height-b[1])/(b[3]-b[1]),0),.5),ivice=[b[0]<4,b[1]<4,b[2]>im.width-4,b[3]>im.height-4],vel=[b[2]-b[0],b[3]-b[1]],fx=.5 if not b[0]<fk[0]*im.width<b[2] or (b[2]-b[0])>.55*im.width else (fk[0]*im.width-b[0])/(b[2]-b[0])*.5+.25)
        if s['grb']:
            try: Image.open(skini(s['grb'],d+'/g')).convert('RGBA').resize((600,600),Image.LANCZOS).save(d+'/grb.png'); s['grb']='grb.png'
            except Exception: s['grb']=None
        if not foto and not s['grb']: print('PRESKAČEM:',s['naslov'][:70],'| nema upotrebljive fotografije ni grba'); return None
        c=slika.BOJE.get(s['klub']) or slika.boja(d+'/grb.png' if s['grb'] else None); slika.podloge(im0,c,d,fok); mx=max(c); svij='rgb(%d,%d,%d)'%tuple(int(255-(255-k*255/mx)*.42) for k in c)
        # kadrovi po cjelinama; svaka cjelina = jedan komad glasa
        k0=[dict(v='naslov',tekst=s['naslov'])]; k1=[]
        for i,t in enumerate(komadi(' '.join(s['opis']))): k1.append(dict(v='tekst',tekst=t,vid='igrac' if i%2 and izrez else 'foto',fi=(i//2 if izrez else i)+(1 if len(foto)>1 else 0),nag=[-2.2,1.8][i//2%2],smjer=[1,-1][i%2],tamno=i%2==0))
        k2=[dict(v='broj',broj=a.rstrip('.') if re.fullmatch(r'(19|20)\d\d\.',a) else a,opis=b,tamno=i%2==1,gore=None if s['prelaz'] else s['klub'],prvi=i==0) for i,(a,b) in enumerate(s['kpi'])]
        if s['prelaz'] and s['kpi']: k2=[dict(v='prelaz',iz=s['prelaz'][0],u=s['prelaz'][1])]+k2
        gr=[(k0,s['glas'][0]),(k1,s['glas'][1])]+([(k2,s['glas'][2])] if k2 else [])+[([dict(v='kraj',tamno=True)],s['glas'][-1])]
        t=0;kad=[];gl=[];rez=[]
        for i,(ks,g) in enumerate(gr):
            rez.append(t); ks[0]['rez']=i>0
            def tx(k): return k.get('tekst') or (k['broj']+' '+k['opis'] if k['v']=='broj' else '')
            if glas:
                x,dur,w=izgovori(g,d,i,glas); poc=.2; gl.append((t+poc,x)); L=np.ceil((poc+dur+(.3 if i<len(gr)-1 else 1.0))/B)*B; pre=1.5 if ks[0]['v']=='prelaz' else 0
                if pre: gl[-1]=(t+pre+.1,x); L=np.ceil((pre+.1+dur+.3)/B)*B; poc=pre+.1
                q=[pretvori(tx(k)) if tx(k) else '' for k in ks]; tot=sum(len(a)+1 for a in q if a) or 1
                gc=np.concatenate([[0],np.cumsum([len(b)+1 for _,b in w])]); gt=np.array([a for a,_ in w]+[dur]); ci=lambda f:float(np.interp(f*gc[-1],gc,gt))+poc; cum=0
                for j,(k,a) in enumerate(zip(ks,q)):
                    k['od']=t if j==0 else t+max(ci(cum/tot)-.12,0); po=cum
                    if k.get('tekst'):
                        W=k['tekst'].split(); n=sum(len(pretvori(z))+1 for z in W); z0=0; k['r']=[]
                        for z in W: k['r'].append(max(0,t+ci((po+(len(a)+1)*z0/n)/tot)-.1-k['od'])); z0+=len(pretvori(z))+1
                    if a: cum+=len(a)+1
                for j,k in enumerate(ks): k['do']=ks[j+1]['od'] if j+1<len(ks) else t+L
                if i==0: k=ks[0]; k['r']=[r*.45 for r in k['r']]
                t+=L
            else:                                           # bez glasa: dovoljno vremena za čitanje, svaki rez na udarac
                for j,k in enumerate(ks):
                    n=len(tx(k).split()); L={'broj':1.5+(.5 if n>4 else 0),'prelaz':2.5,'kraj':3.5}.get(k['v']) or max(2.0,np.ceil((.75+n*.27)/B)*B)
                    k['od']=t; k['do']=t+L; t+=L
                    if k.get('tekst'): k['r']=[.06+z*min(.09,.9/n) for z in range(n)]
        for ks,_ in gr: kad+=ks
        T=float(t); rijec=(s['klub'] or (s['tags_tim'] or [s['kat']])[0]).upper()
        D=dict(s,foto=foto,izrez=izrez,kadrovi=kad,boja='%d,%d,%d'%c,svijetla=svij,rijec=rijec,traj=T)
        ime=re.sub(r'[^a-z0-9]+','-',s['naslov'].lower().translate(str.maketrans('šđčćž','sdccz')))[:50].strip('-'); os.makedirs(izlaz,exist_ok=True); P=f'{izlaz}/{ime}'
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=os.environ.get('CHROME') or None,args=['--allow-file-access-from-files','--no-sandbox']); pg=b.new_page(viewport=dict(width=1080,height=1920)); pg.goto('file://'+d+'/k.html'); pg.evaluate('d=>init(d)',D)
            if slike:
                q=[.4]+[k['do']-.3 for k in kad]; a=Image.new('RGB',(270*len(q),480))
                for i,z in enumerate(q): pg.evaluate('t=>kadar(t)',z); pg.screenshot(path=d+'/s.png'); a.paste(Image.open(d+'/s.png').convert('RGB').resize((270,480),Image.LANCZOS),(270*i,0))
                a.save(P+'-slike.jpg',quality=90); b.close(); print(f'{T:.1f}s',ime); return P
            e=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','medium','-crf','24','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',d+'/v.mp4'],stdin=subprocess.PIPE)
            for n in range(round(T*FPS)): pg.evaluate('t=>kadar(t)',n/FPS); e.stdin.write(pg.screenshot(type='jpeg',quality=94))
            e.stdin.close(); assert e.wait()==0; b.close()
        m=muzika.napravi(T,rez,zlib.crc32(str(s['id']).encode())); g=np.zeros(len(m))
        for a,x in gl: i=int(a*44100); q=g[i:i+len(x)]; q+=x[:len(q)]
        wavfile.write(d+'/m.wav',44100,(m*32000).astype(np.int16)); wavfile.write(d+'/g.wav',44100,(np.clip(g,-1,1)*32000).astype(np.int16))
        af=('[1:a]volume=-11dB[mu];[2:a]highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=8:release=120,loudnorm=I=-15:TP=-2,aresample=44100,pan=stereo|c0=c0|c1=c0,asplit[g1][g2];[mu][g1]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[md];[md][g2]amix=inputs=2:normalize=0,' if glas else '[1:a]anull,')+'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[o]'
        ff('-i',d+'/v.mp4','-i',d+'/m.wav',*(['-i',d+'/g.wav'] if glas else []),'-filter_complex',af,'-map','0:v','-map','[o]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',P+'.mp4')
        open(P+'.txt','w').write(s['objava']+'\n'); print('GOTOVO:',P+'.mp4',f'{T:.1f}s'); return P
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('--id',nargs='*'); a.add_argument('--broj',type=int,default=1); a.add_argument('--izlaz',default='klipovi'); a.add_argument('--glas'); a.add_argument('--slike',action='store_true'); a.add_argument('--izvor',default='https://rolaj-me.com/api/news'); a=a.parse_args()
    q=json.load(open(a.izvor)) if os.path.exists(a.izvor) else json.load(urllib.request.urlopen(urllib.request.Request(a.izvor,headers={'User-Agent':'Mozilla/5.0'}),timeout=60))
    ev=a.izlaz+'/uradjeno.json'; ur=json.load(open(ev)) if os.path.exists(ev) else []; n=0
    for v in q:
        i=v.get('uuid') or str(v['id'])
        if a.id and i not in a.id or not a.id and (i in ur or n>=a.broj): continue
        if napravi(v,a.izlaz,a.glas,a.slike):
            n+=1
            if not a.slike: ur.append(i); json.dump(ur,open(ev,'w'))
