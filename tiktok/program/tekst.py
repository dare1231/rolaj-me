"""Od vijesti sa sajta pravi scenario klipa. Bez vještačke inteligencije: samo pravila.
Ako naslov otkriva ime ili je vijest tužna, vraća razlog zašto se klip NE pravi."""
import re,html,json,os
H=os.path.dirname(os.path.abspath(__file__)); GRB=json.load(open(H+'/grbovi.json'))
V='A-ZŠĐČĆŽ'; TUGA=r'preminu|umro|umrla|smrt|sahran|tragedij|nesreć|poginu|in memoriam|oproštaj od|saučešć|bolest|uhapš|optuž'
NEKLUB={'vijest','transferi','transfer','intervju','statistika','reprezentacija','kadeti','najava','žuti kartoni','fer-plej','raskid ugovora','1. CFL','2. CFL'}
cist=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s or ''))).strip()
koren=lambda r:r[:-1] if len(r)>4 and r[-1] in 'aeio' else r
def klub_grb(naziv):
    if naziv in GRB: return GRB[naziv]
    return next((u for k,u in GRB.items() if naziv.startswith(k+' ') or k.startswith(naziv+' ')),None)
def osobe(v):
    c=v.get('content') or ''; ime=rf'[{V}][\w’\'-]+(?: [{V}][\w’\'-]+){{1,3}}'
    s=set(re.findall(rf'({ime}) \(\d{{2}}\)',cist(c)))|set(re.findall(rf'alt="({ime})',c))
    for t in v.get('tags') or []:
        if re.fullmatch(ime,t) and not klub_grb(t) and re.search(rf'{re.escape(koren(t))}',cist(c)) and (t in s or re.search(r'(ić|ov|ev|in|ski)$',t)): s.add(t)
    return s
IMENA='Marko Stefan Nikola Luka Milan Miloš Ivan Aleksandar Aleksa Filip Lazar Dušan Nemanja Vladimir Igor Vasilije Andrija Balša Danilo Petar Pavle Vuk Vukan Uroš Bojan Dejan Dragan Goran Zoran Darko Mirko Žarko Radomir Predrag Boris Bogdan Đorđe Ognjen Jovan Mihailo Matija Novak Viktor Adnan Edin Ilhan Demir Fatos Driton Andrej Anđelko Kristijan Slobodan Miodrag Dragoslav Denis Damir Mirza Omar Marash Vladan Milutin Risto Gojko Radoš Miljan Ilija Savo Stevan Nebojša Veljko Mladen Rade Duško Srđan Saša Željko Tomaš Sead Emir Amar Ermin Jasmin Robert Fuad Vasko David Simon Lucas Gabriel Marija Ana Jelena Milica'.split()
RX_IME='(?:'+'|'.join(sorted({koren(i) for i in IMENA},key=len,reverse=True))+r')\w{0,3}'
def prezimena(v):
    # svaka velika riječ koja u vijesti stoji iza ličnog imena je prezime
    t=cist(' . '.join([v['title'],v.get('summary') or '',v.get('content') or '']))
    return {p[:max(4,len(p)-3)] for p in re.findall(rf'\b{RX_IME} ([{V}]\w{{3,}})',t) if not klub_grb(p)}
def ima_ime(s,os_,prez=()):
    if any(re.search(rf'\b{re.escape(p)}',s) for p in prez): return True
    for o in os_:
        for r in o.split():
            if len(r)>=4 and not klub_grb(r) and re.search(rf'\b{re.escape(koren(r))}',s): return True
    return any(not any(w.startswith(koren(k.split()[0])) for k in GRB) for w in re.findall(rf'\b[{V}]\w+i[ćč]\w{{0,3}}\b',s))
def rijeci_tima(v,os_):
    r=[]
    for t in v.get('tags') or []:
        if t in os_ or t in NEKLUB or not t[0].isupper(): continue
        w=t.split()[0]
        if len(w)>3: r.append(w[:-2] if len(w)>6 else (w[:-1] if w[-1] in 'aeio' else w))
    return r
def izgovor(s):
    """Tekst za glas: skraćenice i oznake pretvara u riječi."""
    for a,b in ((r'\bu 1\. CFL','u Prvoj ligi'),(r'\bu 2\. CFL','u Drugoj ligi'),(r'^1\. CFL','Prva liga'),(r'^2\. CFL','Druga liga'),(r'\b1\. CFL','Prve lige'),(r'\b2\. CFL','Druge lige'),(r'\bA tim','prvi tim'),
                (r'(\d+):(\d+)',r'\1 prema \2'),(r'\bFK\b|\bOFK\b',''),(r'Lob\.bet|sbbet|Meridianbet ?',''),(r'\bmil\.','miliona'),(r'\((\d+)\)',''),(r'[„“”"]',''),(r'\s*[–—]\s*',', ')): s=re.sub(a,b,s)
    return re.sub(r'\s+([,.:])',r'\1',re.sub(r'\s+',' ',s)).strip()
