/* Bateu Gabarito — app.js
   Site: GitHub Pages | Questões, gabarito, login e placar: Apps Script + planilha + Google Drive */
'use strict';

// ====== CONFIGURAÇÃO ======
const API_URL = 'https://script.google.com/macros/s/AKfycbyQoSLYPJ10eAeKTEA_KL2Z4I0_a39-VujBJG50qJD3m9rNBM3JBoLncPCUiOaTvUoC4w/exec';
const VERSAO_SITE = '0104';
const ESPERA_AUTO = 1500; // ms até ir para a próxima depois de acertar
const LIMITE_DIA = 3;

const BASE = new URL('.', document.currentScript.src).href;
const PROVAS = {
  ENEM: { titulo: 'ENEM', pasta: 'enem' },
  FUVEST: { titulo: 'FUVEST', pasta: 'fuvest' },
  UNICAMP: { titulo: 'UNICAMP', pasta: 'unicamp' },
  'P-VESTIBULAR': { titulo: 'Vestibulares', pasta: 'vestibular' },
  ENCCEJA: { titulo: 'ENCCEJA', pasta: 'encceja' },
  'P-ENADE': { titulo: 'Enade', pasta: 'enade' },
  'P-PND': { titulo: 'Prova Nacional Docente', pasta: 'pnd' },
  'P-MEDICINA': { titulo: 'Revalida e Enamed', pasta: 'medicina' },
  CONCURSOS: { titulo: 'Concursos', pasta: 'concursos' },
};
// Concursos por estado: prova C-SP, pasta dados/concursos/sp
const ESTADOS = { AC: 'Acre', AL: 'Alagoas', AP: 'Amapá', AM: 'Amazonas', BA: 'Bahia', CE: 'Ceará', DF: 'Distrito Federal',
  ES: 'Espírito Santo', GO: 'Goiás', MA: 'Maranhão', MT: 'Mato Grosso', MS: 'Mato Grosso do Sul', MG: 'Minas Gerais', PA: 'Pará',
  PB: 'Paraíba', PR: 'Paraná', PE: 'Pernambuco', PI: 'Piauí', RJ: 'Rio de Janeiro', RN: 'Rio Grande do Norte', RS: 'Rio Grande do Sul',
  RO: 'Rondônia', RR: 'Roraima', SC: 'Santa Catarina', SP: 'São Paulo', SE: 'Sergipe', TO: 'Tocantins' };
const LOCAIS = { BR: 'Nacionais', ...ESTADOS }; // C-BR: concursos nacionais (Banco do Brasil, INSS...)
function provaInfo(chave) {
  if (PROVAS[chave]) return PROVAS[chave];
  const m = /^C-([A-Z]{2})$/.exec(chave);
  return m && LOCAIS[m[1]] ? { titulo: 'Concursos ' + (m[1] === 'BR' ? 'Nacionais' : m[1]), pasta: 'concursos/' + m[1].toLowerCase(), uf: m[1] } : null;
}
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

// as imagens das questões ficam em WebP; os arquivos do Drive ainda citam .png e .jpg
const urlImg = (s) => url(String(s).replace(/^(\.?\/?img\/.+)\.(png|jpe?g)$/, '$1.webp'));
function md(t) {
  let h = esc(t);
  h = h.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (_, alt, s) => `<img src="${esc(urlImg(s))}" alt="${/^Texto da imagem: /.test(alt) ? alt : 'Imagem da questão'}" loading="lazy" title="Toque para ampliar">`);
  h = h.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
  h = h.replace(/⟦_([^⟧]*)⟧/g, '<sub>$1</sub>').replace(/⟦\^([^⟧]*)⟧/g, '<sup>$1</sup>'); // índice e expoente
  h = h.replace(/(^|\n)\s*-{3,}\s*(?=\n|$)/g, '$1\n').replace(/^\s+|\s+$/g, '');
  h = h.replace(/\n{2,}/g, '</p><p>').replace(/\n/g, '<br>');
  return '<p>' + h + '</p>';
}

function norm(t) { return String(t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
// ====== MÁSCARAS (cadastro) ======
const soDigitos = (v) => String(v || '').replace(/\D/g, '');
function fmtTel(v) { // (xx)xxx.xxx.xxx
  const d = soDigitos(v).slice(0, 11);
  let o = '';
  if (d.length) o = '(' + d.slice(0, 2);
  if (d.length >= 2) o += ')';
  if (d.length > 2) o += d.slice(2, 5);
  if (d.length > 5) o += '.' + d.slice(5, 8);
  if (d.length > 8) o += '.' + d.slice(8, 11);
  return o;
}
/** Aplica a máscara enquanto digita: letras não entram. */
function mascara(input, fmt) {
  if (!input) return;
  input.addEventListener('input', () => { input.value = fmt(input.value); });
  input.addEventListener('keypress', (ev) => { if (ev.key.length === 1 && !/\d/.test(ev.key)) ev.preventDefault(); });
}

const chaveProg = (g) => 'prog_' + sessao.quem() + '_' + g;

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
    if (j.versaoPlanilha) { ls.set('versaoPlanilha', j.versaoPlanilha); rodape(); mostraExcluir(); }
    return j;
  } catch (e) { return { ok: false, erro: 'Sem conexão com a planilha. Tente de novo.' }; }
}

const sessao = {
  get() { return ls.get('sessao', null); },
  set(s) { ls.set('sessao', s); },
  atualiza(r) { const s = this.get(); if (s && r && r.acesso) { s.acesso = r.acesso; s.restantes = r.restantes; this.set(s); } },
  professor() { return this.perfil() === 'PROFESSOR'; },
  // "ver como" (SUPREME): o site age como outro usuário, só para olhar
  quem() { const s = this.get(); return s ? (s.como ? s.como.nick : s.nick) : 'anon'; },
  perfil() { const s = this.get(); return s ? (s.como ? s.como.perfil : s.perfil) : ''; },
  admin() { const s = this.get(); return !!(s && !s.como && (s.perfil === 'ADMIN' || s.perfil === 'SUPREME')); },
  sair() { ls.del('sessao'); ls.del('remoto'); },
};

function rodape() {
  const el = $('#versao');
  if (el) el.textContent = `Si v${VERSAO_SITE.slice(-3)} - Pla v${String(ls.get('versaoPlanilha', '---')).slice(-3)}`;
}

// ====== ACESSIBILIDADE (mesmo painel do Nobusão) ======
const ACESS = ['dalt', 'bv', 'contraste', 'disl', 'mov', 'ler', 'voz', 'alvos', 'tempo', 'libras'];
const acessOn = (k) => document.documentElement.hasAttribute('data-' + k);
function setAcess(k, v) {
  try { localStorage.setItem('bg_a_' + k, v ? '1' : '0'); } catch (e) { /* sem armazenamento */ }
  if (v) document.documentElement.setAttribute('data-' + k, ''); else document.documentElement.removeAttribute('data-' + k);
  if (k === 'libras') { if (v) ligaLibras(); else desligaLibras(); }
  if (k === 'voz') botoesFala();
}
function setFonte(v) {
  try { localStorage.setItem('bg_a_fonte', v); } catch (e) { /* idem */ }
  if (v && v !== '1') document.documentElement.setAttribute('data-fonte', v); else document.documentElement.removeAttribute('data-fonte');
  document.querySelectorAll('[data-fonte-b]').forEach((b) => { const on = b.dataset.fonteB === (v || '1'); b.classList.toggle('sel', on); b.setAttribute('aria-pressed', on); });
}

function fala(texto) {
  if (!('speechSynthesis' in window) || !texto) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(String(texto).replace(/\s+/g, ' ').slice(0, 3000));
  u.lang = 'pt-BR'; u.rate = 0.95;
  const voz = speechSynthesis.getVoices().find((v) => /^pt(-|_)BR/i.test(v.lang)) || speechSynthesis.getVoices().find((v) => /^pt/i.test(v.lang));
  if (voz) u.voice = voz;
  speechSynthesis.speak(u);
}

// "Ler a questão": botão 🔊 em cada questão
function botoesFala() {
  document.querySelectorAll('.questao .cab, .cartao-corpo .cab').forEach((cab) => {
    let b = cab.querySelector('.falar');
    if (!acessOn('voz')) { if (b) b.remove(); return; }
    if (b) return;
    b = document.createElement('button');
    b.type = 'button'; b.className = 'falar'; b.textContent = '🔊 Ouvir';
    b.setAttribute('aria-label', 'Ouvir a questão em voz alta');
    b.onclick = () => {
      const q = cab.parentElement;
      const partes = [q.querySelector('.ctx'), q.querySelector('.intro')].filter(Boolean).map((e) => e.innerText);
      q.querySelectorAll('.alt').forEach((a) => partes.push('Alternativa ' + a.innerText.replace(/\n+/g, '. ')));
      fala(partes.join('. '));
    };
    cab.appendChild(b);
  });
}
new MutationObserver(() => { if (acessOn('voz')) botoesFala(); }).observe(document.documentElement, { childList: true, subtree: true });

// "Ler o que eu tocar"
document.addEventListener('click', (ev) => {
  if (!acessOn('ler')) return;
  const el = ev.target;
  if (!el || el.closest('button,a,input,select,textarea,label,[role=button],.acess')) return;
  const b = el.closest('p,h1,h2,h3,li,small,span,div,b,td');
  const t = b && (b.innerText || '').trim();
  if (t && t.length <= 1500) fala(t);
}, true);

// Libras: VLibras do Governo Federal, carregado só quando a pessoa liga
function ligaLibras() {
  let w = document.querySelector('[vw]');
  if (w) { w.style.display = ''; return; }
  w = document.createElement('div');
  w.setAttribute('vw', ''); w.className = 'enabled';
  w.innerHTML = '<div vw-access-button class="active"></div><div vw-plugin-wrapper><div class="vw-plugin-top-wrapper"></div></div>';
  document.body.appendChild(w);
  const sc = document.createElement('script');
  sc.src = 'https://vlibras.gov.br/app/vlibras-plugin.js';
  sc.onload = () => { try { new window.VLibras.Widget('https://vlibras.gov.br/app'); if (document.readyState === 'complete' && typeof window.onload === 'function') window.onload(); } catch (e) { /* segue */ } };
  sc.onerror = () => { w.remove(); alert('Não foi possível abrir o VLibras agora. Tente mais tarde.'); };
  document.head.appendChild(sc);
}
function desligaLibras() { const w = document.querySelector('[vw]'); if (w) w.style.display = 'none'; }

function acessPainel() {
  const op = (k, ic, t, d) => `<label class="ac-op"><input type="checkbox" data-acess="${k}" ${acessOn(k) ? 'checked' : ''}><span><b>${ic} ${t}</b><small>${d}</small></span></label>`;
  let f = '1'; try { f = localStorage.getItem('bg_a_fonte') || '1'; } catch (e) { /* idem */ }
  const fb = (v, t, px) => `<button type="button" class="ac-fonte ${f === v ? 'sel' : ''}" data-fonte-b="${v}" aria-pressed="${f === v}" style="font-size:${px}px">${t}</button>`;
  let m = $('#modal');
  if (!m) { m = document.createElement('div'); m.id = 'modal'; document.body.appendChild(m); }
  m.innerHTML = `<div class="fundo-modal"></div><div class="caixa acess" role="dialog" aria-modal="true" aria-labelledby="ac-tit">
    <button type="button" class="fechar" aria-label="Fechar">×</button>
    <h2 id="ac-tit">♿ Acessibilidade</h2>
    <p class="muted">Vale para todo o site e para o app. Fica guardado neste aparelho.</p>
    <h3>👁️ Visão</h3>
    <div class="ac-linha"><b>🔠 Tamanho das letras</b><span class="ac-fontes" role="group" aria-label="Tamanho das letras">${fb('1', 'A', 16)}${fb('2', 'A+', 20)}${fb('3', 'A++', 24)}</span></div>
    ${op('bv', '🔍', 'Baixa visão', 'Letras maiores, mais grossas e mais contraste.')}
    ${op('contraste', '🌓', 'Alto contraste', 'Fundo preto com letras brancas e amarelas.')}
    ${op('dalt', '🎨', 'Modo daltônico', 'Azul e laranja no lugar de verde e vermelho, com ✔ e ✖.')}
    ${op('disl', '📖', 'Leitura facilitada (dislexia)', 'Mais espaço entre letras, palavras e linhas.')}
    ${op('mov', '🧘', 'Menos movimento', 'Tira animações e efeitos que mexem na tela.')}
    <h3>👂 Audição</h3>
    ${op('libras', '🤟', 'Tradução em Libras (VLibras)', 'Mostra o botão do VLibras, do Governo Federal, que traduz os textos para Libras.')}
    <p class="muted">O site não usa som: tudo o que importa está escrito na tela.</p>
    <h3>🔊 Leitura em voz alta</h3>
    ${op('voz', '🗣️', 'Ouvir a questão', 'Mostra o botão 🔊 Ouvir em cada questão, que lê o texto e as alternativas.')}
    ${op('ler', '👆', 'Ler o que eu tocar', 'Toque em qualquer texto e ouça. Os botões continuam funcionando normalmente.')}
    <h3>✋ Movimento e coordenação</h3>
    ${op('alvos', '👆', 'Botões maiores', 'Botões e espaços maiores, mais fáceis de tocar.')}
    ${op('tempo', '⏳', 'Mais tempo', 'Depois de acertar, a próxima questão só abre quando você tocar em Próxima.')}
    <h3>⌨️ Teclado e leitor de tela</h3>
    <p class="muted">O site funciona com teclado (Tab, Enter e Esc) e com leitores de tela como TalkBack, VoiceOver e NVDA. No começo de cada página há o atalho "Pular para o conteúdo".</p>
    <button type="button" class="ok-ac">Fechar</button></div>`;
  m.hidden = false;
  const fecha = () => { m.hidden = true; const b = $('.ac-flut'); if (b) b.focus(); };
  m.querySelector('.fechar').onclick = fecha; m.querySelector('.fundo-modal').onclick = fecha; m.querySelector('.ok-ac').onclick = fecha;
  m.querySelectorAll('[data-acess]').forEach((c) => { c.onchange = () => setAcess(c.dataset.acess, c.checked); });
  m.querySelectorAll('[data-fonte-b]').forEach((b) => { b.onclick = () => setFonte(b.dataset.fonteB); });
  m.querySelector('#ac-tit').setAttribute('tabindex', '-1'); m.querySelector('#ac-tit').focus();
}

