import pymupdf,re,json,os,shutil,csv,io,subprocess
from PIL import Image,ImageChops
R=pymupdf.Rect;P='pdf/';B='pdf/bateugabarito-ita-'
DOC=[]
for a in(2016,2017,2018):
    for d in('fisica','ingles','portugues','matematica','quimica'):DOC.append((a,d,[P+f'ita-{a}-{d}-prova.pdf']))
for a in(2019,2021,2022,2023,2024,2025):DOC.append((a,None,[P+f'ita-{a}-prova.pdf']))
DOC.append((2020,None,[B+f'2020-1fase-prova-parte{i}.pdf' for i in(1,2,3)]));DOC.append((2026,None,[B+f'2026-1fase-prova-parte{i}.pdf' for i in(1,2)]))
def linhas(pg,cache):
    if os.path.exists(cache):return json.load(open(cache))
    W=[w for w in pg.get_text('words')]
    if len(W)>40 and re.search('[Qq]uest(ão|ões)',' '.join(w[4] for w in W)) and sum('�' in w[4] for w in W)<len(W)*.05:
        L={}
        for w in W:L.setdefault((w[5],w[6]),[]).append(w)
        L=[[min(w[0] for w in v),min(w[1] for w in v),max(w[2] for w in v),max(w[3] for w in v),' '.join(w[4] for w in sorted(v))] for v in L.values()]
        # junta pedaços da mesma linha
        L.sort(key=lambda l:(round(l[1]/4),l[0]));O=[]
        for l in L:
            if O and abs(O[-1][1]-l[1])<4 and l[0]>=O[-1][2]-2:O[-1]=[O[-1][0],min(O[-1][1],l[1]),l[2],max(O[-1][3],l[3]),O[-1][4]+' '+l[4]]
            else:O.append(l)
    else:
        pm=pg.get_pixmap(dpi=200);pm.save('/tmp/o.png');s=subprocess.run(['tesseract','/tmp/o.png','-','-l','por+eng','--psm','4','tsv'],capture_output=True,text=True).stdout
        L={};k=72/200
        for r in csv.DictReader(io.StringIO(s),delimiter='\t',quoting=csv.QUOTE_NONE):
            if r['level']=='5' and r['text'].strip():L.setdefault((r['block_num'],r['par_num'],r['line_num']),[]).append(r)
        O=[]
        for v in L.values():
            x=[int(r['left']) for r in v];y=[int(r['top']) for r in v]
            O.append([min(x)*k,min(y)*k,max(int(r['left'])+int(r['width']) for r in v)*k,max(int(r['top'])+int(r['height']) for r in v)*k,' '.join(r['text'] for r in v)])
    O.sort(key=lambda l:(l[1],l[0]));json.dump(O,open(cache,'w'),ensure_ascii=False);return O
COM2=re.compile(r'(?i)^\W*(observe a tirinha|a tirinha a seguir|a quest[aã]o \d+ refere)')
COM=re.compile(r'(?i)^\W*((as|para (responder )?(as|às)|leia|considere|responda|texto).{0,60}quest(ões|oes|ão)\b.{0,12}\d+)')
SEC=re.compile(r'(?i)^\W*(f[ií]sica|portugu[eê]s|ingl[eê]s|matem[aá]tica|qu[ií]mica|l[ií]ngua (portuguesa|inglesa)|boa prova.*|rascunho.*|.*mat[eé]ria cota.*)\W*$')
def crop(pg,y0,y1):
    if y1-y0<8:return None
    pm=pg.get_pixmap(clip=R(0,y0,pg.rect.width,y1),dpi=190);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
    bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda v:255 if v>60 else 0).getbbox()
    if not bb or bb[3]-bb[1]<10:return None
    # tira número de página solto embaixo
    g=im.convert('L').point(lambda v:255 if v<150 else 0);h=im.height
    lin=[g.crop((0,i,im.width,i+1)).getbbox() for i in range(h)]
    u=max(i for i in range(h) if lin[i]);t=u
    while t>0 and lin[t]:t-=1
    v=t
    while v>0 and not lin[v]:v-=1
    cx=g.crop((0,t,im.width,u+1)).getbbox()
    if y1>pg.rect.height*.85 and u-t<34 and cx[2]-cx[0]<45 and t-v>(12 if '2019' in str(pg.parent.name) else 38) and v>0:im=im.crop((0,0,im.width,v+6));bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda q:255 if q>60 else 0).getbbox()
    return im.crop((max(0,bb[0]-10),max(0,bb[1]-6),min(im.width,bb[2]+10),min(im.height,bb[3]+8)))
