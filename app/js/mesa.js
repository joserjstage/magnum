/* J.R.J · Arquivo (v3) · mesa: a mesa de luz do álbum fechado, trazida do app antigo (app/mesa.js).
   O que está sobre o vidro é o álbum; a caixa à direita guarda as descartadas (folha de contato) e, à parte, as removidas.
   Cromos que se arrastam e giram, adesivos de começo e fim, notas soltas, capítulos. A ordem só muda quando se pede.
   Guardado no álbum: B.mesa = { p: {pid: [x, y, giro]}, n: [{k:'ini'|'fim'|'nota', x, y, r, t, c, p}] }
                      B.txt  = { sobre, fecho, lugar, equip, creditos, caps: {nome do capítulo: texto} }
   Regra dos adesivos: Começo é o texto de abertura (txt.sobre); Fim é o fecho (txt.fecho); a nota colada num cromo é a legenda da foto (n.p);
   o adesivo de capítulo é o próprio item {cap} de B.itens, preso ao cromo que abre o capítulo. */
'use strict';

const MS = { W: 150, PAS: 176, LIN: 196, CAP: 70, X0: 80, Y0: 90 };

/* ---------- contas puras (rodam também no Node: tests/test_v3_mesa.py) ---------- */
/* fileiras na ordem de leitura; o cromo que abre capítulo começa fileira nova, com vão em cima para o adesivo */
function mzGradePos(seq, abre, cols) {
  const p = {}; let c = 0, y = MS.Y0;
  const casa = () => [MS.X0 + (c + 1) * MS.PAS, y, 0];
  seq.forEach(id => {
    if (c === cols) { c = 0; y += MS.LIN; }
    if (abre.has(id)) { if (c) { c = 0; y += MS.LIN; } y += MS.CAP; }
    p[id] = casa(); c++;
  });
  if (c === cols) { c = 0; y += MS.LIN; }
  return { p, fim: casa(), ini: [MS.X0, seq.length ? p[seq[0]][1] : y, 0] };
}
/* a ordem que está na mesa: de cima para baixo, da esquerda para a direita (fileira = alturas parecidas) */
function mzOrdemDaMesa(seq, p) {
  const ids = seq.filter(id => p[id]).sort((a, b) => p[a][1] - p[b][1]), filas = [];
  ids.forEach(id => { const y = p[id][1], f = filas.find(f => Math.abs(f.y - y) < MS.PAS * .5); if (f) { f.ids.push(id); f.y = (f.y * (f.ids.length - 1) + y) / f.ids.length; } else filas.push({ y, ids: [id] }); });
  return filas.sort((a, b) => a.y - b.y).flatMap(f => f.ids.sort((a, b) => p[a][0] - p[b][0])).concat(seq.filter(id => !p[id]));
}
/* reescreve os itens na ordem nova: o capítulo segue preso ao cromo que ele abria; a foto fora da sequência segue atrás da que vinha antes dela */
function mzReitens(itens, nova, ehSeq) {
  const antes = new Map(), depois = new Map(), soltoI = []; let caps = [], ult = null;
  for (const x of itens) {
    if (typeof x !== 'string') caps.push(x);
    else if (ehSeq(x)) { if (caps.length) { antes.set(x, caps); caps = []; } ult = x; }
    else if (ult) depois.has(ult) ? depois.get(ult).push(x) : depois.set(ult, [x]);
    else soltoI.push(x);
  }
  const R = [...soltoI];
  for (const p of nova) R.push(...(antes.get(p) || []), p, ...(depois.get(p) || []));
  return R.concat(caps);
}
/* quem chegou depois (ou nunca teve lugar) entra ao lado do anterior na ordem; sem vaga, na primeira casa livre das fileiras de baixo */
function mzCompleta(seq, p, cols) {
  const perto = (a, b) => Math.abs(a[0] - b[0]) < 40 && Math.abs(a[1] - b[1]) < 40, oc = () => Object.values(p);
  const ys = oc().map(q => q[1]), base = ys.length ? Math.max(...ys) + MS.LIN : MS.Y0;
  seq.forEach((id, i) => {
    if (p[id]) return;
    const ant = seq.slice(0, i).reverse().find(x => p[x]), c = ant && [p[ant][0] + MS.PAS, p[ant][1], 0];
    if (c && !oc().some(q => perto(c, q))) { p[id] = c; return; }
    let k = 0, s; do { s = [MS.X0 + (k % cols + 1) * MS.PAS, base + Math.floor(k / cols) * MS.LIN, 0]; k++; } while (oc().some(q => perto(s, q)));
    p[id] = s;
  });
  return p;
}
if (typeof module !== 'undefined' && module.exports) module.exports = { MS, mzGradePos, mzOrdemDaMesa, mzReitens, mzCompleta };

