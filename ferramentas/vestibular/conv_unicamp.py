# conversor das provas novas: ENEM 2024-2026, FUVEST 2025-2026, UNICAMP 2021
import pymupdf,re,os,json,glob,collections,subprocess,shutil,sys
R=pymupdf.Rect
SUP=str.maketrans('0123456789-+n−','⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ⁻')
LET={'enem':'ABCDE','fuvest':'ABCDE','unicamp':'ABCD'}
SUBT=str.maketrans('0123456789+-−','₀₁₂₃₄₅₆₇₈₉₊₋₋')
# tudo que não é letra, número, pontuação comum ou símbolo simples: a questão vai como imagem da prova
ruimchr=re.compile('[^\\n\\t \\u0020-\\u007e\\u00a0-\\u024f\\u2009\\u200a\\u202f\\u2002\\u2003‐‑–—―‘’“”„•…′″‹›€™▪●■◦─ꟷΑ-Ωα-ω−×⋅·→←⇌↑↓≤≥≠≈≅~∼∞∆ℓ°º⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ₀₁₂₃₄₅₆₇₈₉₊₋\u0300-\u0304\u0327]|§§')
import unicodedata
def simples(t): return ''.join(unicodedata.normalize('NFKC',c) if 0x1d400<=ord(c)<=0x1d7ff or c in 'ℎﬁﬂ' else c for c in t)
def gabarito(f):
    s=subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True).stdout;g={}
    if 'enem' in f and 'dia1' in f:
        for l in s.split('\n'):
            m=re.match(r'\s*([1-5])\s+([A-E]|Anulad[oa]|ANULAD[OA]|\*)\s+([A-E]|Anulad[oa]|ANULAD[OA]|\*)\s+(\d\d)\s+(\S+)',l)
            if m: g[m[1]+'-ingles']=m[2];g[m[1]+'-espanhol']=m[3];g[m[4]]=m[5];continue
            for n,c in re.findall(r'(?<!\d)(\d{1,2})\s+([A-E]|Anulad[oa]|ANULAD[OA]|\*)(?![A-Za-z])',l): g[str(int(n))]=c
    elif 'enem' in f:
        for n,c in re.findall(r'(?<!\d)(\d{2,3})\s+([A-E]|Anulad[oa]|ANULAD[OA]|\*)(?![A-Za-z])',s): g[n]=c
    elif 'fuvest' in f:
        for l in s.split('\n'):
            p=re.findall(r'(?<!\d)(\d{1,2})\s+([A-E*])(?=\s|$)',l)
            for n,c in p[:2]:
                g.setdefault(n,c)
    else:
        for n,c in re.findall(r'(?<!\d)(\d{2})\s+([A-D*])(?=\s|$)',s): g[str(int(n))]=c
    return {k:(v if v in 'ABCDE' else 'X') for k,v in g.items()}
def linhas(pg,tipo):
    H,W=pg.rect.height,pg.rect.width;its=[]
    for b in pg.get_text('dict',flags=pymupdf.TEXTFLAGS_DICT&~pymupdf.TEXT_PRESERVE_LIGATURES|(pymupdf.TEXT_INHIBIT_SPACES if tipo=='enem' else 0))['blocks']:
        if b['type']: continue
        for l in b['lines']:
            if abs(l['dir'][0])<.9: continue
            sp=[];base=max((s['size'] for s in l['spans'] if s['text'].strip(' ¬')),default=0)
            for s in l['spans']:
                t=simples(s['text']).replace('\u00ad','-').replace('\t',' ').replace('\xa0',' ')
                if tipo=='fuvest': t=t.replace('¬',' ')
                if s['size']<base*.8 and t.strip() and len(t.strip())<=6 and sp and base>8:
                    o=[x for x in l['spans'] if x['size']>base*.95 and x['text'].strip()];dy=(o[0]['origin'][1]-s['origin'][1]) if o else 0
                    if dy>base*.18: t=t.strip().translate(SUP) if re.fullmatch(r'[\d+\-−n]+',t.strip()) else '§§' if not re.fullmatch('[ao]s?',t.strip()) else t
                    elif dy<-base*.04: t=t.strip().translate(SUBT) if re.fullmatch(r'[\d+\-−]+',t.strip()) else '§§'
                sp.append((t,s['font'],s['size'],s['bbox']))
            t=''.join(x[0] for x in sp)
            if base<7.3 and len(t.strip())<=3 and tipo!='fuvest' and re.search(r'\w',t) and tipo=='enem': t+='§§';sp.append(('§§','',base,l['bbox']))
            if t.strip() and not re.search(r'(ENE[MN]20\d\d){3}',t): its.append({'b':list(l['bbox']),'s':sp,'t':t})
    if tipo=='enem': return [l for l in its if l['b'][1]<H*.945 and l['b'][3]>H*.07]
    if tipo=='fuvest': return [l for l in its if l['b'][1]<H*.955 and l['b'][3]>38 and not re.fullmatch(r'\s*#+\s*',l['t'])]
    return [l for l in its if l['b'][1]<811 and l['b'][3]>50]
