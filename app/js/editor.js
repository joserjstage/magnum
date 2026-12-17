/* J.R.J · Arquivo (v3) · Editor: a proposta de ordem, capítulos e cortes do álbum fechado.
   O editor olhou a sequência e escreveu uma proposta (editor.py, _arquivo_editor.json, GET /editor). Aqui ela aparece
   como prova de contato em papel, anotada a lápis: a ordem proposta, as que ele tiraria riscadas, o porquê à mão.
   Nada muda até o José aceitar. Aceitar é um faz() só (desfaz com ⌘Z): reordena os itens, põe os capítulos e
   corte = flag 0 (a foto continua no álbum, na faixa das descartadas). Nunca mexe em A.E.aj.
   Ganchos fora daqui: o botão data-ac="editor" em barra() e o case 'editor' em comando(). */
'use strict';
const ED = { on: false, id: null, P: {}, volta: new Set(), tam: +(localStorage.getItem('arq-ed-tam') || 150), feito: null };

/* ---------- as propostas ---------- */
async function edCarrega() {
  try { const r = await fetch('/editor'); const j = await r.json(); ED.P = j && typeof j === 'object' && !j.erro ? j : {}; } catch (e) { ED.P = ED.P || {}; }
  edBotaoAjusta(); return ED.P;
}
const edProposta = id => { const P = (ED.P || {})[id]; return P && Array.isArray(P.ordem) ? P : null; };
const edAlbum = () => A.E.albuns[ED.id];
const edFotos = B => B.itens.filter(x => typeof x === 'string');

/* ---------- a conta: o que a proposta faz com o álbum de agora (função pura, o teste usa) ----------
   modo: 'tudo' | 'ordem' | 'cortes'. volta: fotos cortadas que o José devolveu.
   Foto que entrou no álbum depois da proposta fica no fim; foto que saiu do álbum é ignorada. */
function edPlano(B, flag, P, modo, volta) {
  const no = new Set(edFotos(B)), dev = volta || new Set();
  let itens = B.itens.slice(), cortes = [];
  if (modo !== 'cortes') {
    const ordem = [...new Set(P.ordem || [])].filter(p => no.has(p)), visto = new Set(ordem);
    const resto = edFotos(B).filter(p => !visto.has(p));
    const novas = resto.filter(p => flag[p] !== 0 && flag[p] !== 2), fora = resto.filter(p => flag[p] === 0 || flag[p] === 2);
    const cap = new Map();   // capítulo abre na foto indicada; se ela saiu do álbum, na seguinte da ordem que ainda está
    for (const c of P.capitulos || []) {
      let i = (P.ordem || []).indexOf(c.antes); if (i < 0) continue;
      while (i < P.ordem.length && !no.has(P.ordem[i])) i++;
      if (i < P.ordem.length && !cap.has(P.ordem[i])) cap.set(P.ordem[i], c.nome);
    }
    itens = [];
    for (const p of ordem) { if (cap.has(p)) itens.push({ cap: cap.get(p) }); itens.push(p); }
    itens.push(...novas, ...fora);
  }
  if (modo !== 'ordem') cortes = Object.keys(P.cortes || {}).filter(p => no.has(p) && !dev.has(p) && flag[p] !== 0 && flag[p] !== 2);
  return { itens, cortes };
}
const edIgual = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function edFalta(modo) {   // o que ainda há para aceitar neste modo
  const B = edAlbum(), P = edProposta(ED.id); if (!B || !P) return false;
  const r = edPlano(B, A.E.flag, P, modo, ED.volta);
  return (modo !== 'cortes' && !edIgual(r.itens, B.itens)) || (modo !== 'ordem' && r.cortes.length > 0);
}
function edAceita(modo) {
  const B = edAlbum(), P = edProposta(ED.id); if (!B || !P) return;
  if (!edFalta(modo)) return;
  const r = edPlano(B, A.E.flag, P, modo, ED.volta), n = r.cortes.length;
  const rot = modo === 'ordem' ? 'Ordem do editor' : modo === 'cortes' ? `Cortes do editor · ${pl(n, 'foto', 'fotos')}` : `Proposta do editor${n ? ' · ' + pl(n, 'corte', 'cortes') : ''}`;
  faz(rot, ['albuns', 'flag'], () => { B.itens = r.itens; if (modo !== 'cortes') B.ordenado = 1; r.cortes.forEach(p => { A.E.flag[p] = 0; }); });
  ED.feito = A.desf[A.desf.length - 1] || null;
  edFecha();
}

