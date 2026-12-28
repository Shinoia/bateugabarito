# Concursos por estado: como entram as provas

1. Baixe no PCI Concursos a **prova** e o **gabarito** (PDF) de cada concurso.
2. No Mac, crie a pasta `Concursos-PDFs` com uma pasta por estado (`SP`, `RJ`, `MG`...).
3. Dentro do estado, crie uma pasta por prova com o **final do link do PCI**
   (ex.: `soldado-pm-de-2-classe-policia-militar-sp-vunesp-2017`) e coloque os 2 PDFs dentro.
   O arquivo do gabarito precisa ter `gab` no nome.
4. Peça ao Claude para converter. Ele roda:
   `python3 ferramentas/concursos/converte.py Concursos-PDFs . saida-drive`
5. Resultado:
   - no site: `dados/concursos/<uf>/indice.json`, `dados/concursos/estados.json`, `img/concursos/...`
   - para o Drive (pasta BateuGabarito-Questoes): `conc-<uf>-parte-*.json` e `config-conc-<uf>.json`
   - `relatorio.html`: o que entrou, o que ficou de fora e por quê.

Gabarito com vários cargos que o programa não conseguir escolher: crie `gabarito.txt`
na pasta da prova com as respostas, ex.: `1A 2B 3C 4E 5C`.
Provas escaneadas (imagem, sem texto) precisam de OCR antes.
Questões novas entram sempre no fim, para não bagunçar o progresso dos alunos.

## Conferências obrigatórias depois de converter (erros achados em 28/12/2026)
- Gabarito com vários cargos: o programa pegava o do 1º cargo. Comparar as provas do mesmo órgão/ano:
  textos diferentes com respostas iguais = gabarito trocado.
- Prova de múltipla escolha lida como Certo/Errado (só restam letras C e E, com buracos na numeração): retirar.
- "Check-square"/"SQUARE" no texto (FEPESE) entrega a resposta: apagar.
- "QUESTÃO nn" no texto diferente do número da questão: numeração errada, retirar.
