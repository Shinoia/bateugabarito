"""Concursos nacionais: Cebraspe (certo/errado) e Cesgranrio (A a E). Uso: python3 nac.py [filtro]"""
import pymupdf,re,os,json,sys,subprocess,shutil,collections
sys.path.insert(0,'/home/claude/novas');from conv import ruimchr,simples,une
R=pymupdf.Rect;OUT='saida';TIPO=['ce'];MARCA=[False];INI=[1]
RUIM=re.compile(ruimchr.pattern.replace('^','^§$|{}µ√°•➢✓○∙∪',1) if False else ruimchr.pattern)
def fontesimb(d):
    C=collections.defaultdict(list)
    for p in d:
        for b in p.get_text('dict')['blocks']:
            for l in b.get('lines',[]):
                for z in l['spans']:
                    if z['text'].strip(): C[z['font']].append(z['text'].strip())
    lixo={f for f,v in C.items() if any(re.search(r'[\x01-\x08\x0b\x0e-\x1f]',t) for t in v)}
    return lixo|{f for f,v in C.items() if f.startswith('TT') and max(map(len,v))<=3 and not all(re.fullmatch(r'[\d.,;:()º°ª/\-–—•“” ]+|[aeo]|os|as',t) for t in v)}
SIMB=[set()]
def linhas(pg,tipo):
    W,H=pg.rect.width,pg.rect.height;fr=[]
    for b in pg.get_text('dict',flags=pymupdf.TEXTFLAGS_DICT&~pymupdf.TEXT_PRESERVE_LIGATURES)['blocks']:
        if b['type']: continue
        for l in b['lines']:
            t=''.join(s['text'] for s in l['spans'])
            if not t.strip(): continue
            if abs(l['dir'][0])<.9: continue
            b0=l['bbox']
            if b0[1]<{'ce':43,'cg':68,'ia':38}[tipo] or b0[1]>{'ce':806,'cg':780,'ia':796}[tipo]: continue
            sp=[]
            for s in l['spans']:
                if sp and sp[-1][3] and s['bbox'][0]-sp[-1][3][2]>1.3 and not sp[-1][0].endswith(' ') and not s['text'].startswith(' '): sp[-1][0]+=' '
                x=simples(s['text']).replace('\u00ad','-').replace('\t',' ').replace('\xa0',' ').replace('ﬁ ','fi').replace('ﬂ ','fl').replace('ﬁ','fi').replace('ﬂ','fl')
                if x.strip() in('o','a') and s['size']<max(z['size'] for z in l['spans'])*.8: x=x.replace('o','º').replace('a','ª')
                if s['font'] in SIMB[0] and x.strip(): x=x+'§§'
                sp.append([x,bool(re.search('Bold',s['font']) or s['flags']&16),s['size'],s['bbox'],bool(s['flags']&8 or re.search('Cour|Mono|Consol',s['font']))])
            fr.append({'b':list(b0),'sp':sp})
    cols=[[],[]];M=W/2
    larga=[f for f in fr if f['b'][0]<M-60 and f['b'][2]>M+25 and len(''.join(s[0] for s in f['sp']).strip())>45]
    y0,y1=(min(f['b'][1] for f in larga)-1,max(f['b'][3] for f in larga)+16) if len(larga)>=3 else (1,0)
    pg.larg=(y0,y1)
    for f in fr: cols[0 if f['b'][0]<M-2 or y0<=f['b'][1]<=y1 else 1].append(f)
    out=[]
    for c,F in enumerate(cols):
        F.sort(key=lambda f:(f['b'][1]+f['b'][3])/2);L=[]
        for f in F:
            ym=(f['b'][1]+f['b'][3])/2
            if L and abs(L[-1]['ym']-ym)<2.6: L[-1]['f'].append(f)
            else: L.append({'ym':ym,'f':[f]})
        for l in L:
            l['f'].sort(key=lambda f:f['b'][0]);sp=[]
            for f in l['f']:
                if sp and not sp[-1][0].endswith(' '): sp.append([' ',sp[-1][1],0,None,sp[-1][4]])
                sp+=[s[:] for s in f['sp']]
            l['b']=[min(f['b'][0] for f in l['f']),min(f['b'][1] for f in l['f']),max(f['b'][2] for f in l['f']),max(f['b'][3] for f in l['f'])]
            l['sp']=sp;l['t']=re.sub(r'\s+',' ',''.join(s[0] for s in sp)).strip();l['c']=c;l['x0']=min(s[3][0] for s in sp if s[3] and s[0].strip());l['x1']=max(s[3][2] for s in sp if s[3] and s[0].strip())
            l['gaps']=sum(1 for a,b in zip(l['f'],l['f'][1:]) if b['b'][0]-a['b'][2]>14)
            out.append(l)
    return out,len(larga)
