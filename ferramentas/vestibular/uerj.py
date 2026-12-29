import pymupdf,glob,re,sys,os,json,collections,subprocess,unicodedata
from PIL import Image,ImageChops
R=pymupdf.Rect;OUT='s_uerj'
okch=re.compile(r"^[\s!-~\u00a0-\u017f‐‑–—―‘’“”„•…′″ºª°×−\u00ad¿¡]*$")
def lin(p):
    L=[]
    for b in p.get_text('dict',flags=pymupdf.TEXTFLAGS_DICT&~pymupdf.TEXT_PRESERVE_LIGATURES)['blocks']:
        if b['type']:continue
        for l in b['lines']:
            t=''.join(s['text'] for s in l['spans']).replace('\t',' ')
            if t.strip():L.append(dict(b=R(l['bbox']),t=t,s=[s for s in l['spans'] if s['text'].strip()]))
    return L
def corta(p,box,dpi=130):
    pm=p.get_pixmap(clip=box&p.rect,dpi=dpi);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
    bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda v:255 if v>30 else 0).getbbox()
    if not bb:return None
    return im.crop((max(0,bb[0]-8),max(0,bb[1]-6),min(im.width,bb[2]+8),min(im.height,bb[3]+6)))
def gab(f):
    d=pymupdf.open(f);W=[]
    for p in d:
        for b in p.get_text('dict')['blocks']:
            if b['type']:continue
            for l in b['lines']:
                for s in l['spans']:
                    for m in re.finditer(r'\S+',s['text']):
                        w=(s['bbox'][2]-s['bbox'][0])/max(1,len(s['text']));x=s['bbox'][0]+w*m.start()
                        W.append((x,(s['bbox'][1]+s['bbox'][3])/2,m[0],x+w*len(m[0])))
        break
    lg=[(x,y,{'E':'esp','F':'fra','I':'ing'}[t[0].upper()]) for x,y,t,_ in W if re.match(r'(?i)(ESPANHOL|FRANC|INGL)',unicodedata.normalize('NFD',t).encode('ascii','ignore').decode())]
    N=[(x,y,int(t),x1) for x,y,t,x1 in W if re.fullmatch(r'\d{1,2}',t) and 1<=int(t)<=60]
    A=[(x,y,t.upper(),x1) for x,y,t,x1 in W if re.fullmatch(r'[A-D]|(?i:ANU\w*)|\*',t)]
    # letra à direita (lista) ou embaixo (tabela)
    dire=sum(any(abs(a[1]-n[1])<5 and 0<a[0]-n[3]<60 for a in A) for n in N);emb=sum(any(8<a[1]-n[1]<32 and abs((a[0]+a[3])/2-(n[0]+n[3])/2)<9 for a in A) for n in N)
    g={};modo='d' if dire>emb else 'b'
    for n in N:
        c=[a for a in A if (abs(a[1]-n[1])<5 and 0<a[0]-n[3]<60 if modo=='d' else 6<a[1]-n[1]<34 and abs((a[0]+a[3])/2-(n[0]+n[3])/2)<16)]
        if not c:continue
        a=min(c,key=lambda a:abs(a[0]-n[3])+abs(a[1]-n[1]));v=a[2] if a[2] in 'ABCD' else 'X';g.setdefault(n[2],[]).append((n[0],n[1],v))
    out={}
    for k,v in g.items():
        if len(v)==1:out[str(k)]=v[0][2]
        else:
            for x,y,c in v:
                if modo=='d':
                    z=[q for q in lg if q[1]<y and abs(q[0]-x)<90];o=max(z,key=lambda q:q[1]) if z else None
                else:
                    z=[q for q in lg if 0<y-q[1]<60];
                    # cabeçalho do bloco: o mais à direita que começa antes do número
                    z2=[q for q in z if q[0]<=x+12];o=max(z2,key=lambda q:q[0]) if z2 else None
                if o:out[f'{k}-{o[2]}']=c
    return out,len(N),len(A),modo
