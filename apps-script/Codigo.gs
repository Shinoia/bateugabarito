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
const VERSAO_PLANILHA = '0005';
const VERSAO_SITE = '0006';
const PASTA_QUESTOES = 'BateuGabarito-Questoes';
const LIMITE_DIA = 3;
const PROVAS_DRIVE = { ENEM: 'enem', FUVEST: 'fuvest' };
const CAB_PROVA = ['Nick', 'Acertos', 'Erros', '%', 'Respondidas', 'Total', 'Progresso', 'Último acesso'];
const CAB_PM = ['Nick', 'Órgão', 'Acertos', 'Erros', '%', 'Respondidas', 'Total', 'Progresso', 'Último acesso'];
const CAB_KEY = ['Usuário', 'Senha/Código', 'Perfil', 'Celular', 'Criado em', 'LIBERADO', 'Nome', 'E-mail', 'CEP', 'Número', 'Endereço', 'Bairro', 'Cidade', 'UF', 'Hoje', 'TESTE'];
const LINHA_USUARIOS_KEY = 21; // usuários do site começam abaixo da linha 20
const CAB_CONTATO = ['Data/hora', 'Nome', 'E-mail', 'Telefone', 'Nick', 'Mensagem'];
const LINHAS_ENTRE_CONTATOS = 3; // linhas em branco entre uma mensagem e outra
const ABAS_PROVA_OK = /^(ENEM|FUVEST|PM|BANCOS|BACEN|AGU|RECEITA|INSS|SAUDE)$/;

/** Única função do menu EXECUTAR: monta as abas e confere a pasta de questões. */
function executar() {
  const ss = SpreadsheetApp.getActive();
  criaLog_(ss); criaManual_(ss); colunasKey_(criaKey_(ss)); criaContato_(ss);
  ['ENEM', 'FUVEST'].forEach(function (g) { abaProva_(ss, g); });
  const comEnd = preencheEnderecos_(ss);
  const p1 = ss.getSheetByName('Página1');
  if (p1 && ss.getSheets().length > 1 && p1.getLastRow() === 0) ss.deleteSheet(p1);
  PropertiesService.getScriptProperties().deleteProperty('PASTA_ID');
  CacheService.getScriptCache().remove('config');
  let msg;
  try {
    const cfg = config_();
    msg = 'Pasta de questões OK. Amostras: ENEM ' + cfg.amostra.ENEM.length + ', FUVEST ' + cfg.amostra.FUVEST.length + '.';
  } catch (err) {
    msg = 'ATENÇÃO: ' + err.message;
  }
  if (comEnd) msg += ' Endereços preenchidos: ' + comEnd + '.';
  ss.toast(msg + ' Versão ' + VERSAO_PLANILHA, 'Bateu Gabarito', 15);
  Logger.log(msg);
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
    else if (d.acao === 'contato') r = comTrava_(function () { return contato_(ss, d); });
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
      .setFontWeight('bold').setBackground('#13235b').setFontColor('#ffffff');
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
      return { linha: i + 2, sh: sh, col: col, nick: nick, codigo: pega('Senha/Código'), perfil: pega('Perfil').toUpperCase(),
        liberado: pega('LIBERADO').trim().toUpperCase() === 'X', hoje: pega('Hoje'),
        teste: pega('TESTE').trim().toUpperCase() === 'X' };
    }
  }
  return null;
}

function autentica_(ss, d) {
  const u = acharUsuario_(ss, String(d.nick || '').trim());
  return u && u.codigo === String(d.codigo || '').trim() ? u : null;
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
  if (!/^[A-Za-z0-9_]{3,20}$/.test(nick)) return { ok: false, erro: 'Nick: 3 a 20 letras, números ou _.' };
  if (codigo.length < 4) return { ok: false, erro: 'Código precisa de pelo menos 4 caracteres.' };
  let u = acharUsuario_(ss, nick);
  if (d.cadastro) {
    if (u) return { ok: false, erro: 'Este nick já existe. Escolha outro ou use Entrar.' };
    const nome = String(d.nome || '').trim(), tel = String(d.telefone || '').replace(/\D/g, ''),
      email = String(d.email || '').trim(), cep = String(d.cep || '').replace(/\D/g, ''), num = String(d.numero || '').trim();
    if (nome.split(/\s+/).length < 2) return { ok: false, erro: 'Informe nome e sobrenome.' };
    if (tel.length < 10 || tel.length > 11) return { ok: false, erro: 'Telefone com DDD (10 ou 11 números).' };
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { ok: false, erro: 'E-mail inválido.' };
    if (cep.length !== 8) return { ok: false, erro: 'CEP precisa de 8 números.' };
    if (!num) return { ok: false, erro: 'Informe o número do endereço.' };
    if (!d.aceite) return { ok: false, erro: 'É preciso aceitar a Política de Privacidade.' };
    const end = buscaCep_(cep);
    if (end && end.inexistente) return { ok: false, erro: 'CEP não encontrado. Confira os números.' };
    const sh = criaKey_(ss);
    const col = colunasKey_(sh);
    if (sh.getMaxRows() < LINHA_USUARIOS_KEY) sh.insertRowsAfter(sh.getMaxRows(), LINHA_USUARIOS_KEY - sh.getMaxRows());
    sh.insertRowBefore(LINHA_USUARIOS_KEY); // novo usuário no topo da lista
    const linha = new Array(sh.getLastColumn()).fill('');
    const poe = function (c, v) { linha[col[c] - 1] = v; };
    poe('Usuário', nick); poe('Senha/Código', codigo); poe('Perfil', 'USER'); poe('Celular', tel);
    poe('Criado em', agora_()); poe('Nome', nome); poe('E-mail', email); poe('CEP', cep); poe('Número', num);
    if (end && !end.inexistente) { poe('Endereço', end.endereco); poe('Bairro', end.bairro); poe('Cidade', end.cidade); poe('UF', end.uf); }
    sh.getRange(LINHA_USUARIOS_KEY, 1, 1, linha.length).setNumberFormat('@').setValues([linha])
      .setFontWeight('normal').setFontStyle('normal').setFontColor('#000000');
    log_(ss, 'Planilha', 'Novo usuário ' + nick + ' cadastrado pelo site');
    u = acharUsuario_(ss, nick);
  } else if (!u || u.codigo !== codigo) {
    return { ok: false, erro: 'Nick ou código errado. Novo por aqui? Use Criar conta.' };
  }
  const info = infoAcesso_(u);
  return { ok: true, progresso: progressoDe_(ss, nick), acesso: info.acesso, restantes: info.restantes };
}

