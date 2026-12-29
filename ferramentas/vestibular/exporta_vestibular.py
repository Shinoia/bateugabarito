import json,re,os,glob,collections,shutil,random,unicodedata
from PIL import Image
RP='/root/sites/bateugabarito';OUT='drive';os.makedirs(OUT,exist_ok=True)
LG=['esp','fra','ing'];NL={'esp':'Espanhol','fra':'Francês','ing':'Inglês'}
FORA={('uerj-2023',5),('uerj-2023',7),('uerj-2023',11),('uerj-2024-1eq',9),('uerj-2024-1eq',14),('uerj-2024-1eq',17),('uerj-2024-1eq',28)}
AR={'Biologia':'Ciências da Natureza','Física':'Ciências da Natureza','Química':'Ciências da Natureza','Geografia':'Ciências Humanas','História':'Ciências Humanas','Texto Base':'Interdisciplinar'}
tot=0
def leitura(t):return re.sub(r'\s+',' ',re.sub(r'[\[\]()*]|\W{4,}',' ',re.sub(r'[\ue000-\uf8ff\ufffd]','',t))).strip()[:1500]
feito={}
def img(src,dest):
    global tot
    if src in feito:return feito[src]
    im=Image.open(src).convert('RGB')
    if im.width>1000:im=im.resize((1000,round(im.height*1000/im.width)),Image.LANCZOS)
    p=f'{RP}/{dest}';os.makedirs(os.path.dirname(p),exist_ok=True);w=p[:-4]+'.webp'
    im.save(w,quality=62,method=6);tot+=os.path.getsize(w);feito[src]=dest;return dest
def uerj():
    T=json.load(open('s_uerj/t.json'));L=[]
    for k in sorted(T,reverse=True):
        v=T[k];m=re.match(r'uerj-(\d{4})(?:-(\d)eq)?',k);ano=int(m[1]);ex=f'{m[2]}º exame de qualificação' if m[2] else 'exame único'
        son=[q['com'][0] for q in v['q'] if k=='uerj-2022' and q['num'] in(5,7,9)]
        for q in v['q']:
            n=q['num'];rep=str(n) not in v['g'];l=LG[q['vez']] if rep else None
            c=v['g'].get(f'{n}-{l}' if l else str(n))
            if c is None or c not in 'ABCD' or (k,n) in FORA or q['fl']:continue
            com=son if k=='uerj-2022' and n==11 else q['com']
            if k=='uerj-2024-1eq' and 29<=n<=34:com=[]
            if k=='uerj-2019-1eq' and n==21:com=[x for x in v['q'] if x['num']==20][0]['com']
            a=AR.get(q['area'],q['area']);d=NL[l] if l else (q['area'] if q['area'] in AR and q['area']!='Texto Base' else 'Português' if a=='Linguagens' else a)
            base=f'img/vestibular/{k}/'
            pt=[f"![Texto da imagem: {leitura(t)}]({img('s_uerj/'+i,base+os.path.basename(i))})" for i,t in com]
            cx=re.sub(r'!\[\]\((.*?)\)',lambda m:f"![Texto da imagem: {leitura(q['txt'])}]({img('s_uerj/'+m[1],base+os.path.basename(m[1]))})",q['ctx'])
            if k=='uerj-2023' and 5<=n<=11:cx='As questões 05 a 11 referem-se ao romance Niketche, de Paulina Chiziane.\n\n'+cx
            L.append(dict(id=f"{k.upper()}-{n}"+(f'-{l}' if l else ''),ano=ano,num=n,area=a,disc=d,ctx='\n\n'.join(pt+[cx]),intro='',alts=q['alts'],c=c,fonte=f"UERJ {ano}, {ex}, questão {n}"+(f' ({NL[l].lower()})' if l else ''),tipo='multipla',_v='UERJ'))
    return L
L=[]
import extras
for f in [uerj]+extras.LISTA:L+=f() if f is uerj else f(img,leitura)
na=lambda t:re.sub(r'\W+','',unicodedata.normalize('NFD',t).encode('ascii','ignore').decode().lower())
vis={};M=[]
for q in L:
    h=na(re.sub(r'\]\([^)]*\)','',q['ctx'])+''.join(a['t'] for a in q['alts']))
    if len(h)>90 and h in vis:print('repetida',q['id'],vis[h]);continue
    vis[h]=q['id'];M.append(q)
L=M;assert len({q['id'] for q in L})==len(L)
ruim=[q['id'] for q in L if re.search(r'[\ue000-\uf8ff\ufffd]',re.sub(r'!\[.*?\]\(.*?\)','',q['ctx'])+''.join(a['t'] for a in q['alts']))];print('símbolos',ruim);L=[q for q in L if q['id'] not in ruim]
vs=[q.pop('_v') for q in L];N=[];W=[]
for q,v in zip(L,vs):
    if W and W[-1]!=v:
        while len(N)%100:N.append(None);W.append(W[-1] and '—')
    N.append(q);W.append(v)
L,vs=N,W;H=lambda f,z:[f(q) if q else z for q in L]
am=[190,268,349,530,1032];assert all('![' not in L[i]['ctx'] for i in am) and L[190]['id']=='UERJ-2025-2EQ-43',L[190]['id']
ix=dict(prova='P-VESTIBULAR',titulo='Vestibulares',total=len(L),porParte=100,ids=H(lambda q:q['id'],''),areas=H(lambda q:q['area'],'—'),discs=H(lambda q:q['disc'],'—'),cats=vs,anoQ=H(lambda q:q['ano'],0),anos=sorted({q['ano'] for q in L if q}),amostra=am,questoes=sum(1 for q in L if q))
os.makedirs(RP+'/dados/vestibular',exist_ok=True);json.dump(ix,open(RP+'/dados/vestibular/indice.json','w'),ensure_ascii=False,separators=(',',':'))
for f in glob.glob(OUT+'/*'):os.remove(f)
for p in range(0,len(L),100):json.dump([q for q in L[p:p+100] if q],open(f'{OUT}/prova-vestibular-parte-{p//100+1:03d}.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(dict(porParte=100,amostra={'P-VESTIBULAR':am}),open(OUT+'/config-prova-vestibular.json','w'))
print(len(L),ix['questoes'],collections.Counter(vs),collections.Counter(ix['areas']),collections.Counter(q['c'] for q in L if q),'MB',tot/1e6,am,[L[i]['ctx'][:60] for i in am])