function acessIni() {
  if (!document.querySelector('.ac-flut')) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'ac-flut'; b.textContent = '♿';
    b.setAttribute('aria-label', 'Acessibilidade'); b.title = 'Acessibilidade';
    b.onclick = acessPainel;
    document.body.appendChild(b);
  }
  if (acessOn('libras')) ligaLibras();
  // avisos de acerto/erro são lidos pelo leitor de tela
  document.querySelectorAll('.feed').forEach((f) => { f.setAttribute('role', 'status'); f.setAttribute('aria-live', 'polite'); });
}
document.addEventListener('keydown', (ev) => {
  if (ev.key !== 'Escape') return;
  const m = $('#modal'); if (m && !m.hidden) { m.hidden = true; }
  const pt = document.querySelector('.pergunta-tipo'); if (pt) pt.remove();
});
document.addEventListener('DOMContentLoaded', acessIni);

// ====== APP INSTALÁVEL (celular, tablet, computador) ======
let pedidoInstalar = null;
const jaInstalado = () => (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => { navigator.serviceWorker.register(BASE + 'sw.js', { scope: BASE }).catch(() => {}); });
}
window.addEventListener('beforeinstallprompt', (ev) => { ev.preventDefault(); pedidoInstalar = ev; botaoInstalar(); });
window.addEventListener('appinstalled', () => { pedidoInstalar = null; document.querySelectorAll('.instalar').forEach((b) => b.remove()); });

function comoInstalar() {
  const ua = navigator.userAgent;
  const ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  const android = /Android/.test(ua);
  const safariMac = /Macintosh/.test(ua) && /Safari/.test(ua) && !/Chrome|Chromium|Edg|Firefox/.test(ua) && !ios;
  const firefox = /Firefox|FxiOS/.test(ua), edge = /Edg/.test(ua), samsung = /SamsungBrowser/.test(ua);
  if (ios) return ['iPhone e iPad', ['Toque no botão <b>Compartilhar</b> (o quadrado com a seta para cima).', 'Escolha <b>Adicionar à Tela de Início</b>.', 'Toque em <b>Adicionar</b>. O ícone do Bateu Gabarito aparece junto dos seus apps.']];
  if (android && samsung) return ['Android (Samsung Internet)', ['Toque no menu <b>☰</b> no canto de baixo.', 'Escolha <b>Adicionar página a</b> e depois <b>Tela de início</b>.']];
  if (android && firefox) return ['Android (Firefox)', ['Toque no menu <b>⋮</b>.', 'Escolha <b>Instalar</b> ou <b>Adicionar à tela inicial</b>.']];
  if (android) return ['Android', ['Toque no menu <b>⋮</b> do navegador.', 'Escolha <b>Instalar app</b> ou <b>Adicionar à tela inicial</b>.']];
  if (safariMac) return ['Mac (Safari)', ['No menu de cima, clique em <b>Arquivo</b>.', 'Escolha <b>Adicionar ao Dock</b>.']];
  if (firefox) return ['Computador (Firefox)', ['O Firefox no computador não instala apps.', 'Abra este site no <b>Chrome</b> ou no <b>Edge</b> e clique em <b>Instalar app</b>.']];
  if (edge) return ['Computador (Edge)', ['Clique no menu <b>…</b> no canto de cima.', 'Escolha <b>Aplicativos</b> e depois <b>Instalar este site como aplicativo</b>.']];
  return ['Computador (Chrome)', ['Clique no ícone de instalar na barra de endereço (um monitor com uma seta).', 'Ou abra o menu <b>⋮</b>, vá em <b>Transmitir, salvar e compartilhar</b> e escolha <b>Instalar página como app</b>.']];
}

async function instalar() {
  if (pedidoInstalar) {
    pedidoInstalar.prompt();
    const r = await pedidoInstalar.userChoice.catch(() => null);
    if (r && r.outcome === 'accepted') { pedidoInstalar = null; document.querySelectorAll('.instalar').forEach((b) => b.remove()); }
    return;
  }
  const [onde, passos] = comoInstalar();
  let m = $('#modal');
  if (!m) { m = document.createElement('div'); m.id = 'modal'; document.body.appendChild(m); }
  m.innerHTML = `<div class="fundo-modal"></div><div class="caixa" role="dialog" aria-label="Instalar o app">
    <button type="button" class="fechar" aria-label="Fechar">×</button>
    <h2>Instalar o app</h2>
    <p class="muted">${esc(onde)}</p>
    <ol class="passos-inst">${passos.map((p) => `<li>${p}</li>`).join('')}</ol>
    <p class="muted">O app abre em tela cheia, com ícone próprio, e usa a mesma conta do site.</p>
    <button type="button" class="ok-inst">Entendi</button></div>`;
  m.hidden = false;
  const fecha = () => { m.hidden = true; };
  m.querySelector('.fechar').onclick = fecha; m.querySelector('.fundo-modal').onclick = fecha; m.querySelector('.ok-inst').onclick = fecha;
}

function botaoInstalar() {
  if (jaInstalado()) return;
  const login = $('#login');
  if (login && !document.querySelector('header .instalar')) {
    const b = document.createElement('button');
    b.className = 'instalar'; b.type = 'button'; b.textContent = '📲 Instalar app'; b.onclick = instalar;
    login.before(b);
  }
  document.querySelectorAll('[data-instalar]').forEach((b) => { b.hidden = false; b.onclick = instalar; });
}
document.addEventListener('DOMContentLoaded', botaoInstalar);

// ====== LOGIN / CADASTRO (todas as páginas) ======
function statusAcesso() {
  const s = sessao.get();
  if (!s || /\/free\/?$/.test(location.pathname)) return ''; // no Free não mostra quantidade
  if (s.acesso === 'total') return '<span class="selo ok">Acesso total</span>';
  const r = s.restantes == null ? LIMITE_DIA : s.restantes;
  return `<span class="selo">${r} de ${LIMITE_DIA} questões hoje</span>`;
}

function linkFree() {
  const s = sessao.get(), nav = document.querySelector('header nav');
  const ja = document.querySelector('#nav-free');
  if (!s) { if (ja) ja.remove(); document.querySelectorAll('.so-logado').forEach((e) => { e.hidden = true; }); return; }
  document.querySelectorAll('.so-logado').forEach((e) => { e.hidden = false; });
  if (ja || (nav && nav.hasAttribute('data-limpo'))) return; // página inicial: menu enxuto
  const a = document.createElement('a');
  a.id = 'nav-free'; a.href = BASE + 'free/'; a.textContent = 'Free';
  if (location.pathname.replace(/\/$/, '').endsWith('/free')) a.className = 'ativo';
  if (nav) nav.appendChild(a);
  else { const n = document.createElement('nav'); n.appendChild(a); document.querySelector('header .logo').after(n); }
}

// ====== MENU CONFORME O ESTADO ======
// estado da pessoa: o último aberto em Concursos ou, antes disso, o do cadastro
function ufMenu() {
  const u = ls.get('uf', '');
  if (ESTADOS[u]) return u;
  const c = sessao.get() ? ls.get('ufcad', '') : '';
  return ESTADOS[c] ? c : '';
}
function menuEstado() {
  const nav = document.querySelector('header nav');
  if (!nav) return;
  const uf = ufMenu();
  // FUVEST e UNICAMP são vestibulares de SP: só aparecem para SP (ou para quem ainda não tem estado)
  nav.querySelectorAll('a').forEach((a) => {
    const h = a.getAttribute('href') || '';
    if (/(fuvest|unicamp)\/?$/.test(h)) a.hidden = !!uf && uf !== 'SP' && !a.classList.contains('ativo');
  });
}

function montaLogin(aoEntrar) {
  const box = $('#login');
  if (!box) return;
  linkFree(); menuEstado();
  const s = sessao.get();
  if (s) {
    if (s.como) {
      box.innerHTML = `<span class="vendo">👁 Vendo como <b>${esc(s.como.nick)}</b> (${esc(s.como.perfil.toLowerCase())})</span>
        ${sessao.professor() ? `<a class="botao-link" href="${BASE}professor/">Área do professor</a>` : `<a class="botao-link" href="${BASE}#minhas-salas">Salas</a>`}
        <button class="sec" id="voltar">Voltar ao painel</button>`;
      $('#voltar').onclick = async () => {
        delete s.como; sessao.set(s);
        const r = await api({ acao: 'login', nick: s.nick, codigo: s.codigo });
        ls.set('remoto', r.ok ? r.progresso || {} : {});
        location.href = BASE + 'admin/';
      };
      return;
    }
    const area = sessao.admin() ? `<a class="botao-link" href="${BASE}admin/">Painel</a>`
      : sessao.professor() ? `<a class="botao-link" href="${BASE}professor/">Área do professor</a>`
      : `<a class="botao-link" href="${BASE}#minhas-salas">Minhas salas</a>`;
    box.innerHTML = `<span>Olá, <b>${esc(s.nick)}</b></span> ${statusAcesso()} ${area} <button class="link" id="troca-senha">Trocar senha</button> ${sessao.admin() ? '' : '<button class="link" id="exclui-conta" hidden>Excluir conta</button> '}<button class="link" id="sair">Sair</button>`;
    $('#sair').onclick = () => { sessao.sair(); location.reload(); };
    $('#troca-senha').onclick = abreTrocaSenha;
    if ($('#exclui-conta')) $('#exclui-conta').onclick = abreExcluiConta;
    mostraExcluir();
    return;
  }
  box.innerHTML = '<button id="abre-login">Entrar</button> <button id="abre-cad" class="sec">Criar conta</button>';
  $('#abre-login').onclick = () => abreModal('entrar', aoEntrar);
  $('#abre-cad').onclick = () => abreModal('cadastro', aoEntrar);
}

// Caixa "Mostrar senha": liga/desliga os campos indicados em data-mostra
document.addEventListener('change', (ev) => {
  const c = ev.target;
  if (!c.matches || !c.matches('input[data-mostra]')) return;
  document.querySelectorAll(c.dataset.mostra).forEach((i) => { i.type = c.checked ? 'text' : 'password'; });
});

/** O botão só aparece quando a planilha já sabe excluir (versão 0031 em diante). */
function mostraExcluir() {
  const b = $('#exclui-conta');
  if (b) b.hidden = Number(ls.get('versaoPlanilha', 0)) < 31;
}

/** A própria pessoa exclui a conta. Pede a senha e apaga também o que ficou neste aparelho. */
function abreExcluiConta() {
  const s = sessao.get();
  if (!s) return;
  let m = $('#modal');
  if (!m) { m = document.createElement('div'); m.id = 'modal'; document.body.appendChild(m); }
  m.innerHTML = `<div class="fundo-modal"></div><form class="caixa" id="f-exclui" novalidate role="dialog" aria-modal="true" aria-labelledby="ex-tit">
    <button type="button" class="fechar" aria-label="Fechar">×</button>
    <h2 id="ex-tit">Excluir conta</h2>
    <p>Apaga seu cadastro, seu progresso, seus resultados e suas mensagens.${sessao.professor() ? ' As salas que você criou também são apagadas.' : ''} <b>Não dá para desfazer.</b></p>
    <label>Sua senha <input id="ex-senha" type="password" maxlength="20" autocomplete="current-password" required></label>
    <label class="ver-senha"><input type="checkbox" data-mostra="#ex-senha"> Mostrar senha</label>
    <label class="ver-senha"><input type="checkbox" id="ex-certo"> Quero apagar tudo para sempre</label>
    <small class="msg" role="status" aria-live="polite"></small>
    <button type="submit">Excluir minha conta</button></form>`;
  m.hidden = false;
  const fecha = () => { m.hidden = true; };
  m.querySelector('.fechar').onclick = fecha; m.querySelector('.fundo-modal').onclick = fecha;
  $('#ex-senha').focus();
  const msg = m.querySelector('.msg');
  $('#f-exclui').onsubmit = async (ev) => {
    ev.preventDefault();
    const codigo = $('#ex-senha').value.trim();
    if (!codigo) { msg.textContent = 'Digite a sua senha.'; return; }
    if (!$('#ex-certo').checked) { msg.textContent = 'Marque a caixa para confirmar.'; return; }
    const bt = m.querySelector('button[type=submit]'); bt.disabled = true; msg.textContent = 'Excluindo…';
    const r = await api({ acao: 'excluir', nick: s.nick, codigo });
    if (!r.excluida) { bt.disabled = false; msg.textContent = r.erro || 'Não deu certo. Tente de novo.'; return; }
    try { Object.keys(localStorage).forEach((k) => { if (k.indexOf('bg_') === 0 && k.indexOf('bg_a_') !== 0) localStorage.removeItem(k); }); } catch (e) { /* sem armazenamento */ }
    m.querySelector('.caixa').innerHTML = '<h2>Conta excluída</h2><p>Seus dados foram apagados.</p><button type="button" id="ex-fim">Voltar ao início</button>';
    $('#ex-fim').onclick = () => { location.href = BASE; }; $('#ex-fim').focus();
    m.querySelector('.fundo-modal').onclick = () => { location.href = BASE; }; m.onkeydown = null;
  };
}

