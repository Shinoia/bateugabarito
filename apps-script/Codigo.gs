/**
 * Bateu Gabarito — Apps Script da planilha
 * Menu EXECUTAR: só a função "executar" (as outras terminam com _).
 * doGet/doPost precisam ter esse nome para o app da web funcionar.
 *
 * As questões (com gabarito) ficam na pasta do Google Drive "BateuGabarito-Questoes".
 * O site só recebe uma questão por vez, e só se o aluno puder ver:
 *   - sem login: as 5 questões de amostra de cada prova
 *   - com login, sem X na coluna LIBERADO: 3 questões novas por dia
 *   - com X na coluna LIBERADO (ou perfil ADMIN/SUPREME): todas
 */
const VERSAO_PLANILHA = '0031';
const VERSAO_SITE = '0101';
const PASTA_QUESTOES = 'BateuGabarito-Questoes';
const LIMITE_DIA = 3;
const PROVAS_DRIVE = { ENEM: 'enem', ENCCEJA: 'encceja', FUVEST: 'fuvest', UNICAMP: 'unicamp' };
// Concursos por estado: prova C-SP usa os arquivos conc-sp-parte-001.json... e a aba C-SP
const UFS = ['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'];
const CAB_PROVA = ['Nick', 'Acertos', 'Erros', '%', 'Respondidas', 'Total', 'Progresso', 'Último acesso'];
const CAB_PM = ['Nick', 'Órgão', 'Acertos', 'Erros', '%', 'Respondidas', 'Total', 'Progresso', 'Último acesso'];
const CAB_KEY = ['Usuário', 'Senha/Código', 'Perfil', 'Celular', 'Criado em', 'LIBERADO', 'Nome', 'E-mail', 'Cidade', 'UF', 'Hoje', 'TESTE', 'FÁCIL', 'Estado'];
const LINHA_USUARIOS_KEY = 21; // usuários do site começam abaixo da linha 20
const CAB_CONTATO = ['Data/hora', 'Nome', 'E-mail', 'Telefone', 'Nick', 'Mensagem'];
const CAB_SALAS = ['ID', 'Professor', 'Nome', 'Alunos (telefones)', 'Questões', 'Critérios', 'Criada em'];
const CAB_RES = ['Sala', 'Nick', 'Telefone', 'Acertos', 'Erros', 'Respondidas', 'Total', 'Respostas', 'Última resposta'];
const TAM_TEXTO = 10, TAM_CAB = 13; // cabeçalho 3 tamanhos maior
const COR_PROFESSOR = '#b6d7a8'; // verde claro 1
const MAX_QUESTOES_SALA = 300;
const CAB_FREE = ['Nick', 'Acertos', 'Erros', 'Hoje', 'Atual', 'Vistas', 'Último acesso'];
const LIMITE_FREE = 10;
const LIBERA_CADASTROS_ATE = '2027-01-31'; // quem se cadastrar até 23:59 deste dia (horário de Brasília) já entra com X
const MIN_ATIVOS_RANKING = 1000; // o Quadro de honra só aparece com mais que isso
const DIAS_ATIVO = 30;          // ativo = usou o site nos últimos 30 dias
const LINHAS_ENTRE_CONTATOS = 3; // linhas em branco entre uma mensagem e outra
const ABAS_PROVA_OK = /^(ENEM|ENCCEJA|FUVEST|UNICAMP|PM|BANCOS|BACEN|AGU|RECEITA|INSS|SAUDE|C-(AC|AL|AP|AM|BA|CE|DF|ES|GO|MA|MT|MS|MG|PA|PB|PR|PE|PI|RJ|RN|RS|RO|RR|SC|SP|SE|TO|BR)|P-[A-Z0-9]{2,20})$/;

/** Nome base dos arquivos da prova no Drive (null = prova desconhecida). */
function provaDrive_(prova) {
  if (PROVAS_DRIVE[prova]) return PROVAS_DRIVE[prova];
  // Prova nova (Enade, residência...): P-ENADE usa prova-enade-parte-001.json e só vale se config-prova-enade.json estiver na pasta
  if (/^P-[A-Z0-9]{2,20}$/.test(prova)) return provaNaPasta_(prova) ? 'prova-' + prova.slice(2).toLowerCase() : null;
  const m = /^C-([A-Z]{2})$/.exec(prova);
  return m && (m[1] === 'BR' || UFS.indexOf(m[1]) >= 0) ? // BR = concursos nacionais
    'conc-' + m[1].toLowerCase() : null;
}

/** A prova nova está na configuração do Drive? Se não achar, relê a pasta no máximo 1 vez a cada 5 minutos. */
function provaNaPasta_(prova) {
  if ((config_().amostra || {})[prova]) return true;
  const cache = CacheService.getScriptCache();
  if (cache.get('releu-config')) return false;
  cache.put('releu-config', '1', 300);
  cache.remove('config');
  return !!(config_().amostra || {})[prova];
}

/** Única função do menu EXECUTAR: monta as abas e confere a pasta de questões.
 *  Chamada pelo gatilho de tempo (a cada 10 min) só copia a planilha segura. */
function executar(e) {
  const ss = SpreadsheetApp.getActive();
  if (e && e.triggerUid) { espelhaSeguro_(ss); return; }
  ScriptApp.requireAllScopes(ScriptApp.AuthMode.FULL); // pede as permissões que faltarem (a de e-mail é nova)
  criaLog_(ss); criaManual_(ss); const colKey = colunasKey_(criaKey_(ss)); criaContato_(ss); abaSalas_(ss); abaRes_(ss); abaFree_(ss);
  ['ENEM', 'ENCCEJA', 'FUVEST', 'UNICAMP'].forEach(function (g) { abaProva_(ss, g); });
  const trava = LockService.getScriptLock(); trava.waitLock(20000);
  try { fechaTodas_(criaKey_(ss), colKey['Senha/Código']); } finally { trava.releaseLock(); }
  const p1 = ss.getSheetByName('Página1');
  if (p1 && ss.getSheets().length > 1 && p1.getLastRow() === 0) ss.deleteSheet(p1);
  PropertiesService.getScriptProperties().deleteProperty('PASTA_ID');
  CacheService.getScriptCache().remove('config');
  let msg;
  try {
    const cfg = config_();
    msg = 'Pasta de questões OK. Provas: ' + Object.keys(cfg.amostra).join(', ') + '.';
  } catch (err) {
    msg = 'ATENÇÃO: ' + err.message;
  }
  formataTudo_(ss);
  gatilhoSeguro_();
  try { espelhaSeguro_(ss); msg += ' Planilha segura atualizada.'; } catch (err) { msg += ' Planilha segura: ' + err.message; }
  msg += ' ' + testaEmail_();
  ss.toast(msg + ' Versão ' + VERSAO_PLANILHA, 'Bateu Gabarito', 15);
  Logger.log(msg);
}

// ================= PLANILHA SEGURA =================
// Cópia de todas as abas (menos as de ABAS_FORA_SEGURO) com a senha da KEY trocada por um código SHA-256.
const ID_SEGURO = '1v2xTpdpzmC1I7zN3oG7YECebXbJAx9Ze8KWZaTnVH1Q';
const ABAS_FORA_SEGURO = ['LOG', 'CONCURSOS-LINKS', 'DOWNLOADS'];

function gatilhoSeguro_() {
  const tem = ScriptApp.getProjectTriggers().some(function (t) { return t.getHandlerFunction() === 'executar'; });
  if (!tem) ScriptApp.newTrigger('executar').timeBased().everyMinutes(10).create();
}

function senhaCodificada_(senha) {
  if (!senha) return '';
  const props = PropertiesService.getScriptProperties();
  let sal = props.getProperty('SAL_SEGURO');
  if (!sal) { sal = Utilities.getUuid(); props.setProperty('SAL_SEGURO', sal); }
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, sal + String(senha), Utilities.Charset.UTF_8)
    .map(function (b) { return ('0' + (b & 255).toString(16)).slice(-2); }).join('');
}

function espelhaSeguro_(ss) {
  const dest = SpreadsheetApp.openById(ID_SEGURO);
  ss.getSheets().forEach(function (sh) {
    const nome = sh.getName();
    if (ABAS_FORA_SEGURO.indexOf(nome) >= 0) return;
    const lin = sh.getLastRow(), col = sh.getLastColumn();
    let d = dest.getSheetByName(nome) || dest.insertSheet(nome);
    d.clear();
    if (!lin || !col) return;
    const rg = sh.getRange(1, 1, lin, col);
    const val = rg.getDisplayValues();
    if (nome === 'KEY') {
      const c = val[0].indexOf('Senha/Código');
      if (c >= 0) for (let i = 1; i < val.length; i++) val[i][c] = senhaCodificada_(val[i][c]);
    }
    if (d.getMaxColumns() < col) d.insertColumnsAfter(d.getMaxColumns(), col - d.getMaxColumns());
    if (d.getMaxRows() < lin) d.insertRowsAfter(d.getMaxRows(), lin - d.getMaxRows());
    const alvo = d.getRange(1, 1, lin, col);
    alvo.setNumberFormat('@').setValues(val).setBackgrounds(rg.getBackgrounds());
    estilo_(alvo, false);
    estilo_(d.getRange(1, 1, 1, col), true);
  });
}

// ================= APP DA WEB =================
function doGet(e) {
  return resposta_(trata_((e && e.parameter) || {}));
}

function doPost(e) {
  let dados = {};
  try { dados = JSON.parse(e.postData.contents); } catch (err) { return resposta_({ ok: false, erro: 'Pedido inválido.' }); }
  return resposta_(trata_(dados));
}