def comfig(pg,pn,L):
    W=pg.rect.width;out=[]
    for l in L: l['p']=pn
    y0,y1=pg.larg
    F=[]
    for r in une(figs(pg,0,W,50,pg.rect.height-45),3):
        if r.height<24 and r.width<120 or r.width<24:
            if any(R(i['bbox']).intersects(r) and R(i['bbox']).width>5 for i in pg.get_image_info()):
                for l in L:
                    if l['b'][1]<r.y1-1 and l['b'][3]>r.y0+1 and l['x0']-10<=r.x0 and r.x1<=max(l['x1']+45,W/2 if l['x1']<W/2 else W): l['pq']=1
        if r.width<24 or r.height<14 or r.width>W*.8 and r.height<30: continue
        if pg.rect.height-r.y1<90 and r.x0>470 and 30<r.width<90 and r.height<60: continue   # seta Continua
        dn=[l for l in L if r.y0-3<=l['ym']<=r.y1+3 and l['x0']>=r.x0-6 and l['x1']<=r.x1+6 and not (l['ym']-r.y0<7 and len(l['t'])>15 and l['x0']<W*.2)]
        if r.height<40 and any(re.match(r'Quest.{1,3}es de \d',l['t']) and R(l['b']).intersects(r) for l in L): continue
        if r.height<24 and dn: continue
        dn.sort(key=lambda l:l['ym'])
        while dn and dn[0]['ym']-r.y0<16 and r.height>60 and min(abs(dn[0]['x0']-z) for z in(W*.075,W*.51))<34 and len(dn[0]['t'])>3 and dn[0]['x1']<r.x1:
            z=dn[0]['b'];pm=pg.get_pixmap(clip=R(r.x0,z[1]+2,r.x1,z[3]-1),dpi=72,colorspace='gray');esc=0
            for yy in range(pm.height):
                for xx in range(pm.width):
                    if pm.samples[yy*pm.stride+xx]<120 and not(z[0]-2<=pm.x+xx<=z[2]+2): esc+=1
            if esc>pm.width*1.5: break
            dn.pop(0);r=R(r.x0,z[3]+1,r.x1,r.y1)
        F.append((r,dn))
    for r,dn in F:
        # rótulos encostados
        for l in L:
            if l in dn: continue
            if len(l['t'])<=25 and l['x1']-l['x0']<100 and l['x0']<r.x1+12 and l['x1']>r.x0-12 and l['b'][1]<r.y1+8 and l['b'][3]>r.y0-8 and not re.match(r'\d{1,3}$|\([A-E]\)|.{6,}[a-zà-ú)]\.$',l['t']): dn.append(l);r|=R(l['b'])
        for l in dn:
            if l in L: L.remove(l)
        c=0 if r.x0<W/2-2 or y0<=r.y0<=y1 else 1
        L.append({'fig':1,'t':'','sp':[],'b':[r.x0,r.y0,r.x1,r.y1],'x0':r.x0,'x1':r.x1,'ym':r.y0+2,'c':c,'p':pn,'gaps':0,'ft':' '.join(l['t'] for l in dn)})
    L.sort(key=lambda l:(l['c'],l['ym']));return L
def rico(l,neg=True):
    r=''
    for s in l['sp']:
        t=s[0]
        if neg and s[1] and re.search(r'\w',t): t=re.sub(r'^(\s*)(.*?)(\s*)$',r'\1**\2**\3',t)
        r+=t
    return re.sub(r'\s+',' ',r.replace('****','').replace('** **',' ')).strip()
def texto(L,neg=False):
    """linhas -> texto com parágrafos"""
    L=[l for l in L if not l.get('fig')]
    if not L: return ''
    tx='';a=None
    dirs={c:max(l['x1'] for l in L if l['c']==c) for c in {l['c'] for l in L}};esq={c:collections.Counter(round(l['x0']) for l in L if l['c']==c).most_common(1)[0][0] for c in dirs}
    gs=sorted(b['b'][1]-a['b'][3] for a,b in zip(L,L[1:]) if a['c']==b['c'] and a['p']==b['p']);md=gs[len(gs)//2] if gs else 0
    for l in L:
        t=rico(l,neg)
        if a is not None:
            salto=l['c']!=a['c'] or l['p']!=a['p'];gap=l['b'][1]-a['b'][3]
            curta=a['x1']<dirs[a['c']]-32
            novo=(not salto and gap>max(5.5,md+3.5)) or (l['x0']>esq[l['c']]+9 and (a['x0']<=esq[a['c']]+5) and curta or l['x0']>esq[l['c']]+18 and a['x1']>dirs[a['c']]-3 and a['x0']<=esq[a['c']]+5 and re.search(r'[.:;!?”"]$',a['t'])) or re.match(r'(I+V?\b|[ivx]+\)|_{4,})',t) and curta or bool(re.match(r'•|\[\d+\]',t))
            sep='\n\n' if novo else '\n' if curta else ' '
            if sep==' ' and re.search(r"[\w']-\**$",tx) and re.match(r"\**-?[\wÀ-ú']",t):
                sep=''
                if TIPO[0]=='cg' and re.match(r'\**-',t): t=re.sub(r'^(\**)-',r'\1',t)          # Cesgranrio repete o hífen verdadeiro
                elif TIPO[0]=='cg': tx=re.sub(r'-(\**)$',r'\1',tx)
            tx+=sep
        tx+=t;a=l
    return re.sub(r'\*\*\*\*','',re.sub(r'\n{3,}','\n\n',tx)).strip()
def figs(pg,x0,x1,y0,y1):
    out=[]
    for i in pg.get_image_info():
        r=R(i['bbox'])
        if r.width>12 and r.height>10 and r.height<pg.rect.height*.6 and r.x0>=x0-8 and r.x1<=x1+8 and r.y0<y1-2 and r.y1>y0+2: out.append(r)
    dr=[]
    for g in pg.get_drawings():
        r=R(g['rect'])
        if g.get('fill') and min(g['fill'])>.97 and not g.get('color'): continue
        if r.x0>=x0-8 and r.x1<=x1+8 and r.y0>=y0-2 and r.y1<=y1+2 and not (r.width<3 and r.height>250): dr.append(R(r.x0,r.y0,max(r.x1,r.x0+.5),max(r.y1,r.y0+.5)))
    dr=[r for r in une(dr,4) if (r.width>14 and r.height>8)] if dr else []
    return out+dr
from PIL import Image,ImageChops
def recorte(d,partes,nome):
    I=[]
    for pn,r in partes:
        pm=d[pn].get_pixmap(clip=R(r)&d[pn].rect,dpi=165);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
        if MARCA[0]:
            import numpy as np
            a=np.array(im);z=a.astype(int);k=(abs(z[...,0]-z[...,1])<3)&(abs(z[...,1]-z[...,2])<3)&(z[...,0]>163)&(z[...,0]<180);a[k]=255;im=Image.fromarray(a)
        bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda v:255 if v>40 else 0).getbbox()
        if bb and bb[3]-bb[1]>10: I.append(im.crop((max(0,bb[0]-8),max(0,bb[1]-6),min(im.width,bb[2]+8),min(im.height,bb[3]+8))))
    if not I: return None
    C=Image.new('RGB',(max(i.width for i in I),sum(i.height for i in I)),'white');y=0
    for i in I: C.paste(i,(0,y));y+=i.height
    os.makedirs(os.path.dirname(f'{OUT}/{nome}'),exist_ok=True);C.save(f'{OUT}/{nome}');return nome