function abreTrocaSenha() {
  const s = sessao.get();
  if (!s) return;
  let m = $('#modal');
  if (!m) { m = document.createElement('div'); m.id = 'modal'; document.body.appendChild(m); }
  m.innerHTML = `<div class="fundo-modal"></div><form class="caixa" id="f-senha" novalidate role="dialog" aria-modal="true" aria-labelledby="ts-tit">
    <button type="button" class="fechar" aria-label="Fechar">×</button>
    <h2 id="ts-tit">Trocar senha</h2>
    <p class="muted">A troca só acontece se a senha atual estiver certa.</p>
    <label>Senha atual <input id="ts-atual" type="password" maxlength="20" autocomplete="current-password" required></label>
    <label>Nova senha <input id="ts-nova" type="password" maxlength="20" autocomplete="new-password" required></label>
    <label>Repita a nova senha <input id="ts-nova2" type="password" maxlength="20" autocomplete="new-password" required></label>
    <label class="ver-senha"><input type="checkbox" data-mostra="#ts-atual,#ts-nova,#ts-nova2"> Mostrar senhas</label>
    <small class="msg" role="status" aria-live="polite"></small>
    <button type="submit">Trocar senha</button></form>`;
  m.hidden = false;
  const fecha = () => { m.hidden = true; };
  m.querySelector('.fechar').onclick = fecha; m.querySelector('.fundo-modal').onclick = fecha;
  $('#ts-atual').focus();
  const msg = m.querySelector('.msg');
  $('#f-senha').onsubmit = async (ev) => {
    ev.preventDefault();
    const atual = $('#ts-atual').value.trim(), nova = $('#ts-nova').value.trim();
    msg.className = 'msg';
    if (!atual) { msg.textContent = 'Digite a senha atual.'; return; }
    if (nova.length < 4) { msg.textContent = 'Nova senha: pelo menos 4 caracteres.'; return; }
    if (nova !== $('#ts-nova2').value.trim()) { msg.textContent = 'As duas novas senhas não são iguais.'; return; }
    if (nova === atual) { msg.textContent = 'A nova senha precisa ser diferente da atual.'; return; }
    const bt = m.querySelector('button[type=submit]'); bt.disabled = true; msg.textContent = 'Trocando…';
    const r = await api({ acao: 'senha', nick: s.nick, codigo: atual, nova });
    bt.disabled = false;
    if (!r.ok) { msg.textContent = r.erro || 'Não deu certo.'; return; }
    const s2 = sessao.get(); s2.codigo = nova; sessao.set(s2);
    msg.className = 'msg ok'; msg.textContent = '✔ Senha trocada! Use a nova senha da próxima vez.';
    m.querySelector('form').querySelectorAll('input').forEach((i) => { i.disabled = true; });
    bt.textContent = 'Fechar'; bt.onclick = (e) => { e.preventDefault(); fecha(); };
  };
}

/** "Esqueci a senha": a planilha manda uma senha nova para o e-mail do cadastro. */
function abreEsqueci() {
  let m = $('#modal');
  if (!m) { m = document.createElement('div'); m.id = 'modal'; document.body.appendChild(m); }
  m.innerHTML = `<div class="fundo-modal"></div><form class="caixa" id="f-esq" novalidate>
    <button type="button" class="fechar" aria-label="Fechar">×</button>
    <h2>Esqueci a senha</h2>
    <p class="troca">Digite o seu nick e o e-mail do cadastro. A senha nova chega no seu e-mail.</p>
    <label>Nick <input id="e-nick" maxlength="20" autocomplete="username" required></label>
    <label>E-mail do cadastro <input id="e-email" type="email" maxlength="80" autocomplete="email" required></label>
    <button id="e-ok" type="submit">Receber senha nova</button>
    <small id="e-msg" class="msg" role="status" aria-live="polite"></small>
    <p class="troca">Lembrou? <a href="#" id="e-volta">Entrar</a></p>
  </form>`;
  m.hidden = false;
  m.querySelector('.fechar').onclick = m.querySelector('.fundo-modal').onclick = () => { m.hidden = true; };
  $('#e-volta').onclick = (ev) => { ev.preventDefault(); abreModal('entrar'); };
  $('#e-nick').focus();
  $('#f-esq').onsubmit = async (ev) => {
    ev.preventDefault();
    const msg = $('#e-msg'), nick = $('#e-nick').value.trim(), email = $('#e-email').value.trim();
    msg.className = 'msg';
    if (!nick) { msg.textContent = 'Informe o nick.'; return; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { msg.textContent = 'E-mail precisa ter @ (ex.: nome@email.com).'; return; }
    $('#e-ok').disabled = true; msg.textContent = 'Enviando…';
    const r = await api({ acao: 'esqueci', nick, email });
    if (!r.enviado) { $('#e-ok').disabled = false; msg.textContent = r.erro || 'Ainda não disponível. Tente mais tarde.'; return; }
    msg.className = 'msg ok'; msg.textContent = 'Se o nick e o e-mail estiverem certos, a senha nova chega em alguns minutos. Olhe também a caixa de spam.';
  };
}

function abreModal(modo, aoEntrar) {
  let m = $('#modal');
  if (!m) { m = document.createElement('div'); m.id = 'modal'; document.body.appendChild(m); }
  const cad = modo === 'cadastro';
  m.innerHTML = `<div class="fundo-modal"></div><form class="caixa" id="f-conta" novalidate>
    <button type="button" class="fechar" aria-label="Fechar">×</button>
    <h2>${cad ? 'Criar conta' : 'Entrar'}</h2>
    ${cad ? `<div class="tipo-conta" role="radiogroup" aria-label="Tipo de conta">
      <label class="caixa-tipo"><input type="radio" name="c-tipo" value="ALUNO"><span>🎒 Aluno</span></label>
      <label class="caixa-tipo"><input type="radio" name="c-tipo" value="PROFESSOR"><span>🍎 Professor</span></label>
    </div>` : ''}
    <label>Nick <input id="c-nick" maxlength="20" autocomplete="username" required></label>
    <label>Senha <input id="c-cod" type="password" maxlength="20" autocomplete="${cad ? 'new-password' : 'current-password'}" required></label>
    <label class="ver-senha"><input type="checkbox" data-mostra="#c-cod"> Mostrar senha</label>
    ${cad ? `
    <label>Nome completo <input id="c-nome" maxlength="80" autocomplete="name" required></label>
    <label>Telefone com DDD <input id="c-tel" maxlength="15" inputmode="numeric" autocomplete="tel" placeholder="(11)912.345.678" required></label>
    <label>E-mail <input id="c-email" type="email" maxlength="80" autocomplete="email" required></label>
    <div class="linha2">
      <label>Cidade <input id="c-cidade" maxlength="60" autocomplete="address-level2" placeholder="Ex.: Guarulhos" required></label>
      <label>Estado <select id="c-uf" autocomplete="address-level1" required><option value="">UF</option>${Object.keys(ESTADOS).map((u) => `<option title="${ESTADOS[u]}">${u}</option>`).join('')}</select></label>
    </div>
    <label class="aceite"><input type="checkbox" id="c-aceite"> Li e aceito a <a href="${BASE}privacidade.html" target="_blank">Política de Privacidade</a></label>` : ''}
    <button id="c-ok">${cad ? 'Criar conta' : 'Entrar'}</button>
    <small id="c-msg"></small>
    ${cad ? '' : '<p class="troca"><a href="#" id="c-esqueci">Esqueci a senha</a></p>'}
    <p class="troca">${cad ? 'Já tem conta? <a href="#" id="c-troca">Entrar</a>' : 'Novo por aqui? <a href="#" id="c-troca">Criar conta</a>'}</p>
  </form>`;
  m.hidden = false;
  const fecha = () => { m.hidden = true; };
  m.querySelector('.fechar').onclick = fecha;
  m.querySelector('.fundo-modal').onclick = fecha;
  if (cad) {
    mascara($('#c-tel'), fmtTel);
  }
  // sem Aluno/Professor marcado: abre uma caixa só para escolher, e segue o cadastro
  function perguntaTipo() {
    const f = $('#f-conta');
    const v = document.createElement('div');
    v.className = 'pergunta-tipo'; v.setAttribute('role', 'dialog'); v.setAttribute('aria-label', 'Escolha o tipo de conta');
    v.innerHTML = `<div class="pt-caixa"><h3>Você é aluno ou professor?</h3>
      <p class="muted">Escolha uma opção para continuar o cadastro.</p>
      <div class="pt-ops"><button type="button" data-t="ALUNO">🎒 Aluno</button><button type="button" data-t="PROFESSOR">🍎 Professor</button></div></div>`;
    f.appendChild(v); f.scrollTop = 0;
    v.querySelector('button').focus();
    v.querySelectorAll('[data-t]').forEach((b) => { b.onclick = () => {
      const r = document.querySelector(`input[name="c-tipo"][value="${b.dataset.t}"]`); if (r) r.checked = true;
      v.remove(); f.requestSubmit();
    }; });
  }
  if (!cad) $('#c-esqueci').onclick = (ev) => { ev.preventDefault(); abreEsqueci(); };
  $('#c-troca').onclick = (ev) => { ev.preventDefault(); abreModal(cad ? 'entrar' : 'cadastro', aoEntrar); };
  $('#c-nick').focus();
  $('#f-conta').onsubmit = async (ev) => {
    ev.preventDefault();
    const msg = $('#c-msg');
    const d = { acao: 'login', nick: $('#c-nick').value.trim(), codigo: $('#c-cod').value.trim() };
    if (cad && !/^[A-Za-z0-9_]{3,20}$/.test(d.nick)) { msg.textContent = 'Nick: 3 a 20 letras, números ou _.'; return; }
    if (!d.nick) { msg.textContent = 'Informe o nick.'; return; }
    if (d.codigo.length < 4) { msg.textContent = 'Senha: pelo menos 4 caracteres.'; return; }
    if (cad) {
      const tipo = document.querySelector('input[name="c-tipo"]:checked');
      if (!tipo) { perguntaTipo(); return; }
      Object.assign(d, { cadastro: true, tipo: tipo.value, nome: $('#c-nome').value.trim(), telefone: $('#c-tel').value, email: $('#c-email').value.trim(),
        cidade: $('#c-cidade').value.trim(), uf: $('#c-uf').value, aceite: $('#c-aceite').checked });
      if (d.nome.split(/\s+/).length < 2) { msg.textContent = 'Informe nome e sobrenome.'; return; }
      if (!/^\(\d{2}\)\d{3}\.\d{3}\.\d{3}$/.test(d.telefone)) { msg.textContent = 'Telefone no formato (xx)xxx.xxx.xxx.'; return; }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(d.email)) { msg.textContent = 'E-mail precisa ter @ (ex.: nome@email.com).'; return; }
      if (d.cidade.length < 2) { msg.textContent = 'Informe a sua cidade.'; return; }
      if (!d.uf) { msg.textContent = 'Escolha o seu estado.'; return; }
      if (!d.aceite) { msg.textContent = 'Marque o aceite da Política de Privacidade.'; return; }
    }
    $('#c-ok').disabled = true; msg.textContent = cad ? 'Criando conta…' : 'Entrando…';
    const r = await api(d);
    $('#c-ok').disabled = false;
    if (!r.ok) {
      msg.textContent = r.erro || 'Não deu certo.'; return;
    }
    sessao.set({ nick: d.nick, codigo: d.codigo, acesso: r.acesso, restantes: r.restantes, perfil: r.perfil, liberado: r.liberado, facil: !!r.facil });
    ls.set('remoto', r.progresso || {});
    if (r.estado && ESTADOS[r.estado]) ls.set('uf', r.estado);
    ls.set('ufcad', r.ufCad && ESTADOS[r.ufCad] ? r.ufCad : '');
    fecha();
    if (aoEntrar) aoEntrar(); else location.reload();
  };
}

// ====== PÁGINA INICIAL ======
async function iniciaHome() {
  montaLogin();
  rodape();
  minhasSalasHome();
  heroHome();
  const lista = $('#ranking');
  const r = await api({ acao: 'ranking' });
  if (!lista) return;
  // Quadro de honra só aparece quando o site tem mais de 1.000 usuários ativos
  const quadro = lista.closest('.quadro');
  if (!r.ok || !r.mostrar) { if (quadro) quadro.hidden = true; return; }
  if (quadro) quadro.hidden = false;
  if (!r.ok) { lista.innerHTML = `<p class="muted">${esc(r.erro)}</p>`; return; }
  const abas = Object.keys(r.ranking || {});
  if (!abas.length) { lista.innerHTML = '<p class="muted">Ninguém no ranking ainda. Seja o primeiro!</p>'; return; }
  lista.innerHTML = abas.map((aba) => `
    <div class="rank"><h3>${esc(aba)}</h3><ol>${r.ranking[aba].map((u) =>
      `<li><span>${esc(u.nick)}</span><b>${u.acertos}</b><small>${u.pct}%</small></li>`).join('')}</ol></div>`).join('');
}

// ====== UMA QUESTÃO NA TELA (PROVÃO e salas) ======
function credenciais() { const s = sessao.get(); return s ? { nick: s.nick, codigo: s.codigo, ...(s.como ? { como: s.como.nick } : {}) } : {}; }

