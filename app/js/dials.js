/* J.R.J · Arquivo (v3) · dials: o painel de ajuste do app antigo, inteiro, como aparelho
   (curva de tons, botões de girar, versão, cor, endireitar, girar, corte, guias, cortina),
   e a miniatura da grade já com o ajuste do José.
   O botão de girar só manda no <input type=range data-rg> escondido dentro dele: quem grava os tons e o giro continua sendo
   o lupa.js (eventos input e change, com desfazer). A conta de ajLut e ajPixels não é tocada aqui.
   O que é novo no ajuste: aj.rot (giro de 90) e aj.crop {ratio, scale, cx, cy}; o enquadramento é a conta de geo() do app antigo,
   a mesma de export._geometria, e vale na lupa, na miniatura e na revelação. */
'use strict';

/* ---------- o botão de girar ---------- */
const DL_CAP = { e: ['var(--lar)'], l: ['#2b2722'], c: ['#2b2722'], s: ['#6d665a'], a: ['#f6f2e8', '#2b2722'], g: ['#6d665a'], t: ['#8a8274'], ang: ['#2b2722'] };
const dlPad = k => { const K = AJK.find(x => x.k === k); return K ? K.pad : 0; };
const dlCasas = st => (String(st).split('.')[1] || '').length;
function dlArco(t, t0) { const a = (Math.min(t, t0) * 270).toFixed(1), b = (Math.max(t, t0) * 270).toFixed(1); return `conic-gradient(from 225deg,transparent 0 ${a}deg,var(--lar) ${a}deg ${b}deg,transparent ${b}deg)`; }
function dial(k, n, min, max, val, passo, txt, num, op = {}) {   // mesmo contrato da régua do lupa.js, mais o número de ordem. op.rx: régua do corte e da cortina (quem grava é este arquivo)
  const pad = op.pad != null ? op.pad : dlPad(k), t = Math.max(0, Math.min(1, (val - min) / (max - min))), t0 = (pad - min) / (max - min), c = DL_CAP[k] || ['#2b2722'];
  return `<div class="dl-k${Math.abs(val - pad) > .004 ? ' mudou' : ''}${op.desl ? ' desl' : ''}" data-dk="${k}" data-pad="${pad}">
    ${n ? `<span class="dl-n">${num ? `<i>${num}</i>` : ''}${n}</span>` : ''}
    <div class="dl-d" tabindex="0" role="slider" aria-label="${n}" aria-valuemin="${min}" aria-valuemax="${max}" aria-valuenow="${val}" title="Arraste para cima ou para baixo, ou gire pela borda. Shift: fino. Dois cliques: volta.">
      <div class="dl-arc" style="background:${dlArco(t, t0)}"></div><div class="dl-cap" style="--c:${c[0]};${c[1] ? '--tk:' + c[1] + ';' : ''}transform:rotate(${(-135 + t * 270).toFixed(1)}deg)"></div>
    </div>
    <i class="dl-v" data-v="${k}">${txt}</i>
    <input type="range" data-${op.rx ? 'rx' : 'rg'}="${k}" min="${min}" max="${max}" step="${passo}" value="${val}" hidden>
  </div>`;
}
function dlPinta(inp) {   // o desenho segue o número
  const h = inp.closest('.dl-k'); if (!h) return;
  const mn = +inp.min, mx = +inp.max, v = +inp.value, pad = +h.dataset.pad, t = Math.max(0, Math.min(1, (v - mn) / (mx - mn)));
  $('.dl-cap', h).style.transform = `rotate(${(-135 + t * 270).toFixed(1)}deg)`;
  $('.dl-arc', h).style.background = dlArco(t, (pad - mn) / (mx - mn));
  h.classList.toggle('mudou', Math.abs(v - pad) > .004); $('.dl-d', h).setAttribute('aria-valuenow', v);
}
function dlPoe(inp, x) {   // põe o valor no passo da régua e avisa o lupa.js (input)
  const mn = +inp.min, mx = +inp.max, st = +inp.step || .01, antes = inp.value;
  x = Math.max(mn, Math.min(mx, Math.round(x / st) * st)); inp.value = x.toFixed(dlCasas(st));
  if (inp.value === antes) return false;
  inp.dispatchEvent(new Event('input', { bubbles: true })); return true;
}
let dlT = null;
function dlFecha() {   // fim do gesto: o lupa.js guarda o desfazer e grava (change)
  clearTimeout(dlT); dlT = null; if (!LP.snap) return;
  let inp = $('#l-painel [data-rg]'); const solto = !inp;
  if (solto) { inp = document.createElement('input'); inp.hidden = true; inp.dataset.rg = 'x'; document.body.appendChild(inp); }   // o painel foi repintado no meio: o aviso sai de um input de passagem
  inp.dispatchEvent(new Event('change', { bubbles: true })); if (solto) inp.remove();
}
const dlLogo = () => { clearTimeout(dlT); dlT = setTimeout(dlFecha, 380); };
const dlDe = e => { const d = e.target.closest && e.target.closest('.dl-d'); return d ? { d, h: d.parentNode, inp: $('[data-rg],[data-rx]', d.parentNode) } : null; };
const dlGrau = (e, r) => Math.atan2(e.clientX - (r.left + r.width / 2), (r.top + r.height / 2) - e.clientY) * 180 / Math.PI;   // 0 em cima, cresce no sentido do relógio