/* ---------- a mesa ---------- */
if (typeof document !== 'undefined') {

const MZ = { on: localStorage.getItem('arq-alb') !== 'grade', id: null, V: { x: 0, y: 0, z: .9 }, M: null, luz: true, lupa: false, lM: 1, ficha: false, bw: '', bk: '', g: null };
const MZ_COR = ['', 'c1', 'c2', 'c3'];   // amarelo (o de sempre), salmão, verde, azul
const MZ_ROM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX'];
const mzB = () => A.fonte.tipo === 'album' ? A.E.albuns[A.fonte.id] : null;
const mzEhSeq = p => A.F.has(p) && A.E.flag[p] !== 0 && A.E.flag[p] !== 2;
const mzSeq = B => B.itens.filter(x => typeof x === 'string' && mzEhSeq(x));
const mzLiga = () => MZ.on && fechado() && !GR.mesa && !(typeof ordemLiga === 'function' && ordemLiga());
const mzNum = f => String(f.id).replace(/\.\w+$/, '').slice(-4);
function mzCaps(B) {   // os capítulos na ordem: índice em itens, nome e o cromo que abre
  const R = []; let pend = [];
  B.itens.forEach((x, i) => { if (typeof x !== 'string') { const c = { i, t: String(x.cap ?? ''), ini: null }; R.push(c); pend.push(c); } else if (mzEhSeq(x) && pend.length) { pend.forEach(c => c.ini = x); pend = []; } });
  return R;
}
const mzAbre = B => new Set(mzCaps(B).map(c => c.ini).filter(Boolean));
function mzCols(n) {   // colunas que cabem legíveis na largura do vidro; álbum pequeno usa menos, para os cromos ficarem grandes
  const v = $('#mzv'), w = v && v.clientWidth ? v.clientWidth : 1000, h = v && v.clientHeight ? v.clientHeight : 700, max = Math.max(4, Math.min(16, Math.floor((w / .47 - 330) / MS.PAS)));
  return n == null ? max : Math.min(max, Math.max(3, Math.ceil(Math.sqrt((n + 2) * (w / h) * MS.LIN / MS.PAS))));
}

/* o que está na mesa agora: o guardado no álbum, completado com quem ainda não tem lugar. Só vai para o estado no primeiro gesto. */
function mzModelo(B) {
  const m = structuredClone(B.mesa || {}), seq = mzSeq(B), S = new Set(seq), cols = mzCols(seq.length); m.p ||= {}; m.n ||= [];
  Object.keys(m.p).forEach(id => { if (!S.has(id)) delete m.p[id]; });
  const G = mzGradePos(seq, mzAbre(B), cols), vazio = !seq.some(id => m.p[id]);
  if (vazio) m.p = G.p; else mzCompleta(seq, m.p, cols);
  m.n.forEach(n => { if (n.p && !S.has(n.p)) delete n.p; });
  if (!m.n.some(n => n.k === 'ini')) m.n.push({ k: 'ini', x: G.ini[0] - 90, y: G.ini[1] - 75, r: -3 });
  if (!m.n.some(n => n.k === 'fim')) { let f = G.fim; if (!vazio) { const u = seq.length && m.p[seq[seq.length - 1]]; f = u ? [u[0] + MS.PAS, u[1]] : f; } m.n.push({ k: 'fim', x: f[0] - 75, y: f[1] - 75, r: 2.5 }); }
  return m;
}
const mzTxt = B => (B.txt ||= {});
function mzTxtPoe(B, k, v) { const t = mzTxt(B); v = String(v || '').trim(); if (v) t[k] = v; else delete t[k]; if (!Object.keys(t).length) delete B.txt; }
/* toda mudança: uma entrada no desfazer, e a mesa inteira (com os lugares calculados) passa a morar no álbum */
function mzGrava(rot, fn, partes) {
  return faz(rot, partes || ['albuns'], () => { const B = mzB(); if (!B) return false; if (fn && fn(B) === false) return false; B.mesa = { p: MZ.M.p, n: MZ.M.n }; }, true);
}

/* ---------- desenhar ---------- */
function mzJanela(f, lado, curto) { const R = (f.w || 3) / (f.h || 2), w = R >= 1 ? Math.min(lado, curto * R) : Math.min(curto, lado * R); return [w, w / R]; }
function mzFoto(f, w, h) {   // a miniatura do v3, com o ajuste por cima quando há (dials.js)
  const aj = typeof dialMini === 'function' ? dialMini(f, w, w, h) : '';
  return `<img src="${url(f, true)}" loading="lazy" draggable="false" alt="">${aj}`;
}
function mzCromo(B, f, pos, ano) {
  const [x, y, r] = MZ.M.p[f.p], [w, h] = mzJanela(f, 114, 78);
  return `<div class="mz-cr" data-id="${esc(f.p)}" style="transform:translate(${x - MS.W / 2}px,${y - MS.W / 2}px) rotate(${r || 0}deg)"><span class="mz-cr-t">${esc(CONF.nome)}${ano ? ' · ' + esc(ano) : ''}</span><div class="mz-jan" style="width:${w.toFixed(1)}px;height:${h.toFixed(1)}px">${mzFoto(f, w, h)}</div><span class="mz-cr-n">${esc(mzNum(f))}</span><span class="mz-cr-o">${pos}</span>${pos === 1 ? '<span class="mz-cr-ab">abre</span>' : ''}${(g => g ? `<span class="mz-cr-pg c${g.k % 4}">${g.i + 1}/${g.P.fotos.length}</span>` : '')(MZ.PG && MZ.PG.get(f.p))}<i class="mz-giro"></i></div>`;
}
function mzNota(B, n, i) {
  const t = n.k === 'ini' ? (B.txt || {}).sobre : n.k === 'fim' ? (B.txt || {}).fecho : n.t, col = n.k === 'nota' && n.p;
  const rot = n.k === 'ini' ? 'Começo' : n.k === 'fim' ? 'Fim' : col ? 'Legenda' : 'Nota';
  return `<div class="mz-ad mz-ad-${n.k}${col ? ' col' : ''}${n.c ? ' ' + MZ_COR[n.c] : ''}" data-n="${i}" style="transform:translate(${n.x}px,${n.y}px) rotate(${n.r || 0}deg)"><i class="mz-fita"></i><span class="mz-ad-r">${rot}</span><div class="mz-ad-t" contenteditable="plaintext-only" spellcheck="false"${n.k === 'ini' ? ' data-ph="Como o álbum começa"' : n.k === 'fim' ? ' data-ph="A frase que fecha"' : ''}>${esc(t || '')}</div>${n.k === 'nota' ? `<span class="mz-ad-c">${MZ_COR.map((c, k) => `<button class="${c || 'c0'}" data-cor="${k}" aria-label="Cor ${k + 1}"></button>`).join('')}</span><button class="mz-ad-x" aria-label="Tirar">×</button>` : ''}<i class="mz-giro"></i></div>`;
}
function mzCapNota(B, c, k, pilha) {   // o título à mão em cima do cromo que abre o capítulo ("I · Dia"); o texto do capítulo logo embaixo do título
  const q = c.ini && MZ.M.p[c.ini], f = MZ.M.n.find(n => n.k === 'fim'), x = q ? q[0] - MS.W / 2 : f.x, y = (q ? q[1] - MS.W / 2 : f.y) - 4 - pilha * 26;
  return `<div class="mz-ad mz-ad-cap" data-cap="${c.i}" style="transform:translate(${x}px,${y}px) translateY(-100%) rotate(-2deg)"><div class="mz-cap-l"><span class="mz-ad-r">${MZ_ROM[k] || k + 1} ·</span><div class="mz-ad-t" data-f="t" contenteditable="plaintext-only" spellcheck="false">${esc(c.t)}</div><button class="mz-ad-x" aria-label="Tirar">×</button></div><div class="mz-ad-s" data-f="s" contenteditable="plaintext-only" spellcheck="false">${esc(((B.txt || {}).caps || {})[c.t] || '')}</div></div>`;
}
function mzMundoHtml(B) {
  const seq = mzSeq(B), ano = /^\d{4}$/.test(B.ano) ? B.ano : '', vis = new Map();
  return MZ.M.n.map((n, i) => n.p ? '' : mzNota(B, n, i)).join('')
    + seq.map((p, k) => mzCromo(B, A.F.get(p), k + 1, ano)).join('')
    + MZ.M.n.map((n, i) => n.p ? mzNota(B, n, i) : '').join('')
    + mzCaps(B).map((c, k) => { const j = vis.get(c.ini) || 0; vis.set(c.ini, j + 1); return mzCapNota(B, c, k, j); }).join('');
}
function mzCaixaHtml(B) {
  const ano = /^\d{4}$/.test(B.ano) ? B.ano : '', L = B.itens.filter(x => typeof x === 'string' && A.F.has(x)), d = L.filter(p => A.E.flag[p] === 0), r = L.filter(p => A.E.flag[p] === 2);
  const k = p => { const f = A.F.get(p), [w, h] = mzJanela(f, 74, 50); return `<button class="mz-k" data-id="${esc(p)}"><i class="mz-k-t">${esc(CONF.nome)}${ano ? ' · ' + esc(ano) : ''}</i><div class="mz-k-j" style="width:${w.toFixed(1)}%;aspect-ratio:${(w / h).toFixed(4)}">${mzFoto(f, w, h)}</div><span>${esc(mzNum(f))}</span></button>`; };
  return `<div class="mz-cxg">${d.map(k).join('')}</div>${r.length ? `<div class="mz-cxr"><b>Removidas</b><i>${r.length}</i></div><div class="mz-cxg rem">${r.map(k).join('')}</div>` : ''}`;
}
const MZ_FER = [
  ['nota', 'Adesivo', 'Adesivo (N)', '<path d="M5 4h14v11l-5 5H5z"/><path d="M14 20v-5h5"/>'],
  ['cap', 'Capítulo', 'Capítulo no cromo (C)', '<path d="M6 3h12v18l-6-4-6 4z"/>'],
  ['pag', 'Página', 'Juntar os cromos numa página (M)', '<rect x="3" y="5" width="18" height="14"/><path d="M13 5v14M13 12h8"/>'],
  ['arruma', 'Arrumar', 'Em fileiras', '<rect x="4" y="4" width="6" height="6"/><rect x="14" y="4" width="6" height="6"/><rect x="4" y="14" width="6" height="6"/><rect x="14" y="14" width="6" height="6"/>'],
  ['ordem', 'Ordenar', 'Ordenar o álbum pela mesa', '<path d="M4 6h10M4 12h10M4 18h10"/><path d="M18 5v14m-3-3 3 3 3-3"/>'],
  ['mag', 'Contato', 'Contato', '<path d="M4 7h16M4 12h10M4 17h6"/><path d="m16 15 2 2 4-4"/>'],
  ['mord', 'Ordem', 'Ordem (O)', '<path d="M4 6h8M4 12h11M4 18h14"/><path d="M19 4v7m-2.5-2.5L19 11l2.5-2.5"/>'],
  ['tnd', 'Triagem', 'Triagem (T)', '<rect x="6" y="3" width="12" height="16" rx="1.5"/><path d="M2 11l2-2m-2 2 2 2M22 11l-2-2m2 2-2 2"/>'],
  ['ia', 'Horizonte', 'Horizonte', '<path d="M3 15h18"/><path d="M5 9l14 3"/><circle cx="12" cy="6" r="1.5"/>'],
  ['lupa', 'Lupa', 'Lupa (L)', '<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>'],
  ['luz', 'Luz', 'Luz do vidro', '<circle cx="12" cy="10" r="5"/><path d="M10 18h4M10.5 21h3"/>'],
  ['ficha', 'Ficha', 'Ficha do álbum', '<rect x="5" y="3" width="14" height="18" rx="1"/><path d="M8 8h8M8 12h8M8 16h5"/>'],
];
function mzCasco() {
  return `<div class="mz" id="mz">
  <div class="mz-faixa" id="mzf"></div>
  <aside class="mz-caixa" aria-label="Ferramentas">${MZ_FER.map(([f, r, t, d]) => `<button class="mz-fer" data-f="${f}" title="${t}"><svg viewBox="0 0 24 24">${d}</svg><span>${r}</span></button>`).join('')}<span class="mz-sp"></span><button class="mz-fer" data-f="desfaz" title="Desfazer (⌘Z)"><svg viewBox="0 0 24 24"><path d="M9 7 4 12l5 5"/><path d="M4 12h10a5 5 0 0 1 0 10h-3"/></svg><span>Desfazer</span></button></aside>
  <div class="mz-vidro" id="mzv"><div class="mz-gt mz-vgt te"><b><i>01</i>Mesa</b><span class="zbar"><span class="zb-pm"><button data-f="zm" title="Menor">−</button><button data-f="zp" title="Maior">+</button></span><button class="zb-enq" data-f="ver" title="Enquadrar (F)">Enquadrar</button></span><span class="te-sp"></span><span class="te-lcd" id="mzvn"></span></div><div class="mz-mundo" id="mzw"></div><button class="lp-obj" id="mzlp" title="Lupa (L)" aria-label="Lupa"><svg viewBox="0 0 96 96"><circle cx="48" cy="48" r="45" fill="#1d1b18"/><circle cx="48" cy="48" r="41" fill="none" stroke="#4a463f" stroke-width="1.5"/><circle cx="48" cy="48" r="35" fill="rgba(255,255,255,.16)" stroke="#8d8676" stroke-width="2"/><circle cx="48" cy="48" r="31" fill="none" stroke="#b9b3a4" stroke-width="1"/><path d="M27 41a22 22 0 0 1 15-15" fill="none" stroke="rgba(255,255,255,.75)" stroke-width="3" stroke-linecap="round"/></svg></button><div class="mz-ficha" id="mzfi"></div></div>
  <aside class="mz-gaveta" aria-label="Caixa"><div class="mz-gt te"><b><i>02</i>Caixa</b><span class="te-sp"></span><span class="te-lcd" id="mzn"></span></div><div class="mz-cx" id="mzk"></div><div class="mz-ins" id="mzi"></div></aside>
  <footer class="mz-est" id="mze"></footer>
  <div class="mz-lupa" id="mzl"><div class="lz" id="mzlz"></div></div>
</div>`;
}
function mzPinta() {
  const B = mzB(); if (!B) return;
  const g = $('#grade'), ps = $('#pista'); mzTextoJa();
  document.body.classList.add('mz-on'); ps.style.height = ''; g.scrollTop = 0;
  let novo = MZ.id !== A.fonte.id;
  if (!$('#mz')) { ps.innerHTML = mzCasco(); MZ.bw = MZ.bk = ''; novo = true; }
  if (novo) { MZ.id = A.fonte.id; MZ.ficha = false; MZ.g = null; }
  MZ.M = mzModelo(B); MZ.PG = typeof pagMapa === 'function' ? pagMapa(B) : null;
  const hw = mzMundoHtml(B), hk = mzCaixaHtml(B);
  if (hw !== MZ.bw) { $('#mzw').innerHTML = hw; MZ.bw = hw; }
  if (hk !== MZ.bk) { $('#mzk').innerHTML = hk; MZ.bk = hk; }
  const c = A.cont || {}; $('#mzn').textContent = `${c.desc || 0} · folha de contato`;
  const fx = `<button class="mz-aba on">${esc(B.nome || 'Álbum')} <small>${mzSeq(B).length}</small></button>`; if ($('#mzf').innerHTML !== fx) $('#mzf').innerHTML = fx;
  $('#mz').classList.toggle('apagada', !MZ.luz); $('#mz .mz-fer[data-f="lupa"]').classList.toggle('on', MZ.lupa); $('#mzlp').classList.toggle('mao', MZ.lupa);
  mzSel(); mzFicha(MZ.ficha);
  if (novo && !mzLembra()) mzEnq(); else mzVista();
}
function mzSel() {   // a seleção é a do app (A.sel, A.foco): as teclas e o botão direito do v3 valem aqui
  $$('#mz .mz-cr,#mz .mz-k').forEach(el => el.classList.toggle('sel', A.sel.has(el.dataset.id)));
  mzInsp();
}
function mzInsp() {
  const el = $('#mzi'), B = mzB(); if (!el || !B) return;
  const ids = [...A.sel].filter(p => B.itens.includes(p)), seq = mzSeq(B);
  if (!ids.length) { el.innerHTML = ''; return; }
  const dentro = ids.filter(mzEhSeq), um = ids.length === 1 ? A.F.get(ids[0]) : null, pos = um ? seq.indexOf(um.p) : -1, cap = um && mzCaps(B).some(c => c.ini === um.p);
  const pgI = typeof pagInsp === 'function' ? pagInsp(B, ids) : ['', ''];
  el.innerHTML = `<div class="mz-gt"><b>${um ? 'nº ' + esc(mzNum(um)) : ids.length + ' cromos'}</b><span>${um ? (pos >= 0 ? 'casa ' + (pos + 1) : A.E.flag[um.p] === 2 ? 'removida' : 'folha de contato') : ''}</span></div>
    <div class="mz-row0">${um ? '<button class="mz-bt" data-i="rev">Revelar</button>' : ''}${um && pos > 0 ? '<button class="mz-bt" data-i="ab">Abre</button>' : ''}${um && pos >= 0 ? `<button class="mz-bt${cap ? ' on' : ''}" data-i="cap">Capítulo</button>` : ''}${dentro.length ? '<button class="mz-bt" data-i="sai">Tirar</button>' : ''}${ids.length > dentro.length ? '<button class="mz-bt" data-i="entra">Devolver</button>' : ''}${pgI[0]}</div>${pgI[1]}`;
}
function mzVista(mexeu) {
  const V = MZ.V, w = $('#mzw'), B = mzB(); if (!w) return;
  w.style.transform = `translate(${V.x}px,${V.y}px) scale(${V.z})`; $('#mzv').style.setProperty('--z', V.z);
  const c = A.cont || {}, e = $('#mze'); if (e && B) e.innerHTML = `<span><b>${mzSeq(B).length}</b> no álbum</span><span><b>${(c.desc || 0) + (c.rem || 0)}</b> na caixa</span><span>zoom <b>${Math.round(V.z * 100)}%</b></span>`;
  if (mexeu) { clearTimeout(mzVista.t); mzVista.t = setTimeout(mzGuarda, 400); }
}
function mzGuarda() {   // a vista e a luz ficam neste navegador, por álbum: passear pela mesa não é mudança do álbum
  if (!MZ.id) return; let m = {}; try { m = JSON.parse(localStorage.getItem('arq-mz') || '{}'); } catch (e) {}
  const V = MZ.V; m[MZ.id] = [Math.round(V.x), Math.round(V.y), Math.round(V.z * 1000) / 1000, MZ.luz ? 1 : 0];
  const ks = Object.keys(m); if (ks.length > 80) delete m[ks[0]];
  localStorage.setItem('arq-mz', JSON.stringify(m));
}
function mzLembra() {
  let g = null; try { g = JSON.parse(localStorage.getItem('arq-mz') || '{}')[MZ.id]; } catch (e) {}
  MZ.luz = !g || g[3] !== 0; $('#mz').classList.toggle('apagada', !MZ.luz);
  if (!(g && g[2] > 0)) return false;
  MZ.V = { x: +g[0] || 0, y: +g[1] || 0, z: g[2] }; mzVista(); return true;
}
function mzEnq() {   // enquadra a mesa inteira; álbum grande demais para caber legível fica na largura, começando do alto
  const m = MZ.M, pts = [...Object.values(m.p), ...m.n.map(n => [n.x + 85, n.y + 75])]; if (!pts.length) return;
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), v = $('#mzv'), W = v.clientWidth, H = v.clientHeight;
  const x0 = Math.min(...xs) - 120, x1 = Math.max(...xs) + 120, y0 = Math.min(...ys) - 150, y1 = Math.max(...ys) + 120;
  let z = Math.min(1.6, W / (x1 - x0), (H - 40) / (y1 - y0)), y = 40 + (H - 40 - (y1 - y0) * z) / 2 - y0 * z;
  if (z < .42) { z = Math.max(.25, Math.min(1.6, W / (x1 - x0))); y = 50 - y0 * z; }
  MZ.V = { z, x: (W - (x1 - x0) * z) / 2 - x0 * z, y }; mzVista(true);
}