// Matérias válidas dos concursos: o que não está aqui (título de texto, capa de prova) não vira etiqueta
const MATERIAS = new Set(["Administração", "Administração Pública", "Arquitetura e Urbanismo", "Arquivologia", "Artes", "Atualidades", "Atualidades do Mercado Financeiro", "Auditoria", "Bancos de Dados", "Biblioteconomia", "Biologia", "Biologia e Genética", "Ciência de Dados", "Comunicação Social", "Conhecimentos Bancários", "Conhecimentos Básicos", "Conhecimentos Complementares", "Conhecimentos Específicos", "Conhecimentos Gerais", "Conhecimentos Pedagógicos", "Conhecimentos de Informática", "Contabilidade", "Criminologia", "Criminologia e Criminalística", "Direito", "Direito Administrativo", "Direito Agrário", "Direito Ambiental", "Direito Civil", "Direito Civil e Processual Civil", "Direito Constitucional", "Direito Constitucional e Administrativo", "Direito Eleitoral", "Direito Empresarial", "Direito Financeiro", "Direito Internacional", "Direito Penal", "Direito Penal Militar", "Direito Penal e Processual Penal", "Direito Previdenciário", "Direito Processual", "Direito Processual Civil", "Direito Processual Penal", "Direito Processual Penal Militar", "Direito Processual do Trabalho", "Direito Tributário", "Direito da Criança e do Adolescente", "Direito do Consumidor", "Direito do Trabalho", "Direitos Humanos", "Direitos da Pessoa com Deficiência", "Economia", "Economia e Finanças", "Educação Física", "Elétrica e Instrumentação", "Enfermagem", "Engenharia", "Engenharia de Software", "Ensino Religioso", "Estatística", "Estatística e Econometria", "Farmácia", "Finanças", "Fisioterapia", "Fundamentos de Segurança do Trabalho", "Física", "Geografia", "Geologia e Cartografia", "Geologia e Geofísica", "Gestão de Pessoas", "Gestão em TI", "História", "História e Geografia", "Informática", "Infraestrutura em TI", "Legislação", "Legislação Aplicada", "Legislação Especial", "Legislação aplicada aos CORREIOS", "Legislação de Trânsito", "Literatura", "Logística e Transportes", "Língua Espanhola", "Língua Inglesa", "Língua Portuguesa", "Macroeconomia", "Matemática", "Matemática Financeira", "Mecânica e Inspeção", "Medicina", "Medicina Legal", "Meio Ambiente", "Microeconomia", "Música", "Noções de Direito", "Noções de Informática", "Noções de Lógica e Estatística", "Odontologia", "Operação e Processos", "Orçamento e Finanças Públicas", "Pedagogia", "Políticas Públicas", "Primeiros Socorros", "Probabilidade e Estatística", "Psicologia", "Química", "Raciocínio Lógico", "Raciocínio Lógico e Matemático", "SUS", "Segurança da Informação", "Sistema Financeiro Nacional", "Sociologia", "Sustentabilidade", "Tecnologia da Informação", "Vendas e Negociação", "Vigilância Sanitária", "Ética e Filosofia"]);
/** O arquivo da questão guarda o nome antigo do concurso; o índice tem o corrigido */
function nomeConcurso(q, rot, ano) {
  if (!q.orgao || !rot || rot === '—') return;
  const org = rot.split(' · ')[0], cargo = rot.split(' · ')[1] || '';
  const f = String(q.fonte || '').split(' · '), num = (/, questão .*$/.exec(q.fonte || '') || [''])[0];
  q.orgao = rot; if (ano) q.ano = ano;
  if (f.length === 3) q.fonte = `${org} ${q.ano} · ${f[1]} · ${cargo}${num}`;
}
const etiqueta = (t, q) => (!t || t === '—' || (q.orgao && !MATERIAS.has(t)) ? '' : t);

