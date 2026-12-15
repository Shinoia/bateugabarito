/* Bateu Gabarito — app.js
   Site: GitHub Pages | Questões, gabarito, login e placar: Apps Script + planilha + Google Drive */
'use strict';

// ====== CONFIGURAÇÃO ======
const API_URL = 'https://script.google.com/macros/s/AKfycbyQoSLYPJ10eAeKTEA_KL2Z4I0_a39-VujBJG50qJD3m9rNBM3JBoLncPCUiOaTvUoC4w/exec';
const VERSAO_SITE = '0006';
const LIMITE_DIA = 3;

const BASE = new URL('.', document.currentScript.src).href;
const PROVAS = {
  ENEM: { titulo: 'ENEM', pasta: 'enem' },
  FUVEST: { titulo: 'FUVEST', pasta: 'fuvest' },
  CONCURSOS: { titulo: 'Concursos', pasta: 'concursos' },
};
// órgão -> aba da planilha (página Concursos)
const GRUPO_ORGAO = {
  PMERJ: 'PM', PMDF: 'PM', 'PM RR': 'PM', 'PM AC': 'PM',
  BB: 'BANCOS', CAIXA: 'BANCOS', BNB: 'BANCOS', BASA: 'BANCOS', BANRISUL: 'BANCOS',
  BACEN: 'BACEN', AGU: 'AGU', 'RECEITA FEDERAL': 'RECEITA', INSS: 'INSS', 'MINISTÉRIO DA SAÚDE': 'SAUDE',
};

// ====== UTILIDADES ======
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const url = (p) => (/^https?:/.test(p) ? p : BASE + p);
const ls = {
  get(k, d) { try { const v = localStorage.getItem('bg_' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('bg_' + k, JSON.stringify(v)); } catch (e) { /* sem armazenamento */ } },
  del(k) { try { localStorage.removeItem('bg_' + k); } catch (e) { /* idem */ } },
};

function md(t) {
  let h = esc(t);
  h = h.replace(/!\[[^\]]*\]\(([^)\s]+)\)/g, (_, s) => `<img src="${esc(url(s))}" alt="Imagem da questão" loading="lazy">`);
  h = h.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
  h = h.replace(/\n{2,}/g, '</p><p>').replace(/\n/g, '<br>');
  return '<p>' + h + '</p>';
}

// Progresso: 2 bits por questão (0 = não respondida, 1 = acertou, 2 = errou), em base64
function decodifica(b64, n) {
  const out = new Uint8Array(n);
  if (!b64) return out;
  let bin; try { bin = atob(b64); } catch (e) { return out; }
  for (let i = 0; i < n; i++) {
    const byte = bin.charCodeAt(i >> 2) || 0;
    out[i] = (byte >> ((i & 3) * 2)) & 3;
  }
  return out;
}
function codifica(arr) {
  const bytes = new Uint8Array(Math.ceil(arr.length / 4));
  arr.forEach((v, i) => { bytes[i >> 2] |= (v & 3) << ((i & 3) * 2); });
  let bin = ''; bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin);
}
function juntaProgresso(local, remoto, n) {
  const a = decodifica(local, n), b = decodifica(remoto, n);
  for (let i = 0; i < n; i++) if (!a[i] && b[i]) a[i] = b[i];
  return codifica(a);
}

// ====== API (planilha) ======
async function api(dados) {
  try {
    const r = await fetch(API_URL, { method: 'POST', body: JSON.stringify(dados) });
    const j = await r.json();
    if (j.versaoPlanilha) { ls.set('versaoPlanilha', j.versaoPlanilha); rodape(); }
    return j;
  } catch (e) { return { ok: false, erro: 'Sem conexão com a planilha. Tente de novo.' }; }
}

const sessao = {
  get() { return ls.get('sessao', null); },
  set(s) { ls.set('sessao', s); },
  atualiza(r) { const s = this.get(); if (s && r && r.acesso) { s.acesso = r.acesso; s.restantes = r.restantes; this.set(s); } },
  sair() { ls.del('sessao'); ls.del('remoto'); },
};

function rodape() {
  const el = $('#versao');
  if (el) el.textContent = `SI v${VERSAO_SITE} - PLA v${ls.get('versaoPlanilha', '----')}`;
}

// ====== LOGIN / CADASTRO (todas as páginas) ======
function statusAcesso() {
  const s = sessao.get();
  if (!s) return '';
  if (s.acesso === 'total') return '<span class="selo ok">Acesso total</span>';
  const r = s.restantes == null ? LIMITE_DIA : s.restantes;
  return `<span class="selo">${r} de ${LIMITE_DIA} questões hoje</span>`;
}