(function dlLiga() {
  const P = $('#l-painel'); if (!P) return;
  document.addEventListener('input', e => { const r = e.target.closest && e.target.closest('.dl-k [data-rg],.dl-k [data-rx]'); if (r) dlPinta(r); });
  P.addEventListener('pointerdown', e => {
    const q = dlDe(e); if (!q || e.button) return; const { d, h, inp } = q;
    e.preventDefault(); d.focus({ preventScroll: true }); try { d.setPointerCapture(e.pointerId); } catch (x) {}
    const r = d.getBoundingClientRect(), mn = +inp.min, mx = +inp.max, v0 = +inp.value;
    const borda = Math.hypot(e.clientX - (r.left + r.width / 2), e.clientY - (r.top + r.height / 2)) > r.width * .36;   // pegou no anel: gira; pegou na tampa: sobe e desce
    let y = e.clientY, g = dlGrau(e, r), ac = 0, mexeu = false;
    h.classList.add('gira');
    const mv = ev => {
      const fino = ev.shiftKey;
      if (borda) { let dg = dlGrau(ev, r) - g; if (dg > 180) dg -= 360; if (dg < -180) dg += 360; g += dg; ac += dg / 270 * (fino ? .25 : 1); }
      else { ac += (y - ev.clientY) / (fino ? 600 : 180); y = ev.clientY; }
      ac = Math.max((mn - v0) / (mx - mn), Math.min((mx - v0) / (mx - mn), ac));   // não acumula além do fim do curso
      if (dlPoe(inp, v0 + ac * (mx - mn))) mexeu = true;
    };
    const up = () => { d.removeEventListener('pointermove', mv); d.removeEventListener('pointerup', up); d.removeEventListener('pointercancel', up); h.classList.remove('gira'); if (mexeu) dlFecha(); };
    d.addEventListener('pointermove', mv); d.addEventListener('pointerup', up); d.addEventListener('pointercancel', up);
  });
  P.addEventListener('dblclick', e => { const q = dlDe(e); if (!q) return; e.preventDefault(); if (dlPoe(q.inp, +q.h.dataset.pad)) dlFecha(); });
  let roda = 0;
  P.addEventListener('wheel', e => {
    const q = dlDe(e); if (!q) return; e.preventDefault();
    roda += e.deltaMode ? e.deltaY * 40 : e.deltaY; const n = Math.trunc(roda / 40); if (!n) return; roda -= n * 40;
    const mn = +q.inp.min, mx = +q.inp.max, st = +q.inp.step || .01, p = e.shiftKey ? st : Math.max(st, (mx - mn) / 60);
    if (dlPoe(q.inp, +q.inp.value - Math.sign(n) * Math.min(4, Math.abs(n)) * p)) dlLogo();
  }, { passive: false });
  P.addEventListener('keydown', e => {
    const q = dlDe(e); if (!q || e.metaKey || e.ctrlKey || e.altKey) return;
    const mn = +q.inp.min, mx = +q.inp.max, st = +q.inp.step || .01, p = e.shiftKey ? st : Math.max(st, (mx - mn) / 40), k = e.key;
    const s = k === 'ArrowUp' || k === 'ArrowRight' ? 1 : k === 'ArrowDown' || k === 'ArrowLeft' ? -1 : 0; if (!s) return;
    e.preventDefault(); e.stopPropagation();   // com o botão em foco as setas giram; não marcam nem trocam de foto
    if (dlPoe(q.inp, +q.inp.value + s * p)) dlLogo();
  });
  P.addEventListener('keyup', e => { if (dlT && /^Arrow/.test(e.key)) dlFecha(); });
  P.addEventListener('focusout', () => { if (dlT) dlFecha(); });
  /* tecla de segurar: mostra o original enquanto o dedo está nela (igual à tecla \) */
  P.addEventListener('pointerdown', e => { const b = e.target.closest('[data-dl="antes"]'); if (!b) return; b.classList.add('on'); const l = $('.dl-led', b); if (l) l.classList.add('on'); lupaAntes(true); });
  const solta = () => { const b = $('#l-painel [data-dl="antes"].on'); if (!b) return; b.classList.remove('on'); const l = $('.dl-led', b); if (l) l.classList.remove('on'); lupaAntes(false); };
  P.addEventListener('pointerup', solta); P.addEventListener('pointerleave', solta); P.addEventListener('pointercancel', solta);
})();

/* ---------- o enquadramento: giro de 90, endireitar e corte (geo() do app antigo, igual a export._geometria) ---------- */
const DL = { guia: 0, cmp: 0, nivel: false, lv: null, nv: null, ed: null, cv: null, ledT: null };
try { DL.guia = +(localStorage.getItem('arq-guia') || 0) || 0; } catch (x) {}
const dlF1 = v => (+v).toFixed(1).replace('.', ',').replace('-', '−');
const dl3 = v => Math.round(v * 1000) / 1000;
const dlAngT = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1).replace('.', ',') + '°';   // o rótulo do botão de endireitar, com sinal, como no app antigo
function dlCorte(c) { c = c || {}; return { ratio: c.ratio === '1:1' || c.ratio === 'rot' ? c.ratio : 'orig', cx: dl3(Math.max(0, Math.min(1, c.cx ?? .5))), cy: dl3(Math.max(0, Math.min(1, c.cy ?? .5))), scale: dl3(Math.max(.3, Math.min(1, +c.scale || 1))) }; }
const dlNeutro = c => !c || ((c.ratio || 'orig') === 'orig' && (c.scale || 1) >= .999 && Math.abs((c.cx ?? .5) - .5) < .001 && Math.abs((c.cy ?? .5) - .5) < .001);
/* o que vale na tela: o giro de 90 e o corte do José; sem eles, os propostos (f.g, do catálogo: o que ele ou o editor deixaram no app antigo) */
function dlGeoDe(f) { const a = A.E.aj[f.p] || {}, g = f.g || {}; return { rot: a.rot != null ? +a.rot || 0 : +g.rot || 0, ang: ajDe(f).ang, crop: a.crop || g.crop || null }; }
function dlGuarda(o, a, f) {   // chamado por ajPoe (lupa.js): rot e crop entram no que é gravado; zerado pelo José em foto com proposta fica zero
  if (!a) return; const g = (f && f.g) || {};
  if (a.rot != null) { const r = ((Math.round(+a.rot / 90) * 90) % 360 + 360) % 360; if (r || g.rot) o.rot = r; }
  if (a.crop) { const c = dlCorte(a.crop); if (!dlNeutro(c) || g.crop) o.crop = c; }
}
function dlGeo(f, q) {
  const rot = ((+q.rot || 0) % 360 + 360) % 360, ang = +q.ang || 0; let W1 = f.w, H1 = f.h; if (rot % 180) { W1 = f.h; H1 = f.w; }
  const th = Math.abs(ang) * Math.PI / 180, lo = Math.min(W1, H1), hi = Math.max(W1, H1), s = th ? lo / (lo * Math.cos(th) + hi * Math.sin(th)) : 1;
  const Ws = W1 * s, Hs = H1 * s, c = q.crop || {}, R = c.ratio === '1:1' ? 1 : c.ratio === 'rot' ? H1 / W1 : W1 / H1;
  let cw, ch; if (R > Ws / Hs) { cw = Ws; ch = Ws / R; } else { ch = Hs; cw = Hs * R; }
  const sc = Math.min(1, Math.max(.3, c.scale || 1)); cw *= sc; ch *= sc;
  const ox = ((c.cx ?? .5) - .5) * (Ws - cw), oy = ((c.cy ?? .5) - .5) * (Hs - ch);
  const img = `position:absolute;max-width:none;max-height:none;height:auto;width:${(f.w / cw * 100).toFixed(3)}%;left:${(50 - ox / cw * 100).toFixed(3)}%;top:${(50 - oy / ch * 100).toFixed(3)}%;transform:translate(-50%,-50%) rotate(${rot - ang}deg)`;
  return { R: cw / ch, img, Ws, Hs, cw, ch, ox, oy, rot, ang };
}
function dlQuadro(f) {   // chamado por lupaFoto (lupa.js): a janela da foto, o estilo da imagem e o que vai por cima (cortina, guias)
  const g = dlGeo(f, dlGeoDe(f)), st = `aspect-ratio:${g.R.toFixed(5)};width:min(100cqw,calc(100cqh*${g.R.toFixed(5)}),${Math.round(g.cw)}px)`;
  const cm = LP.revelar ? DL.cmp : 0, gu = LP.revelar ? DL.guia : 0;
  const sob = (cm > 0 ? `<div class="dl-cmp" style="clip-path:inset(0 ${100 - cm}% 0 0)"><img src="${urlV(f, 't')}" style="${g.img}" draggable="false" alt=""></div><i class="dl-cmpl" style="left:${cm}%"></i>` : '') + (gu ? `<div class="dl-gr g${gu}"></div>` : '');
  const j = $('#l-palco .l-j'); if (j) { j.style.cssText = st; const s = $('.dl-sob', j); if (s) s.innerHTML = sob; }   // tela reaproveitada (foto com tons mexidos): a janela acompanha
  if (DL.nivel && !LP.revelar) dlNivel(false);
  dlFantasma(f, g);
  return { g, img: g.img, jan: `<div class="l-j" style="${st}"><div class="dl-sob">${sob}</div>` };
}
function dlFantasma(f, g) {   // a foto inteira, apagada, em volta da janela: mostra o que o giro e o corte deixam de fora (o .ghost do app antigo)
  const palco = $('#l-palco'); let fan = $('#dl-fan');
  if (!palco || !f || !LP.revelar) { if (fan) fan.remove(); return; }
  if (!fan) { palco.parentNode.insertAdjacentHTML('afterbegin', '<div id="dl-fan"><img alt="" draggable="false"></div>'); fan = $('#dl-fan'); }
  g = g || dlGeo(f, dlGeoDe(f)); const cs = getComputedStyle(palco), n = x => parseFloat(x) || 0;
  const W = palco.clientWidth - n(cs.paddingLeft) - n(cs.paddingRight), H = palco.clientHeight - n(cs.paddingTop) - n(cs.paddingBottom);
  const k = Math.max(1, Math.min(W, H * g.R, Math.round(g.cw))) / g.cw, im = fan.firstChild, u = urlV(f, ajDe(f).v);   // a mesma largura que o CSS dá à janela
  fan.style.cssText = `left:${palco.offsetLeft}px;top:${palco.offsetTop}px;width:${palco.offsetWidth}px;height:${palco.offsetHeight}px`;
  if (im.getAttribute('src') !== u) im.src = u;
  im.style.cssText = `width:${(f.w * k).toFixed(1)}px;left:${(palco.clientWidth / 2 - g.ox * k).toFixed(1)}px;top:${(palco.clientHeight / 2 - g.oy * k).toFixed(1)}px;transform:translate(-50%,-50%) rotate(${g.rot - g.ang}deg)`;
}