def fins(T):
    for a in T:
        ys=[y for b in T if b['p']==a['p'] and b['c']==a['c'] and b['ym']>a['ym']+7 for y in ([b['b'][1]] if b.get('fig') else [z[3][1] for z in b['sp'] if z[3] and z[0].strip() and 6<z[3][3]-z[3][1]<17]) if y>a['ym']]
        if ys: a['fim']=max(min(ys),a['ym']+3)
def caixas(d,L,lim):
    """retângulos (página, caixa) que cobrem as linhas; lim=(xesq,xdir) por coluna"""
    P=collections.OrderedDict()
    for l in L: P.setdefault((l['p'],l['c']),[]).append(l)
    return [(p,[min(lim[c][0],min(l['x0'] for l in x)-6),min(l['b'][1] for l in x)-(3 if d[0].rect.width<595.1 else .5),max(lim[c][1],max(l['x1'] for l in x)+6),min(max(l['b'][3] for l in x)+3,max(x,key=lambda l:l['ym'] if not l.get('fig') else l['b'][3]).get('fim',9999) if not x[-1].get('fig') else 9999)]) for (p,c),x in P.items()]
def estranho(d,L,lim):
    m=['figura'] if any(l.get('fig') for l in L) else []
    L=[l for l in L if not l.get('fig')]
    if not L: return m
    if any(l.get('pq') for l in L): m.append('fórmula')
    if any(ruimchr.search(l['t']) for l in L): m.append('símbolo')
    tam=[max(s[2] for s in l['sp'] if s[0].strip()) for l in L];base=collections.Counter(round(x) for x in tam).most_common(1)[0][0] if tam else 10
    for l in L:
        for s in l['sp']:
            if s[2] and s[2]<base*.78 and s[0].strip() and len(s[0].strip())<=5 and max(x[2] for x in l['sp'])>base*.9 and re.search(r'\w',s[0]) and s[0].strip() not in('o','a','os','as','th','st','nd','rd','ª','º'): m.append('expoente')
        if len(l['t'])<=5 and round(max(s[2] for s in l['sp']))<base*.85: m.append('fração')
        if l['gaps']>=2 and re.search(r'\d',l['t']): m.append('tabela')
    if sum(all(x[4] for x in l['sp'] if x[0].strip()) for l in L)>=2: m.append('código')
    # linhas de alturas quase iguais: conta empilhada
    for a,b in zip(L,L[1:]):
        if a['p']==b['p'] and a['c']==b['c'] and b['b'][1]<a['b'][3]-4: m.append('empilhado')
    return sorted(set(m))
def codigo(L):
    L=[l for l in L if not l.get('fig')]
    c=[l for l in L[:-1] if len(l['t'])<34]
    return len(c)>=4 and len(c)>len(L)*.4