/* ---------- ações ---------- */
function mzPoeSel(ids, foco) { A.sel = new Set(ids); A.foco = foco ?? ids[ids.length - 1] ?? null; A.ancora = A.foco; mzSel(); rodape(); }
function mzSai(ids) {   // do vidro para a caixa: descartada, vai só para a folha de contato
  ids = ids.filter(mzEhSeq); if (!ids.length) return;
  mzGrava(ids.length > 1 ? `${ids.length} cromos na caixa` : 'Cromo na caixa', () => { ids.forEach(p => { A.E.flag[p] = 0; delete MZ.M.p[p]; }); MZ.M.n.forEach(n => { if (n.p && ids.includes(n.p)) delete n.p; }); }, ['albuns', 'flag']);
  A.sel.clear(); A.foco = null; tudo(); aviso(ids.length > 1 ? `${ids.length} cromos na caixa` : 'Cromo na caixa', true);
}
function mzEntra(ids, x, y) {   // da caixa para o vidro: volta para a sequência, no lugar que tinha na ordem
  const B = mzB(); ids = ids.filter(p => B.itens.includes(p) && !mzEhSeq(p)); if (!ids.length) return;
  mzGrava(ids.length > 1 ? `${ids.length} cromos de volta ao álbum` : 'Cromo de volta ao álbum', () => { ids.forEach((p, k) => { delete A.E.flag[p]; if (x != null) MZ.M.p[p] = [x + k * 24, y + k * 24, +((Math.random() - .5) * 4).toFixed(2)]; }); if (x == null) mzCompleta(mzSeq(B), MZ.M.p, mzCols()); }, ['albuns', 'flag']);
  A.sel = new Set(ids); A.foco = ids[0]; A.ancora = ids[0]; tudo();
}
function mzOrdena() {
  const B = mzB(), seq = mzSeq(B), nova = mzOrdemDaMesa(seq, MZ.M.p);
  if (nova.join('\n') === seq.join('\n')) return aviso('A ordem já é a da mesa');
  mzGrava('Álbum na ordem da mesa', () => { B.itens = mzReitens(B.itens, nova, mzEhSeq); }); tudo(); aviso('Álbum na ordem da mesa', true);
}
function mzArruma() {
  const B = mzB(), seq = mzSeq(B), G = mzGradePos(seq, mzAbre(B), mzCols(seq.length)), ant = MZ.M.p;
  mzGrava('Mesa arrumada', () => {
    MZ.M.n.forEach(n => { if (n.p && ant[n.p] && G.p[n.p]) { n.x += G.p[n.p][0] - ant[n.p][0]; n.y += G.p[n.p][1] - ant[n.p][1]; } else if (n.k === 'ini') { n.x = G.ini[0] - 90; n.y = G.ini[1] - 75; } else if (n.k === 'fim') { n.x = G.fim[0] - 75; n.y = G.fim[1] - 75; } });
    MZ.M.p = G.p;
  });
  tudo(); mzEnq(); aviso('Mesa arrumada', true);
}
function mzNotaNova() {
  const v = $('#mzv'), V = MZ.V, k = MZ.M.n.filter(n => n.k === 'nota').length % 5;
  const n = { k: 'nota', x: Math.round((v.clientWidth / 2 - V.x) / V.z - 85 + k * 22), y: Math.round((v.clientHeight / 2 - V.y) / V.z - 75 + k * 22), r: +((Math.random() - .5) * 6).toFixed(2), t: '' };
  mzGrava('Adesivo', () => { MZ.M.n.push(n); }); tudo();
  const t = $$('#mzw .mz-ad-nota .mz-ad-t'); if (t.length) t[t.length - 1].focus();
}
function mzCapAlterna(p) {   // capítulo começa neste cromo (ou deixa de começar)
  const B = mzB(); if (!p || !mzEhSeq(p)) return aviso('Clique num cromo primeiro.');
  const tem = mzCaps(B).filter(c => c.ini === p);
  if (tem.length) { mzGrava('Capítulo tirado (as fotos ficam)', () => { tem.map(c => c.i).sort((a, b) => b - a).forEach(i => B.itens.splice(i, 1)); }); tudo(); return aviso('Capítulo tirado', true); }
  mzGrava('Capítulo', () => { B.itens.splice(B.itens.indexOf(p), 0, { cap: 'Capítulo' }); }); tudo();
  const i = B.itens.indexOf(p) - 1, t = $(`#mzw .mz-ad-cap[data-cap="${i}"] .mz-ad-t`); if (t) { t.focus(); getSelection().selectAllChildren(t); }
}
function mzAbreCom(p) {   // esta foto abre o álbum: passa para a casa 1 (na mesa ela não sai do lugar)
  const B = mzB(), seq = mzSeq(B); if (seq[0] === p) return;
  mzGrava('Esta abre o álbum', () => { B.itens = mzReitens(B.itens, [p, ...seq.filter(x => x !== p)], mzEhSeq); }); tudo(); aviso('Esta abre o álbum', true);
}
function mzZoom(f, cx, cy) { const v = $('#mzv'), z0 = MZ.V.z, z = Math.max(.2, Math.min(3, z0 * f)); cx ??= v.clientWidth / 2; cy ??= v.clientHeight / 2; MZ.V = { z, x: cx - (cx - MZ.V.x) * z / z0, y: cy - (cy - MZ.V.y) * z / z0 }; mzVista(true); }
function mzFer(f) {
  if (f === 'nota') mzNotaNova();
  else if (f === 'cap') mzCapAlterna(A.foco);
  else if (f === 'pag') pagAlterna();
  else if (f === 'arruma') mzArruma();
  else if (f === 'ordem') mzOrdena();
  else if (f === 'ver') mzEnq();
  else if (f === 'zm' || f === 'zp') mzZoom(f === 'zp' ? 1.25 : .8);
  else if (f === 'lupa') mzLupa(!MZ.lupa);
  else if (f === 'luz') { MZ.luz = !MZ.luz; $('#mz').classList.toggle('apagada', !MZ.luz); mzGuarda(); }
  else if (f === 'ficha') mzFicha(!MZ.ficha);
  else if (f === 'desfaz') desfaz();
  else if (f === 'mag') comando('magnum');
  else if (f === 'tnd') comando('tinder');
  else if (f === 'mord') { if (typeof ordemAlterna === 'function') ordemAlterna(); }
  else if (f === 'ia') mzHorizonte();
}
function mzHorizonte() {   // o giro que o editor propôs (foto.ea) passa a ser o do José, nos cromos selecionados; sem seleção, em todos
  const B = mzB(), seq = mzSeq(B), sel = seq.filter(p => A.sel.has(p)), ids = (sel.length ? sel : seq).filter(p => { const f = A.F.get(p), a = A.E.aj[p]; return +f.ea && !(a && a.ang != null && +a.ang === +f.ea); });
  if (!ids.length) return aviso('Horizonte: nada a acertar');
  faz(ids.length > 1 ? `Horizonte de ${ids.length} fotos` : 'Horizonte', ['aj'], () => { ids.forEach(p => { A.E.aj[p] = { ...(A.E.aj[p] || {}), ang: +A.F.get(p).ea }; }); }, true);
  MZ.bw = ''; tudo(); aviso(ids.length > 1 ? `Horizonte de ${ids.length} fotos` : 'Horizonte', true);
}

