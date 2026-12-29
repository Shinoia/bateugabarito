import sys,re,os,json,glob,collections,shutil
from fluxo import *
import gu,gabuece
DISC=[('LINGUA PORTUGUESA','Português','Linguagens'),('LITERATURA','Literatura','Linguagens'),('MATEMATICA','Matemática','Matemática'),('EDUCACAO FISICA','Educação Física','Linguagens'),('FISICA','Física','Ciências da Natureza'),('QUIMICA','Química','Ciências da Natureza'),('BIOLOGIA','Biologia','Ciências da Natureza'),('HISTORIA','História','Ciências Humanas'),('GEOGRAFIA','Geografia','Ciências Humanas'),('FILOSOFIA','Filosofia','Ciências Humanas'),('SOCIOLOGIA','Sociologia','Ciências Humanas'),('LINGUA ESPANHOLA','Espanhol','Linguagens'),('LINGUA FRANCESA','Francês','Linguagens'),('LINGUA INGLESA','Inglês','Linguagens'),('ESPANHOL','Espanhol','Linguagens'),('FRANCES','Francês','Linguagens'),('INGLES','Inglês','Linguagens'),('ALEMAO','Alemão','Linguagens'),('ITALIANO','Italiano','Linguagens'),('JAPONES','Japonês','Linguagens'),('POLONES','Polonês','Linguagens'),('COMPREENSAO','Português','Linguagens')]
LING={'Espanhol','Francês','Inglês','Alemão','Italiano','Japonês','Polonês'}
N2={x[1]:x[2] for x in DISC}
FIXO={'ufpr-2019':[(9,'História'),(18,'Química'),(27,'Biologia'),(36,'Matemática'),(48,'Português'),(54,'Literatura'),(63,'Física'),(72,'Geografia'),(77,'Filosofia'),(82,'Sociologia')],
'ufpr-2020':[(9,'Biologia'),(18,'Matemática'),(27,'História'),(36,'Física'),(48,'Português'),(54,'Literatura'),(63,'Química'),(68,'Filosofia'),(77,'Geografia'),(82,'Sociologia')],
'ufpr-2021':[(4,'Inglês'),(12,'Português'),(16,'Literatura'),(22,'História'),(28,'Geografia'),(34,'Biologia'),(40,'Física'),(44,'Filosofia'),(50,'Matemática'),(56,'Química'),(60,'Sociologia')],
'ufpr-2022':[(4,'Polonês'),(10,'Biologia'),(16,'Matemática'),(22,'História'),(28,'Física'),(36,'Português'),(40,'Literatura'),(46,'Química'),(50,'Filosofia'),(56,'Geografia'),(60,'Sociologia')],
'epcar-2021':[(16,'Inglês'),(32,'Português'),(48,'Matemática')],'epcar-2024':[(16,'Português'),(32,'Matemática'),(48,'Inglês')],'epcar-2025':[(16,'Inglês'),(32,'Matemática'),(48,'Português')],'epcar-2026':[(16,'Inglês'),(32,'Matemática'),(48,'Português')],
'ufpr-2024':[(9,'Matemática'),(18,'Física'),(27,'Química')]}
CONT=[(r'(?i)filosof|eixo tem|epistemol|logos|teatro do mundo','Filosofia'),(r'(?i)ci[êe]ncias sociais|movimentos? socia|indiv[íi]duo, ident|homem/natureza|pol[íi]tica/estado|mudan[çc]a/transf|ind[úu]stria cu','Sociologia'),(r'(?i)linguíst|lingu[íi]s|localizar e|liter[áa]ri|expressiv|intertext|infer[êe]ncias|conhecimento pr[ée]vio|coes[ãa]o|figuras de|coordena[çc][ãa]o e sub|sintetizar|poss[íi]veis leituras|chegar a concl','Português'),(r'(?i)conjuntos num|n[úu]meros racionais|fun[çc][õo]es, eq|geometria','Matemática'),(r'(?i)el[ée]tric|ondulat|quantidade de mov|mec[âa]nica|fluidos e|flu[íi]dos e|[óo]ptica|ac[úu]stic|movimento circ|leis de newton|termodin|f[íi]sica|equil[íi]brio est','Física'),(r'(?i)materiais e rad|tabela|liga[çc][õo]es|massa molar|estequio|subst[âa]ncias|rea[çc][õo]es|l[íi]quidos e|compostos de|oxida|termoqu|eletroqu|solu[çc][õo]es|estrutura at|cin[ée]tica|pol[íi]meros','Química'),(r'(?i)sa[úu]de e|ecologia|biologia|gen[ée]tica|evolu[çc]|embriol|zoolog|seres vivos','Biologia'),(r'(?i)hist[óo]ria d[ae] arte|arte |arte$|arte\.|barroco|modernis|renascimento|pintura|arquitetura|art[íi]stic|multicultur','Artes'),(r'(?i)mundo |hist[óo]ria|idade m|iluminismo|crise do sistema','História'),(r'(?i)dom[íi]nios|din[âa]mic|geopol|impactos|g[êe]nese|orienta[çc]|urbaniz|homem e a nat|elementos nat|clim[áa]t|religios|espa[çc]o geo|processos sociais|geogr|caracter[íi]sticas|movimentos da terra','Geografia')]
def cont(q):
    t=q['txt']+' '+' '.join(x[1] for x in q.get('com',[]) if isinstance(x,tuple));c=q.get('cont','')
    if len(re.findall(r'(?i)\b(the|of|and|is|to|according)\b',t))>9 and len(re.findall(r'(?i)\b(de|que|uma|para|os)\b',t))<14 or re.search(r'“[A-Z][^”]*\b(the|of|is)\b[^”]*”',t):return 'Inglês'
    for p,d in CONT:
        if re.search(p,c):return d
    return 'Literatura' if not c.strip(' .:') else ''
