const MG_LOGO = '<svg class="mg-logo" aria-hidden="true" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="48" fill="#d71920"/><path fill="#fff" d="M27 70V31h9.5L50 52.5 63.5 31H73v39h-8.5V46L52.6 64.5h-5.2L35.5 46v24z"/></svg>';   // a marca: o M no círculo vermelho (logo.svg)
const CONF = Object.assign({ nome: 'Magnum', autor: '', pre: 'Magnum' }, globalThis.CONF || {});
/* Magnum · núcleo: catálogo, estado, desfazer, gravação.
   Regra do app: nada some. Toda foto do arquivo está sempre à vista; marcar é só uma etiqueta; tudo se desfaz. */
'use strict';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pl = (n, um, muitos) => `${n.toLocaleString('pt-BR')} ${n === 1 ? um : muitos}`;
const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
const dia = dt => dt ? `${+dt.slice(8, 10)} ${MESES[+dt.slice(5, 7) - 1] || ''} ${dt.slice(0, 4)}` : 'sem data';
const LIMITE = 60;   // teto de fotos por volume de álbum

const A = {
  pastas: [], F: new Map(), anos: [],
  E: null,                                   // o estado gravado: flag, star, temas, albuns, sug, aj, presets
  fonte: { tipo: 'ano', id: '' },
  filtro: { flag: 'todas', estrela: 0, sug: false, semTema: false },
  grupo: {},                                 // agrupamento escolhido por tipo de fonte
  lista: [], grupos: [], sel: new Set(), foco: null, ancora: null,
  tam: +(localStorage.getItem('arq-tam') || 168), visao: 'grade',
  abertos: new Set(JSON.parse(localStorage.getItem('arq-abertos') || '[]')),
  desf: [], temaDe: new Map(), albumDe: new Map(),
  modo: localStorage.getItem('arq-modo') || 'tinder',   // ao abrir um lote: tinder (uma foto por vez) ou grade
};

/* ---------- catálogo ---------- */
async function carrega() {
  const [c, e] = await Promise.all([fetch('/catalogo').then(r => r.json()), fetch('/estado').then(r => r.json())]);
  poeCatalogo(c); poeEstado(e);
}
async function recarregaCatalogo() { poeCatalogo(await fetch('/catalogo').then(r => r.json())); poeEstado(A.E); }   // depois de entrar foto nova
function poeCatalogo(c) {
  A.pastas = c.pastas; A.gerado = c.gerado; A.F.clear();
  A.pastas.forEach(P => {
    P.fotos = P.f.map(f => { const o = { p: P.s + '/' + f[0], s: P.s, id: f[0], w: f[1], h: f[2], dt: f[3], bw: f[4], sug: f[5], nota: f[6], ea: f[7] || 0, g: P.g && P.g[f[0]], why: (P.y && P.y[f[0]]) || '', pasta: P }; A.F.set(o.p, o); return o; });   // g: giro de 90 e corte propostos; why: a nota do editor (painel.py)
    delete P.f;
  });
  A.anos = [...new Set(A.pastas.filter(P => !P.fora).map(P => P.ano))].sort().reverse();
}
function poeEstado(e) {
  A.E = e; for (const k of ['flag', 'star', 'temas', 'albuns', 'sug', 'aj', 'presets']) e[k] ||= {};
  migra(); indices();
}
function migra() {   // tema e álbum viraram uma coisa só, o lote: nasce rascunho e, fechado, é álbum. Uma foto, um lote.
  const E = A.E, Ts = Object.entries(E.temas); if (!Ts.length) return;
  const tem = new Set(); for (const B of Object.values(E.albuns)) { if (B.alb == null) B.alb = true; B.itens.forEach(x => typeof x === 'string' && tem.add(x)); }
  for (const [id, T] of Ts) { const itens = T.fotos.filter(p => !tem.has(p) && A.F.has(p)); itens.forEach(p => tem.add(p)); if (itens.length) E.albuns['a' + id.slice(1)] = { nome: T.nome, ano: T.ano, itens, criado: T.criado }; }
  E.temas = {}; setTimeout(grava, 0);
}
function indices() {   // onde cada foto está
  A.temaDe = new Map(); A.albumDe = new Map();
  for (const [id, T] of Object.entries(A.E.temas)) for (const p of T.fotos) { const L = A.temaDe.get(p); L ? L.push(id) : A.temaDe.set(p, [id]); }
  for (const [id, B] of Object.entries(A.E.albuns)) for (const x of B.itens) if (typeof x === 'string') A.albumDe.set(x, id);
}
const url = (f, mini) => { const a = A.E.aj[f.p], v = a && a.v ? a.v : edVer(f); return `/${mini ? 'mini' : 'img'}/${encodeURIComponent(f.s)}/${v}/${encodeURIComponent(f.id)}`; };
const urlV = (f, v) => `/img/${encodeURIComponent(f.s)}/${v}/${encodeURIComponent(f.id)}`;