/* ---------- ficha: os textos do álbum ---------- */
const MZ_CAMPOS = [['lugar', 'Lugar', 0], ['sobre', 'Abertura', 4], ['fecho', 'Fecho', 2], ['equip', 'Equipamento', 0], ['creditos', 'Créditos', 3]];
function mzFicha(on) {
  const f = $('#mzfi'), B = mzB(); if (!f || !B) return; MZ.ficha = !!on;
  f.classList.toggle('on', MZ.ficha); $('#mz .mz-fer[data-f="ficha"]').classList.toggle('on', MZ.ficha);
  if (!MZ.ficha) { f.innerHTML = ''; return; }
  if (f.contains(document.activeElement)) return;   // escrevendo: não troco o campo debaixo do cursor
  const t = B.txt || {};
  f.innerHTML = `<div class="mz-gt"><b>Ficha</b><button class="mz-bt" data-f="ficha">Fechar</button></div>`
    + MZ_CAMPOS.map(([k, r, n]) => `<label class="mz-fl"><span>${r}</span>${n ? `<textarea data-m="${k}" rows="${n}" spellcheck="false">${esc(t[k] || '')}</textarea>` : `<input data-m="${k}" value="${esc(t[k] || '')}" spellcheck="false">`}</label>`).join('') + (typeof lvFicha === 'function' ? lvFicha(t) : '');   // a fonte do livro (livro.js)
}