/** Mostra a questão q em box. o: {prova, pos, extra, tags, rolar, aoResponder(certo), aoPular, aoProxima} */
function mostraQuestao(box, q, o) {
  const digitar = q.tipo === 'digitar';
  box.innerHTML = `
    <div class="cab">${[...new Set([q.area, q.disc].map((t) => etiqueta(t, q)).filter(Boolean))].map((t) => `<span class="tag">${esc(t)}</span>`).join('')}
      <span class="tag">${esc(q.orgao || String(o.prova).replace(/^P-/, ""))} ${q.ano}</span>${digitar ? '<span class="tag adapt">adaptada</span>' : ''}${(o.tags || []).join('')}</div>
    <div class="ctx">${md(q.ctx)}</div>
    ${q.intro ? `<div class="intro">${md(q.intro)}</div>` : ''}
    <div class="resp"></div>
    <div class="feed" role="status" aria-live="polite"></div>
    <div class="acoes">${o.aoVoltar ? '<button class="link voltar">‹ Anterior</button>' : ''}${o.aoPular ? '<button class="link pular">Pular</button>' : ''}<button class="prox" hidden>Próxima ›</button></div>
    <small class="fonte">Fonte: ${esc(q.fonte)}${digitar ? ' — adaptada para resposta digitada' : ''}</small>`;
  const $b = (s) => box.querySelector(s);
  if (o.aoPular) $b('.pular').onclick = o.aoPular;
  if (o.aoVoltar) $b('.voltar').onclick = o.aoVoltar;
  $b('.prox').onclick = o.aoProxima;

  // revisão: questão já respondida, só para conferir
  if (o.revisao) {
    const v = o.revisao;
    $b('.resp').innerHTML = (v.tipo === 'digitar' ? `<p class="muted">Você digitou: <b>${esc(v.escolha)}</b></p>` : '') +
      '<div class="alts">' + q.alts.map((a) => `
      <button class="alt${a.l === v.c ? ' certa' : ''}${v.tipo === 'letra' && a.l === v.escolha && !v.certo ? ' errada' : ''}" disabled><b>${a.l}</b><span>${a.img ? `<img src="${esc(urlImg(a.img))}" alt="Alternativa ${a.l}">` : ''}${a.t ? md(a.t) : ''}</span></button>`).join('') + '</div>';
    $b('.feed').innerHTML = `<div class="${v.certo ? 'ok' : 'ruim'}">${v.certo ? '✔ Você acertou.' : '✘ Você errou.'} ${v.texto}</div>`;
    if (o.aoPular) $b('.pular').hidden = true;
    $b('.prox').hidden = false;
    if (o.rolar) box.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return;
  }

  async function confere(tipo, resposta) {
    $b('.feed').innerHTML = '<div class="muted">Conferindo…</div>';
    const r = await api({ acao: 'responder', prova: o.prova, pos: o.pos, tipo, resposta, ...(o.extra || {}), ...credenciais() });
    if (!r.ok) { $b('.feed').innerHTML = `<div class="ruim">${esc(r.erro || 'Erro ao conferir.')}</div>`; return null; }
    return r;
  }
  function fim(certo, texto, extra) {
    $b('.feed').innerHTML = `<div class="${certo ? 'ok' : 'ruim'}">${certo ? '✔ Acertou!' + (o.autoAvanca === false || acessOn('tempo') ? '' : ' <span class="muted">Indo para a próxima…</span>') : '✘ Errou.'} ${texto}</div>`;
    if (o.aoPular) $b('.pular').hidden = true;
    $b('.prox').hidden = false; $b('.prox').focus({ preventScroll: true });
    o.aoResponder(certo, { ...extra, certo, texto });
  }
  function alternativas() {
    $b('.resp').innerHTML = '<div class="alts">' + q.alts.map((a) => `
      <button class="alt" data-l="${a.l}"><b>${a.l}</b><span>${a.img ? `<img src="${esc(urlImg(a.img))}" alt="Alternativa ${a.l}">` : ''}${a.t ? md(a.t) : ''}</span></button>`).join('') + '</div>';
    const botoes = box.querySelectorAll('.alt');
    botoes.forEach((b) => {
      b.onclick = async () => {
        botoes.forEach((x) => { x.disabled = true; });
        b.classList.add('marcada');
        const r = await confere('letra', b.dataset.l);
        if (!r) { botoes.forEach((x) => { x.disabled = false; }); b.classList.remove('marcada'); return; }
        botoes.forEach((x) => { if (x.dataset.l === r.c) x.classList.add('certa'); });
        if (!r.certo) b.classList.add('errada');
        fim(r.certo, `Resposta: <b>${esc(r.c)}</b>`, { tipo: 'letra', escolha: b.dataset.l, c: r.c });
      };
    });
  }
  function campoDigitar() {
    const dica = q.modo === 'numero' ? 'Digite só o número (ex.: 24 ou 12,5)' : 'Digite a resposta';
    $b('.resp').innerHTML = `
      <form class="digitar">
        <input class="dig" autocomplete="off" placeholder="${dica}" ${q.modo === 'numero' ? 'inputmode="decimal"' : ''} required>
        <button>Responder</button>
      </form>
      <button class="link ver-alts">Não sei digitar, mostrar alternativas</button>`;
    $b('.ver-alts').onclick = alternativas;
    $b('form.digitar').onsubmit = async (ev) => {
      ev.preventDefault();
      $b('.dig').disabled = true; $b('form.digitar button').disabled = true;
      const digitado = $b('.dig').value;
      const r = await confere('digitar', digitado);
      if (!r) { $b('.dig').disabled = false; $b('form.digitar button').disabled = false; return; }
      $b('.ver-alts').remove();
      fim(r.certo, `Resposta: <b>${esc(r.texto)}</b> (alternativa ${esc(r.c)})`, { tipo: 'digitar', escolha: digitado, c: r.c });
    };
  }
  if (digitar) campoDigitar(); else alternativas();
  if (o.rolar) box.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/** Navegação: anterior / próxima, com revisão das já respondidas e avanço automático ao acertar.
    buscaNova() traz a próxima questão nova e chama nav.nova(q, o). */
function criaNavegador(box, buscaNova) {
  const hist = []; // { q, o, rev }
  let ver = -1;    // -1 = questão atual (pendente); senão índice em hist
  let pendente = null, timer = null, primeira = true;
  const limpa = () => { if (timer) { clearTimeout(timer); timer = null; } };
  function voltar() {
    limpa();
    const alvo = ver === -1 ? hist.length - 1 : ver - 1;
    if (alvo < 0) return;
    ver = alvo; mostraRev();
  }
  function avancar() {
    limpa();
    if (ver !== -1 && ver < hist.length - 1) { ver++; mostraRev(); return; }
    ver = -1;
    if (pendente) mostraAtual(); else buscaNova();
  }
  function mostraRev() {
    const h = hist[ver];
    mostraQuestao(box, h.q, { ...h.o, rolar: true, revisao: h.rev, aoPular: null,
      aoVoltar: ver > 0 ? voltar : null, aoProxima: avancar, aoResponder: () => {} });
  }
  function mostraAtual() {
    const { q, o } = pendente;
    mostraQuestao(box, q, { ...o, rolar: !primeira, aoVoltar: hist.length ? voltar : null, aoProxima: avancar,
      aoPular: o.aoPular ? () => { limpa(); pendente = null; o.aoPular(); } : null,
      aoResponder: (certo, rev) => {
        o.aoResponder(certo);
        hist.push({ q, o, rev }); pendente = null; ver = hist.length - 1;
        // ao responder, "Anterior" passa a apontar para a questão de antes desta
        const bt = box.querySelector('.voltar');
        if (bt) bt.onclick = voltar; else if (hist.length > 1) {
          const b = document.createElement('button'); b.className = 'link voltar'; b.textContent = '‹ Anterior'; b.onclick = voltar;
          box.querySelector('.acoes').prepend(b);
        }
        if (hist.length < 2 && bt) bt.remove();
        if (certo && !acessOn('tempo')) timer = setTimeout(() => { timer = null; if (ver === hist.length - 1 && !pendente) avancar(); }, ESPERA_AUTO);
      } });
    primeira = false;
  }
  return {
    nova(q, o) { limpa(); pendente = { q, o }; ver = -1; mostraAtual(); },
  };
}

// ====== PROVÃO ======
async function iniciaProvao(chave) {
  const prova = provaInfo(chave);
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
  const grupoDe = (i) => (idx.orgaos && !prova.uf ? (GRUPO_ORGAO[idx.orgaos[i]] || idx.orgaos[i]) : chave);
  const grupos = [...new Set(Array.from({ length: n }, (_, i) => grupoDe(i)))];
  const posNoGrupo = new Array(n); const tamGrupo = {};
  for (let i = 0; i < n; i++) { const g = grupoDe(i); posNoGrupo[i] = tamGrupo[g] = (tamGrupo[g] ?? -1) + 1; }
  Object.keys(tamGrupo).forEach((g) => { tamGrupo[g] += 1; });

  const st = new Uint8Array(n);
  function carregaEstado() {
    st.fill(0);
    const remoto = ls.get('remoto', {});
    grupos.forEach((g) => {
      const cod = juntaProgresso(ls.get(chaveProg(g), ''), remoto[g] || '', tamGrupo[g]);
      ls.set(chaveProg(g), cod);
      const arr = decodifica(cod, tamGrupo[g]);
      for (let i = 0; i < n; i++) if (grupoDe(i) === g) st[i] = arr[posNoGrupo[i]];
    });
  }
  function salvaLocal(g) {
    const arr = new Uint8Array(tamGrupo[g]);
    for (let i = 0; i < n; i++) if (grupoDe(i) === g) arr[posNoGrupo[i]] = st[i];
    ls.set(chaveProg(g), codifica(arr));
  }
  carregaEstado();

  // ----- sincronização do placar com a planilha -----
  const sujos = new Set(); let pendentes = 0;
  function pacote(g) {
    let ac = 0, er = 0, orgao = '';
    for (let i = 0; i < n; i++) if (grupoDe(i) === g) { if (st[i] === 1) ac++; else if (st[i] === 2) er++; if (st[i] && idx.orgaos) orgao = idx.orgaos[i]; }
    const totalG = tamGrupo[g] - (idx.questoes ? n - idx.questoes : 0);
    const s = sessao.get();
    return { acao: 'salvar', nick: s.nick, codigo: s.codigo, grupo: g, acertos: ac, erros: er, total: totalG, progresso: ls.get(chaveProg(g), ''), orgao };
  }
  async function sincroniza(beacon) {
    if (!sessao.get() || !sujos.size) return;
    if (sessao.get().como) { sujos.clear(); pendentes = 0; return; } // vendo como: não grava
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
  const areas = [...new Set(idx.areas)].filter((a) => a !== '—').sort();
  const extra = idx.orgaos ? [...new Set(idx.orgaos)].filter((o) => o !== '—').sort() : [];
  const orgDe = (o) => String(o).split(' · ')[0];
  const orgaosUF = prova.uf && idx.orgaos ? [...new Set(extra.map(orgDe))].sort((a, b) => a.localeCompare(b, 'pt')) : [];
  const orgaoUrl = new URLSearchParams(location.search).get('orgao') || '';
  const cats = idx.cats ? [...new Set(idx.cats)].filter((o) => o !== '—').sort() : [];
  const anosQ = idx.anoQ ? [...new Set(idx.anoQ)].filter((a) => a).sort((a, b) => b - a) : [];
  const opc = (l) => l.map((a) => `<option>${esc(a)}</option>`).join('');
  app.innerHTML = `
    <div class="barra">
      ${cats.length ? `<label>${chave === 'ENCCEJA' ? 'Nível' : chave === 'P-VESTIBULAR' ? 'Vestibular' : 'Tipo'} <select id="f-cat"><option value="">Todos</option>${opc(cats)}</select></label>` : ''}
      ${orgaosUF.length ? `<label>Órgão <select id="f-orgao"><option value="">Todos</option>${orgaosUF.map((o) => `<option${o === orgaoUrl ? ' selected' : ''}>${esc(o)}</option>`).join('')}</select></label>` : ''}
      ${extra.length ? `<label>${prova.uf ? 'Cargo' : 'Órgão'} <select id="f-org"><option value="">Todos</option>${opc(extra)}</select></label>` : ''}
      ${anosQ.length ? `<label>Ano <select id="f-ano"><option value="">Todos</option>${opc(anosQ)}</select></label>` : ''}
      <label>${prova.uf ? 'Matéria' : 'Área'} <select id="f-area"><option value="">Todas</option>${opc(areas)}</select></label>
      <div id="placar" class="placar"></div>
    </div>
    <div id="questao" class="questao"></div>
    <details class="detalhe"><summary>Desempenho por área</summary><div id="por-area"></div>
      <button class="link perigo" id="zerar">Zerar meu progresso nesta prova</button></details>`;

  const boxQ = $('#questao');
  let fila = [];
  function filtrada(i) {
    const fa = $('#f-area').value, fo = $('#f-org') ? $('#f-org').value : '';
    if (!idx.ids[i] || (idx.orgaos && idx.orgaos[i] === '—')) return false; // posição vaga
    const fc = $('#f-cat') ? $('#f-cat').value : '', fy = $('#f-ano') ? $('#f-ano').value : '';
    const fg = $('#f-orgao') ? $('#f-orgao').value : '';
    if (fg && orgDe(idx.orgaos[i]) !== fg) return false;
    return (!fa || idx.areas[i] === fa) && (!fo || idx.orgaos[i] === fo) && (!fc || idx.cats[i] === fc) && (!fy || String(idx.anoQ[i]) === fy);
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
  ['#f-org', '#f-cat', '#f-ano'].forEach((f) => { if ($(f)) $(f).onchange = novaFila; });
  // Encceja: cada nível tem as suas matérias
  if (chave === 'ENCCEJA') $('#f-cat').onchange = () => {
    const nivel = $('#f-cat').value, atual = $('#f-area').value;
    const lista = areas.filter((a) => !nivel || idx.areas.some((x, i) => x === a && idx.cats[i] === nivel));
    $('#f-area').innerHTML = '<option value="">Todas</option>' + opc(lista);
    if (lista.includes(atual)) $('#f-area').value = atual;
    novaFila();
  };
  // Órgão escolhido: a lista de cargos mostra só os desse órgão
  function cargosDoOrgao() {
    const sel = $('#f-org'), fg = $('#f-orgao') ? $('#f-orgao').value : '';
    if (!sel) return;
    const lista = extra.filter((o) => !fg || orgDe(o) === fg);
    sel.innerHTML = '<option value="">Todos</option>' + lista.map((o) => `<option value="${esc(o)}">${esc(fg ? o.slice(fg.length + 3) || o : o)}</option>`).join('');
  }
  if ($('#f-orgao')) { $('#f-orgao').onchange = () => { cargosDoOrgao(); novaFila(); }; cargosDoOrgao(); }
  $('#zerar').onclick = () => {
    if (!confirm('Zerar todo o seu progresso nesta prova? Acertos e erros voltam a zero.')) return;
    st.fill(0); grupos.forEach((g) => { salvaLocal(g); sujos.add(g); });
    const rem = ls.get('remoto', {}); grupos.forEach((g) => { rem[g] = ''; }); ls.set('remoto', rem);
    sincroniza(); novaFila();
  };

  function placar() {
    if ($('#questao') !== boxQ) return;
    let ac = 0, er = 0, tot = 0;
    for (let i = 0; i < n; i++) if (filtrada(i)) { tot++; if (st[i] === 1) ac++; else if (st[i] === 2) er++; }
    const resp = ac + er;
    $('#placar').innerHTML = `<span>${resp}/${tot}</span><span class="ok">✔ ${ac}</span><span class="ruim">✘ ${er}</span><span>${resp ? Math.round((ac / resp) * 100) : 0}%</span>`;
    const pa = {};
    for (let i = 0; i < n; i++) if (idx.ids[i]) { const a = idx.areas[i]; pa[a] = pa[a] || [0, 0, 0]; pa[a][2]++; if (st[i] === 1) pa[a][0]++; else if (st[i] === 2) pa[a][1]++; }
    $('#por-area').innerHTML = '<table><tr><th>Área</th><th>Acertos</th><th>Erros</th><th>Feitas</th></tr>' +
      Object.keys(pa).sort().map((a) => `<tr><td>${esc(a)}</td><td>${pa[a][0]}</td><td>${pa[a][1]}</td><td>${pa[a][0] + pa[a][1]}/${pa[a][2]}</td></tr>`).join('') + '</table>';
  }

  const cacheQ = {};
  function buscaQuestao(i) {
    if (!cacheQ[i]) cacheQ[i] = api({ acao: 'questao', prova: chave, pos: i, ...credenciais() }).then((r) => { if (!r.ok) delete cacheQ[i]; else if (r.q && /^C-/.test(chave)) { r.q.area = idx.areas[i]; r.q.disc = idx.discs[i]; nomeConcurso(r.q, idx.orgaos[i], idx.anoQ[i]); } return r; });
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
    if (!box || box !== boxQ) return; // saiu desta prova (ex.: trocou de estado)
    const sf = sessao.get();
    if (sf && sf.facil && !sf.como && feitasSeguidas >= 3) { feitasSeguidas = 0; perguntaFacil(box, proxima); return; }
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
      const erroQ = /Questão inválida/.test(r.erro || '') ? 'Esta prova está entrando no ar. Volte daqui a pouco.' : r.erro;
      box.innerHTML = `<div class="vazio"><p>${esc(erroQ || 'Erro ao carregar a questão.')}</p><button id="tenta">Tentar de novo</button></div>`;
      $('#tenta').onclick = proxima;
      return;
    }
    sessao.atualiza(r); montaLogin(aoEntrar);
    mostra(r.q, i);
    // acesso total: já busca a próxima para ficar rápido
    const s = sessao.get();
    if (s && s.acesso === 'total' && fila.length) buscaQuestao(fila[0]);
  }

  let feitasSeguidas = 0; // conta FÁCIL (KEY): a cada 3 questões, 1 bem fácil
  const nav = criaNavegador($('#questao'), () => proxima());
  function mostra(q, i) {
    nav.nova(q, {
      prova: chave, pos: i,
      tags: amostra.has(i) ? ['<span class="tag gratis">amostra grátis</span>'] : [],
      aoResponder: (certo) => registra(i, certo),
      aoPular: () => { fila.push(i); proxima(); },
    });
  }

  function registra(i, certo) {
    feitasSeguidas++;
    st[i] = certo ? 1 : 2;
    const g = grupoDe(i);
    salvaLocal(g); sujos.add(g); pendentes++;
    placar();
    const s = sessao.get();
    if (pendentes >= 10 || (s && s.acesso !== 'total')) sincroniza();
  }

  novaFila();
}

// ====== PERGUNTA FÁCIL (contas com X na coluna FÁCIL da KEY) ======
const FACEIS = [
  ['Quantos dias tem uma semana?', '7', ['5', '6', '8']],
  ['Quantos meses tem um ano?', '12', ['10', '11', '13']],
  ['Qual é a capital do Brasil?', 'Brasília', ['São Paulo', 'Rio de Janeiro', 'Salvador']],
  ['Quantas patas tem um cachorro?', '4', ['2', '3', '6']],
  ['De que cor é o céu num dia sem nuvens?', 'Azul', ['Verde', 'Roxo', 'Marrom']],
  ['Que animal faz "miau"?', 'Gato', ['Cachorro', 'Vaca', 'Galinha']],
  ['Quantas horas tem um dia?', '24', ['12', '20', '30']],
  ['Qual é o contrário de "quente"?', 'Frio', ['Morno', 'Alto', 'Rápido']],
  ['Qual destas é uma fruta?', 'Banana', ['Cenoura', 'Alface', 'Batata']],
  ['Quantas letras tem a palavra "SOL"?', '3', ['2', '4', '5']],
];
function perguntaFacil(box, depois) {
  let txt, certa, erradas;
  if (Math.random() < 0.6) {
    const a = 1 + Math.floor(Math.random() * 9), b = 1 + Math.floor(Math.random() * 9);
    const tipo = Math.floor(Math.random() * 3);
    const res = tipo === 0 ? a + b : tipo === 1 ? Math.max(a, b) - Math.min(a, b) : (a % 5 + 1) * 2;
    txt = tipo === 0 ? `${a} + ${b} =` : tipo === 1 ? `${Math.max(a, b)} − ${Math.min(a, b)} =` : `${a % 5 + 1} × 2 =`;
    certa = String(res);
    const op = new Set();
    for (let d = 1; op.size < 3; d++) { [res + d, res - d].forEach((v) => { if (v >= 0 && op.size < 3) op.add(String(v)); }); }
    erradas = [...op];
  } else {
    [txt, certa, erradas] = FACEIS[Math.floor(Math.random() * FACEIS.length)];
  }
  const ops = [certa, ...erradas].sort(() => Math.random() - 0.5);
  const L = 'ABCD';
  box.innerHTML = `<article class="questao facil">
    <div class="cab"><span class="tag gratis">pausa rápida</span></div>
    <p class="intro" style="font-size:1.4rem;font-weight:700">${esc(txt)}</p>
    <div class="alts">${ops.map((o, k) => `<button class="alt" data-v="${esc(o)}"><b>${L[k]}</b><span>${esc(o)}</span></button>`).join('')}</div>
    <div class="feed" role="status" aria-live="polite"></div>
    <div class="acoes"><button class="sec" id="facil-prox" hidden>Próxima ›</button></div></article>`;
  box.querySelectorAll('.alt').forEach((b) => {
    b.onclick = () => {
      const ok = b.dataset.v === certa;
      box.querySelectorAll('.alt').forEach((x) => { x.disabled = true; if (x.dataset.v === certa) x.classList.add('certa'); });
      if (!ok) b.classList.add('errada');
      box.querySelector('.feed').innerHTML = ok ? '<b class="ok">✔ Acertou!</b>' : `<b class="erro">✘ Era ${esc(certa)}.</b>`;
      const p = box.querySelector('#facil-prox'); p.hidden = false; p.focus();
      p.onclick = depois;
    };
  });
}

// ====== CONCURSOS POR ESTADO ======
async function iniciaConcursos() {
  rodape();
  const box = $('#estado-box'), tit = $('#conc-tit');
  let lista = {};
  try { lista = await (await fetch(url('dados/concursos/estados.json'), { cache: 'no-cache' })).json(); } catch (e) { lista = {}; }
  const qtd = (uf) => (lista[uf] && lista[uf].total) || 0;

  function escolhe() {
    tit.textContent = 'Concursos nacionais e por estado';
    $('#provao').innerHTML = '';
    box.innerHTML = `<p class="muted">${qtd('BR') ? 'Escolha os concursos nacionais ou o seu estado.' : 'Escolha o estado em que você quer estudar.'} Dá para trocar quando quiser.</p>
      <div class="estados" role="list">${Object.keys(LOCAIS).filter((uf) => uf !== 'BR' || qtd('BR')).map((uf) => `
        <button class="estado${qtd(uf) ? '' : ' vazio-uf'}" data-uf="${uf}" role="listitem">
          <b>${uf}</b><span>${esc(LOCAIS[uf])}</span><small>${qtd(uf) ? qtd(uf).toLocaleString('pt-BR') + ' questões' : 'em preparação'}</small></button>`).join('')}</div>`;
    box.querySelectorAll('[data-uf]').forEach((b) => { b.onclick = () => usa(b.dataset.uf, true); });
    montaLogin(() => { const uf = ufCad() || ls.get('uf', ''); if (uf) usa(uf); });
  }

  // órgãos mais procurados do estado (TJ, PM, PC...): ficam aqui dentro, e não no menu
  function atalhosUF(uf) {
    const at = (lista[uf] && lista[uf].atalhos) || [];
    if (!at.length) return '';
    const aqui = new URLSearchParams(location.search).get('orgao') || '';
    const link = (orgao, rotulo) => `<a href="${BASE}concursos/?uf=${uf}${orgao ? '&orgao=' + encodeURIComponent(orgao) : ''}"${aqui === orgao ? ' class="ativo" aria-current="page"' : ''}${orgao ? ` title="${esc(orgao)}"` : ''}>${esc(rotulo)}</a>`;
    return `<nav class="atalhos-uf" aria-label="Concursos de ${esc(LOCAIS[uf])}">${link('', 'Todos')}${at.map((x) => link(x.orgao, x.rotulo)).join('')}</nav>`;
  }

  async function usa(uf, salvar) {
    if (salvar && location.search) history.replaceState(null, '', location.pathname); // trocou de estado: some o órgão da URL
    if (uf !== 'BR') { ls.set('uf', uf); menuEstado(); }
    const s = sessao.get();
    if (salvar && uf !== 'BR' && s && !s.como) api({ acao: 'estado', nick: s.nick, codigo: s.codigo, uf });
    tit.textContent = 'Concursos ' + LOCAIS[uf];
    box.innerHTML = `<p class="estado-atual">📍 <b>${esc(LOCAIS[uf])}</b> ${lista[uf] && lista[uf].concursos ? `<span class="muted">· ${lista[uf].concursos} provas</span>` : ''}
      <button class="link" id="troca-uf">${uf === 'BR' ? 'Escolher estado' : 'Trocar estado'}</button>${uf !== 'BR' && qtd('BR') ? ' <button class="link" id="vai-br">Ver nacionais</button>' : ''}</p>${atalhosUF(uf)}`;
    $('#troca-uf').onclick = escolhe;
    if ($('#vai-br')) $('#vai-br').onclick = () => usa('BR', true);
    if (!qtd(uf)) {
      $('#provao').innerHTML = `<div class="vazio"><h2>Em preparação</h2><p>As provas de concursos deste estado (${esc(ESTADOS[uf])}) estão sendo organizadas. Volte em breve!</p></div>`;
      montaLogin(() => usa(uf === 'BR' ? uf : ls.get('uf', uf)));
      return;
    }
    $('#provao').innerHTML = '<p class="muted">Carregando questões…</p>';
    await iniciaProvao('C-' + uf);
  }

  // Ao entrar em Concursos, o aluno logado cai sempre no estado do cadastro
  const ufCad = () => { const c = sessao.get() ? ls.get('ufcad', '') : ''; return ESTADOS[c] ? c : ''; };
  const pUf = String(new URLSearchParams(location.search).get('uf') || '').toUpperCase();
  const uf = (LOCAIS[pUf] && (pUf !== 'BR' || qtd('BR')) && pUf) || ufCad() || ls.get('uf', '');
  if (uf && LOCAIS[uf]) usa(uf); else escolhe();
}

// ====== CONTATO (a janela fica em contato.js) ======
window.contatoDados = () => { const s = sessao.get(); return s ? { nick: s.nick } : {}; };
// página Inscrições: só topo (login) e rodapé, sem questões
function iniciaInscricoes() { rodape(); montaLogin(() => {}); }

function iniciaContato() {
  rodape();
  const f = $('#fale');
  if (!f) return;
  const s = sessao.get();
  mascara($('#ct-tel'), fmtTel);
  f.onsubmit = async (ev) => {
    ev.preventDefault();
    const res = $('#ct-res');
    const d = { acao: 'contato', nome: $('#ct-nome').value.trim(), email: $('#ct-email').value.trim(),
      telefone: $('#ct-tel').value.trim(), mensagem: $('#ct-msg').value.trim(), site: $('#ct-site').value, nick: s ? s.nick : '' };
    if (d.nome.length < 3) { res.textContent = 'Informe seu nome.'; return; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(d.email)) { res.textContent = 'E-mail inválido.'; return; }
    if (d.telefone && !/^\(\d{2}\)\d{3}\.\d{3}\.\d{3}$/.test(d.telefone)) { res.textContent = 'Telefone no formato (xx)xxx.xxx.xxx.'; return; }
    if (d.mensagem.length < 5) { res.textContent = 'Escreva sua mensagem.'; return; }
    $('#ct-ok').disabled = true; res.textContent = 'Enviando…';
    const r = await api(d);
    $('#ct-ok').disabled = false;
    if (!r.ok) { res.textContent = r.erro || 'Não deu certo. Tente de novo.'; return; }
    f.reset(); res.textContent = 'Mensagem enviada! Responderemos pelo seu e-mail.';
  };
  api({ acao: 'versao' });
}

// ====== TOPO DA PÁGINA INICIAL: questão de amostra jogável ======
async function heroHome() {
  const s = sessao.get();
  const cad = (tipo) => { abreModal('cadastro'); if (tipo) { const r = document.querySelector(`input[name="c-tipo"][value="${tipo}"]`); if (r) r.checked = true; } };
  if (s) {
    $('.h-acoes').innerHTML = `<a class="h-btn" href="${BASE}enem/">Continuar estudando</a>` +
      (sessao.professor() ? `<a class="h-btn sec" href="${BASE}professor/">Minhas turmas</a>` : `<a class="h-btn sec" href="${BASE}free/">Questões do dia</a>`);
    $('#h-nota').hidden = true;
    const pf = $('.prof-faixa'); if (pf) pf.hidden = true;
  } else {
    $('#h-cad').onclick = () => cad('ALUNO');
    $('#h-prof').onclick = () => cad('PROFESSOR');
  }
  // anima as bolinhas do cartão uma vez (respeita quem prefere sem movimento)
  const bolas = document.querySelectorAll('.cartao-bolas i');
  const parado = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  bolas.forEach((b, i) => { if (parado) b.classList.add('cheia'); else setTimeout(() => b.classList.add('cheia'), 250 + i * 140); });

  const box = $('#h-questao');
  let idx;
  try { idx = await (await fetch(url('dados/enem/indice.json'), { cache: 'no-cache' })).json(); } catch (e) { idx = null; }
  if (!idx || !idx.amostra || !idx.amostra.length) { box.innerHTML = '<p class="muted">Abra o PROVÃO ENEM para começar.</p>'; return; }
  const pos = idx.amostra[Math.floor(Math.random() * idx.amostra.length)];
  const r = await api({ acao: 'questao', prova: 'ENEM', pos, ...credenciais() });
  if (!r.ok || !r.q) { box.innerHTML = `<p class="muted">Não deu para carregar a questão agora. <a href="${BASE}enem/">Abrir o PROVÃO ENEM</a></p>`; return; }
  mostraQuestao(box, r.q, { prova: 'ENEM', pos, autoAvanca: false, tags: ['<span class="tag gratis">grátis, sem conta</span>'],
    aoResponder: () => {}, aoProxima: () => { location.href = BASE + 'enem/'; } });
  const prox = box.querySelector('.prox'); if (prox) prox.textContent = 'Mais questões do ENEM ›';
}

// ====== MINHAS SALAS (aluno, página inicial) ======
async function minhasSalasHome() {
  const box = $('#minhas-salas');
  const s = sessao.get();
  if (!box || !s || sessao.professor() || sessao.admin()) return;
  box.hidden = false;
  box.innerHTML = '<h2>Minhas salas</h2><p class="muted">Carregando…</p>';
  const r = await api({ acao: 'minhasSalas', ...credenciais() });
  if (!r.ok) { box.innerHTML = `<h2>Minhas salas</h2><p class="muted">${esc(r.erro)}</p>`; return; }
  if (!r.salas.length) {
    box.innerHTML = '<h2>Minhas salas</h2><p class="muted">Você ainda não está em nenhuma sala. Seu professor inclui você pelo telefone do cadastro.</p>';
    return;
  }
  box.innerHTML = '<h2>Minhas salas</h2><div class="cards">' + r.salas.map((x) => `
    <a class="card" href="${BASE}sala/?id=${encodeURIComponent(x.id)}"><h3>${esc(x.nome)}</h3>
      <p>Professor: ${esc(x.professor)}</p><p>${x.respondidas}/${x.total} feitas · ✔ ${x.acertos}</p></a>`).join('') + '</div>';
}

// ====== SALA (aluno responde as questões escolhidas pelo professor) ======
async function iniciaSala() {
  rodape(); montaLogin(() => location.reload());
  const app = $('#sala');
  const id = new URLSearchParams(location.search).get('id') || '';
  if (!sessao.get()) { app.innerHTML = '<div class="vazio"><h2>Entre na sua conta</h2><p>As salas são só para alunos cadastrados.</p></div>'; return; }
  const r = await api({ acao: 'sala', sala: id, ...credenciais() });
  if (!r.ok) { app.innerHTML = `<div class="vazio"><p>${esc(r.erro)}</p></div>`; return; }
  const sala = r.sala, resp = r.respostas || {};
  $('#titulo-sala').textContent = sala.nome;
  const todas = sala.questoes;
  let fila = todas.filter((k) => !(k in resp));
  app.innerHTML = `<div class="barra"><span class="muted">Professor: ${esc(sala.professor)}</span><div id="placar" class="placar"></div></div>
    <div id="questao" class="questao"></div>`;
  function placar() {
    const ks = Object.keys(resp), ac = ks.filter((k) => resp[k]).length;
    $('#placar').innerHTML = `<span>${ks.length}/${todas.length}</span><span class="ok">✔ ${ac}</span><span class="ruim">✘ ${ks.length - ac}</span>`;
  }
  const nav = criaNavegador($('#questao'), () => proxima());
  async function proxima() {
    placar();
    const box = $('#questao');
    if (!fila.length) { box.innerHTML = '<div class="vazio"><h2>Sala concluída! 🎉</h2><p>Você respondeu todas as questões desta sala.</p></div>'; return; }
    const k = fila.shift(); const [prova, pos] = k.split(':');
    box.innerHTML = '<p class="muted">Carregando questão…</p>';
    const q = await api({ acao: 'questao', prova, pos: Number(pos), sala: sala.id, ...credenciais() });
    if (!q.ok) { fila.unshift(k); box.innerHTML = `<div class="vazio"><p>${esc(q.erro)}</p><button id="tenta">Tentar de novo</button></div>`; $('#tenta').onclick = proxima; return; }
    nav.nova(q.q, { prova, pos: Number(pos), extra: { sala: sala.id },
      tags: ['<span class="tag gratis">sala</span>'],
      aoResponder: (certo) => { resp[k] = certo; placar(); },
      aoPular: () => { fila.push(k); proxima(); } });
  }
  proxima();
}

// ====== ÁREA DO PROFESSOR ======
async function iniciaProfessor() {
  rodape(); montaLogin(() => location.reload());
  const app = $('#prof');
  const s = sessao.get();
  if (!s) { app.innerHTML = '<div class="vazio"><h2>Entre com sua conta de professor</h2></div>'; return; }
  if (!sessao.professor()) { app.innerHTML = '<div class="vazio"><h2>Área só para professores</h2><p>Sua conta é de aluno.</p></div>'; return; }
  // índices públicos (sem texto nem gabarito) para sortear questões
  // professor vê ENEM, ENCCEJA, FUVEST, UNICAMP e os concursos de TODOS os estados
  const idx = {};
  let estadosConc = {};
  try { estadosConc = await (await fetch(url('dados/concursos/estados.json'), { cache: 'no-cache' })).json(); } catch (e) { estadosConc = {}; }
  const ufsConc = Object.keys(LOCAIS).filter((uf) => estadosConc[uf] && estadosConc[uf].total);
  const provasProf = ['ENEM', 'ENCCEJA', 'FUVEST', 'UNICAMP', 'P-VESTIBULAR', 'P-ENADE', 'P-PND', 'P-MEDICINA'].concat(ufsConc.map((uf) => 'C-' + uf));
  const carregaIdx = async (p) => {
    if (idx[p] === undefined) {
      try { idx[p] = await (await fetch(url(`dados/${provaInfo(p).pasta}/indice.json`), { cache: 'no-cache' })).json(); } catch (e) { idx[p] = null; }
    }
    return idx[p];
  };
  for (const p of ['ENEM', 'ENCCEJA', 'FUVEST', 'UNICAMP', 'P-VESTIBULAR', 'P-ENADE', 'P-PND', 'P-MEDICINA']) await carregaIdx(p);
  const nomeProva = (p) => (p.startsWith('C-') ? 'Concursos ' + LOCAIS[p.slice(2)] : p.startsWith('P-') && PROVAS[p] ? PROVAS[p].titulo : p);
  const rotulo = (b) => `${nomeProva(b.prova)}${b.org ? ' · ' + b.org : ''}${b.cargo ? ' · ' + b.cargo : ''} ${b.ano || 'todos os anos'}${b.area ? ' · ' + b.area : ''}`;
  const orgDe = (o) => String(o).split(' · ')[0];
  const orgsDe = (ix) => (ix ? ix.orgaos || (ix.prova === 'ENCCEJA' || ix.prova === 'P-VESTIBULAR' ? ix.cats : null) : null); // no Encceja, o filtro de órgão vira nível
  const lerFiltro = () => ({ prova: $('#b-prova').value, org: $('#b-org').value, cargo: $('#b-org').value ? $('#b-cargo').value : '', ano: Number($('#b-ano').value) || 0, area: $('#b-area').value });
  const anoDe = (id) => Number(id.split('-')[1]);
  const anoQ = (ix, i) => (ix.anoQ ? ix.anoQ[i] : anoDe(ix.ids[i]));
  let salas = [], blocos = [];
  const escolhidas = new Map(); // 'PROVA:pos' -> rótulo

  function telaEscolhidas() {
    const box = $('#escolhidas');
    if (!escolhidas.size) { box.innerHTML = ''; return; }
    box.innerHTML = `<p><b>Escolhidas a dedo: ${escolhidas.size}</b> <button class="link perigo" id="limpa-esc">limpar</button></p>`;
    $('#limpa-esc').onclick = () => { escolhidas.clear(); telaEscolhidas(); document.querySelectorAll('.lq-usar').forEach((c) => { c.checked = false; }); };
  }

  async function leitor() {
    const b = lerFiltro();
    const todas = disponiveis(b), pos = todas.slice(0, 200);
    const box = $('#leitor');
    if (!pos.length) { box.innerHTML = ''; return; }
    box.innerHTML = `<p class="muted">Carregando ${pos.length} questões de ${esc(rotulo(b))}…</p>`;
    const r = await prof('listaQuestoes', { prova: b.prova, posicoes: pos });
    if (!r.ok) { box.innerHTML = `<p class="muted">${esc(r.erro)}</p>`; return; }
    box.innerHTML = `<div class="lq-topo"><b>${esc(rotulo(b))}: ${r.questoes.length} questões${todas.length > pos.length ? ` (das ${todas.length}; filtre mais para ver as outras)` : ''}</b>
      <button class="link" id="lq-fecha">fechar lista</button></div>` + r.questoes.map((x) => {
      if (!x.q) return '';
      const q = x.q, k = b.prova + ':' + x.pos;
      const resumo = String(q.ctx || '').replace(/!\[[^\]]*\]\([^)]*\)/g, '[imagem] ').replace(/\*\*/g, '').slice(0, 220);
      return `<div class="lq" data-k="${k}">
        <label class="lq-cab"><input type="checkbox" class="lq-usar" ${escolhidas.has(k) ? 'checked' : ''}>
          <span><b>Questão ${q.num}</b> · ${esc(etiqueta(q.disc, q) || etiqueta(q.area, q) || 'Outros assuntos')}${q.tipo === 'digitar' ? ' · adaptada' : ''}</span></label>
        <p class="lq-resumo">${esc(resumo)}${String(q.ctx || '').length > 220 ? '…' : ''}</p>
        <button class="link lq-ler">Ler questão completa</button>
        <div class="lq-full" hidden>
          <div class="ctx">${md(q.ctx)}</div>${q.intro ? `<div class="intro">${md(q.intro)}</div>` : ''}
          <div class="alts">${q.alts.map((a) => `<div class="alt${a.l === q.c ? ' certa' : ''}"><b>${a.l}</b><span>${a.img ? `<img src="${esc(urlImg(a.img))}" alt="">` : ''}${a.t ? md(a.t) : ''}</span></div>`).join('')}</div>
          <small class="fonte">Gabarito: ${q.c} · Fonte: ${esc(q.fonte)}</small>
        </div></div>`;
    }).join('');
    $('#lq-fecha').onclick = () => { box.innerHTML = ''; };
    box.querySelectorAll('.lq').forEach((el) => {
      const k = el.dataset.k;
      el.querySelector('.lq-ler').onclick = (ev) => {
        const f = el.querySelector('.lq-full'); f.hidden = !f.hidden;
        ev.target.textContent = f.hidden ? 'Ler questão completa' : 'Esconder';
      };
      el.querySelector('.lq-usar').onchange = (ev) => {
        if (ev.target.checked) escolhidas.set(k, k); else escolhidas.delete(k);
        el.classList.toggle('usada', ev.target.checked); telaEscolhidas();
      };
      if (escolhidas.has(k)) el.classList.add('usada');
    });
  }

  async function prof(op, dados) {
    const r = await api({ acao: 'prof', op, ...dados, ...credenciais() });
    if (r.ok && r.salas) salas = r.salas;
    return r;
  }

  function disponiveis(b) {
    const ix = idx[b.prova]; if (!ix) return [];
    const out = [];
    ix.ids.forEach((id, i) => { if (!id || (ix.orgaos && ix.orgaos[i] === '—')) return; // posição vaga (questão retirada)
      if ((!b.ano || anoQ(ix, i) === b.ano) && (!b.org || (orgsDe(ix) && orgDe(orgsDe(ix)[i]) === b.org)) && (!b.cargo || (ix.orgaos && ix.orgaos[i] === b.org + ' · ' + b.cargo)) && (!b.area || ix.areas[i] === b.area)) out.push(i); });
    return out;
  }

  function telaBlocos() {
    const total = blocos.reduce((t, b) => t + b.qtd, 0);
    $('#blocos').innerHTML = blocos.length ? '<ul class="lista">' + blocos.map((b, j) => `
      <li><span>${b.qtd} × ${esc(rotulo(b))}</span><button class="link perigo" data-j="${j}">remover</button></li>`).join('') +
      `</ul><p><b>Total: ${total} questões</b></p>` : '<p class="muted">Nenhum bloco ainda.</p>';
    document.querySelectorAll('#blocos [data-j]').forEach((b) => { b.onclick = () => { blocos.splice(Number(b.dataset.j), 1); telaBlocos(); }; });
  }

  const opcoes = (lista, sel) => lista.map((a) => `<option${String(a) === String(sel) ? ' selected' : ''}>${esc(a)}</option>`).join('');
  // filtros em cascata: prova → concurso → ano → matéria (cada um mostra só o que existe)
  async function preencheProva() {
    const p = $('#b-prova').value;
    $('#b-disp').textContent = 'Carregando…';
    const ix = await carregaIdx(p);
    if ($('#b-prova').value !== p) return;
    const temOrg = !!orgsDe(ix), ehNivel = p === 'ENCCEJA';
    $('#b-org').setAttribute('aria-label', ehNivel ? 'Nível' : p === 'P-VESTIBULAR' ? 'Vestibular' : 'Órgão');
    $('#b-org').hidden = !temOrg;
    $('#b-org').innerHTML = `<option value="">${ehNivel ? 'Todos os níveis' : p === 'P-VESTIBULAR' ? 'Todos os vestibulares' : 'Todos os órgãos'}</option>` + (temOrg ? opcoes([...new Set(orgsDe(ix).map(orgDe).filter((o) => o !== '—'))].sort((a, b) => a.localeCompare(b, 'pt'))) : '');
    preencheCargos();
  }
  function preencheCargos() {
    const ix = idx[$('#b-prova').value], org = $('#b-org').value;
    const cargos = ix && ix.orgaos && org ? [...new Set(ix.orgaos.filter((o) => orgDe(o) === org).map((o) => o.slice(org.length + 3)).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'pt')) : [];
    $('#b-cargo').hidden = !cargos.length;
    $('#b-cargo').innerHTML = '<option value="">Todos os cargos</option>' + opcoes(cargos);
    preencheAnos();
  }
  function preencheAnos() {
    const p = $('#b-prova').value, ix = idx[p], f = lerFiltro(), ano = $('#b-ano').value;
    const anos = ix ? [...new Set(disponiveis({ prova: p, org: f.org, cargo: f.cargo }).map((i) => anoQ(ix, i)))].sort((a, b) => b - a) : [];
    $('#b-ano').innerHTML = `<option value="">Todos os anos</option>` + opcoes(anos, ano);
    preencheAreas();
  }
  function preencheAreas() {
    const p = $('#b-prova').value, ix = idx[p], b = lerFiltro();
    const areas = ix ? [...new Set(disponiveis({ prova: p, org: b.org, cargo: b.cargo, ano: b.ano }).map((i) => ix.areas[i]))].sort((x, y) => x.localeCompare(y, 'pt')) : [];
    $('#b-area').innerHTML = '<option value="">Todas as matérias</option>' + opcoes(areas, b.area);
    contaDisp();
  }
  function contaDisp() {
    $('#b-disp').textContent = `${disponiveis(lerFiltro()).length} disponíveis`;
    $('#leitor').innerHTML = '';
  }

  function telaSalas() {
    const lista = $('#salas');
    if (!salas.length) { lista.innerHTML = '<p class="muted">Você ainda não criou salas.</p>'; return; }
    lista.innerHTML = salas.map((x) => `
      <div class="sala-card" data-id="${esc(x.id)}">
        <div class="sala-topo"><h3>${esc(x.nome)}</h3><span class="muted">${x.total} questões · ${esc(x.criterios)}</span></div>
        <table class="alunos"><tr><th>Telefone</th><th>Aluno</th><th>Ações</th></tr>
          ${x.alunos.length ? x.alunos.map((a) => `<tr><td>${esc(fmtTel(a.tel))}</td>
            <td>${a.nick ? esc(a.nick) + (a.perfil === 'PROFESSOR' ? ' (professor)' : '') : '<span class="muted">não cadastrado</span>'}</td>
            <td><select class="mover" data-tel="${esc(a.tel)}"><option value="">Mover para…</option>${salas.filter((o) => o.id !== x.id).map((o) => `<option value="${esc(o.id)}">${esc(o.nome)}</option>`).join('')}</select>
              <button class="link todas" data-tel="${esc(a.tel)}">Todas as salas</button>
              <button class="link perigo tirar" data-tel="${esc(a.tel)}">Tirar</button></td></tr>`).join('')
            : '<tr><td colspan="3" class="muted">Nenhum aluno ainda.</td></tr>'}
        </table>
        <form class="add-aluno"><input placeholder="(xx)xxx.xxx.xxx" inputmode="numeric" maxlength="15"><button>Adicionar</button></form>
        <div class="sala-acoes"><a class="botao-link" href="${BASE}sala/?id=${encodeURIComponent(x.id)}">Ver questões</a>
          <button class="sec ver-res">Resultados</button><button class="link perigo excluir">Excluir sala</button></div>
        <div class="res"></div>
      </div>`).join('');
    document.querySelectorAll('.add-aluno input').forEach((i) => mascara(i, fmtTel));
    document.querySelectorAll('.sala-card').forEach((card) => {
      const id = card.dataset.id, sala = salas.find((x) => x.id === id);
      const msg = (t) => { card.querySelector('.res').innerHTML = `<p class="muted">${esc(t)}</p>`; };
      card.querySelector('.add-aluno').onsubmit = async (ev) => {
        ev.preventDefault();
        const t = ev.target.querySelector('input').value.replace(/\D/g, '');
        if (t.length !== 11) { msg('Telefone no formato (xx)xxx.xxx.xxx.'); return; }
        msg('Salvando…');
        const r = await prof('alunos', { sala: id, telefones: sala.alunos.map((a) => a.tel).concat([t]) });
        if (!r.ok) msg(r.erro); else telaSalas();
      };
      card.querySelectorAll('.tirar').forEach((b) => { b.onclick = async () => {
        msg('Salvando…');
        const r = await prof('alunos', { sala: id, telefones: sala.alunos.map((a) => a.tel).filter((t) => t !== b.dataset.tel) });
        if (!r.ok) msg(r.erro); else telaSalas();
      }; });
      card.querySelectorAll('.mover').forEach((sel) => { sel.onchange = async () => {
        if (!sel.value) return;
        msg('Movendo…');
        const r = await prof('mover', { de: id, para: sel.value, telefone: sel.dataset.tel });
        if (!r.ok) msg(r.erro); else telaSalas();
      }; });
      card.querySelectorAll('.todas').forEach((b) => { b.onclick = async () => {
        msg('Liberando todas as salas…');
        const r = await prof('todas', { telefone: b.dataset.tel });
        if (!r.ok) msg(r.erro); else telaSalas();
      }; });
      card.querySelector('.excluir').onclick = async () => {
        if (!confirm(`Excluir a sala "${sala.nome}"? Os alunos perdem o acesso a ela.`)) return;
        const r = await prof('excluir', { sala: id });
        if (!r.ok) msg(r.erro); else telaSalas();
      };
      card.querySelector('.ver-res').onclick = async () => {
        msg('Carregando resultados…');
        const r = await prof('resultados', { sala: id });
        if (!r.ok) { msg(r.erro); return; }
        card.querySelector('.res').innerHTML = r.resultados.length ? '<table class="alunos"><tr><th>Aluno</th><th>Feitas</th><th>✔</th><th>✘</th><th>%</th><th>Última</th></tr>' +
          r.resultados.map((x) => `<tr><td>${esc(x.nick)}</td><td>${x.respondidas}/${x.total}</td><td>${x.acertos}</td><td>${x.erros}</td>
            <td>${x.respondidas ? Math.round((x.acertos / x.respondidas) * 100) : 0}%</td><td>${esc(x.ultima)}</td></tr>`).join('') + '</table>'
          : '<p class="muted">Nenhum aluno respondeu ainda.</p>';
      };
    });
  }

  app.innerHTML = '<p class="muted">Carregando suas salas…</p>';
  const r0 = await prof('listar', {});
  if (!r0.ok) { app.innerHTML = `<div class="vazio"><h2>${r0.pendente ? 'Aguardando liberação' : 'Ops'}</h2><p>${esc(r0.erro)}</p></div>`; return; }
  app.innerHTML = `
    <section class="questao">
      <h2>Nova sala</h2>
      <label>Nome da sala <input id="s-nome" maxlength="60" placeholder="Ex.: 3º A — Revisão ENEM"></label>
      <h3>Questões</h3>
      <div class="bloco-form">
        <select id="b-prova" aria-label="Prova">${provasProf.filter((p) => idx[p] !== null).map((p) => `<option value="${p}">${esc(nomeProva(p))}</option>`).join('')}</select>
        <select id="b-org" aria-label="Órgão" hidden></select>
        <select id="b-cargo" aria-label="Cargo" hidden></select>
        <select id="b-ano" aria-label="Ano"></select>
        <select id="b-area"></select>
        <input id="b-qtd" type="number" min="1" max="100" value="10" aria-label="Quantidade">
        <button id="b-add" type="button" class="sec">Sortear</button>
        <button id="b-ver" type="button">Ver questões</button>
        <small id="b-disp" class="muted"></small>
      </div>
      <p class="muted dica">Use <b>Ver questões</b> para ler e escolher uma a uma, ou <b>Sortear</b> para o site escolher a quantidade.</p>
      <div id="leitor"></div>
      <div id="escolhidas"></div>
      <div id="blocos"></div>
      <button id="s-criar">Criar sala</button> <small id="s-msg"></small>
    </section>
    <h2>Minhas salas</h2>
    <div id="salas"></div>`;
  $('#b-prova').onchange = preencheProva;
  $('#b-org').onchange = preencheCargos;
  $('#b-cargo').onchange = preencheAnos;
  $('#b-ano').onchange = preencheAreas;
  $('#b-area').onchange = contaDisp;
  preencheProva(); telaBlocos(); telaSalas();
  $('#b-ver').onclick = leitor;
  $('#b-add').onclick = () => {
    const b = { ...lerFiltro(), qtd: Math.max(1, Math.min(100, Number($('#b-qtd').value) || 0)) };
    const disp = disponiveis(b).length;
    if (!disp) return;
    b.qtd = Math.min(b.qtd, disp);
    blocos.push(b); telaBlocos();
  };
  $('#s-criar').onclick = async () => {
    const nome = $('#s-nome').value.trim(), m = $('#s-msg');
    if (nome.length < 2) { m.textContent = 'Dê um nome para a sala.'; return; }
    if (!blocos.length && !escolhidas.size) { m.textContent = 'Escolha questões na lista ou sorteie um bloco.'; return; }
    // as escolhidas a dedo entram primeiro; o sorteio não repete nenhuma
    const lista = [...escolhidas.keys()], usadas = new Set(lista);
    blocos.forEach((b) => {
      const pool = disponiveis(b).filter((i) => !usadas.has(b.prova + ':' + i));
      for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
      pool.slice(0, b.qtd).forEach((i) => { usadas.add(b.prova + ':' + i); lista.push(b.prova + ':' + i); });
    });
    const criterios = [escolhidas.size ? `${escolhidas.size} escolhidas` : '']
      .concat(blocos.map((b) => `${b.qtd} ${rotulo(b)} (sorteio)`)).filter(Boolean).join('; ');
    m.textContent = 'Criando sala…';
    const r = await prof('criar', { nome, questoes: lista, criterios });
    if (!r.ok) { m.textContent = r.erro; return; }
    m.textContent = `Sala criada com ${lista.length} questões. Agora adicione os alunos pelo telefone.`;
    blocos = []; escolhidas.clear(); $('#s-nome').value = ''; $('#leitor').innerHTML = ''; telaBlocos(); telaEscolhidas(); telaSalas();
  };
}