/* ---------- o traço: grafite e cera, à mão ---------- */
function edRand(seed) { let h = 2166136261; for (const c of String(seed)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; }; }
const edN = x => x.toFixed(1);
function edTraco(x1, y1, x2, y2, r, j) { return `M${edN(x1 + (r() - .5) * j)} ${edN(y1 + (r() - .5) * j)}Q${edN((x1 + x2) / 2 + (r() - .5) * j * 2.4)} ${edN((y1 + y2) / 2 + (r() - .5) * j * 2.4)} ${edN(x2 + (r() - .5) * j)} ${edN(y2 + (r() - .5) * j)}`; }
function edXis(p, W, H) {   // o corte: um X de cera vermelha de quina a quina, duas passadas
  const r = edRand('x' + p), e = 4, sw = 2.6 + r() * .8;
  const d = edTraco(-e, -e, W + e, H + e, r, 5) + edTraco(W + e, -e, -e, H + e, r, 5);
  return `<svg class="ed-l" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" fill="none" stroke="#d93a32" stroke-linecap="round"><g filter="url(#ed-cera)"><path d="${d}" stroke-width="${edN(sw)}" opacity=".9"/><path d="${d}" stroke-width="${edN(sw * .5)}" opacity=".4" transform="translate(${edN((r() - .5) * 2)} ${edN((r() - .5) * 2)})"/></g></svg>`;
}
function edEstrela(p, W, H) {   // a abertura: estrela no canto
  const r = edRand('e' + p), R = Math.max(10, Math.min(18, H * .12)), cx = W - R - 6, cy = R + 7, a0 = -Math.PI / 2 + (r() - .5) * .5; let d = '';
  for (let i = 0; i <= 5; i++) { const t = a0 + i * 4 * Math.PI / 5, k = R * (1 + (r() - .5) * .22); d += (i ? 'L' : 'M') + edN(cx + k * Math.cos(t)) + ' ' + edN(cy + k * Math.sin(t)); }
  return `<svg class="ed-l" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" fill="none" stroke="#e3412b" stroke-linecap="round" stroke-linejoin="round"><g filter="url(#ed-cera)"><path d="${d}" stroke-width="2.4" opacity=".95"/></g></svg>`;
}
function edVolta(p, W, H) {   // devolvida: o X fica fraco e um laço de grafite em volta diz que ela fica
  const r = edRand('v' + p), cx = W / 2, cy = H / 2, rx = W / 2 + 5, ry = H / 2 + 5; let d = '';
  for (let i = 0; i <= 26; i++) { const t = -2.2 + i * (Math.PI * 2.15) / 26, k = 1 + (r() - .5) * .05; d += (i ? 'L' : 'M') + edN(cx + rx * k * Math.cos(t)) + ' ' + edN(cy + ry * k * Math.sin(t)); }
  return `<svg class="ed-l ed-lv" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" fill="none" stroke="#2b2925" stroke-linecap="round" stroke-linejoin="round"><g filter="url(#ed-cera)"><path d="${d}" stroke-width="2.2" opacity=".85"/></g></svg>`;
}

