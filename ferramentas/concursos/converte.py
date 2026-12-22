#!/usr/bin/env python3
"""
Bateu Gabarito: transforma PDFs de provas de concursos (prova + gabarito) em questões do site.

Como organizar a pasta de entrada (uma subpasta por prova, dentro da pasta do estado):

    Concursos-PDFs/
      SP/
        soldado-pm-de-2-classe-policia-militar-sp-vunesp-2017/   <- final do link do PCI Concursos
          prova.pdf        (qualquer nome; o gabarito tem "gab" no nome)
          gabarito.pdf
          gabarito.txt     (opcional: "1A 2B 3C ..." quando o PDF do gabarito não for lido sozinho)
      RJ/
        ...

Uso:
    python3 converte.py ENTRADA SAIDA_SITE SAIDA_DRIVE

- SAIDA_SITE  : pasta do repositório (grava dados/concursos/<uf>/indice.json, dados/concursos/estados.json
                e img/concursos/<uf>/...). Índices que já existem são mantidos na mesma ordem, para não
                bagunçar o progresso salvo dos alunos: questões novas entram sempre no fim.
- SAIDA_DRIVE : pasta com os arquivos privados (texto + gabarito) para subir na pasta BateuGabarito-Questoes:
                conc-<uf>-parte-001.json..., config-conc-<uf>.json
Também grava SAIDA_DRIVE/relatorio.html com o que entrou e o que ficou de fora (e por quê).
"""
import json, os, re, sys, random, html, hashlib, unicodedata
from collections import Counter, defaultdict

import pymupdf  # pip install pymupdf

POR_PARTE = 100
UFS = ['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI',
       'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO']
BANCAS = ['vunesp', 'fgv', 'fcc', 'cebraspe', 'cespe', 'cesgranrio', 'ibfc', 'idecan', 'aocp', 'instituto-aocp', 'consulplan',
          'quadrix', 'iades', 'fundatec', 'fepese', 'ibade', 'funcab', 'cetro', 'iades', 'fumarc', 'ufpr', 'nucepe', 'uece',
          'cops-uel', 'uel-cops', 'fafipa', 'objetiva', 'legalle', 'msconcursos', 'acafe', 'access', 'avança-sp', 'avanca-sp',
          'selecon', 'institutoselecon', 'ibam', 'ibgp', 'gestao-concurso', 'cebraspe-cespe', 'fundep', 'idib', 'igeduc',
          'funrio', 'exatus', 'iobv', 'ufmt', 'copeve-ufal', 'cetrede', 'fadesp', 'ufam', 'comvest', 'fapec', 'fumarc']
TRT_UF = {1: 'RJ', 2: 'SP', 3: 'MG', 4: 'RS', 5: 'BA', 6: 'PE', 7: 'CE', 8: 'PA', 9: 'PR', 10: 'DF', 11: 'AM', 12: 'SC',
          13: 'PB', 14: 'RO', 15: 'SP', 16: 'MA', 17: 'ES', 18: 'GO', 19: 'AL', 20: 'SE', 21: 'RN', 22: 'PI', 23: 'MT', 24: 'MS'}

# órgão (pelo nome da pasta) -> (rótulo, tipo)
ORGAOS = [
    (r'policia-militar|(^|-)pm(-|$)|pmerj|pmdf|pmesp', 'Polícia Militar', 'Polícias e Bombeiros'),
    (r'policia-civil|(^|-)pc(-|$)|pcerj|pcdf|pcsp', 'Polícia Civil', 'Polícias e Bombeiros'),
    (r'bombeiro|(^|-)cbm', 'Corpo de Bombeiros', 'Polícias e Bombeiros'),
    (r'policia-penal|depen|seap|sap-', 'Polícia Penal', 'Polícias e Bombeiros'),
    (r'(^|-)tj(-|$)|tribunal-de-justica', 'Tribunal de Justiça', 'Tribunais'),
    (r'(^|-)tre(-|$)', 'TRE', 'Tribunais'),
    (r'(^|-)trt(-|$)', 'TRT', 'Tribunais'),
    (r'(^|-)tce(-|$)', 'Tribunal de Contas', 'Tribunais'),
    (r'(^|-)mp(-|$)|ministerio-publico', 'Ministério Público', 'Tribunais'),
    (r'defensoria|(^|-)dpe(-|$)', 'Defensoria Pública', 'Tribunais'),
    (r'sefaz|fazenda|sefin|sef-|receita-estadual', 'Secretaria da Fazenda', 'Secretarias'),
    (r'seduc|(^|-)see(-|$)|educacao|seed|sedu-', 'Secretaria de Educação', 'Secretarias'),
    (r'saude|(^|-)ses(-|$)|sesa|sesau|sms-', 'Secretaria de Saúde', 'Secretarias'),
    (r'detran', 'Detran', 'Secretarias'),
    (r'(^|-)pref(-|$)|prefeitura', 'Prefeitura', 'Prefeituras'),
]


def sem_acento(t):
    return unicodedata.normalize('NFD', t).encode('ascii', 'ignore').decode().lower()