def foto2(c):
    # dodatne fotke iz teksta vijesti, svaka sa svojim potpisom; bez AI obrade i bez glava
    o=[]
    for m in re.finditer(r'<img src="(https://raw\.githubusercontent[^"]+)"[^>]*>(.{0,160})',c,re.S):
        k=re.search(r'Foto: ([^<]{2,40})',m[2]); k=k[1].strip() if k else ''
        if not re.search('glava|bez-pozadine',m[1]) and not re.search(r'\bAI\b',k): o.append((m[1],k))
    return o
def scenario(v):
    naslov=cist(v['title']); saz=cist(v.get('summary')); c=v.get('content') or ''; os_=osobe(v); pz=prezimena(v)
    if 'intervju' in (v.get('tags') or []): return None,'intervju'
    if re.search(TUGA,naslov+' '+saz,re.I): return None,'osjetljiva tema'
    if ima_ime(naslov,os_,pz): return None,'ime je u naslovu'
    if len(naslov)>105: return None,'predug naslov'
    rec=[r for r in re.split(r'(?<=[.!?])(?<!\b\d\.)(?<!\b\d\d\.)\s+(?=[%s„])'%V,saz) if r and not ima_ime(r,os_,pz) and not r.endswith('…')]
    opis=[]
    for r in rec:
        if len(' '.join(opis+[r]))<=190: opis.append(r)
    kpi=[(cist(a),cist(b)) for a,b in re.findall(r'<div><b>([^<]{1,9})</b><span>([^<]{2,34})</span></div>',c) if re.search(r'\d',a) and not ima_ime(b,os_,pz)][:3]
    if not opis or (len(kpi)<2 and len(' '.join(opis))<90): return None,'premalo podataka za dobar klip'
    prelaz=re.search(r'<span>([^<→]{2,28}) → ([^<→(]{2,28})</span>',c); prelaz=[cist(x) for x in prelaz.groups()] if prelaz and len(os_)<3 else None
    t1=next((t for t in v.get('tags') or [] if t not in os_ and klub_grb(t) and re.search(rf'\b{re.escape(koren(t.split()[0]))[:-1]}',naslov)),None)
    jedan=bool(prelaz) or len([o for o in os_ if o in (v.get('tags') or [])])==1
    zav='Ime i cijela priča' if jedan else 'Cijela priča'
    def br(a,b):
        a=a.rstrip('.') if re.fullmatch(r'(19|20)\d\d\.',a) else a
        return f'{b} {a}' if re.fullmatch(r'(19|20)\d\d',a) else (f'{b} {a}' if ':' in a else f'{a} {b}')
    kat=v.get('category') or 'VIJESTI'; kat='TRANSFERI' if 'transferi' in (v.get('tags') or []) else kat.upper()
    kred=v.get('photoCredit') or v.get('photo_credit') or ''
    return dict(id=v.get('uuid') or v['id'],naslov=naslov,opis=opis,kpi=kpi if len(kpi)>1 else [],prelaz=prelaz,zavrsnica=zav,kat=kat,tim=rijeci_tima(v,os_),
        grb=klub_grb(t1) if t1 else None,klub=t1,foto=None if re.search(r'\bAI\b',kred) else (v.get('image') or v.get('image_url')),kredit=kred,tags_tim=[t for t in v.get('tags') or [] if t not in os_ and t not in NEKLUB and t[0].isupper()],
        foto2=foto2(c),
        glas=[izgovor(naslov)+'.',izgovor(' '.join(opis))]+([izgovor(', '.join(br(a,b) for a,b in kpi))+'.'] if len(kpi)>1 else [])+[zav+' na sajtu Rolaj me.'],
        objava=naslov+'\n\n'+zav+' na rolaj-me.com\n\n'+' '.join(dict.fromkeys(['#rolajme','#crnogorskifudbal','#fudbal']+['#'+re.sub(r'[\W_]','',re.sub(r'Lob\.bet|sbbet|Franca','',t)).lower() for t in (v.get('tags') or []) if t not in os_ and t not in NEKLUB][:3]))),None