def cab(l,tipo):
    if tipo in('enem','unicamp'):
        m=re.match(r'\s*QUEST[ÃãA]O\s*0?(\d{1,3})\s*$',l['t'],re.I) or re.match(r'\s*QUEST[ÃãA]O\s*0?(\d{1,3})\s',l['t'])
        return int(m[1]) if m and ('Bold' in l['s'][0][1]) else None
    m=re.match(r'\s*\{\s*(\d\d)\s*\}',l['t']);
    return int(m[1]) if m else None
def une(rs,tol=6):
    rs=[R(r) for r in rs];m=True
    while m:
        m=False
        for i in range(len(rs)):
            for j in range(i+1,len(rs)):
                a=rs[i]+(-tol,-tol,tol,tol);b=rs[j]
                if a.x0<=b.x1 and b.x0<=a.x1 and a.y0<=b.y1 and b.y0<=a.y1: rs[i]|=rs[j];rs.pop(j);m=True;break
            if m: break
    return rs
COMUM=re.compile(r'\s*(?:Texto comum às quest|Leia o texto e observe a figura a seguir para responder às|Para responder questão 19, leia|Textos? (?:comum )?para (?:as )?quest|O texto abaixo será utilizado nas quest|TEXTOS? PARA AS QUEST|Nas questões de \d+ a \d+, sempre)',re.I)
def letra(l,tipo):
    """alternativas que começam nesta linha: [(letra, bbox, indice do span)]"""
    if tipo=='enem':
        r=[]
        for i,(t,fo,sz,bb) in enumerate(l['s']):
            if 'Bundesbahn' in fo:
                for z in re.findall('[A-E]',t): r.append((z,bb))
        return r
    m=re.match(r'\s*\(([A-E])\)',l['t']) if tipo=='fuvest' else re.match(r'\s*([a-d])\)(\s|$)',l['t'])
    return [(m[1].upper(),[l['b'][0],l['b'][1],l['b'][0]+14,l['b'][3]])] if m else []
def tira(l,tipo):
    if tipo=='enem': return ''.join(t for t,fo,sz,bb in l['s'] if 'Bundesbahn' not in fo).strip()
    return re.sub(r'^\s*\([A-E]\)' if tipo=='fuvest' else r'^\s*[a-d]\)(?=\s|$)','',l['t']).strip()
def ext(pg,box,tipo):
    L=[l for l in linhas(pg,tipo) if box.x0-2<=l['b'][0]<box.x1 and box.y0-1<=(l['b'][1]+l['b'][3])/2<box.y1 and not cab(l,tipo)]
    if not L: return None
    x0=min(l['b'][0] for l in L);x1=max(l['b'][2] for l in L);y0=min(l['b'][1] for l in L);y1=max(l['b'][3] for l in L)
    for g in [R(g['rect']) for g in pg.get_drawings()]+[R(i['bbox']) for i in pg.get_image_info()]:
        c=g&box
        if c.is_empty or g.height>pg.rect.height*.8 or (g.height<13 and g.width>150) or (g.width<26 and g.height>90) or g.x0>x1-6 or c.get_area()<g.get_area()*.5: continue
        x0=min(x0,c.x0);x1=max(x1,c.x1);y0=min(y0,c.y0);y1=max(y1,c.y1)
    return R(max(box.x0,x0-5),max(box.y0,y0-4),min(box.x1,x1+5),min(box.y1,y1+4))