/* ---------- a telinha: curva de tons (três pontos = fx.p), histograma, curva do editor, luzes de estouro ---------- */
const DL_P = [64, 128, 192], DLC = new Map();
function dlEditor(f, v) {   // a curva que o editor aplicou: casa o histograma do original (em cinza) com o da versão dele
  const ue = urlV(f, v), uo = urlV(f, 't'); if (DLC.has(ue)) return DLC.get(ue);
  const pr = Promise.all([pegaPx(ue), pegaPx(uo)]).then(([a, b]) => {
    const E = a.d, O = b.d, igual = a.w === b.w && a.h === b.h && v !== 't', he = new Float64Array(256), ho = new Float64Array(256), st = 4 * Math.max(1, Math.round(Math.sqrt(a.w * a.h / 90000)));
    for (let j = 0; j < E.length; j += 4 * st) { he[(E[j] * .3 + E[j + 1] * .59 + E[j + 2] * .11) | 0]++; if (igual) ho[(O[j] * .3 + O[j + 1] * .59 + O[j + 2] * .11) | 0]++; }
    if (!igual) return { C: null, H: he };
    const cum = hh => { const c = new Float64Array(256); let s = 0; for (let i = 0; i < 256; i++) { s += hh[i]; c[i] = s; } for (let i = 0; i < 256; i++) c[i] /= s; return c; };
    const ce = cum(he), co = cum(ho), C = new Float32Array(256); let j = 0;
    for (let i = 0; i < 256; i++) { const q = (co[i] + (i ? co[i - 1] : 0)) / 2; while (j < 255 && ce[j] < q) j++; C[i] = j; }
    for (let i = 1; i < 256; i++) C[i] = Math.max(C[i], C[i - 1]);
    return { C, H: ho };
  }).catch(() => null);
  DLC.set(ue, pr); if (DLC.size > 24) DLC.delete(DLC.keys().next().value); return pr;
}
const dlXi = (C, x) => C ? (C.findIndex(y => y >= x) + 256) % 256 || x : x;   // onde o ponto da curva cai no eixo do original
function dlCurva() {
  const V = DL.cv, f = A.F && A.F.get(A.foco); if (!V || !f || !V.cu.isConnected) return;
  const { cc, CW, CH, D, PAD } = V, fx = ajDe(f).fx, L = ajLut(fx), pe = fx.p || [0, 0, 0], ED = DL.ed && DL.ed.p === f.p ? DL.ed : null, C = ED && ED.C, fin = x => L[Math.round(C ? C[x] : x)];
  const X = x => PAD + x / 255 * (CW - 2 * PAD), Y = y => CH - PAD - y / 255 * (CH - 2 * PAD);
  cc.clearRect(0, 0, CW, CH); cc.setLineDash([]); cc.strokeStyle = '#2c2924'; cc.lineWidth = 1;
  for (let i = 0; i <= 4; i++) { const g = i * 255 / 4; cc.beginPath(); cc.moveTo(X(g), Y(0)); cc.lineTo(X(g), Y(255)); cc.moveTo(X(0), Y(g)); cc.lineTo(X(255), Y(g)); cc.stroke(); }
  if (ED && ED.H) { const hb = new Float64Array(64); for (let i = 0; i < 256; i++) hb[i >> 2] += ED.H[i]; const hm = Math.max(...hb) || 1; cc.fillStyle = '#25221d'; for (let i = 0; i < 64; i++) { const hh = hb[i] / hm * (CH - 2 * PAD) * .9; cc.fillRect(X(i * 4), Y(0) - hh, (CW - 2 * PAD) / 64 - 1, hh); } }
  cc.setLineDash([D, 3 * D]); cc.strokeStyle = '#4a453c'; cc.beginPath(); cc.moveTo(X(0), Y(0)); cc.lineTo(X(255), Y(255)); cc.stroke();
  cc.setLineDash([]); cc.strokeStyle = '#e8641b'; cc.lineWidth = 1.6 * D; cc.beginPath(); for (let x = 0; x < 256; x++) x ? cc.lineTo(X(x), Y(fin(x))) : cc.moveTo(X(x), Y(fin(x))); cc.stroke();
  if (C) { cc.setLineDash([3.5 * D, 3 * D]); cc.strokeStyle = '#d9d1bf'; cc.lineWidth = D; cc.beginPath(); for (let x = 0; x < 256; x += 3) x ? cc.lineTo(X(x), Y(C[x])) : cc.moveTo(X(x), Y(C[x])); cc.stroke(); }   // a do editor por cima: aparece mesmo quando as duas coincidem
  cc.setLineDash([]);
  DL_P.forEach((x, i) => { cc.fillStyle = pe[i] ? '#e8641b' : '#141210'; cc.strokeStyle = '#e8641b'; cc.lineWidth = 1.3 * D; cc.beginPath(); cc.arc(X(dlXi(C, x)), Y(L[x]), 4.5 * D, 0, 7); cc.fill(); cc.stroke(); });
  cc.fillStyle = '#8b8475'; cc.font = `${9 * D}px Menlo,monospace`; cc.textAlign = 'center';
  ['sombras', 'médios', 'altas'].forEach((t, i) => cc.fillText(t, X(DL_P[i]), CH - 1.5 * D));
}
function dlTela(f, el) {   // liga a telinha do painel recém-pintado
  const cu = $('.dl-lcd canvas', el); DL.cv = null; if (!cu || !cu.getContext) return;
  const V = DL.cv = { cu, cc: cu.getContext('2d'), CW: 10, CH: 10, D: 1, PAD: 9 };
  const tam = () => { const r = cu.getBoundingClientRect(); V.D = window.devicePixelRatio || 1; cu.width = V.CW = Math.max(20, Math.round(r.width * V.D)); cu.height = V.CH = Math.max(20, Math.round(r.height * V.D)); V.PAD = 9 * V.D; };
  tam(); dlCurva();
  if (window.ResizeObserver) new ResizeObserver(() => { if (cu.isConnected && DL.cv === V) { tam(); dlCurva(); } }).observe(cu);
  const v = ajDe(f).v;
  if (!DL.ed || DL.ed.p !== f.p || DL.ed.v !== v) dlEditor(f, v).then(r => { if (!r || A.foco !== f.p) return; DL.ed = { p: f.p, v, C: r.C, H: r.H }; dlCurva(); });
  dlLedsLogo();
}
const dlLedsLogo = () => { clearTimeout(DL.ledT); DL.ledT = setTimeout(dlLeds, 160); };
async function dlLeds() {   // Preto e Branco acendem quando mais de 1% da foto perde detalhe
  const f = A.F && A.F.get(A.foco), P = $('#l-painel'); if (!f || !P || P.hidden) return; const a = ajDe(f);
  try {
    const [ed, or] = await Promise.all([pegaPx(urlV(f, a.v)), pegaPx(urlV(f, 't'))]); if (A.foco !== f.p) return;
    const st = Math.max(1, Math.round(Math.sqrt(ed.w * ed.h / 40000))), mesma = or.w === ed.w && or.h === ed.h, n = Math.ceil(ed.w / st) * Math.ceil(ed.h / st), E = new Uint8ClampedArray(n * 4), O = new Uint8ClampedArray(n * 4); let k = 0;
    for (let y = 0; y < ed.h; y += st) for (let x = 0; x < ed.w; x += st, k += 4) { const j = (y * ed.w + x) * 4; for (let c = 0; c < 3; c++) { E[k + c] = ed.d[j + c]; O[k + c] = (mesma ? or : ed).d[j + c]; } }
    const px = Object.keys(a.fx).length ? ajPixels(E, O, a.fx, a.pb) : E; let qp = 0, qb = 0;
    for (let j = 0; j < px.length; j += 4) { const y = px[j] * .3 + px[j + 1] * .59 + px[j + 2] * .11; if (y <= 2) qp++; else if (y >= 253) qb++; }
    const lp = $('#l-painel [data-led="p"]'), lb = $('#l-painel [data-led="b"]'); if (lp) lp.classList.toggle('on', qp / n > .01); if (lb) lb.classList.toggle('on', qb / n > .01);
  } catch (x) {}
}

