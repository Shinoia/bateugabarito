import sys,re,os,json,glob,collections,shutil
import pymupdf,monta
from fluxo import *
NM={'MATEM':'Matemática','BIOLO':'Biologia','FISIC':'Física','QUIMI':'Química','HISTO':'História','GEOGR':'Geografia','FILOS':'Filosofia','SOCIO':'Sociologia','ARTE':'Arte','PORTU':'Português','INGLE':'Inglês','ESPAN':'Espanhol'}
monta.N2['Arte']='Linguagens'
def acha(t):
    t=re.sub(r'\(.*','',na(t)).strip()
    if t.startswith('LINGUA ESTRANGEIRA MODERNA'):t=t[-10:].replace('–','').strip().split()[-1]
    if t.startswith('LINGUA ESTRANGEIRA'):return 'LE'
    if t.startswith('LINGUA PORTUGUESA'):return 'Português'
    for k,v in NM.items():
        if t.startswith(k) and len(t.split())==1:return v
def corta(f,tipo):
    d=pymupdf.open(f);H=[]
    for pn,p in enumerate(d):
        if pn<2:continue
        for b in p.get_text('dict')['blocks']:
            for l in b.get('lines',[]):
                t=''.join(s['text'] for s in l['spans']).strip()
                if re.match(r'^[A-ZÇÃÊÉÍÓÁÚ\s–\-]{4,45}(\s*\(\d+ quest.*)?$',t) and l['spans'][0]['size']>9 and l['bbox'][0]<120:
                    x=acha(t)
                    if x and x not in [h[0] for h in H if h[0]!='LE']:H.append((x,pn,l['bbox'][1]))
    H.sort(key=lambda h:h[1:]);fim=len(d)-1
    for pn in range(H[-1][1],len(d)):
        if re.search('RASCUNHO|Rascunho|FORMUL',d[pn].get_text()) and pn>H[-1][1]:fim=pn-1;break
    o=[]
    for i,(x,pn,y) in enumerate(H):
        p2,y2=(H[i+1][1],H[i+1][2]) if i+1<len(H) else (fim,9999)
        if y2<130:p2-=1;y2=9999
        n=pymupdf.open();n.insert_pdf(d,from_page=pn,to_page=p2)
        if y>130:n[0].add_redact_annot(R(0,0,n[0].rect.width,y-2));n[0].apply_redactions()
        if y2<9999:g=n[len(n)-1];g.add_redact_annot(R(0,y2-2,g.rect.width,g.rect.height));g.apply_redactions()
        o.append((x,n))
    return o
