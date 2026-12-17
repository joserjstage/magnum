/* J.R.J · Arquivo (v3) · ordem: a mesa de luz do álbum fechado.
   Cromos grandes e numerados na ordem do José; arrastar, teclas, capítulos, ordenações prontas e o corte em volumes.
   O arrasto, os capítulos (C, renomear, tirar) e o desfazer são os mesmos da grade: aqui só muda a mesa. */
'use strict';

/* ---------- a conta dos volumes (pura: roda também no Node, ver tests/test_v3_ordem.py) ---------- */
const OD_ROM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX'];
const odRom = k => OD_ROM[k] || String(k + 1);

/* Mesma regra de limite.py (_grupos). segs: [[titulo, [ids]]] na ordem do José.
   Devolve os volumes: cada um é uma lista de [titulo, [ids]]. Nenhum passa de teto; nenhuma foto sai nem entra.
   Custo (teto - tamanho)² por volume, mais `corte` em cada ponta de volume que cai no meio de um capítulo:
   volumes cheios e parecidos, corte de preferência na fronteira do capítulo, sem sobra pequena. */
function odVolumes(segs, teto = 60, corte = 400) {
  const fot = []; segs.forEach((sg, k) => sg[1].forEach(x => fot.push([k, x])));
  const N = fot.length; if (!N) return [];
  const borda = new Set([0]); for (let i = 1; i < N; i++) if (fot[i][0] !== fot[i - 1][0]) borda.add(i);
  const best = new Array(N + 1).fill(Infinity), cut = new Array(N + 1).fill(0); best[0] = 0;
  for (let j = 1; j <= N; j++) for (let i = Math.max(0, j - teto); i < j; i++) {
    const c = best[i] + (teto - (j - i)) ** 2 + (borda.has(i) ? 0 : corte) + (j === N || borda.has(j) ? 0 : corte);
    if (c < best[j]) { best[j] = c; cut[j] = i; }
  }
  const pares = []; for (let j = N; j > 0; j = cut[j]) pares.push([cut[j], j]);
  return pares.reverse().map(([i, j]) => {
    const g = [];
    for (const [k, x] of fot.slice(i, j)) { const u = g[g.length - 1]; if (u && u[2] === k) u[1].push(x); else g.push([segs[k][0], [x], k]); }
    return g.map(([t, ids]) => [t, ids]);
  });
}

/* itens do álbum (pid ou {cap}) -> uma lista de itens por volume. ehSeq(pid) diz se a foto conta (está na sequência).
   A foto que não conta (descartada, removida) segue no volume da foto que vinha antes dela. Capítulo cortado repete o nome. */
function odReparte(itens, ehSeq, teto = 60) {
  const segs = []; let at = ['', []];
  for (const x of itens) { if (typeof x !== 'string') { if (at[1].length) segs.push(at); at = [String(x.cap ?? ''), []]; } else if (ehSeq(x)) at[1].push(x); }
  if (at[1].length) segs.push(at);
  const gs = odVolumes(segs, teto); if (gs.length < 2) return [itens.slice()];
  const vol = new Map(), abre = new Map();
  gs.forEach((g, v) => g.forEach(([t, ids]) => { ids.forEach(p => vol.set(p, v)); if (t) abre.set(ids[0], t); }));
  const R = gs.map(() => []); let v = 0;
  for (const x of itens) {
    if (typeof x !== 'string') continue;
    if (vol.has(x)) { v = vol.get(x); if (abre.has(x)) R[v].push({ cap: abre.get(x) }); }
    R[v].push(x);
  }
  return R;
}

if (typeof module !== 'undefined' && module.exports) module.exports = { odVolumes, odReparte, odRom };