def meta_da_pasta(uf, nome):
    """Lê ano, banca, órgão, tipo e cargo do nome da pasta (o final do link do PCI Concursos)."""
    s = sem_acento(nome)
    ano = None
    m = re.search(r'(19|20)\d{2}(?!.*(19|20)\d{2})', s)
    if m: ano = int(m.group(0))
    banca = ''
    for b in sorted(set(BANCAS), key=len, reverse=True):
        if re.search(r'(^|-)' + re.escape(b) + r'(-|$)', s): banca = b.upper().replace('-', ' '); break
    rot, cat = 'Outros', 'Outros'
    for rx, r, c in ORGAOS:
        if re.search(rx, s): rot, cat = r, c; break
    if rot == 'TRT':
        m2 = re.search(r'trt-(\d+)', s)
        if m2: rot = 'TRT ' + m2.group(1) + 'ª Região'
    if rot == 'Prefeitura':
        m3 = re.search(r'pref(?:eitura)?-(.+?)-' + uf.lower() + r'(-|$)', s)
        if m3: rot = 'Prefeitura de ' + m3.group(1).replace('-', ' ').title()
    # cargo = o que vem antes do órgão no slug
    fim_uf = re.search(r'-' + uf.lower() + r'(-|$)', s)
    limite = fim_uf.start() if fim_uf else len(s)
    cortes = [m.start() for m in re.finditer(r'-(policia|pm|pc|cbm|bombeiro|tj|tre|trt|tce|mp|dpe|defensoria|sefaz|seduc|see|ses|sesa|detran|pref|prefeitura|seed|depen)(?=-|$)', s) if m.start() < limite]
    cargo = (s[:cortes[-1]] if cortes else s[:limite]).replace('-', ' ').strip().capitalize()
    cargo = re.sub(r'\b(19|20)\d{2}\b', '', cargo).strip()
    return {'ano': ano, 'banca': banca, 'orgao': rot, 'cat': cat, 'cargo': cargo}


# ---------------------------------------------------------------- leitura do PDF
def linhas_do_pdf(caminho, pasta_img, prefixo_img):
    """Devolve a lista de 'linhas' na ordem de leitura (respeitando 2 colunas) e as imagens no meio.
    Cada item: ('t', texto) ou ('img', caminho_relativo)."""
    doc = pymupdf.open(caminho)
    paginas = []
    contagem = Counter()
    for pg in doc:
        W = pg.rect.width
        d = pg.get_text('dict')
        itens = []
        for b in d['blocks']:
            x0, y0, x1, y1 = b['bbox']
            if b['type'] == 0:
                for ln in b['lines']:
                    t = ''.join(sp['text'] for sp in ln['spans']).strip()
                    if not t: continue
                    lx0, ly0, lx1, ly1 = ln['bbox']
                    negrito = all(('Bold' in sp['font'] or sp['flags'] & 16) for sp in ln['spans'] if sp['text'].strip())
                    borda = ly0 < pg.rect.height * 0.09 or ly0 > pg.rect.height * 0.91
                    itens.append({'x0': lx0, 'y0': ly0, 'x1': lx1, 'tipo': 't', 'texto': t, 'neg': negrito, 'borda': borda and not re.match(r'(QUEST|Quest)', t),
                                  'rodape': ly0 > pg.rect.height * 0.91})
            elif b['type'] == 1 and (x1 - x0) > 40 and (y1 - y0) > 25:
                itens.append({'x0': x0, 'y0': y0, 'x1': x1, 'tipo': 'img', 'bbox': (x0, y0, x1, y1), 'pg': pg.number,
                              'h': hashlib.md5(b.get('image', b'') or b'').hexdigest() + f"{round(x1 - x0)}x{round(y1 - y0)}"})
        # duas colunas? muitas linhas começando depois do meio e terminando antes do meio
        meio = W / 2
        dir_ = [i for i in itens if i['x0'] > meio - 10]
        esq = [i for i in itens if i['x1'] < meio + 10]
        duas = len(dir_) > 5 and len(esq) > 5
        if duas:
            larg = [i for i in itens if i not in dir_ and i not in esq]  # cabeçalhos de largura total
            ordem = sorted(larg, key=lambda i: i['y0']) if False else []
            # cabeçalho/rodapé de largura total ficam no topo
            topo = [i for i in larg if i['y0'] < min([j['y0'] for j in esq + dir_] or [0])]
            resto = [i for i in larg if i not in topo]
            ordem = sorted(topo, key=lambda i: i['y0']) + sorted(esq + [i for i in resto if i['x0'] < meio], key=lambda i: (i['y0'], i['x0'])) + \
                sorted(dir_ + [i for i in resto if i['x0'] >= meio], key=lambda i: (i['y0'], i['x0']))
        else:
            ordem = sorted(itens, key=lambda i: (round(i['y0']), i['x0']))
        txt_pg = sem_acento(' '.join(i['texto'] for i in ordem if i['tipo'] == 't'))
        capa = len(re.findall(r'fiscal|caderno|folha de respostas|cartao[- ]resposta|instrucoes|assinatura|transcri', txt_pg)) >= 2
        tem_q = any(i['tipo'] == 't' and re.match(r'^(quest[aã]o\s*)?0*\d{1,3}\s*[.)\-–]', i['texto'], re.I) for i in ordem)
        muito_capa = len(re.findall(r'fiscal|caderno|folha de respostas|cartao[- ]resposta|instrucoes|assinatura|transcri|candidato', txt_pg)) >= 4
        grade = len(re.findall(r'\bA\s+B\s+C\s+D\b', pg.get_text())) >= 5  # folha de respostas / rascunho
        if (capa and not tem_q) or muito_capa or grade: continue
        paginas.append((pg, ordem))
        for i in ordem:
            if i['tipo'] == 't' and i['borda']: contagem[re.sub(r'\d+', '#', i['texto'])] += 1
    # cabeçalhos e rodapés: textos que se repetem em muitas páginas
    n = len(paginas)
    repetidos = {k for k, c in contagem.items() if n >= 2 and c >= max(2, n * 0.6) and len(k) > 3}
    saida = []
    nimg = 0
    # imagens que se repetem em várias páginas não são de questão
    cont_img = Counter()
    for pg, ordem in paginas:
        for i in ordem:
            if i['tipo'] == 'img':
                cont_img[i['h']] += 1
    vistos_img = set()
    for pg, ordem in paginas:
        for i in ordem:
            if i['tipo'] == 't':
                if i['borda'] and (re.sub(r'\d+', '#', i['texto']) in repetidos or (i['rodape'] and re.fullmatch(r'\d{1,3}', i['texto'].strip()))): continue
                saida.append(('t', i['texto'], i['neg']))
            else:
                if cont_img[i['h']] > 1: continue  # logotipo/marca d'água: a mesma imagem em várias páginas
                pix = pg.get_pixmap(clip=pymupdf.Rect(*i['bbox']), dpi=130)
                h = hashlib.md5(pix.samples).hexdigest()
                if h in vistos_img: continue
                vistos_img.add(h)
                nimg += 1
                os.makedirs(pasta_img, exist_ok=True)
                nome = f'{nimg}.png'
                pix.save(os.path.join(pasta_img, nome))
                saida.append(('img', prefixo_img + nome, False))
    return saida


