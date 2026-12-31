"""Arruma o nome de órgãos e cargos dos concursos nos índices: acento, sigla, erro de digitação e órgão trocado.
Pode rodar de novo quando entrar prova nova. Não mexe em id, posição nem gabarito."""
import json, glob, re, sys, unicodedata
AC = """acervo administração administradora aeronáutica agrícola agronômica agrônomo agrônoma agropecuária agrário água alemão ambulância análise análises antropólogo aperfeiçoamento aquático área áreas arrecadação artística artístico assistência audiovisual auxílio básica básico básicos básicas bibliotecário bilíngue biológicas biólogo bioquímico cálculo capelão cardiologia cartográfica cartório católico cênicas cibersegurança ciência ciências cível clínicas clínica comércio comissário computação comunicação concessões conservação construção contábeis contábil criminalística criminalístico deficiência delegação delegações depositário dentística direção econômicas econômico econômicos edificações educação elétrica elétricas eletromecânico eletrônica eletrônico eletrotécnica eletrotécnico entrância especialização estagiário estágio estatística estatístico estratégicos evangélico execução escrivão escriturário farmácia farmacêutico fazendário finanças fiscalização física físicas físico formação francês função genética geofísica geográficas geógrafo geológica geólogo gestão governança graduação gráfica gráficas gráfico habilitação hidráulico hidrossanitário história histórico infância informação informações informática inglês inspeção instalações instrumentação intérprete intermediário investigação judiciária judiciário jurídica jurídico justiça língua lógicas logística manhã manutenção máquinas marítimo matemática matemático mecânica mecânico médica médico médio mobilização móvel música músico músicos nível oceanógrafo operação orçamento organização órgão ostensiva patrimônio pedagógica pedagógico penitenciário petróleo plásticas polícia políticas pós português praça praças preservação produção programação proteção pública públicas público química químicas químico qualificação rádio regulação relações remoção residência restauração sanitária sanitário sanitarista saúde secretário segurança séries serviço serviços sociólogo substituição subestação técnica técnicas técnico técnicos tecnólogo telecomunicação telecomunicações telemática temporário topógrafo trânsito turismólogo turístico voluntário voluntários construção zoológico negócio específicos admissão documentação digitalização município serviçal sênior""".split()
sem = lambda s: unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode()
MAPA = {sem(w): w for w in AC if sem(w) != w}
MAPA |= {'mandatos': 'mandados', 'excucao': 'execução', 'hidralico': 'hidráulico', 'hidrosanitario': 'hidrossanitário', 'juridiciaria': 'judiciária', 'sodado': 'soldado', 'aartes': 'artes', 'desing': 'design', 'progamacao': 'programação', 'auxliar': 'auxiliar', 'ortoga': 'outorga', 'combates': 'combatentes', 'diretor': 'diretor',
  'autocad': 'AutoCAD', 'libras': 'Libras', 'acre': 'Acre', 'tocantins': 'Tocantins', 'goiania': 'Goiânia', 'ceres': 'Ceres', 'jatai': 'Jataí', 'porangatu': 'Porangatu', 'pm': 'PM', 'peb': 'PEB', 'ti': 'TI', 'tic': 'TIC', 'tv': 'TV', 'cad': 'CAD', 'cam': 'CAM', 'gis': 'GIS'}
SIGLA = 'dmae amlurb smsu sme sms sempla semed semsa semad semec semtas semtur sefin sdhds smf emprel prodabel iprem iplan comlurb idaf tcm pge pgm cfs samu upa cmdca comdica seplag ijf acadepol prts qpc qpe'.split()
CARGO = {  # nome da capa, conferido pela prova
  'Especialista inform tecnicas culturas e desportivas i educacao fisica esportes': 'Especialista em informações técnicas, culturais e desportivas I: educação física e esportes',
  'Agente de portaria': None, 'Analista de sistema judiciario': 'Analista de sistemas judiciário', 'Profissionais de engenharia arquitetura agronomia e geologia engenharia civil': 'Engenharia civil (profissionais de engenharia, arquitetura, agronomia e geologia)',
  'As contramestre semsa': 'Contramestre (SEMSA)', 'As programador de computador semsa': 'Programador de computador (SEMSA)', 'As tecnico em manutencao de equipamentos de informatica semsa': 'Técnico em manutenção de equipamentos de informática (SEMSA)', 'Auxiliar merendeira o': 'Auxiliar: merendeira(o)', 'Conselheiro a tutelar cmdca': 'Conselheiro(a) tutelar (CMDCA)'}
