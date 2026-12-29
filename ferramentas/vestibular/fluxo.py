"""Conversor em fluxo (1 ou 2 colunas): UECE, UFPR, UEL."""
import pymupdf,re,os,json,glob,sys,collections,shutil,unicodedata
from PIL import Image,ImageChops,ImageDraw,ImageFont
from uerj import okch
MAT=re.compile(r'(?i)sublinhad|destacad|grifad|negrito|em it[áa]lico|ressaltad|underlined|in bold|subrayad|negrita|soulign|en gras|boldface|italic')
R=pymupdf.Rect
na=lambda t:unicodedata.normalize('NFD',t).encode('ascii','ignore').decode().upper()
F=dict(
 udesc=dict(cols=1,top=82,bot=24,q=re.compile(r'^\s*Quest[ãa]o\s+(\d{1,2})\b'),alt=re.compile(r'^\s*([A-E])\)'),n=5,gapa=9),
 unic=dict(cols=1,top=45,bot=60,q=re.compile(r'^\s*(\d{1,2})(?=\s|$)'),alt=re.compile(r'^\s*([a-e])\)'),n=5,gapa=7),
 unioe=dict(cols=2,top=48,bot=34,q=re.compile(r'^\s*(\d{1,2})(?:\s*\.|\s+(?=[A-ZÀ-Ú“"]))'),alt=re.compile(r'^\s*([A-Ea-e])\)'),n=5,gapa=6),
 uece=dict(cols=2,top=62,bot=42,q=re.compile(r'^\s*(\d{1,2})\.(?=\s|$)'),alt=re.compile(r'^\s*([A-D])\)'),n=4,gapa=7),
 epcar=dict(cols=2,top=46,bot=26,q=re.compile(r'^\s*(\d{1,2})\s*[-–](?=\s|$)'),alt=re.compile(r'^\s*([A-Da-d])\)'),n=4,gapa=6),
 uel=dict(cols=2,top=66,bot=28,q=re.compile(r'^\s*(\d{1,2})\s*$'),alt=re.compile(r'^\s*([A-Ea-e])\)'),n=5,gapa=11),
 ufpr=dict(cols=1,top=26,bot=30,q=re.compile(r'^\s*\*{0,2}\s*(\d{1,2})\s*[-–](?=\s|$)'),alt=re.compile(r'^\s*(?:►|▶|\uf0b4|[^\w\s(]{1,2})?\s*([A-Ea-e])\)'),n=5,gapa=5))
def preto(im):
    """UEL imprime a alternativa certa em azul: vira preto"""
    import numpy as np
    a=np.asarray(im).astype(int).copy();R_,G,B=a[...,0],a[...,1],a[...,2]
    m=(B>R_+40)&(abs(R_-G)<14)&(B>200)
    v=np.where(m,np.maximum(R_,G),0)
    for i in range(3):a[...,i]=np.where(m,v,a[...,i])
    return Image.fromarray(a.astype('uint8'))