# ---------------------------------------------------------------- Cebraspe
def cebraspe(nome):
    d=pymupdf.open(f'pdf/{nome}.pdf');T=[];SIMB[0]=fontesimb(d)
    for pn,pg in enumerate(d):
        L,larga=linhas(pg,'ce')
        L=comfig(pg,pn,L)
        if larga: print('  ATENÇÃO página larga',nome,pn+1,larga,'')
        if larga and pn>1 and not any(l['c']==1 and not l.get('fig') and l['x1']-l['x0']>200 for l in L):
            for l in L: l['c']=0
            L.sort(key=lambda l:l['ym'])
        T+=L
    fins(T)
    esq={}
    for c in(0,1): esq[c]=min((collections.Counter(round(l['x0']) for l in T if l['c']==c and re.match(r'\d{1,3}\b',l['t'])) or {303:1}).items(),key=lambda z:(-z[1],z[0]))[0]
    W=d[0].rect.width;lim={0:(esq[0]-5,W/2-1),1:(W/2+1,W-20)}
    disc='Conhecimentos Específicos' if not nome.endswith('bas') else 'Conhecimentos Básicos';its=[];grupo={'L':[],'disc':disc};item=None;esper=None;grupos=[]
    instr={p for p in range(3) if re.search(r'LEIA COM ATEN|INSTRUÇÕES ABAIXO',' '.join(l['t'] for l in T if l['p']==p))}
    for i,l in enumerate(T):
        t=l['t']
        if esper is None and l['p'] in instr: continue
        if re.fullmatch(r'(?i)[-–— ]*bloco i+[-–— ]*',t): continue
        if l.get('fig') and esper is None and l['x1']-l['x0']>400 and l['b'][3]-l['b'][1]<90: grupo['L']=[];continue
        if l.get('fig'):
            it=' '.join(k['t'] for k in item['L']) if item else ''
            if item:
                prox=[]
                for k in T[i+1:i+14]:
                    if re.match(str(esper)+r'\b',k['t']) and abs(k['x0']-esq[k['c']])<4: break
                    if not k.get('fig'): prox.append(k)
                cont=prox and abs(prox[0]['x0']-item['ix'])<=5
                cita=re.search(r'(seguinte|a seguir|abaixo|subsequente|que se segue|ilustrad|:$)',it)
                aberto=not re.search(r'[.!?]”?$',it)
                cmd=' '.join(k['t'] for k in prox)
                if prox and not cont and re.match(r'[A-ZÁÉÍÓÚ]',cmd) and len(prox)<12 and re.search(r'(?i)(figura|gráfic|tabela|imagem|diagrama|código|esquema|circuito|quadro|curva)\w*[^.]{0,60}(precedente|anterior|acima|em tela)',cmd): pass
                elif aberto or not prox or cont and not re.search(r'^[A-ZÁÉÍÓÚ].*(precedente|anterior|acima)',cmd) or cita and not re.search(r'precedente|anterior|acima|mostrad|apresentad',cmd): item['L'].append(l);continue
            if item: its.append(item);item=None
            if grupo.get('usado'): grupo={'L':[],'disc':disc}
            grupo['L'].append(l);continue
        if re.match(r'^[-–—− ]*(CADERNO DE|CONHECIMENTOS (BÁS|ESP|COMP)|PROVAS? OBJ)',t) and 'usado' not in grupo: grupo['L']=[]
        if re.fullmatch(r'Espaço livre|Rascunho|RASCUNHO|CEBRASPE.*',t) or re.match(r'[-–—− ]*(CADERNO DE PROVA|CONHECIMENTOS (BÁSICOS|ESPEC|COMPL)|PROVAS? OBJ)',t) or re.match(r'\d+_?[A-Z]+\w*N\d+',t): continue
        if re.search(r'PROVA DISCURSIVA|-- ?PROVA',t): break
        m=re.match(r'(\d{1,3})(?:\s+(.*))?$',t);n=int(m[1]) if m else None
        if n:   # número de linha do texto (letra miúda na margem) não é questão
            z=[x[2] for x in l['sp'] if re.search(r'\d',x[0])][0]
            if z<7: n=None
        if n and abs(l['x0']-esq[l['c']])<4 and (n==esper or esper is None and n==INI[0]):
            puxa=[];y0=next((z[3][1] for z in l['sp'] if z[3] and re.search(r'\d',z[0])),l['b'][1])
            while item and len(item['L'])>1 and not item['L'][-1].get('fig') and len(item['L'][-1]['t'])<=12 and (item['L'][-1]['p'],item['L'][-1]['c'])==(l['p'],l['c']) and item['L'][-1]['b'][3]>y0+1: puxa.insert(0,item['L'].pop())
            if item: its.append(item)
            sp=l['sp'][:];k=0
            while not re.search(r'\d',sp[k][0]): k+=1
            sp[k]=sp[k][:];sp[k][0]=re.sub(r'^\s*\d{1,3}\s*','',sp[k][0]);l2=dict(l,sp=[s for s in sp if s[0]],t=(m[2] or '').strip());
            xs=[s[3][0] for s in l2['sp'] if s[3] and s[0].strip()];l2['x0']=min(xs) if xs and min(xs)>esq[l['c']]+8 else esq[l['c']]+18;l2['b']=[l2['x0']]+l['b'][1:]
            item={'n':n,'L':[l2] if l2['t'] else [],'g':grupo,'ix':l2['x0']}
            while not grupo.get('usado') and grupo['L'] and len(grupo['L'][-1]['t'])<=12 and not grupo['L'][-1].get('fig') and grupo['L'][-1]['c']==l['c'] and grupo['L'][-1]['b'][3]>l['b'][1]+1: item['L'].append(grupo['L'].pop())
            item['L']+=puxa;grupo['usado']=1;esper=n+1;continue
        if item and abs(l['x0']-(item['ix'] if item['L'] and item['L'][-1]['c']==l['c'] else esq[l['c']]+(item['ix']-esq[item['L'][-1]['c'] if item['L'] else l['c']])))<=5: item['L'].append(l);continue
        if item and item['L'] and (l['x0']>esq[l['c']]+14) and l['b'][1]-item['L'][-1]['b'][3]<5 and abs(l['x0']-esq[l['c']]-29)>3 and not re.search(r'[.!?]”?$',item['L'][-1]['t']): item['L'].append(l);continue
        if item and item['L']:
            u=item['L'][-1];ok=not re.search(r'[.!?]”?$',next((k['t'] for k in reversed(item['L']) if k['t']),''))
            if len(t)<=12 and l['x0']>=item['ix']-3 and l['c']==u['c'] and l['b'][1]-u['b'][3]<8: item['L'].append(l);continue
            if u.get('fig') and (ok or abs(l['x0']-item['ix'])<=5) and l['x0']>=esq[l['c']]+12: item['L'].append(l);continue
            if ok and (l['c']!=u['c'] or l['p']!=u['p']) and l['x0']>=esq[l['c']]+10 and not t.isupper(): item['L'].append(l);continue
        # começou texto novo
        if item: its.append(item);item=None
        if grupo.get('usado'): grupo={'L':[],'disc':disc}
        letras=re.sub(r'[^A-Za-zÀ-ú]','',t)
        if re.match(r'(-- ?)?(BLOCO|CARGO)\b',t) and len(t)<90: continue
        if letras.isupper() and len(letras)>5 and len(t)<70 and l['x0']>esq[l['c']]+8 and not grupo['L']: disc=t.strip('() ').title().replace(' Ti',' TI');disc=re.sub(r'\b(De|Da|Do|E|Dos|Das|Em|À|Ao)\b',lambda m:m[0].lower(),disc);grupo['disc']=disc;continue
        grupo['L'].append(l)
    if item: its.append(item)
    qs=[];ult=None;rot={};antes=None
    for q in its:
        g=q['g']
        if 'tx' not in g:
            L=g['L'];g['m']=estranho(d,L,lim) if L else []
            if L and codigo(L): g['m'].append('código')
            g['puro']=texto(L);g['tx']=g['puro'];g['i']=q['n']
            if g['m']: g['tx']=f"![Texto da imagem: {re.sub(r'[^ -~À-ú–—“”]+',' ',g['puro']).replace('[','').replace(']','').replace('(','').replace(')','')[:1200]}]({recorte(d,caixas(d,L,lim),f'img/{nome}/g{q["n"]}.png')})"
            cmd=g['puro'][-420:];proprio=len(g['puro'])
            labs=re.findall(r'\b([A-Z]{1,3}\d[A-Z]\d(?:-[IVX]+)?)\b',g['puro']);tit=re.match(r'Texto ([A-Z]{1,3}\d[A-Z]\d(?:-[IVX]+)?)',g['puro'])
            if tit: rot[tit[1]]=g
            pre=[rot[x] for x in dict.fromkeys(labs) if x in rot and rot[x] is not g]
            if not pre and proprio<420 and antes is not None and not any(l.get('fig') for l in L) and re.search(r'(texto|informaç|situaç|tabela|figura|gráfico|código|caso|dados|modelo)[^.]{0,30}\b(anterior|precedente|apresentad|acima|em apreço|em tela|em quest)|\b(anterior(es)?|precedentes?)\b',cmd,re.I): pre=[(ult if re.search(r'\btextos?\b',cmd,re.I) else antes) or antes]
            g['ctx']='\n\n'.join([x['tx'] for x in pre]+[g['tx']]) if g['tx'] else ''
            g['pre']=[x['i'] for x in pre]
            if proprio>420: ult=g
            antes=g
        m=estranho(d,q['L'],lim)
        if codigo(q['L']): m.append('código')
        tx=texto(q['L']);le=tx
        if re.search(r'\w ,|\w \.(\s|$)',tx) and not m: m.append('buraco')
        if m: tx=f"![Texto da imagem: {re.sub(r'[^ -~À-ú–—“”]+',' ',tx).translate(str.maketrans('','','[]()'))[:900]}]({recorte(d,caixas(d,q['L'],lim),f'img/{nome}/{q["n"]}.png')})"
        qs.append({'nome':nome,'num':q['n'],'disc':g['disc'] if not g['disc'].startswith('Conhecimentos') else g.setdefault('mt',materia(g['puro'],g['disc'])),'ctx':(g['ctx']+'\n\n---\n\n' if g['ctx'] else '')+tx,'alts':[{'l':'C','t':'Certo','img':None},{'l':'E','t':'Errado','img':None}],'mot':m,'gmot':g['m'],'pre':g['pre'],'cx':caixas(d,g['L'],lim)+caixas(d,q['L'],lim),'semcmd':not g['ctx'],'gp':g['puro'][:200],'g':g['i']})
    return qs