function montaLogin(aoEntrar) {
  const box = $('#login');
  if (!box) return;
  const s = sessao.get();
  if (s) {
    box.innerHTML = `<span>Olá, <b>${esc(s.nick)}</b></span> ${statusAcesso()} <button class="link" id="sair">Sair</button>`;
    $('#sair').onclick = () => { sessao.sair(); location.reload(); };
    return;
  }
  box.innerHTML = '<button id="abre-login">Entrar</button> <button id="abre-cad" class="sec">Criar conta</button>';
  $('#abre-login').onclick = () => abreModal('entrar', aoEntrar);
  $('#abre-cad').onclick = () => abreModal('cadastro', aoEntrar);
}

function abreModal(modo, aoEntrar) {
  let m = $('#modal');
  if (!m) { m = document.createElement('div'); m.id = 'modal'; document.body.appendChild(m); }
  const cad = modo === 'cadastro';
  m.innerHTML = `<div class="fundo-modal"></div><form class="caixa" id="f-conta" novalidate>
    <button type="button" class="fechar" aria-label="Fechar">×</button>
    <h2>${cad ? 'Criar conta' : 'Entrar'}</h2>
    <label>Nick <input id="c-nick" maxlength="20" autocomplete="username" required></label>
    <label>Código (senha) <input id="c-cod" type="password" maxlength="20" autocomplete="${cad ? 'new-password' : 'current-password'}" required></label>
    ${cad ? `
    <label>Nome completo <input id="c-nome" maxlength="80" autocomplete="name" required></label>
    <label>Telefone com DDD <input id="c-tel" maxlength="16" inputmode="tel" autocomplete="tel" placeholder="(11) 91234-5678" required></label>
    <label>E-mail <input id="c-email" type="email" maxlength="80" autocomplete="email" required></label>
    <div class="linha2">
      <label>CEP <input id="c-cep" maxlength="9" inputmode="numeric" autocomplete="postal-code" placeholder="00000-000" required></label>
      <label>Número <input id="c-num" maxlength="10" required></label>
    </div>
    <small id="c-end" class="end"></small>
    <label class="aceite"><input type="checkbox" id="c-aceite"> Li e aceito a <a href="${BASE}privacidade.html" target="_blank">Política de Privacidade</a></label>` : ''}
    <button id="c-ok">${cad ? 'Criar conta' : 'Entrar'}</button>
    <small id="c-msg"></small>
    <p class="troca">${cad ? 'Já tem conta? <a href="#" id="c-troca">Entrar</a>' : 'Novo por aqui? <a href="#" id="c-troca">Criar conta</a>'}</p>
  </form>`;
  m.hidden = false;
  const fecha = () => { m.hidden = true; };
  m.querySelector('.fechar').onclick = fecha;
  m.querySelector('.fundo-modal').onclick = fecha;
  if (cad) {
    $('#c-cep').addEventListener('input', async () => {
      const cep = $('#c-cep').value.replace(/\D/g, ''), out = $('#c-end');
      if (cep.length !== 8) { out.textContent = ''; return; }
      out.textContent = 'Buscando endereço…';
      try {
        const j = await (await fetch(`https://viacep.com.br/ws/${cep}/json/`)).json();
        out.textContent = j.erro ? 'CEP não encontrado.' : [j.logradouro, j.bairro, `${j.localidade} - ${j.uf}`].filter(Boolean).join(', ');
      } catch (e) { out.textContent = ''; }
    });
  }
  $('#c-troca').onclick = (ev) => { ev.preventDefault(); abreModal(cad ? 'entrar' : 'cadastro', aoEntrar); };
  $('#c-nick').focus();
  $('#f-conta').onsubmit = async (ev) => {
    ev.preventDefault();
    const msg = $('#c-msg');
    const d = { acao: 'login', nick: $('#c-nick').value.trim(), codigo: $('#c-cod').value.trim() };
    if (!/^[A-Za-z0-9_]{3,20}$/.test(d.nick)) { msg.textContent = 'Nick: 3 a 20 letras, números ou _.'; return; }
    if (d.codigo.length < 4) { msg.textContent = 'Código: pelo menos 4 caracteres.'; return; }
    if (cad) {
      Object.assign(d, { cadastro: true, nome: $('#c-nome').value.trim(), telefone: $('#c-tel').value, email: $('#c-email').value.trim(),
        cep: $('#c-cep').value, numero: $('#c-num').value.trim(), aceite: $('#c-aceite').checked });
      if (d.nome.split(/\s+/).length < 2) { msg.textContent = 'Informe nome e sobrenome.'; return; }
      if (!/^\d{10,11}$/.test(d.telefone.replace(/\D/g, ''))) { msg.textContent = 'Telefone com DDD (10 ou 11 números).'; return; }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(d.email)) { msg.textContent = 'E-mail inválido.'; return; }
      if (!/^\d{8}$/.test(d.cep.replace(/\D/g, ''))) { msg.textContent = 'CEP precisa de 8 números.'; return; }
      if (!d.numero) { msg.textContent = 'Informe o número do endereço.'; return; }
      if (!d.aceite) { msg.textContent = 'Marque o aceite da Política de Privacidade.'; return; }
    }
    $('#c-ok').disabled = true; msg.textContent = cad ? 'Criando conta…' : 'Entrando…';
    const r = await api(d);
    $('#c-ok').disabled = false;
    if (!r.ok) { msg.textContent = r.erro || 'Não deu certo.'; return; }
    sessao.set({ nick: d.nick, codigo: d.codigo, acesso: r.acesso, restantes: r.restantes });
    ls.set('remoto', r.progresso || {});
    fecha();
    if (aoEntrar) aoEntrar(); else location.reload();
  };
}