// ================= ENDEREÇO PELO CEP =================
/** Busca o endereço do CEP (ViaCEP; se falhar, BrasilAPI). null = serviço fora do ar. */
function buscaCep_(cep) {
  cep = String(cep || '').replace(/\D/g, '');
  if (cep.length !== 8) return { inexistente: true };
  const cache = CacheService.getScriptCache();
  const c = cache.get('cep-' + cep);
  if (c) return JSON.parse(c);
  let r = null;
  try {
    const v = UrlFetchApp.fetch('https://viacep.com.br/ws/' + cep + '/json/', { muteHttpExceptions: true });
    if (v.getResponseCode() === 200) {
      const j = JSON.parse(v.getContentText());
      r = j.erro ? { inexistente: true } : { endereco: j.logradouro || '', bairro: j.bairro || '', cidade: j.localidade || '', uf: j.uf || '' };
    } else if (v.getResponseCode() === 400) r = { inexistente: true };
  } catch (err) { r = null; }
  if (!r) {
    try {
      const b = UrlFetchApp.fetch('https://brasilapi.com.br/api/cep/v1/' + cep, { muteHttpExceptions: true });
      if (b.getResponseCode() === 200) {
        const j = JSON.parse(b.getContentText());
        r = { endereco: j.street || '', bairro: j.neighborhood || '', cidade: j.city || '', uf: j.state || '' };
      } else if (b.getResponseCode() === 404) r = { inexistente: true };
    } catch (err) { r = null; }
  }
  if (r) cache.put('cep-' + cep, JSON.stringify(r), 21600);
  return r;
}

/** Preenche Endereço/Bairro/Cidade/UF de quem tem CEP e ainda está sem cidade. */
function preencheEnderecos_(ss) {
  const sh = criaKey_(ss), col = colunasKey_(sh);
  const n = sh.getLastRow();
  if (n < 2) return 0;
  const vals = sh.getRange(2, 1, n - 1, sh.getLastColumn()).getValues();
  let feitos = 0;
  vals.forEach(function (l, i) {
    const cep = String(l[col['CEP'] - 1] || '').replace(/\D/g, '');
    if (cep.length !== 8 || String(l[col['Cidade'] - 1] || '')) return;
    const e = buscaCep_(cep);
    if (!e || e.inexistente) return;
    const lin = i + 2;
    sh.getRange(lin, col['Endereço']).setValue(e.endereco);
    sh.getRange(lin, col['Bairro']).setValue(e.bairro);
    sh.getRange(lin, col['Cidade']).setValue(e.cidade);
    sh.getRange(lin, col['UF']).setValue(e.uf);
    feitos++;
  });
  return feitos;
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
  const it = pasta_().getFilesByName(nome);
  if (!it.hasNext()) throw new Error('Arquivo ' + nome + ' não está na pasta de questões.');
  return JSON.parse(it.next().getBlob().getDataAsString('UTF-8'));
}

function config_() {
  const cache = CacheService.getScriptCache();
  const c = cache.get('config');
  if (c) return JSON.parse(c);
  const cfg = lerArquivo_('config.json');
  cache.put('config', JSON.stringify(cfg), 21600);
  return cfg;
}