RX_QUESTAO = re.compile(r'^(?:QUEST[ÃA]O|Quest[ãa]o)\s*(?:N[ºo°.]\s*)?0*(\d{1,3})(?!\d)[\s\.\-–:)_]*(.*)$|^0*(\d{1,3})\s*[\.\)\-–]\s*(.*)$|^0*(\d{1,3})$|^0*(\d{1,3})\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ"“])(.*)$')
RX_ALT = re.compile(r'^\(?\s*([A-Ea-e])\s*[\)\.\-–]\s*(.*)$|^\(\s*([A-Ea-e])\s*\)\s*(.*)$')
RX_FAIXA = re.compile(r'quest(?:ões|oes|ão|ao)\s+(?:de\s+)?(?:n[úu]meros?\s+|nos?\s+|n\.?[ºo°]s?\s*)?0*(\d{1,3})\s*(?:a|à|até|e|-|–)\s*0*(\d{1,3})', re.I)
RX_DISC = re.compile(r'^[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9 ,\-–/()ªº]{6,80}$')
PALAVRAS_DISC = ('PORTUGUESA', 'MATEMÁTICA', 'MATEMATICA', 'RACIOCÍNIO', 'RACIOCINIO', 'DIREITO', 'INFORMÁTICA', 'INFORMATICA',
                 'CONHECIMENTOS', 'LEGISLAÇÃO', 'LEGISLACAO', 'HISTÓRIA', 'HISTORIA', 'GEOGRAFIA', 'ATUALIDADES', 'NOÇÕES',
                 'NOCOES', 'INGLÊS', 'INGLES', 'ESPANHOL', 'ADMINISTRAÇÃO', 'ADMINISTRACAO', 'CONTABILIDADE', 'ÉTICA', 'ETICA',
                 'ESTATÍSTICA', 'ESTATISTICA', 'ECONOMIA', 'FÍSICA', 'FISICA', 'QUÍMICA', 'QUIMICA', 'BIOLOGIA', 'LÓGICO', 'LOGICO',
                 'CRIMINOLOGIA', 'MEDICINA', 'PEDAGOG', 'DIDÁTICA', 'DIDATICA', 'SAÚDE', 'SAUDE', 'ESPECÍFICOS', 'ESPECIFICOS',
                 'REALIDADE', 'ARQUIVOLOGIA', 'FINANÇAS', 'AUDITORIA', 'TRIBUTÁRIO', 'TRIBUTARIO', 'PENAL', 'CONSTITUCIONAL',
                 'ADMINISTRATIVO', 'CIVIL', 'PROCESSUAL', 'HUMANOS', 'LÍNGUA', 'LINGUA', 'REDAÇÃO OFICIAL')
LIXO = re.compile(r'^(rascunho|página \d+|pagina \d+|\d+\s*/\s*\d+|.*caderno de quest.*|.*folha de respostas.*|.*cart[ãa]o[- ]resposta.*)$', re.I)


def eh_disciplina(t, neg):
    tt = t.strip()
    if not tt or tt[0] in '(“"' or re.search(r'[.?:;!]$', tt) or len(tt.split()) > 8: return False
    sobe = tt.upper()
    if not RX_DISC.match(sobe): return False
    if ',' in tt: return False
    caixa = tt.isupper() or neg
    return caixa and (any(p in sobe for p in PALAVRAS_DISC) or (neg and tt.isupper() and len(tt) > 8))


def bonito_disc(t):
    t = re.sub(r'\s+', ' ', t.strip(' -–:')).title()
    for a, b in [(' De ', ' de '), (' Da ', ' da '), (' Do ', ' do '), (' E ', ' e '), (' Dos ', ' dos '), (' Das ', ' das '), (' Ao ', ' ao ')]:
        t = t.replace(a, b)
    return t