/* ---------- o painel, de cima para baixo como no app antigo ---------- */
const DL_T = [['Fria', -1, '#7fa6c9'], ['Fresca', -.5, '#b5cbdc'], ['Neutra', 0, '#e9e5da'], ['Morna', .5, '#e8c38a'], ['Quente', 1, '#e0975a']];
const DL_FMT = { esc: v => Math.round(v) + '%', ecx: v => v < 49.9 ? '◂ ' + Math.round(50 - v) : v > 50.1 ? Math.round(v - 50) + ' ▸' : 'meio', ecy: v => v < 49.9 ? '▴ ' + Math.round(50 - v) : v > 50.1 ? Math.round(v - 50) + ' ▾' : 'meio', cmp: v => Math.round(v) + '%' };
function dialPainel(f) {
  const el = $('#l-painel'), a = ajDe(f), fx = a.fx, v = a.v, pb = a.pb, ve = edVer(f), q = dlGeoDe(f), g = dlGeo(f, q), c = q.crop || {};   // o que vale na tela: o do José, senão o do editor
  const ativo = document.activeElement, foco = ativo && el.contains(ativo) && ativo.closest('[data-dk]') ? ativo.closest('[data-dk]').dataset.dk : null;
  const pres = Object.keys(PRESETS).concat(Object.keys(A.E.presets)), fil = fx.f && AJF[fx.f] ? fx.f : 'sem', nn = i => String(i).padStart(2, '0');
  const VER = [['t', 'Original'], ['c', 'Cor'], ['b', 'P&amp;B']], meu = A.E.aj[f.p] || {}, fl = (A.E.flag || {})[f.p], alb = A.albumDe && A.albumDe.get(f.p), B = alb && A.E.albuns && A.E.albuns[alb];
  const tecla = (dl, t, on, mais = '') => `<button class="dl-t${on ? ' on' : ''}" data-dl="${dl}"${mais}>${t}</button>`, sec = (n, t, k, val) => `<div class="dl-s"><i>${nn(n)}</i>${t}${k ? `<b data-sv="${k}">${val}</b>` : ''}</div>`, angT = x => dlF1(x) + '°';
  const rz = c.ratio || 'orig', tem = fx.t || 0, ea = +f.ea || 0, sangra = !!(B && B.lay && B.lay[f.p] === 'bleed');
  el.innerHTML = `<div class="dl-ap">
    <div class="dl-cab"><span>${esc(B ? B.nome : f.pasta ? f.pasta.t : f.s)} · nº ${esc(String(f.id).replace(/\.\w+$/, ''))} · ${esc(f.nota || '')}</span><button class="dl-t on" data-dl="pronto">Pronto</button></div>
    ${f.why ? `<p class="dl-why">${esc(f.why)}</p>` : ''}
    <div class="dl-top"><span><i>01</i>Ajuste</span><span class="dl-leds"><span><i class="dl-led" data-led="p"></i>Preto</span><span><i class="dl-led" data-led="b"></i>Branco</span></span></div>
    <div class="dl-lcd"><canvas tabindex="0" aria-label="Curva de tons"></canvas><div class="dl-lcdl"><span>editor <b>- - -</b> · sua <b class="o">━</b></span><span class="dl-lv"></span></div></div>
    <div class="dl-kn">${AJK.map((K, i) => dial(K.k, K.k === 'e' ? 'Efeito' : K.k === 'a' ? 'Altas' : K.n, K.min, K.max, ajN(fx, K.k), .01, K.fmt(ajN(fx, K.k)), nn(i + 1))).join('')}</div>
    <div class="dl-ver"><span class="dl-rot">Versão</span>${VER.map(x => `<button class="${v === x[0] ? 'on' : ''}${ve === x[0] ? ' ed' : ''}" data-l="v${x[0]}"${ve === x[0] ? ' title="Proposta do editor"' : ''}>${x[1]}</button>`).join('')}</div>
    <div class="dl-fil">${pb ? `<span class="dl-rot">Filtro</span>${Object.entries(AJF).map(([k, F]) => `<button class="dl-t${fil === k ? ' on' : ''}" data-l="fi${k}" style="--fc:${F[3]}">${k}</button>`).join('')}`
      : `<span class="dl-rot">Cor</span>${DL_T.map(T => tecla('tem', T[0], Math.abs(tem - T[1]) < .01, ` data-t="${T[1]}" style="--fc:${T[2]}"`)).join('')}`}</div>
    <div class="dl-tc"><button class="dl-t" data-dl="antes"><i class="dl-led"></i>Negativo</button><button class="dl-t" data-l="zera">Volta ao editor</button></div>
    ${sec(2, 'Endireitar', 'ang', angT(a.ang || 0))}
    <div class="dl-lado">${dial('ang', '', -20, 20, a.ang || 0, .1, dlAngT(a.ang || 0), '')}<div class="dl-col">
      ${tecla('niv', 'Nível e transferidor (N)', DL.nivel)}${tecla('hor', 'Horizonte, pelo editor', false, ea && Math.abs(ea - a.ang) > .04 ? '' : ' disabled')}
      <div class="dl-r5">${[[-1, '−1°'], [-.1, '−0,1°'], [.1, '+0,1°'], [1, '+1°'], [0, '0']].map(x => tecla('da', x[1], false, ` data-d="${x[0]}"`)).join('')}</div></div></div>
    ${pb ? '' : `<input type="range" data-rg="t" min="-1" max="1" step="0.05" value="${tem}" hidden>`}
    ${sec(3, 'Girar')}
    <div class="dl-rf">${tecla('dr', '↺ 90°', false, ' data-d="-90"')}${tecla('dr', '↻ 90°', false, ' data-d="90"')}${tecla('dr', '180°', false, ' data-d="180"')}</div>
    ${sec(4, 'Proporção do corte')}
    <div class="dl-r3">${[['orig', 'Original'], ['rot', 'Invertida'], ['1:1', 'Quadrado']].map(x => tecla('r', x[1], rz === x[0], ` data-r="${x[0]}"`)).join('')}</div>
    ${sec(5, 'Corte', 'esc', DL_FMT.esc((c.scale || 1) * 100))}
    <div class="dl-tri">${dial('esc', 'Tamanho', 30, 100, Math.round((c.scale || 1) * 100), 1, DL_FMT.esc((c.scale || 1) * 100), '', { rx: 1, pad: 100 })}
      ${dial('ecx', 'Lado', 0, 100, Math.round((c.cx ?? .5) * 200) / 2, .5, DL_FMT.ecx((c.cx ?? .5) * 100), '', { rx: 1, pad: 50, desl: g.Ws - g.cw <= .5 })}
      ${dial('ecy', 'Altura', 0, 100, Math.round((c.cy ?? .5) * 200) / 2, .5, DL_FMT.ecy((c.cy ?? .5) * 100), '', { rx: 1, pad: 50, desl: g.Hs - g.ch <= .5 })}</div>
    ${sec(6, 'Guias')}
    <div class="dl-r3">${[[0, 'Nenhuma'], [3, 'Terços'], [8, 'Grade fina']].map(x => tecla('g', x[1], DL.guia === x[0], ` data-g="${x[0]}"`)).join('')}</div>
    ${sec(7, 'Original ◂ ▸ minha edição', 'cmp', DL_FMT.cmp(DL.cmp))}
    <div class="dl-tri">${dial('cmp', 'Cortina', 0, 100, DL.cmp, 1, DL_FMT.cmp(DL.cmp), '', { rx: 1, pad: 0 })}</div>
    <div class="dl-rf">${tecla('antes', 'Original', false)}${tecla('prop', 'Proposta do editor', false, meu.ang != null || meu.rot != null || meu.crop || meu.fx ? '' : ' disabled')}${tecla('zero', 'Sem ajuste', false)}</div>
    <div class="dl-rf dl-pe">${tecla('inc', 'Incluir', false, fl === 1 ? ' disabled' : '')}${tecla('tira', 'Tirar', false, fl === 0 ? ' disabled' : '')}${tecla('sangra', 'Sangra', sangra, B ? '' : ' disabled')}</div>
    <div class="dl-tc"><button class="dl-t" data-l="copia" title="⌘⇧C">Copiar</button><button class="dl-t" data-l="cola" title="⌘⇧V"${A.clip ? '' : ' disabled'}>Colar</button></div>
  </div>
  <h4>Receitas</h4><div class="rc">${pres.map(n => `<button data-l="pr" data-n="${esc(n)}">${esc(n)}</button>`).join('')}<button class="novo" data-l="prnova">+ Guardar esta como receita</button></div>`;
  if (foco) { const d = $(`[data-dk="${foco}"] .dl-d`, el); if (d) d.focus({ preventScroll: true }); }   // repintou: o botão que estava na mão continua na mão
  dlTela(f, el);
}