// ====== PÁGINA INICIAL ======
async function iniciaHome() {
  montaLogin();
  rodape();
  const lista = $('#ranking');
  const r = await api({ acao: 'ranking' });
  if (!lista) return;
  if (!r.ok) { lista.innerHTML = `<p class="muted">${esc(r.erro)}</p>`; return; }
  const abas = Object.keys(r.ranking || {});
  if (!abas.length) { lista.innerHTML = '<p class="muted">Ninguém no ranking ainda. Seja o primeiro!</p>'; return; }
  lista.innerHTML = abas.map((aba) => `
    <div class="rank"><h3>${esc(aba)}</h3><ol>${r.ranking[aba].map((u) =>
      `<li><span>${esc(u.nick)}</span><b>${u.acertos}</b><small>${u.pct}%</small></li>`).join('')}</ol></div>`).join('');
}

// ====== PROVÃO ======
async function iniciaProvao(chave) {
  const prova = PROVAS[chave];
  rodape();
  const app = $('#provao');
  let idx;
  try {
    idx = await (await fetch(url(`dados/${prova.pasta}/indice.json`), { cache: 'no-cache' })).json();
  } catch (e) { idx = null; }
  if (!idx || !idx.total) {
    app.innerHTML = `<div class="vazio"><h2>Em preparação</h2>
      <p>As questões públicas de concursos estão sendo organizadas.</p>
      <p class="muted">BACEN · AGU · Receita Federal · INSS · Bancos · Ministério da Saúde · PMERJ · PMDF · PM RR · PM AC</p></div>`;
    montaLogin();
    return;
  }
  const n = idx.total;
  const amostra = new Set(idx.amostra || []);
  const grupoDe = (i) => (idx.orgaos ? (GRUPO_ORGAO[idx.orgaos[i]] || idx.orgaos[i]) : chave);
  const grupos = [...new Set(Array.from({ length: n }, (_, i) => grupoDe(i)))];
  const posNoGrupo = new Array(n); const tamGrupo = {};
  for (let i = 0; i < n; i++) { const g = grupoDe(i); posNoGrupo[i] = tamGrupo[g] = (tamGrupo[g] ?? -1) + 1; }
  Object.keys(tamGrupo).forEach((g) => { tamGrupo[g] += 1; });

  const st = new Uint8Array(n);
  function carregaEstado() {
    st.fill(0);
    const remoto = ls.get('remoto', {});
    grupos.forEach((g) => {
      const cod = juntaProgresso(ls.get('prog_' + g, ''), remoto[g] || '', tamGrupo[g]);
      ls.set('prog_' + g, cod);
      const arr = decodifica(cod, tamGrupo[g]);
      for (let i = 0; i < n; i++) if (grupoDe(i) === g) st[i] = arr[posNoGrupo[i]];
    });
  }
  function salvaLocal(g) {
    const arr = new Uint8Array(tamGrupo[g]);
    for (let i = 0; i < n; i++) if (grupoDe(i) === g) arr[posNoGrupo[i]] = st[i];
    ls.set('prog_' + g, codifica(arr));
  }
  carregaEstado();

  // ----- sincronização do placar com a planilha -----
  const sujos = new Set(); let pendentes = 0;
  function pacote(g) {
    let ac = 0, er = 0, orgao = '';
    for (let i = 0; i < n; i++) if (grupoDe(i) === g) { if (st[i] === 1) ac++; else if (st[i] === 2) er++; if (st[i] && idx.orgaos) orgao = idx.orgaos[i]; }
    const s = sessao.get();
    return { acao: 'salvar', nick: s.nick, codigo: s.codigo, grupo: g, acertos: ac, erros: er, total: tamGrupo[g], progresso: ls.get('prog_' + g, ''), orgao };
  }
  async function sincroniza(beacon) {
    if (!sessao.get() || !sujos.size) return;
    const lista = [...sujos]; sujos.clear(); pendentes = 0;
    for (const g of lista) {
      const p = pacote(g);
      if (beacon && navigator.sendBeacon) navigator.sendBeacon(API_URL, new Blob([JSON.stringify(p)], { type: 'text/plain' }));
      else {
        const r = await api(p);
        if (r.ok) { const rem = ls.get('remoto', {}); rem[g] = p.progresso; ls.set('remoto', rem); } else sujos.add(g);
      }
    }
  }
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') sincroniza(true); });
  window.addEventListener('pagehide', () => sincroniza(true));

  const aoEntrar = async () => {
    montaLogin(aoEntrar); carregaEstado();
    grupos.forEach((g) => sujos.add(g)); await sincroniza(); novaFila();
  };
  montaLogin(aoEntrar);

  // ----- filtros -----
  const areas = [...new Set(idx.areas)].sort();
  const extra = idx.orgaos ? [...new Set(idx.orgaos)].sort() : [];
  app.innerHTML = `
    <div class="barra">
      <label>Área <select id="f-area"><option value="">Todas</option>${areas.map((a) => `<option>${esc(a)}</option>`).join('')}</select></label>
      ${extra.length ? `<label>Órgão <select id="f-org"><option value="">Todos</option>${extra.map((a) => `<option>${esc(a)}</option>`).join('')}</select></label>` : ''}
      <div id="placar" class="placar"></div>
    </div>
    <div id="questao" class="questao"></div>
    <details class="detalhe"><summary>Desempenho por área</summary><div id="por-area"></div>
      <button class="link perigo" id="zerar">Zerar meu progresso nesta prova</button></details>`;

  let fila = [];
  function filtrada(i) {
    const fa = $('#f-area').value, fo = $('#f-org') ? $('#f-org').value : '';
    return (!fa || idx.areas[i] === fa) && (!fo || idx.orgaos[i] === fo);
  }
  function novaFila() {
    const logado = !!sessao.get();
    fila = [];
    for (let i = 0; i < n; i++) if (!st[i] && filtrada(i) && (logado || amostra.has(i))) fila.push(i);
    for (let i = fila.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [fila[i], fila[j]] = [fila[j], fila[i]]; }
    if (!logado) fila.sort((a, b) => a - b);
    placar(); proxima();
  }
  $('#f-area').onchange = novaFila;
  if ($('#f-org')) $('#f-org').onchange = novaFila;
  $('#zerar').onclick = () => {
    if (!confirm('Zerar todo o seu progresso nesta prova? Acertos e erros voltam a zero.')) return;
    st.fill(0); grupos.forEach((g) => { salvaLocal(g); sujos.add(g); });
    const rem = ls.get('remoto', {}); grupos.forEach((g) => { rem[g] = ''; }); ls.set('remoto', rem);
    sincroniza(); novaFila();
  };

  function placar() {
    let ac = 0, er = 0, tot = 0;
    for (let i = 0; i < n; i++) if (filtrada(i)) { tot++; if (st[i] === 1) ac++; else if (st[i] === 2) er++; }
    const resp = ac + er;
    $('#placar').innerHTML = `<span>${resp}/${tot}</span><span class="ok">✔ ${ac}</span><span class="ruim">✘ ${er}</span><span>${resp ? Math.round((ac / resp) * 100) : 0}%</span>`;
    const pa = {};
    for (let i = 0; i < n; i++) { const a = idx.areas[i]; pa[a] = pa[a] || [0, 0, 0]; pa[a][2]++; if (st[i] === 1) pa[a][0]++; else if (st[i] === 2) pa[a][1]++; }
    $('#por-area').innerHTML = '<table><tr><th>Área</th><th>Acertos</th><th>Erros</th><th>Feitas</th></tr>' +
      Object.keys(pa).sort().map((a) => `<tr><td>${esc(a)}</td><td>${pa[a][0]}</td><td>${pa[a][1]}</td><td>${pa[a][0] + pa[a][1]}/${pa[a][2]}</td></tr>`).join('') + '</table>';
  }

  function credenciais() { const s = sessao.get(); return s ? { nick: s.nick, codigo: s.codigo } : {}; }
  const cacheQ = {};
  function buscaQuestao(i) {
    if (!cacheQ[i]) cacheQ[i] = api({ acao: 'questao', prova: chave, pos: i, ...credenciais() }).then((r) => { if (!r.ok) delete cacheQ[i]; return r; });
    return cacheQ[i];
  }

  function bloqueio(r) {
    const box = $('#questao');
    if (!sessao.get()) {
      box.innerHTML = `<div class="vazio"><h2>Gostou?</h2>
        <p>Sem conta você faz as ${amostra.size} questões de amostra. Crie sua conta grátis para continuar.</p>
        <p><button id="b-cad">Criar conta</button> <button id="b-ent" class="sec">Entrar</button></p></div>`;
      $('#b-cad').onclick = () => abreModal('cadastro', aoEntrar);
      $('#b-ent').onclick = () => abreModal('entrar', aoEntrar);
      return;
    }
    const s = sessao.get(); s.restantes = 0; sessao.set(s); montaLogin(aoEntrar);
    box.innerHTML = `<div class="vazio"><h2>Até amanhã!</h2>
      <p>${esc(r && r.erro ? r.erro : `Você já usou as ${LIMITE_DIA} questões de hoje.`)}</p>
      <p class="muted">Quer acesso a todas as questões? Fale com o administrador do site.</p></div>`;
  }

  async function proxima() {
    const box = $('#questao');
    if (!fila.length) {
      if (!sessao.get()) { bloqueio(); return; }
      box.innerHTML = '<div class="vazio"><h2>Bateu o gabarito! 🎉</h2><p>Você respondeu todas as questões deste filtro.</p></div>';
      return;
    }
    const i = fila.shift();
    box.innerHTML = '<p class="muted">Carregando questão…</p>';
    const r = await buscaQuestao(i);
    if (!r.ok) {
      fila.unshift(i);
      if (r.limite || r.login) { bloqueio(r); return; }
      box.innerHTML = `<div class="vazio"><p>${esc(r.erro || 'Erro ao carregar a questão.')}</p><button id="tenta">Tentar de novo</button></div>`;
      $('#tenta').onclick = proxima;
      return;
    }
    sessao.atualiza(r); montaLogin(aoEntrar);
    mostra(r.q, i);
    // acesso total: já busca a próxima para ficar rápido
    const s = sessao.get();
    if (s && s.acesso === 'total' && fila.length) buscaQuestao(fila[0]);
  }

  let primeira = true;
  function mostra(q, i) {
    const box = $('#questao');
    const digitar = q.tipo === 'digitar';
    box.innerHTML = `
      <div class="cab"><span class="tag">${esc(q.area)}</span>${q.disc !== q.area ? `<span class="tag">${esc(q.disc)}</span>` : ''}
        <span class="tag">${esc(q.orgao || chave)} ${q.ano}</span>${digitar ? '<span class="tag adapt">adaptada</span>' : ''}${amostra.has(i) ? '<span class="tag gratis">amostra grátis</span>' : ''}</div>
      <div class="ctx">${md(q.ctx)}</div>
      ${q.intro ? `<div class="intro">${md(q.intro)}</div>` : ''}
      <div id="resp"></div>
      <div id="feed" class="feed"></div>
      <div class="acoes"><button class="link" id="pular">Pular</button><button id="prox" hidden>Próxima ›</button></div>
      <small class="fonte">Fonte: ${esc(q.fonte)}${digitar ? ' — adaptada para resposta digitada' : ''}</small>`;
    $('#pular').onclick = () => { fila.push(i); proxima(); };
    $('#prox').onclick = proxima;
    if (digitar) campoDigitar(q, i); else alternativas(q, i);
    if (!primeira) box.scrollIntoView({ behavior: 'smooth', block: 'start' });
    primeira = false;
  }

  async function confere(i, tipo, resposta) {
    $('#feed').innerHTML = '<div class="muted">Conferindo…</div>';
    const r = await api({ acao: 'responder', prova: chave, pos: i, tipo, resposta, ...credenciais() });
    if (!r.ok) { $('#feed').innerHTML = `<div class="ruim">${esc(r.erro || 'Erro ao conferir.')}</div>`; return null; }
    return r;
  }

  function alternativas(q, i) {
    $('#resp').innerHTML = '<div class="alts">' + q.alts.map((a) => `
      <button class="alt" data-l="${a.l}"><b>${a.l}</b><span>${a.img ? `<img src="${esc(url(a.img))}" alt="Alternativa ${a.l}">` : ''}${a.t ? md(a.t) : ''}</span></button>`).join('') + '</div>';
    const botoes = document.querySelectorAll('.alt');
    botoes.forEach((b) => {
      b.onclick = async () => {
        botoes.forEach((x) => { x.disabled = true; });
        b.classList.add('marcada');
        const r = await confere(i, 'letra', b.dataset.l);
        if (!r) { botoes.forEach((x) => { x.disabled = false; }); b.classList.remove('marcada'); return; }
        botoes.forEach((x) => { if (x.dataset.l === r.c) x.classList.add('certa'); });
        if (!r.certo) b.classList.add('errada');
        registra(i, r.certo, `Resposta: <b>${esc(r.c)}</b>`);
      };
    });
  }

  function campoDigitar(q, i) {
    const dica = q.modo === 'numero' ? 'Digite só o número (ex.: 24 ou 12,5)' : 'Digite a resposta';
    $('#resp').innerHTML = `
      <form id="f-dig" class="digitar">
        <input id="dig" autocomplete="off" placeholder="${dica}" ${q.modo === 'numero' ? 'inputmode="decimal"' : ''} required>
        <button>Responder</button>
      </form>
      <button class="link" id="ver-alts">Não sei digitar, mostrar alternativas</button>`;
    $('#ver-alts').onclick = () => alternativas(q, i);
    $('#f-dig').onsubmit = async (ev) => {
      ev.preventDefault();
      $('#dig').disabled = true; $('#f-dig button').disabled = true;
      const r = await confere(i, 'digitar', $('#dig').value);
      if (!r) { $('#dig').disabled = false; $('#f-dig button').disabled = false; return; }
      $('#ver-alts').remove();
      registra(i, r.certo, `Resposta: <b>${esc(r.texto)}</b> (alternativa ${esc(r.c)})`);
    };
  }

  function registra(i, certo, texto) {
    st[i] = certo ? 1 : 2;
    const g = grupoDe(i);
    salvaLocal(g); sujos.add(g); pendentes++;
    $('#feed').innerHTML = `<div class="${certo ? 'ok' : 'ruim'}">${certo ? '✔ Acertou!' : '✘ Errou.'} ${texto}</div>`;
    $('#pular').hidden = true; $('#prox').hidden = false; $('#prox').focus({ preventScroll: true });
    placar();
    const s = sessao.get();
    if (pendentes >= 10 || (s && s.acesso !== 'total')) sincroniza();
  }

  novaFila();
}