CID = {'De Belo Horizonte': 'Belo Horizonte', 'De Natal': 'Natal', 'De Porto Alegre': 'Porto Alegre', 'Rio De Janeiro': 'Rio de Janeiro', 'Belem': 'Belém', 'Cuiaba': 'Cuiabá', 'Florianopolis': 'Florianópolis', 'Goiania': 'Goiânia', 'Joao Pessoa': 'João Pessoa', 'Macapa': 'Macapá', 'Maceio': 'Maceió', 'Nova Iguacu': 'Nova Iguaçu', 'Sao Luis': 'São Luís', 'Sao Paulo': 'São Paulo', 'Vitoria': 'Vitória'}
# prova -> órgão certo (capa do caderno ou edital; as de Florianópolis citam a cidade nas questões)
FLO = 'Prefeitura de Florianópolis/SC'
PROVA = {'C-RS-127ef60a': 'Brigada Militar/RS', 'C-RS-448611ca': 'Brigada Militar/RS', 'C-RS-bc565055': 'TRF 4ª Região', 'C-RS-66ab9e6f': 'Polícia Civil/RS'}
PROVA |= {f'C-SC-{k}': FLO for k in '27d9208d 7d267dd8 be3b3bb1 51ec6fbb 462d7d0c 2530b145 d8b74c42 5b2788f2 cef7ef32 5bd8d150 7c096edf e380e019 5aa81626 131973d5 c3b00c61'.split()}
PROVA |= {'C-MT-02d1b2a0': 'Polícia Civil/MT', 'C-MT-4d2f11d3': 'Polícia Civil/MT', 'C-PI-24c4f5c8': 'Tribunal de Justiça/PI', 'C-MG-96d96dea': 'Prefeitura de Belo Horizonte/MG', 'C-MG-e65ff441': 'Prefeitura de Belo Horizonte/MG'}
# ano em que a prova foi aplicada (capa do caderno)
ANO = {'C-MG-f582cb82': 2023, 'C-MG-55109c17': 2023, 'C-MG-c33ebf33': 2023, 'C-AL-269135c3': 2007, 'C-CE-a2500bab': 2007, 'C-MS-237da034': 2021, 'C-PI-075ef32b': 2006}
ANO |= {f'C-AC-{k}': 2023 for k in 'b67da423 0c3c727c 55cc1278 9aa404a1 570bd177 7e24ffb4 a795b3f6'.split()}
ANO |= {f'C-AP-{k}': 2024 for k in 'df832c11 d3455a64 ca1a4260 310a62d1 0dc4e412 97f74fbb 8006734d c295443c 27b636fb 212b50d1'.split()}

def cargo(c):
    if CARGO.get(c): return CARGO[c]
    if re.search(r'[:(]', c): return c
    s = re.sub(r'^Prova (?=\w)', '', c); s = re.sub(r' versao \d$', '', s); s = re.sub(r' [ms]\d{1,2}$', '', s); s = re.sub(r' tr[tf] \d+$', '', s)
    sig = []
    m = re.match(r'(Prts) (.+)', s)
    if m: sig, s = ['PRTS'], m[2]
    p = s.split()
    while len(p) > 1 and p[-1].lower() in SIGLA: sig.insert(0, p.pop().upper())
    p = [w.upper() if w.lower() in SIGLA or re.fullmatch(r'[ivx]+', w) and w not in ('i',) or w == 'i' else MAPA.get(w.lower(), w) for w in p]
    p = [w.upper() if a.lower() in ('classe', 'nivel', 'nível') and len(w) == 1 else w for a, w in zip([''] + p, p)]
    s = ' '.join(p)
    s = re.sub(r'\b(\d) classe\b', r'\1ª classe', s); s = re.sub(r'\b(\d) ao (\d) ano\b', r'\1º ao \2º ano', s); s = re.sub(r'\b(\d) (ciclo|tenente|sargento)\b', r'\1º \2', s); s = re.sub(r'\bpós graduação\b', 'pós-graduação', s, flags=re.I)
    s = s.replace('lingua', 'língua').replace('sinais Libras', 'sinais (Libras)')
    s = s.replace('execução de mandato', 'execução de mandados').replace('mandadoss', 'mandados').replace('Goiânia aparecida de Goiânia', 'Goiânia e Aparecida de Goiânia').replace('Ceres Jataí', 'Ceres e Jataí')
    s = s[0].upper() + s[1:]
    return s + (f' ({" ".join(sig)})' if sig else '')

def orgao(o):
    m = re.match(r'(Prefeitura de )(.+)(/\w\w)$', o)
    if m: o = m[1] + CID.get(m[2], m[2]) + m[3]
    return {'Polícia Militar/RS': 'Brigada Militar/RS'}.get(o, o)

def rotulo(r, id_=''):
    if ' · ' not in r: return orgao(r)
    o, c = r.split(' · ', 1)
    return (PROVA.get(id_.rsplit('-', 1)[0]) or orgao(o)) + ' · ' + cargo(c)

if __name__ == '__main__':
    mudou = {}
    for f in sorted(glob.glob('dados/concursos/*/indice.json')):
        b = open(f, encoding='utf8').read(); d = json.loads(b)
        for i, r in enumerate(d.get('orgaos', [])):
            if r == '—': continue
            n = rotulo(r, d['ids'][i])
            if n != r: mudou[r] = n; d['orgaos'][i] = n
            a = ANO.get(d['ids'][i].rsplit('-', 1)[0])
            if a: d['anoQ'][i] = a
        d['anos'] = sorted({y for y, r in zip(d['anoQ'], d['orgaos']) if y and r != '—'})
        d_ = json.dumps(d, ensure_ascii=False, **({} if '": ' in b[:200] else {'separators': (',', ':')}))
        if d_ != b: open(f, 'w', encoding='utf8').write(d_)
    p = 'dados/espera.json'; b = open(p, encoding='utf8').read(); e = json.loads(b)
    for g in e.values():
        for v in g.values():
            for j, x in enumerate(v):
                if j and isinstance(x, str) and ' · ' in x: v[j] = rotulo(x, str(v[0]))
    d_ = json.dumps(e, ensure_ascii=False, **({} if '": ' in b[:200] else {'separators': (',', ':')}))
    if d_ != b: open(p, 'w', encoding='utf8').write(d_)
    p = 'dados/concursos/estados.json'; b = open(p, encoding='utf8').read()
    n = b.replace('Polícia Militar/RS', 'Brigada Militar/RS')
    for k, v in CID.items(): n = n.replace(f'Prefeitura de {k}/', f'Prefeitura de {v}/')
    if n != b: open(p, 'w', encoding='utf8').write(n)
    print(len(mudou), 'nomes mudaram')
    if '-v' in sys.argv:
        for a, b in sorted(mudou.items(), key=lambda t: t[0].split(' · ')[-1]): print(a, '=>', b)