def segmenta(linhas):
    """Separa as questões. Devolve lista de dicts {num, disc, ctx:[...], alts:[(letra,[...])], textos_base:str}."""
    qs, atual, disc = [], None, 'Conhecimentos Gerais'
    esperado = None
    solto = []           # texto fora de questão (textos de apoio, instruções)
    apoio = {}           # num -> texto de apoio
    faixa_pend = None

    def fecha():
        nonlocal atual
        if atual: qs.append(atual)
        atual = None

    for tipo, t, neg in linhas:
        if tipo == 'img':
            alvo = (atual['alts'][-1][1] if atual and atual['alts'] else atual['ctx']) if atual else solto
            alvo.append(f'![]({t})')
            continue
        if LIXO.match(t.strip()): continue
        m = RX_QUESTAO.match(t.strip())
        if m:
            num = int(m.group(1) or m.group(3) or m.group(5) or m.group(6))
            resto = (m.group(2) if m.group(1) else m.group(4) if m.group(3) else m.group(7) if m.group(6) else '') or ''
            if atual and num == atual['num'] and not atual['alts']:
                atual = None; esperado = num  # o "1" anterior não era questão (ex.: "001. Prova Objetiva")
            if (esperado is None and num <= 5) or num == esperado:
                # o que estava solto e não é instrução vira texto de apoio
                fecha()
                if solto:
                    bloco = '\n'.join(solto).strip()
                    f = RX_FAIXA.search(bloco)
                    if f:
                        a, b = int(f.group(1)), int(f.group(2))
                        for k in range(a, b + 1): apoio[k] = bloco
                    elif len(bloco) > 120:
                        apoio[num] = bloco
                    solto = []
                atual = {'num': num, 'disc': disc, 'ctx': [resto] if resto else [], 'alts': []}
                esperado = num + 1
                continue
        if eh_disciplina(t, neg) and not (atual and atual['alts'] and len(atual['alts']) < 2):
            fecha(); disc = bonito_disc(t); solto = []
            continue
        if atual:
            ma = RX_ALT.match(t.strip())
            if ma:
                letra = (ma.group(1) or ma.group(3)).upper()
                prox = chr(ord('A') + len(atual['alts']))
                if letra == prox:
                    atual['alts'].append((letra, [(ma.group(2) if ma.group(1) else ma.group(4)) or '']))
                    continue
            if atual['alts']:
                ultima = atual['alts'][-1]
                # depois da última alternativa (E ou D), texto longo começa a ser material solto
                if ultima[0] in 'DE' and (len(' '.join(ultima[1])) > 150 or RX_FAIXA.search(t)):
                    solto.append(t); continue
                ultima[1].append(t)
            else:
                atual['ctx'].append(t)
        else:
            solto.append(t)
    fecha()
    for q in qs:
        q['apoio'] = apoio.get(q['num'], '')
    return qs


def junta(partes):
    txt = ''
    for p in partes:
        p = p.strip()
        if not p: continue
        if p.startswith('!['): txt += '\n\n' + p + '\n\n'; continue
        if txt.endswith('-') and not txt.endswith(' -'): txt = txt[:-1] + p
        elif txt and not txt.endswith('\n'): txt += ' ' + p
        else: txt += p
    return re.sub(r'[ \t]+', ' ', txt).strip()


# ---------------------------------------------------------------- gabarito
def palavras_cargo_(slug):
    try: cargo = meta_da_pasta('AL', slug)['cargo'] or slug
    except Exception: cargo = slug
    gen = {'cargo', 'nivel', 'superior', 'medio', 'fundamental', 'area', 'prova', 'tipo', 'analista', 'tecnico', 'judiciario',
           'professor', 'auxiliar', 'assistente', 'agente', 'especialidade', 'apoio', 'especializado', 'administrativa', 'administrativo'}
    return set(re.findall(r'[a-z0-9]{4,}', sem_acento(cargo))) - gen


def gabarito_tipos(tg, capa, slug):
    """Gabarito com vários cargos, um bloco por cargo ("Cargo: X"), com 1 a 4 tipos de prova lado a lado."""
    rx = re.compile(r'Cargo(?:\s+ou\s+op\S*)?(?:\s*\([^)]*\))?\s*:\s*(?:[A-Z]?\d+\s*[\.\-–]\s*)?(.+?)(?=N[íi]vel|Prova\s*Tipo|Tipo|Quest)', re.S | re.I)
    cabs = list(rx.finditer(tg))
    if len(cabs) < 2 or not re.search(r'tipo', tg, re.I): return None
    tipo = re.search(r'tipo\s*\n*\s*0*([1-4])\b', sem_acento(capa[:1500]))
    k = int(tipo.group(1)) - 1 if tipo else 0
    gen = {'cargo', 'nivel', 'superior', 'medio', 'fundamental', 'incompleto', 'completo', 'area', 'prova', 'tipo'}
    try: cargo = meta_da_pasta('AL', slug)['cargo'] or slug
    except Exception: cargo = slug
    cw = set(re.findall(r'[a-z0-9]{3,}', sem_acento(cargo))) - gen
    paginas = []
    for i, mc in enumerate(cabs):
        seg = tg[mc.start():cabs[i + 1].start() if i + 1 < len(cabs) else len(tg)]
        tipos = sorted(set(re.findall(r'Tipo(?:\s+gabarito)?\s*:?\s*0*([1-4])\b', seg, re.I)))
        nt = len(tipos) or 1
        if nt == 1:
            if tipos and int(tipos[0]) != k + 1: continue
            kk = 0
        else:
            if k >= nt: continue
            kk = k
        mapa = {}
        for ln in seg.splitlines():
            pares = re.findall(r'(?<![\S])0*(\d{1,3})\s*-?\s+(NULA|ANULADA|[A-E]|X|\*)(?!\S)', ln)
            if len(pares) >= nt and len(pares) % nt == 0:
                por = len(pares) // nt
                for n, l in pares[kk * por:(kk + 1) * por]:
                    mapa[int(n)] = 'X' if l in ('NULA', 'ANULADA', '*') else l
        if len(mapa) < 5: continue
        nome = ' '.join(mc.group(1).split())
        pal = set(re.findall(r'[a-z0-9]{3,}', sem_acento(nome))) - gen
        if not pal: continue
        ok = len(pal & cw)
        paginas.append((ok / len(pal | cw), ok, nome, mapa, len(cw - pal)))
    if not paginas: return None
    paginas.sort(key=lambda x: (-x[0], -x[1]))
    if paginas[0][1] == 0 or paginas[0][4] > 1 or (len(paginas) > 1 and paginas[0][:2] == paginas[1][:2] and paginas[0][3] != paginas[1][3]):
        return {}, 'gabarito com vários cargos e não deu para saber qual: crie gabarito.txt'
    return paginas[0][3], f'(cargo {paginas[0][2][:40]}, tipo {k + 1})'