function trata_(d) {
  try {
    const ss = SpreadsheetApp.getActive();
    let r;
    if (d.acao === 'login') r = comTrava_(function () { return login_(ss, d); });
    else if (d.acao === 'questao') r = questao_(ss, d);
    else if (d.acao === 'responder') r = responder_(ss, d);
    else if (d.acao === 'salvar') r = comTrava_(function () { return salvar_(ss, d); });
    else if (d.acao === 'ranking') r = ranking_(ss);
    else if (d.acao === 'prof') r = comTrava_(function () { return professor_(ss, d); });
    else if (d.acao === 'admin') r = comTrava_(function () { return admin_(ss, d); });
    else if (d.acao === 'free') r = comTrava_(function () { return free_(ss, d); });
    else if (d.acao === 'minhasSalas') r = minhasSalas_(ss, d);
    else if (d.acao === 'sala') r = salaAluno_(ss, d);
    else if (d.acao === 'contato') r = comTrava_(function () { return contato_(ss, d); });
    else if (d.acao === 'senha') r = comTrava_(function () { return trocaSenha_(ss, d); });
    else if (d.acao === 'excluir') r = comTrava_(function () { return excluir_(ss, d); });
    else if (d.acao === 'esqueci') r = comTrava_(function () { return esqueci_(ss, d); });
    else if (d.acao === 'estado') r = comTrava_(function () { return estado_(ss, d); });
    else r = { ok: true };
    r.versaoPlanilha = VERSAO_PLANILHA;
    return r;
  } catch (err) {
    return { ok: false, erro: 'Erro na planilha: ' + err.message, versaoPlanilha: VERSAO_PLANILHA };
  }
}

function comTrava_(fn) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try { return fn(); } finally { lock.releaseLock(); }
}

function resposta_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

// ================= USUÁRIOS (aba KEY) =================
function colunasKey_(sh) {
  const ult = Math.max(sh.getLastColumn(), 1);
  let cab = sh.getRange(1, 1, 1, ult).getValues()[0].map(String);
  const faltam = CAB_KEY.filter(function (c) { return cab.indexOf(c) < 0; });
  if (faltam.length) {
    sh.getRange(1, cab.length + 1, 1, faltam.length).setValues([faltam])
      .setBackground('#13235b').setFontColor('#ffffff').setFontSize(TAM_CAB).setFontWeight('bold')
      .setHorizontalAlignment('center').setVerticalAlignment('middle').setBorder(true, true, true, true, true, true, '#000000', SpreadsheetApp.BorderStyle.SOLID);
    cab = cab.concat(faltam);
  }
  const m = {};
  cab.forEach(function (c, i) { if (c) m[c] = i + 1; });
  return m;
}

function acharUsuario_(ss, nick) {
  const sh = criaKey_(ss);
  const col = colunasKey_(sh);
  const n = sh.getLastRow();
  if (n < 2 || !nick) return null;
  const vals = sh.getRange(2, 1, n - 1, sh.getLastColumn()).getValues();
  for (let i = 0; i < vals.length; i++) {
    if (String(vals[i][col['Usuário'] - 1]) === nick) {
      const l = vals[i];
      const pega = function (c) { const v = l[col[c] - 1]; return v == null ? '' : String(v); };
      let perfil = pega('Perfil').toUpperCase();
      if (perfil === 'USER' || !perfil) perfil = 'ALUNO';
      return { linha: i + 2, sh: sh, col: col, nick: nick, codigo: pega('Senha/Código').trim(), email: pega('E-mail'), perfil: perfil, tel: tel_(pega('Celular')),
        liberado: pega('LIBERADO').trim().toUpperCase() === 'X', hoje: pega('Hoje'),
        teste: pega('TESTE').trim().toUpperCase() === 'X', facil: pega('FÁCIL').trim().toUpperCase() === 'X', estado: pega('Estado').trim().toUpperCase(), ufCad: pega('UF').trim().toUpperCase() };
    }
  }
  return null;
}

/** Confere nick + código. SUPREME com d.como = age como outro usuário (só para ver). */
function autentica_(ss, d) {
  const u = acharUsuario_(ss, String(d.nick || '').trim());
  if (!u || !senhaCerta_(u.codigo, String(d.codigo || '').trim())) return null;
  if (d.como && u.perfil === 'SUPREME' && d.como !== u.nick) {
    const alvo = acharUsuario_(ss, String(d.como));
    if (!alvo) return null;
    alvo.comoPor = u.nick;
    return alvo;
  }
  return u;
}

/** Troca a senha: só grava se a senha atual (d.codigo) estiver certa. */
function trocaSenha_(ss, d) {
  const u = autenticaReal_(ss, d);
  if (!u) return { ok: false, erro: 'Senha atual errada. A senha não foi trocada.' };
  const nova = String(d.nova || '').trim();
  if (nova.length < 4 || nova.length > 20) return { ok: false, erro: 'Nova senha: de 4 a 20 caracteres.' };
  if (senhaCerta_(u.codigo, nova)) return { ok: false, erro: 'A nova senha precisa ser diferente da atual.' };
  u.sh.getRange(u.linha, u.col['Senha/Código']).setNumberFormat('@').setValue(fecha_(nova));
  log_(ss, 'Planilha', 'Usuário ' + u.nick + ' trocou a senha pelo site');
  return { ok: true };
}

/** A própria pessoa exclui a conta. Pede a senha e apaga tudo o que é dela. */
function excluir_(ss, d) {
  const u = autenticaReal_(ss, d);
  if (!u) return { ok: false, erro: 'Senha errada. A conta não foi excluída.' };
  if (u.perfil === 'ADMIN' || u.perfil === 'SUPREME') return { ok: false, erro: 'Conta de administrador não pode ser excluída pelo site.' };
  apagaConta_(ss, u);
  log_(ss, 'Planilha', 'Uma pessoa excluiu a própria conta pelo site');
  return { ok: true, excluida: true };
}

/** Apaga cadastro, progresso, resultados, mensagens e, se for professor, as salas dele. */
function apagaConta_(ss, u) {
  const email = u.email.trim().toLowerCase(), minhas = {};
  ss.getSheets().forEach(function (sh) {
    if (ABAS_PROVA_OK.test(sh.getName()) || sh.getName() === 'FREE') tiraLinhas_(sh, function (l) { return l[0] === u.nick; });
  });
  lerSalas_(ss).forEach(function (s) {
    if (s.professor === u.nick) minhas[s.id] = 1;
    else if (u.tel && s.alunos.indexOf(u.tel) >= 0) gravaAlunos_(ss, s, s.alunos.filter(function (x) { return x !== u.tel; }));
  });
  tiraLinhas_(ss.getSheetByName('SALAS'), function (l) { return l[1] === u.nick; });
  tiraLinhas_(ss.getSheetByName('RESULTADOS'), function (l) { return l[1] === u.nick || !!minhas[l[0]]; });
  tiraLinhas_(ss.getSheetByName('CONTATO'), function (l) { return l[4] === u.nick || (!!email && l[2].toLowerCase() === email); });
  if (u.linha < LINHA_USUARIOS_KEY) u.sh.getRange(u.linha, 1, 1, u.sh.getLastColumn()).clearContent(); // não desloca as linhas de cima
  else u.sh.deleteRow(u.linha);
  tiraDoLog_(ss, u.nick);
  CacheService.getScriptCache().remove('ativos');
}

/** Apaga as linhas de uma aba em que o teste dá certo, de baixo para cima. */
function tiraLinhas_(sh, teste) {
  const n = sh ? sh.getLastRow() : 0;
  if (n < 2) return 0;
  const v = sh.getRange(2, 1, n - 1, sh.getLastColumn()).getDisplayValues();
  let q = 0;
  for (let i = v.length - 1; i >= 0; i--) {
    if (!teste(v[i].map(function (x) { return String(x).trim(); }))) continue;
    try { sh.deleteRow(i + 2); } catch (e) { sh.getRange(i + 2, 1, 1, sh.getLastColumn()).clearContent(); } // a última linha solta não pode ser apagada
    q++;
  }
  return q;
}
/** Tira o nome da conta das linhas antigas do LOG. */
function tiraDoLog_(ss, nick) {
  const sh = ss.getSheetByName('LOG'), n = sh ? sh.getLastRow() : 0;
  if (n < 2) return;
  const quem = nick.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp('(^|[Uu]suário |[Pp]rofessor |para |mudou |LIBERADO de |perfil de |senha de |conta |excluiu |excluirConta |entrarComo |liberar |liberou |bloqueou |tornou ADMIN |tornou USER )' + quem + '(?= |$)', 'g');
  sh.getRange(2, 4, n - 1, 1).getDisplayValues().forEach(function (l, i) {
    const novo = l[0].replace(re, '$1(conta excluída)');
    if (novo !== l[0]) sh.getRange(i + 2, 4).setValue(novo);
  });
}

/** Guarda na KEY o estado escolhido para estudar concursos. */
function estado_(ss, d) {
  const u = autenticaReal_(ss, d);
  if (!u) return { ok: false, erro: 'Faça login de novo.' };
  const uf = String(d.uf || '').toUpperCase();
  if (UFS.indexOf(uf) < 0) return { ok: false, erro: 'Estado inválido.' };
  u.sh.getRange(u.linha, u.col['Estado']).setNumberFormat('@').setValue(uf);
  return { ok: true, estado: uf };
}

/** Usuário real (ignora "ver como"). */
function autenticaReal_(ss, d) {
  return autentica_(ss, { nick: d.nick, codigo: d.codigo });
}

function acesso_(u) {
  return u.liberado || u.perfil === 'ADMIN' || u.perfil === 'SUPREME' ? 'total' : 'diario';
}

function dataHoje_() {
  return Utilities.formatDate(new Date(), 'America/Sao_Paulo', 'yyyy-MM-dd');
}