/* ---------- a prova ---------- */
function edVista() {   // a sequência proposta, com o que mudou no álbum desde então
  const B = edAlbum(), P = edProposta(ED.id), F = A.E.flag; if (!B || !P) return { L: [], novas: [], n: 0 };
  const no = new Set(edFotos(B)), cap = new Map(), L = []; let n = 0;
  for (const c of P.capitulos || []) cap.set(c.antes, c.nome);
  let pend = null;
  for (const p of P.ordem || []) {
    if (cap.has(p)) pend = cap.get(p);
    const f = A.F.get(p); if (!f || !no.has(p) || F[p] === 2) continue;
    const corte = p in (P.cortes || {}), dev = ED.volta.has(p), ja = F[p] === 0;
    if (ja && !corte) continue;                       // o José já tinha descartado por conta própria: não é assunto da proposta
    const fica = !corte || dev;
    L.push({ f, p, corte, dev, ja, fn: (P.base || []).indexOf(p) + 1, n: fica ? ++n : 0, cap: fica ? pend : null, ab: p === P.abertura, nota: corte ? P.cortes[p] : (P.notas || {})[p] || '' });
    if (fica) pend = null;
  }
  const visto = new Set(P.ordem || []);
  const novas = edFotos(B).filter(p => !visto.has(p) && F[p] !== 0 && F[p] !== 2 && A.F.has(p)).map(p => ({ f: A.F.get(p), p, n: ++n, nova: true, nota: '' }));
  return { L, novas, n };
}
function edQuadro(x) {
  const f = x.f, h = ED.tam, r = Math.max(.45, Math.min(2.6, (f.w || 3) / (f.h || 2))), W = Math.round(h * r);
  const cl = 'ed-q' + (x.corte ? (x.dev ? ' ed-dev' : ' ed-fora') : '') + (x.ab ? ' ed-ab' : '') + (x.nova ? ' ed-nova' : '');
  const lapis = x.corte ? (edXis(x.p, W, h) + (x.dev ? edVolta(x.p, W, h) : '')) : x.ab ? edEstrela(x.p, W, h) : '';
  const mao = x.corte ? `<p class="ed-m ed-mc">${esc(x.nota)}</p>` : x.ab ? `<p class="ed-m ed-ma">abertura${x.nota ? '. ' + esc(x.nota) : ''}</p>` : x.nova ? '<p class="ed-m ed-mg">entrou depois</p>' : x.nota ? `<p class="ed-m ed-mg">${esc(x.nota)}</p>` : '';
  return `<figure class="${cl}" data-ep="${esc(x.p)}" style="width:${W}px" title="${esc(f.nota)}${f.dt ? ' · ' + dia(f.dt) : ''}">
    <div class="ed-j" style="width:${W}px;height:${h}px"><span class="ed-i"><img src="${url(f, h <= 230)}" loading="lazy" draggable="false" alt=""${typeof ajGiro === 'function' && ajGiro(f) ? ` style="${ajGiro(f)}"` : ''}></span>${lapis}</div>
    <figcaption><b${x.corte && !x.dev ? ' class="ed-bx"' : ''}>${x.fn || '+'}</b>${mao}</figcaption></figure>`;
}
function edCria() {
  if ($('#editor')) return;
  document.body.insertAdjacentHTML('beforeend', `<div id="editor" hidden>
    <svg class="ed-defs" width="0" height="0" aria-hidden="true"><defs><filter id="ed-cera" x="-12%" y="-12%" width="124%" height="124%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="2" seed="7" result="w"/><feDisplacementMap in="SourceGraphic" in2="w" scale="2.4" xChannelSelector="R" yChannelSelector="G" result="d"/>
      <feTurbulence type="fractalNoise" baseFrequency=".85 1.05" numOctaves="2" seed="11" result="g"/><feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.8 0 0 0 -.35" result="gm"/>
      <feComposite in="d" in2="gm" operator="arithmetic" k1=".8" k2=".38" k3="0" k4="0" result="c"/><feGaussianBlur in="c" stdDeviation=".25"/></filter></defs></svg>
    <header id="ed-b"></header><div id="ed-f" tabindex="-1"></div></div>`);
  const el = $('#editor');
  el.addEventListener('click', edClique);
  el.addEventListener('input', e => { const t = e.target; if (t.matches('[data-ed-tam]')) { ED.tam = +t.value; localStorage.setItem('arq-ed-tam', ED.tam); edFolha(); } });
  el.addEventListener('contextmenu', e => { e.preventDefault(); e.stopPropagation(); });
}
function edMostra(id) {
  edCria(); if (A.visao === 'lupa') lupaFecha();
  ED.id = id; ED.volta = new Set(); ED.on = true;
  $('#editor').hidden = false; document.body.classList.add('no-editor'); edPinta(); $('#ed-f').scrollTop = 0;
}
function edAbre() {
  if (!fechado()) return;
  const id = A.fonte.id;
  if (edProposta(id)) return edMostra(id);
  return edCarrega().then(() => { if (A.fonte.tipo !== 'album' || A.fonte.id !== id) return; edProposta(id) ? edMostra(id) : aviso('Sem proposta'); });
}
function edSome() { ED.on = false; const el = $('#editor'); if (el) el.hidden = true; document.body.classList.remove('no-editor'); }
function edFecha() { if (!ED.on) return; edSome(); tudo(); }
function edSinc() {   // o estado mudou por fora (desfazer, outra janela)
  if (!ED.on) return; const B = edAlbum(), f = A.fonte;
  if (!B || !B.alb || f.tipo !== 'album' || f.id !== ED.id || !edProposta(ED.id)) return edSome();
  edPinta();
}
function edPinta() { edBarra(); edFolha(); }
function edBarra() {
  const B = edAlbum() || {}, P = edProposta(ED.id) || {};
  $('#ed-b').innerHTML = `<button data-ed="sai">← Álbum <kbd>Esc</kbd></button>
    <div class="ed-t"><b>Editor</b><small>${esc(B.nome || '')}</small></div>
    <div class="ed-pl"><span class="ed-c"><b id="ed-n"></b><i>ficam</i></span><span class="ed-c ed-cv"><b id="ed-k"></b><i>cortes</i></span><span class="ed-c"><b id="ed-cp"></b><i>capítulos</i></span><span class="ed-c" id="ed-vw" hidden><b id="ed-v"></b><i>volumes</i></span></div>
    <span class="esp"></span>
    <label class="ed-tm">Tamanho <input type="range" min="90" max="320" step="4" value="${ED.tam}" data-ed-tam></label>
    <button data-ed="ordem" id="ed-o">Só a ordem</button><button data-ed="cortes" id="ed-x">Só os cortes</button><button class="forte" data-ed="tudo" id="ed-a">Aceitar tudo</button>`;
  edPlacar();
}
function edPlacar() {
  const V = edVista(), P = edProposta(ED.id) || {}, k = V.L.filter(x => x.corte && !x.dev).length, n = V.n || 0, set = (id, t) => { const el = $(id); if (el) el.textContent = t; };
  set('#ed-n', n); set('#ed-k', k); set('#ed-cp', (P.capitulos || []).length);
  const vols = Math.ceil(n / LIMITE), w = $('#ed-vw'); if (w) { w.hidden = vols < 2; set('#ed-v', vols); }
  for (const [id, m] of [['#ed-a', 'tudo'], ['#ed-o', 'ordem'], ['#ed-x', 'cortes']]) { const b = $(id); if (b) b.disabled = !edFalta(m); }
}
function edFolha() {
  const V = edVista(), P = edProposta(ED.id) || {}, el = $('#ed-f'), top = el.scrollTop;
  let h = '';
  V.L.forEach(x => { if (x.cap != null) h += `<h3 class="ed-cap">${esc(x.cap)}</h3>`; h += edQuadro(x); });
  if (V.novas.length) h += V.novas.map(edQuadro).join('');
  el.innerHTML = `<div class="ed-papel">
    <div class="ed-cabeca"><span>${esc(CONF.nome)} · prova de contato</span><span>${esc((edAlbum() || {}).nome || '')}</span><span>${esc(P.feito ? dia(P.feito) : '')}</span></div>
    ${P.sequencia ? `<p class="ed-seq">${esc(P.sequencia)}</p>` : ''}
    <div class="ed-s">${h}</div></div>`;
  el.scrollTop = top; edPlacar();
}
function edClique(e) {
  const b = e.target.closest('[data-ed]');
  if (b) { const a = b.dataset.ed; if (a === 'sai') return edFecha(); return edAceita(a); }
  const q = e.target.closest('.ed-q.ed-fora,.ed-q.ed-dev'); if (!q) return;
  edDevolve(q.dataset.ep);
}
function edDevolve(p) { ED.volta.has(p) ? ED.volta.delete(p) : ED.volta.add(p); edFolha(); }   // foto a foto: a cortada volta (ou sai de novo)