def le_gabarito(pasta, arquivos, texto_prova, slug=''):
    txt_manual = os.path.join(pasta, 'gabarito.txt')
    if os.path.exists(txt_manual):
        pares = re.findall(r'0*(\d{1,3})\s*[-–:.)]?\s*([A-Ea-e]|C|E|X|\*|ANULADA|NULA)\b', open(txt_manual, encoding='utf-8').read())
        return {int(n): l.upper() for n, l in pares}, 'gabarito.txt'
    gab = [a for a in arquivos if 'gab' in a.lower() and a.lower().endswith('.pdf')]
    if not gab: return {}, 'sem gabarito'
    # FCC: blocos "Cargo ou opção C03 ... Tipo gabarito 1" — escolhe pelo código do caderno e pelo tipo
    import subprocess
    tg = subprocess.run(['pdftotext', '-layout', os.path.join(pasta, gab[0]), '-'], capture_output=True, text=True).stdout
    if re.search(r'Cargo ou op', tg, re.I):
        capa_c = texto_prova[:3000]
        cod = re.search(r"Caderno de Prova\s*['’‘`\"]?\s*([A-Z]\d{2})", capa_c) or \
            re.search(r'(?:^|[-_])([a-z]\d{2})(?:[-_]|$)', ' '.join(arquivos).lower())
        tip = re.search(r'tipo[-_ ]?0*(\d)', ' '.join(a for a in arquivos if 'gab' not in a.lower()).lower()) or re.search(r'Tipo\s*0*(\d)', capa_c)
        if cod:
            c = cod.group(1).upper(); t = tip.group(1) if tip else '1'
            for m in re.finditer(r'Cargo ou op\S*\s+([A-Z]\d{2})[^\n]*\n\s*Tipo gabarito:?\s*(\d)(.*?)(?=Cargo ou op|\Z)', tg, re.S | re.I):
                if m.group(1) == c and m.group(2) == t:
                    pares = re.findall(r'(?<!\d)0*(\d{1,3})\s*-\s*(ANULADA|NULA|[A-E]|X|\*)(?![a-zA-Z])', m.group(3))
                    if len(pares) >= 5:
                        return {int(n): l.upper() for n, l in pares}, f'{gab[0]} (cargo {c}, tipo {t})'
            if re.search(r'Cargo ou op\S*\s+' + c + r'[^\n]*\n\s*Tipo gabarito', tg, re.I): return {}, f'gabarito FCC sem o caderno {c} tipo {t}'
    r = gabarito_tipos(tg, texto_prova, slug)
    if r is not None:
        return (r[0], gab[0] + ' ' + r[1]) if r[0] else r
    # 1º jeito: tabelas (linha de números + linha de letras), comum em Cespe, FGV, FCC
    blocos_t = gabarito_tabela(os.path.join(pasta, gab[0]))
    if blocos_t:
        capa = sem_acento(texto_prova[:3000])
        tipo_capa = re.findall(r'tipo\s*0*(\d)', capa)
        def nota(tit):
            t = sem_acento(tit)
            pal = set(re.findall(r'[a-z0-9]{4,}', t)) - {'cargo', 'gabarito', 'gabaritos', 'prova', 'tipo', 'definitivo', 'preliminar',
                                                          'oficial', 'oficiais', 'item', 'concurso', 'publico', 'estado', 'aplicacao'}
            n = sum(1 for w in pal if w in capa)
            tt = re.findall(r'tipo\s*0*(\d)', t)
            if tt and tipo_capa and tt[0] == tipo_capa[0]: n += 2
            elif tt and tt[0] == '1': n += 0.5  # sem tipo na capa: o PCI costuma trazer o tipo 1
            return n
        cwb = palavras_cargo_(slug)
        def ncar(t): return len(cwb & set(re.findall(r'[a-z0-9]{4,}', sem_acento(t))))
        notas = sorted(((nota(t), len(m), t, m, ncar(t)) for t, m in blocos_t), key=lambda x: (-x[4], -x[0], -x[1]))
        if len(notas) > 1 and notas[0][4] == 0:
            # nenhum bloco cita o cargo: só aceita se os blocos forem tipos da mesma prova e o tipo bater com a capa
            tps = [re.findall(r'tipo\s*0*(\d)', sem_acento(n[2])) for n in notas]
            if not (tipo_capa and all(tps) and tps[0][0] == tipo_capa[0] and sum(1 for t in tps if t[0] == tipo_capa[0]) == 1):
                return {}, 'gabarito com vários cargos e não deu para saber qual: crie gabarito.txt'
        elif len(notas) > 1 and notas[0][4] == notas[1][4]:
            return {}, 'gabarito com vários cargos e não deu para saber qual: crie gabarito.txt'
        if len(notas) == 1 or notas[0][0] > notas[1][0] or notas[0][4] > notas[1][4]:
            return notas[0][3], gab[0] + (f' (bloco: {notas[0][2][:60]}; conferir)' if len(notas) > 1 else '')
        return {}, 'gabarito com vários cargos e não deu para saber qual: crie gabarito.txt'
    t = ''.join(p.get_text() for p in pymupdf.open(os.path.join(pasta, gab[0])))
    # vários cargos no mesmo gabarito: escolhe o bloco cujo título mais combina com a capa da prova e o nome da pasta
    capa = sem_acento(texto_prova[:2500])
    blocos = re.split(r'\n(?=[^\n]*(?:cargo|tipo|prova|caderno|c[óo]digo|fun[çc][ãa]o|especialidade)[^\n]*\n)', t, flags=re.I)
    notas = []
    cwb2 = palavras_cargo_(slug)
    for b in blocos:
        pares = re.findall(r'(?<!\d)0*(\d{1,3})\s*[-–:.)]?\s*(ANULADA|NULA|[A-E]|X|\*)(?![a-zA-Z])', b)
        if len(pares) < 5: continue
        cab = sem_acento(b[:200].split('\n')[0] if b.strip() else '')
        palavras = set(re.findall(r'[a-z0-9]{3,}', cab)) - {'cargo', 'gabarito', 'prova', 'tipo', 'definitivo', 'preliminar', 'classe'}
        nota = sum(1 for w in palavras if w in capa)
        notas.append((nota, len(pares), pares, len(cwb2 & palavras)))
    if not notas: return {}, 'gabarito ilegível'
    notas.sort(key=lambda x: (-x[3], -x[0], -x[1]))
    if len(notas) > 1 and (notas[0][3] == 0 or notas[0][3] == notas[1][3] or notas[0][0] == notas[1][0] and notas[0][3] == notas[1][3]):
        return {}, 'gabarito com vários cargos e não deu para saber qual: crie gabarito.txt'
    pares = notas[0][2]
    # o mesmo número aparecendo de novo = várias versões/tipos da prova no mesmo bloco
    runs, vistos = [[]], set()
    for n, l in pares:
        if int(n) in vistos: runs.append([]); vistos = set()
        vistos.add(int(n)); runs[-1].append((n, l))
    curtas = [r for r in runs if len(r) < 5]
    runs = [r for r in runs if len(r) >= 5]
    conflito = {}
    for n, l in pares: conflito.setdefault(int(n), set()).add(l.upper())
    if any(len(v) > 1 for v in conflito.values()) and (len(runs) < 2 or curtas):
        return {}, 'gabarito com colunas de vários cargos e não deu para separar: crie gabarito.txt'
    if len(runs) > 1:
        nomes = sem_acento(' '.join(a for a in arquivos if 'gab' not in a.lower()))
        v = re.search(r'(?:^|[^a-z])(?:v|versao|tipo)[-_ ]?0*(\d)(?!\d)', nomes) or re.search(r'(?:versao|tipo)\s*0*(\d)(?!\d)', sem_acento(texto_prova[:2500]))
        if not v or not (1 <= int(v.group(1)) <= len(runs)):
            return {}, 'gabarito com várias versões e não deu para saber qual: crie gabarito.txt'
        pares = runs[int(v.group(1)) - 1]
    return {int(n): l.upper() for n, l in pares}, gab[0] + (' (cargo escolhido pelo nome; conferir)' if len(notas) > 1 else '')


