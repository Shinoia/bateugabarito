"""Arruma o nome das matérias nos índices de concursos (areas e discs). Uso: python3 ferramentas/materias.py [--mostra]
Junta nomes iguais escritos de jeitos diferentes e troca o que não é matéria (título de texto, capa de prova) por 'Outros assuntos'.
Não mexe em ids nem na ordem das questões."""
import glob, json, re, sys, collections, unicodedata
na = lambda t: unicodedata.normalize('NFD', t.lower()).encode('ascii', 'ignore').decode()
OUTRO = 'Outros assuntos'
R = [  # (regra no nome sem acento, matéria)
(r'conhecimentos? (gerais|geral)|^formacao geral', 'Conhecimentos Gerais'),
(r'processual (civil )?do trabalho|processo do trabalho', 'Direito Processual do Trabalho'),
(r'processual penal militar', 'Direito Processual Penal Militar'), (r'penal militar', 'Direito Penal Militar'),
(r'direito penal e process', 'Direito Penal e Processual Penal'),
(r'direito civil[ /e]+(direito )?processual civil', 'Direito Civil e Processual Civil'),
(r'processual penal|processo penal', 'Direito Processual Penal'), (r'processual civil|processo civil|sentenca civel', 'Direito Processual Civil'),
(r'constitucional[ /e]+(direito )?administrativo|administrativo[ /e]+(direito )?constitucional', 'Direito Constitucional e Administrativo'),
(r'direito constitucional|^constitucional$', 'Direito Constitucional'), (r'direito administrativo|^administrativo$', 'Direito Administrativo'),
(r'crianca e do adolescente|\(eca\)', 'Direito da Criança e do Adolescente'), (r'direito do consumidor', 'Direito do Consumidor'),
(r'direito (individual|coletivo)|direito do trabalho', 'Direito do Trabalho'), (r'direito previdenci', 'Direito Previdenciário'),
(r'direito tribut', 'Direito Tributário'), (r'direito eleitoral', 'Direito Eleitoral'), (r'direito (comercial|empresarial)', 'Direito Empresarial'),
(r'direito ambiental|legislacao ambiental', 'Direito Ambiental'), (r'direito financeiro', 'Direito Financeiro'), (r'direito agrario', 'Direito Agrário'),
(r'direito internacional', 'Direito Internacional'), (r'dire(i)?to civil', 'Direito Civil'), (r'direito penal|sentenca criminal', 'Direito Penal'),
(r'registros publicos|teoria geral do processo|juizados especiais|normas constitucionais|constitucionalidade|conhecimento juridico|maioridade penal|penal e administrativo|organizacao judiciaria|normas da corregedoria', 'Noções de Direito'), (r'direitos humanos', 'Direitos Humanos'), (r'direitos das pessoas com deficiencia', 'Direitos da Pessoa com Deficiência'),
(r'direito processual$', 'Direito Processual'), (r'^(nocoes (basicas )?(de|do) )?direito( aplicado)?$', 'Noções de Direito'),
(r'raciocinio logico|logica matematica|nocoes de logica', 'Raciocínio Lógico'), (r'matematica financeira', 'Matemática Financeira'),
(r'estatistica|probabilidade', 'Estatística'), (r'matemati ?ca', 'Matemática'),
(r'li ?ngua portuguesa|portugu|^portuguesas?$|redacao oficial|interpretacao de texto', 'Língua Portuguesa'),
(r'lingua inglesa|^ingles( tecnico)?$|opcao - ingles', 'Língua Inglesa'), (r'lingua espanhola|opcao - espanhol|^espanhol$', 'Língua Espanhola'),
(r'informatica|computacao|banco de dados|bancos de dados|redes de comput|sistemas operac|sistemas distrib|linguagens de prog|algoritmos|engenharia de software|seguranca da informacao|tecnologia(s)? da informacao|inteligencia artificial|infraestrutura em ti|gestao (de riscos )?(de|em) ti\b|ciencia de dados', 'Informática'),
(r'contabil', 'Contabilidade'), (r'auditoria', 'Auditoria'), (r'administracao financeira|orcament|financas publicas', 'Orçamento e Finanças Públicas'),
(r'gestao publica|administracao publica', 'Administração Pública'), (r'gestao de pessoas|recursos humanos|administracao de rh', 'Gestão de Pessoas'),
(r'administracao$|administracao geral|administracao e comport', 'Administração'), (r'arquivologia', 'Arquivologia'), (r'biblioteconomia', 'Biblioteconomia'),
(r'microeconomia|macroeconomia|economia', 'Economia'), (r'medicina legal', 'Medicina Legal'), (r'criminalistica|criminologia|investigacao policial|psicologia criminal|psicopatologia forense', 'Criminologia e Criminalística'),
(r'sistema unico de saude|legislacao do sus|\(sus\)', 'SUS'), (r'primeiros socorros', 'Primeiros Socorros'), (r'toxicolog|farmac', 'Farmácia'),
(r'historia e geografia|geografia e historia', 'História e Geografia'), (r'^(nocoes de )?historia( geral| d[oae]\b.*)?$', 'História'), (r'^(nocoes de )?geografia( geral| d[oae]\b.*)?$', 'Geografia'),
(r'atualidade', 'Atualidades'), (r'educacao fisica', 'Educação Física'), (r'ensino religioso', 'Ensino Religioso'),
(r'didatica|pedag|politicas educacion|ensino aprendizagem|legislacao (basica )?(da )?educa|legislacao educacional|curriculo|(da|de) educacao$', 'Conhecimentos Pedagógicos'),
(r'biologia', 'Biologia'), (r'fisica$', 'Física'), (r'quimica', 'Química'), (r'sociologia', 'Sociologia'), (r'filosofia|^(nocoes de |sobre )?etica( no trabalho)?$', 'Ética e Filosofia'),
(r'transito', 'Legislação de Trânsito'), (r'legislacao|regimento interno|lei organica|normas aplicaveis|estatuto', 'Legislação'),
(r'sustentabilidade', 'Sustentabilidade'), (r'psicologia', 'Psicologia'), (r'^engenhari?[ao]|engenheiro civil', 'Engenharia'), (r'eletronica|telecomunic|mecanica', 'Engenharia'),
(r'conhecimentos? basicos?', 'Conhecimentos Básicos'), (r'conhecimentos complementares', 'Conhecimentos Complementares'),
(r'especific|conhecimentos espe|area de atuacao|nivel superior|conhecimentos? (teoricos|profissiona|tecnico)|conhecimento tecnico|ciencias$', 'Conhecimentos Específicos'), (r'^conhecimentos$', 'Conhecimentos Gerais'),
(r'^literatura', 'Literatura'), (r'musica', 'Música'), (r'comunicacao social', 'Comunicação Social'), (r'politicas publicas', 'Políticas Públicas'), (r'libras', 'Libras'), (r'^artes?$', 'Artes'),
]
R = [(re.compile(a), b) for a, b in R]
def nome(t):
    if t in ('—', OUTRO) or t in {m for _, m in R}: return t
    n = re.sub(r'\s+', ' ', na(t)).strip()
    n = re.sub(r'^(prova( objetiva)?|questoes de|prova de|parte i+|bloco i+|disciplina especifica|professor|i+v?|v?i+)(\s*[-–—]\s*|\s+)(de )?(?=\S)', '', n) if not re.fullmatch(r'prova objetiva', n) else n
    if len(n) > 75: return OUTRO
    for r, m in R:
        if r.search(n): return m
    return OUTRO
if __name__ == '__main__':
    antes, dep, fora = set(), collections.Counter(), collections.Counter()
    for f in sorted(glob.glob('dados/concursos/*/indice.json')):
        d = json.load(open(f, encoding='utf-8'))
        if d['uf'] == 'BR' if 'uf' in d else '/br/' in f: continue
        for k in ('areas', 'discs'):
            for x in d[k]:
                antes.add(x); y = nome(x); dep[y] += k == 'areas'
                if y == OUTRO and k == 'areas': fora[x] += 1
            d[k] = [nome(x) for x in d[k]]
        if '--mostra' not in sys.argv: json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(antes), 'nomes viraram', len(dep)); print(dep.most_common()); print('OUTROS:', sum(fora.values()), fora.most_common(170))
