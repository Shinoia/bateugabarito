import json,re,os,zipfile,collections,unicodedata,subprocess,shutil
from PIL import Image,ImageDraw
RP='/root/sites/bateugabarito';V='/home/claude/vest'
ORD={2019:['Física','Português','Inglês','Matemática','Química'],2020:['Física','Português','Inglês','Matemática','Química'],2021:['Física','Português','Inglês','Matemática','Química'],2022:['Física','Português','Inglês','Matemática','Química'],2023:['Física','Português','Inglês','Matemática','Química'],2024:['Física','Português','Inglês','Matemática','Química'],2025:['Matemática','Física','Química','Inglês'],2026:['Matemática','Física','Química','Inglês'],2016:['Física','Inglês','Português','Matemática','Química'],2017:['Física','Inglês','Português','Matemática','Química'],2018:['Física','Inglês','Português','Matemática','Química']}
N={'fisica':'Física','ingles':'Inglês','portugues':'Português','matematica':'Matemática','quimica':'Química'}
AR={'Física':'Ciências da Natureza','Química':'Ciências da Natureza','Português':'Linguagens','Inglês':'Linguagens','Matemática':'Matemática'}
ANUL={(2016,'Física',4),(2016,'Matemática',3),(2016,'Química',3),(2016,'Química',20),(2017,'Física',7),(2017,'Física',20),(2018,'Química',4)}|{(2020,None,n) for n in(12,32,60)}|{(2021,None,n) for n in(12,33)}|{(2022,None,n) for n in(3,8,24,60)}|{(2023,None,n) for n in(6,18)}|{(2024,None,10)}|{(2025,None,9),(2025,None,18),(2026,None,6)}
G={}
for a in range(2016,2027):
    f=f'pdf/ita-{a}-gabarito.pdf'
    if not os.path.exists(f):f=f'pdf/bateugabarito-ita-{a}-1fase-gabarito.pdf'
    t=subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True).stdout
    hd=None
    for l in t.split('\n'):
        w=[(m.start()+m.end())/2 for m in re.finditer('|'.join(N.values()),l)]
        if len(w)>=4 and not hd:hd=w;ds=re.findall('|'.join(N.values()),l);assert ds==ORD[a],(a,ds);continue
        if not hd:continue
        P=[(m.start(),int(m[1]),m[2]) for m in re.finditer(r'(\d{1,2})\s*(?:\(\*\*\))?\s+([A-E])(?=\s|$)',l)]
        if re.search(r'[a-zç]{4}',l):continue
        for x,n,c in P:
            k=min(range(len(hd)),key=lambda i:abs(hd[i]-x-4));G[(a,ds[k],n)]=c
T=json.load(open('t/t.json'));tot=0
def lim(t):
    t=unicodedata.normalize('NFKC',t).replace('\u00ad','');return re.sub(r'\s+',' ',re.sub(r'[\[\]()*]|\W{4,}',' ',re.sub(r'[\ue000-\uf8ff\ufffd]','',t))).strip()[:1500]
LIMPA={('2018-portugues',33),('2018-quimica',7),('2025',17),('2026',17)}
feito={}
def img(past,n):
    global tot
    dst=f'img/vestibular/ita-{past}/{n}.webp'
    if dst in feito:return dst
    im=Image.open(f't/{past}/{n}.png').convert('RGB')
    if (past,n) in LIMPA:
        g=im.convert('L').point(lambda v:255 if v<150 else 0);W,H=im.size
        if past=='2025':ImageDraw.Draw(im).rectangle([600,H-34,760,H],fill='white')
        else:
            u=g.getbbox()[3];t=u-1
            while g.crop((0,t,W,t+1)).getbbox():t-=1
            b=g.crop((0,t,W,u)).getbbox();assert b[2]-b[0]<20;im=im.crop((0,0,W,t-2))
    if im.width>1000:im=im.resize((1000,round(im.height*1000/im.width)),Image.LANCZOS)
    p=f'{RP}/{dst}';os.makedirs(os.path.dirname(p),exist_ok=True);im.save(p,quality=62,method=6);tot+=os.path.getsize(p);feito[dst]=1;return dst
