import json,re,os,unicodedata,shutil,collections
from PIL import Image
RP='/root/sites/bateugabarito';S='drive';shutil.rmtree(S,ignore_errors=True);os.makedirs(S)
Q=[q for q in json.load(open('saida/questoes.json')) if not q['flags'] and q['c'] in 'ABCDE' and q['c']]
D={'P':('Linguagens','Português'),'I':('Linguagens','Inglês'),'G':('Ciências Humanas','Geografia'),'H':('Ciências Humanas','História'),'S':('Ciências Humanas','Filosofia'),'M':('Matemática','Matemática'),'F':('Ciências da Natureza','Física'),'Q':('Ciências da Natureza','Química'),'B':('Ciências da Natureza','Biologia')}
MAT={'fuvest-2025-v1':'PGPHPPSHPPPGHHIMMFFQQFFQGGIIBBBFFPBPPPPPIIPPMBBGGGGMGGBQQQFQFFQQQPBGMMBQQFMMMPGHGPPPPPHGHH',
'fuvest-2026-v1':'PPMMMMMPSPPPGGPPGMPHHPGGIIGQGMQQGGGMMGHPHHPPHPSPHHHGGHMBBIIFFQQBBIQIIBFFFMFFFBBBBQQBBBPHPP',
'unicamp-2021-biologicas':'P'*12+'I'*8+'B'*8+'QQQQFQQQ'+'M'*12+'F'*8+'H'*8+'G'*7+'S',
'unicamp-2021-exatas':'P'*12+'I'*8+'M'*12+'F'*8+'Q'*8+'B'*8+'H'*8+'G'*7+'H'}
for k,v in MAT.items(): assert len(v)==(90 if 'fuv' in k else 72),(k,len(v))
AP={'regular':'','ppl':'reaplicação/PPL','belem':'prova de Belém, Ananindeua e Marituba','reaplicacao':'reaplicação'}
na=lambda t:unicodedata.normalize('NFD',t).encode('ascii','ignore').decode().lower()
seen={};sets=collections.defaultdict(list);tot=0
def limpa(t): return re.sub(r'\s+',' ',re.sub(r'[\[\]()*]|§§','',t)).strip()[:1500]
def img(p,dest):
    global tot
    os.makedirs(f'{RP}/{dest}',exist_ok=True);n=re.sub(r'[^\w-]','',os.path.basename(p)[:-4]);im=Image.open('saida/'+p).convert('RGB')
    if im.width>1100: im=im.resize((1100,round(im.height*1100/im.width)),Image.LANCZOS)
    c=max(im.resize((60,60)).getdata(),key=lambda c:max(c)-min(c));cor=max(c)-min(c)>40;b=f'{RP}/{dest}/{n}'
    (im.quantize(64) if cor else im.convert('L').quantize(12)).save(b+'.png',optimize=True);im.save(b+'.jpg',quality=80,optimize=True)
    fora,fica=(b+'.png',b+'.jpg') if os.path.getsize(b+'.jpg')<os.path.getsize(b+'.png')*.8 else (b+'.jpg',b+'.png')
    os.remove(fora);tot+=os.path.getsize(fica);return os.path.relpath(fica,RP)
ordem={'enem-2024-regular':0,'enem-2024-ppl':1,'enem-2025-regular':2,'enem-2025-belem':3,'enem-2025-reaplicacao':4,'enem-2026-regular':5}
def ch(q):
    n=q['nome'];return (ordem.get(n.rsplit('-dia',1)[0],0),n,int(re.match(r'\d+',q['num'])[0]),q['num'])