/* ---------- mudar o estado, com desfazer ---------- */
function feito(k) { const u = A.E.ui; return !!(u && u.feitos && u.feitos[k]); }   // lote que o dono deu por terminado: sai da mesa, fica no fim da lista
function faz(rotulo, partes, fn, quieto) {
  const antes = {}, onde = { ...A.fonte }; partes.forEach(k => antes[k] = structuredClone(A.E[k]));
  const r = fn();
  if (r === false) return;
  A.desf.push({ rotulo, antes, onde }); if (A.desf.length > 40) A.desf.shift();
  indices(); grava(); if (!quieto) aviso(rotulo, true);
  return r;
}
function desfaz() {
  const d = A.desf.pop(); if (!d) return aviso('Nada para desfazer');
  Object.assign(A.E, d.antes); indices(); grava();
  const f = A.fonte, some = f.tipo === 'album' && !A.E.albuns[f.id];   // a tela em que eu estava deixou de existir: volto para onde a ação foi feita
  if (some && d.onde) vai(d.onde.tipo, d.onde.id); else tudo();
  aviso('Desfeito: ' + d.rotulo);
}
let gravaT = null, gravando = false, pendente = false;
function grava() { clearTimeout(gravaT); gravaT = setTimeout(envia, 500); marca('gravando…'); }
async function envia() {
  if (gravando) { pendente = true; return; }
  gravando = true;
  try {
    const r = await fetch('/estado', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ base: A.E.t, estado: A.E }) });
    const j = await r.json();
    if (r.status === 409) { marca('outra janela gravou; recarregando'); const e = await fetch('/estado').then(x => x.json()); A.desf = []; poeEstado(e); tudo(); aviso('Outra janela tinha gravado. Recarreguei o que estava salvo.'); }
    else if (j.ok) { A.E.t = j.t; marca('salvo'); }
    else marca('não gravou');
  } catch (e) { marca('sem servidor: não gravou'); }
  gravando = false; if (pendente) { pendente = false; envia(); }
}
function marca(t) { const el = $('#salvo'); if (el) { el.textContent = t; el.classList.toggle('ruim', /não|sem/.test(t)); } }
let avisoT = null;
function aviso(t, comDesfazer) {
  const el = $('#aviso'); el.innerHTML = esc(t) + (comDesfazer ? ' <button data-ac="desfazer">Desfazer</button>' : ''); el.classList.add('on');
  clearTimeout(avisoT); avisoT = setTimeout(() => el.classList.remove('on'), comDesfazer ? 5000 : 3200);
}
let _nid = 0;
const novoId = pre => pre + Date.now().toString(36) + (_nid++).toString(36) + Math.floor(Math.random() * 1296).toString(36);
const hoje = () => new Date().toISOString().slice(0, 10);