L=[];sem=[]
SM=lambda a,n:([(15,0),(30,1),(40,2),(55,3),(70,4)] if a in(2020,2021,2022) else [(12*(i+1),i) for i in range(5)])
for a in sorted(ORD,reverse=True):
    for q in [q for q in T if q['ano']==a and 'num' in q]:
        n=q['num'];d=N[q['disc']] if q['disc'] else ORD[a][next(i for m,i in SM(a,n) if n<=m)]
        if (a,d if a<2019 else None,n) in ANUL:continue
        c=G.get((a,d,n))
        if not c:sem.append((a,d,n));continue
        past=f'{a}'+(f"-{q['disc']}" if q['disc'] else '')
        co=[x for x in T if 'com' in x and x['ano']==a and x['disc']==q['disc']]
        us=[x['com'] for x in co if x['nums'][0]<=n<=x['nums'][1]]
        if a==2017 and d=='Português':us={30:[0,1],33:[4],34:[3,4]}.get(n,[u for u in us if u!=2])
        if a==2019 and n==19:us=[0,1]
        if a==2018 and d=='Português' and n==35:us=[0,1]
        if a==2018 and d=='Português' and n==40:us=[2,3]
        pt=[]
        for u in us:
            cc=[x for x in co if x['com']==u][0];pt.append(f"![Texto da imagem: {lim(cc['txt'])}]({img(past,'c%d'%u)})")
        pt.append(f"![Texto da imagem: {lim(q['txt'])}]({img(past,n)})")
        s=q['disc'] or '';L.append(dict(id=f"ITA-{a}-"+(f'{s.upper()}-' if s else '')+str(n),ano=a,num=n,area=AR[d],disc=d,ctx='\n\n'.join(pt),intro='',alts=[dict(l=z,t=f'Alternativa {z}',img=None) for z in 'ABCDE'],c=c,fonte=f'ITA {a}, 1ª fase, {d}, questão {n}',tipo='multipla'))
print(len(L),'sem gabarito',sem,'MB',tot/1e6,collections.Counter(q['ano'] for q in L),collections.Counter(q['c'] for q in L),len(G))
f=RP+'/dados/vestibular/indice.json';ix=json.load(open(f))
if 'ITA' in ix['cats']:
    k=ix['cats'].index('ITA')
    for z in('ids','areas','discs','cats','anoQ'):ix[z]=ix[z][:k]
while len(ix['ids'])%100:
    ix['ids'].append('');ix['areas'].append('—');ix['discs'].append('—');ix['cats'].append('—');ix['anoQ'].append(0)
base=len(ix['ids'])//100
for q in L:ix['ids'].append(q['id']);ix['areas'].append(q['area']);ix['discs'].append(q['disc']);ix['cats'].append('ITA');ix['anoQ'].append(q['ano'])
ix['total']=len(ix['ids']);ix['questoes']=sum(1 for x in ix['ids'] if x);ix['anos']=sorted({x for x in ix['anoQ'] if x})
assert len({q for q in ix['ids'] if q})==ix['questoes'];json.dump(ix,open(f,'w'),ensure_ascii=False,separators=(',',':'))
Z=zipfile.ZipFile('prova-vestibular.zip','w',zipfile.ZIP_DEFLATED);O=zipfile.ZipFile(V+'/prova-vestibular.zip')
for n in O.namelist():Z.writestr(n,O.read(n))
for p in range(0,len(L),100):Z.writestr(f'prova-vestibular-parte-{base+p//100+1:03d}.json',json.dumps(L[p:p+100],ensure_ascii=False,separators=(',',':')))
Z.close();print(base,ix['questoes'],ix['total'],os.path.getsize('prova-vestibular.zip'),Z.namelist()[-10:])
json.dump(L,open('L.json','w'),ensure_ascii=False)