function carregaQuestao_(prova, pos) {
  const cache = CacheService.getScriptCache();
  const c = cache.get(prova + '-' + pos);
  if (c) return JSON.parse(c);
  const cfg = config_();
  const parte = Math.floor(pos / cfg.porParte);
  const nome = PROVAS_DRIVE[prova] + '-parte-' + ('00' + (parte + 1)).slice(-3) + '.json';
  const lista = lerArquivo_(nome);
  const tudo = {};
  lista.forEach(function (q, i) { tudo[prova + '-' + (parte * cfg.porParte + i)] = JSON.stringify(q); });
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
  if (acesso_(u) === 'total') return { ok: true, u: u };
  if (vistasHoje_(u).indexOf(q.id) >= 0) return { ok: true, u: u };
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
  if (!PROVAS_DRIVE[prova] || !(pos >= 0)) throw new Error('Questão inválida.');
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
    .setBackground('#13235b').setFontColor('#ffffff');
  sh.setFrozenRows(1);
  sh.setColumnWidth(cab.indexOf('Progresso') + 1, 160);
  sh.getRange('A:A').setNumberFormat('@');
  return sh;
}

function salvar_(ss, d) {
  if (!autentica_(ss, d)) return { ok: false, erro: 'Faça login de novo.' };
  const grupo = String(d.grupo || '').toUpperCase();
  if (!ABAS_PROVA_OK.test(grupo)) return { ok: false, erro: 'Prova desconhecida.' };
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
    sh.getRange(2, 1, 1, linha.length).setValues([linha]).setFontWeight('normal')
      .setBackground(null).setFontColor('#000000');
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

function ranking_(ss) {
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
  return { ok: true, ranking: out };
}

// ================= CONTATO =================
function criaContato_(ss) {
  let sh = ss.getSheetByName('CONTATO');
  if (sh) return sh;
  sh = ss.insertSheet('CONTATO', 3);
  sh.getRange(1, 1, 1, CAB_CONTATO.length).setValues([CAB_CONTATO])
    .setFontWeight('bold').setBackground('#13235b').setFontColor('#ffffff');
  sh.setFrozenRows(1); sh.setColumnWidth(6, 520);
  return sh;
}

function contato_(ss, d) {
  if (d.site) return { ok: true }; // campo escondido preenchido = robô
  const nome = String(d.nome || '').trim().slice(0, 80), email = String(d.email || '').trim().slice(0, 80);
  const tel = String(d.telefone || '').trim().slice(0, 20), msg = String(d.mensagem || '').trim().slice(0, 2000);
  if (nome.length < 3) return { ok: false, erro: 'Informe seu nome.' };
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { ok: false, erro: 'E-mail inválido.' };
  if (msg.length < 5) return { ok: false, erro: 'Escreva sua mensagem.' };
  const sh = criaContato_(ss);
  sh.insertRowsBefore(2, 1 + LINHAS_ENTRE_CONTATOS); // mensagem nova no topo + 3 linhas em branco
  const linha = [agora_(), nome, email, tel, String(d.nick || '').slice(0, 20), msg];
  // texto puro: impede que algo digitado vire fórmula
  sh.getRange(2, 1, 1, linha.length).setNumberFormat('@').setValues([linha])
    .setFontWeight('normal').setBackground(null).setFontColor('#000000').setWrap(true).setVerticalAlignment('top');
  log_(ss, 'Planilha', 'Mensagem de contato recebida de ' + nome.split(' ')[0]);
  return { ok: true };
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
      .setFontWeight('bold').setBackground('#13235b').setFontColor('#ffffff');
    sh.setFrozenRows(1); sh.setColumnWidth(4, 420);
  }
  return sh;
}

/** Grava no LOG (mais recente no topo). Descrição: até 10 palavras. */
function log_(ss, tipo, descricao) {
  const sh = criaLog_(ss);
  const curta = String(descricao).split(/\s+/).slice(0, 10).join(' ');
  sh.insertRowBefore(2);
  sh.getRange(2, 1, 1, 4).setNumberFormat('@').setValues([[agora_(), VERSAO_SITE + '-' + VERSAO_PLANILHA, tipo, curta]])
    .setFontWeight('normal').setBackground(null).setFontColor('#000000');
}

function criaManual_(ss) {
  let sh = ss.getSheetByName('MANUAL');
  if (sh) return sh;
  sh = ss.insertSheet('MANUAL', 1);
  sh.getRange(1, 1, 1, 2).setValues([['Item', 'Como usar']])
    .setFontWeight('bold').setBackground('#13235b').setFontColor('#ffffff');
  sh.setColumnWidth(1, 140); sh.setColumnWidth(2, 560); sh.setFrozenRows(1);
  return sh;
}

function criaKey_(ss) {
  let sh = ss.getSheetByName('KEY');
  if (sh) return sh;
  sh = ss.insertSheet('KEY', 2);
  sh.getRange(1, 1, 1, CAB_KEY.length).setValues([CAB_KEY])
    .setFontWeight('bold').setBackground('#13235b').setFontColor('#ffffff');
  sh.getRange(2, 1, 2, 3).setValues([['TÉCNICA', '', 'SUPREME'], ['shino', '', 'ADMIN']]);
  sh.getRange(LINHA_USUARIOS_KEY - 1, 1).setValue('— usuários do site abaixo —').setFontColor('#6b7280');
  sh.getRange('A:K').setNumberFormat('@');
  sh.setFrozenRows(1);
  return sh;
}