def cab(D,cx):
    """acha título de matéria (linha só com o nome) → (disc, area, pos da linha)"""
    a=None
    for l in D.linhas([(p,R(r)) for p,r in cx]):
        t=re.sub(r'^PROVA [IVX]+ *','',re.sub(r'[^A-Z ]','',na(l['t'])).strip()).strip()
        for k,d,ar in DISC:
            if t==k or t in(k+' TEXTO',k+' TEXTO I') or (k.startswith('LINGUA') and re.fullmatch(k+r'( E LITERATURA.*)?( BRASILEIRA)?',t)):a=(d,ar,l);break
    return a
def faz(f,tipo,nome,OUT,rel):
    D,qs,so=prova(f,tipo,nome,OUT);S={s['dep']:s for s in so};disc=('','');textos=[];av=[]
    for z in range(-1,len(qs)):
        if z>=0:
            q=qs[z];q['disc'],q['area']=disc;q['com']=[]
            for a,b in FIXO.get(nome,[]):
                if q['num']<=a:q['disc'],q['area']=b,N2[b];break
            for t in textos:
                if t['fx']:
                    if q['num'] in t['fx'] and (t['disc']==disc[0] or tipo in('udesc','unic') or tipo=='ufpr' and disc[0] not in LING):q['com'].append(t)
                elif tipo in('uece','epcar'):
                    u=[x for x in textos if not x['fx']]
                    if t is u[-1] or (disc[0]=='Português' and t.get('rot') and re.search(r'(?i)texto[s]?\s*(?:\d\s*(?:,|e)\s*)*'+t['rot'],q['txt'])):q['com'].append(t)
        s=S.get(z)
        if not s:continue
        if tipo=='uel' and z<0:continue
        cx=[(p,R(r)) for p,r in s['cx']];h=cab(D,cx)
        if h:
            if (h[0],h[1])!=disc:textos=[]
            disc=(h[0],h[1]);l=h[2]
            fim=cx[-1];cx=D.caixas((l['p'],l['c'],l['b'].y1+(6 if tipo=='uece' else 2)),(fim[0],0 if D.c['cols']==1 or fim[1].x0<D.d[fim[0]].rect.width/2-5 else 1,fim[1].y1))
        T=D.linhas(cx);t=' '.join(l['t'].strip() for l in T).strip()
        if len(t)<40 and not(s['fig'] and not h and t):
            continue
        fx=None
        if tipo=='epcar' and z<0:
            k=next((i for i,l in enumerate(D.linhas(cx)) if l['p']>0 and re.match(r'\s*(Direction|TEXTO? I\b)',l['t'])),None)
            if k is not None:
                T=D.linhas(cx)[k:];l=T[0];cx=D.caixas((l['p'],l['c'],l['b'].y0-3),(cx[-1][0],0 if cx[-1][1].x0<D.d[cx[-1][0]].rect.width/2-5 else 1,cx[-1][1].y1));t=' '.join(l['t'].strip() for l in T)
        if tipo=='epcar':
            m=re.search(r'questions?\s+(\d+)(?:\s*(?:to|and|-)\s*(\d+))?',t[:200])
            if m:
                fx=set(range(int(m[1]),int(m[2] or m[1])+1))
                if 'texts I' in t[:60] or len(t)<90:continue
            elif 'COMANDO DA AERON' in t[:80] or t.startswith('*'):continue
        elif tipo in('ufpr','uel','udesc','unic'):
            if tipo=='udesc':
                mm=re.search(r'(?i)quest[õo]es\s+(\d+)\s*(?:a|e|,)\s*(\d+)',t);mt=re.match(r'(?i)\s*texto (\d)',t)
                t='questões %s a %s '%mm.groups()+t if mm else t if mt else re.sub(r'\d','',t)
                if mt:fx={x['num'] for x in qs[z+1:] if re.search(r'(?i)texto\s*'+mt[1],x['txt'])}|{qs[z+1]['num']} if z+1<len(qs) else None
            n=[int(x) for x in re.findall(r'(?<![\d/])\d{1,2}(?![\d/])',t[:150])];nx=qs[z+1]['num'] if z+1<len(qs) else 99
            n=[x for x in n if nx<=x<=90]
            if fx:pass
            elif n:fx=set(range(n[0],(n[1] if len(n)>1 and n[1]>n[0] else n[0])+1))
            elif disc[0] in LING and len(t)>300 and 'anulada' not in t[:60]:fx=set(range(nx,91))
            else:av.append(('sem faixa',nx,t[:110]));continue
        else:
            m=re.search(r'(?i)quest(?:ões|ão)(?: de)?(?: n[úu]meros?)?\s*((?:\d\d(?:\s*,\s*|\s*e\s*|\s*a\s*)?)+)',t[:400])
            if m:
                n=[int(x) for x in re.findall(r'\d\d',m[1])]
                if n and n[0]>qs[z]['num'] if z>=0 else n:fx=set(range(n[0],n[-1]+1)) if ' a ' in m[1] else set(n)
            if not fx and disc[0] not in LING|{'Português','Química'}:av.append(('solta',disc[0],qs[z]['num'] if z>=0 else 0,t[:120]));qs[z]['fl'].append('sobra') if z>=0 else 0;continue
            if not fx and disc[0]=='Química' and not re.search('(?i)dados que podem|massa',t):av.append(('solta',disc[0],qs[z]['num'],t[:120]));qs[z]['fl'].append('sobra');continue
        im=D.img(cx)
        if im is None:continue
        nm=f'img/{nome}/c{z+1}.png';im.save(f'{OUT}/{nm}');rt=re.search(r'(?i)^texto\s*(\d|I+)\b',t)
        textos.append(dict(img=nm,txt=re.sub('[►▶\u25ba]','',t),fx=fx,rot=rt[1] if rt else None,disc=disc[0]))
    for q in qs:
        q['com']=[(t['img'],t['txt']) for t in q['com']];d=q['disc'];w=set(q['why'])
        q['txt']=re.sub(r'(?<=\d )AA ','',re.sub('[►▶\u25ba]','',q['txt']))
        if tipo=='uel':d=q['disc']=cont(q)
        if tipo in('udesc','unic','unioe') and q['fl']==[]:q['txt']=re.sub(r'^\s*(Quest[ãa]o\s*)?\d+\s*','',q['txt'])
        ex=(d=='Matemática' or d in('Física','Química') and re.search(r'\d',q['txt']) or 'sup' in w) if tipo in('udesc','unic','unioe') else d=='Matemática' or d in('Física','Química','Biologia') and re.search(r'\d',q['txt']) or d in('Japonês','Polonês','Alemão') or (tipo=='uece' and (d in LING or d=='Português') and q['neg']) or (tipo=='ufpr' and d in LING|{'Português'} and 'sup' in w)
        cur=sum(1 for x in q['ctx'].split('\n\n') if len(x)<26 and not re.search(r'[.:;?!,]$',x))
        if w or ex or cur>=3 or q['vez']>0 and False:
            im=D.img([(p,R(r)) for p,r in q['cx']],150,[(p,R(r)) for p,r in q['mk']])
            if im is None:q['fl'].append('sem img');continue
            nm=f"img/{nome}/{q['num']}-{q['vez']}-toda.png";im.save(f'{OUT}/{nm}');q['ctx']=f'![]({nm})';q['toda']=1
            q['alts']=[dict(l=x,t=f'Alternativa {x}',img=None) for x in 'ABCDE'[:D.c['n']]]
        for k in('cx','mk','why','neg'):q.pop(k,None)
    return qs,av