def gabs():
    G={}
    for f in sorted(glob.glob('n3/udesc-*gab*.pdf')):
        a=f[9:13]
        for p in pymupdf.open(f):
            t=p.get_text()
            if a=='2026':
                z=[x.strip() for x in t.split('\n') if x.strip()];tur='matutino';seen={}
                ps=[(int(z[i]),z[i+1]) for i in range(len(z)-1) if re.fullmatch(r'\d\d?',z[i]) and re.fullmatch('[A-E]|Anulada',z[i+1])]
                k=[i for i,(n,_) in enumerate(ps) if n==1][1]
                for tu,q in(('matutino',ps[:k]),('vespertino',ps[k:])):
                    for n,v in q:G.setdefault((a,tu,n),[]).append(v)
            else:
                PT=[('matutino',t.split('Vespertino')[0]),('vespertino',t.split('Vespertino')[1])] if 'Matutino' in t and 'Vespertino' in t else [('matutino' if re.search('Matutino|Manhã',t) else 'vespertino',t)]
                for tu,t in PT:
                  for n,v in re.findall(r'(\d+)ª\s*Questão\s*\((\w|[Aa]nulada|\*+)\s*\)',t)+re.findall(r'(?m)^\s*(\d\d)\.?\s*[-–]?\s*\n?\s*([A-E]\b|\*+|[Aa]nulada|ANULADA|X)',t):G.setdefault((a,tu,int(n)),[]).append(v)
    U={}
    for f in sorted(glob.glob('n3/unicentro-202[2-6]*gab*.pdf')):
        a=f[13:17];z=[x.strip() for p in pymupdf.open(f) for x in p.get_text().split('\n') if x.strip()]
        i=max(k for k,x in enumerate(z) if 'GABARITO DEFINITIVO' in x) if any('GABARITO DEFINITIVO' in x for x in z) else 0
        z=z[i+1:];fila=[];nums=[];vals=[]
        def fecha():
            if not fila or not nums:return
            assert len(nums)==len(vals),(f,fila,nums,vals)
            # blocos que recomeçam em 1
            B=[];
            for n in nums:
                if n==1:B.append([])
                B[-1].append(n)
            assert len(B)==len(fila),(f,fila,B);k=0
            for d,b in zip(fila,B):
                for n in b:U[(a,d,n)]=vals[k];k+=1
        for x in z:
            d=acha(x) if re.fullmatch(r'[A-ZÇÃÊÉÍÓÁÚ\s–\-]{4,45}',x) and x!='ANULADA' else None
            if d:
                if nums:fecha();fila=[];nums=[];vals=[]
                fila.append(d)
            elif re.fullmatch(r'\d\d?',x):nums.append(int(x))
            elif re.fullmatch(r'[A-E]\*{0,2}|(?i:anulad[ao])\*{0,2}',x):vals.append(x)
        fecha()
    return G,U
if __name__=='__main__':
    tipo=sys.argv[1];pad=sys.argv[2] if len(sys.argv)>2 else '';OUT='s_'+tipo
    if not pad:shutil.rmtree(OUT,ignore_errors=True)
    os.makedirs('zz3',exist_ok=True);os.makedirs(OUT+'/p',exist_ok=True)
    G,U=gabs()
    for f in sorted(glob.glob('n3/udesc-*prova*.pdf' if tipo=='udesc' else 'n3/unicentro-202[2-6]*prova.pdf')):
        if pad not in f:continue
        a=re.search(r'\d{4}',f)[0];tu='matutino' if 'matu' in f else 'vespertino'
        for x,n in corta(f,tipo):
            if x=='LE' or tipo=='udesc' and x=='Português':continue
            nome=f'{"udesc" if tipo=="udesc" else "unicentro"}-{a}-{na(x).lower()}';p=f'zz3/{nome}.pdf';n.save(p)
            monta.FIXO[nome]=[(99,x)]
            if not len(Doc(p,tipo).L):print('vazio',nome);continue
            qs,av=monta.faz(p,tipo,nome,OUT,0)
            for q in qs:
                v=G.get((a,tu,q['num'])) if tipo=='udesc' else [U.get((a,x,q['num']))]
                q['c']=v[0][0] if v and len(set(v))==1 and v[0] and re.fullmatch(r'[A-E]\*{0,2}',v[0]) else None
                if x=='Arte':q['disc']='Artes'
            esp=sorted(k[2] for k in U if k[:2]==(a,x)) if tipo=='unic' else []
            N=[q['num'] for q in qs]
            json.dump(dict(q=qs,g={}),open(f'{OUT}/p/{nome}.json','w'),ensure_ascii=False)
            print(nome,'n',len(qs),(N[0],N[-1]) if N else '','faltam',[i for i in esp if i not in N] if esp else [i for i in range(N[0],N[-1]) if i not in N],'toda',sum('toda' in q for q in qs),'com',[(q['num'],len(q['com'])) for q in qs if q['com']],'ruins',[(q['num'],q['fl'],q['c']) for q in qs if q['fl'] or not q['c']])
            for w in av:print('    ',w)
    json.dump({os.path.basename(f)[:-5]:json.load(open(f)) for f in sorted(glob.glob(OUT+'/p/*.json'))},open(OUT+'/t.json','w'),ensure_ascii=False)