// ====== PAINEL (ADMIN e SUPREME) ======
async function iniciaAdmin() {
  rodape(); montaLogin(() => location.reload());
  const app = $('#painel');
  if (!sessao.admin()) { app.innerHTML = '<div class="vazio"><h2>Área só para administradores</h2><p>Entre com a conta ADMIN ou SUPREME.</p></div>'; return; }
  const adm = (op, dados) => api({ acao: 'admin', op, ...dados, ...credenciais() });
  let usuarios = [], salas = [], supremo = false;

  app.innerHTML = `<div class="abas"><button class="aba ativa" data-aba="u">Usuários</button><button class="aba" data-aba="s">Salas</button></div>
    <div id="aba-u"><input id="busca" placeholder="Buscar por nick, nome, telefone ou cidade"><div id="lista-u"></div></div>
    <div id="aba-s" hidden></div><div id="detalhe"></div>`;
  document.querySelectorAll('.aba').forEach((b) => { b.onclick = () => {
    document.querySelectorAll('.aba').forEach((x) => x.classList.toggle('ativa', x === b));
    $('#aba-u').hidden = b.dataset.aba !== 'u'; $('#aba-s').hidden = b.dataset.aba !== 's'; $('#detalhe').innerHTML = '';
    if (b.dataset.aba === 's') carregaSalas();
  }; });

  async function carregaUsuarios() {
    $('#lista-u').innerHTML = '<p class="muted">Carregando…</p>';
    const r = await adm('usuarios');
    if (!r.ok) { $('#lista-u').innerHTML = `<p class="muted">${esc(r.erro)}</p>`; return; }
    usuarios = r.usuarios; supremo = r.supremo; telaUsuarios();
  }
  function telaUsuarios() {
    const q = norm($('#busca').value);
    const lista = usuarios.filter((u) => !q || norm([u.nick, u.nome, u.tel, u.cidade, u.uf, u.perfil].join(' ')).includes(q));
    $('#lista-u').innerHTML = `<p class="muted">${lista.length} conta(s)</p><table class="alunos"><tr><th>Nick</th><th>Tipo</th><th>Nome</th><th>Telefone</th><th>Cidade</th><th>Liberado</th><th></th></tr>` +
      lista.map((u) => `<tr class="${u.perfil === 'PROFESSOR' ? 'linha-prof' : ''}"><td><b>${esc(u.nick)}</b></td><td>${esc(u.perfil)}</td><td>${esc(u.nome)}</td>
        <td>${esc(fmtTel(u.tel))}</td><td>${esc([u.cidade, u.uf].filter(Boolean).join(' - '))}</td><td>${u.liberado ? '✔ X' : ''}</td>
        <td><button class="link ver" data-nick="${esc(u.nick)}">Ver</button></td></tr>`).join('') + '</table>';
    document.querySelectorAll('#lista-u .ver').forEach((b) => { b.onclick = () => detalhe(b.dataset.nick); });
  }
  $('#busca').oninput = telaUsuarios;

  async function detalhe(nick) {
    const box = $('#detalhe');
    box.innerHTML = '<p class="muted">Carregando…</p>';
    const r = await adm('detalhe', { alvo: nick });
    if (!r.ok) { box.innerHTML = `<p class="muted">${esc(r.erro)}</p>`; return; }
    const u = r.usuario, prot = u.perfil === 'ADMIN' || u.perfil === 'SUPREME';
    const provas = Object.keys(r.provas);
    box.innerHTML = `<section class="sala-card"><div class="sala-topo"><h3>${esc(u.nick)} <small class="muted">${esc(u.perfil)}</small></h3>
      <span class="muted">Acesso: ${u.acesso === 'total' ? 'total' : `${u.restantes} de ${LIMITE_DIA} hoje`} · Hoje viu: ${u.hoje.length ? esc(u.hoje.join(', ')) : 'nenhuma'}</span></div>
      <h4>Progresso nas provas</h4>
      ${provas.length ? '<table class="alunos"><tr><th>Prova</th><th>Feitas</th><th>✔</th><th>✘</th><th>%</th><th>Último acesso</th></tr>' + provas.map((p) => { const x = r.provas[p]; return `<tr><td>${esc(p)}</td><td>${x.respondidas}/${x.total}</td><td>${x.acertos}</td><td>${x.erros}</td><td>${x.respondidas ? Math.round(x.acertos / x.respondidas * 100) : 0}%</td><td>${esc(x.ultimo)}</td></tr>`; }).join('') + '</table>' : '<p class="muted">Ainda não fez provas.</p>'}
      <h4>Salas</h4>
      ${r.salas.length ? '<table class="alunos"><tr><th>Sala</th><th>Professor</th><th>Papel</th><th>Feitas</th><th>✔</th><th>✘</th></tr>' + r.salas.map((x) => `<tr><td>${esc(x.nome)}</td><td>${esc(x.professor)}</td><td>${x.papel}</td><td>${x.respondidas}/${x.total}</td><td>${x.acertos}</td><td>${x.erros}</td></tr>`).join('') + '</table>' : '<p class="muted">Não está em nenhuma sala.</p>'}
      ${!prot ? `<div class="sala-acoes">
        <button class="sec tipo">Mudar para ${u.perfil === 'PROFESSOR' ? 'Aluno' : 'Professor'}</button>
        ${supremo ? `<button class="ver-como">👁 Ver o site como ${esc(u.nick)}</button>
        <button class="sec liberar">${u.liberado ? 'Tirar X (bloquear)' : 'Pôr X (liberar)'}</button>
        <button class="link perigo excluir">Excluir conta</button>` : ''}</div><small class="msg"></small>` : ''}
    </section>`;
    box.scrollIntoView({ behavior: 'smooth' });
    if (prot) return;
    const msg = (t) => { box.querySelector('.msg').textContent = t; };
    box.querySelector('.tipo').onclick = async () => { msg('Salvando…'); const x = await adm('tipo', { alvo: u.nick, tipo: u.perfil === 'PROFESSOR' ? 'ALUNO' : 'PROFESSOR' }); if (!x.ok) msg(x.erro); else { await carregaUsuarios(); detalhe(u.nick); } };
    if (!supremo) return;
    box.querySelector('.ver-como').onclick = async () => {
      msg('Abrindo…');
      const x = await adm('entrarComo', { alvo: u.nick });
      if (!x.ok) { msg(x.erro); return; }
      const s = sessao.get(); s.como = x.como; sessao.set(s); ls.set('remoto', x.progresso || {});
      location.href = BASE + (x.como.perfil === 'PROFESSOR' ? 'professor/' : '');
    };
    box.querySelector('.liberar').onclick = async () => { msg('Salvando…'); const x = await adm('liberar', { alvo: u.nick, valor: !u.liberado }); if (!x.ok) msg(x.erro); else { await carregaUsuarios(); detalhe(u.nick); } };
    box.querySelector('.excluir').onclick = async () => {
      if (!confirm(`Excluir a conta ${u.nick}? Ela some da planilha e sai de todas as salas. Não dá para desfazer.`)) return;
      msg('Excluindo…'); const x = await adm('excluirConta', { alvo: u.nick });
      if (!x.ok) msg(x.erro); else { box.innerHTML = ''; carregaUsuarios(); }
    };
  }

  async function carregaSalas() {
    const box = $('#aba-s');
    box.innerHTML = '<p class="muted">Carregando…</p>';
    const r = await adm('salas');
    if (!r.ok) { box.innerHTML = `<p class="muted">${esc(r.erro)}</p>`; return; }
    salas = r.salas; supremo = r.supremo;
    if (!salas.length) { box.innerHTML = '<p class="muted">Nenhuma sala criada ainda.</p>'; return; }
    box.innerHTML = salas.map((x) => `<div class="sala-card" data-id="${esc(x.id)}">
      <div class="sala-topo"><h3>${esc(x.nome)}</h3><span class="muted">Professor: ${esc(x.professor)} · ${x.total} questões · ${esc(x.criterios)}</span></div>
      <table class="alunos"><tr><th>Telefone</th><th>Aluno</th>${supremo ? '<th>Ações</th>' : ''}</tr>
      ${x.alunos.length ? x.alunos.map((a) => `<tr><td>${esc(fmtTel(a.tel))}</td><td>${a.nick ? esc(a.nick) : '<span class="muted">não cadastrado</span>'}</td>
        ${supremo ? `<td><select class="mover" data-tel="${esc(a.tel)}"><option value="">Mover para…</option>${salas.filter((o) => o.id !== x.id).map((o) => `<option value="${esc(o.id)}">${esc(o.nome)} (${esc(o.professor)})</option>`).join('')}</select>
          <button class="link perigo tirar" data-tel="${esc(a.tel)}">Tirar</button></td>` : ''}</tr>`).join('') : `<tr><td colspan="3" class="muted">Sem alunos.</td></tr>`}
      </table>
      ${supremo ? `<form class="add-aluno"><input placeholder="(xx)xxx.xxx.xxx" inputmode="numeric" maxlength="15"><button>Adicionar</button></form>
        <div class="sala-acoes"><button class="link perigo excluir">Excluir sala</button></div>` : ''}<small class="msg"></small></div>`).join('');
    if (!supremo) return;
    document.querySelectorAll('#aba-s .add-aluno input').forEach((i) => mascara(i, fmtTel));
    document.querySelectorAll('#aba-s .sala-card').forEach((card) => {
      const sala = salas.find((x) => x.id === card.dataset.id);
      const msg = (t) => { card.querySelector('.msg').textContent = t; };
      const salva = async (op, dados) => { msg('Salvando…'); const x = await adm(op, dados); if (!x.ok) msg(x.erro); else carregaSalas(); };
      card.querySelector('.add-aluno').onsubmit = (ev) => {
        ev.preventDefault();
        const t = ev.target.querySelector('input').value.replace(/\D/g, '');
        if (t.length !== 11) { msg('Telefone no formato (xx)xxx.xxx.xxx.'); return; }
        salva('alunosSala', { sala: sala.id, telefones: sala.alunos.map((a) => a.tel).concat([t]) });
      };
      card.querySelectorAll('.tirar').forEach((b) => { b.onclick = () => salva('alunosSala', { sala: sala.id, telefones: sala.alunos.map((a) => a.tel).filter((t) => t !== b.dataset.tel) }); });
      card.querySelectorAll('.mover').forEach((sel) => { sel.onchange = () => { if (sel.value) salva('mover', { de: sala.id, para: sel.value, telefone: sel.dataset.tel }); }; });
      card.querySelector('.excluir').onclick = () => { if (confirm(`Excluir a sala "${sala.nome}"?`)) salva('excluirSala', { sala: sala.id }); };
    });
  }

  carregaUsuarios();
}

