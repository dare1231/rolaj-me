"""Brojevi u riječi, sa rodom i padežom, da glas ne pogađa."""
import re
J=['nula','jedan','dva','tri','četiri','pet','šest','sedam','osam','devet','deset','jedanaest','dvanaest','trinaest','četrnaest','petnaest','šesnaest','sedamnaest','osamnaest','devetnaest']
D=['','','dvadeset','trideset','četrdeset','pedeset','šezdeset','sedamdeset','osamdeset','devedeset']
S=['','sto','dvjesta','trista','četiristo','petsto','šesto','sedamsto','osamsto','devetsto']
def rijec(n,rod='m'):
    if n>=1000000: a,b=divmod(n,1000000); return ('milion' if a==1 else rijec(a)+' miliona')+(' '+rijec(b,rod) if b else '')
    if n>=1000: a,b=divmod(n,1000); return ('hiljadu' if a==1 else rijec(a,'z')+(' hiljade' if a%10 in(2,3,4) and a%100 not in(12,13,14) else ' hiljada'))+(' '+rijec(b,rod) if b else '')
    if n>=100: a,b=divmod(n,100); return S[a]+(' '+rijec(b,rod) if b else '')
    if n>=20: a,b=divmod(n,10); return D[a]+(' '+rijec(b,rod) if b else '')
    if n==1: return {'m':'jedan','z':'jedna','s':'jedno'}[rod]
    if n==2: return 'dvije' if rod=='z' else 'dva'
    return J[n]
R=['','prv','drug','treć','četvrt','pet','šest','sedm','osm','devet','deset']+[J[i] for i in range(11,20)]
def redni(n,nast):
    if n<20: o=R[n]; pre=''
    elif n%10==0 and n<100: o=D[n//10]; pre=''
    elif n<100: pre=D[n//10]+' '; o=R[n%10]
    elif n==2000: return 'dvijehiljadit'+nast
    else: a,b=divmod(n,100); return rijec(a*100)+' '+redni(b,nast)
    if o=='treć' and nast in('o','og','om'): nast={'o':'e','og':'eg','om':'em'}[nast]
    return pre+o+nast
def rod(sl): return 'm'
def pretvori(s):
    def god(m): return redni(int(m[1]),'e')
    s=re.sub(r'\b((?:19|20)\d\d)/(\d\d)\b',lambda m:redni(int(m[1]),'e')+' '+redni(int(m[2]),'e'),s)
    s=re.sub(r'\b((?:19|20)\d\d)\.(?=\s|$|,)',lambda m:rijec(int(m[1]))+'.' if re.search(r'\b[A-ZŠĐČĆŽ]\w+ $',s[:m.start()]) else god(m)+('.' if m.end()==len(s) else ''),s)
    s=re.sub(r'(?<=(?:juna|jula|maja|runa) )((?:19|20)\d\d)\b',god,s)
    s=re.sub(r'(?<=\d)\.(?=\d{3}\b)','',s)
    def dec(m): return rijec(int(m[1]))+' zarez '+' '.join(rijec(int(c)) for c in m[2])
    s=re.sub(r'\b(\d+),(\d+)\b',dec,s)
    def ord_(m):
        n,w=int(m[1]),m[2]
        k=next((v for e,v in {'kolo':'o','kolu':'om','kola':'og','kolom':'im','mjesto':'o','mjestu':'om','mjesta':'og','minutu':'u','minuti':'oj','minuta':'i','put':'i'}.items() if w==e),None)
        if k is None and re.fullmatch(r'(januar|februar|mart|april|maj|jun|jul|avgust|septembr|oktobr|novembr|decembr)a',w): k='og'
        return f'{redni(n,k)} {w}' if k and 0<n<100 else m[0]
    s=re.sub(r'\b(\d{1,2})\. (\w+)',ord_,s)
    def kard(m):
        n,w=int(m[1]),m[2] or ''; r='m'
        if n%10==1 and n%100!=11: r='z' if w.endswith('a') else ('s' if w.endswith('o') else 'm')
        if n%10==2 and n%100!=12: r='z' if w.endswith('e') else 'm'
        return rijec(n,r)+(' '+w if m[2] else '')
    return re.sub(r'\b(\d{1,9})\b(?: (\w+))?',kard,s)
if __name__=='__main__':
    for t in ['34 utakmice prošle sezone, 61 ligaška za Maribor, 193 centimetra.','do kraja maja 2028. godine','od 2009. do 2011.','dupla kruna 2010.','spasi Bor 1919.','cijena 1,2 miliona eura','oko 750.000 eura','u 13. kolu, 27. oktobra','31 bod, gol-razlika 75 prema 14','2 asistencije, 22 boda, 21 bod','u sezoni 2012/13']: print(pretvori(t))
