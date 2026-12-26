/* Janela de contato. Abre em qualquer link ou botão com data-contato.
   Uso: <script src="contato.js" data-api="URL /exec" data-site="shino" data-fundo data-texto data-cor data-cor-texto></script>
   A mensagem vai para a aba CONTATO da planilha e chega em contato@estudaevai.com.br. */
(function () {
  'use strict';
  var cfg = document.currentScript.dataset, fundo = null, antes = null;
  var css = '.ctj{position:fixed;inset:0;top:0;right:0;bottom:0;left:0;z-index:9999;background:rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center;padding:12px}' +
    '.ctj form{position:relative;box-sizing:border-box;width:100%;max-width:440px;max-height:100%;overflow:auto;margin:0;padding:22px;border-radius:14px;text-align:left;font-size:16px;line-height:1.45;background:' + (cfg.fundo || '#fff') + ';color:' + (cfg.texto || '#111') + ';border:1px solid currentColor}' +
    '.ctj h2{margin:0 44px 6px 0;font-size:24px;line-height:1.2;color:inherit}.ctj p{margin:0 0 12px;font-size:15px;color:inherit}' +
    '.ctj label{display:block;margin:0 0 12px;font-size:15px;font-weight:600;color:inherit}' +
    '.ctj input,.ctj textarea{display:block;box-sizing:border-box;width:100%;min-height:44px;margin:4px 0 0;padding:9px 12px;font:inherit;font-size:16px;font-weight:400;color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px}' +
    '.ctj textarea{min-height:110px;resize:vertical}.ctj .ctj-isca{position:absolute;left:-9999px;width:1px;min-height:0;height:1px}' +
    '.ctj button{min-height:46px;margin:0;font:inherit;font-weight:700;cursor:pointer;border-radius:8px}' +
    '.ctj .ctj-ok{width:100%;padding:10px 16px;border:1px solid transparent;background:' + (cfg.cor || '#111') + ';color:' + (cfg.corTexto || '#fff') + '}.ctj .ctj-ok:disabled{opacity:.6}' +
    '.ctj .ctj-x{position:absolute;top:10px;right:10px;width:44px;padding:0;border:0;background:transparent;color:inherit;font-size:28px;line-height:1}' +
    '.ctj .ctj-msg{min-height:22px;margin:10px 0 0;font-weight:600}.ctj :focus-visible{outline:3px solid ' + (cfg.cor || '#111') + ';outline-offset:2px}';
  function tel(v) {
    var d = String(v || '').replace(/\D/g, '').slice(0, 11);
    return d.length < 3 ? (d ? '(' + d : '') : '(' + d.slice(0, 2) + ')' + d.slice(2, 5) + (d.length > 5 ? '.' + d.slice(5, 8) : '') + (d.length > 8 ? '.' + d.slice(8) : '');
  }
  function fecha() { if (!fundo) return; fundo.remove(); fundo = null; document.removeEventListener('keydown', tecla); if (antes && antes.focus) antes.focus(); }
  function tecla(e) {
    if (e.key === 'Escape') { fecha(); return; }
    if (e.key !== 'Tab') return;
    var f = fundo.querySelectorAll('button:not(:disabled),input:not(.ctj-isca),textarea'), a = f[0], z = f[f.length - 1];
    if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
  }
  function abre() {
    if (fundo) return;
    if (!document.getElementById('ctj-css')) { var s = document.createElement('style'); s.id = 'ctj-css'; s.textContent = css; document.head.appendChild(s); }
    antes = document.activeElement;
    fundo = document.createElement('div'); fundo.className = 'ctj';
    fundo.innerHTML = '<form novalidate role="dialog" aria-modal="true" aria-labelledby="ctj-t"><button type="button" class="ctj-x" aria-label="Fechar">×</button>' +
      '<h2 id="ctj-t">Contato</h2><p>Dúvida, erro ou sugestão? Escreva aqui. A resposta vai para o seu e-mail.</p>' +
      '<label>Nome<input name="nome" maxlength="60" autocomplete="name"></label>' +
      '<label>E-mail<input name="email" type="email" maxlength="80" autocomplete="email"></label>' +
      '<label>Telefone (opcional)<input name="telefone" type="tel" inputmode="numeric" maxlength="15" autocomplete="tel-national" placeholder="(xx)xxx.xxx.xxx"></label>' +
      '<label>Mensagem<textarea name="mensagem" maxlength="1500" rows="4"></textarea></label>' +
      '<input class="ctj-isca" name="site" tabindex="-1" autocomplete="off" aria-hidden="true">' +
      '<button class="ctj-ok" type="submit">Enviar mensagem</button><p class="ctj-msg" role="status" aria-live="polite"></p></form>';
    document.body.appendChild(fundo);
    var f = fundo.querySelector('form'), c = f.elements, msg = f.querySelector('.ctj-msg'), ok = f.querySelector('.ctj-ok'), q = {};
    try { q = (window.contatoDados && window.contatoDados()) || {}; } catch (e) { /* sem conta */ }
    if (q.nome) c.nome.value = q.nome;
    if (q.email) c.email.value = q.email;
    c.telefone.oninput = function () { this.value = tel(this.value); };
    f.querySelector('.ctj-x').onclick = fecha;
    fundo.onmousedown = function (e) { if (e.target === fundo && !c.mensagem.value.trim()) fecha(); };
    document.addEventListener('keydown', tecla);
    (c.nome.value ? c.mensagem : c.nome).focus();
    f.onsubmit = function (e) {
      e.preventDefault();
      var d = { acao: 'contato', de: cfg.site || '', nome: c.nome.value.trim(), email: c.email.value.trim(), telefone: c.telefone.value.trim(), mensagem: c.mensagem.value.trim(), site: c.site.value, nick: q.nick || '' };
      function erro(t, campo) { msg.textContent = t; if (campo) campo.focus(); }
      if (d.nome.length < 3) return erro('Escreva seu nome.', c.nome);
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email)) return erro('Confira o e-mail. Exemplo: nome@email.com', c.email);
      if (d.telefone && d.telefone.replace(/\D/g, '').length !== 11) return erro('Confira o telefone, com DDD, ou deixe vazio.', c.telefone);
      if (d.mensagem.length < 5) return erro('Escreva sua mensagem.', c.mensagem);
      ok.disabled = true; msg.textContent = 'Enviando…';
      fetch(cfg.api, { method: 'POST', body: JSON.stringify(d) }).then(function (r) { return r.json(); }).then(function (r) {
        if (!r.ok || !r.enviado) throw r;
        f.innerHTML = '<button type="button" class="ctj-x" aria-label="Fechar">×</button><h2 id="ctj-t">Mensagem enviada</h2><p>Obrigado! A resposta vai para ' + d.email.replace(/[&<>"]/g, '') + '.</p><button type="button" class="ctj-ok">Fechar</button>';
        f.querySelector('.ctj-x').onclick = f.querySelector('.ctj-ok').onclick = fecha; f.querySelector('.ctj-ok').focus();
      }).catch(function (r) { ok.disabled = false; msg.textContent = (r && r.erro && r.erro !== 'Pedido inválido.') ? r.erro : 'Não deu para enviar agora. Tente mais tarde.'; });
    };
  }
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-contato]'); if (a) { e.preventDefault(); abre(); } });
})();