/* ---------- as teclas e as réguas novas: tudo passa por ajMuda (um desfazer por toque) ou pelo gesto do botão de girar ---------- */
const dlAng = x => Math.max(-20, Math.min(20, Math.round(x * 10) / 10));
function dlTecla(b) {
  const k = b.dataset.dl, f = A.F.get(A.foco); if (!f || b.disabled) return; const q = dlGeoDe(f), p = f.p, d = +b.dataset.d;
  if (k === 'pronto') return lupaRevelar();
  if (k === 'tem') { const inp = $('#l-painel [data-rg="t"]'); if (inp && dlPoe(inp, +b.dataset.t)) { dlFecha(); dialPainel(f); } return; }   // a tecla manda na régua da temperatura, como o botão de girar
  if (k === 'da') return ajMuda(a => { a.ang = d ? dlAng(q.ang + d) : 0; }, 'Endireitar');
  if (k === 'hor') return ajMuda(a => { a.ang = +f.ea; }, 'Horizonte pelo editor');
  if (k === 'niv') return dlNivel(!DL.nivel);
  if (k === 'dr') return ajMuda(a => { a.rot = ((q.rot + d) % 360 + 360) % 360; }, 'Giro de 90°');
  if (k === 'r') return ajMuda(a => { a.crop = Object.assign(dlCorte(q.crop), { ratio: b.dataset.r, cx: .5, cy: .5 }); }, 'Proporção do corte');
  if (k === 'g') { DL.guia = +b.dataset.g; try { localStorage.setItem('arq-guia', DL.guia); } catch (x) {} dlQuadro(f); return dialPainel(f); }
  if (k === 'prop') return ajMuda(a => { delete a.ang; delete a.rot; delete a.crop; a.fx = {}; }, 'Proposta do editor');
  if (k === 'zero') return ajMuda(a => { a.ang = 0; a.rot = 0; a.crop = dlCorte(); a.fx = {}; }, 'Sem ajuste');
  if (k === 'inc' || k === 'tira') { marcaFlag(k === 'inc' ? 1 : 0, [p]); return repinta(); }
  if (k === 'sangra') { const id = A.albumDe.get(p), B = id && A.E.albuns[id]; if (!B) return; faz('Sangra', ['albuns'], () => { const l = B.lay ||= {}; l[p] === 'bleed' ? delete l[p] : l[p] = 'bleed'; if (!Object.keys(l).length) delete B.lay; }, true); return lupaPinta(); }
}
(function dlLiga2() {
  const P = $('#l-painel'); if (!P) return;
  P.addEventListener('click', e => { const b = e.target.closest('[data-dl]'); if (b && b.dataset.dl !== 'antes') dlTecla(b); });
  document.addEventListener('input', e => {   // tons ou giro mexidos: a telinha acompanha
    const r = e.target.closest && e.target.closest('[data-rg]'); if (r) { dlCurva(); dlLedsLogo(); if (r.dataset.rg === 'ang') { const s = $('#l-painel [data-sv="ang"]'), v = $('#l-painel [data-v="ang"]'); if (s) s.textContent = dlF1(r.value) + '°'; if (v) v.textContent = dlAngT(+r.value); } }
    const x = e.target.closest && e.target.closest('[data-rx]'); if (!x) return;
    const k = x.dataset.rx, val = +x.value, f = A.F.get(A.foco), rot = $(`#l-painel [data-v="${k}"]`), sv = $(`#l-painel [data-sv="${k}"]`); if (rot) rot.textContent = DL_FMT[k](val); if (sv) sv.textContent = DL_FMT[k](val); if (!f) return;
    if (k === 'cmp') { DL.cmp = val; dlQuadro(f); return; }                                   // a cortina só compara: não é ajuste, não grava
    if (!LP.snap) LP.snap = structuredClone(A.E.aj);                                           // corte: o mesmo gesto das réguas do lupa.js (um desfazer ao soltar)
    const a = structuredClone(A.E.aj[f.p] || {}), c = dlCorte(dlGeoDe(f).crop); a.fx ||= {};
    k === 'esc' ? c.scale = val / 100 : k === 'ecx' ? c.cx = val / 100 : c.cy = val / 100; a.crop = c; ajPoe(f.p, a); lupaFoto();
    const g = dlGeo(f, dlGeoDe(f)), dx = $('#l-painel [data-dk="ecx"]'), dy = $('#l-painel [data-dk="ecy"]'); if (dx) dx.classList.toggle('desl', g.Ws - g.cw <= .5); if (dy) dy.classList.toggle('desl', g.Hs - g.ch <= .5);
  });
  /* a curva: puxar um dos três pontos (sombras, médios, altas), ±22 tons; dois cliques voltam à curva do editor */
  P.addEventListener('pointerdown', e => {
    const cu = e.target.closest && e.target.closest('.dl-lcd canvas'), f = A.F.get(A.foco), V = DL.cv; if (!cu || e.button || !f || !V) return;
    e.preventDefault(); cu.focus({ preventScroll: true }); try { cu.setPointerCapture(e.pointerId); } catch (x) {}
    const r = cu.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * V.CW, C = DL.ed && DL.ed.p === f.p ? DL.ed.C : null;
    const xs = DL_P.map(t => V.PAD + dlXi(C, t) / 255 * (V.CW - 2 * V.PAD)), i = xs.reduce((m, q, n) => Math.abs(q - x) < Math.abs(xs[m] - x) ? n : m, 0);
    const y0 = e.clientY, p0 = [...(ajDe(f).fx.p || [0, 0, 0])], lv = $('#l-painel .dl-lv'); let mexeu = false;
    const mv = ev => {
      const pt = [...p0]; pt[i] = Math.round(Math.max(-22, Math.min(22, p0[i] - (ev.clientY - y0) / r.height * 255)) * 10) / 10;
      if (!LP.snap) LP.snap = structuredClone(A.E.aj);
      const a = structuredClone(A.E.aj[f.p] || {}); a.fx ||= {}; a.fx.p = pt; ajPoe(f.p, a); mexeu = true;
      if (lv) lv.textContent = ['sombras', 'médios', 'altas'][i] + ' ' + (pt[i] > 0 ? '+' : '') + Math.round(pt[i]);
      lupaFoto(); dlCurva(); dlLedsLogo();
    };
    const up = () => { cu.removeEventListener('pointermove', mv); cu.removeEventListener('pointerup', up); cu.removeEventListener('pointercancel', up); if (mexeu) dlFecha(); };
    cu.addEventListener('pointermove', mv); cu.addEventListener('pointerup', up); cu.addEventListener('pointercancel', up);
  });
  P.addEventListener('dblclick', e => { if (e.target.closest('.dl-lcd canvas') && (ajDe(A.F.get(A.foco)).fx.p)) ajMuda(a => { delete a.fx.p; }, 'Curva de volta à do editor'); });
  /* teclas do painel aberto: N nível, [ e ] endireitam (Shift: 1°); com o nível na foto, Enter nivela e Esc guarda */
  document.addEventListener('keydown', e => {
    if (A.visao !== 'lupa' || !LP.revelar || e.metaKey || e.ctrlKey || e.altKey || (e.target.closest && e.target.closest('input:not([type=range]),textarea,select'))) return;
    const k = e.key, f = A.F.get(A.foco); if (!f) return; let meu = true;
    if (k === 'n' || k === 'N') dlNivel(!DL.nivel);
    else if (k === '[' || k === ']' || k === '{' || k === '}') { const d = (k === ']' || k === '}' ? 1 : -1) * (e.shiftKey ? 1 : .1), g = dlGeoDe(f).ang; ajMuda(a => { a.ang = dlAng(g + d); }, 'Endireitar'); }
    else if (DL.nivel && k === 'Enter') dlNivAplica();
    else if (DL.nivel && k === 'Escape') dlNivel(false);
    else meu = false;
    if (meu) { e.preventDefault(); e.stopPropagation(); }
  }, true);
})();

