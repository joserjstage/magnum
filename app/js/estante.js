/* J.R.J · Arquivo (v3) · a estante: os álbuns já revelados, um livro por pasta de LABORATORIO (estante.py).
   Trazida do app antigo (app/estante.js): nichos por ano, o mais novo em cima; os livros de pé, pela lombada.
   Clicar abre o livro para folhear. As teclas são sempre as mesmas, no mesmo lugar: PDF, PDF leve, Contato, Pasta, Álbum, Jogar fora.
   O que não existe fica apagado, não some.
   Ganchos fora daqui: estLado() em lado(), estante() no fim de tudo(), o atalho na abertura e a rota 'estante' em le() (index.html). */
'use strict';
const ES = { livros: null, lab: '', on: false, vez: 0, b: null, pg: [], i: 0 };

const estHash = s => [...s].reduce((a, c) => (a * 31 + c.codePointAt(0)) >>> 0, 7);
const estLimpa = s => (String(s || '').normalize('NFKD').replace(/[^\x00-\x7f]/g, '').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, '').toUpperCase().slice(0, 80)) || 'ALBUM';   // igual a limpa() em revela.py
const estAno = b => b.ano || (b.nome.slice(CONF.pre.length).match(/^_(\d{4})/) || [])[1] || '????';

// o álbum deste livro: pelo id que o laboratório gravou no manifesto; senão pelo nome da pasta
function estAlbum(b) {
  const Bs = A.E.albuns || {};
  if (b.album && Bs[b.album]) return b.album;
  const e = Object.entries(Bs).filter(([, B]) => B.alb && CONF.pre + '_' + (/^\d{4}$/.test(String(B.ano || '')) ? B.ano : '0000') + '_' + estLimpa(B.nome) === b.nome);
  return e.length === 1 ? e[0][0] : null;
}
function estTitulo(b) {
  if (b.titulo) return b.titulo;
  const id = estAlbum(b); if (id) return A.E.albuns[id].nome;
  return (b.nome.startsWith(CONF.pre + '_') ? b.nome.slice(CONF.pre.length + 1) : b.nome).replace(/^\d{4}_/, '').replace(/_/g, ' ');
}
async function estCarrega() {
  const vez = ++ES.vez;
  try { const j = await fetch('/estante').then(r => r.json()); if (vez !== ES.vez) return; ES.livros = j.livros || []; ES.lab = j.lab || ''; }
  catch (e) { if (vez !== ES.vez) return; ES.livros = ES.livros || []; }
  estPinta(); if (typeof lado === 'function' && A.E) lado(); document.querySelectorAll('.at-es i').forEach(i => i.textContent = ES.livros.length || '');
}
// a entrada na coluna dos anos, logo abaixo da marca
function estLado() {
  const n = ES.livros ? ES.livros.length : 0;
  return `<a class="it an es-ir${A.fonte.tipo === 'estante' ? ' on' : ''}" data-ir="estante/"><span>Estante</span>${n ? `<i>${n}</i>` : ''}</a>`;
}
function estante() {   // chamada no fim de tudo(): mostra a estante na rota 'estante', esconde nas outras
  let el = $('#estante'); const on = A.fonte.tipo === 'estante';
  if (!el) { if (!on) return; document.body.insertAdjacentHTML('beforeend', '<div id="estante" hidden></div>'); el = $('#estante'); }
  el.hidden = !on;
  if (!on) { ES.on = false; el.innerHTML = ''; return; }
  if (!ES.on) { ES.on = true; estCarrega(); }   // ao chegar, lê a pasta de novo
  estPinta();
}
function estPinta() {
  const el = $('#estante'); if (!el || el.hidden) return;
  const cab = `<header class="es-cab"><h1>Estante<br><span>${esc(CONF.nome)} · Álbuns revelados</span></h1></header>`;
  const L = ES.livros;
  if (!L) { el.innerHTML = `<div class="es">${cab}</div>`; return; }
  if (!L.length) { el.innerHTML = `<div class="es">${cab}<div class="es-movel"><section class="es-nicho vz"><div class="es-pr"></div><h2>Vazia</h2></section></div></div>`; return; }
  const anos = {}; L.forEach(b => (anos[estAno(b)] ||= []).push(b));
  const lombada = b => { const k = estHash(b.nome), t = estTitulo(b);   // grossura pelas fotos; altura e cor fixas de cada livro
    return `<span class="es-vao"><button class="es-lb c${k % 5}" data-esab="${esc(b.nome)}" title="${esc(t)}" style="--w:${Math.round(26 + Math.min(b.fotos || 30, 90) * .42)}px;--h:${186 + k % 4 * 9}px"><span class="es-lt">${esc(t)}</span><span class="es-ln">${b.fotos || ''}</span></button></span>`; };
  el.innerHTML = `<div class="es">${cab}<div class="es-movel">${Object.keys(anos).sort().reverse().map(a => `<section class="es-nicho"><div class="es-pr">${anos[a].map(lombada).join('')}</div><h2>${esc(a)}<span>${anos[a].length}</span></h2></section>`).join('')}</div></div>`;
}