function vistasHoje_(u) {
  const partes = String(u.hoje || '').split('|');
  if (partes[0] !== dataHoje_() || !partes[1]) return [];
  return partes[1].split(',').filter(String);
}

function infoAcesso_(u) {
  const a = acesso_(u);
  return { acesso: a, restantes: a === 'total' ? null : Math.max(0, LIMITE_DIA - vistasHoje_(u).length) };
}

function login_(ss, d) {
  const nick = String(d.nick || '').trim(), codigo = String(d.codigo || '').trim();
  if (d.cadastro && !/^[A-Za-z0-9_]{3,20}$/.test(nick)) return { ok: false, erro: 'Nick: 3 a 20 letras, números ou _.' };
  if (!nick) return { ok: false, erro: 'Informe o nick.' };
  if (codigo.length < 4) return { ok: false, erro: 'Senha precisa de pelo menos 4 caracteres.' };
  const key = criaKey_(ss);
  fechaTodas_(key, colunasKey_(key)['Senha/Código']);
  let u = acharUsuario_(ss, nick);
  if (d.cadastro) {
    if (u) return { ok: false, erro: 'Este nick já existe. Escolha outro ou use Entrar.' };
    const nome = String(d.nome || '').trim(), tel = String(d.telefone || '').replace(/\D/g, ''),
      email = String(d.email || '').trim(), cidade = String(d.cidade || '').trim().slice(0, 60), uf = String(d.uf || '').trim().toUpperCase();
    if (nome.split(/\s+/).length < 2) return { ok: false, erro: 'Informe nome e sobrenome.' };
    if (!/^\(\d{2}\)\d{3}\.\d{3}\.\d{3}$/.test(String(d.telefone || '').trim())) return { ok: false, erro: 'Telefone no formato (xx)xxx.xxx.xxx.' };
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { ok: false, erro: 'E-mail precisa ter @ (ex.: nome@email.com).' };
    if (cidade.length < 2) return { ok: false, erro: 'Informe a sua cidade.' };
    if (UFS.indexOf(uf) < 0) return { ok: false, erro: 'Escolha o seu estado.' };
    if (!d.aceite) return { ok: false, erro: 'É preciso aceitar a Política de Privacidade.' };
    const tipo = String(d.tipo || '').toUpperCase();
    if (tipo !== 'ALUNO' && tipo !== 'PROFESSOR') return { ok: false, erro: 'Escolha Aluno ou Professor.' };
    if (usuarioPorTel_(ss, tel)) return { ok: false, erro: 'Já existe uma conta com este telefone.' };
    const sh = criaKey_(ss);
    const col = colunasKey_(sh);
    if (sh.getMaxRows() < LINHA_USUARIOS_KEY) sh.insertRowsAfter(sh.getMaxRows(), LINHA_USUARIOS_KEY - sh.getMaxRows());
    sh.insertRowBefore(LINHA_USUARIOS_KEY); // novo usuário no topo da lista
    const linha = new Array(sh.getLastColumn()).fill('');
    const poe = function (c, v) { linha[col[c] - 1] = v; };
    poe('Usuário', nick); poe('Senha/Código', fecha_(codigo)); poe('Perfil', tipo); poe('Celular', fmtTel_(tel));
    poe('Criado em', agora_());
    poe('Nome', nome); poe('E-mail', email); poe('Cidade', cidade); poe('UF', uf);
    if (dataHoje_() <= LIBERA_CADASTROS_ATE) poe('LIBERADO', 'X'); // promoção de lançamento
    const rg = sh.getRange(LINHA_USUARIOS_KEY, 1, 1, linha.length).setNumberFormat('@').setValues([linha]);
    estilo_(rg, false);
    rg.setFontStyle('normal').setBackground(tipo === 'PROFESSOR' ? COR_PROFESSOR : null);
    log_(ss, 'Planilha', 'Novo usuário ' + nick + ' cadastrado pelo site');
    u = acharUsuario_(ss, nick);
  } else if (!u || !senhaCerta_(u.codigo, codigo)) {
    return { ok: false, erro: 'Nick ou senha errada. Novo por aqui? Use Criar conta.' };
  }
  const info = infoAcesso_(u);
  return { ok: true, progresso: progressoDe_(ss, nick), acesso: info.acesso, restantes: info.restantes, facil: !!u.facil, estado: u.estado || '', ufCad: u.ufCad || '',
    perfil: u.perfil, liberado: u.liberado };
}

// ================= SENHAS EMBARALHADAS =================
/* Na planilha a senha fica assim: ##sal.código##. Ninguém consegue ler, nem quem abre a planilha.
   Digitou uma senha nova na KEY? Ela é embaralhada no próximo login de qualquer pessoa ou ao rodar o menu Executar.
   A propriedade SEGREDO_SENHA (Configurações do projeto) faz parte do código: se for apagada, todas as senhas param de valer. */
