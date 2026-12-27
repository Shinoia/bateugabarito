"""Junta as questões novas em Concursos Nacionais (C-BR), sempre no fim. Uso: python3 exporta.py  (lê saida/q.json; índice de partida = HEAD do repo)"""
BASE='/home/claude/nac/pronto/dados/br/indice.json'  # índice de partida (vazio = começa do zero)
import json,re,os,shutil,subprocess,hashlib,random,unicodedata,collections
from PIL import Image
RP='/root/sites/bateugabarito';S='drive';shutil.rmtree(S,ignore_errors=True);os.makedirs(S)
META={ # nome: (órgão, cargo, ano, banca, categoria)
'bacen-2024-bas':('Banco Central','Analista (conhecimentos básicos)',2024,'CEBRASPE','Bancos'),
'bacen-2024-eco':('Banco Central','Analista: Economia e Finanças',2024,'CEBRASPE','Bancos'),
'bacen-2024-ti':('Banco Central','Analista: Tecnologia da Informação',2024,'CEBRASPE','Bancos'),
'inss-2022-bas':('INSS','Técnico do Seguro Social (básicos)',2022,'CEBRASPE','Governo Federal'),
'inss-2022-esp':('INSS','Técnico do Seguro Social (específicos)',2022,'CEBRASPE','Governo Federal'),
'bb-2022-a':('Banco do Brasil','Escriturário: Agente Comercial',2022,'CESGRANRIO','Bancos'),
'bb-2022-b':('Banco do Brasil','Escriturário: Agente Comercial',2022,'CESGRANRIO','Bancos'),
'bb-2022-c':('Banco do Brasil','Escriturário: Agente Comercial',2022,'CESGRANRIO','Bancos'),
'bb-2022-ti':('Banco do Brasil','Escriturário: Agente de Tecnologia',2022,'CESGRANRIO','Bancos'),
'bb-2021-ti':('Banco do Brasil','Escriturário: Agente de Tecnologia',2021,'CESGRANRIO','Bancos')}
def bonito(t):
    t=re.sub(r'\s+',' ',t).strip();t=re.sub(r'^(?i:cargo)(?: \d+)?: ','',t)
    if 'BÁSICOS' in t: return 'Conhecimentos básicos: '+('Agente, Escrivão e Papiloscopista' if '15, 16' in t else 'Perito')
    t=t.title().replace(' De ',' de ').replace('/Área',': Área').replace(' – Área',': Área')
    t=re.sub(r'Perito Criminal Federal: Área (\d+): (.*)',r'Perito: \2',t);t=re.sub(r'Perito Criminal Federal: Área (\d+)$',r'Perito: Área \1',t);return t.replace('Policial Federal','Policial Federal')
for n,t in json.load(open('pf.json')).items(): META[n]=('Polícia Federal',bonito(t),int(n.split('-')[1]),'CEBRASPE','Polícias e Bombeiros')
BL={'1':'Infraestrutura, Exatas e Engenharia','2':'Tecnologia, Dados e Informação','3':'Ambiental, Agrário e Biológicas','4':'Trabalho e Saúde do Servidor','5':'Educação, Saúde e Direitos Humanos','6':'Setores Econômicos e Regulação','7':'Gestão Governamental','8':'Nível Intermediário'}
for b,t in BL.items():
    META[f'cnu-2024-b{b}m']=('CNU','Conhecimentos gerais (blocos 1 a 7)' if b!='8' else 'Bloco 8: '+t,2024,'CESGRANRIO','Governo Federal');META[f'cnu-2024-b{b}t']=('CNU',f'Bloco {b}: {t}',2024,'CESGRANRIO','Governo Federal')
for a in(2017,2024):
    for c,t in {'101':'Enfermeiro do Trabalho','102':'Engenheiro de Segurança do Trabalho','103':'Médico do Trabalho','201':'Auxiliar de Enfermagem do Trabalho' if a==2017 else 'Técnico em Segurança do Trabalho','202':'Técnico em Segurança do Trabalho'}.items(): META[f'cor-{a}-{c}']=('Correios',t,a,'IADES','Governo Federal')
