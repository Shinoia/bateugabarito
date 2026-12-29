import json,re,os,glob,zipfile,collections,unicodedata
from PIL import Image
RP='/root/sites/bateugabarito'
FORA={2025:{16,19,20,33,34,35,36,37,38,39,46,53,59},2026:{2,3,57,58,59,60,61,65},2027:{27,28,29,35,42,61}}
D={2025:[(7,'Geografia'),(14,'Física'),(21,'Inglês'),(22,'Filosofia'),(23,'História'),(24,'Sociologia'),(31,'História'),(32,'Sociologia'),(46,'Português'),(58,'Matemática'),(65,'Química'),(72,'Biologia')],
2026:[(7,'Inglês'),(14,'Física'),(21,'Geografia'),(25,'Sociologia'),(27,'Filosofia'),(34,'História'),(41,'Biologia'),(53,'Matemática'),(65,'Português'),(72,'Química')],
2027:[(7,'História'),(14,'Química'),(26,'Matemática'),(38,'Português'),(41,'Sociologia'),(48,'Biologia'),(55,'Geografia'),(62,'Inglês'),(69,'Física'),(72,'Filosofia')]}
A=dict(Geografia='Ciências Humanas',História='Ciências Humanas',Filosofia='Ciências Humanas',Sociologia='Ciências Humanas',Física='Ciências da Natureza',Química='Ciências da Natureza',Biologia='Ciências da Natureza',Inglês='Linguagens',Português='Linguagens',Matemática='Matemática')
CAD={2025:'Q e Z',2026:'Q e X',2027:'Q e Y'};tot=0
def lim(t):
    t=unicodedata.normalize('NFKC',t).replace('\u00ad\n','').replace('\u00ad','');t=re.sub(r'(\w)-\n(?=[a-zà-ú])',r'\1',t)
    return re.sub(r'\s+',' ',re.sub(r'[\[\]()*]|\W{4,}',' ',re.sub(r'[\ue000-\uf8ff\ufffd]','',t))).strip()[:1500]
def img(src,dest):
    global tot
    im=Image.open(src).convert('RGB')
    if dest.endswith('/72-0.webp'): im=im.crop((0,0,im.width,CORTE[dest]))
    if im.width>1000: im=im.resize((1000,round(im.height*1000/im.width)),Image.LANCZOS)
    p=f'{RP}/{dest}';os.makedirs(os.path.dirname(p),exist_ok=True);im.save(p,quality=62,method=6);tot+=os.path.getsize(p);return dest
CORTE={}
for a in (2025,2026,2027):
    im=Image.open(f't/unicamp-{a}/72.png').convert('L');w,h=im.size;px=im.load();fim=h
    # a palavra RASCUNHO é cinza grande no fim: sem pixel preto; corta depois do último preto
    ult=max(y for y in range(h) if min(px[x,y] for x in range(0,w,1))<90);CORTE[f'img/unicamp/{a}/72-0.webp']=min(h,ult+10);print(a,h,ult)
L=[]
for q in json.load(open('t/t.json')):
    a,n=q['ano'],q['num']
    if n in FORA[a]: continue
    assert q['c'] in 'ABCD'
    d=next(x for m,x in D[a] if n<=m);pt=[]
    for i in q['com']:
        dst=f'img/unicamp/{a}/c{i}.webp'
        if not os.path.exists(f'{RP}/{dst}') or 1: img(f't/unicamp-{a}/c{i}.png',dst)
        pt.append(f'![Texto comum]({dst})')
    pt.append(f"![Texto da imagem: {lim(q['txt'])}]({img(f't/unicamp-{a}/{n}.png',f'img/unicamp/{a}/{n}-0.webp')})")
    L.append(dict(id=f'UNICAMP-{a}-{n}',ano=a,num=n,area=A[d],disc=d,ctx='\n\n'.join(pt),intro='',alts=[dict(l=z,t=f'Alternativa {z}',img=None) for z in 'ABCD'],c=q['c'],fonte=f'UNICAMP {a}, 1ª fase, prova {CAD[a]}, questão {n}',tipo='multipla'))
f=RP+'/dados/unicamp/indice.json';ix=json.load(open(f));antes=list(ix['ids'][:643])
for k,z in dict(ids='',areas='—',discs='—',anoQ=0).items(): ix[k]=ix[k][:643]+[z]*57
for q in L: ix['ids'].append(q['id']);ix['areas'].append(q['area']);ix['discs'].append(q['disc']);ix['anoQ'].append(q['ano'])
ix['total']=len(ix['ids']);ix['anos']=sorted({x for x in ix['anoQ'] if x});ix['questoes']=sum(1 for x in ix['ids'] if x)
assert ix['ids'][:643]==antes and len({len(ix[k]) for k in('ids','areas','discs','anoQ')})==1
json.dump(ix,open(f,'w'),ensure_ascii=False,separators=(',',':'))
Z=zipfile.ZipFile('unicamp.zip','w',zipfile.ZIP_DEFLATED)
for g in sorted(glob.glob('old/*.json')): Z.write(g,os.path.basename(g))
for p in range(0,len(L),100): Z.writestr(f'unicamp-parte-{p//100+8:03d}.json',json.dumps(L[p:p+100],ensure_ascii=False,separators=(',',':')))
Z.close();print(len(L),ix['questoes'],ix['total'],collections.Counter(q['disc'] for q in L),collections.Counter(q['c'] for q in L),'MB',tot/1e6)