function segredoSenha_() {
  const p = PropertiesService.getScriptProperties();
  let s = p.getProperty('SEGREDO_SENHA');
  if (!s) { s = Utilities.getUuid() + Utilities.getUuid(); p.setProperty('SEGREDO_SENHA', s); }
  return s;
}
function fechada_(v) { return /^##[0-9a-f]{12}\.[\w-]{43}(\.[\w-]{43})?##$/.test(String(v)); }
function base64_(b) { return Utilities.base64EncodeWebSafe(b).replace(/=+$/, ''); }
function codigoSenha_(sal, senha) { return base64_(Utilities.computeHmacSha256Signature(sal + '|' + senha, segredoSenha_(), Utilities.Charset.UTF_8)); }
function fecha_(senha) {
  const sal = Utilities.getUuid().replace(/-/g, '').slice(0, 12);
  return '##' + sal + '.' + codigoSenha_(sal, String(senha)) + '##';
}
/** Compara a senha digitada com a da planilha (embaralhada ou recém-digitada na KEY). */
function senhaCerta_(guardada, digitada) {
  guardada = String(guardada || ''); digitada = String(digitada || '');
  if (!guardada || !digitada) return false;
  if (!fechada_(guardada)) return guardada === digitada;
  const p = guardada.slice(2, -2).split('.');
  return codigoSenha_(p[0], digitada) === p[1];
}
/** Embaralha as senhas que ainda estão legíveis na coluna. Chame sempre com a trava ligada. */
function fechaTodas_(sh, col) {
  const n = sh.getLastRow() - 1;
  if (n < 1) return 0;
  const rg = sh.getRange(2, col, n, 1), v = rg.getValues();
  let k = 0;
  v.forEach(function (l) { const s = String(l[0]).trim(); if (s && !fechada_(s)) { l[0] = fecha_(s); k++; } });
  if (k) rg.setNumberFormat('@').setValues(v);
  return k;
}
/** Senha nova sorteada, sem letras que confundem (l, i, o, 0, 1). */
function senhaSorteada_() {
  const c = 'abcdefghjkmnpqrstuvwxyz23456789', b = Utilities.computeHmacSha256Signature(Utilities.getUuid(), segredoSenha_(), Utilities.Charset.UTF_8);
  let s = '';
  for (let i = 0; i < 8; i++) s += c[(b[i] & 255) % c.length];
  return s;
}
/** Limite do "Esqueci a senha": 3 pedidos por conta a cada 6 horas e 30 por hora no site todo. Devolve o erro ou ''. */
function limiteEsqueci_(nome) {
  const c = CacheService.getScriptCache(), k = 'esq_' + String(nome).toLowerCase().slice(0, 40), g = 'esqg_' + Math.floor(Date.now() / 3600000);
  const n = Number(c.get(k) || 0), m = Number(c.get(g) || 0);
  if (n >= 3) return 'Muitos pedidos para esta conta. Tente de novo em 6 horas.';
  if (m >= 30 || (!chaveEmail_() && MailApp.getRemainingDailyQuota() < 5)) return 'Muitos pedidos agora. Tente mais tarde.';
  c.put(k, String(n + 1), 21600); c.put(g, String(m + 1), 3700);
  return '';
}
/** Manda uma senha nova para o e-mail do cadastro. A resposta é sempre a mesma, para ninguém descobrir quais contas existem. */
function esqueci_(ss, d) {
  const nick = String(d.nick || '').trim(), email = String(d.email || '').trim().toLowerCase();
  if (!nick || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { ok: false, erro: 'Informe o nick e o e-mail do cadastro.' };
  const lim = limiteEsqueci_(nick);
  if (lim) return { ok: false, erro: lim };
  const u = acharUsuario_(ss, nick);
  if (u && (u.perfil === 'ALUNO' || u.perfil === 'PROFESSOR') && u.email.trim().toLowerCase() === email) {
    const nova = senhaSorteada_();
    mandaEmail_(email, 'Bateu Gabarito: sua senha nova', 'Olá, ' + nick + '!\n\nVocê pediu uma senha nova no Bateu Gabarito.\n\nNick: ' + nick + '\nSenha nova: ' + nova +
      '\n\nEntre em https://bateugabarito.com.br com ela. Depois, se quiser, clique em Trocar senha.\n\nNão foi você que pediu? Sua conta continua segura: a senha nova só chegou neste e-mail.');
    u.sh.getRange(u.linha, u.col['Senha/Código']).setNumberFormat('@').setValue(fecha_(nova));
    log_(ss, 'Planilha', 'Senha nova enviada por e-mail para ' + nick);
  }
  return { ok: true, enviado: true };
}

// ================= ENVIO DE E-MAIL =================
/* Os e-mails para visitantes saem de bateugabarito@estudaevai.com.br, pelo Resend.
   A chave fica em Configurações do projeto > Propriedades do script, com o nome RESEND_KEY. Nunca escreva a chave aqui no código.
   Sem a chave, o envio continua saindo pela conta Google dona da planilha. */
function chaveEmail_() { return String(PropertiesService.getScriptProperties().getProperty('RESEND_KEY') || '').trim(); }
function mandaEmail_(para, assunto, corpo, responder) {
  const chave = chaveEmail_();
  if (!chave) {
    if (MailApp.getRemainingDailyQuota() < 1) throw new Error('Limite diário de e-mails atingido. Tente amanhã.');
    MailApp.sendEmail(para, assunto, corpo, { name: 'Bateu Gabarito' });
    return;
  }
  const r = UrlFetchApp.fetch('https://api.resend.com/emails', { method: 'post', contentType: 'application/json', headers: { Authorization: 'Bearer ' + chave }, muteHttpExceptions: true,
    payload: JSON.stringify({ from: 'Bateu Gabarito <bateugabarito@estudaevai.com.br>', to: [String(para)], reply_to: responder || 'contato@estudaevai.com.br', subject: assunto, text: corpo }) });
  const c = r.getResponseCode();
  if (c >= 200 && c < 300) return;
  console.error('Resend ' + c + ': ' + r.getContentText().slice(0, 300)); // aparece em Execuções
  throw new Error(c === 429 ? 'Limite de e-mails atingido. Tente mais tarde.' : 'Não foi possível enviar o e-mail agora. Tente mais tarde.');
}
/** Aviso de mensagem do site: sai do endereço do site e chega em contato@. "Responder" vai direto para a pessoa.
    Até 15 por dia pelo Resend, para sobrar limite para as senhas; depois disso, ou sem a chave, vai pela conta Google. A mensagem já está na planilha. */
function avisaPorEmail_(assunto, email, corpo) {
  assunto = String(assunto).replace(/\s+/g, ' ').slice(0, 150);
  const resp = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(String(email || '')) ? String(email) : '';
  if (!resp) corpo += '\n\nA pessoa não deixou e-mail. Não use Responder: chame pelo telefone.';
  const p = PropertiesService.getScriptProperties(), hoje = Utilities.formatDate(new Date(), 'America/Sao_Paulo', 'yyyy-MM-dd');
  const v = String(p.getProperty('AVISOS_DIA') || '').split('|'), n = v[0] === hoje ? Number(v[1]) : 0;
  if (chaveEmail_() && n < 15) {
    try { mandaEmail_('contato@estudaevai.com.br', assunto, corpo, resp); p.setProperty('AVISOS_DIA', hoje + '|' + (n + 1)); return; } catch (e) { console.warn('aviso: ' + e.message); }
  }
  try {
    const m = { to: Session.getEffectiveUser().getEmail(), subject: assunto, body: corpo, name: 'Bateu Gabarito' };
    if (resp) m.replyTo = resp;
    MailApp.sendEmail(m);
  } catch (e) { console.warn('aviso: ' + e.message); }
}
/** No Executar: manda um e-mail de teste para o dono da planilha, só uma vez para cada chave. */
function testaEmail_() {
  const p = PropertiesService.getScriptProperties(), chave = chaveEmail_();
  if (!chave) return 'E-mail: falta a propriedade RESEND_KEY.';
  if (p.getProperty('RESEND_TESTE') === chave.slice(-4)) return 'E-mail: OK.';
  try {
    const eu = Session.getEffectiveUser().getEmail();
    mandaEmail_(eu, 'Bateu Gabarito: teste de e-mail', 'Funcionou! Os e-mails do Bateu Gabarito agora saem de bateugabarito@estudaevai.com.br.');
    p.setProperty('RESEND_TESTE', chave.slice(-4));
    return 'E-mail: teste enviado para ' + eu + '.';
  } catch (e) { return 'E-mail: ERRO. ' + e.message + ' Confira a RESEND_KEY.'; }
}

// ================= QUESTÕES (pasta do Drive) =================
function pasta_() {
  const props = PropertiesService.getScriptProperties();
  const id = props.getProperty('PASTA_ID');
  if (id) { try { return DriveApp.getFolderById(id); } catch (err) { /* procura de novo */ } }
  const it = DriveApp.getFoldersByName(PASTA_QUESTOES);
  if (!it.hasNext()) throw new Error('Pasta "' + PASTA_QUESTOES + '" não encontrada no Google Drive.');
  const f = it.next();
  props.setProperty('PASTA_ID', f.getId());
  return f;
}

function lerArquivo_(nome) {
  // toda prova pode vir em .zip com as partes (ex.: conc-mg.zip, enem.zip);
  // o .zip mais novo vale mais que arquivos soltos antigos
  const m = /^([a-z0-9-]+)-parte-\d+\.json$/.exec(nome);
  if (m) {
    const z = pasta_().getFilesByName(m[1] + '.zip');
    let zip = null;
    while (z.hasNext()) { const f = z.next(); if (!zip || f.getLastUpdated() > zip.getLastUpdated()) zip = f; }
    if (zip) {
      const achado = Utilities.unzip(zip.getBlob().setContentType('application/zip')).filter(function (b) { return b.getName() === nome; })[0];
      if (achado) return JSON.parse(achado.getDataAsString('UTF-8'));
    }
  }
  const it = pasta_().getFilesByName(nome);
  if (it.hasNext()) return JSON.parse(it.next().getBlob().getDataAsString('UTF-8'));
  throw new Error('Arquivo ' + nome + ' não está na pasta de questões.');
}

function config_() {
  const cache = CacheService.getScriptCache();
  const c = cache.get('config');
  if (c) return JSON.parse(c);
  // junta config.json com os config-<prova>.json (provas novas entram só subindo arquivos)
  const cfg = { porParte: 100, amostra: {} };
  const it = pasta_().getFiles();
  while (it.hasNext()) {
    const f = it.next();
    if (!/^config(-[a-z0-9-]+)?\.json$/.test(f.getName())) continue;
    const c = JSON.parse(f.getBlob().getDataAsString('UTF-8'));
    if (c.porParte) cfg.porParte = c.porParte;
    Object.keys(c.amostra || {}).forEach(function (k) { cfg.amostra[k] = c.amostra[k]; });
  }
  if (!Object.keys(cfg.amostra).length) throw new Error('config.json não está na pasta de questões.');
  cache.put('config', JSON.stringify(cfg), 21600);
  return cfg;
}

function carregaQuestao_(prova, pos) {
  const cache = CacheService.getScriptCache();
  const pre = 'q' + VERSAO_PLANILHA + '-'; // código novo não usa questão guardada pelo antigo
  const c = cache.get(pre + prova + '-' + pos);
  if (c) return JSON.parse(c);
  const cfg = config_();
  const parte = Math.floor(pos / cfg.porParte);
  const nome = provaDrive_(prova) + '-parte-' + ('00' + (parte + 1)).slice(-3) + '.json';
  const lista = lerArquivo_(nome);
  const tudo = {};
  lista.forEach(function (q, i) { tudo[pre + prova + '-' + (parte * cfg.porParte + i)] = JSON.stringify(q); });
  try { cache.putAll(tudo, 21600); } catch (err) { /* cache cheio: segue sem */ }
  const q = lista[pos - parte * cfg.porParte];
  if (!q) throw new Error('Questão não encontrada.');
  return q;
}

/** Confere se a pessoa pode ver a questão. consome=true gasta 1 das 3 do dia. */
function permissao_(ss, d, prova, pos, q, consome) {
  const cfg = config_();
  if ((cfg.amostra[prova] || []).indexOf(pos) >= 0) return { ok: true, u: d.nick ? autentica_(ss, d) : null };
  const u = autentica_(ss, d);
  if (!u) return { ok: false, login: true, erro: 'Faça login ou crie sua conta para ver mais questões.' };
  if (d.sala) {
    const sala = salaDoAluno_(ss, u, String(d.sala));
    if (sala && sala.questoes.indexOf(prova + ':' + pos) >= 0) return { ok: true, u: u, sala: sala };
    if (u.perfil === 'PROFESSOR' && u.liberado) return { ok: true, u: u };
    return { ok: false, erro: 'Você não está nesta sala.' };
  }
  if (acesso_(u) === 'total') return { ok: true, u: u };
  if (vistasHoje_(u).indexOf(q.id) >= 0) return { ok: true, u: u };
  if (u.comoPor) return { ok: true, u: u }; // SUPREME vendo como: mostra sem gastar o limite do aluno
  if (!consome) return { ok: false, erro: 'Questão expirou. Carregue a página de novo.' };
  return comTrava_(function () {
    const u2 = acharUsuario_(ss, u.nick);
    const v2 = vistasHoje_(u2);
    if (v2.indexOf(q.id) >= 0) return { ok: true, u: u2 };
    if (v2.length >= LIMITE_DIA) return { ok: false, limite: true, erro: 'Você já usou as ' + LIMITE_DIA + ' questões de hoje. Volte amanhã!' };
    v2.push(q.id);
    u2.hoje = dataHoje_() + '|' + v2.join(',');
    u2.sh.getRange(u2.linha, u2.col['Hoje']).setNumberFormat('@').setValue(u2.hoje);
    return { ok: true, u: u2 };
  });
}

function provaPos_(d) {
  const prova = String(d.prova || '').toUpperCase();
  const pos = parseInt(d.pos, 10);
  if (!provaDrive_(prova) || !(pos >= 0)) throw new Error('Questão inválida.');
  return { prova: prova, pos: pos };
}

function questao_(ss, d) {
  const pp = provaPos_(d);
  const q = carregaQuestao_(pp.prova, pp.pos);
  const p = permissao_(ss, d, pp.prova, pp.pos, q, true);
  if (!p.ok) return p;
  const limpa = {};
  Object.keys(q).forEach(function (k) { if (k !== 'c' && k !== 'aceitas') limpa[k] = q[k]; });
  // Modo teste (X na coluna TESTE da KEY): a alternativa certa vem marcada com ".."
  if (p.u && p.u.teste) {
    limpa.alts = q.alts.map(function (a) {
      const b = { l: a.l, t: a.t, img: a.img };
      if (a.l === q.c) b.t = (a.t || '') + ' ..';
      return b;
    });
    if (q.tipo === 'digitar') {
      const certa = q.alts.filter(function (a) { return a.l === q.c; })[0];
      limpa.intro = (q.intro || '') + ' .. (' + String(certa ? certa.t : '').replace(/\.$/, '') + ')';
    }
  }
  const r = { ok: true, q: limpa };
  if (p.u) { const info = infoAcesso_(p.u); r.acesso = info.acesso; r.restantes = info.restantes; }
  return r;
}

function responder_(ss, d) {
  const pp = provaPos_(d);
  const q = carregaQuestao_(pp.prova, pp.pos);
  const p = permissao_(ss, d, pp.prova, pp.pos, q, false);
  if (!p.ok) return p;
  const resp = String(d.resposta || '');
  let certo;
  if (d.tipo === 'letra') certo = resp.toUpperCase() === q.c;
  else if (q.modo === 'numero') {
    const x = lerNumero_(resp);
    certo = x !== null && (q.aceitas || []).some(function (a) { return Math.abs(a - x) < 1e-9; });
  } else certo = (q.aceitas || []).indexOf(norm_(resp)) >= 0;
  const correta = q.alts.filter(function (a) { return a.l === q.c; })[0];
  if (p.sala && p.u && p.u.perfil !== 'PROFESSOR') comTrava_(function () { registraSala_(ss, p.sala, p.u, pp.prova + ':' + pp.pos, certo); });
  return { ok: true, certo: certo, c: q.c, texto: correta ? String(correta.t || '').replace(/\.$/, '') : '' };
}

function norm_(s) {
  const art = { o: 1, a: 1, os: 1, as: 1, um: 1, uma: 1, uns: 1, umas: 1 };
  const w = String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9 ]+/g, ' ').split(/\s+/).filter(String);
  while (w.length && art[w[0]]) w.shift();
  return w.join(' ');
}