/* ---------- nível de bolha com transferidor (do app antigo) ----------
   Convenção: ang > 0 = lado direito mais baixo; a tela gira a foto em (rot − ang).
   O nível descendo para a direita na tela (a > 0) pede ang + a. Perto da vertical, lê prumo. */
function dlNivDesvio(a) { const f = ((a + 90) % 180 + 180) % 180 - 90; return Math.abs(f) <= 45 ? { d: f, tipo: 'horizonte' } : { d: f - 90 * Math.sign(f), tipo: 'prumo' }; }
function dlNivel(on) {
  DL.nivel = !!on; DL.nv = null; const lupa = $('#lupa'), palco = $('#l-palco'), b = $('#l-painel [data-dl="niv"]'); if (b) b.classList.toggle('on', DL.nivel);
  if (lupa) lupa.classList.toggle('dl-nivel', DL.nivel); const velho = $('#dl-nvl'); if (velho) velho.remove();
  if (!DL.nivel || !palco) return;
  const r = palco.getBoundingClientRect(); if (!DL.lv || DL.lv.x > r.width || DL.lv.y > r.height) DL.lv = { x: r.width / 2, y: r.height / 2, a: 0, len: Math.min(420, r.width * .42) };
  dlNivPinta();
}
function dlNivPinta() {
  const palco = $('#l-palco'); let cam = $('#dl-nvl'); if (!palco) return;
  if (!cam) {
    palco.parentNode.insertAdjacentHTML('beforeend', `<div id="dl-nvl"><div class="dl-lvl"><svg class="lvt"></svg>
      <div class="lvb"><i class="lvh" data-h="-1"></i><div class="lvv"><b class="lvbb"></b></div><i class="lvh" data-h="1"></i></div>
      <div class="lvr"><span class="lvn"></span><button class="lvbtn ok" data-lv="ok"><i></i>Nivelar</button><button class="lvbtn" data-lv="zero" aria-label="Deitar o nível de novo">↺</button><button class="lvbtn" data-lv="x" aria-label="Guardar o nível">×</button></div></div></div>`);
    cam = $('#dl-nvl');
    cam.addEventListener('click', e => { const b = e.target.closest('[data-lv]'); if (!b) return; e.stopPropagation(); if (b.dataset.lv === 'ok') dlNivAplica(); else if (b.dataset.lv === 'zero') { DL.lv.a = dlNivDesvio(DL.lv.a).tipo === 'prumo' ? 90 : 0; dlNivPinta(); } else dlNivel(false); });
    cam.addEventListener('wheel', e => { if (!e.target.closest('.dl-lvl')) return; e.preventDefault(); DL.lv.a += (e.deltaY > 0 ? 1 : -1) * (e.shiftKey ? 1 : .1); dlNivPinta(); }, { passive: false });
  }
  cam.style.cssText = `left:${palco.offsetLeft}px;top:${palco.offsetTop}px;width:${palco.offsetWidth}px;height:${palco.offsetHeight}px`;
  const el = $('.dl-lvl', cam), L = DL.lv, dv = dlNivDesvio(L.a), R = L.len / 2 + 12, rad = Math.PI / 180, f = A.F.get(A.foco);
  el.style.left = L.x + 'px'; el.style.top = L.y + 'px';
  const bar = $('.lvb', el); bar.style.width = L.len + 'px'; bar.style.transform = `translate(-50%,-50%) rotate(${L.a}deg)`;
  const bb = $('.lvbb', el), ok = Math.abs(dv.d) < .05; bb.style.transform = `translateX(${Math.max(-17, Math.min(17, -dv.d * 4)).toFixed(1)}px)`; bb.classList.toggle('ok', ok);
  const base = (L.a - dv.d) * rad; let t = '';   // escalas nas duas pontas, no eixo verdadeiro
  [0, Math.PI].forEach(o => {
    for (let g = -20; g <= 20; g++) {
      const An = base + o + g * rad, c = Math.cos(An), s = Math.sin(An), k = g % 5 ? 4 : g % 10 ? 7 : 10;
      t += `<line x1="${(R * c).toFixed(1)}" y1="${(R * s).toFixed(1)}" x2="${((R + k) * c).toFixed(1)}" y2="${((R + k) * s).toFixed(1)}"${g % 5 ? '' : ' class="m"'}/>`;
      if (g % 10 === 0) t += `<text x="${((R + 19) * c).toFixed(1)}" y="${((R + 19) * s + 3).toFixed(1)}">${Math.abs(g)}</text>`;
    }
    const An = L.a * rad + o; t += `<line class="ag" x1="${((R - 8) * Math.cos(An)).toFixed(1)}" y1="${((R - 8) * Math.sin(An)).toFixed(1)}" x2="${((R + 12) * Math.cos(An)).toFixed(1)}" y2="${((R + 12) * Math.sin(An)).toFixed(1)}"/>`;
  });
  const sv = $('.lvt', el), W = 2 * R + 80; sv.setAttribute('viewBox', `${-W / 2} ${-W / 2} ${W} ${W}`); sv.style.width = sv.style.height = W + 'px'; sv.innerHTML = t;
  const novo = dlAng((f ? dlGeoDe(f).ang : 0) + dv.d);
  $('.lvn', el).innerHTML = `<b>${dv.d > 0 ? '+' : dv.d < 0 ? '−' : ''}${dlF1(Math.abs(dv.d))}°</b><small>${dv.tipo} · foto em ${dlF1(novo)}°</small>`;
  const rr = $('.lvr', el), pw = rr.offsetWidth, ph = rr.offsetHeight, cw = cam.clientWidth, ch = cam.clientHeight; let py = R * .36 + 22; rr.classList.toggle('nivelado', ok);
  if (L.y + py + ph > ch - 6) py = L.y - R * .36 - 22 - ph >= 6 ? -R * .36 - 22 - ph : ch - 6 - ph - L.y;   // a plaqueta não sai do palco: passa para cima do nível, ou encosta na borda
  const px = pw + 12 <= cw ? Math.max(pw / 2 + 6, Math.min(cw - pw / 2 - 6, L.x)) - L.x : cw / 2 - L.x;
  rr.style.top = py.toFixed(0) + 'px'; rr.style.left = px.toFixed(0) + 'px';
}
function dlNivAplica() {
  const dv = dlNivDesvio(DL.lv.a), f = A.F.get(A.foco); if (!f) return; if (Math.abs(dv.d) < .05) return aviso('No nível');
  const g = dlGeoDe(f).ang, novo = dlAng(g + dv.d); ajMuda(a => { a.ang = novo; }, 'Nivelado pelo ' + dv.tipo);
  DL.lv.a = dv.tipo === 'horizonte' ? 0 : 90; dlNivPinta(); aviso(`Nivelado · ${dv.tipo} · ${dlF1(novo)}°`, true);
}
(function dlNivLiga() {
  const M = $('.l-meio'); if (!M) return;
  const xy = e => { const r = $('#l-palco').getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, w: r.width }; };
  document.addEventListener('dragstart', e => { if (DL.nivel && e.target.closest && e.target.closest('#l-palco,#dl-nvl')) { e.preventDefault(); e.stopPropagation(); } }, true);   // com o nível na foto, arrastar risca o nível; a foto não sai para outro lote
  M.addEventListener('pointerdown', e => {
    if (!DL.nivel || e.button || e.target.closest('.lvbtn') || !e.target.closest('#l-palco,.dl-lvl')) return;
    e.preventDefault(); const { x, y } = xy(e), L = DL.lv, h = e.target.closest('.lvh');
    DL.nv = h ? { modo: 'ponta', lado: +h.dataset.h } : e.target.closest('.lvb') ? { modo: 'mover', dx: L.x - x, dy: L.y - y } : { modo: 'riscar', x, y };
    try { M.setPointerCapture(e.pointerId); } catch (z) {}
  });
  M.addEventListener('pointermove', e => {
    const v = DL.nv; if (!v) return; const { x, y, w } = xy(e), L = DL.lv;
    if (v.modo === 'mover') { L.x = x + v.dx; L.y = y + v.dy; }
    else if (v.modo === 'ponta') { const dx = (x - L.x) * v.lado, dy = (y - L.y) * v.lado; L.a = Math.atan2(dy, dx) * 180 / Math.PI; L.len = Math.max(140, Math.min(w * .9, 2 * Math.hypot(dx, dy))); }
    else { const dx = x - v.x, dy = y - v.y, n = Math.hypot(dx, dy); if (n < 24) return; L.a = (dx < 0 ? Math.atan2(-dy, -dx) : Math.atan2(dy, dx)) * 180 / Math.PI; L.x = (x + v.x) / 2; L.y = (y + v.y) / 2; L.len = Math.max(140, Math.min(w * .9, n)); }
    dlNivPinta();
  });
  const fim = e => { const v = DL.nv; DL.nv = null; if (v && v.modo === 'riscar') { const { x, y } = xy(e); if (Math.hypot(x - v.x, y - v.y) < 24) { DL.lv.x = x; DL.lv.y = y; dlNivPinta(); } } };
  M.addEventListener('pointerup', fim); M.addEventListener('pointercancel', fim);
  window.addEventListener('resize', () => { const f = A.F && A.F.get(A.foco); if (A.visao === 'lupa' && f) dlFantasma(f); if (DL.nivel) dlNivPinta(); });
  const lupa = $('#lupa'); if (lupa && window.MutationObserver) new MutationObserver(() => { if (lupa.hidden && (DL.nivel || DL.lv)) { dlNivel(false); DL.lv = null; } }).observe(lupa, { attributes: true, attributeFilter: ['hidden'] });   // fechou a foto: o nível volta para o estojo, como no app antigo
})();