/* ---------- texto dos adesivos: grava quando o campo perde o foco (ou depois de uma pausa) ---------- */
let mzTxT = null, mzTxEl = null;
function mzTextoJa() { clearTimeout(mzTxT); const el = mzTxEl; mzTxEl = null; if (el && el.isConnected) mzTexto(el); }
function mzTexto(el) {
  const B = mzB(), ad = el.closest('.mz-ad'); if (!B || !ad || !MZ.M) return; const v = el.innerText.replace(/ /g, ' ').trim();
  if (ad.dataset.cap != null) {
    const i = +ad.dataset.cap, x = B.itens[i]; if (!x || typeof x === 'string') return; const nome = String(x.cap ?? ''), cs = (B.txt || {}).caps || {};
    if (el.dataset.f === 't') {
      if (!v) { el.textContent = nome; return; } if (v === nome) return;
      mzGrava('Capítulo renomeado', () => { const t = mzTxt(B); B.itens[i] = { ...x, cap: v }; if (t.caps && t.caps[nome] != null && !B.itens.some(y => typeof y !== 'string' && y.cap === nome)) { t.caps[v] = t.caps[nome]; delete t.caps[nome]; } if (!Object.keys(t).length) delete B.txt; });
    } else {
      if (v === (cs[nome] || '')) return;
      mzGrava('Texto do capítulo', () => { const t = mzTxt(B); t.caps ||= {}; if (v) t.caps[nome] = v; else delete t.caps[nome]; if (!Object.keys(t.caps).length) delete t.caps; if (!Object.keys(t).length) delete B.txt; });
    }
  } else {
    const n = MZ.M.n[+ad.dataset.n]; if (!n) return;
    if (n.k === 'nota') { if (v === (n.t || '')) return; n.t = v; mzGrava(n.p ? 'Legenda' : 'Nota'); }
    else { const k = n.k === 'ini' ? 'sobre' : 'fecho'; if (v === ((B.txt || {})[k] || '')) return; mzGrava(n.k === 'ini' ? 'Texto de abertura' : 'Fecho', () => mzTxtPoe(B, k, v)); }
  }
  MZ.bw = '';   // o desenho guardado ficou velho: o próximo repinte refaz
}

/* ---------- lupa: a foto inteira ao lado do cursor ---------- */
function mzLupa(on) { MZ.lupa = on; MZ.lid = null; $('#mz .mz-fer[data-f="lupa"]')?.classList.toggle('on', on); $('#mzlp')?.classList.toggle('mao', on); if (!on) $('#mzl')?.classList.remove('on'); }
function mzLupaVe(e) {
  const L = $('#mzl'); if (!L) return; const el = document.elementFromPoint(e.clientX, e.clientY)?.closest('#mz .mz-cr,#mz .mz-k'), f = el && A.F.get(el.dataset.id);
  if (!f || MZ.g) { L.classList.remove('on'); return; }
  const R = (f.w || 3) / (f.h || 2), w = Math.min(innerWidth * .32, innerHeight * .46 * R), h = w / R;
  if (MZ.lid !== f.p) { MZ.lid = f.p; const g = typeof ajGiro === 'function' ? ajGiro(f) : ''; $('#mzlz').innerHTML = `<img src="${url(f, false)}" alt="" draggable="false"${g ? ` style="${g}"` : ''}>`; }
  const j = el.querySelector('.mz-jan,.mz-k-j').getBoundingClientRect(), fx = Math.max(0, Math.min(1, (e.clientX - j.left) / j.width)), fy = Math.max(0, Math.min(1, (e.clientY - j.top) / j.height));
  Object.assign($('#mzlz').style, { transform: `scale(${MZ.lM})`, transformOrigin: `${fx * 100}% ${fy * 100}%` });
  let x = e.clientX + 28, y = e.clientY - h / 2; if (x + w + 16 > innerWidth) x = e.clientX - 28 - w; y = Math.max(12, Math.min(innerHeight - h - 12, y));
  Object.assign(L.style, { width: w + 'px', height: h + 'px', left: x + 'px', top: y + 'px' }); L.classList.add('on');
}