for x in 'abc': META['bb-2021-'+x]=('Banco do Brasil','Escriturário: Agente Comercial',2021,'CESGRANRIO','Bancos');
def enf(n):
    t=subprocess.run(['pdftotext','-layout',f'pdf/{n}-gab.pdf','-'],capture_output=True,text=True).stdout
    m=re.search(r'ÊNFASE \d+: (.+)',t);t=re.sub(r'\s+',' ',m[1]).strip().title() if m else ''
    return re.sub(r'\b(De|Da|Do|Das|Dos|E|Em)\b',lambda m:m[0].lower(),t).replace(' – ',': ',1)
AREA=[(r'Enferm','Enfermagem'),(r'Segurança do Trab','Fundamentos de Segurança do Trabalho'),(r'Sistemas|Dados','Informática'),(r'Economia','Economia e Finanças'),(r'Administração','Administração'),(r'Geof|Geolog','Geologia e Geofísica'),(r'Química','Química'),(r'Logística','Logística e Transportes'),(r'Ambiental','Meio Ambiente'),(r'Elétrica|Eletrônica|Instrumenta','Elétrica e Instrumentação'),(r'Mecânica|Caldeiraria|Inspeção','Mecânica e Inspeção'),(r'Operação','Operação e Processos'),(r'Engenharia|Edifica','Engenharia')]
AREAQ={}
for f in sorted(os.listdir('pdf')):
    n=f[:-4]
    if not n.startswith('pet-') or n.endswith('gab'): continue
    e=enf(n);a=int(n[4:8]);niv='Nível superior' if a==2021 else 'Nível técnico'
    META[n]=('Petrobras',f'{niv}: '+(e or 'conhecimentos básicos'),a,'CEBRASPE','Governo Federal')
    if e: AREAQ[n]=next(d for r,d in AREA if re.search(r,e))
BN={'2012':['Administração','Análise de Sistemas: Desenvolvimento','Análise de Sistemas: Suporte','Arquitetura','Arquivologia','Biblioteconomia','Comunicação Social','Contabilidade','Direito','Economia','Engenharia','Psicologia','Técnico Administrativo'],
'2024':['Administração','Análise de Sistemas: Cibersegurança','Análise de Sistemas: Desenvolvimento','Análise de Sistemas: Suporte','Arquitetura e Urbanismo','Arquivologia Digital','Ciências Contábeis','Ciência de Dados','Comunicação Social','Direito','Economia','Engenharia','Psicologia Organizacional']}
def arbn(c): return next((d for r,d in[('Sistemas|Dados','Informática'),('Contá|Contab','Contabilidade'),('Arquitetura','Arquitetura e Urbanismo'),('Arquivo','Arquivologia'),('Economia','Economia e Finanças'),('Psicologia','Psicologia'),('Técnico','Conhecimentos Gerais')] if re.search(r,c)),c)
for a,v in BN.items():
    for k,c in enumerate(v,1): META[f'bn-{a}-{k:02d}']=('BNDES',c if c.startswith('Técnico') else ('Analista: ' if a=='2024' else 'Profissional Básico: ')+c,int(a),'CESGRANRIO','Bancos')
def tj(t):
    t=re.sub(r'(?i)^cargo \d+: ','',t);nivel='Técnico' if re.match('T',t) else 'Analista'
    if re.search('DIREITO$',t): x='Direito'
    elif re.search('ADMINISTRAÇÃO$',t): x='Administração'
    elif 'ESPECIALIDADE' in t: x=t.split('ESPECIALIDADE:')[1].strip().replace(' – RAMO: ',': ').replace(' – (RAMO: ',': ').replace(' (RAMO: ',': ').replace(')','').title()
    else: x='Área '+('Judiciária' if 'JUDICIÁRIA' in t.split('ÁREA')[1] else 'Administrativa')
    return nivel+': '+re.sub(r'\b(De|Da|Do|E|Em)\b',lambda m:m[0].lower(),x)