/* ---------- a lista que a grade mostra ---------- */
const flagDe = p => A.E.flag[p];
function passa(f) {
  const v = A.E.flag[f.p], F = A.filtro;
  if (F.flag === 'todas' ? v === 2 : F.flag === 'ver' ? v != null : F.flag === 'sel' ? v !== 1 : F.flag === 'desc' ? v !== 0 : v !== 2) return false;
  if (F.estrela && (A.E.star[f.p] || 0) < F.estrela) return false;
  if (F.sug && !f.sug) return false;
  return true;
}
const porData = (a, b) => (a.dt || '9').localeCompare(b.dt || '9') || a.p.localeCompare(b.p);
function grupoAtual() { const t = A.fonte.tipo === 'album' ? 'pasta' : A.fonte.tipo; return A.grupo[t] || ({ tudo: 'monte', ano: 'monte', fora: 'monte' }[t] || 'estado'); }
function titulo() {
  const f = A.fonte, E = A.E;
  if (f.tipo === 'tudo') return ['Todo o arquivo', ''];
  if (f.tipo === 'fora') return ['Fora do arquivo', ''];
  if (f.tipo === 'ano') return [f.id, 'o ano inteiro, por lote'];
  if (f.tipo === 'pasta') { const P = A.pastas.find(x => x.s === f.id); return [P ? P.t : f.id, 'lote' + (P ? ' · ' + [P.ano, P.lugar].filter(Boolean).join(' · ') : '')]; }
  if (f.tipo === 'album') { const B = E.albuns[f.id] || {}; return [B.nome || 'Lote', (B.alb ? 'álbum' : 'lote') + (B.ano ? ' · ' + B.ano : '')]; }
  return ['', ''];
}
/* ---------- lotes: a pasta é o ponto de partida; o que o dono junta, divide ou cria fica em E.albuns ---------- */
const chave = k => { const i = k.indexOf(':'); return { tipo: k.slice(0, i), id: k.slice(i + 1) }; };
const fechado = () => A.fonte.tipo === 'album' && !!(A.E.albuns[A.fonte.id] || {}).alb;
function montesDe(ano) {   // ano, 'fora' ou '*'
  const E = A.E, R = [];
  for (const [id, B] of Object.entries(E.albuns)) if (ano === '*' ? B.ano !== 'fora' : B.ano === ano) {
    const fotos = B.itens.filter(x => typeof x === 'string').map(p => A.F.get(p)).filter(Boolean);
    R.push({ k: 'album:' + id, tipo: 'album', id, nome: B.nome, alb: !!B.alb, fotos, d: fotos.reduce((m, x) => x.dt && x.dt < m ? x.dt : m, '9') });
  }
  for (const P of A.pastas) {
    if (ano === 'fora' ? !P.fora : (P.fora || (ano !== '*' && P.ano !== ano))) continue;
    const fotos = P.fotos.filter(x => !A.albumDe.has(x.p)); if (!fotos.length && P.fotos.length) continue;
    R.push({ k: 'pasta:' + P.s, tipo: 'pasta', id: P.s, nome: P.t, alb: false, fotos, d: P.d || '9' });
  }
  return R.sort((a, b) => b.d.localeCompare(a.d));
}
function fotosDe(k) { const c = chave(k); if (c.tipo === 'album') return ((A.E.albuns[c.id] || {}).itens || []).filter(x => typeof x === 'string'); const P = A.pastas.find(x => x.s === c.id); return P ? P.fotos.filter(x => !A.albumDe.has(x.p)).map(x => x.p) : []; }
function nomeDe(k) { const c = chave(k); return c.tipo === 'album' ? (A.E.albuns[c.id] || {}).nome || '' : (A.pastas.find(x => x.s === c.id) || {}).t || ''; }
function monteAtual() {
  const f = A.fonte;
  if (f.tipo === 'pasta') { const P = A.pastas.find(x => x.s === f.id); return P ? { k: 'pasta:' + f.id, tipo: 'pasta', id: f.id, nome: P.t, ano: P.fora ? 'fora' : P.ano, B: null } : null; }
  if (f.tipo === 'album') { const B = A.E.albuns[f.id]; return B ? { k: 'album:' + f.id, tipo: 'album', id: f.id, nome: B.nome, ano: B.ano, B } : null; }
  return null;
}
function explicita(slug) {   // só dentro de faz(): a pasta passa a ser um lote do dono, com as fotos que ainda estavam nela
  const P = A.pastas.find(x => x.s === slug), id = novoId('a');
  A.E.albuns[id] = { nome: P.t, ano: P.fora ? 'fora' : P.ano, itens: P.fotos.filter(x => !A.albumDe.has(x.p)).map(x => x.p), criado: hoje(), de: slug };
  return id;
}
const idDe = k => { const c = chave(k); return c.tipo === 'album' ? c.id : explicita(c.id); };   // só dentro de faz()
function poeNoMonte(k, pids) {
  const c = chave(k); if (!pids.length) return;
  if (c.tipo === 'pasta' && pids.every(p => A.F.get(p).s === c.id)) {   // a foto volta para a pasta de onde veio
    if (!pids.some(p => A.albumDe.has(p))) return aviso('Já estão neste lote');
    return faz(`${pl(pids.length, 'foto', 'fotos')} de volta em ${nomeDe(k)}`, ['albuns'], () => tiraDeAlbuns(pids));
  }
  if (c.tipo === 'album' && pids.every(p => A.albumDe.get(p) === c.id)) return aviso('Já estão neste lote');
  faz(`${pl(pids.length, 'foto', 'fotos')} em ${nomeDe(k)}`, ['albuns', 'flag'], () => { const id = idDe(k); tiraDeAlbuns(pids); A.E.albuns[id].itens.push(...pids); });
}
function junta(src, dst) {   // um lote em cima do outro: vira um só
  if (src === dst) return; const pids = fotosDe(src), ns = nomeDe(src), nd = nomeDe(dst), f = A.fonte, aqui = [src, dst].includes(f.tipo + ':' + f.id); let id;
  faz(`"${ns}" juntado em "${nd}"`, ['albuns'], () => { id = idDe(dst); const s = chave(src); tiraDeAlbuns(pids); A.E.albuns[id].itens.push(...pids); if (s.tipo === 'album') delete A.E.albuns[s.id]; });
  aqui ? vai('album', id) : tudo();
}
const cabPasta = P => ({ t: P.t, sub: [P.d && P.d.slice(0, 4) !== '0000' ? dia(P.d.replace(/-00/g, '-01')) : P.ano, P.lugar].filter(Boolean).join(' · '), pasta: P.s });
function agrupaLista(L, g) {   // nada, pasta, dia, ou momento (fotos seguidas, com menos de 25 minutos entre uma e outra)
  if (g === 'dia') { const m = new Map(); L.forEach(x => { const k = (x.dt || '').slice(0, 10); m.has(k) ? m.get(k).push(x) : m.set(k, [x]); }); return [...m].map(([k, fotos]) => ({ cab: { t: dia(k), sub: '' }, fotos })); }
  if (g === 'pasta') { const m = new Map(); L.forEach(x => { m.has(x.s) ? m.get(x.s).push(x) : m.set(x.s, [x]); }); return [...m].map(([, fotos]) => ({ cab: cabPasta(fotos[0].pasta), fotos })); }
  if (g === 'momento') {
    const G = []; let at = null, ult = NaN;
    L.slice().sort(porData).forEach(x => { const t = x.dt ? Date.parse(x.dt) : NaN; if (!at || x.s !== at.s || isNaN(t) || isNaN(ult) || t - ult > 25 * 60000) { at = { s: x.s, fotos: [], ini: x.dt }; G.push(at); } at.fotos.push(x); at.fim = x.dt; ult = t; });
    return G.map(g2 => ({ cab: { t: g2.ini ? dia(g2.ini).replace(/ \d{4}$/, '') + ' · ' + g2.ini.slice(11) + (g2.fim && g2.fim !== g2.ini ? ' a ' + g2.fim.slice(11) : '') : 'sem data', sub: g2.fotos[0].pasta.t }, fotos: g2.fotos }));
  }
  return [{ cab: null, fotos: L }];
}
function monta() {   // devolve grupos [{cab, fotos}] e a lista corrida
  const f = A.fonte, E = A.E, g = grupoAtual(); let G = [];
  const agrupa = L => agrupaLista(L, g === 'monte' ? 'nada' : g);
  A.nSeq = 0;
  const faixas = L => {   // o lote em faixas: por ver, selecionadas, descartadas. Tudo à vista, e arrasta de uma para a outra
    const de = v => L.filter(x => (E.flag[x.p] ?? null) === v), r = de(2);
    const G2 = [{ cab: { t: 'Por ver', sub: '', est: 'u' }, fotos: de(null) }, { cab: { t: 'Selecionadas', sub: '', est: '1' }, fotos: de(1) }, { cab: { t: 'Descartadas', sub: 'vão para a folha de contato', est: '0' }, fotos: de(0) }];
    if (r.length) G2.push({ cab: { t: 'Removidas', sub: 'nem folha de contato', est: '2' }, fotos: r });
    A.cont = contaG(G2); A.grupos = G2; A.lista = G2.flatMap(x => x.fotos);
  };
  if (f.tipo === 'pasta') {   // a pasta virou lote do dono (renomeou, juntou): sigo para ele
    const P = A.pastas.find(x => x.s === f.id);
    if (P && P.fotos.length && P.fotos.every(x => A.albumDe.has(x.p))) { const e = Object.entries(E.albuns).find(([, B]) => B.de === f.id); if (e) { A.fonte = { tipo: 'album', id: e[0] }; return monta(); } }
  }
  if (f.tipo === 'tudo' || f.tipo === 'ano' || f.tipo === 'fora') {
    const Ms = montesDe(f.tipo === 'tudo' ? '*' : f.tipo === 'fora' ? 'fora' : f.id);
    if (g === 'monte') G = Ms.map(M => ({ cab: { t: M.nome, sub: M.alb ? 'álbum' : '', k: M.k }, fotos: M.tipo === 'album' ? M.fotos.slice().sort(porData) : M.fotos }));
    else G = agrupa(Ms.flatMap(M => M.fotos).sort(porData));
  } else if (f.tipo === 'pasta') {
    const P = A.pastas.find(x => x.s === f.id), Lp = P ? P.fotos.filter(x => !A.albumDe.has(x.p)) : [];
    if (g === 'estado') return faixas(Lp);
    G = agrupa(Lp);
  } else if (f.tipo === 'album') {
    const B = E.albuns[f.id];
    if (B && B.alb) {   // álbum: tudo o que está nele aparece. A sequência (ordem do dono, capítulos) e, no fim, as descartadas
      let at = { cab: null, fotos: [] }; G = [at]; const desc = [], rem = [];
      B.itens.forEach((x, i) => { if (typeof x === 'string') { const o = A.F.get(x); if (!o) return; const v = E.flag[x]; v === 0 ? desc.push(o) : v === 2 ? rem.push(o) : at.fotos.push(o); } else { at = { cab: { t: x.cap, sub: '', cap: i }, fotos: [] }; G.push(at); } });
      if (!G[0].fotos.length && G.length > 1) G.shift();
      A.nSeq = G.reduce((n, x) => n + x.fotos.length, 0);
      if (desc.length) G.push({ cab: { t: 'Descartadas', sub: 'ficam na folha de contato deste álbum', est: '0' }, fotos: desc });
      if (rem.length) G.push({ cab: { t: 'Removidas', sub: 'nem folha de contato', est: '2' }, fotos: rem });
      A.cont = contaG(G); A.grupos = G; A.lista = G.flatMap(x => x.fotos); return;
    }
    const Lb = (B ? B.itens : []).filter(x => typeof x === 'string').map(p => A.F.get(p)).filter(Boolean).sort(porData);
    if (g === 'estado') return faixas(Lb);
    G = agrupa(Lb);
  }
  A.cont = contaG(G);
  G = G.map(x => ({ cab: x.cab, fotos: x.fotos.filter(passa) })).filter(x => x.fotos.length);
  A.grupos = G; A.lista = G.flatMap(x => x.fotos);
}