// ====== FREE (10 por dia, múltipla escolha; só com conta) ======
async function iniciaFree() {
  rodape(); montaLogin(() => location.reload());
  const app = $('#free');
  if (!sessao.get()) {
    app.innerHTML = '<div class="vazio"><h2>Crie sua conta grátis</h2><p>O Free é para quem tem conta.</p><p><button id="f-cad">Criar conta</button> <button id="f-ent" class="sec">Entrar</button></p></div>';
    $('#f-cad').onclick = () => abreModal('cadastro', () => location.reload());
    $('#f-ent').onclick = () => abreModal('entrar', () => location.reload());
    return;
  }
  let timer = null;
  async function proxima() {
    if (timer) { clearTimeout(timer); timer = null; }
    app.innerHTML = '<div class="questao"><p class="muted">Carregando…</p></div>';
    const r = await api({ acao: 'free', op: 'questao', ...credenciais() });
    if (!r.ok) {
      app.innerHTML = `<div class="questao vazio"><h2>${r.limite ? 'Até amanhã!' : 'Ops'}</h2><p>${esc(r.erro)}</p>${r.limite ? '' : '<button id="tenta">Tentar de novo</button>'}</div>`;
      if (!r.limite) $('#tenta').onclick = proxima;
      return;
    }
    const q = r.q;
    app.innerHTML = `<div class="questao">
      <div class="cab"><span class="tag">${esc(q.cat)}</span></div>
      <div class="intro"><p>${esc(q.p)}</p></div>
      <div class="alts">${q.opcoes.map((t, k) => `<button class="alt" data-k="${k}"><b>${'ABC'[k]}</b><span>${esc(t)}</span></button>`).join('')}</div>
      <div class="feed"></div>
      <div class="acoes"><span></span><button class="prox" hidden>Próxima ›</button></div></div>`;
    const botoes = app.querySelectorAll('.alt');
    app.querySelector('.prox').onclick = proxima;
    botoes.forEach((b) => { b.onclick = async () => {
      botoes.forEach((x) => { x.disabled = true; }); b.classList.add('marcada');
      const x = await api({ acao: 'free', op: 'responder', k: Number(b.dataset.k), ...credenciais() });
      if (!x.ok) { app.querySelector('.feed').innerHTML = `<div class="ruim">${esc(x.erro)}</div>`; botoes.forEach((y) => { y.disabled = false; }); return; }
      botoes.forEach((y) => { if (Number(y.dataset.k) === x.certa) y.classList.add('certa'); });
      if (!x.certo) b.classList.add('errada');
      const fonte = x.fonte && x.fonte.url ? ` <a href="${esc(x.fonte.url)}" target="_blank" rel="noopener">Fonte: ${esc(x.fonte.nome || 'ver')}</a>` : '';
      app.querySelector('.feed').innerHTML = `<div class="${x.certo ? 'ok' : 'ruim'}">${x.certo ? '✔ Acertou! <span class="muted">Indo para a próxima…</span>' : '✘ Errou.'} Resposta: <b>${esc(x.texto)}</b>
        ${x.explicacao ? `<p class="muted">${esc(x.explicacao)}</p>` : ''}${fonte}</div>`;
      app.querySelector('.prox').hidden = false;
      if (x.certo && !acessOn('tempo')) timer = setTimeout(proxima, ESPERA_AUTO + 1000);
    }; });
  }
  proxima();
}

// Toque na imagem da questão: abre grande, dá para arrastar (texto pequeno no celular)
document.addEventListener('click', (e) => {
  const im = e.target.closest && e.target.closest('.ctx img, .intro img');
  if (!im) return;
  const d = document.createElement('dialog');
  d.className = 'zoom';
  d.setAttribute('aria-label', 'Imagem ampliada');
  d.innerHTML = `<button class="zoom-fecha">Fechar ✕</button><div class="zoom-rola"><img src="${esc(im.src)}" alt="${esc(im.alt)}"></div>`;
  document.body.append(d);
  d.addEventListener('close', () => d.remove());
  d.querySelector('.zoom-fecha').onclick = () => d.close();
  d.addEventListener('click', (ev) => { if (ev.target === d) d.close(); });
  d.showModal();
});

window.BG = { iniciaInscricoes, iniciaFree, iniciaConcursos, iniciaHome, iniciaProvao, iniciaContato, iniciaSala, iniciaProfessor, iniciaAdmin, _teste: { codifica, decodifica, juntaProgresso } };