/* ---------- ponteiro: mover, girar, laço, passear, da caixa para o vidro ---------- */
const mzMundoXY = (cx, cy) => { const r = $('#mzv').getBoundingClientRect(), V = MZ.V; return [(cx - r.left - V.x) / V.z, (cy - r.top - V.y) / V.z]; };
const mzEl = id => $$('#mzw .mz-cr').find(el => el.dataset.id === id);
const mzPoeCr = (el, q) => { if (el) el.style.transform = `translate(${q[0] - MS.W / 2}px,${q[1] - MS.W / 2}px) rotate(${q[2] || 0}deg)`; };
const mzPoeAd = (el, n) => { if (el) el.style.transform = `translate(${n.x}px,${n.y}px) rotate(${n.r || 0}deg)`; };
const mzSob = (wx, wy) => { const B = mzB(), seq = mzSeq(B); for (let i = seq.length - 1; i >= 0; i--) { const q = MZ.M.p[seq[i]]; if (q && Math.abs(wx - q[0]) < MS.W / 2 && Math.abs(wy - q[1]) < MS.W / 2) return seq[i]; } return null; };
document.addEventListener('pointerdown', e => {
  const vid = e.target.closest && e.target.closest('#mzv'); if (!vid || !mzLiga()) return;
  if (e.target.closest('.mz-vgt,.mz-ficha,.lp-obj')) return;
  if (e.button === 1 || (e.button === 0 && e.altKey && !e.target.closest('.mz-cr,.mz-ad'))) { e.preventDefault(); vid.setPointerCapture(e.pointerId); MZ.g = { t: 'pan', cx: e.clientX, cy: e.clientY, x: MZ.V.x, y: MZ.V.y }; vid.classList.add('pan'); return; }
  if (e.button !== 0 || e.target.closest('.mz-ad-t,.mz-ad-s,.mz-ad-x,.mz-ad-c')) return;
  const c = e.target.closest('.mz-cr'), a = e.target.closest('.mz-ad'), m = MZ.M, [wx, wy] = mzMundoXY(e.clientX, e.clientY);
  if (document.activeElement && document.activeElement.closest('#mz [contenteditable]')) document.activeElement.blur();
  vid.setPointerCapture(e.pointerId);
  if (e.target.classList.contains('mz-giro')) {
    if (c) { const id = c.dataset.id, [x, y, r] = m.p[id]; MZ.g = { t: 'giro', id, el: c, x, y, r: r || 0, a0: Math.atan2(wy - y, wx - x) }; }
    else if (a) { const n = m.n[+a.dataset.n], x = n.x + 85, y = n.y + 75; MZ.g = { t: 'giron', n, el: a, x, y, r: n.r || 0, a0: Math.atan2(wy - y, wx - x) }; }
    return;
  }
  if (c) {
    const id = c.dataset.id;
    if (e.shiftKey || e.metaKey) { A.sel.has(id) ? A.sel.delete(id) : A.sel.add(id); A.foco = id; } else if (!A.sel.has(id)) { A.sel = new Set([id]); A.foco = id; A.ancora = id; } else A.foco = id;
    mzSel(); rodape();
    const ids = [...A.sel].filter(i => m.p[i]);
    MZ.g = { t: 'cr', wx, wy, mov: 0, ini: ids.map(i => [i, ...m.p[i], mzEl(i)]), nts: m.n.map((n, i) => n.p && ids.includes(n.p) ? [n, n.x, n.y, $(`#mzw .mz-ad[data-n="${i}"]`)] : null).filter(Boolean) };
    MZ.g.ini.forEach(q => q[4] && q[4].classList.add('lev'));
    return;
  }
  if (a && a.dataset.cap != null) { MZ.g = { t: 'cap', i: +a.dataset.cap, el: a, wx, wy, mov: 0, tr: a.style.transform }; a.classList.add('lev'); return; }
  if (a) { const n = m.n[+a.dataset.n]; MZ.g = { t: 'ad', n, el: a, wx, wy, x: n.x, y: n.y, mov: 0 }; a.classList.add('lev'); return; }
  if (!e.shiftKey && A.sel.size) { A.sel.clear(); A.foco = null; mzSel(); rodape(); }
  const la = document.createElement('div'); la.className = 'mz-laco'; $('#mz').appendChild(la);
  MZ.g = { t: 'laco', cx: e.clientX, cy: e.clientY, la, base: new Set(A.sel) };
});
document.addEventListener('pointermove', e => {
  if (!$('#mz')) return;
  const g = MZ.g; if (MZ.lupa) { if (g || e.buttons) $('#mzl').classList.remove('on'); else mzLupaVe(e); }
  if (!g) return; const [wx, wy] = mzMundoXY(e.clientX, e.clientY), m = MZ.M;
  if (g.t === 'pan') { MZ.V.x = g.x + e.clientX - g.cx; MZ.V.y = g.y + e.clientY - g.cy; mzVista(true); }
  else if (g.t === 'laco') {
    const x0 = Math.min(g.cx, e.clientX), y0 = Math.min(g.cy, e.clientY), x1 = Math.max(g.cx, e.clientX), y1 = Math.max(g.cy, e.clientY);
    Object.assign(g.la.style, { left: x0 + 'px', top: y0 + 'px', width: x1 - x0 + 'px', height: y1 - y0 + 'px' });
    A.sel = new Set(g.base);
    $$('#mzw .mz-cr').forEach(el => { const r = el.getBoundingClientRect(); if (r.right > x0 && r.left < x1 && r.bottom > y0 && r.top < y1) A.sel.add(el.dataset.id); el.classList.toggle('sel', A.sel.has(el.dataset.id)); });
  } else if (g.t === 'cr') {
    g.mov = Math.max(g.mov, Math.hypot(wx - g.wx, wy - g.wy));
    g.ini.forEach(([i, x, y, r, el]) => { m.p[i] = [x + wx - g.wx, y + wy - g.wy, r]; mzPoeCr(el, m.p[i]); });
    g.nts.forEach(([n, x, y, el]) => { n.x = x + wx - g.wx; n.y = y + wy - g.wy; mzPoeAd(el, n); });
    $('#mz').classList.toggle('para-caixa', e.clientX > $('#mzv').getBoundingClientRect().right);
  } else if (g.t === 'ad') { g.mov = Math.max(g.mov, Math.hypot(wx - g.wx, wy - g.wy)); g.n.x = g.x + wx - g.wx; g.n.y = g.y + wy - g.wy; mzPoeAd(g.el, g.n); }
  else if (g.t === 'cap') { g.mov = Math.max(g.mov, Math.hypot(wx - g.wx, wy - g.wy)); g.el.style.transform = g.tr.replace(/translate\(([-\d.]+)px, ?([-\d.]+)px\)/, (s, x, y) => `translate(${+x + wx - g.wx}px,${+y + wy - g.wy}px)`); }
  else if (g.t === 'giro' || g.t === 'giron') {
    let r = g.r + (Math.atan2(wy - g.y, wx - g.x) - g.a0) * 180 / Math.PI; if (e.shiftKey) r = Math.round(r / 15) * 15; r = +((((r + 540) % 360) - 180).toFixed(1)); g.mov = 9;
    if (g.t === 'giro') { m.p[g.id] = [g.x, g.y, r]; mzPoeCr(g.el, m.p[g.id]); } else { g.n.r = r; mzPoeAd(g.el, g.n); }
  }
});
function mzSolta(e) {
  const g = MZ.g; if (!g) return; MZ.g = null; const vid = $('#mzv'), mz = $('#mz'); if (!vid) return;
  vid.classList.remove('pan'); $$('#mzw .lev').forEach(el => el.classList.remove('lev'));
  const naCaixa = mz.classList.contains('para-caixa'); mz.classList.remove('para-caixa');
  const [wx, wy] = mzMundoXY(e.clientX, e.clientY), arred = q => { q[0] = Math.round(q[0]); q[1] = Math.round(q[1]); };
  if (g.t === 'pan') return;
  if (g.t === 'laco') { g.la.remove(); const ids = [...A.sel]; A.foco = ids[ids.length - 1] || null; A.ancora = A.foco; mzSel(); rodape(); return; }
  if (g.t === 'cr') {
    const volta = () => { g.ini.forEach(([i, x, y, r]) => MZ.M.p[i] = [x, y, r]); g.nts.forEach(([n, x, y]) => { n.x = x; n.y = y; }); };
    if (naCaixa) { volta(); return mzSai(g.ini.map(q => q[0])); }
    if (g.mov < 2) return volta();
    g.ini.forEach(([i]) => arred(MZ.M.p[i])); g.nts.forEach(([n]) => { n.x = Math.round(n.x); n.y = Math.round(n.y); });
    mzGrava(g.ini.length > 1 ? `${g.ini.length} cromos movidos` : 'Cromo movido'); return tudo();
  }
  if (g.t === 'giro' || g.t === 'giron') { if (g.mov) { mzGrava(g.t === 'giro' ? 'Cromo girado' : 'Adesivo girado'); tudo(); } return; }
  if (g.t === 'ad') {
    if (g.mov < 2) { g.n.x = g.x; g.n.y = g.y; mzPoeAd(g.el, g.n); return; }
    const n = g.n; n.x = Math.round(n.x); n.y = Math.round(n.y);
    if (n.k === 'nota') { const p = mzSob(wx, wy); if (p) { const q = MZ.M.p[p]; n.p = p; n.x = Math.round(q[0] - MS.W / 2); n.y = Math.round(q[1] + MS.W / 2 - 18); } else delete n.p; }
    mzGrava(n.p ? 'Legenda colada no cromo' : 'Adesivo movido'); return tudo();
  }
  if (g.t === 'cap') {
    const B = mzB(), p = g.mov >= 2 && mzSob(wx, wy), x = B.itens[g.i], c = mzCaps(B).find(c => c.i === g.i);
    if (!p || !x || (c && c.ini === p)) { g.el.style.transform = g.tr; return; }
    mzGrava('Capítulo mudou de lugar', () => { B.itens.splice(g.i, 1); B.itens.splice(B.itens.indexOf(p), 0, x); }); return tudo();
  }
}
document.addEventListener('pointerup', mzSolta); document.addEventListener('pointercancel', mzSolta);
document.addEventListener('wheel', e => {
  const vid = e.target.closest && e.target.closest('#mzv'); if (!vid || e.target.closest('.mz-ficha')) return;
  e.preventDefault(); $('#mzl').classList.remove('on'); const r = vid.getBoundingClientRect();
  if (e.ctrlKey || e.metaKey) mzZoom(Math.exp(-e.deltaY * .01), e.clientX - r.left, e.clientY - r.top);
  else { MZ.V.x -= e.deltaX; MZ.V.y -= e.deltaY; mzVista(true); }
}, { passive: false });

// da caixa para o vidro
document.addEventListener('pointerdown', e => {
  const k = e.target.closest && e.target.closest('#mzk .mz-k'); if (!k || e.button !== 0) return; e.preventDefault();
  const id = k.dataset.id; if (e.shiftKey || e.metaKey) { A.sel.has(id) ? A.sel.delete(id) : A.sel.add(id); } else if (!A.sel.has(id)) A.sel = new Set([id]); A.foco = id; A.ancora = id; mzSel(); rodape();
  const vid = $('#mzv'), x0 = e.clientX, y0 = e.clientY; let fan = null;
  const mv = ev => {
    if (!fan) { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) < 5) return; fan = k.cloneNode(true); fan.classList.add('mz-voa'); fan.classList.remove('sel'); $('#mz').appendChild(fan); }
    fan.style.left = ev.clientX + 'px'; fan.style.top = ev.clientY + 'px'; const r = vid.getBoundingClientRect(); fan.classList.toggle('sobre', ev.clientX < r.right && ev.clientX > r.left);
  };
  const up = ev => {
    removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (!fan) return; fan.remove();
    const r = vid.getBoundingClientRect(); if (ev.clientX < r.right && ev.clientX > r.left && ev.clientY > r.top && ev.clientY < r.bottom) { const [x, y] = mzMundoXY(ev.clientX, ev.clientY); mzEntra([...A.sel].filter(p => !mzEhSeq(p)), Math.round(x), Math.round(y)); }
  };
  addEventListener('pointermove', mv); addEventListener('pointerup', up);
});