function lerNumero_(s) {
  let t = String(s).replace(/[^\d.,-]/g, '');
  if (!/\d/.test(t)) return null;
  if (t.indexOf(',') >= 0) t = t.replace(/\./g, '').replace(',', '.');
  else if (/^-?\d{1,3}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, '');
  const n = parseFloat(t);
  return isFinite(n) ? n : null;
}

// ================= PROGRESSO (uma aba por prova) =================
function abaProva_(ss, grupo) {
  let sh = ss.getSheetByName(grupo);
  if (sh) return sh;
  sh = ss.insertSheet(grupo);
  const cab = grupo === 'PM' ? CAB_PM : CAB_PROVA;
  sh.getRange(1, 1, 1, cab.length).setValues([cab]).setFontWeight('bold')
    .setBackground('#13235b').setFontColor('#ffffff').setFontSize(TAM_CAB).setFontWeight('bold')
      .setHorizontalAlignment('center').setVerticalAlignment('middle').setBorder(true, true, true, true, true, true, '#000000', SpreadsheetApp.BorderStyle.SOLID);
  sh.setFrozenRows(1);
  sh.setColumnWidth(cab.indexOf('Progresso') + 1, 160);
  sh.getRange('A:A').setNumberFormat('@');
  return sh;
}

function salvar_(ss, d) {
  const quem = autentica_(ss, d);
  if (!quem) return { ok: false, erro: 'Faça login de novo.' };
  if (quem.comoPor) return { ok: true, soLeitura: true }; // SUPREME vendo como: não mexe no progresso do aluno
  const grupo = String(d.grupo || '').toUpperCase();
  if (!ABAS_PROVA_OK.test(grupo) || (/^P-/.test(grupo) && !provaDrive_(grupo))) return { ok: false, erro: 'Prova desconhecida.' };
  const sh = abaProva_(ss, grupo);
  const ac = Number(d.acertos) || 0, er = Number(d.erros) || 0, resp = ac + er;
  const pct = resp ? Math.round((ac / resp) * 100) : 0;
  const linha = [d.nick];
  if (grupo === 'PM') linha.push(String(d.orgao || ''));
  linha.push(ac, er, pct, resp, Number(d.total) || 0, String(d.progresso || ''), agora_());

  const achado = sh.getRange('A:A').createTextFinder(d.nick).matchEntireCell(true).matchCase(true).findNext();
  if (achado && achado.getRow() > 1) {
    sh.getRange(achado.getRow(), 1, 1, linha.length).setValues([linha]);
  } else {
    sh.insertRowBefore(2); // novo usuário no topo da aba
    estilo_(sh.getRange(2, 1, 1, linha.length).setValues([linha]).setBackground(null), false);
    log_(ss, 'Planilha', d.nick + ' começou a prova ' + grupo);
  }
  return { ok: true };
}

function progressoDe_(ss, nick) {
  const out = {};
  ss.getSheets().forEach(function (sh) {
    const nome = sh.getName();
    if (!ABAS_PROVA_OK.test(nome) || sh.getLastRow() < 2) return;
    const cab = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
    const col = cab.indexOf('Progresso');
    const achado = sh.getRange('A:A').createTextFinder(nick).matchEntireCell(true).matchCase(true).findNext();
    if (achado && achado.getRow() > 1 && col >= 0) out[nome] = String(sh.getRange(achado.getRow(), col + 1).getValue());
  });
  return out;
}

/** Quantos usuários diferentes usaram o site nos últimos DIAS_ATIVO dias (cache de 1 hora). */
function ativos_(ss) {
  const cache = CacheService.getScriptCache();
  const c = cache.get('ativos');
  if (c) return Number(c);
  const limite = Date.now() - DIAS_ATIVO * 864e5, nicks = {};
  ss.getSheets().forEach(function (sh) {
    const nome = sh.getName();
    if ((!ABAS_PROVA_OK.test(nome) && nome !== 'FREE') || sh.getLastRow() < 2) return;
    const cab = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
    const iU = cab.indexOf('Último acesso');
    if (iU < 0) return;
    sh.getRange(2, 1, sh.getLastRow() - 1, cab.length).getValues().forEach(function (l) {
      const v = l[iU];
      let t = v instanceof Date ? v.getTime() : 0;
      const m = !t && String(v).match(/^(\d{2})\/(\d{2})\/(\d{4})/);
      if (m) t = new Date(+m[3], +m[2] - 1, +m[1]).getTime();
      if (l[0] && t >= limite) nicks[l[0]] = 1;
    });
  });
  const n = Object.keys(nicks).length;
  cache.put('ativos', String(n), 3600);
  return n;
}

function ranking_(ss) {
  if (ativos_(ss) <= MIN_ATIVOS_RANKING) return { ok: true, mostrar: false, ranking: {} };
  const out = {};
  ss.getSheets().forEach(function (sh) {
    const nome = sh.getName();
    if (!ABAS_PROVA_OK.test(nome) || sh.getLastRow() < 2) return;
    const cab = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
    const iA = cab.indexOf('Acertos'), iP = cab.indexOf('%');
    const lista = sh.getRange(2, 1, sh.getLastRow() - 1, cab.length).getValues()
      .filter(function (l) { return l[0] && Number(l[iA]) > 0; })
      .map(function (l) { return { nick: String(l[0]), acertos: Number(l[iA]), pct: Number(l[iP]) }; })
      .sort(function (a, b) { return b.acertos - a.acertos || b.pct - a.pct; })
      .slice(0, 10);
    if (lista.length) out[nome] = lista;
  });
  return { ok: true, mostrar: true, ranking: out };
}

// ================= CONTATO =================
function criaContato_(ss) {
  let sh = ss.getSheetByName('CONTATO');
  if (sh) return sh;
  sh = ss.insertSheet('CONTATO', 3);
  sh.getRange(1, 1, 1, CAB_CONTATO.length).setValues([CAB_CONTATO])
    .setBackground('#13235b').setFontColor('#ffffff').setFontSize(TAM_CAB).setFontWeight('bold')
      .setHorizontalAlignment('center').setVerticalAlignment('middle').setBorder(true, true, true, true, true, true, '#000000', SpreadsheetApp.BorderStyle.SOLID);
  sh.setFrozenRows(1); sh.setColumnWidth(6, 520);
  return sh;
}

function contato_(ss, d) {
  if (d.site) return { ok: true, enviado: true }; // campo escondido preenchido = robô
  const nome = String(d.nome || '').trim().slice(0, 80), email = String(d.email || '').trim().slice(0, 80);
  const tel = String(d.telefone || '').trim().slice(0, 20), msg = String(d.mensagem || '').trim().slice(0, 2000), nick = String(d.nick || '').trim().slice(0, 20);
  if (nome.length < 3) return { ok: false, erro: 'Informe seu nome.' };
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { ok: false, erro: 'E-mail inválido.' };
  if (tel && !/^\(\d{2}\)\d{3}\.\d{3}\.\d{3}$/.test(tel)) return { ok: false, erro: 'Telefone no formato (xx)xxx.xxx.xxx.' };
  if (msg.length < 5) return { ok: false, erro: 'Escreva sua mensagem.' };
  const c = CacheService.getScriptCache(), n = Number(c.get('contatos') || 0);
  if (n >= 20) return { ok: false, erro: 'Recebemos muitas mensagens agora. Tente de novo em uma hora.' };
  c.put('contatos', String(n + 1), 3600);
  const sh = criaContato_(ss);
  sh.insertRowsBefore(2, 1 + LINHAS_ENTRE_CONTATOS); // mensagem nova no topo + 3 linhas em branco
  const linha = [agora_(), nome, email, tel, nick, msg];
  // texto puro: impede que algo digitado vire fórmula
  estilo_(sh.getRange(2, 1, 1, linha.length).setNumberFormat('@').setValues([linha]).setBackground(null), false);
  sh.getRange(2, 6).setWrap(true);
  log_(ss, 'Planilha', 'Mensagem de contato recebida pelo site');
  avisaPorEmail_('Bateu Gabarito: mensagem de ' + nome, email, 'Nome: ' + nome + '\nE-mail: ' + email + '\nTelefone: ' + (tel || 'não informou') + '\nNick: ' + (nick || 'sem login') + '\n\n' + msg + '\n\nEstá na aba CONTATO: ' + ss.getUrl());
  return { ok: true, enviado: true };
}