/* ---------- a miniatura da grade com o ajuste ----------
   Só as fotos que têm ajuste pagam: o giro é CSS (igual à lupa); os tons (fx) passam pela mesma ajPixels
   num canvas do tamanho da miniatura, uma foto por vez, com o resultado guardado por foto + versão + ajuste. */
const DM = { c: new Map(), q: [], vai: false, max: 400 };
function dialMini(f, t, iw, ih) {   // chamado por celula(): devolve '' para a foto sem ajuste
  const a = ajDe(f), v = a.v, u = url(f, true), fx = Object.keys(a.fx).length ? a.fx : null, ang = a.ang, q = dlGeoDe(f), quadro = q.rot || q.crop;   // o giro proposto pelo editor também gira a miniatura
  if (!ang && !fx && !quadro) return '';
  let est = ang ? ajGiro(f, ang) : '';
  if (quadro) { const g = dlGeo(f, q), m = t * .76; iw = Math.round(g.R >= 1 ? m : m * g.R); ih = Math.round(g.R >= 1 ? m / g.R : m); est = g.img; }   // giro de 90 ou corte: a janela toma a proporção do corte, como na lupa
  let src = u, k = '';
  if (fx) { k = f.p + '|' + v + '|' + JSON.stringify(fx); const c = DM.c.get(k); if (c && c.url) { src = c.url; DM.c.delete(k); DM.c.set(k, c); } else dmPede(k, f, a.pb, fx, u); }
  return `<span class="dl-jan" style="left:${Math.round((t - iw) / 2)}px;top:${Math.round((t - ih) / 2)}px;width:${iw}px;height:${ih}px"><img src="${src}"${k ? ` data-ajm="${esc(k)}"` : ''} draggable="false" alt=""${est ? ` style="${est}"` : ''}></span>`;
}
function dmPede(k, f, pb, fx, u) {
  if (DM.c.has(k)) return; DM.c.set(k, { url: null });
  DM.q.push({ k, ued: u, uor: `/mini/${encodeURIComponent(f.s)}/t/${encodeURIComponent(f.id)}`, fx: structuredClone(fx), pb });   // base do Efeito e do filtro: o original da câmera
  dmRoda();
}
const dmVaga = () => new Promise(ok => window.requestIdleCallback ? requestIdleCallback(ok, { timeout: 150 }) : setTimeout(ok, 16));
const dmPx = u => new Promise((ok, erro) => { const im = new Image(); im.onload = () => { const cv = document.createElement('canvas'); cv.width = im.naturalWidth; cv.height = im.naturalHeight; const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(im, 0, 0); ok({ w: cv.width, h: cv.height, d: cx.getImageData(0, 0, cv.width, cv.height).data }); }; im.onerror = erro; im.src = u; });
const dmImgs = k => $$('img[data-ajm]').filter(im => im.dataset.ajm === k);
async function dmRoda() {
  if (DM.vai) return; DM.vai = true;
  while (DM.q.length) {
    await dmVaga();                                   // espera a grade acabar de pintar e o navegador ter folga: a rolagem vem antes
    const j = DM.q.pop(); if (!j) break;              // a pedida por último é a que está na tela agora
    if (!dmImgs(j.k).length) { DM.c.delete(j.k); continue; }   // já rolou para fora: fica para quando voltar
    try {
      const usaOr = (j.pb && j.fx.f && AJF[j.fx.f]) || ajN(j.fx, 'e') < 1;
      const ed = await dmPx(j.ued), or = usaOr && j.uor !== j.ued ? await dmPx(j.uor).catch(() => null) : null;
      const px = ajPixels(ed.d, or && or.w === ed.w && or.h === ed.h ? or.d : ed.d, j.fx, j.pb);
      const cv = document.createElement('canvas'); cv.width = ed.w; cv.height = ed.h; cv.getContext('2d').putImageData(new ImageData(px, ed.w, ed.h), 0, 0);
      const bl = await new Promise(ok => cv.toBlob(ok, 'image/jpeg', .9)), ent = DM.c.get(j.k); if (!bl || !ent) throw 0;
      ent.url = URL.createObjectURL(bl); dmImgs(j.k).forEach(im => { im.src = ent.url; });
      if (DM.c.size > DM.max) for (const [kk, c] of DM.c) { if (DM.c.size <= DM.max - 80) break; if (kk !== j.k && c.url && !dmImgs(kk).length) { URL.revokeObjectURL(c.url); DM.c.delete(kk); } }
    } catch (x) { DM.c.set(j.k, { url: null, ruim: true }); }   // não deu (a miniatura não abriu): fica a do editor e não insisto a cada repintura
  }
  DM.vai = false;
}