/* ---------- o livro aberto: folhear página a página ---------- */
function estPag(i) {
  const n = ES.pg.length; $('#esln').textContent = n ? `${Math.max(0, Math.min(n - 1, i)) + 1} / ${n}` : '';
  if (!n) { $('#eslp').removeAttribute('src'); return; }
  ES.i = Math.max(0, Math.min(n - 1, i));
  $('#eslp').src = ES.pg[ES.i];
  const prox = ES.pg[ES.i + 1]; if (prox) new Image().src = prox;
}
const estPost = (u, nome) => fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nome }) }).then(r => r.json()).catch(() => ({}));
async function estAbre(nome) {
  const b = (ES.livros || []).find(x => x.nome === nome); if (!b) return;
  let d = $('#esl');
  if (!d) {
    document.body.insertAdjacentHTML('beforeend', `<dialog id="esl" class="esl"><header><b id="eslt"></b><small id="esls"></small><span class="sp"></span><span id="esln"></span><button class="es-t" id="eslx">Fechar</button></header>
      <div class="esl-m"><button class="esl-v" data-esv="-1" aria-label="Página anterior">‹</button><img id="eslp" alt="" draggable="false"><button class="esl-v" data-esv="1" aria-label="Próxima página">›</button></div>
      <footer class="es-k" id="eslk"></footer></dialog>`);
    d = $('#esl'); $('#eslx').onclick = () => d.close();
    d.addEventListener('click', e => { const v = e.target.closest('[data-esv]'); if (v) estPag(ES.i + +v.dataset.esv); else if (e.target.id === 'eslp') estPag(ES.i + (e.offsetX > e.target.clientWidth / 2 ? 1 : -1)); });
    d.addEventListener('close', () => { ES.b = null; ES.pg = []; });
  }
  const id = estAlbum(b), k = (h, t) => h ? `<a class="es-t" href="${esc(h)}" target="_blank" rel="noopener">${t}</a>` : `<span class="es-t off">${t}</span>`;
  const dia = t => t ? new Date(t * 1000).toLocaleDateString('pt-BR', { day: 'numeric', month: 'short', year: 'numeric' }).replace(/\./g, '').replace(/ de /g, ' ') : '';
  ES.b = b; ES.pg = []; ES.i = 0;
  $('#eslt').textContent = estTitulo(b); $('#esls').textContent = `${b.fotos ? pl(b.fotos, 'foto', 'fotos') + ' · ' : ''}${dia(b.quando)}`;
  $('#eslk').innerHTML = `${k(b.pdf, 'PDF')}${k(b.leve, 'PDF leve')}${k(b.contato, 'Contato')}<button class="es-t" data-esk="pasta">Pasta</button><button class="es-t" data-esk="album"${id ? '' : ' disabled'}>Álbum</button><button class="es-t lixo" data-esk="lixo">Jogar fora</button>`;
  estPag(0); if (!d.open) d.showModal();
  if (!b.folhear) return;
  const r = await estPost('/estante/paginas', nome);
  if (ES.b === b && r.paginas && r.paginas.length) { ES.pg = r.paginas; estPag(0); }
}
document.addEventListener('click', async e => {
  const lb = e.target.closest('[data-esab]'); if (lb) return estAbre(lb.dataset.esab);
  const t = e.target.closest('#eslk [data-esk]'); if (!t || t.disabled) return;
  const b = ES.b; if (!b) return;
  const f = t.dataset.esk;
  if (f === 'pasta') estPost('/estante/abrir', b.nome);
  else if (f === 'album') { const id = estAlbum(b); if (id) { $('#esl').close(); vai('album', id); } }
  else if (f === 'lixo') {
    if (!confirm(`Jogar fora a revelação "${estTitulo(b)}"?\n\nA pasta vai para o Lixo do Mac. O álbum e os originais ficam.`)) return;
    const r = await estPost('/estante/lixo', b.nome);
    aviso(r.ok ? 'Revelação no Lixo' : 'Não joguei fora: ' + (r.erro || 'o servidor não respondeu'));
    if (r.ok) $('#esl').close();
    estCarrega();
  }
});
// na estante as teclas da grade não valem: com o livro aberto, setas e espaço folheiam; fechado, Esc volta ao início
addEventListener('keydown', e => {
  const el = $('#estante'); if (!el || el.hidden) return;
  if (!$('#ajuda').hidden || !$('#menu').hidden) return;
  if (e.metaKey || e.ctrlKey || e.altKey || e.key === 'Tab') return;
  const d = $('#esl'), aberto = d && d.open;
  if (e.key === 'Enter' && e.target.closest && e.target.closest('button,a')) { e.stopImmediatePropagation(); return; }   // Enter na tecla em foco: o clique dela
  e.stopImmediatePropagation();
  if (aberto) {
    if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'ArrowDown') { e.preventDefault(); estPag(ES.i + 1); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); estPag(ES.i - 1); }
    else if (e.key === 'Home') estPag(0); else if (e.key === 'End') estPag(ES.pg.length - 1);
    return;   // Esc: o próprio <dialog> fecha
  }
  const L = $$('.es-lb', el), i = L.indexOf(document.activeElement);
  if (e.key === 'ArrowRight') { e.preventDefault(); (L[Math.min(L.length - 1, i + 1)] || L[0])?.focus(); }
  else if (e.key === 'ArrowLeft') { e.preventDefault(); (L[Math.max(0, i - 1)] || L[0])?.focus(); }
  else if (e.key === ' ' && i >= 0) { e.preventDefault(); estAbre(L[i].dataset.esab); }
  else if (e.key === 'Escape') { e.preventDefault(); vai('inicio', ''); }
}, true);
estCarrega();   // a conta de livros da coluna dos anos