function contaG(G) { const c = { todas: 0, ver: 0, sel: 0, desc: 0, rem: 0 }; G.forEach(g => g.fotos.forEach(f => { const v = A.E.flag[f.p]; if (v === 2) c.rem++; else { c.todas++; v === 1 ? c.sel++ : v === 0 ? c.desc++ : c.ver++; } })); return c; }

/* ---------- ações sobre fotos ---------- */
function alvoPids() { return A.sel.size ? [...A.sel] : A.foco ? [A.foco] : []; }
function marcaFlag(v, pids = alvoPids()) {   // 1 selecionada, 0 descartada, 2 removida, null limpa
  if (!pids.length) return;
  const nome = v === 1 ? 'selecionada' : v === 0 ? 'descartada' : v === 2 ? 'removida' : 'sem marca';
  faz(pids.length === 1 ? `Foto ${nome}` : `${pids.length} fotos: ${nome}`, ['flag'], () => { pids.forEach(p => v == null ? delete A.E.flag[p] : A.E.flag[p] = v); }, pids.length === 1);
}
function marcaEstrela(n, pids = alvoPids()) {
  if (!pids.length) return;
  faz(`${n} estrela${n === 1 ? '' : 's'}`, ['star'], () => { pids.forEach(p => n ? A.E.star[p] = n : delete A.E.star[p]); }, true);
}
function novoAlbum(nome, pids = [], ano, alb) {   // lote novo; com alb, já nasce álbum e as fotos entram selecionadas
  const id = novoId('a'), a = anoCtx();
  ano = ano || (a && a !== 'fora' ? a : (pids[0] && A.F.get(pids[0]).pasta.ano) || A.anos[0]);
  faz(`${alb ? 'Álbum' : 'Lote'} "${nome}" criado` + (pids.length ? ` com ${pl(pids.length, 'foto', 'fotos')}` : ''), ['albuns', 'flag'], () => { tiraDeAlbuns(pids); A.E.albuns[id] = { nome, ano, itens: [...pids], criado: hoje() }; if (alb) { A.E.albuns[id].alb = true; A.E.albuns[id].ordenado = 1; } });
  return id;
}
function tiraDeAlbuns(pids) { const s = new Set(pids); for (const B of Object.values(A.E.albuns)) B.itens = B.itens.filter(x => typeof x !== 'string' || !s.has(x)); }
function poeNoAlbum(id, pids, pos) {   // uma foto, um álbum: se estava noutro, muda de álbum
  const B = A.E.albuns[id]; if (!B || !pids.length) return;
  faz(`${pl(pids.length, 'foto', 'fotos')} em ${B.nome}`, ['albuns'], () => {
    const ref = pos != null ? B.itens[pos] : undefined; tiraDeAlbuns(pids);
    let i = ref === undefined ? B.itens.length : B.itens.indexOf(ref); if (i < 0) i = B.itens.length;
    B.itens.splice(i, 0, ...pids);
  });
}
function anoCtx() {
  const f = A.fonte;
  if (f.tipo === 'ano') return f.id;
  if (f.tipo === 'fora') return 'fora';
  if (f.tipo === 'pasta') { const P = A.pastas.find(x => x.s === f.id) || {}; return P.fora ? 'fora' : P.ano || ''; }
  if (f.tipo === 'album') return (A.E.albuns[f.id] || {}).ano || '';
  return '';
}
function vai(tipo, id) {
  A.fonte = { tipo, id }; A.sel.clear(); A.foco = null; A.ancora = null;
  history.replaceState(null, '', '#' + tipo + '/' + encodeURIComponent(id || ''));
  localStorage.setItem('arq-fonte', tipo + '/' + (id || ''));
  tudo(true);
  const on = $('#c-montes .it.mt.on'); if (on) on.scrollIntoView({ block: 'nearest' });
}