if __name__=='__main__':
    tipo=sys.argv[1];OUT='s_'+tipo;pad=sys.argv[2] if len(sys.argv)>2 else '';T=json.load(open(OUT+'/t.json')) if pad and os.path.exists(OUT+'/t.json') else {}
    if not pad:shutil.rmtree(OUT,ignore_errors=True)
    for f in sorted(glob.glob(f'zz/{tipo}-*prova*.pdf')):
        nome=re.match(r'\w+-\d+(-\d(?=-))?',os.path.basename(f))[0]
        if pad not in nome:continue
        qs,av=faz(f,tipo,nome,OUT,0);g={}
        if tipo=='uece':
            G=gu.gab(f.replace('prova','gabarito'));LL={'Espanhol':'esp','Francês':'fra','Inglês':'ing'}
            if not G:
                o,_=gabuece.le(f.replace('prova','gabarito'));C={}
                for n,dd,v in o[0][1]:
                    k='esp' if 'Espanh' in dd else 'fra' if 'Franc' in dd else 'ing' if 'Ingl' in dd else None;v0=v[0] if v[0] in 'ABCD' else 'X'
                    if k:C[(k,n)]=v0
                    else:
                        for k in('esp','fra','ing'):C[(k,n)]=v0
                G=C
            for q in qs:q['c']=G.get((LL.get(q['disc'],'esp'),q['num']))
            u=[n for n in range(1,78) if len({G.get((k,n)) for k in('esp','fra','ing')})>1 and n<min([q['num'] for q in qs if q['disc'] in LING]+[90])]
            if u:print('GAB DIVERGE ENTRE IDIOMAS',nome,u)
        if tipo=='epcar':
            G={}
            for l in gabuece.linhas(pymupdf.open(f.replace('prova','gabarito'))[0]):
                m=re.match(r'(\d\d) (\w+) \d\d \w+ \d\d \w+$',l)
                if m:G[int(m[1])]=m[2]
            assert len(G)==48,len(G)
            for q in qs:q['c']=G[q['num']]
        if tipo=='uel':
            G={};d=pymupdf.open(f.replace('prova','gabarito'))
            for p in d:
                for l in gabuece.linhas(p):
                    for a,b in re.findall(r'(?<!\d)(\d{1,2}) ([A-E]|\*)(?= |$)',l):G[int(a)]=b
            print('tabela',len(G),'diverge do comentário',[(q['num'],q['c'],G.get(q['num'])) for q in qs if G.get(q['num'])!=q['c']])
            for q in qs:
                q['c']=G.get(q['num']) if G.get(q['num'])==q['c'] else None;q['disc']=cont(q);q['area']=''
        T[nome]=dict(q=qs,g=g);os.makedirs(OUT+'/p',exist_ok=True);json.dump(T[nome],open(f'{OUT}/p/{nome}.json','w'),ensure_ascii=False)
        ok=[q for q in qs if q['c'] and q['c'] in 'ABCDE' and not q['fl']]
        print(nome,len(qs),'ok',len(ok),'toda',sum('toda' in q for q in ok),collections.Counter(q['disc'] for q in qs).most_common(20),'sem com',[q['num'] for q in ok if q['disc'] in LING|{'Português'} and not q['com']],'fl',[(q['num'],q['fl'],q['c']) for q in qs if q['fl'] or not q['c'] or q['c'] not in 'ABCDE'])
        for a in av:print('   ',a)
    T={os.path.basename(f)[:-5]:json.load(open(f)) for f in sorted(glob.glob(OUT+'/p/*.json'))}
    json.dump(T,open(OUT+'/t.json','w'),ensure_ascii=False)
