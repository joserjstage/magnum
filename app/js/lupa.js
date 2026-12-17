/* J.R.J · Arquivo (v3) · a foto grande (lupa) e o Revelar.
   Os ajustes são só números guardados ao lado da foto (aj.fx); o original nunca muda.
   A conta é a mesma do app antigo e do export.py, para o JPG final sair igual à tela. */
'use strict';
const AJK = [
  { k: 'e', n: 'Efeito do editor', min: 0, max: 1.4, pad: 1, fmt: v => Math.round(v * 100) + '%' },
  { k: 'l', n: 'Luz', min: -1, max: 1, pad: 0, fmt: v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(2).replace('.', ',') },
  { k: 'c', n: 'Contraste', min: -1, max: 1, pad: 0, fmt: v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.round(Math.abs(v) * 50) },
  { k: 's', n: 'Sombras', min: -1, max: 1, pad: 0, fmt: v => v > 0 ? 'abre ' + Math.round(v * 50) : v < 0 ? 'fecha ' + Math.round(-v * 50) : '0' },
  { k: 'a', n: 'Altas luzes', min: -1, max: 1, pad: 0, fmt: v => v > 0 ? 'abre ' + Math.round(v * 50) : v < 0 ? 'segura ' + Math.round(-v * 50) : '0' },
  { k: 'g', n: 'Grão', min: 0, max: 1, pad: 0, fmt: v => Math.round(v * 100) + '%' },
];
const AJF = { sem: [.3, .59, .11, '#e9e5da'], amarelo: [.42, .5, .08, '#e8c547'], laranja: [.52, .42, .06, '#e8873b'], vermelho: [.64, .33, .03, '#c9412b'], verde: [.24, .66, .1, '#5f8f4a'] };
const PRESETS = { 'Como o editor deixou': { v: null, fx: {} }, 'Cor': { v: 'c', fx: {} }, 'P&B': { v: 'b', fx: {} }, 'P&B escuro': { v: 'b', fx: { l: -0.8, c: 0.35, s: -0.3 } }, 'P&B com grão': { v: 'b', fx: { c: 0.2, g: 0.5 } } };
const ajN = (f, k) => { const K = AJK.find(x => x.k === k); return f && f[k] != null ? +f[k] : K ? K.pad : 0; };
const ajBump = (x, c) => Math.exp(-((x - c) * (x - c)) / (2 * 34 * 34));
function ajLut(f) {
  const e = ajN(f, 'e'), l = ajN(f, 'l'), c = ajN(f, 'c'), s = ajN(f, 's'), h = ajN(f, 'a'), p = (f && f.p) || [0, 0, 0], L = new Float32Array(256);
  for (let x = 0; x < 256; x++) {
    let a = x / 255;
    if (e > 1) { a = (a - .5) * (1 + (e - 1) * .7) + .5; a *= 1 - (e - 1) * .38; }
    a = Math.min(1, Math.max(0, a));
    if (l) a = Math.pow(a, 1 / Math.pow(2, l * .6));
    if (s) a += s * 60 / 255 * 2.2 * Math.pow(1 - a, 2.2) * a;
    if (h) a += h * 50 / 255 * 2.2 * Math.pow(a, 2.2) * (1 - a);
    const v = a * 255; a += (p[0] * ajBump(v, 64) + p[1] * ajBump(v, 128) + p[2] * ajBump(v, 192)) / 255;
    if (c) a = (Math.min(1, Math.max(0, a)) - .5) * (1 + c * .5) + .5;
    L[x] = Math.min(255, Math.max(0, a * 255));
  }
  return L;
}
const ajRuido = i => { let t = (i * 2654435761) >>> 0; t ^= t >>> 15; t = Math.imul(t, 2246822519) >>> 0; t ^= t >>> 13; return ((t >>> 0) / 4294967296 - .5) * 2.4; };
function ajPixels(ed, or, f, pb) {
  const L = ajLut(f), e = ajN(f, 'e'), t = (!pb && f && f.t) || 0, g = ajN(f, 'g') * 22, F = pb && f && f.f && AJF[f.f], N = AJF.sem, o = new Uint8ClampedArray(ed.length), n = ed.length / 4;
  for (let i = 0, j = 0; i < n; i++, j += 4) {
    let r = ed[j], gg = ed[j + 1], b = ed[j + 2];
    if (F) { const d = or[j] * (F[0] - N[0]) + or[j + 1] * (F[1] - N[1]) + or[j + 2] * (F[2] - N[2]); r += d; gg += d; b += d; }
    r = L[r < 0 ? 0 : r > 255 ? 255 : r | 0]; gg = L[gg < 0 ? 0 : gg > 255 ? 255 : gg | 0]; b = L[b < 0 ? 0 : b > 255 ? 255 : b | 0];
    if (t) { r *= 1 + t * .06; b *= 1 - t * .06; }
    if (e < 1) { r = or[j] * (1 - e) + r * e; gg = or[j + 1] * (1 - e) + gg * e; b = or[j + 2] * (1 - e) + b * e; }
    if (g) { const y = r * .3 + gg * .59 + b * .11, z = ajRuido(i) * g * (1 - Math.abs(y - 128) / 160); r += z; gg += z; b += z; }
    o[j] = r; o[j + 1] = gg; o[j + 2] = b; o[j + 3] = 255;
  }
  return o;
}
function ajLimpo(a) {   // guarda só o que saiu do padrão
  const o = {}, f = (a && a.fx) || {}, fx = {};
  AJK.forEach(K => { if (f[K.k] != null && Math.abs(+f[K.k] - K.pad) > .004) fx[K.k] = Math.round(+f[K.k] * 1000) / 1000; });
  if (f.f && f.f !== 'sem' && AJF[f.f]) fx.f = f.f; if (f.t && Math.abs(f.t) > .01) fx.t = f.t; if (f.p && f.p.some(v => Math.abs(v) > .4)) fx.p = f.p;
  if (Object.keys(fx).length) o.fx = fx; if (a && a.v) o.v = a.v; if (a && a.ang && Math.abs(a.ang) > .04) o.ang = Math.round(a.ang * 10) / 10;
  return o;
}
function ajPoe(p, a) { const o = ajLimpo(a), f = A.F && A.F.get(p); if (f && f.ea && a && a.ang != null && o.ang == null) o.ang = 0; if (typeof dlGuarda === 'function') dlGuarda(o, a, f); Object.keys(o).length ? A.E.aj[p] = o : delete A.E.aj[p]; }   // giro zerado pelo José em foto com giro proposto: guarda o zero
/* A edição do editor é o padrão, como no app antigo: sem escolha do José vale a minha cor ('c') e o giro proposto (f.ea, do catálogo).
   O que o José guardou em A.E.aj vence, campo a campo, e nada é gravado por causa do padrão. Versões: 't' original da câmera, 'c' cor, 'b' P&B. */