MAT=re.compile(r'(?i)sublinhad|destacad|grifad|negrito|em it[áa]lico|ressaltad')
FIG=re.compile(r'(?i)\b(gr[áa]fico|figura|imagem|tabela|mapa|charge|quadrinh|tirinha|cartaz|esquema|fotografia|diagrama|estrutura|f[óo]rmula|equa[çc][ãa]o|ilustra)')
def prova(f):
    nome=os.path.basename(f)[:-10];d=pymupdf.open(f);G,nn,na,md=gab(f.replace('prova.pdf','gabarito.pdf'))
    os.makedirs(f'{OUT}/img/{nome}',exist_ok=True)
    c0=' '.join(d[0].get_text().split());m=re.search(r'números (\d\d) a (\d\d) estão relacionadas com o texto base',c0);base=(int(m[1]),int(m[2])) if m else None
    qs=[];shared=[];area=None;vist=collections.Counter();lingua=None;dsa='';basecap=[]
    for pn,p in enumerate(d):
        if pn==0:continue
        H,W=p.rect.height,p.rect.width;L=[l for l in lin(p)];
        cab=[l for l in L if l['b'].y0<48 or l['b'].y1>H-26];tc=' '.join(l['t'] for l in cab).strip();corpo=[l for l in L if l not in cab]
        tl=unicodedata.normalize('NFD',tc+' '+' '.join(l['t'] for l in corpo[:4])).encode('ascii','ignore').decode().upper()
        PE=min([l['b'].y0-3 for l in L if l['b'].y0>H*.85 and re.search(r'(?i)vestibular\s+estadual|exame de qualifica',l['t'])]+[H-28])
        ds=next((x for x in ('LINGUA PORTUGUESA','ESPANHOL','FRANCES','INGLES','BIOLOGIA','FISICA','QUIMICA','GEOGRAFIA','HISTORIA') if x in unicodedata.normalize('NFD',tc).encode('ascii','ignore').decode().upper()),'')
        corpo=[l for l in corpo if l['b'].y0<PE]
        ar='Texto Base' if 'TEXTO BASE' in tc.upper() else 'Linguagens' if 'LINGUAGENS' in tl else 'Matemática' if 'MATEMATICA' in unicodedata.normalize('NFD',tc).encode('ascii','ignore').decode().upper() else 'Ciências da Natureza' if 'NATUREZA' in tc.upper() else 'Ciências Humanas' if 'HUMANAS' in tc.upper() else None
        mk=[]
        for l in corpo:
            z=max((s['size'] for s in l['s']),default=0)
            if z>28 and re.fullmatch(r'\s*\d\d\s*',l['t']):
                y=min([q['b'].y0 for q in corpo if q['t'].strip().upper()=='QUESTÃO' and abs(q['b'].x0-l['b'].x0)<40 and 0<=l['b'].y0-q['b'].y0+2<22]+[l['b'].y0]);mk.append((y,int(l['t']),l['b']))
        mk.sort()
        ar={'BIOLOGIA':'Biologia','FISICA':'Física','QUIMICA':'Química','GEOGRAFIA':'Geografia','HISTORIA':'História'}.get(ds,'Linguagens' if ds else ar)
        if ar:
            if ar!=area:shared=[];area=ar
            if ds!=dsa:shared=[s for s in shared if s['q'] is None];dsa=ds
        txt=' '.join(l['t'] for l in corpo)
        if not mk and re.search(r'(?i)rascunho|tabela peri[óo]dica|classifica[çc][ãa]o peri[óo]dica|cart[ãa]o|reda[çc][ãa]o',txt[:300]) and len(txt)<900:continue
        tx=[l for l in corpo if l['s'][0]['size']<28 and l['t'].strip().upper()!='QUESTÃO']
        larg=(min([l['b'].x0 for l in tx if l['b'].x0>40] or [40]),W-20)
        def comp(y0,y1,q1):
            """bloco comum entre y0 e y1"""
            nonlocal shared
            box=R(20,y0,W-15,y1);t=[l for l in tx if y0-1<=(l['b'].y0+l['b'].y1)/2<y1]
            im=[R(i['bbox'])&box for i in p.get_image_info() if (R(i['bbox'])&box).get_area()>900]
            dr=[R(g['rect'])&box for g in p.get_drawings() if (R(g['rect'])&box).height>12 and (R(g['rect'])&box).width>12]
            tt=' '.join(l['t'].strip() for l in sorted(t,key=lambda l:(round(l['b'].y0/4),l['b'].x0)))
            if len(tt)<12 and not im and not dr:return
            if re.fullmatch(r'[\W\d]*(LÍNGUA ESTRANGEIRA|INGLÊS|FRANCÊS|ESPANHOL|LINGUAGENS|MATEMÁTICA|CIÊNCIAS.*)?',tt.strip().upper()):return
            c=corta(p,box)
            if c is None or c.height<14:return
            m=re.search(r'(?i)QUEST[ÕO]ES (?:DE N[ÚU]MEROS )?((?:\d\d(?:, | E | A )?)+)',tt)
            fx=None
            if m:
                n=[int(x) for x in re.findall(r'\d\d',m[1])];fx=set(range(n[0],n[-1]+1)) if re.search(r'(?i) a ',m[1]) else set(n)
            nm=f'img/{nome}/c{pn+1}-{int(y0)}.png';c.save(f'{OUT}/{nm}')
            shared.append(dict(img=nm,txt=tt,fx=fx,pg=pn,q=None));
        fim0=H-28
        if mk and mk[0][0]>75:
            ant=[s for s in shared if s['q'] is None]
            if not ant or ant[-1]['pg']<pn-1:shared=[s for s in shared if s['fx']]
            elif any(s['q'] is not None for s in shared):shared=[s for s in shared if s['q'] is None or s['fx']]
            comp(48,mk[0][0]-3,None)
        elif not mk:
            if any(s['q'] is not None for s in shared):shared=[s for s in shared if s['q'] is None]
            comp(48,PE,None)
        for i,(y,n,nb) in enumerate(mk):
            lim=mk[i+1][0]-3 if i+1<len(mk) else PE
            T=sorted([l for l in tx if y-4<=(l['b'].y0+l['b'].y1)/2<lim],key=lambda l:(round(l['b'].y0/3),l['b'].x0))
            al={}
            for l in T:
                for m in re.finditer(r'(?:^|\s)\(([A-D])\)',l['t']):
                    if m[1] not in al:al[m[1]]=l
            fl=[];fim=lim
            if len(al)==4:
                dl=al['D'];vazD=len(''.join(l['t'] for l in T if l['b'].y0>=dl['b'].y0-2))<8 and area not in('Linguagens',);u=dl['b'].y1
                for l in T:
                    if l['b'].y0>=dl['b'].y0-2 and l['b'].y0-u<9 and l is not dl and not re.match(r'(?i)\s*(utilize|com base|considere|leia)',l['t']):u=max(u,l['b'].y1)
                # figura colada na última alternativa
                for i2 in p.get_image_info():
                    r=R(i2['bbox'])
                    if r.y0<u+6 and r.y1>u and r.y0>y:u=min(lim,max(u,r.y1))
                for g in p.get_drawings():
                    r=R(g['rect'])
                    if r.y0<u+4 and u<r.y1<u+160 and r.y0>y and r.height<250 and r.width>14:u=min(lim,r.y1)
                if area!='Linguagens' and any(u-2<R(g['rect']).y1<u+70 and R(g['rect']).y0>dl['b'].y0-60 and R(g['rect']).height>4 and R(g['rect']).width<300 and R(g['rect']).y1>u+3 for g in p.get_drawings()):vazD=1
                fim=lim if vazD else min(lim,u+5)
            else:fl.append('alternativas %d'%len(al))
            resto=None
            if fim<lim-22:
                tr=' '.join(l['t'] for l in tx if fim-1<=(l['b'].y0+l['b'].y1)/2<lim)
                if area in('Linguagens','Texto Base') or re.search(r'(?i)quest[õo]es',tr):resto=(fim,lim)
                elif len(tr)>3 or any((R(i2['bbox'])&R(20,fim,W-15,lim)).get_area()>400 for i2 in p.get_image_info()):fim=lim
            box=R(nb.x1+2 if nb.x0<W/2 else 20,y-4,W-15,fim);Q=[l for l in T if l['b'].y0<fim]
            mult=vist[n];vist[n]+=1
            ims=[1 for i2 in p.get_image_info() if (R(i2['bbox'])&box).get_area()>300]
            drs=[1 for g in p.get_drawings() if (R(g['rect'])&box).get_area()>1 or ((R(g['rect']).intersects(box)) and R(g['rect']).width>6)]
            corpo_t=[l for l in Q];tam=collections.Counter(round(s['size']) for l in Q for s in l['s'] for _ in s['text']).most_common(1)
            zz=tam[0][0] if tam else 11
            peq=[s['text'] for l in Q for s in l['s'] if s['size']<zz-2.4 and l['b'].x0<W*.4 and re.search(r'\w',s['text']) and len(s['text'].strip())<=4]
            simb=[s for l in Q for s in l['s'] if not okch.match(s['text']) or re.search(r'(?i)symbol|math|euclid|mt.?extra',s['font'])]
            full=' '.join(l['t'].strip() for l in Q)
            img=bool(ims or drs or peq or simb or MAT.search(full) or len(al)!=4)
            q=dict(num=n,vez=mult,pg=pn+1,area=area,ctx='',alts=[],fl=fl,why=[k for k,v in dict(im=ims,dr=drs,pq=peq,sb=simb,mt=MAT.search(full)).items() if v],txt=full)
            ex=area in('Matemática',) or area in('Ciências da Natureza','Física','Química','Biologia','Texto Base') and re.search(r'\d',full)
            cur=sum(1 for a,b in zip(Q,Q[1:]) if '(A)' not in full[:0] and len(a['t'])<34 and b['b'].y0-a['b'].y1>1.5 and not re.search(r'[.:;,?!]\s*$',a['t']) and not re.match(r'\s*\([A-D]',a['t']))
            fr=[1 for g in p.get_drawings() if R(g['rect']).height<2.5 and 3<R(g['rect']).width<60 and box.contains(R(g['rect']).tl)]
            if not img and (ex or cur>=3 or fr):img=True
            if not img:
                pos=[(l,m.start(1)-1,m[1]) for l in Q for m in re.finditer(r'(?:^|(?<=\s))\(([A-D])\)',l['t'])]
                A={k:'' for k in 'ABCD'};E=[];cur=None
                for l in Q:
                    pt=re.split(r'(?:^|\s)\(([A-D])\)',l['t'])
                    if pt[0].strip():
                        if cur:A[cur]+=' '+pt[0].strip()
                        else:E.append((l,pt[0].strip()))
                    for a,b in zip(pt[1::2],pt[2::2]):
                        if not A[a]:cur=a;A[a]=b.strip()
                s='';ant=None
                for l,t in E:
                    if ant is not None:
                        gap=l['b'].y0-ant['b'].y1
                        s+='\n\n' if gap>2.2 else ('' if s.endswith('\u00ad') else ' ')
                        if s.endswith('\u00ad'):s=s[:-1]
                    s+=t;ant=l
                lim2=lambda t:re.sub(r'\s+([.,;:?!])(?=\s|$)',r'\1',re.sub(r'[ ]+',' ',re.sub(r'(\w)[\u00ad](?:\s+)?(?=[a-zà-ú])',r'\1',t).replace('\u00ad','-'))).strip()
                q['ctx']=lim2(s);q['alts']=[dict(l=k,t=lim2(A[k]),img=None) for k in 'ABCD']
                if any(not a['t'] for a in q['alts']) or len(q['ctx'])<15:img=True;q['why'].append('vazio')
            if img:
                c=corta(p,box,150)
                if c is None:q['fl'].append('sem imagem')
                else:
                    nm=f'img/{nome}/{n}{"-%d"%mult if mult else ""}-toda.png';c.save(f'{OUT}/{nm}');q['ctx']=f'![]({nm})';q['toda']=1
                    q['alts']=[dict(l=k,t=f'Alternativa {k}',img=None) for k in 'ABCD']
            # textos comuns
            uso=[]
            for s in shared:
                if s['fx']:
                    if n in s['fx']:uso.append(s)
                elif not s.get('fora'):uso.append(s);s['q']=n
            q['com']=[(s['img'],s['txt']) for s in uso];qs.append(q)
            if resto:
                n0=len(shared);antes=list(shared);comp(*resto,n)
                if len(shared)>n0:
                    novo=shared[-1]
                    if not novo['fx']:shared=[s for s in antes if s['fx'] or s['q'] is None]+[novo]
    # texto base: vale para as questões 1..N
    return nome,qs,G,(nn,na,md),base
if __name__=='__main__':
    import shutil;shutil.rmtree(OUT,ignore_errors=True);T={}
    for f in sorted(glob.glob('z/uerj-*-prova.pdf')):
        if len(sys.argv)>1 and sys.argv[1] not in f:continue
        nome,qs,G,inf,base=prova(f);T[nome]=dict(q=qs,g=G,base=base)
        print(nome,'q',len(qs),'gab',len(G),inf,'toda',sum('toda' in q for q in qs),'sem com',sum(not q['com'] for q in qs),collections.Counter(q['area'] for q in qs),[(q['num'],q['fl']) for q in qs if q['fl']])
    json.dump(T,open(OUT+'/t.json','w'),ensure_ascii=False)