class Doc:
    def __init__(s,f,tipo):
        s.d=pymupdf.open(f);s.c=F[tipo];s.tipo=tipo;s.L=[];s.w={};s.pe={};s.um=set()
        for pn,p in enumerate(s.d):
            W,H=p.rect.width,p.rect.height
            if tipo in('uel','unioe'):
                X=[R(l['bbox']) for b in p.get_text('dict')['blocks'] if not b['type'] for l in b['lines']]
                if sum(1 for x in X if x.x0<W/2-60 and x.x1>W/2+60 and x.y0>66 and x.y1<H-34)>=(4 if tipo=='uel' else 2):s.um.add(pn)
            for b in p.get_text('dict',flags=pymupdf.TEXTFLAGS_DICT&~pymupdf.TEXT_PRESERVE_LIGATURES)['blocks']:
                if b['type']:continue
                for l in b['lines']:
                    if abs(l['dir'][0])<.9:continue
                    t=''.join(x['text'] for x in l['spans']).replace('\t',' ')
                    r=R(l['bbox'])
                    if re.search(r'número do gabarito deste caderno|^\s*P[áa]gina \d+\s*$',t) and r.y0>H*.8:s.pe[pn]=min(s.pe.get(pn,H),r.y0-5);continue
                    if tipo=='udesc' and re.fullmatch(r'\s*\d{1,2}\s*',t) and r.y0>H*.9 and r.x0>W*.8:s.pe[pn]=r.y0-3;continue
                    if re.fullmatch(r'\s*(R\s*A\s*S\s*C\s*U\s*N\s*H\s*O|\*{1,2}\s*Quest[ãa]o (anulada|com resposta).*)\s*',t):continue
                    if not t.strip() or r.y1<s.c['top'] or r.y0>H-s.c['bot']:continue
                    c=0 if s.c['cols']==1 or pn in s.um else int((r.x0)>W/2-6)
                    s.L.append(dict(p=pn,c=c,b=r,t=t,s=[x for x in l['spans'] if x['text'].strip()]))
        s.mk=[]
        for pn,p in enumerate(s.d):
            C=[]
            for b in p.get_text('rawdict')['blocks']:
                for l in b.get('lines',[]):
                    for x in l['spans']:
                        C+=[(ch['c'],R(ch['bbox']),x['size']) for ch in x['chars'] if ch['c'].strip()]
                    tt=''.join(ch['c'] for x in l['spans'] for ch in x['chars'])
                    if re.match(r'\s*\*{1,2}\s*Quest[ãa]o (anulada|com resposta)',tt):s.mk.append((pn,R(l['bbox']),None))
            if tipo!='ufpr':continue
            par=[];MK=[y for y in C if y[0] in '►▶\u25ba'];PR=[y for y in C if y[0]==')']
            if MK:
              for c,r,z in C:
                if c in 'ABCDEabcde':
                    d=[y for y in PR if abs(y[1].y0-r.y0)<4 and -1<y[1].x0-r.x1<2.5]
                    if not d or any(y[0] not in '►▶\u25ba' and abs((y[1].y0+y[1].y1)-(r.y0+r.y1))<6 and -9<y[1].x1-r.x0<=1 and y[1] is not r for y in C):continue
                    m=[y for y in MK if abs((y[1].y0+y[1].y1)-(r.y0+r.y1))<7 and -1<r.x0-y[1].x0<22]
                    par.append((c,r,d[0][1],z,m[0][1] if m else None))
            for c,r,d,z,m in par:
                if m is None:continue
                o=[q for q in par if q[4] is None and abs(q[1].x0-r.x0)<16 and abs(q[1].y0-r.y0)<260]
                x=min(o,key=lambda q:abs(q[1].y0-r.y0))[1].x0 if o else r.x0
                s.mk.append((pn,R(m.x0-1,min(m.y0,r.y0),d.x1+.3,max(m.y1,r.y1)),(c+')',x,d.y1,z)))
            nm=sum(1 for c,_,_ in C if c in '►▶\u25ba')
            if nm!=sum(1 for q in s.mk if q[0]==pn and q[2]):print('  marca sem letra',f,pn+1,nm,sum(1 for q in s.mk if q[0]==pn and q[2]))
        # junta pedaços da mesma linha
        s.L.sort(key=lambda l:(l['p'],l['c'],round((l['b'].y0+l['b'].y1)/2/3.2),l['b'].x0));N=[]
        for l in s.L:
            if N and N[-1]['p']==l['p'] and N[-1]['c']==l['c'] and abs((N[-1]['b'].y0+N[-1]['b'].y1)/2-(l['b'].y0+l['b'].y1)/2)<3.4 and l['b'].x0>=N[-1]['b'].x0:
                a=N[-1];a['t']+=('' if l['b'].x0-a['b'].x1<1.2 else ' ')+l['t'];a['s']+=l['s'];a['b']=a['b']|l['b'];a['parts']=a.get('parts',1)+1
            else:N.append(l)
        s.L=N
        if tipo=='unioe':N[:]=[l for l in N if not('Arial-Bold' in l['s'][0]['font'] and l['s'][0]['size']>13 and l['t'].strip().isupper())]
        if tipo=='udesc':
            for l in N:l['t']=re.sub(r'(^|\s)([A-E])\s*\.\s*\(\s*\)',r'\1\2) ',l['t'])
    def col(s,p,c):
        r=s.d[p].rect;B=min(r.height-s.c['bot'],s.pe.get(p,9e9))
        if s.c['cols']==1:return R(24,s.c['top'],r.width-20,B)
        if s.tipo=='unioe':
            m=r.width/2
            if p not in s.um:return R(24,48,m-5,B) if c==0 else R(m+5,48,r.width-25.5,B)
            return R(24,48,r.width-25.5,B) if c==0 else R(r.width-23,B-.1,r.width-22,B)
        if p in s.um:return R(10,s.c['top'],r.width-20,B) if c==0 else R(r.width-21,B-.1,r.width-20,B)
        m=r.width/2;return R(14 if s.tipo=='uel' else 24,s.c['top'],m-(7 if s.tipo=='uel' else 5 if s.tipo=='epcar' else 1),B) if c==0 else R(m+1,s.c['top'],r.width-18,B)
    def caixas(s,a,b):
        """a,b = (p,c,y) → lista de caixas"""
        out=[];nc=s.c['cols'];i=a[0]*nc+a[1];f=b[0]*nc+b[1]
        for k in range(i,f+1):
            r=s.col(k//nc,k%nc);r=R(r.x0,a[2] if k==i else r.y0,r.x1,b[2] if k==f else r.y1)
            if r.y1-r.y0>3:out.append((k//nc,r))
        return out
    def img(s,cx,dpi=140,limpa=None):
        I=[]
        for p,r in cx:
            pg=s.d[p];pm=pg.get_pixmap(clip=r,dpi=dpi);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
            k=dpi/72
            for m in s.mk:
                if m[0]==p and m[1].intersects(r):
                    q=m[1];dr=ImageDraw.Draw(im);dr.rectangle([(q.x0-r.x0)*k-1,(q.y0-r.y0)*k,(q.x1-r.x0)*k,(q.y1-r.y0)*k],fill='white')
                    if m[2]:
                        c,x,yb,z=m[2];ft=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',round(z*k))
                        dr.text(((x-r.x0)*k,(yb-z*.215-r.y0)*k),c,font=ft,fill=(20,20,20),anchor='ls')
            if s.tipo=='uel':im=preto(im)
            bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda v:255 if v>40 else 0).getbbox()
            if bb and bb[3]-bb[1]>5:I.append(im.crop((0,max(0,bb[1]-5),im.width,min(im.height,bb[3]+6))))
        if not I:return None
        w=max(i.width for i in I);h=sum(i.height for i in I);o=Image.new('RGB',(w,h),'white');y=0
        for i in I:o.paste(i,(0,y));y+=i.height
        bb=ImageChops.difference(o,Image.new('RGB',o.size,'white')).convert('L').point(lambda v:255 if v>40 else 0).getbbox()
        return o.crop((max(0,bb[0]-8),0,min(o.width,bb[2]+8),o.height))
    def linhas(s,cx):
        return [l for p,r in cx for l in s.L if l['p']==p and r.x0-2<=(l['b'].x0+min(l['b'].x1,l['b'].x0+20))/2<=r.x1 and r.y0-1<=(l['b'].y0+l['b'].y1)/2<=r.y1]
    def fig(s,cx):
        n=0
        for p,r in cx:
            pg=s.d[p]
            n+=sum((R(i['bbox'])&r).get_area()>150 for i in pg.get_image_info())
            for g in s.des(p):
                if g.intersects(r) or r.contains(g.tl):
                    if g.width>.92*r.width and g.height<3:continue
                    n+=1
        return n
    def des(s,p):
        if p not in s.w:
            W=s.d[p].rect.width;s.w[p]=[g for g in (R(x['rect']) for x in s.d[p].get_drawings() if not(x.get('fill')==(1,1,1) and x['type']=='f')) if (g.width>3 or g.height>3) and g.width<.8*W and g.height<.6*s.d[p].rect.height and not(g.width<3 and g.height>.5*s.d[p].rect.height)]
        if s.tipo=='unic':s.w[p]=[g for g in s.w[p] if not(g.x0<56 and g.x1<56)]
        if s.tipo=='unioe':s.w[p]=[g for g in s.w[p] if not(g.width>240 and 18<g.height<27)]
        if s.tipo=='udesc':s.w[p]=[g for g in s.w[p] if not(g.width>400 and g.height<18)]
        return s.w[p]
def limpo(t):
    t=re.sub(r'(\w)\u00ad\s*(?=[a-zà-ú])',r'\1',t).replace('\u00ad','-')
    return re.sub(r'\s+([.,;:?!])(?=\s|$)',r'\1',re.sub(r'\s+',' ',t)).strip()
CLIT=set('se lo la los las lhe lhes me te nos vos o a os as no na lo-á'.split());PREF=set('ex pré pós recém não vice meio bem mal além sem anti auto contra inter sub super porta guarda técnico sócio socio econômico político físico'.split())
def hif(t):
    f=lambda m:m[1]+('-' if m[2].lower() in CLIT or m[1].lower() in PREF else '')+m[2]
    return re.sub(r'([^\W\d_]+)- (?=[a-zà-ú])([a-zà-ú]+)',f,t)
def prova(f,tipo,nome,OUT,marca=None):
    D=Doc(f,tipo);c=D.c;os.makedirs(f'{OUT}/img/{nome}',exist_ok=True)
    # começos de questão
    Q=[];ult=0;L=D.L
    for i,l in enumerate(L):
        m=c['q'].match(l['t'])
        if not m:continue
        n=int(m[1]);x=l['b'].x0-D.col(l['p'],l['c']).x0
        if x>30 and tipo=='uece' or x>(62 if tipo=='udesc' else 40):continue
        if tipo in('uel','unic') and 'Bol' not in l['s'][0]['font']:continue
        if tipo=='unic' and (l['s'][0]['text'].strip()!=str(n) or x>30):continue
        b=l['s'][0]
        if tipo=='uece' and not(b['flags']&16 or 'Bold' in b['font'] or b['size']>9.5):continue
        if not 1<=n<=90:continue
        # tem alternativa A logo depois?
        ok=False
        for k in L[i+1:i+90]:
            if c['q'].match(k['t']) and k['b'].x0-D.col(k['p'],k['c']).x0<12 and int(c['q'].match(k['t'])[1])==n+1:break
            a=c['alt'].match(k['t'])
            if a and a[1].upper()=='A':ok=True;break
            if c['q'].match(k['t']) and tipo=='uece' and k['s'][0]['flags']&16 and len(k['t'])>4 and k['b'].x0-D.col(k['p'],k['c']).x0<8:break
        if not ok:continue
        Q.append((i,n))
    melhor=[]
    for st in [k for k,(i,n) in enumerate(Q) if n==1] or [0]:
        seq=[]
        for i,n in Q[st:]:
            if not seq or n==seq[-1][1]+1:seq.append((i,n))
            elif n<seq[-1][1] and n>=50 and any(a==n for _,a in seq) and seq[-1][1]>=58 and tipo not in('uel','epcar'):seq.append((i,n))
            elif seq[-1][1]<n<=seq[-1][1]+3:seq.append((i,n))
        if len(seq)>=len(melhor):melhor=seq
    seq=melhor
    vist=collections.Counter();qs=[];sobra=[];ini0=(L[0]['p'],L[0]['c'],L[0]['b'].y0-3)
    pos=lambda l,d=-3:(l['p'],l['c'],l['b'].y0+d)
    fimant=None;soltas=[]
    for z,(i,n) in enumerate(seq):
        j=seq[z+1][0] if z+1<len(seq) else len(L)
        if tipo=='uel':
            w=[k for k in range(i,j) if re.match(r'\s*Alternativa\s+correta',L[k]['t'])]
            if w:com_ini=w[0];S=L[i:w[0]]
            else:S=L[i:j]
        else:S=L[i:j]
        A={}
        for k,l in enumerate(S):
            a=c['alt'].match(l['t'])
            if a and a[1].upper() not in A and (a[1].upper()=='A' or chr(ord(a[1].upper())-1) in A):
                A[a[1].upper()]=k
            # várias na mesma linha
            if a and tipo:
                for m in re.finditer(r'(?<=\s)([B-Eb-e])\)',l['t'][a.end():]):
                    if m[1].upper() not in A and chr(ord(m[1].upper())-1) in A and l.get('parts',1)>1:A[m[1].upper()]=k
        fl=[];lat=0
        ul=chr(64+c['n'])
        if len(A)<c['n']:
            e=len(S)-1;fl.append('alt %d'%len(A))
            if tipo!='uece' and {m[1].upper() for l in S for m in re.finditer(r'(?:^|[\s►])([A-Ea-e])\)',l['t'])}>=set('ABCDE'[:c['n']]):fl=[];lat=1
            if lat and tipo in('udesc','unic'):
                A[ul]=max([k for k,l in enumerate(S) if re.search(r'(?:^|\s)([A-Ea-e])\)',l['t']) and (tipo=='udesc' or l['b'].x0<80 and re.match(r'\s*[a-e]\)',l['t']))] or [len(S)-1])
                e=A[ul]
        if lat or not fl:
         if len(A)>=c['n'] or tipo in('udesc','unic'):
            e=A[ul];x0=S[e]['b'].x0
            while e+1<len(S):
                u,v=S[e],S[e+1]
                if (u['p'],u['c'])==(v['p'],v['c']):
                    if v['b'].y0-u['b'].y1>=c['gapa'] or v['b'].x0<x0+7 or v['b'].x0>x0+45:break
                elif not(x0-S[e]['b'].x0<=0 and 8<v['b'].x0-D.col(v['p'],v['c']).x0-(x0-D.col(S[A[ul]]['p'],S[A[ul]]['c']).x0)<40 and v['t'].strip()[:1].islower()):break
                e+=1
        if tipo=='udesc' and not fl:
            PARA=re.compile(r'(?i)\s*(texto\s+\d|textos?\b|.*quest[õo]es\s+\d|for?mul[áa]rio|fomul|tabela peri|reda[çc][ãa]o\b|vestibular 20|filosofia|sociologia)')
            while e+1<len(S) and not PARA.match(S[e+1]['t']) and not re.match(r'\s*(I\.|II\.)',S[e+1]['t']):e+=1
        a=pos(S[0]);prox=pos(L[i+len(S)],-7) if tipo=='uel' and i+len(S)<len(L) else pos(L[j]) if j<len(L) else (S[-1]['p'],S[-1]['c'],S[-1]['b'].y1+4)
        b=(S[e]['p'],S[e]['c'],S[e]['b'].y1+3)
        if tipo=='udesc':b=(b[0],b[1],min(prox[2]-1 if prox[:2]==b[:2] and prox[2]>b[2] else b[2],b[2]+12) if prox[:2]==b[:2] else b[2]+12)
        # alternativa final com figura
        dl=S[e]
        for g in [R(x['bbox']) for x in D.d[dl['p']].get_image_info()]+D.des(dl['p']):
            cc=D.col(dl['p'],dl['c'])
            if cc.contains(g.tl) and g.y0<b[2]+3 and g.y1>b[2]-2 and g.height<230 and g.width<.9*cc.width:
                lim=prox[2] if prox[:2]==b[:2] else cc.y1
                b=(b[0],b[1],min(lim,max(b[2],g.y1+4)))
        for g in [R(x['bbox']) for x in D.d[b[0]].get_image_info()]:
            if D.col(b[0],b[1]).contains(g.tl) and g.height>25 and g.width>25 and g.y0<b[2]-4 and g.y1>b[2]+7 and g.height<600:fl.append('fig cortada')
        for g in [R(x['bbox']) for x in D.d[a[0]].get_image_info()]:
            if D.col(a[0],a[1]).contains(g.tl) and g.height>25 and g.width>25 and g.y0<a[2]-7 and g.y1>a[2]+7 and g.height<600:fl.append('fig invade')
        cx=D.caixas(a,b);T=D.linhas(cx);full=' '.join(l['t'].strip() for l in T)
        if tipo=='uel':prox=b
        r1=D.caixas(b,prox);TR=D.linhas(r1);tr=' '.join(l['t'].strip() for l in TR)
        mult=vist[n];vist[n]+=1
        q=dict(num=n,vez=mult,pg=a[0]+1,area='',fl=fl,txt=full,why=[],i=z)
        mk=[];cer=None
        if tipo=='ufpr':
            for l in T:
                for s in l['s']:
                    if re.search(r'[►▶\u25ba\uf0b4\uf075\uf034]',s['text']) :
                        t0=s['text'];k=re.search(r'[►▶\u25ba\uf0b4\uf075\uf034]',t0).start();w=(s['bbox'][2]-s['bbox'][0])/max(1,len(t0))
                        x1=min([y['bbox'][0] for y in l['s'] if y['bbox'][0]>s['bbox'][0]+2] or [s['bbox'][2]]) if len(t0.strip())==1 else s['bbox'][0]+w*(k+1)
                        mk.append((l['p'],R(s['bbox'][0]+w*k-1,s['bbox'][1]-1,x1,s['bbox'][3]+1)))
                        m=re.search(r'[►▶\u25ba\uf0b4\uf075\uf034]\s*([A-Ea-e])\)',l['t']);cer=(cer or '')+(m[1].upper() if m else '?')
            q['c']=cer
        rec=[];
        fig=D.fig(cx);zz=collections.Counter(round(s['size'],0) for l in T for s in l['s'] for _ in s['text']).most_common(1)[0][0]
        peq=[1 for l in T for s in l['s'] if s['size']<zz-1.6 and re.search(r'\w',s['text']) and not re.search(r'(?i)dispon|http|adaptad|acesso|fonte',l['t']) and not(tipo=='unic' and len(l['t'])>25 and max(z['size'] for z in l['s'])<zz-1.6)]
        sup=[1 for l in T for s in l['s'] if s['flags']&1]
        simb=[1 for l in T for s in l['s'] if not okch.match(re.sub('[►▶\u25ba]','',s['text'])) or re.search(r'(?i)symbol|math|euclid|mt.?extra|wingd',s['font'])]
        q['why']=[k for k,v in dict(fig=fig,peq=peq,sup=sup,sb=simb,mt=MAT.search(full)).items() if v]+['lat']*lat
        q['cx']=[(p,list(r)) for p,r in cx];q['mk']=[(p,list(r)) for p,r in mk]
        # texto
        E=[];al={};cur=None
        for l in T:
            t=l['t']
            m=c['alt'].match(t)
            if l is T[0]:t=c['q'].sub('',t,1)
            if m and A.get(m[1].upper()) is not None:
                r=re.split(r'(?:^|\s)[►▶\u25ba\uf0b4]?\s*([A-Ea-e])\)',t)
                for y,w in zip(r[1::2],r[2::2]):
                    y=y.upper();cur=y;al[y]=w.strip()
            elif cur:al[cur]+=' '+t.strip()
            else:E.append((l,t.strip()))
        if lat and tipo=='unic':
            o=[k for k,l in enumerate(T) if re.match(r'\s*[a-e]\)',l['t'])]
            if o and all(k in o for k in range(o[0],len(T))):
                al={}
                for l in T[o[0]:]:
                    r=re.split(r'(?:^|\s)([a-e])\)',l['t'])
                    for y,w in zip(r[1::2],r[2::2]):al[y.upper()]=w.strip()
                if len(al)==5 and 'lat' in q['why']:q['why'].remove('lat')
        s='';ant=None
        for l,t in E:
            if ant is not None:
                g=l['b'].y0-ant['b'].y1 if (l['p'],l['c'])==(ant['p'],ant['c']) else 0
                nl=g>3.6 or re.match(r'(?:[IVX]+\s*[.\-–)]|\(\s*\)|\d\s*[.)]|[•–])\s',t)
                if s.endswith('\u00ad'):s=s[:-1]+('\n\n' if nl else '')
                else:s+='\n\n' if nl else ' '
            s+=t;ant=l
        q['ctx']='\n\n'.join(limpo(x) for x in s.split('\n\n'));q['alts']=[dict(l=k,t=limpo(v),img=None) for k,v in sorted(al.items())]
        if tipo=='unic':
            q['ctx']=hif(q['ctx']);q['txt']=hif(q['txt'])
            for x in q['alts']:x['t']=hif(x['t'])
        if len(al)!=c['n'] or any(not x['t'] for x in q['alts']) or len(q['ctx'])<12:q['why'].append('vazio')
        neg=[1 for l in T[1:] for s in l['s'] if (s['flags']&18 or re.search('Bold|Italic|Oblique',s['font']))]
        q['neg']=len(neg)
        if tipo=='uel':
            rest=L[i+len(S):j];tx=' '.join(l['t'].strip() for l in rest);m=re.search(r'Alternativa\s+correta\s*:?\s*([a-eA-E])\b',tx);q['c']=m[1].upper() if m else None
            m=re.search(r'program[áa]tico\s*:?\s*(.*?)(?:Justificativa|$)',tx);q['cont']=m[1][:200] if m else ''
            h=[k for k,l in enumerate(rest) if re.search(r'(?i)quest[õo]es\s+(de\s+)?\d+\s*(a|e)\s*\d+|quest[õo]es\s+\d+$',l['t'].strip()) and 'Com base' not in l['t']]
            r1=[];tr='';D_f=0
            if h and j<len(L):
                k=h[0]-(1 if re.match(r'\s*quest',rest[h[0]]['t']) else 0);r1=D.caixas(pos(rest[k],-4),pos(L[j],-7));tr=' '.join(l['t'].strip() for l in rest[k:])
        qs.append(q);soltas.append(dict(dep=z,cx=[(p,list(r)) for p,r in r1],txt=tr,fig=D.fig(r1)))
    ini=D.caixas(ini0,pos(L[seq[0][0]]));soltas.insert(0,dict(dep=-1,cx=[(p,list(r)) for p,r in ini],txt=' '.join(l['t'] for l in D.linhas(ini)),fig=0))
    return D,qs,soltas
if __name__=='__main__':
    for f in sorted(glob.glob('zz/uece-*-prova.pdf')+glob.glob('zz/ufpr*.pdf')):
        t=os.path.basename(f)[:4];nome=re.match(r'\w+-\d+(-\d(?=-))?',os.path.basename(f))[0]
        D,qs,so=prova(f,t,nome,'s_'+t)
        N=collections.Counter(q['num'] for q in qs)
        print(nome,len(qs),'max',max(N),'faltam',[i for i in range(1,max(N)+1) if i not in N],'rep',[k for k,v in N.items() if v>1],'fl',[(q['num'],q['fl']) for q in qs if q['fl']],'c',collections.Counter(q.get('c') if len(q.get('c') or '')<2 else 'multi' for q in qs) if t=='ufpr' else '','why',collections.Counter(w for q in qs for w in q['why']))