// ================= FORMATAÇÃO PADRÃO =================
/** Bordas pretas, tudo centralizado; cabeçalho 3 tamanhos maior. */
function estilo_(rg, cabecalho) {
  rg.setBorder(true, true, true, true, true, true, '#000000', SpreadsheetApp.BorderStyle.SOLID)
    .setHorizontalAlignment('center').setVerticalAlignment('middle')
    .setFontSize(cabecalho ? TAM_CAB : TAM_TEXTO).setFontWeight(cabecalho ? 'bold' : 'normal');
  if (!cabecalho) rg.setFontColor('#000000');
  return rg;
}

/** Aplica o padrão em todas as abas (rodado pelo executar). */
function formataTudo_(ss) {
  ss.getSheets().forEach(function (sh) {
    const lin = sh.getLastRow(), col = sh.getLastColumn();
    if (!lin || !col) return;
    estilo_(sh.getRange(1, 1, 1, col), true).setBackground('#13235b').setFontColor('#ffffff');
    if (lin > 1) {
      const rg = sh.getRange(2, 1, lin - 1, col);
      rg.setBorder(true, true, true, true, true, true, '#000000', SpreadsheetApp.BorderStyle.SOLID)
        .setHorizontalAlignment('center').setVerticalAlignment('middle').setFontSize(TAM_TEXTO);
    }
  });
}

// ================= SALAS (professor) =================
/** (xx)xxx.xxx.xxx */
function fmtTel_(t) {
  const d = String(t || '').replace(/\D/g, '');
  return d.length === 11 ? '(' + d.slice(0, 2) + ')' + d.slice(2, 5) + '.' + d.slice(5, 8) + '.' + d.slice(8) : d;
}

function tel_(t) {
  const d = String(t || '').replace(/\D/g, '');
  return d.length > 11 ? d.slice(-11) : d;
}

function usuarioPorTel_(ss, tel) {
  tel = tel_(tel);
  if (!tel) return null;
  const sh = criaKey_(ss), col = colunasKey_(sh), n = sh.getLastRow();
  if (n < 2) return null;
  const vals = sh.getRange(2, 1, n - 1, sh.getLastColumn()).getValues();
  for (let i = 0; i < vals.length; i++) {
    if (tel_(vals[i][col['Celular'] - 1]) === tel) {
      return { nick: String(vals[i][col['Usuário'] - 1]), perfil: String(vals[i][col['Perfil'] - 1]).toUpperCase() };
    }
  }
  return null;
}

function abaSalas_(ss) {
  let sh = ss.getSheetByName('SALAS');
  if (sh) return sh;
  sh = ss.insertSheet('SALAS');
  estilo_(sh.getRange(1, 1, 1, CAB_SALAS.length).setValues([CAB_SALAS]), true).setBackground('#13235b').setFontColor('#ffffff');
  sh.setFrozenRows(1); sh.setColumnWidth(4, 240); sh.setColumnWidth(5, 200); sh.setColumnWidth(6, 260);
  sh.getRange('A:G').setNumberFormat('@');
  return sh;
}

function abaRes_(ss) {
  let sh = ss.getSheetByName('RESULTADOS');
  if (sh) return sh;
  sh = ss.insertSheet('RESULTADOS');
  estilo_(sh.getRange(1, 1, 1, CAB_RES.length).setValues([CAB_RES]), true).setBackground('#13235b').setFontColor('#ffffff');
  sh.setFrozenRows(1); sh.setColumnWidth(8, 220);
  sh.getRange('A:C').setNumberFormat('@'); sh.getRange('H:I').setNumberFormat('@');
  return sh;
}

function lerSalas_(ss) {
  const sh = abaSalas_(ss), n = sh.getLastRow();
  if (n < 2) return [];
  return sh.getRange(2, 1, n - 1, CAB_SALAS.length).getValues()
    .map(function (l, i) {
      return { linha: i + 2, id: String(l[0]), professor: String(l[1]), nome: String(l[2]),
        alunos: String(l[3]).split(',').map(tel_).filter(String),
        questoes: String(l[4]).split(',').filter(String), criterios: String(l[5]), criada: String(l[6]) };
    })
    .filter(function (s) { return s.id; });
}

function gravaAlunos_(ss, sala, lista) {
  const uniq = lista.map(tel_).filter(function (t, i, a) { return t && a.indexOf(t) === i; });
  abaSalas_(ss).getRange(sala.linha, 4).setNumberFormat('@').setValue(uniq.join(','));
  sala.alunos = uniq;
}

function salaDoAluno_(ss, u, id) {
  const s = lerSalas_(ss).filter(function (x) { return x.id === id; })[0];
  if (!s) return null;
  if (s.alunos.indexOf(u.tel) >= 0 || s.professor === u.nick) return s;
  return null;
}

function resultadosDe_(ss, salaId) {
  const sh = abaRes_(ss), n = sh.getLastRow();
  if (n < 2) return [];
  return sh.getRange(2, 1, n - 1, CAB_RES.length).getValues()
    .map(function (l, i) {
      return { linha: i + 2, sala: String(l[0]), nick: String(l[1]), tel: String(l[2]), acertos: Number(l[3]) || 0,
        erros: Number(l[4]) || 0, respondidas: Number(l[5]) || 0, total: Number(l[6]) || 0, respostas: String(l[7]), ultima: String(l[8]) };
    })
    .filter(function (r) { return r.sala === salaId; });
}

function mapaRespostas_(txt) {
  const m = {};
  String(txt || '').split(',').forEach(function (p) {
    const i = p.lastIndexOf('=');
    if (i > 0) m[p.slice(0, i)] = p.slice(i + 1) === '1';
  });
  return m;
}

/** Guarda a resposta do aluno na sala (só a primeira resposta de cada questão conta). */
function registraSala_(ss, sala, u, chave, certo) {
  if (u.comoPor) return; // SUPREME vendo como não grava resultado
  const sh = abaRes_(ss);
  const r = resultadosDe_(ss, sala.id).filter(function (x) { return x.nick === u.nick; })[0];
  const m = mapaRespostas_(r ? r.respostas : '');
  if (Object.prototype.hasOwnProperty.call(m, chave)) return;
  m[chave] = certo;
  const ks = Object.keys(m);
  const ac = ks.filter(function (k) { return m[k]; }).length;
  const linha = [sala.id, u.nick, u.tel, ac, ks.length - ac, ks.length, sala.questoes.length,
    ks.map(function (k) { return k + '=' + (m[k] ? 1 : 0); }).join(','), agora_()];
  if (r) {
    sh.getRange(r.linha, 1, 1, linha.length).setValues([linha]);
  } else {
    sh.insertRowBefore(2); // novo no topo
    estilo_(sh.getRange(2, 1, 1, linha.length).setNumberFormat('@').setValues([linha]).setBackground(null), false);
  }
}

/** Aluno: salas em que o telefone dele está. */
function minhasSalas_(ss, d) {
  const u = autentica_(ss, d);
  if (!u) return { ok: false, login: true, erro: 'Faça login.' };
  const lista = lerSalas_(ss).filter(function (s) { return s.alunos.indexOf(u.tel) >= 0; })
    .map(function (s) {
      const r = resultadosDe_(ss, s.id).filter(function (x) { return x.nick === u.nick; })[0];
      return { id: s.id, nome: s.nome, professor: s.professor, total: s.questoes.length,
        respondidas: r ? r.respondidas : 0, acertos: r ? r.acertos : 0 };
    });
  return { ok: true, salas: lista };
}

/** Aluno: abre uma sala (lista de questões e o que já respondeu). */
function salaAluno_(ss, d) {
  const u = autentica_(ss, d);
  if (!u) return { ok: false, login: true, erro: 'Faça login.' };
  const s = salaDoAluno_(ss, u, String(d.sala || ''));
  if (!s) return { ok: false, erro: 'Você não está nesta sala. Peça ao professor para incluir seu telefone.' };
  const r = resultadosDe_(ss, s.id).filter(function (x) { return x.nick === u.nick; })[0];
  return { ok: true, sala: { id: s.id, nome: s.nome, professor: s.professor, questoes: s.questoes, criterios: s.criterios },
    respostas: mapaRespostas_(r ? r.respostas : '') };
}