/* ---------- cliques, textos, botão direito ---------- */
document.addEventListener('click', e => { const et = e.target.closest && e.target.closest('[data-ac="mesa"],[data-ac="mzmais"]'); if (et) et.dataset.ac === 'mesa' ? mzVolta() : mzMais(et); });
function mzClique(e) {
  const t = e.target, f = t.closest('[data-f]'); if (f && !f.closest('.mz-ad')) return mzFer(f.dataset.f);
  if (t.closest('#mzlp')) return mzLupa(true);
  const cor = t.closest('[data-cor]'); if (cor) { const n = MZ.M.n[+cor.closest('.mz-ad').dataset.n]; if (n) { +cor.dataset.cor ? n.c = +cor.dataset.cor : delete n.c; mzGrava('Cor do adesivo'); tudo(); } return; }
  const x = t.closest('.mz-ad-x'); if (x) {
    const ad = x.closest('.mz-ad'), B = mzB(); mzTxEl = null;
    if (ad.dataset.cap != null) { mzGrava('Capítulo tirado (as fotos ficam)', () => { B.itens.splice(+ad.dataset.cap, 1); }); tudo(); return aviso('Capítulo tirado', true); }
    mzGrava('Adesivo tirado', () => { MZ.M.n.splice(+ad.dataset.n, 1); }); tudo(); return aviso('Adesivo tirado', true);
  }
  const i = t.closest('#mzi [data-i]'); if (i) {
    const B = mzB(), ids = [...A.sel].filter(p => B.itens.includes(p)), k = i.dataset.i;
    if (k === 'rev') lupaAbre(ids[0], true); else if (k === 'ab') mzAbreCom(ids[0]); else if (k === 'cap') mzCapAlterna(ids[0]); else if (k === 'pag') pagAlterna(); else if (k === 'sai') mzSai(ids); else if (k === 'entra') mzEntra(ids.filter(p => !mzEhSeq(p)));
  }
}
// o clique dentro da mesa não é da grade (que limparia a seleção); os comandos da barra e o menu aberto seguem
document.addEventListener('click', e => { if (e.target.closest && e.target.closest('#mz') && $('#menu').hidden && !e.target.closest('[data-ac]')) { e.stopPropagation(); mzClique(e); } }, true);
document.addEventListener('mousedown', e => { if (e.target.closest && e.target.closest('#mz')) e.stopPropagation(); }, true);   // nem o laço da grade
document.addEventListener('dblclick', e => { if (!e.target.closest || !$('#mz') || e.target.closest('.mz-ad,.mz-vgt,.mz-ficha')) return; const el = document.elementFromPoint(e.clientX, e.clientY)?.closest('#mz .mz-cr,#mz .mz-k'); if (el) lupaAbre(el.dataset.id); });
document.addEventListener('contextmenu', e => { const c = e.target.closest && e.target.closest('#mz .mz-cr,#mz .mz-k'); if (c && typeof menuFoto === 'function') { e.preventDefault(); menuFoto(e, c.dataset.id); mzSel(); } });
document.addEventListener('input', e => { const t = e.target.closest && e.target.closest('#mzw .mz-ad-t,#mzw .mz-ad-s'); if (!t) return; mzTxEl = t; clearTimeout(mzTxT); mzTxT = setTimeout(mzTextoJa, 2500); });
document.addEventListener('focusout', e => { const t = e.target.closest && e.target.closest('#mzw .mz-ad-t,#mzw .mz-ad-s'); if (t) { if (mzTxEl === t) { mzTxEl = null; clearTimeout(mzTxT); } mzTexto(t); } });
document.addEventListener('paste', e => { const t = e.target.closest && e.target.closest('#mzw [contenteditable]'); if (!t) return; e.preventDefault(); document.execCommand('insertText', false, (e.clipboardData || window.clipboardData).getData('text/plain')); });
document.addEventListener('change', e => {
  const t = e.target.closest && e.target.closest('#mzfi [data-m]'), B = mzB(); if (!t || !B) return; const k = t.dataset.m, v = t.value.trim();
  if (v === ((B.txt || {})[k] || '')) return;
  mzGrava(MZ_CAMPOS.find(c => c[0] === k)[1], () => mzTxtPoe(B, k, v)); MZ.bw = '';
  if (k === 'sobre' || k === 'fecho') { const n = MZ.M.n.findIndex(n => n.k === (k === 'sobre' ? 'ini' : 'fim')), el = $(`#mzw .mz-ad[data-n="${n}"] .mz-ad-t`); if (el) el.textContent = v; }
});

/* ---------- teclado (antes do da grade: aqui as casas são outras) ---------- */
addEventListener('keydown', e => {
  if (!mzLiga() || A.visao === 'lupa' || !$('#mz')) return;
  if (!$('#menu').hidden || !$('#comp').hidden || !$('#ajuda').hidden || document.querySelector('dialog[open],#magnum:not([hidden]),#abertura:not([hidden]),#revela:not([hidden])')) return;
  const ed = e.target.closest && e.target.closest('#mz [contenteditable]'), k = e.key, K = k.length === 1 ? k.toLowerCase() : k, cmd = e.metaKey || e.ctrlKey;
  if (ed) { e.stopPropagation(); if (K === 'Escape') { e.preventDefault(); ed.blur(); } return; }   // escrevendo no adesivo: as teclas são do texto
  if (e.target.closest && e.target.closest('input,textarea,select')) { if (K === 'Escape') e.target.blur(); return; }
  const pega = () => { e.preventDefault(); e.stopImmediatePropagation(); }, B = mzB(), seq = mzSeq(B);
  if (cmd && !e.shiftKey && K === 'a') { pega(); return mzPoeSel(seq); }
  if (cmd || e.altKey) return;
  if (K === 'Escape') { if (MZ.lupa) { pega(); return mzLupa(false); } if (MZ.ficha) { pega(); return mzFicha(false); } if (A.sel.size) { pega(); return mzPoeSel([]); } return; }
  if (K === 'Backspace' || K === 'Delete') { pega(); return mzSai([...A.sel]); }
  if (K === 'n') { pega(); return mzNotaNova(); }
  if (K === 'l') { pega(); return mzLupa(!MZ.lupa); }
  if (K === 'f') { pega(); return mzEnq(); }
  if (K === 'c') { pega(); return mzCapAlterna(A.foco); }
  if (K === 'm') { pega(); return pagAlterna(); }
  if (K === '+' || K === '=') { pega(); if (MZ.lupa) { MZ.lM = Math.min(8, MZ.lM + 1); return; } return mzZoom(1.2); }
  if (K === '-') { pega(); if (MZ.lupa) { MZ.lM = Math.max(1, MZ.lM - 1); return; } return mzZoom(1 / 1.2); }
  if (/^Arrow/.test(K)) { pega(); if (!seq.length) return; let i = seq.indexOf(A.foco); i = i < 0 ? 0 : Math.max(0, Math.min(seq.length - 1, i + (K === 'ArrowLeft' || K === 'ArrowUp' ? -1 : 1))); return mzPoeSel([seq[i]]); }
}, true);
addEventListener('resize', () => { if ($('#mz') && mzLiga()) mzVista(); });

/* ---------- a barra do álbum fechado, em etapas: Mesa · Editor · Contato · Revelar, e o resto no "…" ---------- */
function mzEtapas() {
  const n = A.nSeq || 0, mesa = mzLiga() || (typeof ordemLiga === 'function' && ordemLiga());
  const et = (ac, rot, i, on) => `<button class="mz-et${on ? ' on' : ''}" data-ac="${ac}"><i>0${i}</i>${rot}</button>`;
  return `<span class="conta${n > LIMITE ? ' muito' : ''}">${n} de ${LIMITE}</span><span class="mz-ets">${et('mesa', 'Mesa', 1, mesa)}${et('editor', 'Editor', 2)}${et('magnum', 'Contato', 3)}${et('lab', 'Revelar', 4)}</span><button class="mz-mais" data-ac="mzmais" aria-label="Mais">…</button>`;
}
function mzVolta() {   // a etapa Mesa: volta para a mesa livre, de onde estiver (fileiras ou grade)
  if (!fechado()) return; MZ.on = true; localStorage.setItem('arq-alb', 'mesa');
  if (typeof ordemLiga === 'function' && ordemLiga()) ordemAlterna(); else tudo(true);
}
function mzMais(el) {
  if (!fechado()) return; const r = el.getBoundingClientRect(), n = A.nSeq || 0, B = mzB(), od = typeof ordemLiga === 'function' && ordemLiga();
  const V = n > LIMITE && typeof odReparte === 'function' ? odReparte(B.itens, mzEhSeq, LIMITE) : null;
  const it = [
    { t: (!od && !MZ.on ? '● ' : '') + 'Grade', f: () => { MZ.on = false; localStorage.setItem('arq-alb', 'grade'); od ? ordemAlterna() : tudo(true); } }, '-',
    { t: 'Dividir por capítulos', f: () => comando('divcap') }, { t: 'Dividir aqui', f: () => comando('divaqui') }];
  if (V && V.length > 1) it.push({ t: `Passa ${n - LIMITE} · dividir em ${V.length} volumes`, f: () => comando('ordem', { dataset: { od: 'volumes' } }) });
  it.push('-', { t: 'Renomear', f: () => comando('ren') }, { t: 'Reabrir', f: () => comando('reabrir') });
  menu(r.right - 250, r.bottom + 4, it);
}
/* depois de cada tudo(): a tela certa fica marcada no corpo, e a mesa passa a ser a tela padrão do álbum fechado */
{ const tudo0 = tudo; tudo = function (...a) {
    const r = tudo0.apply(this, a), on = mzLiga(); document.body.classList.toggle('mz-on', on); if (!on) MZ.id = null;
    if (fechado() && !localStorage.getItem('arq-mz-pad')) { localStorage.setItem('arq-mz-pad', '1'); if (typeof ordemLiga === 'function' && ordemLiga()) ordemAlterna(); }
    return r;
  }; }