/* ---------- o botão na barra: sem proposta, ele diz isso ---------- */
function edBotaoAjusta() {
  const b = document.querySelector('#barra [data-ac="editor"]'); if (!b) return;
  const tem = A.fonte.tipo === 'album' && !!edProposta(A.fonte.id), v = tem ? '1' : '0';
  if (b.dataset && b.dataset.edv === v) return;
  if (b.dataset) b.dataset.edv = v;
  const rot = tem ? 'Editor' : 'Sem proposta', i = typeof b.querySelector === 'function' && b.querySelector('i');   // o número da etapa (mesa.js) fica
  b.disabled = !tem; if (i && i.outerHTML) b.innerHTML = i.outerHTML + rot; else b.textContent = rot; if (b.classList) b.classList.toggle('ed-sem', !tem);
}
const edBotao = () => { const tem = A.fonte.tipo === 'album' && !!edProposta(A.fonte.id); return `<button data-ac="editor"${tem ? '' : ' disabled class="ed-sem"'}>${tem ? 'Editor' : 'Sem proposta'}</button>`; };
if (typeof MutationObserver === 'function' && document.getElementById('barra')) new MutationObserver(edBotaoAjusta).observe(document.getElementById('barra'), { childList: true, subtree: true });
edCarrega();

/* ---------- teclado: com a prova aberta, as teclas são dela ---------- */
addEventListener('keydown', e => {
  if (!ED.on) return;
  const k = e.key, K = k.length === 1 ? k.toLowerCase() : k, cmd = e.metaKey || e.ctrlKey;
  e.stopImmediatePropagation();
  if (cmd && K === 'z') { e.preventDefault(); desfaz(); return edSinc(); }
  if (cmd || e.altKey) return;
  if (K === 'Escape') { e.preventDefault(); return edFecha(); }
  if (/^Arrow|^Page|^Home$|^End$|^ $/.test(K) || (e.target && e.target.matches && e.target.matches('input'))) return;
  e.preventDefault();
}, true);

Object.assign(window, { ED, edCarrega, edProposta, edPlano, edAceita, edAbre, edFecha, edBotao, edVista, edDevolve });