dup=[]
for q in sorted(Q,key=ch):
    n=q['nome'];tipo,ano=n.split('-')[:2];ano=int(ano);num=int(re.match(r'\d+',q['num'])[0])
    k=re.sub(r'\W+','',na(re.sub(r'!\[.*?\]\(.*?\)','',q['ctx'])+' '.join(q.get('leitura') or [])+''.join(a['t'] for a in q['alts'])))
    if len(k)>120 and k in seen: dup.append((n,q['num'],seen[k]));continue
    seen[k]=n+q['num']
    if tipo=='enem':
        ap=n.split('-')[2];a='Linguagens' if num<=45 else 'Ciências Humanas' if num<=90 else 'Ciências da Natureza' if num<=135 else 'Matemática'
        disc={'ingles':'Inglês','espanhol':'Espanhol'}.get(q['num'].split('-')[-1],a);id_=f"ENEM-{ano}-"+('' if ap=='regular' else ap+'-')+q['num']
        fonte=f"Inep · ENEM {ano}"+(f" · {AP[ap]}" if AP[ap] else '')+f" · {'1º dia, caderno 1 azul' if 'dia1' in n else '2º dia, caderno 5 amarelo'}, questão {num}"
    else:
        a,disc=D[MAT[n][num-1]];x=n.split('-')[2]
        id_=f"FUVEST-{ano}-{num}" if tipo=='fuvest' else f"UNICAMP-{ano}-{x}-{num}"
        fonte=f"FUVEST {ano}, 1ª fase, prova V1, questão {num}" if tipo=='fuvest' else f"UNICAMP {ano}, 1ª fase, prova de {'Biológicas e Saúde' if x=='biologicas' else 'Humanas, Artes e Exatas'}, questão {num}"
    alt=limpa(' '.join((q.get('leitura') or [])));dest=f"img/{tipo}/{ano}{'' if tipo=='fuvest' or tipo=='enem' and n.split('-')[2]=='regular' else '-'+n.split('-')[2]}/{q['num']}"
    if '/tq' in q['ctx'] or re.search(r'/t_',q['ctx']): pass
    ctx=re.sub(r'!\[\]\((.*?)\)',lambda m:f"![{'Texto da imagem: '+alt if alt and re.search(r'-(p\d+|toda)\.png$',m[1]) and '/t_' not in m[1] else ''}]({img(m[1],dest if '/t_' not in m[1] else dest.rsplit('/',1)[0]+'/comum')})",q['ctx'])
    ctx=ctx.replace('§§','');assert q['c'] in [z['l'] for z in q['alts']]
    sets[tipo].append({'id':id_,'ano':ano,'num':num,'area':a,'disc':disc,'ctx':ctx,'intro':'','alts':[{'l':z['l'],'t':z['t'],'img':None} for z in q['alts']],'c':q['c'],'fonte':fonte,'tipo':'multipla'})
print('repetidas fora',dup)
for t,L in sets.items():
    f=f'{RP}/dados/{t}/indice.json';ix=json.load(open(f));base=os.popen(f'cd {RP} && git show HEAD:dados/{t}/indice.json').read();ix=json.loads(base)
    n0=len(ix['ids']);ini=-(-n0//100)*100;assert not set(ix['ids'])&{q['id'] for q in L}
    ix['anoQ']=[int(i.split('-')[1]) for i in ix['ids']]+[0]*(ini-n0)+[q['ano'] for q in L]
    ix['ids']+=['']*(ini-n0)+[q['id'] for q in L];ix['areas']+=['—']*(ini-n0)+[q['area'] for q in L];ix['discs']+=['—']*(ini-n0)+[q['disc'] for q in L]
    ix['total']=len(ix['ids']);ix['questoes']=sum(1 for i in ix['ids'] if i);ix['anos']=sorted(set(ix['anoQ'])-{0});assert len({i for i in ix['ids'] if i})==ix['questoes']
    json.dump(ix,open(f,'w'),ensure_ascii=False,separators=(',',':'))
    for p in range(0,len(L),100): json.dump(L[p:p+100],open(f'{S}/{t}-parte-{(ini+p)//100+1:03d}.json','w'),ensure_ascii=False,separators=(',',':'))
    print(t,n0,'→',ix['questoes'],'posições',ix['total'],collections.Counter((q['disc']) for q in L))
print('img MB',tot/1e6);json.dump(sets,open('saida/final.json','w'),ensure_ascii=False)
bad=[q['id'] for L in sets.values() for q in L if re.search(r'[\ue000-\uf8ff\u0b00-\u0dff\u1200-\u137f\ufffd]',re.sub(r'!\[.*?\]\(','',q['ctx'])+''.join(a['t'] for a in q['alts']))];print('símbolos',bad)