const edVer = f => 'c';
function ajDe(f) { const a = A.E.aj[f.p] || {}; return { v: a.v || edVer(f), fx: a.fx || {}, ang: a.ang != null ? +a.ang : +f.ea || 0, pb: a.v === 'b' || (a.v !== 'c' && !!f.bw) }; }
function ajGiro(f, ang = ajDe(f).ang) { if (!ang) return ''; const r = Math.abs(ang) * Math.PI / 180; return `transform:rotate(${-ang}deg) scale(${(Math.cos(r) + Math.sin(r) * Math.max(f.w / f.h, f.h / f.w)).toFixed(4)})`; }

/* ---------- lupa ---------- */
const LP = { revelar: false, antes: false, px: new Map(), n: 0, snap: null };
function lupaAbre(p, revelar) {
  A.foco = p; if (!A.sel.has(p)) { A.sel.clear(); A.sel.add(p); A.ancora = p; }
  A.visao = 'lupa'; if (revelar != null) LP.revelar = !!revelar; $('#lupa').hidden = false; document.body.classList.add('na-lupa'); lupaPinta(); pinta(true);
}
function lupaFecha() { A.visao = 'grade'; $('#lupa').hidden = true; document.body.classList.remove('na-lupa'); if (A.foco) mostra(A.foco); repinta(); }
function tinderFim() { lupaFecha(); }
function lupaRevelar() { LP.revelar = !LP.revelar; lupaPinta(); }
function lupaAntes(v) { if (LP.antes === v) return; LP.antes = v; lupaFoto(); }
function pegaPx(u) {
  if (LP.px.has(u)) return LP.px.get(u);
  const pr = new Promise((ok, erro) => { const im = new Image(); im.onload = () => { const cv = document.createElement('canvas'); cv.width = im.naturalWidth; cv.height = im.naturalHeight; const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(im, 0, 0); ok({ w: cv.width, h: cv.height, d: cx.getImageData(0, 0, cv.width, cv.height).data }); }; im.onerror = erro; im.src = u; });
  LP.px.set(u, pr); if (LP.px.size > 8) LP.px.delete(LP.px.keys().next().value);
  return pr;
}
async function lupaFoto() {
  const f = A.F.get(A.foco); if (!f) return; const a = ajDe(f), v = a.v, fx = a.fx, palco = $('#l-palco'), vez = ++LP.n;
  const q = !LP.antes && typeof dlQuadro === 'function' ? dlQuadro(f) : null;   // dials.js: giro de 90, endireitar e corte numa conta só, a de geo() do app antigo
  const giro = LP.antes ? '' : q ? q.img : ajGiro(f, a.ang);
  const jan = q ? q.jan : `<div class="l-j"style="aspect-ratio:${f.w}/${f.h};width:min(100cqw,calc(100cqh*${(f.w / f.h).toFixed(4)}),${f.w}px)">`;   // a janela corta a foto girada, como a miniatura e a ampliação
  if (LP.antes) { palco.innerHTML = `<div class="l-q"><img src="${urlV(f, 't')}" alt=""></div><span class="l-selo">Original</span>`; return; }
  if (!Object.keys(fx).length) { palco.innerHTML = `<div class="l-q">${jan}<img src="${urlV(f, v)}" style="${giro}" alt=""></div></div>`; return; }
  try {
    const [ed, or] = await Promise.all([pegaPx(urlV(f, v)), pegaPx(urlV(f, 't'))]); if (vez !== LP.n) return;   // a base do Efeito e do filtro é o original da câmera, como no app antigo
    const pb = a.pb, px = ajPixels(ed.d, or.w === ed.w && or.h === ed.h ? or.d : ed.d, fx, pb);
    let cv = $('canvas', palco); if (!cv || cv.dataset.p !== f.p) { palco.innerHTML = `<div class="l-q">${jan}<canvas data-p="${esc(f.p)}"></canvas></div></div>`; cv = $('canvas', palco); }
    cv.width = ed.w; cv.height = ed.h; cv.getContext('2d').putImageData(new ImageData(px, ed.w, ed.h), 0, 0); cv.style.cssText = giro;
  } catch (e) { palco.innerHTML = `<div class="l-q"><img src="${urlV(f, v)}" alt=""></div>`; }
}
function lupaPinta() {
  const f = A.F.get(A.foco); if (!f) return lupaFecha();
  const E = A.E, L = A.lista, i = GR.pos.has(f.p) ? GR.pos.get(f.p).i : 0, v = E.flag[f.p], st = E.star[f.p] || 0;
  const onde = A.albumDe.has(f.p) ? [esc(E.albuns[A.albumDe.get(f.p)].nome)] : [esc(f.pasta.t)];
  $('#l-topo').innerHTML = `<button data-l="fecha">← Voltar <kbd>Esc</kbd></button><b>${esc(titulo()[0])}</b><span>${esc(f.nota)}${f.dt ? ' · ' + dia(f.dt) + ' ' + f.dt.slice(11) : ''} · ${i + 1} de ${L.length}</span><span class="l-onde">${A.fonte.tipo === 'pasta' || A.fonte.tipo === 'album' ? 'Arraste a foto para outro lote, se ela for de lá' : 'Lote: ' + onde[0]}</span><span class="esp"></span><button class="${LP.revelar ? 'on' : ''}" data-l="revelar">Revelar <kbd>E</kbd></button>`;
  const viz = []; for (let k = Math.max(0, i - 9); k < Math.min(L.length, i + 10); k++) viz.push(L[k]);
  $('#l-tira').innerHTML = viz.map(x => { const w = E.flag[x.p]; return `<img class="${x.p === f.p ? 'on ' : ''}${w === 1 ? 'f1' : w === 0 ? 'f0' : w === 2 ? 'f2' : ''}" data-lp="${esc(x.p)}" src="${url(x, true)}" alt="">`; }).join('');
  $('#l-pe').innerHTML = `<button class="tb sai${v === 0 ? ' on' : ''}" data-l="f0"><kbd>←</kbd><span>Descartar</span></button>
    <span class="tmeio"><button class="${v === 2 ? 'on' : ''}" data-l="f2">Remover <kbd>R</kbd></button><button data-l="volta">Volta <kbd>⌫</kbd></button><button data-l="fu">Limpar <kbd>U</kbd></button>
    <span class="l-st">${[1, 2, 3, 4, 5].map(n => `<button class="${n <= st ? 'on' : ''}" data-l="st${n}">★</button>`).join('')}</span>
    <button data-l="tema">Mover para…</button><button data-l="fecha">Parar <kbd>Esc</kbd></button></span>
    <button class="tb fica${v === 1 ? ' on' : ''}" data-l="f1"><span>Selecionar</span><kbd>→</kbd></button>`;
  $('#l-painel').hidden = !LP.revelar; if (LP.revelar) painel(f);
  lupaFoto();
  const prox = L[i + 1]; if (prox) new Image().src = url(prox, false);
}
function painel(f) {
  if (typeof dialPainel === 'function') return dialPainel(f);   // dials.js: o mesmo painel com botões de girar
  const a = ajDe(f), fx = a.fx, v = a.v, pb = a.pb;
  const regua = (k, n, min, max, val, passo, txt) => `<label class="rg"><span>${n}<i data-v="${k}">${txt}</i></span><input type="range" data-rg="${k}" min="${min}" max="${max}" step="${passo}" value="${val}"></label>`;
  const pres = Object.keys(PRESETS).concat(Object.keys(A.E.presets));
  $('#l-painel').innerHTML = `<h3>Revelar</h3>
    <div class="pv"><span>Versão</span><div class="seg3">${[['t', 'Original'], ['c', 'Cor'], ['b', 'P&B']].map(x => `<button class="${v === x[0] ? 'on' : ''}" data-l="v${x[0]}">${x[1]}</button>`).join('')}</div></div>
    ${AJK.map(K => regua(K.k, K.n, K.min, K.max, ajN(fx, K.k), .01, K.fmt(ajN(fx, K.k)))).join('')}
    ${pb ? `<div class="pv"><span>Filtro do P&B</span><div class="fil">${Object.entries(AJF).map(([k, c]) => `<button class="${(fx.f || 'sem') === k ? 'on' : ''}" data-l="fi${k}" style="--c:${c[3]}" title="${k}"></button>`).join('')}</div></div>` : regua('t', 'Temperatura', -1, 1, fx.t || 0, .05, fx.t > 0 ? 'quente' : fx.t < 0 ? 'fria' : 'neutra')}
    ${regua('ang', 'Endireitar', -8, 8, a.ang || 0, .1, (a.ang || 0).toFixed(1).replace('.', ',') + '°')}
    <div class="pb"><button data-l="zera">Zerar</button><button data-l="copia" title="⌘⇧C">Copiar</button><button data-l="cola" title="⌘⇧V"${A.clip ? '' : ' disabled'}>Colar</button></div>
    <h4>Receitas</h4><div class="rc">${pres.map(n => `<button data-l="pr" data-n="${esc(n)}">${esc(n)}</button>`).join('')}<button class="novo" data-l="prnova">+ Guardar esta como receita</button></div>
    <p class="pd">Segure <kbd>\\</kbd> para ver o original. Nada altera o arquivo da foto.</p>`;
}
function ajMuda(fn, rotulo) { const p = A.foco; faz(rotulo || 'Ajuste da foto', ['aj'], () => { const a = structuredClone(A.E.aj[p] || {}); a.fx ||= {}; fn(a); ajPoe(p, a); }, true); lupaPinta(); }
function ajCopia() { const a = A.E.aj[A.foco]; A.clip = { v: (a && a.v) || null, fx: structuredClone((a && a.fx) || {}) }; aviso('Ajustes copiados. ⌘⇧V cola nas fotos na mão.'); if (LP.revelar && A.visao === 'lupa') lupaPinta(); }
function ajCola(c = A.clip, rotulo) {
  const pids = alvoPids(); if (!c || !pids.length) return aviso('Copie os ajustes de uma foto primeiro (⌘⇧C).');
  faz(rotulo || `Ajustes colados em ${pl(pids.length, 'foto', 'fotos')}`, ['aj'], () => { pids.forEach(p => { const a = structuredClone(A.E.aj[p] || {}); a.fx = structuredClone(c.fx || {}); c.v ? a.v = c.v : delete a.v; ajPoe(p, a); }); });
  repinta();
}
function lupaClique(e) {
  const t = e.target, tp = t.closest('[data-lp]'); if (tp) { A.foco = tp.dataset.lp; A.sel.clear(); A.sel.add(A.foco); A.ancora = A.foco; return lupaPinta(); }
    const b = t.closest('[data-l]'); if (!b) return; const k = b.dataset.l;
  if (k === 'fecha') return tinderSai();
  if (k === 'revelar') return lupaRevelar();
  if (k === 'ant' || k === 'volta') return anda(-1); if (k === 'prox') return anda(1);
  if (k === 'f0') return flagTecla(0); if (k === 'f1') return flagTecla(1); if (k === 'f2') return flagTecla(2); if (k === 'fu') return flagTecla(null);
  if (/^st\d$/.test(k)) { const n = +k[2]; marcaEstrela((A.E.star[A.foco] || 0) === n ? 0 : n); return lupaPinta(); }
  if (k === 'tema') { const r = b.getBoundingClientRect(); return menuFoto({ clientX: r.left, clientY: r.top - 320 }, A.foco); }
  if (/^v[tcb]$/.test(k)) return ajMuda(a => { a.v = k[1]; }, 'Versão da foto');   // t original da câmera, c cor, b P&B: a escolha do José fica escrita
  if (/^fi/.test(k)) return ajMuda(a => { a.fx.f = k.slice(2); }, 'Filtro do P&B');
  if (k === 'zera') return ajMuda(a => { a.fx = {}; delete a.ang; }, 'Ajustes zerados');
  if (k === 'copia') return ajCopia(); if (k === 'cola') return ajCola();
  if (k === 'pr') { const n = b.dataset.n, c = PRESETS[n] || A.E.presets[n]; return c && ajCola(c, `Receita "${n}"`), lupaPinta(); }
  if (k === 'prnova') { const n = pede('Nome da receita'); if (!n) return; const a = A.E.aj[A.foco] || {}; faz(`Receita "${n}" guardada`, ['presets'], () => { A.E.presets[n] = { v: a.v || null, fx: structuredClone(a.fx || {}) }; }); return lupaPinta(); }
}
document.addEventListener('input', e => {
  const r = e.target.closest('[data-rg]'); if (!r) return; const k = r.dataset.rg, val = +r.value, p = A.foco;
  if (!LP.snap) LP.snap = structuredClone(A.E.aj);
  const a = structuredClone(A.E.aj[p] || {}); a.fx ||= {}; k === 'ang' ? a.ang = val : a.fx[k] = val; ajPoe(p, a);
  const K = AJK.find(x => x.k === k), rot = $(`[data-v="${k}"]`); if (rot) rot.textContent = K ? K.fmt(val) : k === 'ang' ? val.toFixed(1).replace('.', ',') + '°' : val > 0 ? 'quente' : val < 0 ? 'fria' : 'neutra';
  lupaFoto();
});
document.addEventListener('change', e => {
  if (!e.target.closest('[data-rg]') || !LP.snap) return;
  A.desf.push({ rotulo: 'Ajuste da foto', antes: { aj: LP.snap } }); LP.snap = null; grava();
});
document.addEventListener('dblclick', e => { const r = e.target.closest('[data-rg]'); if (!r) return; const K = AJK.find(x => x.k === r.dataset.rg); r.value = K ? K.pad : 0; r.dispatchEvent(new Event('input', { bubbles: true })); r.dispatchEvent(new Event('change', { bubbles: true })); });