/* J.R.J · Arquivo (v3) · página com várias fotos: par, tríptico, quadro 2×2, 3×2, 3×3 e mosaico (a primeira maior). De 2 a 9 fotos.
   Trazida do app antigo (pags() e grade() em app/app.js), onde só o editor propunha; aqui o José monta na mesa: seleciona os cromos e aperta M.
   Mora no álbum: B.pag = [{forma:'grade'|'mosaico', fotos:[pid…]}]. Só vale enquanto as fotos seguem juntas na ordem; separou, volta uma por página.
   A mesma conta das casas está em livro.py (pag_casas). Ganchos acima: MZ.PG em mzPinta, a etiqueta em mzCromo, o botão e a prévia em mzInsp, a tecla M. */
const PAG_MAX = 9, PAG_FM = { a4p: [297, 210], sq: [210, 210], a4r: [210, 297] };
function pagValidas(B) {
  const seq = mzSeq(B), pos = new Map(seq.map((p, i) => [p, i])), abre = mzAbre(B), usado = new Set(), out = [];
  for (const g of B.pag || []) {
    const ix = (g.fotos || []).map(p => pos.get(p)).sort((a, b) => a - b);
    if (ix.length < 2 || ix.length > PAG_MAX || ix.some(x => x === undefined) || ix[ix.length - 1] - ix[0] !== ix.length - 1 || ix.some(x => usado.has(x)) || ix.slice(1).some(x => abre.has(seq[x]))) continue;
    ix.forEach(x => usado.add(x)); out.push({ forma: g.forma === 'mosaico' && ix.length >= 3 ? 'mosaico' : 'grade', fotos: ix.map(x => seq[x]), g });
  }
  return out;
}
function pagMapa(B) { const m = new Map(); pagValidas(B).forEach((P, k) => P.fotos.forEach((p, i) => m.set(p, { P, k, i }))); return m; }
// as casas da página, em mm: [x, y, largura, altura]. Margem 14, vão 4, como no livro antigo
function pagCasas(n, forma, W, H) {
  const M = 14, GAP = 4, AW = W - 2 * M, AH = H - 2 * M, land = W > H, out = [];
  const tab = (k0, q, x0, y0, w, h, cols, rows) => { const cw = (w - GAP * (cols - 1)) / cols, ch = (h - GAP * (rows - 1)) / rows; for (let k = 0; k < q; k++) out.push([M + x0 + (k % cols) * (cw + GAP), M + y0 + Math.floor(k / cols) * (ch + GAP), cw, ch]); };
  if (forma === 'mosaico' && n >= 3) {
    const bw = AW * (land ? .58 : 1), bh = land ? AH : AH * .58, r = n - 1, c = r <= 2 ? 1 : 2, rw = Math.ceil(r / c);
    out.push([M, M, bw, bh]); land ? tab(1, r, bw + GAP, 0, AW - bw - GAP, AH, c, rw) : tab(1, r, 0, bh + GAP, AW, AH - bh - GAP, rw, c);
  } else { const [c, rw] = n <= 2 ? (land ? [2, 1] : [1, 2]) : n === 3 ? (land ? [3, 1] : [1, 3]) : n <= 4 ? [2, 2] : n <= 6 ? (land ? [3, 2] : [2, 3]) : [3, 3]; tab(0, n, 0, 0, AW, AH, c, rw); }
  return out;
}
const pagNome = P => P.forma === 'mosaico' ? 'Mosaico' : ({ 2: 'Par', 3: 'Tríptico', 4: 'Quadro' }[P.fotos.length] || 'Grade');
function pagPrevia(B, P) {   // a página em miniatura, no papel do álbum
  const [W, H] = PAG_FM[(B.txt || {}).formato] || PAG_FM.a4p, C = pagCasas(P.fotos.length, P.forma, W, H);
  return `<div class="pg-pv" style="aspect-ratio:${W}/${H}">${P.fotos.map((p, i) => { const f = A.F.get(p), c = C[i]; return `<i style="left:${(c[0] / W * 100).toFixed(2)}%;top:${(c[1] / H * 100).toFixed(2)}%;width:${(c[2] / W * 100).toFixed(2)}%;height:${(c[3] / H * 100).toFixed(2)}%"><img src="${url(f, true)}" draggable="false" alt=""></i>`; }).join('')}</div>`;
}
function pagInsp(B, ids) {   // o que entra no inspetor da mesa: o botão e, se a seleção é uma página, a prévia dela
  const dentro = ids.filter(mzEhSeq); if (!dentro.length) return ['', ''];
  const m = pagMapa(B), P = m.get(dentro[0])?.P, mesma = P && dentro.every(p => m.get(p)?.P === P) && (dentro.length === 1 || dentro.length === P.fotos.length);
  if (mesma) return [`<button class="mz-bt on" data-i="pag" title="Trocar a forma da página (M)">${pagNome(P)}</button>`, pagPrevia(B, P)];
  return [dentro.length >= 2 && dentro.length <= PAG_MAX ? '<button class="mz-bt" data-i="pag" title="Juntar numa página (M)">Página</button>' : '', ''];
}
function pagAlterna() {   // tecla M: junta os cromos selecionados numa página; se já são uma página, troca a forma: grade, mosaico, desfaz
  const B = mzB(); if (!B) return; const seq = mzSeq(B), S = new Set([...A.sel].filter(mzEhSeq)), fs = seq.filter(p => S.has(p)), m = pagMapa(B);
  if (!fs.length) return aviso('Selecione de 2 a 9 cromos.');
  const P = m.get(fs[0])?.P;
  if (P && fs.every(p => m.get(p)?.P === P) && (fs.length === 1 || fs.length === P.fotos.length)) {
    if (P.forma === 'grade' && P.fotos.length >= 3) { mzGrava('Mosaico', () => { P.g.forma = 'mosaico'; }); tudo(); return aviso('Mosaico: a primeira maior', true); }
    mzGrava('Página desfeita (as fotos ficam)', B => { B.pag = (B.pag || []).filter(g => g !== P.g); if (!B.pag.length) delete B.pag; }); tudo(); return aviso('Uma foto por página', true);
  }
  if (fs.length < 2) return aviso('Selecione de 2 a 9 cromos.');
  if (fs.length > PAG_MAX) return aviso('Uma página leva até 9 fotos.');
  mzGrava(`Página de ${fs.length}`, B => {   // as escolhidas passam a andar juntas, no lugar da primeira; a ordem entre elas é a do álbum
    const i = seq.indexOf(fs[0]), resto = seq.filter(p => !S.has(p));
    B.itens = mzReitens(B.itens, [...resto.slice(0, i), ...fs, ...resto.slice(i)], mzEhSeq);
    B.pag = (B.pag || []).filter(g => !(g.fotos || []).some(p => S.has(p))).concat({ forma: 'grade', fotos: fs });
  });
  tudo(); mzPoeSel(fs); aviso(`Página de ${fs.length}`, true);
}

Object.assign(window, { mzLiga, mzPinta, mzEtapas, mzVolta, MZ });
}