def gabce(nome):
    s=subprocess.run(['pdftotext','-layout',f'pdf/{nome}-gab.pdf','-'],capture_output=True,text=True).stdout.split('\n');g={}
    for a,b in zip([x for x in s if x.strip()],[x for x in s if x.strip()][1:]):
        if a.strip().startswith('Item') and b.strip().startswith('Gabarito'):
            for n,c in zip(a.split()[1:],b.split()[1:]):
                if n!='0': g[int(n)]=c
    return g
MAT=[('Língua Portuguesa',r'texto|linguístic|gramatica|redação oficial|correspondência oficial|Manual de Redação|vocábul'),('Língua Inglesa',r'\btext\b|English'),
('Direito Penal',r'direito penal|lei penal|\bcrimes?\b|culpabilidade|penas?\b|tortura|tipicidade'),('Direito Processual Penal',r'processual penal|processo penal|inquérito|persecução|prisão|prova pericial|cadeia de custódia|juizados especiais criminais|ação penal|flagrante'),
('Legislação Especial',r'Leis? n\.|estatuto|legislação|tráfico|drogas|desarmamento|migração'),('Direito Constitucional',r'Constituição|constitucional|direitos fundamentais|segurança pública|ordem social|CF\b'),
('Direito Administrativo',r'administraç[ãa]o pública|direito administrativo|servidor|licitaç|improbidade|ato administrativo|poderes administrativos|contratos administrativos|serviços públicos'),
('Direito Previdenciário',r'previdenci'),('Direito Tributário',r'tribut'),('Direito Empresarial',r'empresarial|falência|títulos de crédito|societári'),('Direito Civil',r'direito civil|Código Civil|contrato'),('Direito Internacional',r'direito internacional|tratados'),('Criminologia',r'criminolog'),
('Raciocínio Lógico',r'proposiç|lógic|argumento|conjuntos|contagem|combinatória'),('Estatística',r'estatístic|probabilidade|variáve|amostra|regressão|distribuição|desvio padrão'),
('Informática',r'informática|rede|computa|software|Windows|Linux|Python|banco de dados|bancos de dados|Internet|segurança da informação|programa|planilha|Excel|Word|arquivo|\bdados\b|nuvem|sistemas? operaciona|algoritmo|criptogra|malware|Hadoop|SQL|código'),
('Contabilidade',r'contáb|contabil|patrimon|balanço|demonstraç|CPC|lançamento'),('Economia e Finanças',r'econom|financeir|mercado|orçament'),('Arquivologia',r'arquiv|documentos'),
('Química',r'químic|reaç|ácid|orgânic|molécul|espectro|cromatogra|isômer|titula'),('Biologia e Genética',r'gen[eéô]|DNA|célul|biolog|fecundação|proteín|embrio|microrganism|ecolog|fauna|flora|imun'),('Física',r'físic|movimento|óptic|onda|energia|força|elétric|magnét|circuito|termod|pêndulo|mecânic|satélite|carga'),
('Medicina',r'médic|medicina|lesões|morte|cadav|clínic|farmac|toxic|paciente|patolog'),('Geologia e Cartografia',r'geolog|rocha|mineral|solo|cartogr|geodé|topogra|sedimento|GNSS|sensoriamento|carta'),('Engenharia',r'engenharia|obra|concret|estrutura|constru|projeto|lavra|máquina|sinais|motor'),('Meio Ambiente',r'ambient|floresta|resíduo|água|poluiç')]
def materia(cmd,geral):
    u=re.split(r'(?<=[.])\s+',cmd.strip());u=[x for x in u if re.search('julg',x,re.I)] or u[-1:]
    for alvo in(' '.join(u),cmd[-700:]):
        n=[(len(re.findall(r,alvo,re.I if m not in('Direito Constitucional',) else 0)),-k,m) for k,(m,r) in enumerate(MAT)]
        if max(n)[0]: return max(n)[2]
    return geral