ARJ=[('Biblioteconomia','Biblioteconomia'),('Fisioterapia','Fisioterapia'),('Odontologia','Odontologia'),('Psicologia','Psicologia'),('Enfermagem','Enfermagem'),('Medicina','Medicina'),('Pedagogia','Pedagogia'),('Comunicação','Comunicação Social'),('Contadoria','Contabilidade'),('Arquitetura','Arquitetura e Urbanismo'),('Engenharia','Engenharia'),('Telecom','Elétrica e Instrumentação'),('Sistemas|Suporte|Informática','Informática'),('Taquigrafia','Língua Portuguesa')]
JUD=json.load(open('jud.json'))
for n,t in JUD.items():
    p,a,k=n.split('-');o={'mpu':'MPU','stj':'STJ','trf':'TRF 1ª Região'}[p]
    if 'BÁSICOS' in t:
        c={'mpu-2018-abas':'Analista: Direito','mpu-2018-tbas':'Técnico: Administração','trf-2017-mbas':'Técnico (básicos)','trf-2017-sbas':'Analista (básicos)'}.get(n) or ('Técnico' if a=='2018' and k[0] in '456' else 'Analista')+' (básicos)'
        if p=='mpu': c+=' (básicos)'
    else:
        c=tj(t);d=next((d for r,d in ARJ if re.search(r,c)),None)
        if d: AREAQ[n]=d
    META[n]=(o,c,int(a),'CEBRASPE','Tribunais')
for k,c in {'bas':'Especialista (básicos)','comp':'Especialista (complementares)','a1':'Especialista: Área 1','a2':'Especialista: Área 2','a3':'Especialista: Área 3','a4':'Especialista: Área 4'}.items():
    META['anv-2024-'+k]=('Anvisa',c,2024,'CEBRASPE','Governo Federal')
    if k!='bas': AREAQ['anv-2024-'+k]='Informática' if k=='a4' else 'Vigilância Sanitária'
META['anv-2016-bas']=('Anvisa','Técnico Administrativo (básicos)',2016,'CEBRASPE','Governo Federal');META['anv-2016-esp']=('Anvisa','Técnico Administrativo',2016,'CEBRASPE','Governo Federal')
def disc(q):
    n=q['nome']
    if n in AREAQ: return AREAQ[n]
    if n.startswith('bn-'):
        a,k=n.split('-')[1:];c=BN[a][int(k)-1];i=q['num']
        if q['disc'].startswith('Língua Estrangeira'): return 'Língua Inglesa' if 'Ingl' in q['disc'] else 'Língua Espanhola'
        if a=='2024' and i<=20: return 'Conhecimentos Gerais'
        if i>(35 if a=='2024' else 30) and not(c.startswith('Técnico') and i<=58): return arbn(c)
    return q['disc']
PROVA={'bb-2021-a':' (prova A)','bb-2021-b':' (prova B)','bb-2021-c':' (prova C)','bb-2022-a':' (prova A)','bb-2022-b':' (prova B)','bb-2022-c':' (prova C)'}
Q=[q for q in json.load(open('saida/q.json')) if not q['flags']];Q.sort(key=lambda q:q['nome'].split('-')[0] in('mpu','stj','trf'))
try: base=json.loads(subprocess.run(['cat',BASE],capture_output=True,text=True,check=True).stdout)
except Exception: base={'prova':'C-BR','titulo':'Concursos Nacionais','uf':'BR','porParte':100,**{k:[] for k in('ids','areas','discs','orgaos','cats','anoQ')}}
na=lambda t:unicodedata.normalize('NFD',t).encode('ascii','ignore').decode().lower()
feitas={};tot=0
def img(p,pid):
    global tot
    if p in feitas: return feitas[p]
    dest=f'img/concursos/br/{pid}';os.makedirs(f'{RP}/{dest}',exist_ok=True);n=os.path.basename(p)[:-4];im=Image.open('saida/'+p).convert('RGB')
    if im.width>1100: im=im.resize((1100,round(im.height*1100/im.width)),Image.LANCZOS)
    c=max(im.resize((60,60)).getdata(),key=lambda c:max(c)-min(c));cor=max(c)-min(c)>40;f=f'{dest}/{n}.png'
    (im.quantize(64) if cor else im.convert('L').quantize(12)).save(f'{RP}/{f}',optimize=True);tot+=os.path.getsize(f'{RP}/{f}');feitas[p]=f;return f