// ====== CONTATO (página de privacidade) ======
function iniciaContato() {
  rodape();
  const f = $('#fale');
  if (!f) return;
  const s = sessao.get();
  f.onsubmit = async (ev) => {
    ev.preventDefault();
    const res = $('#ct-res');
    const d = { acao: 'contato', nome: $('#ct-nome').value.trim(), email: $('#ct-email').value.trim(),
      telefone: $('#ct-tel').value.trim(), mensagem: $('#ct-msg').value.trim(), site: $('#ct-site').value, nick: s ? s.nick : '' };
    if (d.nome.length < 3) { res.textContent = 'Informe seu nome.'; return; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(d.email)) { res.textContent = 'E-mail inválido.'; return; }
    if (d.mensagem.length < 5) { res.textContent = 'Escreva sua mensagem.'; return; }
    $('#ct-ok').disabled = true; res.textContent = 'Enviando…';
    const r = await api(d);
    $('#ct-ok').disabled = false;
    if (!r.ok) { res.textContent = r.erro || 'Não deu certo. Tente de novo.'; return; }
    f.reset(); res.textContent = 'Mensagem enviada! Responderemos pelo seu e-mail.';
  };
  api({ acao: 'versao' });
}

window.BG = { iniciaHome, iniciaProvao, iniciaContato, _teste: { codifica, decodifica, juntaProgresso } };