# ---------------------------------------------------------------- Cesgranrio
SEC=re.compile(r'^(EIXO \d|NOÇÕES|REALIDADE|LÍNGUA|MATEMÁTICA|ATUALIDADES|CONHECIMENTOS|PROBABILIDADE|TECNOLOGIA|VENDAS|DO MERCADO|DE INFORM|INFORMÁTICA|RACIOCÍNIO|NEGOCIAÇÃO)')
def cesgranrio(nome):
    ia=nome.startswith('cor');ti='ia' if ia else 'cg'
    d=pymupdf.open(f'pdf/{nome}.pdf');T=[]
    for pn,pg in enumerate(d):
        if ia and re.search(r'Aguarde\s+a\s+autoriza',pg.get_text()): continue
        L,larga=linhas(pg,ti)
        L=comfig(pg,pn,L)
        if ti=='cg' and larga>=3 and pg.larg[0]>150 and any(l['c'] and l['b'][3]<pg.larg[0] for l in L):   # duas colunas em cima, linha inteira embaixo
            y=min([l['b'][1] for l in L if re.fullmatch(r'\d{1,2}',l['t']) and 0<=pg.larg[0]-l['b'][1]<30]+[pg.larg[0]])-1
            print('  ATENÇÃO coluna e linha inteira',nome,pn+1);L.sort(key=lambda l:(l['b'][1]>=y,l['c'] if l['b'][1]<y else 0,l['ym']))
        T+=L
    fins(T)
    NQ=(lambda l:re.match(r'QUESTÃO (\d{1,2})\b',l['t'])) if ia else (lambda l:re.fullmatch(r'(\d{1,2})',l['t']))
    neg_=lambda l:not l.get('fig') and all(z[1] for z in l['sp'] if z[0].strip())
    q1=next(i for i,l in enumerate(T) if l['p']>0 and NQ(l) and int(NQ(l)[1])==1 and neg_(l))
    if ia: ini=next((i for i in range(q1,-1,-1) if T[i]['p']==T[q1]['p'] and re.match(r'Quest.{1,3}es de 1 ',T[i]['t'])),q1);ini=max(0,ini-1)
    else: ini=next((i for i in range(q1) if T[i]['p']>0 and re.fullmatch('LÍNGUA PORTUGUESA',T[i]['t'])),q1)
    T=T[ini:]
    W=d[0].rect.width;lim={0:(22,W/2-1),1:(W/2+1,W-20)}
    disc='Língua Portuguesa' if ia else '';com=[];cc=None;sec=[];qs=[];q=None;esper=1;textosec={}
    for i,l in enumerate(T):
        t=l['t']
        if ia:
            if re.fullmatch(r'Área livre',t) or re.match(r'Quest.{1,3}es de \d+ a \d+',t): continue
            if i+1<len(T) and re.match(r'Quest.{1,3}es de \d+ a \d+',T[i+1]['t']) and len(t)<80: disc=t.title() if t.isupper() else t;disc=re.sub(r'\b(De|Da|Do|E|Em)\b',lambda m:m[0].lower(),disc);cc=None;q=None;continue
            m=re.match(r'Texto.{0,8} para responder.{0,12} quest\S+ (?:de )?(\d+)(?:,.*)? (a|e) (\d+)',t)
            if m: cc={'r':range(int(m[1]),int(m[3])+1),'L':[]};com.append(cc);q=None;continue
            if cc is not None and not NQ(l): cc['L'].append(l);continue
        elif re.match(r'(QUESTÃO DISSERTATIVA|REDAÇÃO$)',t): break
        if l.get('fig'):
            (textosec.setdefault(disc,[]) if q is None else q['L']).append(l);continue
        if re.fullmatch(r'(RASCUNHO|R|A|S|C|U|N|H|O|Continua|BANCO DO BRASIL)',t) and (max(s[2] for s in l['sp'])>12 or t in('Continua','RASCUNHO','BANCO DO BRASIL')): continue
        neg=all(s[1] for s in l['sp'] if s[0].strip())
        m=NQ(l)
        if m and neg and int(m[1])==esper: 
            q={'n':esper,'L':[],'disc':disc};cc=None;qs.append(q);esper+=1;continue
        if neg and t.isupper() and SEC.match(t) and len(t)<60:
            if t in('CONHECIMENTOS BÁSICOS','CONHECIMENTOS ESPECÍFICOS'):
                q=None
                if nome.startswith('bn') and 'ESPEC' in t: disc='Conhecimentos Específicos'
                continue
            disc=(disc+' '+t.title()).strip() if t in('DO MERCADO FINANCEIRO','DE INFORMÁTICA') else t.title();disc=re.sub(r'\b(De|Da|Do|E)\b',lambda m:m[0].lower(),disc);q=None;continue
        if q is None: textosec.setdefault(disc,[]).append(l)
        else: q['L'].append(l)
    out=[];sx={}
    comum={}
    for k,c in enumerate(com):
        if c['L']:
            tt=texto(c['L']);im=f"![Texto da imagem: {re.sub(r'[^ -~À-ú–—“”]+',' ',tt).translate(str.maketrans('','','[]()'))[:1200]}]({recorte(d,caixas(d,c['L'],lim),f'img/{nome}/t{k}.png')})"
            for n in c['r']: comum[n]=im
    for k,L in textosec.items():
        if ia: continue
        ns=[int(m[1]) for l in L if not l.get('fig') for m in [re.match(r'(\d{1,2}) \S',l['t'])] if m and l['sp'][0][0].strip()==m[1]];de5=len(ns)>=4 and all(n%5==0 for n in ns)   # linhas numeradas de 5 em 5: o texto vai como imagem
        for l in L:
            if l.get('fig') or de5: continue
            # número do parágrafo na margem
            m=re.match(r'(\d{1,2}) (.+)',l['t'])
            if m and l['sp'][0][0].strip()==m[1]: l['sp'][0][0]=f'[{m[1]}] ';l['t']=f'[{m[1]}] '+m[2]
        m=estranho(d,L,lim);m=[x for x in m if x not in('expoente','tabela')]+(['linhas'] if de5 else []);tx=texto(L)
        sx[k]=(tx if not m else f"![Texto da imagem: {re.sub(r'[^ -~À-ú–—“”]+',' ',tx).translate(str.maketrans('','','[]()'))[:1500]}]({recorte(d,caixas(d,L,lim),f'img/{nome}/sec{len(sx)}.png')})",m,L);print('  texto de seção',k,len(L),'linhas',m,repr(tx[:90]))
    sob={};outro={}
    for q in qs:
        L=q['L'];A=collections.OrderedDict();corpo=[];lt=None;fl=[]
        for l in L:
            m=None if l.get('fig') else re.match(r'\(([A-E])\)\s*(.*)$',l['t'])
            if m and m[1]=='ABCDE'[len(A)] if len(A)<5 else False: lt=m[1];A[lt]=[l];continue
            (A[lt] if lt else corpo).append(l)
        # sobra depois da alternativa E (texto de apoio da próxima)
        if 'E' in A and len(A['E'])>1:
            e=A['E']
            for i in range(1,len(e)):
                if re.fullmatch(r'Texto I{2,3}',e[i]['t']) or e[i]['p']==e[i-1]['p'] and e[i]['c']==e[i-1]['c'] and e[i]['b'][1]-e[i-1]['b'][3]>9 or e[i]['x0']<e[0]['x0']+6 and e[i]['c']==e[0]['c']: q['sobra']=e[i:];A['E']=e[:i];break
        if q.get('sobra'):
            ts=' '.join(l['t'] for l in q['sobra']);mm=re.search(r'quest\S+ (?:de )?(?:n\S+ )?(\d+) ?(?:e|a) ?(\d+)',ts)
            if re.match(r'Texto I{2,3}\b',q['sobra'][0]['t']):
                tx=texto(q['sobra']);outro[q['disc']]=(q['n'],f"![Texto da imagem: {re.sub(r'[^ -~À-ú–—“”]+',' ',tx).translate(str.maketrans('','','[]()'))[:1500]}]({recorte(d,caixas(d,q['sobra'],lim),f'img/{nome}/sob{q["n"]}.png')})")
            elif mm:
                ms=[x for x in estranho(d,q['sobra'],lim) if x!='expoente'];tt=texto(q['sobra']) if not ms and not codigo(q['sobra']) else f"![]({recorte(d,caixas(d,q['sobra'],lim),f'img/{nome}/sob{q["n"]}.png')})"
                for k in range(int(mm[1]),int(mm[2])+1): sob[k]=tt
            else: A['E']+=q['sobra'];usa+=[];q['volta']=1
        usa=corpo+[l for z in A.values() for l in z];m=estranho(d,usa,lim)
        if q.get('volta'): m.append('continua')
        tu=' '.join(l['t'] for l in usa)
        if re.search('sublinhad|underlined',tu,re.I): m.append('destaque')
        elif re.search(r'destacad|em destaque|grifad|underlined|in bold|negrito',tu,re.I) and '**' not in texto(usa,True).replace('**APENAS**','').replace('**NÃO**',''): m.append('destaque')
        if codigo(corpo): m.append('código')
        ctx=texto(corpo,True);alts=[]
        for z,x in A.items():
            t=re.sub(r'^\**\(\**[A-E]\**\)\**\s*','',re.sub(r'\n+',' ',texto(x,True))).strip()
            t=re.sub(r'^\(([A-E])\)\s*','',t)
            alts.append({'l':z,'t':t,'img':None})
        if any(not a['t'] for a in alts): m.append('alternativa vazia')
        if len(alts)<5: m.append('menos de 5 alternativas')
        if not re.sub(r'\*','',ctx): fl.append('sem enunciado')
        # alternativas com estrutura de linhas (código)
        if m:
            le=re.sub(r'[^ -~À-ú–—“”]+',' ',ctx+' '+' '.join(a['l']+') '+a['t'] for a in alts)).translate(str.maketrans('','','[]()*'))[:1300]
            ctx=f"![Texto da imagem: {le}]({recorte(d,caixas(d,usa,lim),f'img/{nome}/{q["n"]}.png')})";alts=[{'l':z,'t':f'Alternativa {z}','img':None} for z in 'ABCDE']
        s=((comum[q['n']],) if q['n'] in comum else None) or (sx.get(q['disc'])) or ((sob[q['n']],) if q['n'] in sob else None)
        if q['disc'] in outro and q['n']>outro[q['disc']][0]:
            tb=' '.join(l['t'] for l in usa);s=((s[0]+'\n\n' if s and re.search(r'Textos? I\b(?!I)',tb) else '')+outro[q['disc']][1],)
        mt=q['disc'] if not re.match('Eixo|$|Noções de Dir|Realidade|Conhecimentos (Esp|Trans)',q['disc']) else materia(texto(usa),'Realidade Brasileira' if q['disc'].startswith('Real') else 'Conhecimentos Gerais' if q['disc']=='' else 'Conhecimentos Específicos')
        out.append({'nome':nome,'num':q['n'],'disc':mt,'ctx':(s[0]+'\n\n---\n\n' if s else '')+ctx,'alts':alts,'mot':m,'gmot':[],'pre':[],'cx':caixas(d,usa,lim),'flags':fl})
    return out