def conv(nome,out):
    tipo=nome.split('-')[0];d=pymupdf.open(f'pdf/{nome}-prova.pdf');segs=[];L5=LET[tipo]
    # 1) corta cada coluna em pedaços: (questão, página, retângulo)
    atual=None;opc=None;ordem=[]
    for pn,pg in enumerate(d):
        W,H=pg.rect.width,pg.rect.height;L=linhas(pg,tipo);LC=[]
        if any(re.search(r'(?i)PROPOSTA DE REDA|TEXTOS MOTIVADORES|INSTRUÇÕES PARA A REDAÇÃO|FOLHA DE RASCUNHO|FORMULÁRIO|Rascunho d[oa] ',l['t']) for l in L) and not any(cab(l,tipo) for l in L): atual=None;continue
        for l in L:
            n=cab(l,tipo)
            if n: LC.append((l['b'][1],l['b'][0],'q',n,l))
            elif COMUM.match(l['t']): LC.append((l['b'][1],l['b'][0],'c',l['t'],l))
            elif re.search(r'(?i)op[çc][ãa]o ingl',l['t']): LC.append((l['b'][1],l['b'][0],'o','ingles',l))
            elif re.search(r'(?i)op[çc][ãa]o espanhol',l['t']): LC.append((l['b'][1],l['b'][0],'o','espanhol',l))
            elif re.search(r'(?i)^\s*(quest[õo]es de \d+ a \d+|LINGUAGENS, C|CI[ÊE]NCIAS HUM|CI[ÊE]NCIAS DA NAT|MATEM[ÁA]TICA E SUAS)',l['t']) and tipo=='enem': LC.append((l['b'][1],l['b'][0],'x','',l))
        wq=[x for x in LC if x[2] in 'qc'];
        if not wq and atual is None: continue
        # página inteira ou duas colunas
        larg=[l for l in L if l['b'][0]<W*.4 and l['b'][2]>W*.62 and len(l['t'].strip())>30]
        duas=len(larg)<4 or any(x[1]>W*.45 for x in wq)
        cols=[(0,W/2),(W/2,W)] if duas else [(0,W)]
        topo={'enem':H*.085,'fuvest':38,'unicamp':44}[tipo];base={'enem':H*.948,'fuvest':H*.955,'unicamp':812}[tipo]
        for c0,c1 in cols:
            m=sorted([x for x in LC if c0<=x[1]+3<c1],key=lambda x:x[0]);y=topo
            for k,x in enumerate(m+[None]):
                fim=x[0]-1 if x else base
                if atual and fim-y>6: segs.append((atual,pn,R(c0,y,c1,fim),cab0))
                if x:
                    cab0=x[4]['b'][3];y=x[4]['b'][3] if x[2]!='c' else x[0]-1
                    if x[2]=='q':
                        n=x[3];atual=str(n)+(f'-{opc}' if tipo=='enem' and n<=5 and 'dia1' in nome and opc else '')
                        if atual in ordem and ordem[-1]!=atual: atual=None
                        elif atual not in ordem: ordem.append(atual)
                    elif x[2]=='c': atual='T:'+('Texto para as questões 5 e 6.' if 'responder às' in x[3] else 'Texto para as questões 19 e 19.' if 'questão 19, leia' in x[3] else x[3].strip())
                    elif x[2]=='o': opc=x[3];atual=None
                    else: atual=None
                else: cab0=None
    # 2) lê cada pedaço
    qs=collections.OrderedDict()
    for sid,pn,box,_ in segs:
        pg=d[pn];W,H=pg.rect.width,pg.rect.height;q=qs.setdefault(sid,{'num':sid,'nome':nome,'partes':[],'alts':{},'flags':[],'pag':pn+1,'nf':0,'formula':0,'boxes':[]})
        L=[l for l in linhas(pg,tipo) if box.x0-2<=l['b'][0]<box.x1 and box.y0-1<=(l['b'][1]+l['b'][3])/2<box.y1 and not cab(l,tipo)]
        q['boxes'].append((pn,list(box)))
        fig=[];bars=[]
        for i in pg.get_image_info():
            r=R(i['bbox'])&pg.rect
            if r.is_empty or r.height>H*.85 and r.width>W*.8: continue
            r2=r&box
            if not r2.is_empty and r2.get_area()>r.get_area()*.5 and r.width>9 and r.height>9: fig.append(r2)
        cinza=[]
        for g in pg.get_drawings():
            r=R(g['rect'])
            if not (box.x0-2<=r.x0 and r.x1<=box.x1+6 and r.y0>=box.y0-3 and r.y1<=box.y1+3): continue
            if r.height<2.5 and 4<r.width<70: bars.append(r)
            if r.height<3.5 and r.width>(box.width*.55): continue            # filetes
            if r.height>H*.5: continue
            if r.height<3 and r.width<45: continue
            fig.append(R(r.x0,r.y0,max(r.x1,r.x0+1),max(r.y1,r.y0+1)))
        dirt=max([l['b'][2] for l in L],default=box.x1)+4;esqt=min([l['b'][0] for l in L],default=box.x0)-14
        fig=[r for r in fig if not(r.height<13 and r.width>150) and r.x0<dirt-8 and not(r.width<26 and r.height>90)]
        F=[r&box for r in une(fig,7)];F=[r for r in F if r.width>24 and r.height>16]
        alt=[]
        for l in L:
            for z,bb in letra(l,tipo): alt.append((z,bb,l))
        novas={}
        if len(q['alts'])==len(L5):
            F=[]
            if not L: q['boxes'].pop();continue
        for z,bb,l in alt:
            if z in L5 and z not in q['alts'] and z not in novas: novas[z]=bb
        # só vale como alternativas se vier na sequência esperada
        esper=[z for z in L5 if z not in q['alts']]
        if novas and sorted(novas)!=esper[:len(novas)]: q['flags'].append('alternativas fora de ordem')
        ya=min((bb[1] for bb in novas.values()),default=9e9)-3
        if q['alts'] and not novas: ya=9e9
        # rótulos encostados nas figuras
        for _ in range(3):
            for r in F:
                for l in L:
                    b=l['b']
                    if letra(l,tipo) or (b[3]>ya and r.y1<ya+10): continue
                    if len(l['t'].strip())<=22 and b[2]-b[0]<95 and not r.contains(R(b)) and b[0]<r.x1+16 and b[2]>r.x0-16 and b[1]<r.y1+10 and b[3]>r.y0-10: r|=R(b)
        F=une(F,1)
        pasta=f'{out}/img/{nome}'
        def salva(r,suf):
            os.makedirs(pasta,exist_ok=True);p=f'{pasta}/{sid}-{suf}.png' if not sid.startswith('T:') else f"{pasta}/t{re.sub(r'[^0-9]+','_',sid)}-{suf}.png"
            pg.get_pixmap(clip=(r+(-3,-3,3,3))&pg.rect&R(box.x0,0,box.x1,H),dpi=150).save(p);return os.path.relpath(p,out)
        q.setdefault('salva',None)
        # figura não invade a linha de texto vizinha
        for r in F:
            for l in L:
                b=l['b']
                if len(l['t'].strip())>22 and b[0]<r.x1 and b[2]>r.x0:
                    if b[1]<r.y0<b[3]+3 and r.y1>b[3]+20: r.y0=b[3]+3
                    elif b[1]-3<r.y1<b[3]+3 and b[1]>r.y0+20: r.y1=b[1]-3
        # fração ou expoente empilhado: linha curtinha na mesma altura de outra linha
        pilha=False
        for l in L:
            b=l['b'];t=l['t'].strip()
            if len(t)>7 or letra(l,tipo) or any(r.contains(R(b)) for r in F) or not re.search(r'[\w+−√-]',t): continue
            for m in L:
                c=m['b']
                if m is l or len(m['t'].strip())<len(t): continue
                ov=min(b[3],c[3])-max(b[1],c[1])
                if ov>1.5 and abs(b[1]-c[1])>2.2 and b[0]>=c[0]-3 and b[0]<c[2]+14 and b[3]-b[1]<16: pilha=True;l['p']=1
        dentro=lambda l:next((r for r in F if (r+(-2,-2,2,2)).contains(pymupdf.Point((l['b'][0]+l['b'][2])/2,(l['b'][1]+l['b'][3])/2))),None)
        bl=[];jun=[]
        for l in L:
            ls=letra(l,tipo);t=tira(l,tipo)
            cont=q['alts'] and not novas
            if (novas and l['b'][3]>ya+3) or cont:
                if cont: jun.append((list(q['alts'])[-1],l,t));continue
                c=[(z,bb) for z,bb in novas.items() if bb[1]-6<=l['b'][1]+3 and bb[0]<=l['b'][0]+5]
                if c:
                    z=max(c,key=lambda z:(round(z[1][1]/6),z[1][0]))[0];jun.append((z,l,t));continue
                if q['alts']: jun.append((list(q['alts'])[-1],l,t));continue
            r=dentro(l)
            if r is not None and r.y0<ya: l['fig']=1;continue
            if t: bl.append((l['b'][1],l['b'][0],'t',l,t))
        bm=[b for b in bars if not any((x+(-3,-3,3,3)).contains(b) for x in F)]
        # barra de fração: tem texto logo acima e logo abaixo dela
        fr=[b for b in bm if any(abs(l['b'][3]-b.y0)<5 and l['b'][0]<b.x1 and l['b'][2]>b.x0 and l['b'][2]-l['b'][0]<b.width+14 for l in L) and any(abs(l['b'][1]-b.y1)<6 and l['b'][0]<b.x1 and l['b'][2]>b.x0 and l['b'][2]-l['b'][0]<b.width+14 for l in L)]
        for r in F:
            if r.y0<ya-12 or not novas and not q['alts']: bl.append((r.y0,r.x0,'f',r,''))
        bl.sort(key=lambda z:(round(z[0]/4),z[1]))
        txt='';ant=None;dirm=max([z[3]['b'][2] for z in bl if z[2]=='t'],default=box.x1)
        tam=lambda l:max(z[2] for z in l['s'] if z[0].strip())
        neg=lambda l:all(re.search('Bold|Black',z[1]) for z in l['s'] if z[0].strip())
        for y,x,ty,o,t in bl:
            if ty=='f': q['nf']+=1;txt+=f"\n\n![]({salva(o,'f%d'%q['nf'])})\n\n";ant=None;continue
            if ant is not None:
                gap=o['b'][1]-ant['b'][3];mesma=abs(o['b'][1]-ant['b'][1])<=4
                novo=gap>(4.5 if tipo!='unicamp' else 3) or (not mesma and o['b'][0]>ant['b'][0]+9 and ant['b'][2]>dirm-60)
                if not mesma and abs(tam(ant)-tam(o))>.8 and len(t)>3: novo=True
                if not mesma and neg(ant) and not neg(o) and len(ant['t'])<80 and ant['b'][2]<dirm-15: novo=True
                if not mesma and tam(ant)<=8.6 and tam(o)<=8.6 and gap<5: novo=False
                if t.startswith('•') and not mesma: novo=True
                curta=not mesma and ant['b'][2]<dirm-38 and tam(ant)>8.6
                txt+='\n\n' if novo and not mesma else '\n' if curta else ' '
                if txt.endswith(' ') and re.search(r'[a-zà-ú]- $',txt) and re.match('[a-zà-ú]',t): txt=txt[:-1] if re.match(r'(se|lo|la|los|las|me|te|nos|lhe|lhes)\b',t) else txt[:-2]
            txt+=t;ant=o
        if txt.strip(): q['partes'].append(re.sub(r'[ \u2003]+',' ',re.sub(r'\n{3,}','\n\n',txt)).strip())
        # alternativas
        for z in sorted(novas): q['alts'][z]={'l':z,'t':'','img':None}
        jun.sort(key=lambda j:(j[0],round(j[1]['b'][1]/5) if not novas or j[0] not in novas else round((j[1]['b'][1]-novas[j[0]][1])/7),j[1]['b'][0]))
        for z,l,t in jun:
            a=q['alts'].get(z)
            if a is not None: a['t']=re.sub(r'([a-zà-ú])- (?=[a-zà-ú])',lambda m:m[1]+('-' if False else ''),a['t']+' '+t).strip() if not re.match(r'(se|lo|la|los|las|me|te|nos|lhe|lhes)\b',t) else re.sub(r'-$','-',a['t'])+('' if a['t'].endswith('-') else ' ')+t;a['t']=re.sub(r'\s+',' ',a['t'])
        AF=[r for r in F if novas and r.y1>ya+4 and r.y0>=ya-12]
        fa=[b for b in fr if b.y0>ya]
        tracos=[R(g['rect']) for g in pg.get_drawings() if novas and R(g['rect']).y0>ya+3 and box.x0<=R(g['rect']).x0 and R(g['rect']).x1<=min(box.x1,dirt+2) and R(g['rect']).y1<box.y1 and 3<R(g['rect']).width<box.width*.5 and R(g['rect']).y0<max([l['b'][3] for l in L],default=0)+1]
        if AF or fa or tracos: q['flags'].append('figura ou conta na alternativa')
        for z,l,t in jun:
            if l.get('p'): q['flags'].append('fração ou expoente na alternativa')
            if ruimchr.search(t): q['flags'].append('símbolo na alternativa')
            if re.match(r'\s*(Note e adote|Massas? molar|Dados?\s*:|Dado\b)',t): q['flags'].append('nota depois das alternativas')
        fc=[b for b in fr if b.y0<ya];q['formula']+=len(fc)
        falta=re.search(r'\b(figuras?|gr[áa]ficos?|tabela|mapa|charge|tirinha|quadro|esquema|cartaz)\b',txt,re.I) and '![' not in txt
        soltos=sum(z[2]=='t' and len(z[4])<=12 and bool(re.search(r'\d',z[4])) for z in bl)>=3 or sum(z[2]=='f' for z in bl)>=3
        marca=re.search(r'destacad|sublinhad|grifad|em negrito|em it[áa]lico',txt+' '.join(t for _,_,t in jun),re.I)
        if bl and (fc or any(z[2]=='t' and z[3].get('p') for z in bl) or falta or soltos or marca or ruimchr.search(txt)):
            yb=min(ya,max(([z[3]['b'][3] if z[2]=='t' else z[3].y1 for z in bl]))+3)
            r=R(min([z[3]['b'][0] if z[2]=='t' else z[3].x0 for z in bl]),bl and min(z[0] for z in bl)-1,max([z[3]['b'][2] if z[2]=='t' else z[3].x1 for z in bl])+3,yb)
            q['partes'][-1]=f"![]({salva(r,'p%d'%len(q['partes']))})";q.setdefault('leitura',[]).append(re.sub(r'!\[\]\(.*?\)','',txt).strip());q['recorte']=1
    # 3) textos comuns
    com={k:v for k,v in qs.items() if k.startswith('T:')}
    for k,v in com.items():
        n=[int(x) for x in re.findall(r'\d+',k)];faixa=set(n) if not re.search(r'\bde \d+ a',k,re.I) and len(n)>2 or ' E ' in k.upper() and len(n)==2 and not re.search(r'\bde\b',k,re.I) else set(range(n[0],n[-1]+1))
        const=re.search('sempre que necess',k);P=[p for p in v['partes']]
        P[0]=re.sub(r'^\s*(Textos? (comum )?para (as )?quest[^\n.]*\.?|O texto abaixo será utilizado[^\n.]*\.?)\s*','',P[0],flags=re.I) if P else ''
        for m in faixa:
            if str(m) in qs: qs[str(m)].setdefault('comum',[]).append((bool(const),'\n\n'.join(P)));qs[str(m)].setdefault('lc',[]).extend(v.get('leitura',[]))
    res=[]
    for k,q in qs.items():
        if k.startswith('T:'): continue
        q['ctx']='\n\n'.join([t for c,t in q.get('comum',[]) if not c]+q['partes']+[t for c,t in q.get('comum',[]) if c]);q['alts']=[q['alts'][z] for z in L5 if z in q['alts']]
        if len(q['alts'])<len(L5): q['flags'].append('faltou alternativa')
        elif any(not a['t'] and not a['img'] for a in q['alts']): q['flags'].append('alternativa vazia')
        if ruimchr.search(q['ctx']+''.join(a['t'] for a in q['alts'])): q['flags'].append('símbolo estranho')
        if len(re.sub(r'!\[.*?\)','',q['ctx']))<25 and '![' not in q['ctx']: q['flags'].append('enunciado curto')
        q.pop('salva',None)
        ion=lambda t:re.sub(r'([₀-₉]) ([+-])(?=$|[.,;)]| e | ou )',lambda m:m[1]+{'+':'⁺','-':'⁻'}[m[2]],t)
        q['ctx']=ion(q['ctx'])
        for a in q['alts']: a['t']=ion(a['t'])
        if q['flags'] and len(q['boxes'])<5:
            from PIL import Image,ImageChops
            I=[]
            for pn,b in q['boxes']:
                r0=ext(d[pn],R(b),tipo);
                if r0 is None: continue
                pm=d[pn].get_pixmap(clip=r0,dpi=170);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
                bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda v:255 if v>40 else 0).getbbox()
                if bb and bb[3]-bb[1]>14: I.append(im.crop((max(0,bb[0]-6),max(0,bb[1]-4),min(im.width,bb[2]+6),min(im.height,bb[3]+6))))
            if I:
                C=Image.new('RGB',(max(i.width for i in I),sum(i.height for i in I)),'white');y=0
                for i in I: C.paste(i,(0,y));y+=i.height
                p=f'img/{nome}/{k}-toda.png';os.makedirs(f'{out}/img/{nome}',exist_ok=True);C.save(f'{out}/{p}')
                q['leitura']=[re.sub(r'!\[\]\(.*?\)','',q['ctx'])+' '+' '.join(a['l']+') '+a['t'] for a in q['alts'])]
                q['ctx']='\n\n'.join([t for c,t in q.get('comum',[]) if not c]+[f'![]({p})']+[t for c,t in q.get('comum',[]) if c and not ruimchr.search(t)]);q['alts']=[{'l':z,'t':f'Alternativa {z}','img':None} for z in L5];q['toda']=q['flags'];q['flags']=[]
        res.append(q)
    return res
if __name__=='__main__':
    out='saida';shutil.rmtree(out,ignore_errors=True);tot=[]
    for f in sorted(glob.glob('pdf/*-prova.pdf')):
        nome=os.path.basename(f)[:-10]
        if len(sys.argv)>1 and sys.argv[1] not in nome: continue
        qs=conv(nome,out);g=gabarito(f.replace('-prova','-gabarito'))
        for q in qs:
            q['c']=g.get(q['num'],'')
            if not q['c']: q['flags'].append('sem gabarito')
            if q['c']=='X': q['flags'].append('anulada')
        falta=[k for k in g if k not in [q['num'] for q in qs]]
        print(nome,len(qs),'gab',len(g),'ok',sum(not q['flags'] for q in qs),'faltam',falta,dict(collections.Counter(x for q in qs for x in q['flags'])),'recorte',sum('recorte' in q for q in qs),'toda',[(q['num'],q['toda']) for q in qs if 'toda' in q])
        for q in qs:
            if q['flags'] and q['flags']!=['anulada']: print('   ',q['num'],'p',q['pag'],q['flags'])
        tot+=qs
    json.dump(tot,open(out+'/questoes.json','w'),ensure_ascii=False,indent=1);print(len(tot),sum(not q['flags'] for q in tot))
