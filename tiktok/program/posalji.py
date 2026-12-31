"""Objava klipa preko Buffera (zvaničan partner TikToka) na sve povezane kanale: TikTok, Instagram Reels, Facebook Reels.
posalji.py FOLDER oznaci [ID]   prije slanja označi klip, da se nikad ne objavi dva puta
posalji.py FOLDER salji         pošalje označene i upiše ishod
Bez tajne BUFFER_KEY ne radi ništa."""
import json,os,sys,time,base64,urllib.request,urllib.error,datetime as dt
KLJUC=os.environ.get('BUFFER_KEY','').strip(); API=os.environ.get('BUFFER_API','https://api.buffer.com'); UP=os.environ.get('BUFFER_UP','https://uploads.buffer.com/uploads')
def zahtjev(u,b,h):
    r=urllib.request.Request(u,data=b,headers={'Authorization':'Bearer '+KLJUC,'User-Agent':'rolaj-tiktok/1.0',**h})
    try: return json.load(urllib.request.urlopen(r,timeout=180))
    except urllib.error.HTTPError as e: raise RuntimeError(f'Buffer {e.code}: '+e.read().decode('utf8','replace')[:300])
def gql(q,v=None):
    r=zahtjev(API,json.dumps(dict(query=q,variables=v or {})).encode(),{'Content-Type':'application/json'})
    if r.get('errors'): raise RuntimeError('; '.join(e.get('message','') for e in r['errors'])[:300])
    return r['data']
def kanali():
    o=[]
    for g in gql('query{account{organizations{id}}}')['account']['organizations']:
        for c in gql('query{channels(input:{organizationId:%s}){id name service isDisconnected}}'%json.dumps(g['id']))['channels']:
            if c['service'] in ('tiktok','instagram','facebook') and not c.get('isDisconnected'): o.append(dict(c,org=g['id']))
    return o
def otpremi(p,ime,org):
    b=open(p,'rb').read(); k=lambda s:base64.b64encode(s.encode()).decode()
    r=zahtjev(UP,b,{'Tus-Resumable':'1.0.0','Content-Type':'application/offset+octet-stream','Upload-Length':str(len(b)),'Upload-Metadata':f'filename {k(ime)},organizationId {k(org)}'})
    if r.get('status')=='failed': raise RuntimeError('Buffer nije primio klip')
    if r.get('status')!='ready': time.sleep(20)
    return r['id']
META={'tiktok':'','instagram':'metadata:{instagram:{type:reel,shouldShareToFeed:true}}','facebook':'metadata:{facebook:{type:reel}}'}
def objavi(c,vid,opis):
    r=gql('mutation($t:String!){createPost(input:{text:$t,channelId:%s,schedulingType:automatic,mode:shareNow,assets:[{video:{id:%s,metadata:{thumbnailOffset:1800}}}] %s}){__typename ... on PostActionSuccess{post{id}} ... on MutationError{message}}}'%(json.dumps(c['id']),json.dumps(vid),META[c['service']]),{'t':opis})['createPost']
    if not r.get('post'): raise RuntimeError(r.get('message') or r['__typename'])
    for i in range(12):
        time.sleep(float(os.environ.get('CEKAJ','15'))); p=gql('query{post(input:{id:%s}){status externalLink error{message}}}'%json.dumps(r['post']['id']))['post']
        if p.get('error'): raise RuntimeError(p['error']['message'])
        if p['status']=='sent': return dict(ok=True,link=p.get('externalLink'))
    return dict(ok=True,link=None,napomena='predato, čeka potvrdu')
if __name__=='__main__':
    F,sta=sys.argv[1:3]; P=F+'/klipovi.json'
    if not KLJUC: print('BUFFER_KEY nije podešen, klip čeka na stranici.'); sys.exit()
    k=json.load(open(P)); sad=dt.datetime.now(dt.timezone.utc); lose=False
    if sta=='oznaci':
        zeli=sys.argv[3] if len(sys.argv)>3 else ''
        for x in k:
            svjez=sad-dt.datetime.fromisoformat(x['vrijeme'])<dt.timedelta(minutes=40)
            if x['id']==zeli or (svjez and 'objava' not in x and not zeli): x['objava']='ceka'
    else:
        kan=None
        for x in k:
            if x.get('objava')!='ceka': continue
            x['objava']={}
            try:
                kan=kan or kanali()
                if not kan: raise RuntimeError('u Bufferu nije povezan nijedan kanal')
                vid={}
                for c in kan:
                    try: vid[c['org']]=vid.get(c['org']) or otpremi(f"{F}/{x['id']}.mp4",x['ime'],c['org']); x['objava'][c['service']]=objavi(c,vid[c['org']],x['opis'])
                    except Exception as e: x['objava'][c['service']]=dict(ok=False,greska=str(e)[:200])
            except Exception as e: x['objava']['tiktok']=dict(ok=False,greska=str(e)[:200])
            print(x['naslov'],x['objava']); lose|=any(not r['ok'] for r in x['objava'].values())
    json.dump(k,open(P,'w'),ensure_ascii=False,indent=1)
    if lose: open(F+'/../greska','w').write('1')