def gabcg(nome):
    if nome.startswith('bn'):
        _,ano,p=nome.split('-');p=int(p);arq='z2/bndes-cesgranrio-%s/%s-todos-bndes-cesgranrio-%s-gabarito.pdf'%(ano,'analista' if ano=='2024' else 'profissional-basico',ano)
        pg=subprocess.run(['pdftotext','-layout',arq,'-'],capture_output=True,text=True).stdout.split('\f');X=re.compile(r'(?<!\d)(\d{1,2})\s*-\s*([A-E]\b|Anulada|ANULADA)');g={}
        nz=lambda c:'X' if c.lower().startswith('anul') else c
        if ano=='2012' and p==13:
            t=next(x for x in pg if re.search(r'PROVA 13\s+GABARITO 1\b',x));t=re.sub(r'ESPANHOL.*?(?=CONHECIMENTOS ESPEC)','',t,flags=re.S);return {int(n):nz(c) for n,c in X.findall(t)}
        t=next(x for x in pg if 'CONHECIMENTOS BÁSICOS' in x);t=t.split('ESPANHOL')[0];g={int(n):nz(c) for n,c in X.findall(t)}
        t=next(x for x in pg if re.search(r'(?m)^ *Prova.* Prova +%d\b|^ *Prova +%d\b'%(p,p),x));cab=[int(x) for x in re.findall(r'Prova +(\d+)',t)]
        for l in t.split('\n'):
            v=X.findall(l)
            if v: assert len(v)==len(cab) and len({n for n,_ in v})==1,(nome,l);g[int(v[0][0])]=nz(v[cab.index(p)][1])
        print('  gabarito',nome,'prova',p,'questões',len(g));return g
    if nome.startswith('cor'):
        _,ano,cod=nome.split('-');arq=('z2/6fb7767b/medicina-seguranca-trabalho-correios-iades-2024-gabarito.pdf' if ano=='2024' else 'z2/c8d0d825/nivel-%s-correios-iades-2017-gabarito.pdf'%('medio' if cod[0]=='2' else 'superior'))
        t=subprocess.run(['pdftotext','-layout',arq,'-'],capture_output=True,text=True).stdout.split('\n')
        k=next(i for i,l in enumerate(t) if cod in l and re.search('Júnior|Trabalho',l));print('  gabarito',nome,t[k].strip());g={};pr=None
        k=next(i for i in range(k,len(t)) if re.search(r'Tipo.*[AU]',t[i]))
        for l in t[k+1:]:
            w=l.split()
            if re.search('Tipo',l): break
            if len(w)==25 and w[0] in('1','26'): pr=w
            elif len(w)==25 and pr: g.update({int(n):('X' if c=='#' else c) for n,c in zip(pr,w)});pr=None
        assert len(g)==50,len(g);return g
    if nome.startswith('cnu'):
        b,tu=nome[-2],nome[-1];t=subprocess.run(['pdftotext','-layout','z2/cnu-%s-gab.pdf'%{'m':'manha','t':'tarde'}[tu],'-'],capture_output=True,text=True).stdout
        cad=re.search(r'GABARITO (\d)',''.join(p.get_text() for p in list(pymupdf.open(f'pdf/{nome}.pdf'))[1:4]))[1]
        B=re.split(r'(?=BLOCO \d)',t);r=[x for x in B if x.startswith('BLOCO '+b) and re.search(r'GABARITO '+cad+r'\b',' '.join(x.split('\n')[:3]))]
        assert len(r)==1,(nome,cad,len(r));print('  gabarito',nome,'caderno',cad,r[0].split('\n')[0].strip())
        return {int(n):('X' if c.lower().startswith('anul') else c) for n,c in re.findall(r'(?<!\d)(\d{1,2})\s*-\s*([A-E]\b|Anulada|ANULADA)',r[0])}
    ano=nome.split('-')[1];s=subprocess.run(['pdftotext','-layout','pdf/bb-2021-gab.pdf' if ano=='2021' else f'pdf/{nome}-gab.pdf','-'],capture_output=True,text=True).stdout
    if nome in('bb-2021-a','bb-2021-b','bb-2021-c'): s=subprocess.run(['pdftotext','-layout',f'pdf/{nome}-gab.pdf','-'],capture_output=True,text=True).stdout
    alvo={'a':'Prova A','b':'Prova B','c':'Prova C','ti':'Agente de Tecnologia'}[nome.split('-')[2]]
    cad=re.search(r'GABARITO (\d)',''.join(p.get_text() for p in list(pymupdf.open(f'pdf/{nome}.pdf'))[1:4]))[1]
    B=re.split(r'(?=BANCO DO BRASIL - )',s);r=[b for b in B if re.search(r'GABARITO '+cad+r'\b',b) and re.search(r'(?i)'+alvo+r'\b',b.split('\n')[0])]
    assert len(r)==1,(nome,cad,[x[:120] for x in r]);print('  gabarito',nome,'caderno',cad,'|',r[0].split('\n')[0].strip())
    return {int(n):('X' if c.lower().startswith('anul') else c) for n,c in re.findall(r'(?<!\d)(\d{1,2})\s*-\s*([A-E]\b|Anulada|ANULADA)',r[0])}