REP=[];L=[];vis=set(base['ids']);rep=set()
for q in Q:
    q['disc']=disc(q);org,cargo,ano,banca,cat=META[q['nome']];pid=hashlib.md5(q['nome'].encode()).hexdigest()[:8];i=f"C-BR-{pid}-{q['num']}"
    if i in vis:
        rep.add(re.sub(r'\W','',na(re.sub(r'\]\(.*?\)','',q['ctx'])+''.join(a['t'] for a in q['alts']))));continue
    if '![' not in q['ctx'] or 1: pass
    k=re.sub(r'\W','',na(re.sub(r'\]\(.*?\)','',q['ctx'])+''.join(a['t'] for a in q['alts'])))
    if k in rep: REP.append((q['nome'],q['num']));continue
    rep.add(k)
    ctx=re.sub(r'(!\[[^\]]*\])\((.*?)\)',lambda m:f'{m[1]}({img(m[2],pid)})',q['ctx'])
    L.append({'id':i,'ano':ano,'num':q['num'],'area':q['disc'],'disc':q['disc'],'ctx':ctx,'intro':'','alts':q['alts'],'c':q['c'],'fonte':f"{org} {ano} · {banca} · {cargo}{PROVA.get(q['nome'],'')}, questão {q['num']}",'orgao':f'{org} · {cargo}','cat':cat})
n0=len(base['ids']);ini=-(-n0//100)*100;vaga=ini-n0
for k,f in(('ids',lambda q:q['id']),('areas',lambda q:q['area']),('discs',lambda q:q['disc']),('orgaos',lambda q:q['orgao']),('cats',lambda q:q['cat']),('anoQ',lambda q:q['ano'])):
    base[k]+=[{'ids':'','anoQ':0}.get(k,'—')]*vaga+[f(q) for q in L]
base['total']=len(base['ids']);base['anos']=sorted(set(base['anoQ'])-{0})
if not base.get('amostra'):
    random.seed('BR');am=[]
    for org in('INSS','Banco do Brasil','Banco Central','Banco do Brasil','INSS'):
        c=[j for j,q in enumerate(L) if q['orgao'].startswith(org) and '![' not in q['ctx'] and '**' not in q['ctx'] and 'Tecnologia' not in q['orgao'] and 80<len(q['ctx'])<420 and j not in am];am.append(random.choice(c))
    base['amostra']=sorted(am);json.dump({'porParte':100,'amostra':{'C-BR':base['amostra']}},open(f'{S}/config-conc-br.json','w'))
    for j in base['amostra']: print('amostra',j,L[j]['fonte'],'|',L[j]['ctx'][-160:].replace('\n',' '))
os.makedirs(f'{RP}/dados/concursos/br',exist_ok=True);json.dump(base,open(f'{RP}/dados/concursos/br/indice.json','w'),ensure_ascii=False,separators=(',',':'))
for p in range(0,len(L),100): json.dump(L[p:p+100],open(f'{S}/conc-br-parte-{(ini+p)//100+1:03d}.json','w'),ensure_ascii=False,separators=(',',':'))
E=json.load(open(f'{RP}/dados/concursos/estados.json'));val=[i for i in base['ids'] if i];E['BR']={'total':len(val),'concursos':len({i.rsplit('-',1)[0] for i in val}),'atalhos':[]}
json.dump(E,open(f'{RP}/dados/concursos/estados.json','w'),ensure_ascii=False,indent=0)
json.dump(L,open('saida/final.json','w'),ensure_ascii=False)
print('repetidas fora',collections.Counter(a for a,_ in REP));print(len(L),'novas; total',len(val),'posições',base['total'],'img MB',round(tot/1e6,1),collections.Counter(q['orgao'] for q in L))