def gabarito_tabela(caminho):
    """Lê gabaritos em tabela: uma linha com números (1 2 3...) e logo abaixo as letras.
    Devolve [(título do bloco, {num: letra})]. Títulos = linhas de texto antes da tabela."""
    import subprocess
    try:
        txt = subprocess.run(['pdftotext', '-layout', caminho, '-'], capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return []
    linhas = [l for l in txt.splitlines() if l.strip()]
    blocos, titulo, atual = [], '', {}
    i = 0
    while i < len(linhas):
        tk = linhas[i].split()
        if tk and re.match(r'(item|quest)', sem_acento(tk[0])): tk = tk[1:]
        nums = [t for t in tk if re.fullmatch(r'\d{1,3}', t)]
        if len(tk) >= 3 and len(nums) == len(tk) and i + 1 < len(linhas):
            lt = linhas[i + 1].split()
            if lt and lt[0].lower().startswith('gabarito'): lt = lt[1:]
            if len(lt) >= len([n for n in nums if n != '0']) and all(re.fullmatch(r'\*?[A-EX]|\*|0|NULA|ANULADA', t, re.I) for t in lt[:len(nums)]):
                for n, l in zip(nums, lt):
                    if n == '0' or l == '0': continue
                    l = l.upper()
                    atual[int(n)] = 'X' if l in ('*', 'X', 'NULA', 'ANULADA') else l.lstrip('*')
                i += 2
                continue
        # linha de texto: se já havia tabela, fecha o bloco
        if atual:
            blocos.append((titulo, atual)); atual = {}; titulo = ''
        t = linhas[i].strip()
        if not re.search(r'pcimark|pciconcursos', t, re.I) and len(t) < 160:
            titulo = (titulo + ' ' + t)[-300:]
        i += 1
    if atual: blocos.append((titulo, atual))
    return [(t, m) for t, m in blocos if len(m) >= 5]


# ---------------------------------------------------------------- uma prova
def converte_prova(uf, pasta, slug, saida_site):
    arquivos = sorted(os.listdir(pasta))
    provas = [a for a in arquivos if a.lower().endswith('.pdf') and 'gab' not in a.lower()
              and not re.search(r'reda[cç][aã]o|discursiva|dissertativa', sem_acento(a))]
    # partes (I antes de II, manhã antes de tarde)
    ordem_parte = lambda a: (2 if re.search(r'(parte_?ii|parteii|_ii\b|tarde|_02_|prova_?2)', sem_acento(a)) else 1, a)
    provas.sort(key=ordem_parte)
    meta = meta_da_pasta(uf, slug)
    rel = {'slug': slug, 'uf': uf, **meta, 'ok': 0, 'fora': [], 'obs': ''}
    if not provas: rel['obs'] = 'sem PDF da prova'; return [], rel
    pid = hashlib.md5(slug.encode()).hexdigest()[:8]
    pasta_img = os.path.join(saida_site, 'img', 'concursos', uf.lower(), pid)
    linhas = []
    maior = 0
    for k, arq in enumerate(provas):
        lp = linhas_do_pdf(os.path.join(pasta, arq), os.path.join(pasta_img, str(k)), f'img/concursos/{uf.lower()}/{pid}/{k}/')
        if len(provas) > 1:
            nums = [b['num'] for b in segmenta(lp)]
            if nums and min(nums) <= maior:
                rel['obs'] = 'prova em vários PDFs com numeração que recomeça: não dá para casar com o gabarito'
                return [], rel
            if nums: maior = max(nums)
        linhas += lp
    texto_todo = ' '.join(t for k, t, _ in linhas if k == 't')
    if texto_todo:
        bons = len(re.findall(r'[A-Za-zÀ-ÿ ]', texto_todo)) / len(texto_todo)
        if bons < 0.8:
            rel['obs'] = 'texto do PDF ilegível (fonte codificada): precisa de OCR'
            return [], rel
    capa = pymupdf.open(os.path.join(pasta, provas[0]))[0].get_text() + ' ' + slug.replace('-', ' ')
    gab, origem = le_gabarito(pasta, arquivos, capa, slug)
    rel['obs'] = origem
    if 'cargo escolhido pelo nome' in origem and len(provas) > 1:
        rel['obs'] = origem + ' · prova em várias partes com gabarito de vários cargos: não dá para garantir a resposta, ficou de fora'
        return [], rel
    brutas = segmenta(linhas)
    rotulo = f"{meta['orgao']}/{uf}" + (f" · {meta['cargo']}" if meta['cargo'] else '')
    fonte_base = f"{meta['orgao']}/{uf} {meta['ano'] or ''} · {meta['banca'] or 'banca não identificada'} · {meta['cargo']}".strip()
    out = []
    # Certo/Errado só quando quase nenhuma questão da prova tem alternativas
    modo_ce = sum(1 for b in brutas if b['alts']) <= max(1, len(brutas) * 0.1)
    for b in brutas:
        n = b['num']
        motivo = None
        resp = gab.get(n)
        ctx = junta(b['ctx'])
        alts = [{'l': l, 't': re.sub(r'\s*_{5,}\s*$', '', re.sub(r'^(?:\(\s*[xX]?\s*\)|\))\s*', '', junta(p).replace('\u2003', ' '))), 'img': None} for l, p in b['alts']]
        ce = False
        if not alts and modo_ce:  # estilo Cebraspe: julgue o item (Certo/Errado)
            if resp in ('C', 'E'):
                alts = [{'l': 'C', 't': 'Certo', 'img': None}, {'l': 'E', 't': 'Errado', 'img': None}]; ce = True
        if resp is None: motivo = 'sem resposta no gabarito'
        elif resp in ('X', '*', 'ANULADA', 'NULA'): motivo = 'anulada'
        elif len(alts) < 2: motivo = 'alternativas não encontradas'
        elif not ce and resp not in [a['l'] for a in alts]: motivo = f'gabarito {resp} fora das alternativas'
        elif len(ctx) < 15 and not re.search(r'!\[', ctx): motivo = 'enunciado muito curto'
        elif not ce and any(not a['t'] for a in alts): motivo = 'alternativa vazia (provável imagem ou tabela)'
        elif re.search(r'\b(figura|gr[áa]fico|imagem|tabela|mapa|charge|tirinha)\b', ctx, re.I) and '![' not in ctx and not b['apoio']:
            motivo = 'cita imagem/tabela que não veio no texto'
        if motivo:
            rel['fora'].append((n, motivo)); continue
        for a in alts:  # imagem colada no fim da alternativa vira imagem da alternativa
            mi = re.fullmatch(r'!\[\]\(([^)]+)\)', a['t'])
            if mi: a['img'], a['t'] = mi.group(1), ''
        q = {'id': f'C-{uf}-{pid}-{n}', 'ano': meta['ano'], 'num': n, 'area': b['disc'], 'disc': b['disc'],
             'ctx': (b['apoio'] + '\n\n---\n\n' if b['apoio'] else '') + ctx, 'intro': '', 'alts': alts, 'c': resp,
             'fonte': f"{fonte_base}, questão {n}", 'orgao': rotulo, 'cat': meta['cat']}
        out.append(q)
    # apaga imagens que não ficaram em nenhuma questão
    usadas_rel = set(re.findall(r'img/concursos/[^)"]+', json.dumps(out, ensure_ascii=False)))
    if os.path.isdir(pasta_img):
        for raiz, _, fs in os.walk(pasta_img, topdown=False):
            for f in fs:
                caminho_rel = os.path.relpath(os.path.join(raiz, f), saida_site).replace(os.sep, "/")
                if caminho_rel not in usadas_rel: os.remove(os.path.join(raiz, f))
            if not os.listdir(raiz): os.rmdir(raiz)
    if not brutas: rel['obs'] += ' · nenhuma questão encontrada (PDF escaneado? precisa de OCR)'
    rel['ok'] = len(out)
    rel['total_lido'] = len(brutas)
    return out, rel


# ---------------------------------------------------------------- tudo
# atalhos do menu: os órgãos mais conhecidos de cada estado (TJ, PM, PC, TRT, TRE)
ATALHOS = [('Tribunal de Justiça/', 'TJ'), ('Polícia Militar/', 'PM'), ('Polícia Civil/', 'PC'), ('TRT ', 'TRT'), ('TRE/', 'TRE')]
def poe_atalhos(estados, saida_site, maximo=3, minimo=50):
    for uf in list(estados):
        p = os.path.join(saida_site, 'dados', 'concursos', uf.lower(), 'indice.json')
        if not os.path.exists(p): continue
        cont = {}
        for o in json.load(open(p, encoding='utf-8')).get('orgaos', []):
            org = o.split(' · ')[0]
            if org != '—': cont[org] = cont.get(org, 0) + 1
        at = []
        for pre, sigla in ATALHOS:
            cands = sorted([o for o in cont if o.startswith(pre) and cont[o] >= minimo], key=lambda o: -cont[o])
            if cands: at.append({'rotulo': f'{sigla}-{uf}', 'orgao': cands[0]})
            if len(at) >= maximo: break
        estados[uf]['atalhos'] = at

def main(entrada, saida_site, saida_drive):
    os.makedirs(saida_drive, exist_ok=True)
    relatorio = []
    estados = {}
    est_path = os.path.join(saida_site, 'dados', 'concursos', 'estados.json')
    if os.path.exists(est_path): estados = json.load(open(est_path, encoding='utf-8'))
    for uf in UFS:
        pasta_uf = os.path.join(entrada, uf)
        if not os.path.isdir(pasta_uf): continue
        todas = []
        for slug in sorted(os.listdir(pasta_uf)):
            p = os.path.join(pasta_uf, slug)
            if not os.path.isdir(p): continue
            qs, rel = converte_prova(uf, p, slug, saida_site)
            todas += qs; relatorio.append(rel)
            print(f"{uf} {slug}: {rel['ok']} questões ({len(rel['fora'])} de fora) {rel['obs']}")
        # mesma prova publicada duas vezes no PCI: fica só uma cópia de cada questão
        vistas, unicas = set(), []
        for q in todas:
            k = hashlib.md5(re.sub(r'\W+', '', sem_acento(q['ctx'] + ''.join(a['t'] for a in q['alts']))).encode()).hexdigest()
            if k in vistas: continue
            vistas.add(k); unicas.append(q)
        if len(unicas) < len(todas): print(f'  {uf}: {len(todas) - len(unicas)} questões repetidas removidas')
        todas = unicas
        if not todas: continue
        # ordem estável: o que já existia mantém a posição, o novo vai para o fim
        idx_path = os.path.join(saida_site, 'dados', 'concursos', uf.lower(), 'indice.json')
        antigos = json.load(open(idx_path, encoding='utf-8'))['ids'] if os.path.exists(idx_path) else []
        por_id = {q['id']: q for q in todas}
        ordem = [i for i in antigos if i in por_id] + sorted([i for i in por_id if i not in set(antigos)],
                                                             key=lambda i: (por_id[i]['orgao'], -(por_id[i]['ano'] or 0), por_id[i]['num']))
        sumidos = [i for i in antigos if i not in por_id]
        if sumidos:
            print(f'  ATENÇÃO {uf}: {len(sumidos)} questões antigas sumiram; posições mantidas com questão vazia')
            ordem = antigos + [i for i in ordem if i not in set(antigos)]
        lista = [por_id.get(i) for i in ordem]
        random.seed(uf)
        validas = [k for k, q in enumerate(lista) if q]
        amostra = sorted(random.sample(validas, min(5, len(validas))))
        os.makedirs(os.path.dirname(idx_path), exist_ok=True)
        vaz = lambda q, k, d='': (q or {}).get(k, d)
        indice = {'prova': f'C-{uf}', 'titulo': f'Concursos {uf}', 'uf': uf, 'total': len(lista), 'porParte': POR_PARTE,
                  'ids': ordem, 'areas': [vaz(q, 'area', '—') for q in lista], 'discs': [vaz(q, 'disc', '—') for q in lista],
                  'orgaos': [vaz(q, 'orgao', '—') for q in lista], 'cats': [vaz(q, 'cat', '—') for q in lista],
                  'anoQ': [vaz(q, 'ano', 0) or 0 for q in lista], 'anos': sorted({q['ano'] for q in lista if q and q['ano']}),
                  'amostra': amostra}
        json.dump(indice, open(idx_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        base = f'conc-{uf.lower()}'
        for f in os.listdir(saida_drive):
            if f.startswith(base + '-parte-'): os.remove(os.path.join(saida_drive, f))
        for p in range(0, len(lista), POR_PARTE):
            parte = [q or {'id': ordem[p + k], 'ctx': 'Questão retirada.', 'alts': [], 'c': ''} for k, q in enumerate(lista[p:p + POR_PARTE])]
            json.dump(parte, open(os.path.join(saida_drive, f'{base}-parte-{p // POR_PARTE + 1:03d}.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
        json.dump({'porParte': POR_PARTE, 'amostra': {f'C-{uf}': amostra}},
                  open(os.path.join(saida_drive, f'config-{base}.json'), 'w', encoding='utf-8'))
        estados[uf] = {'total': len(validas), 'concursos': len({q['id'].rsplit('-', 1)[0] for q in lista if q})}
    os.makedirs(os.path.dirname(est_path), exist_ok=True)
    poe_atalhos(estados, saida_site)
    json.dump(estados, open(est_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    # relatório
    linhas = ''.join(
        f"<tr><td>{r['uf']}</td><td>{html.escape(r['slug'])}</td><td>{html.escape(r['orgao'])}</td><td>{r['ano'] or '?'}</td>"
        f"<td>{html.escape(r['banca'] or '?')}</td><td><b>{r['ok']}</b></td><td>{len(r['fora'])}</td>"
        f"<td>{html.escape(r['obs'])}<br><small>{html.escape('; '.join(f'{n}: {m}' for n, m in r['fora'][:40]))}</small></td></tr>"
        for r in relatorio)
    open(os.path.join(saida_drive, 'relatorio.html'), 'w', encoding='utf-8').write(
        '<!DOCTYPE html><meta charset="utf-8"><title>Relatório concursos</title><style>body{font-family:system-ui;margin:20px}'
        'table{border-collapse:collapse}td,th{border:1px solid #000;padding:6px;text-align:center;vertical-align:middle}'
        'small{color:#555}</style><h1>Relatório da conversão</h1><table><tr><th>UF</th><th>Pasta</th><th>Órgão</th><th>Ano</th>'
        f'<th>Banca</th><th>Entraram</th><th>Fora</th><th>Observações</th></tr>{linhas}</table>')
    print('ok:', sum(r['ok'] for r in relatorio), 'questões')


if __name__ == '__main__':
    if len(sys.argv) != 4: print(__doc__); sys.exit(1)
    main(*sys.argv[1:])