/* ---------- a mesa ---------- */
if (typeof document !== 'undefined') {

const OD = { on: localStorage.getItem('arq-ordem') === '1', top: 0, id: null, foco: null, base: '' };
const odEhSeq = p => A.F.has(p) && A.E.flag[p] !== 0 && A.E.flag[p] !== 2;   // a mesma conta de monta(): descartada e removida não entram
const odSeq = () => A.lista.slice(0, A.nSeq || 0);
const odNaMao = () => { const S = odSeq().filter(x => A.sel.has(x.p)).map(x => x.p); return S.length ? S : A.foco && odEhSeq(A.foco) ? [A.foco] : []; };
const ordemLiga = () => OD.on && fechado() && !GR.mesa;
const ordemAlterna = () => {
  if (!fechado()) return;
  OD.on = !OD.on; localStorage.setItem('arq-ordem', OD.on ? '1' : '0'); OD.id = null; tudo(true);
};
const ordemBotao = () => {   // o que entra na barra do álbum fechado
  const n = A.nSeq || 0, B = A.E.albuns[A.fonte.id], V = n > LIMITE && B ? odReparte(B.itens, odEhSeq, LIMITE) : null;
  return `<button data-ac="ordem"${OD.on ? ' class="forte"' : ''} title="${OD.on ? 'Volta para a grade' : 'Mesa de luz: os cromos grandes e numerados, para pôr o álbum em ordem'}">Ordem <kbd>O</kbd></button>`
    + (V && V.length > 1 ? `<button class="forte lar" data-ac="ordem" data-od="volumes" title="Reparte nos capítulos, na sua ordem. Nenhuma foto sai. Dá para desfazer.">Passa ${n - LIMITE} · dividir em ${V.length} volumes</button>` : '');
};
const ordemComando = el => {
  const d = (el && el.dataset) || {}, o = d.od;
  if (!o) return ordemAlterna();
  if (!fechado()) return;
  if (o === 'volumes') return odDivide();
  if (o === 'data' || o === 'pasta' || o === 'inverte') return odOrdena(o);
  if (o === 'esq' || o === 'dir') return odMove(o === 'esq' ? -1 : 1);
  if (o === 'capantes') return odCap(d.p);
};

const odBarra = (n, V) => {
  const mao = odSeq().filter(x => A.sel.has(x.p)).length, so = mao > 1;
  return `<span class="od-cont${n > LIMITE ? ' muito' : ''}" title="Fotos na sequência. Descartadas e removidas não contam."><b>${String(n).padStart(3, '0')}</b><i>de ${LIMITE}</i></span>
    <span class="od-txt">${n > LIMITE ? `Passa ${n - LIMITE} do volume.${V && V.length > 1 ? ' Os cortes estão marcados na mesa.' : ''}` : n ? 'Cabe num volume.' : ''}</span>
    <span class="od-g"><em>${so ? `Ordenar as ${mao} na mão` : 'Ordenar'}</em><button data-ac="ordem" data-od="data">Por data</button><button data-ac="ordem" data-od="pasta">Por pasta e data</button><button data-ac="ordem" data-od="inverte">Inverter</button></span>
    <span class="od-g"><em>Mover</em><button data-ac="ordem" data-od="esq" title="Uma casa para a esquerda (⌥←)">◀</button><button data-ac="ordem" data-od="dir" title="Uma casa para a direita (⌥→)">▶</button></span>
    <span class="od-dica">Arraste para mudar a ordem. <kbd>⌥←</kbd> <kbd>⌥→</kbd> movem a foto. <kbd>C</kbd> abre capítulo antes dela.</span>`;
};
const ordemPinta = () => {
  const g = $('#grade'), ps = $('#pista'), id = A.fonte.id, B = A.E.albuns[id]; if (!B) return;
  const vivo = OD.id === id && !!ps.querySelector('.od'), top = vivo ? OD.top : 0;
  const T = Math.round(Math.max(150, A.tam * 1.4)), n = A.nSeq || 0, c = A.cont || {}, nd = c.desc || 0, nr = c.rem || 0;
  const V = n > LIMITE ? odReparte(B.itens, odEhSeq, LIMITE) : null, ini = new Map();
  if (V && V.length > 1) V.forEach((it, k) => { const fs = it.filter(x => typeof x === 'string' && odEhSeq(x)); if (fs.length) ini.set(fs[0], [k, fs.length]); });
  const marco = p => { const v = ini.get(p); return v ? `<div class="od-vol"><b>Volume ${odRom(v[0])}</b><small>${pl(v[1], 'foto', 'fotos')}</small></div>` : ''; };
  const t0 = A.tam; let i = 0, h = ''; A.tam = T;   // o cromo é o mesmo da grade, só maior
  try {
    A.grupos.forEach((G, gi) => {
      if (G.cab && G.cab.est) return;
      if (G.cab) {
        if (G.fotos[0]) h += marco(G.fotos[0].p);
        h += `<div class="cab cap od-cap" data-g="${gi}"><i class="od-veg"></i><b data-ac="rencap" title="Renomear o capítulo">${esc(G.cab.t)}</b><small>${G.fotos.length ? `${pl(G.fotos.length, 'foto', 'fotos')} · ${i + 1} a ${i + G.fotos.length}` : 'vazio'}</small><span class="cab-ac"><button data-ac="rencap">Renomear</button><button data-ac="apcap">Tirar capítulo</button></span></div>`;
        if (!G.fotos.length) h += `<div class="lvz" data-g="${gi}">Capítulo vazio. Arraste fotos para cá.</div>`;
      }
      G.fotos.forEach((f, j) => {
        if (j || !G.cab) h += marco(f.p);
        i++;
        h += `<div class="od-w">${celula(f, 0)}<b class="od-n">${String(i).padStart(2, '0')}</b><button class="od-mais" data-ac="ordem" data-od="capantes" data-p="${esc(f.p)}" title="Abre um capítulo antes desta foto">+ capítulo</button></div>`;
      });
    });
  } finally { A.tam = t0; }
  if (T > 330) h = h.replace(/src="\/mini\//g, 'src="/img/');   // cromo muito grande: a miniatura não dá conta
  if (!n) h = '<p class="od-nada">Nenhuma foto na sequência deste álbum.</p>';
  const um = nd + nr === 1;
  const pe = nd || nr ? `${[nd ? pl(nd, 'descartada', 'descartadas') : '', nr ? pl(nr, 'removida', 'removidas') : ''].filter(Boolean).join(' e ')} neste álbum: não ${um ? 'conta' : 'contam'} para o volume e não ${um ? 'aparece' : 'aparecem'} nesta mesa. Na grade (tecla O) ${um ? 'está' : 'estão'} no fim.` : '';
  const base = id + '|' + h.replace(/class="c ([^"]*)"/g, (m, k) => 'class="c ' + k.replace(/\b(sel|foco)\b/g, '').replace(/\s+/g, ' ').trim() + '"');
  if (vivo && base === OD.base) {   // só a seleção mudou: não refaço os cromos
    $('.od-tb', ps).innerHTML = odBarra(n, V); $('.od-pe', ps).textContent = pe;
    $$('.od-vidro .c[data-p]', ps).forEach(el => { el.classList.toggle('sel', A.sel.has(el.dataset.p)); el.classList.toggle('foco', A.foco === el.dataset.p); });
  } else ps.innerHTML = `<div class="od"><div class="od-tb">${odBarra(n, V)}</div><div class="od-vidro">${h}</div><p class="od-pe">${esc(pe)}</p></div>`;
  ps.style.height = 'auto'; g.scrollTop = top;
  if (A.foco && (A.foco !== OD.foco || !vivo)) { const el = $$('.od-vidro .c[data-p]', ps).find(x => x.dataset.p === A.foco); if (el) el.scrollIntoView({ block: 'nearest' }); }
  Object.assign(OD, { id, base, foco: A.foco, top: g.scrollTop });
};
$('#grade').addEventListener('scroll', () => { if (ordemLiga() && OD.id === A.fonte.id && $('#pista .od')) OD.top = $('#grade').scrollTop; }, { passive: true });

/* ---------- mexer na ordem ---------- */
const odMove = d => {   // a foto em foco (ou as que estão na mão) anda uma casa; passa por cima do capítulo e muda de capítulo
  const B = A.E.albuns[A.fonte.id], pids = odNaMao(); if (!B) return;
  if (!pids.length) return aviso('Clique numa foto primeiro.');
  const it = B.itens, s = new Set(pids), vis = x => typeof x !== 'string' || (odEhSeq(x) && !s.has(x)); let ref = null;
  if (d < 0) { for (let i = it.indexOf(pids[0]) - 1; i >= 0; i--) if (vis(it[i])) { ref = it[i]; break; } }
  else for (let i = it.indexOf(pids[pids.length - 1]) + 1; i < it.length; i++) if (vis(it[i])) { ref = it[i]; break; }
  if (ref == null) return;
  faz(`Ordem mudada (${pl(pids.length, 'foto', 'fotos')})`, ['albuns'], () => {
    B.itens = it.filter(x => typeof x !== 'string' || !s.has(x)); const j = B.itens.indexOf(ref); B.itens.splice(d < 0 ? j : j + 1, 0, ...pids);
  }, true);
  if (!A.foco || !s.has(A.foco)) A.foco = pids[0];
  OD.foco = null; tudo();
};
const odOrdena = tipo => {   // reescreve a sequência; com capítulos, cada capítulo por si; com fotos na mão, só elas
  const B = A.E.albuns[A.fonte.id]; if (!B) return;
  const mao = new Set(odSeq().filter(x => A.sel.has(x.p)).map(x => x.p)), so = mao.size > 1, caps = B.itens.some(x => typeof x !== 'string');
  const porPasta = (a, b) => ((a.pasta && a.pasta.d) || '9').localeCompare((b.pasta && b.pasta.d) || '9') || a.s.localeCompare(b.s) || porData(a, b);
  const rot = { data: 'Ordem por data', pasta: 'Ordem por pasta e data', inverte: 'Ordem invertida' }[tipo] + (so ? ` (${mao.size} fotos na mão)` : caps ? ', capítulo por capítulo' : '');
  let mudou = false;
  faz(rot, ['albuns'], () => {
    const it = B.itens; let run = [];
    const fim = () => {
      if (run.length > 1) { const fs = run.map(i => A.F.get(it[i])), nv = tipo === 'inverte' ? fs.slice().reverse() : fs.slice().sort(tipo === 'pasta' ? porPasta : porData); nv.forEach((f, k) => { if (it[run[k]] !== f.p) mudou = true; it[run[k]] = f.p; }); }
      run = [];
    };
    it.forEach((x, i) => { if (typeof x !== 'string') fim(); else if (odEhSeq(x) && (!so || mao.has(x))) run.push(i); }); fim();
    if (!mudou) return false;
  });
  if (!mudou) return aviso('Já está nesta ordem.');
  OD.foco = null; tudo();
};
const odCap = p => {   // capítulo novo antes da foto
  const B = A.E.albuns[A.fonte.id]; if (!B || !p) return;
  const n = pede('Nome do capítulo', 'Capítulo'); if (!n) return;
  faz(`Capítulo "${n}"`, ['albuns'], () => { const i = B.itens.indexOf(p); if (i < 0) return false; B.itens.splice(i, 0, { cap: n }); }, true);
  tudo();
};
const odDivide = () => {   // o álbum aberto fica sendo o volume I; os outros nascem ao lado
  const id = A.fonte.id, B = A.E.albuns[id], n = A.nSeq || 0; if (!B || !B.alb) return;
  if (n <= LIMITE) return aviso(`Cabe num volume só: ${n} de ${LIMITE}.`);
  const V = odReparte(B.itens, odEhSeq, LIMITE), nome = B.nome; if (V.length < 2) return;
  const tam = V.map(it => it.filter(x => typeof x === 'string' && odEhSeq(x)).length);
  faz(`"${nome}" dividido em ${V.length} volumes (${tam.join(', ')} fotos)`, ['albuns'], () => {
    V.forEach((itens, k) => {
      const nv = `${nome} ${odRom(k)}`;
      if (!k) { B.nome = nv; B.itens = itens; } else A.E.albuns[novoId('a')] = { nome: nv, ano: B.ano, itens, criado: hoje(), alb: true, ordenado: 1 };
    });
  });
  A.sel.clear(); A.foco = null; OD.id = null; tudo(true);
};

/* ---------- teclado e mouse da mesa (antes dos da grade, que contam as casas de outro jeito) ---------- */
const odVizinha = (S, i, d) => {   // a foto de cima ou de baixo, pelo lugar na tela
  const els = new Map($$('#pista .od-vidro .c[data-p]').map(el => [el.dataset.p, el.getBoundingClientRect()])), r0 = els.get(S[i].p); if (!r0) return i;
  let m = null, mi = i;
  S.forEach((f, k) => {
    const r = els.get(f.p); if (!r || (d > 0 ? r.top <= r0.top + 4 : r.top >= r0.top - 4)) return;
    const q = [Math.abs(r.top - r0.top), Math.abs(r.left - r0.left)];
    if (!m || q[0] < m[0] - 4 || (Math.abs(q[0] - m[0]) <= 4 && q[1] < m[1])) { m = q; mi = k; }
  });
  return mi;
};
const odAnda = (K, shift) => {
  const S = odSeq(); if (!S.length) return;
  let i = S.findIndex(x => x.p === A.foco);
  if (i < 0) i = 0; else if (K === 'ArrowLeft') i--; else if (K === 'ArrowRight') i++; else i = odVizinha(S, i, K === 'ArrowDown' ? 1 : -1);
  i = Math.max(0, Math.min(S.length - 1, i)); const p = S[i].p, a = shift && A.ancora ? S.findIndex(x => x.p === A.ancora) : -1;
  A.sel.clear();
  if (a >= 0) for (let k = Math.min(a, i); k <= Math.max(a, i); k++) A.sel.add(S[k].p); else { A.sel.add(p); A.ancora = p; }
  A.foco = p; repinta();
};
addEventListener('keydown', e => {
  if (!fechado() || A.visao === 'lupa') return;
  if (e.target.closest && e.target.closest('input:not([type=range]),textarea,select,[contenteditable]')) return;
  if (!$('#menu').hidden || !$('#comp').hidden || !$('#ajuda').hidden || document.querySelector('dialog[open],#magnum:not([hidden]),#abertura:not([hidden])')) return;   // outra tela por cima: as teclas são dela
  const k = e.key, K = k.length === 1 ? k.toLowerCase() : k, cmd = e.metaKey || e.ctrlKey;
  const pega = () => { e.preventDefault(); e.stopImmediatePropagation(); };
  if (!cmd && !e.altKey && K === 'o') { pega(); return ordemAlterna(); }
  if (!ordemLiga()) return;
  if (e.altKey && !cmd && (K === 'ArrowLeft' || K === 'ArrowRight')) { pega(); return odMove(K === 'ArrowLeft' ? -1 : 1); }
  if (cmd && !e.shiftKey && K === 'a') { pega(); A.sel = new Set(odSeq().map(x => x.p)); return repinta(); }   // só a sequência: a descartada não vem junto
  if (cmd || e.altKey || !/^Arrow/.test(K)) return;
  if (e.target.matches && e.target.matches('input[type=range]')) return;
  pega(); odAnda(K, e.shiftKey);
}, true);
document.addEventListener('mousedown', e => {   // o laço da grade mede as casas da grade: aqui não vale
  if (ordemLiga() && A.visao !== 'lupa' && $('#grade').contains(e.target) && !e.target.closest('.c,button,a,select,input')) e.stopPropagation();
}, true);

Object.assign(window, { ordemLiga, ordemPinta, ordemBotao, ordemComando, ordemAlterna });
}