/** Professor (perfil PROFESSOR + X em LIBERADO): salas, alunos e resultados. */
function professor_(ss, d) {
  const u = autentica_(ss, d);
  if (!u) return { ok: false, login: true, erro: 'Faça login.' };
  if (u.perfil !== 'PROFESSOR') return { ok: false, erro: 'Esta área é só para professores.' };
  if (!u.liberado) return { ok: false, pendente: true, erro: 'Sua conta de professor aguarda liberação do administrador.' };
  const minhas = function () { return lerSalas_(ss).filter(function (s) { return s.professor === u.nick; }); };
  const achar = function (id) {
    const s = minhas().filter(function (x) { return x.id === String(id || ''); })[0];
    if (!s) throw new Error('Sala não encontrada.');
    return s;
  };
  const op = d.op;
  if (op === 'listaQuestoes') {
    const prova = String(d.prova || '').toUpperCase();
    if (!provaDrive_(prova)) return { ok: false, erro: 'Prova inválida.' };
    const pos = (d.posicoes || []).map(Number).filter(function (n) { return n >= 0; }).slice(0, 200);
    return { ok: true, questoes: pos.map(function (p) {
      try { const q = carregaQuestao_(prova, p); return { pos: p, q: q }; } catch (err) { return { pos: p, erro: err.message }; }
    }) };
  }
  if (op === 'criar') {
    const nome = String(d.nome || '').trim().slice(0, 60);
    if (nome.length < 2) return { ok: false, erro: 'Dê um nome para a sala.' };
    const qs = (d.questoes || []).map(String).filter(function (q) { return /^(ENEM|ENCCEJA|FUVEST|UNICAMP|C-[A-Z]{2}|P-[A-Z0-9]{2,20}):\d+$/.test(q) && !!provaDrive_(q.split(':')[0]); })
      .filter(function (q, i, a) { return a.indexOf(q) === i; });
    if (!qs.length) return { ok: false, erro: 'Escolha as questões da sala.' };
    if (qs.length > MAX_QUESTOES_SALA) return { ok: false, erro: 'Máximo de ' + MAX_QUESTOES_SALA + ' questões por sala.' };
    const id = 'S' + Date.now().toString(36).toUpperCase();
    const sh = abaSalas_(ss);
    sh.insertRowBefore(2); // sala nova no topo
    estilo_(sh.getRange(2, 1, 1, CAB_SALAS.length).setNumberFormat('@')
      .setValues([[id, u.nick, nome, '', qs.join(','), String(d.criterios || '').slice(0, 500), agora_()]]).setBackground(null), false);
    log_(ss, 'Planilha', 'Professor ' + u.nick + ' criou sala ' + nome);
  } else if (op === 'alunos') {
    gravaAlunos_(ss, achar(d.sala), (d.telefones || []).map(String));
  } else if (op === 'mover') {
    const de = achar(d.de), para = achar(d.para), t = tel_(d.telefone);
    if (de.id === para.id) return { ok: false, erro: 'Escolha outra sala.' };
    gravaAlunos_(ss, de, de.alunos.filter(function (x) { return x !== t; }));
    gravaAlunos_(ss, achar(para.id), achar(para.id).alunos.concat([t]));
  } else if (op === 'todas') {
    const t = tel_(d.telefone);
    if (t.length < 10) return { ok: false, erro: 'Telefone inválido.' };
    minhas().forEach(function (s) { if (s.alunos.indexOf(t) < 0) gravaAlunos_(ss, s, s.alunos.concat([t])); });
  } else if (op === 'excluir') {
    const s = achar(d.sala);
    abaSalas_(ss).deleteRow(s.linha);
    log_(ss, 'Planilha', 'Professor ' + u.nick + ' excluiu sala ' + s.nome);
  } else if (op === 'resultados') {
    const s = achar(d.sala);
    return { ok: true, resultados: resultadosDe_(ss, s.id).map(function (r) {
      return { nick: r.nick, tel: r.tel, acertos: r.acertos, erros: r.erros, respondidas: r.respondidas, total: s.questoes.length, ultima: r.ultima };
    }) };
  }
  // telefone -> usuário (uma leitura só da KEY)
  const sh = criaKey_(ss), col = colunasKey_(sh), n = sh.getLastRow(), porTel = {};
  if (n > 1) sh.getRange(2, 1, n - 1, sh.getLastColumn()).getValues().forEach(function (l) {
    const t = tel_(l[col['Celular'] - 1]);
    if (t) porTel[t] = { nick: String(l[col['Usuário'] - 1]), perfil: String(l[col['Perfil'] - 1]).toUpperCase() };
  });
  return { ok: true, salas: minhas().map(function (s) {
    return { id: s.id, nome: s.nome, criterios: s.criterios, total: s.questoes.length, criada: s.criada,
      alunos: s.alunos.map(function (t) { const a = porTel[t]; return { tel: t, nick: a ? a.nick : '', perfil: a ? a.perfil : '' }; }) };
  }) };
}

// ================= PAINEL ADMIN / SUPREME =================
/** ADMIN: vê contas, progresso e salas. SUPREME: também edita e pode "ver como". */
function admin_(ss, d) {
  const eu = autenticaReal_(ss, d);
  if (!eu) return { ok: false, login: true, erro: 'Faça login.' };
  if (eu.perfil !== 'ADMIN' && eu.perfil !== 'SUPREME') return { ok: false, erro: 'Área só para administradores.' };
  const supremo = eu.perfil === 'SUPREME';
  const op = d.op || 'usuarios';
  const so = function () { if (!supremo) throw new Error('Só o perfil SUPREME pode alterar.'); };
  const protegido = function (u) { return u.perfil === 'ADMIN' || u.perfil === 'SUPREME'; };
  const alvo = function () {
    const u = acharUsuario_(ss, String(d.alvo || ''));
    if (!u) throw new Error('Usuário não encontrado.');
    return u;
  };
  const salaPorId = function (id) {
    const s = lerSalas_(ss).filter(function (x) { return x.id === String(id || ''); })[0];
    if (!s) throw new Error('Sala não encontrada.');
    return s;
  };

  if (op === 'usuarios') {
    const sh = criaKey_(ss), col = colunasKey_(sh), n = sh.getLastRow();
    const lista = [];
    if (n > 1) sh.getRange(2, 1, n - 1, sh.getLastColumn()).getValues().forEach(function (l) {
      const nick = String(l[col['Usuário'] - 1] || '');
      if (!/^[A-Za-z0-9_À-ú]{2,20}$/.test(nick)) return;
      const pega = function (c) { return col[c] ? String(l[col[c] - 1] || '') : ''; };
      let perfil = pega('Perfil').toUpperCase(); if (perfil === 'USER' || !perfil) perfil = 'ALUNO';
      lista.push({ nick: nick, perfil: perfil, nome: pega('Nome'), tel: tel_(pega('Celular')), email: pega('E-mail'),
        cidade: pega('Cidade'), uf: pega('UF') || pega('Estado'), liberado: pega('LIBERADO').trim().toUpperCase() === 'X', criado: pega('Criado em') });
    });
    return { ok: true, supremo: supremo, usuarios: lista };
  }
  if (op === 'detalhe') {
    const u = alvo();
    const provas = {};
    ss.getSheets().forEach(function (sh) {
      const nome = sh.getName();
      if (!ABAS_PROVA_OK.test(nome) || sh.getLastRow() < 2) return;
      const cab = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
      const achado = sh.getRange('A:A').createTextFinder(u.nick).matchEntireCell(true).matchCase(true).findNext();
      if (!achado || achado.getRow() < 2) return;
      const l = sh.getRange(achado.getRow(), 1, 1, cab.length).getValues()[0];
      const v = function (c) { return l[cab.indexOf(c)]; };
      provas[nome] = { acertos: Number(v('Acertos')) || 0, erros: Number(v('Erros')) || 0, respondidas: Number(v('Respondidas')) || 0,
        total: Number(v('Total')) || 0, ultimo: String(v('Último acesso') || '') };
    });
    const salas = lerSalas_(ss).filter(function (s) { return s.alunos.indexOf(u.tel) >= 0 || s.professor === u.nick; })
      .map(function (s) {
        const r = resultadosDe_(ss, s.id).filter(function (x) { return x.nick === u.nick; })[0];
        return { id: s.id, nome: s.nome, professor: s.professor, papel: s.professor === u.nick ? 'professor' : 'aluno',
          total: s.questoes.length, respondidas: r ? r.respondidas : 0, acertos: r ? r.acertos : 0, erros: r ? r.erros : 0 };
      });
    const info = infoAcesso_(u);
    return { ok: true, supremo: supremo, usuario: { nick: u.nick, perfil: u.perfil, tel: u.tel, liberado: u.liberado,
      acesso: info.acesso, restantes: info.restantes, hoje: vistasHoje_(u) }, provas: provas, salas: salas };
  }
  if (op === 'salas') {
    const porTel = {};
    const sh = criaKey_(ss), col = colunasKey_(sh), n = sh.getLastRow();
    if (n > 1) sh.getRange(2, 1, n - 1, sh.getLastColumn()).getValues().forEach(function (l) {
      const t = tel_(l[col['Celular'] - 1]); if (t) porTel[t] = String(l[col['Usuário'] - 1]);
    });
    return { ok: true, supremo: supremo, salas: lerSalas_(ss).map(function (s) {
      return { id: s.id, nome: s.nome, professor: s.professor, total: s.questoes.length, criterios: s.criterios,
        alunos: s.alunos.map(function (t) { return { tel: t, nick: porTel[t] || '' }; }) };
    }) };
  }
  if (op === 'entrarComo') {
    so();
    const u = alvo();
    if (protegido(u)) throw new Error('Não dá para ver como outro administrador.');
    const info = infoAcesso_(u);
    return { ok: true, como: { nick: u.nick, perfil: u.perfil, liberado: u.liberado }, progresso: progressoDe_(ss, u.nick),
      acesso: info.acesso, restantes: info.restantes };
  }
  // ---- tipo Aluno/Professor: ADMIN e SUPREME ----
  if (op === 'tipo') {
    const u = alvo();
    if (protegido(u)) throw new Error('Não dá para mudar o tipo de um administrador.');
    const tipo = String(d.tipo || '').toUpperCase();
    if (tipo !== 'ALUNO' && tipo !== 'PROFESSOR') throw new Error('Tipo inválido.');
    u.sh.getRange(u.linha, u.col['Perfil']).setValue(tipo);
    u.sh.getRange(u.linha, 1, 1, u.sh.getLastColumn()).setBackground(tipo === 'PROFESSOR' ? COR_PROFESSOR : null);
    log_(ss, 'Planilha', eu.perfil + ' ' + eu.nick + ' mudou ' + u.nick + ' para ' + tipo);
    return { ok: true };
  }
  // ---- daqui para baixo: só SUPREME altera ----
  so();
  if (op === 'alunosSala') {
    gravaAlunos_(ss, salaPorId(d.sala), (d.telefones || []).map(String));
  } else if (op === 'mover') {
    const de = salaPorId(d.de), t = tel_(d.telefone);
    if (de.id === String(d.para)) throw new Error('Escolha outra sala.');
    gravaAlunos_(ss, de, de.alunos.filter(function (x) { return x !== t; }));
    const para = salaPorId(d.para);
    gravaAlunos_(ss, para, para.alunos.concat([t]));
  } else if (op === 'excluirSala') {
    const s = salaPorId(d.sala);
    abaSalas_(ss).deleteRow(s.linha);
  } else if (op === 'liberar') {
    const u = alvo();
    u.sh.getRange(u.linha, u.col['LIBERADO']).setValue(d.valor ? 'X' : '');
  } else if (op === 'excluirConta') {
    const u = alvo();
    if (protegido(u)) throw new Error('Não dá para excluir um administrador.');
    apagaConta_(ss, u);
  } else {
    throw new Error('Operação desconhecida.');
  }
  log_(ss, 'Planilha', 'SUPREME ' + eu.nick + ': ' + op + (op === 'excluirConta' ? '' : ' ' + String(d.alvo || d.sala || d.telefone || '')));
  return { ok: true };
}