def sobe(pg,y):
    y0=max(0,y-40);pm=pg.get_pixmap(clip=R(0,y0,pg.rect.width,y+4),dpi=144,colorspace=pymupdf.csGRAY);im=Image.frombytes('L',(pm.width,pm.height),pm.samples)
    r=[im.crop((0,i,pm.width,i+1)).getextrema()[0]<150 for i in range(pm.height)]
    c=round((y-y0)*2);bl=[i for i in range(pm.height) if not r[i]]
    if not bl:return y
    return y0+min(bl,key=lambda i:abs(i-c)*(1 if i<=c else .6))/2
def pilha(I):
    I=[i for i in I if i]
    if not I:return None
    c=Image.new('RGB',(max(i.width for i in I),sum(i.height for i in I)+6*len(I)),'white');y=0
    for i in I:c.paste(i,(0,y));y+=i.height+6
    return c
if __name__=='__main__':
    shutil.rmtree('t',ignore_errors=True);os.makedirs('t');os.makedirs('ocr',exist_ok=True);T=[]
    for ano,disc,fs in DOC:
        ds=[pymupdf.open(f) for f in fs];pgs=[p for d in ds for p in d];M=[]
        LL=[]
        for i,pg in enumerate(pgs):
            L=linhas(pg,f'ocr/{ano}-{disc}-{i}.json');H=pg.rect.height;pe=H-20
            for l in L:
                if re.fullmatch(r'\W*\d{1,2}\W*',l[4]) and l[1]>H*.88 and l[0]>pg.rect.width*.4 and l is L[-1]:pe=min(pe,(l[1]+l[3])/2-(7 if l[3]-l[1]>15 else 5))
            LL.append((L,pe))
            for l in L:
                t=l[4]
                m=re.match(r'\W*Quest[ãa]o\s*(\d+)',t)
                if m:M.append((i,l[1]-3,'q',int(m[1])))
                elif re.search(r'(?i)dissertativ|caderno de solu|^\W*(instru[cç][oõ]es para )?(a )?reda[cç][aã]o',t):M.append((i,l[1]-3,'fim',0))
                elif (COM.match(t) or COM2.match(t)) and l[1]<pe:M.append((i,l[1]-3,'c',t))
                elif SEC.match(t):M.append((i,l[1]-3,'s',t))
        M=[(m[0],sobe(pgs[m[0]],m[1]))+m[2:] for m in M]
        M.sort(key=lambda m:m[:2]);com=[];nq=[];pasta=f't/{ano}'+(f'-{disc}' if disc else '');os.makedirs(pasta)
        for k,m in enumerate(M):
            if m[2]=='fim' and nq:break
            if m[2] in('s','fim'):continue
            fim=M[k+1][:2] if k+1<len(M) else (len(pgs)-1,LL[-1][1]);pe=[];tx=[]
            for p in range(m[0],fim[0]+1):
                a=m[1] if p==m[0] else 15;b=min(LL[p][1],fim[1] if p==fim[0] else 1e9)
                pe.append(crop(pgs[p],a,b));tx+=[l[4] for l in LL[p][0] if a-1<=l[1]<b-1]
            im=pilha(pe)
            if m[2]=='c':
                n=[int(x) for x in re.findall(r'\d+',m[3])] or [13,16]
                if len(n)==1:n=n*2
                im.save(f'{pasta}/c{len(com)}.png');com.append((n,m[3],im.size,' '.join(tx)))
            else:
                if nq and m[3]!=nq[-1]+1 and not(m[3]==1):print('  pulo',ano,disc,nq[-1],'->',m[3])
                if m[3] in nq:print('  repetida',ano,disc,m[3]);continue
                nq.append(m[3]);im.save(f'{pasta}/{m[3]}.png');s=' '.join(tx)
                T.append(dict(ano=ano,disc=disc,num=m[3],txt=s,size=im.size,alt=len(set(re.findall(r'\b([A-E]) ?\(',s))),pags=fim[0]-m[0]+1,pg=m[0]+1))
        print(ano,disc,len(nq),nq[:1],nq[-1:],[ (c[0],c[1][:70],c[2]) for c in com]);T+= [dict(ano=ano,disc=disc,com=i,nums=c[0],frase=c[1],txt=c[3],size=c[2]) for i,c in enumerate(com)]
    json.dump(T,open('t/t.json','w'),ensure_ascii=False)
    print('sem 5 alternativas',[(q['ano'],q['disc'],q['num'],q['alt']) for q in T if 'num' in q and q['alt']<5])
    print('altas',[(q['ano'],q['disc'],q['num'],q['size']) for q in T if 'num' in q and q['size'][1]>1900])