SEMGAB=set()
FORA={('stj-2024-c18',75),('stj-2024-c03',67),('stj-2024-c18',79),('stj-2024-c05',104),('bn-2012-02',57),('bn-2012-02',58),('pet-2021-e02',57),('pet-2021-e07',64),('pet-2021-e07',67),('pet-2021-e07',78),('pet-2021-e07',93),('pet-2021-e07',94),('pet-2021-e21',87),('pet-2024-e07',62)}|{('pet-2021-e18',n) for n in range(104,112)}  # conferidas à mão: recorte ruim
if __name__=='__main__':
    FILTRO=sys.argv[1] if len(sys.argv)>1 else ''
    shutil.rmtree(OUT,ignore_errors=True);tot=[]
    for f in sorted(os.listdir('pdf')):
        n=f[:-4]
        if FILTRO and not re.search(FILTRO,n) or n.endswith('gab') or n in SEMGAB: continue
        cg=n[:2] in('bb','cn','co','bn');TIPO[0]='cg' if cg and n[:3]!='cor' else 'ce';MARCA[0]=n[:3]=='cor';g=gabcg(n) if cg else gabce(n);INI[0]=min(g);qs=cesgranrio(n) if cg else cebraspe(n)
        for q in qs:
            q.setdefault('flags',[]);q['c']=g.get(q['num'],'')
            if q['c']=='X': q['flags'].append('anulada')
            elif not q['c'] or q['c'] not in [a['l'] for a in q['alts']]: q['flags'].append('sem gabarito')
            if re.match(r'\W*[a-zà-ú,;)]',q.get('gp','')): q['flags'].append('texto de apoio cortado')
            if (n,q['num']) in FORA: q['flags'].append('fora')
            if q.get('semcmd'): q['flags'].append('sem comando')
            if len(re.sub(r'!\[.*?\)','',q['ctx'].split('---')[-1]).strip())<20 and '![' not in q['ctx']: q['flags'].append('curto')
        print(n,len(qs),'gab',len(g),'faltam',sorted(set(g)-{q['num'] for q in qs}),'ok',sum(not q['flags'] for q in qs),'imagem',sum(bool(q['mot']) for q in qs),'grupo imagem',len({q.get('g') for q in qs if q['gmot']}))
        print('   motivos',dict(collections.Counter(x for q in qs for x in q['mot']+q['gmot'])),'discs',dict(collections.Counter(q['disc'] for q in qs)))
        for q in qs:
            if [x for x in q['flags'] if x!='anulada'] or q.get('semcmd'): print('   ',q['num'],q['flags'],'SEM COMANDO' if q.get('semcmd') else '')
        tot+=qs
    json.dump(tot,open(OUT+'/q.json','w'),ensure_ascii=False,indent=1);print(len(tot),sum(not q['flags'] for q in tot))
