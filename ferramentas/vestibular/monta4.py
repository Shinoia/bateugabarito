import sys,re,os,json,glob,shutil,pymupdf,monta
from fluxo import *
OUT='s_unioe';shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT+'/p')
NM={'Geo':'Geografia','His':'História','Fil':'Filosofia','Soc':'Sociologia','Bio':'Biologia','Fís':'Física','Mat':'Matemática','Quí':'Química'}
T={}
for y in range(2021,2027):
    t=pymupdf.open(f'n4/{y}/unioeste-{y}-gabarito.pdf')[0].get_text().split('2ª Etapa')[1];G={};d=None
    assert 'Definitivo' in pymupdf.open(f'n4/{y}/unioeste-{y}-gabarito.pdf')[0].get_text()
    for l in t.split('\n'):
        m=re.match(r'(\d\d)\s*=\s*(\S+)',l.strip())
        if m:G[int(m[1])]=(d,m[2].replace('**',''))
        elif l.strip()[:3] in NM:d=NM[l.strip()[:3]]
    nome=f'unioeste-{y}';p=f'n4/{y}/{nome}-tarde-prova.pdf'
    fx=[];
    for n in sorted(G):
        if fx and fx[-1][1]==G[n][0]:fx[-1]=(n,G[n][0])
        else:fx.append((n,G[n][0]))
    monta.FIXO[nome]=fx
    qs,av=monta.faz(p,'unioe',nome,OUT,0)
    for q in qs:
        lim=lambda t:re.sub(r'\xad\s*','',t)
        q['ctx']=lim(q['ctx']);q['txt']=lim(q['txt'])
        for a in q['alts']:a['t']=lim(a['t'])
        q['disc'],v=G[q['num']];q['c']=v if re.fullmatch('[A-E]',v) else None
    T[nome]=dict(q=qs,g={})
    N=[q['num'] for q in qs]
    print(nome,len(G),fx,'n',len(qs),'faltam',[i for i in G if i not in N],'toda',sum('toda' in q for q in qs),'com',[(q['num'],len(q['com'])) for q in qs if q['com']],'ruins',[(q['num'],q['fl'],G[q['num']][1]) for q in qs if q['fl'] or not q['c']])
    for w in av:print('    ',str(w)[:200])
json.dump(T,open(OUT+'/t.json','w'),ensure_ascii=False)