// ================= FREE (10 por dia, múltipla escolha, banco do Sabichando) =================
function abaFree_(ss) {
  let sh = ss.getSheetByName('FREE');
  if (sh) return sh;
  sh = ss.insertSheet('FREE');
  estilo_(sh.getRange(1, 1, 1, CAB_FREE.length).setValues([CAB_FREE]), true).setBackground('#13235b').setFontColor('#ffffff');
  sh.setFrozenRows(1); sh.setColumnWidth(6, 260);
  sh.getRange('A:G').setNumberFormat('@');
  return sh;
}

/** Banco free.json da pasta do Drive (3 opções; a certa é sempre a primeira). */
function freeQuestao_(i) {
  const cache = CacheService.getScriptCache();
  const c = cache.get('free-' + i);
  if (c) return JSON.parse(c);
  const lista = lerArquivo_('free.json');
  const tudo = { 'free-n': String(lista.length) };
  lista.forEach(function (q, j) { tudo['free-' + j] = JSON.stringify(q); });
  try { cache.putAll(tudo, 21600); } catch (err) { /* segue sem cache */ }
  return lista[i];
}

function freeTotal_() {
  const n = CacheService.getScriptCache().get('free-n');
  if (n) return Number(n);
  freeQuestao_(0);
  return Number(CacheService.getScriptCache().get('free-n')) || lerArquivo_('free.json').length;
}

function free_(ss, d) {
  const u = autentica_(ss, d);
  if (!u) return { ok: false, login: true, erro: 'Crie sua conta ou entre para usar o Free.' };
  const sh = abaFree_(ss);
  const achado = sh.getRange('A:A').createTextFinder(u.nick).matchEntireCell(true).matchCase(true).findNext();
  let linha;
  if (achado && achado.getRow() > 1) linha = achado.getRow();
  else {
    sh.insertRowBefore(2); // novo no topo
    estilo_(sh.getRange(2, 1, 1, CAB_FREE.length).setNumberFormat('@').setValues([[u.nick, '0', '0', '', '', '', agora_()]]).setBackground(null), false);
    linha = 2;
  }
  const v = sh.getRange(linha, 1, 1, CAB_FREE.length).getValues()[0].map(String);
  const reg = { acertos: Number(v[1]) || 0, erros: Number(v[2]) || 0, hoje: v[3], atual: v[4], vistas: v[5] ? v[5].split(',') : [] };
  let [dia, feitas] = reg.hoje.split('|');
  feitas = dia === dataHoje_() ? Number(feitas) || 0 : 0;
  const grava = function () {
    if (u.comoPor) return; // SUPREME vendo como: não grava
    sh.getRange(linha, 2, 1, 6).setNumberFormat('@').setValues([[String(reg.acertos), String(reg.erros),
      dataHoje_() + '|' + feitas, reg.atual, reg.vistas.join(','), agora_()]]);
  };

  if (d.op === 'responder') {
    if (reg.atual === '') return { ok: false, erro: 'Carregue a próxima questão.' };
    const [si, ordem] = reg.atual.split(':');
    const i = Number(si), q = freeQuestao_(i);
    // d.k = posição na tela; a certa (índice 0 no banco) está na posição ordem.indexOf('0')
    const certa = String(ordem || '012').indexOf('0');
    const certo = Number(d.k) === certa;
    if (certo) reg.acertos++; else reg.erros++;
    if (reg.vistas.indexOf(String(i)) < 0) reg.vistas.push(String(i));
    reg.atual = '';
    grava();
    return { ok: true, certo: certo, certa: certa, texto: q.o[0], explicacao: q.e || '', fonte: q.f || {} };
  }

  // próxima questão
  let i, ordem;
  if (reg.atual !== '') { // a que ficou aberta não gasta outra
    i = Number(reg.atual.split(':')[0]); ordem = reg.atual.split(':')[1] || '012';
  } else {
    if (feitas >= LIMITE_FREE) return { ok: false, limite: true, erro: 'Você já fez as questões de hoje. Volte amanhã!' };
    const n = freeTotal_();
    if (reg.vistas.length >= n) reg.vistas = [];
    const livres = [];
    for (let j = 0; j < n; j++) if (reg.vistas.indexOf(String(j)) < 0) livres.push(j);
    i = livres[Math.floor(Math.random() * livres.length)];
    const p = [0, 1, 2];
    for (let a = p.length - 1; a > 0; a--) { const b = Math.floor(Math.random() * (a + 1)); const t = p[a]; p[a] = p[b]; p[b] = t; }
    ordem = p.join('');
    reg.atual = i + ':' + ordem; feitas++;
    grava();
  }
  const q = freeQuestao_(i);
  // só o texto, na ordem embaralhada (o site não sabe qual é a certa)
  // Modo teste (X na coluna TESTE): a certa (índice 0 no banco) vem marcada com ".."
  return { ok: true, q: { cat: q.cat, p: q.p, opcoes: ordem.split('').map(function (k) { return q.o[Number(k)] + (u.teste && k === '0' ? ' ..' : ''); }) } };
}

// ================= ABAS FIXAS =================
function agora_() {
  return Utilities.formatDate(new Date(), 'America/Sao_Paulo', 'dd/MM/yyyy HH:mm');
}

function criaLog_(ss) {
  let sh = ss.getSheetByName('LOG');
  if (!sh) {
    sh = ss.insertSheet('LOG', 0);
    sh.getRange(1, 1, 1, 4).setValues([['Data/hora', 'Versão', 'Tipo', 'Descrição']])
      .setBackground('#13235b').setFontColor('#ffffff').setFontSize(TAM_CAB).setFontWeight('bold')
      .setHorizontalAlignment('center').setVerticalAlignment('middle').setBorder(true, true, true, true, true, true, '#000000', SpreadsheetApp.BorderStyle.SOLID);
    sh.setFrozenRows(1); sh.setColumnWidth(4, 420);
  }
  return sh;
}

/** Grava no LOG (mais recente no topo). Descrição: até 10 palavras. */
function log_(ss, tipo, descricao) {
  const sh = criaLog_(ss);
  const curta = String(descricao).split(/\s+/).slice(0, 10).join(' ');
  sh.insertRowBefore(2);
  estilo_(sh.getRange(2, 1, 1, 4).setNumberFormat('@').setValues([[agora_(), VERSAO_SITE + '-' + VERSAO_PLANILHA, tipo, curta]])
    .setBackground(null), false);
}

function criaManual_(ss) {
  let sh = ss.getSheetByName('MANUAL');
  if (sh) return sh;
  sh = ss.insertSheet('MANUAL', 1);
  sh.getRange(1, 1, 1, 2).setValues([['Item', 'Como usar']])
    .setBackground('#13235b').setFontColor('#ffffff').setFontSize(TAM_CAB).setFontWeight('bold')
      .setHorizontalAlignment('center').setVerticalAlignment('middle').setBorder(true, true, true, true, true, true, '#000000', SpreadsheetApp.BorderStyle.SOLID);
  sh.setColumnWidth(1, 140); sh.setColumnWidth(2, 560); sh.setFrozenRows(1);
  return sh;
}

function criaKey_(ss) {
  let sh = ss.getSheetByName('KEY');
  if (sh) return sh;
  sh = ss.insertSheet('KEY', 2);
  sh.getRange(1, 1, 1, CAB_KEY.length).setValues([CAB_KEY])
    .setBackground('#13235b').setFontColor('#ffffff').setFontSize(TAM_CAB).setFontWeight('bold')
      .setHorizontalAlignment('center').setVerticalAlignment('middle').setBorder(true, true, true, true, true, true, '#000000', SpreadsheetApp.BorderStyle.SOLID);
  sh.getRange(2, 1, 2, 3).setValues([['TÉCNICA', '', 'SUPREME'], ['shino', '', 'ADMIN']]);
  sh.getRange(LINHA_USUARIOS_KEY - 1, 1).setValue('— usuários do site abaixo —').setFontColor('#6b7280');
  sh.getRange('A:K').setNumberFormat('@');
  sh.setFrozenRows(1);
  return sh;
}
