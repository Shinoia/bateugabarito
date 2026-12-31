# Bateu Gabarito

Questões reais do ENEM, do Encceja, da FUVEST e da UNICAMP, em formato PROVÃO: todas as provas de todos os anos misturadas numa página só. O aluno responde, avança e o placar fica salvo.

- **ENEM:** 3.854 questões (2009 a 2026)
- **ENCCEJA:** 1.994 questões (2002, 2007 e 2017 a 2020): 995 do ensino fundamental e 999 do ensino médio
- **ENADE:** 11.579 questões por curso de graduação, mais a formação geral
- **PND:** 1.681 questões da Prova Nacional Docente (2025 e 2026), com 120 de formação geral e as de cada licenciatura
- **VESTIBULARES:** 5.978 questões da UERJ (2016 a 2026), da UECE (2017 a 2026), da UFPR (2019 a 2026), da UEL (2022 a 2026), da UDESC (2016 a 2026), da UNICENTRO (2022 a 2026), da UNIOESTE (2021 a 2026), do ITA (2016 a 2026) e da EPCAR (2021 a 2026)
- **MEDICINA:** 1.668 questões do Revalida (2011 a 2026) e do Enamed (2025 e 2026)
- **FUVEST:** 800 questões da 1ª fase (2018 a 2026)
- **UNICAMP:** 811 questões da 1ª fase (2018 a 2027)
- **CONCURSOS:** dos estados (`dados/concursos/<uf>`) e nacionais (`dados/concursos/br`, prova `C-BR`)

## Como funciona

| Parte | Onde fica |
|---|---|
| Site | GitHub Pages (este repositório) |
| Índice das questões (sem texto nem gabarito) | `dados/<prova>/indice.json` |
| Questões com gabarito | Google Drive, pasta `BateuGabarito-Questoes` (fora do GitHub) |
| Imagens | `img/<prova>/<ano>/<questão>/` |
| Login, placar e progresso | Planilha Google, via Apps Script (`apps-script/Codigo.gs`) |

Questões de **digitar** (marcadas como "adaptada"): quando todas as alternativas são números ou uma palavra só, o aluno digita a resposta. Se travar, pode abrir as alternativas.

Free (`free/`): só com conta; 10 questões de múltipla escolha por dia, do banco do Sabichando (arquivo `free.json` no Drive). Não mostra quantidades.

Acesso: sem login, 5 questões de amostra por prova; com conta, 3 por dia; com X na coluna LIBERADO da aba KEY, todas.

Professores: conta de Professor com X em LIBERADO cria salas (página `professor/`), sorteia questões por prova, ano e área e inclui alunos pelo telefone. Alunos veem as salas na página inicial; questões de sala não gastam o limite diário.

Painel (`admin/`): ADMIN vê contas, progresso e salas e muda o tipo Aluno/Professor; SUPREME também libera, muda tipo, exclui contas, mexe nas salas e pode ver o site como qualquer aluno ou professor (sem gravar nada no progresso dele).

App: o site é instalável (PWA) em Android, iPhone/iPad, Windows, Mac, Linux e Chromebook. Botão "Instalar app" no topo; `manifest.webmanifest`, `sw.js` e `icones/`.

Regra importante: questão nova entra **sempre no fim** do `indice.json`. A posição de cada questão é usada no código de progresso dos alunos. Prova nova começa numa parte nova (múltiplo de 100); as posições que sobram ficam vazias (`ids` em branco) e o site pula.

## Fontes

- ENEM: provas e gabaritos oficiais do INEP, organizados pelo projeto aberto [enem-api](https://github.com/yunger7/enem-api).
- VESTIBULARES (UERJ, UECE, UFPR, UEL, UDESC, UNICENTRO, UNIOESTE, ITA e EPCAR): provas e gabaritos oficiais da 1ª fase, publicados pela universidade, sem mudança no conteúdo.
- MEDICINA (Revalida e Enamed): provas e gabaritos oficiais publicados pelo Inep, sem mudança no conteúdo das questões.
- PND: provas e gabaritos oficiais publicados pelo Inep, sem mudança no conteúdo das questões.
- ENCCEJA: provas e gabaritos oficiais publicados pelo Inep, sem mudança no conteúdo das questões.
- FUVEST e UNICAMP: provas e gabaritos oficiais, organizados pelo conjunto de dados [BLUEX](https://github.com/portuguese-benchmark-datasets/BLUEX). FUVEST 2025 e 2026, UNICAMP 2021 e 2025 a 2027 e ENEM 2024 a 2026 vieram direto dos PDFs oficiais (`ferramentas/vestibular/`).

Cada questão mostra a fonte. Site sem vínculo oficial com INEP, FUVEST ou bancas. Pedidos de remoção são atendidos.

Total de questões: atualizado sozinho por `ferramentas/totais.py` a cada commit (`git config core.hooksPath ferramentas/hooks`).

Versão: site 0103 · planilha 0031

Créditos: SHINO @CQCFODA
