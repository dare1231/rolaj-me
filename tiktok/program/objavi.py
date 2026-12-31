"""Automat: nađe novu vijest, napravi klip i spremi ga u folder koji ide na granu tiktok-klipovi.
objavi.py FOLDER --provjeri   samo ispiše ID-jeve vijesti koje čekaju (bez ijedne dodatne biblioteke)
objavi.py FOLDER              napravi klipove (najviše 2 odjednom)
Ništa ne objavljuje na TikTok."""
import json,os,sys,subprocess,urllib.request,datetime as dt,shutil,glob,tempfile
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); import tekst
F=sys.argv[1]; IZVOR='https://rolaj-me.com/api/news'; CUVAJ=10
def citaj(n,d):
    p=f'{F}/{n}'; return json.load(open(p)) if os.path.exists(p) else d
def pisi(n,x): json.dump(x,open(f'{F}/{n}','w'),ensure_ascii=False,indent=1)
def ceka():
    q=json.load(urllib.request.urlopen(urllib.request.Request(IZVOR,headers={'User-Agent':'Mozilla/5.0'}),timeout=60)); st=set(citaj('stanje.json',[])); s=dt.datetime.now(dt.timezone.utc); o=[]
    for v in q:
        i=v.get('uuid')
        if not i or i in st: continue
        star=s-dt.datetime.fromisoformat(v['date'])
        # 10 minuta čekanja da se naslov i fotka stignu ispraviti; vijesti starije od 2 dana više nisu za TikTok
        if dt.timedelta(minutes=10)<=star<=dt.timedelta(days=int(os.environ.get('DANA') or 2)) and tekst.scenario(v)[0]: o.append(v)
    return o[::-1][:2]
if __name__=='__main__':
    os.makedirs(F,exist_ok=True); q=ceka()
    if '--provjeri' in sys.argv: print(' '.join(v['uuid'] for v in q)); sys.exit()
    import klip
    for v in q:
        with tempfile.TemporaryDirectory() as d:
            p=klip.napravi(v,d)
            if p:
                i=v['uuid']; shutil.copy(p+'.mp4',f'{F}/{i}.mp4'); subprocess.run(['ffmpeg','-y','-loglevel','error','-ss','1.8','-i',p+'.mp4','-frames:v','1','-vf','scale=360:-1','-q:v','4',f'{F}/{i}.jpg'],check=True)
                k=citaj('klipovi.json',[]); k.insert(0,dict(id=i,naslov=v['title'],opis=open(p+'.txt').read().strip(),vrijeme=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),ime=os.path.basename(p)+'.mp4')); k=k[:CUVAJ]; pisi('klipovi.json',k)
                for f in glob.glob(F+'/*.mp4')+glob.glob(F+'/*.jpg'):
                    if os.path.basename(f)[:-4] not in {x['id'] for x in k}: os.remove(f)
        pisi('stanje.json',(citaj('stanje.json',[])+[v['uuid']])[-300:])
