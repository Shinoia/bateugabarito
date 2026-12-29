/* Bateu Gabarito — service worker (app instalável).
   Páginas e arquivos do site: busca na internet primeiro e guarda uma cópia;
   sem internet, usa a cópia. Questões e respostas (Apps Script) nunca ficam guardadas. */
const CACHE = 'bg-v0091';
const BASICOS = ['./', 'estilo.css', 'app.js', 'contato.js', 'manifest.webmanifest', 'fontes/russo-one-latin-400-normal.woff2', 'fontes/archivo-latin-400-normal.woff2', 'icones/icone-192.png',
  'enem/', 'encceja/', 'fuvest/', 'unicamp/', 'vestibulares/', 'free/', 'privacidade.html'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(BASICOS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const u = new URL(req.url);
  if (u.origin !== location.origin) return; // Apps Script, fontes e CEP: sempre direto
  e.respondWith(
    fetch(req).then((r) => {
      if (r.ok) { const copia = r.clone(); caches.open(CACHE).then((c) => c.put(req, copia)); }
      return r;
    }).catch(() => caches.match(req, { ignoreSearch: true }).then((r) => r || caches.match('./')))
  );
});
