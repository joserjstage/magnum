/* Magnum · a grade: todas as fotos da fonte, rolagem virtual, seleção, arrastar. */
'use strict';
const GR = { linhas: [], cols: 1, gap: 10, total: 0, de: -1, ate: -1, pos: new Map() };
const CAB_H = 54;

function leiaute() {
  const el = $('#grade'), W = el.clientWidth - 36, t = A.tam, gap = GR.gap;
  GR.cols = Math.max(1, Math.floor((W + gap) / (t + gap)));
  const L = []; let y = 8, i = 0; GR.pos = new Map();
  A.grupos.forEach((g, gi) => {
    if (g.cab) { L.push({ tipo: 'cab', y, h: CAB_H, g, gi }); y += CAB_H; }
    for (let k = 0; k < g.fotos.length; k += GR.cols) {
      const fotos = g.fotos.slice(k, k + GR.cols); fotos.forEach((f, j) => GR.pos.set(f.p, { linha: L.length, col: j, i: i + j }));
      L.push({ tipo: 'f', y, h: t + gap, fotos, i0: i, g }); y += t + gap; i += fotos.length;
    }
    if (g.cab && !g.fotos.length) { L.push({ tipo: 'vazio', y, h: 56, gi, g }); y += 56; }
    y += g.cab ? 14 : 0;
  });
  GR.linhas = L; GR.total = y + 60; $('#pista').style.height = GR.total + 'px'; GR.de = GR.ate = -1;
}
function celula(f, x) {   // um cromo: moldura clara, janela escura do tamanho da foto
  const E = A.E, v = E.flag[f.p], st = E.star[f.p] || 0, t = A.tam, r = (f.w || 3) / (f.h || 2), m = t * .76, iw = Math.round(r >= 1 ? m : m * r), ih = Math.round(r >= 1 ? m / r : m);
  const cls = ['c', v === 1 ? 'f1' : v === 0 ? 'f0' : v === 2 ? 'f2' : '', A.sel.has(f.p) ? 'sel' : '', A.foco === f.p ? 'foco' : ''].join(' ');
  return `<div class="${cls}" data-p="${esc(f.p)}" draggable="true" style="left:${x}px;width:${t}px;height:${t}px" title="${esc(f.nota)}${f.dt ? ' · ' + dia(f.dt) : ''}">
    <img src="${url(f, true)}" loading="lazy" draggable="false" alt="" style="left:${Math.round((t - iw) / 2)}px;top:${Math.round((t - ih) / 2)}px;width:${iw}px;height:${ih}px">${typeof dialMini === 'function' ? dialMini(f, t, iw, ih) : ''}
    ${v === 1 ? '<i class="fl">✓</i>' : v === 0 ? '<i class="fl">✕</i>' : v === 2 ? '<i class="fl">removida</i>' : ''}${st ? `<span class="st">${'★'.repeat(st)}</span>` : ''}<span class="nu">${esc(f.id.replace(/\.\w+$/, ''))}</span>${E.aj[f.p] && (E.aj[f.p].fx || E.aj[f.p].ang) ? '<span class="aj">ajustada</span>' : ''}
  </div>`;
}
function cabecalho(l) {
  const c = l.g.cab, n = l.g.fotos.length, alb = fechado(), cap = alb && c.cap != null, sol = c.k || (c.est ? 'est:' + c.est : '');
  return `<div class="cab${cap ? ' cap' : ''}${c.est ? ' fx fx-' + c.est : ''}" data-g="${l.gi}"${sol ? ` data-solta="${esc(sol)}"` : ''} style="top:${l.y}px;height:${l.h}px">
    <div class="cab-t">${c.k ? `<a data-mk="${esc(c.k)}">${esc(c.t)}</a>` : `<b${cap ? ' data-ac="rencap"' : ''}>${esc(c.t)}</b>`}<small>${pl(n, 'foto', 'fotos')}${c.sub ? ' · ' + esc(c.sub) : ''}</small></div>
    <div class="cab-ac">${n ? '<button data-ac="selgrupo">Pegar todas</button>' : ''}${cap ? '<button data-ac="rencap">Renomear</button><button data-ac="apcap">Tirar capítulo</button>' : c.k ? `<button data-mk="${esc(c.k)}">Abrir</button>` : c.est || alb ? '' : '<button data-ac="temagrupo">Virar lote</button>'}</div>
  </div>`;
}
function mesaLiga() { const t = A.fonte.tipo; return (t === 'ano' || t === 'fora' || t === 'tudo') && grupoAtual() === 'monte'; }
function mesaPinta() {   // a mesa: cada lote são pilhas de cromos (selecionadas, descartadas, por ver), como no app antigo
  const f = A.fonte, E = A.E, Ms = montesDe(f.tipo === 'tudo' ? '*' : f.tipo === 'fora' ? 'fora' : f.id).filter(M => !M.alb);
  const cromo = x => { const r = (x.w || 3) / (x.h || 2), m = 74; return `<span class="sd"><img src="${url(x, true)}" loading="lazy" draggable="false" alt="" style="width:${(r >= 1 ? m : m * r).toFixed(1)}%;aspect-ratio:${r.toFixed(4)}"><em>${esc(String(x.id).replace(/\.\w+$/, '').slice(-3))}</em></span>`; };
  const pilha = (L, est, rot) => !L.length ? '' : `<div class="pl pl-${est}${L.length > 2 ? ' p3' : L.length > 1 ? ' p2' : ''}" data-pilha="${est}">${cromo(L[0])}<label><b>${L.length}</b> ${rot(L.length)}</label></div>`;
  $('#pista').style.height = 'auto';
  $('#pista').innerHTML = `<div class="mesa">${Ms.map(M => {
    const S = [], D = [], V = []; M.fotos.forEach(x => { const w = E.flag[x.p]; w === 1 ? S.push(x) : w === 0 ? D.push(x) : w == null && V.push(x); });
    const P = M.tipo === 'pasta' ? A.pastas.find(q => q.s === M.id) : null;
    return `<div class="mc${feito(M.k) ? ' feito' : ''}" draggable="true" data-mk="${esc(M.k)}" data-solta="${esc(M.k)}" data-menu="${esc(M.k)}">${feito(M.k) ? '<span class="carimbo">Fechado</span>' : ''}
      <div class="mc-p">${pilha(S, '1', n => '✓ selecionada' + (n === 1 ? '' : 's')) + pilha(D, '0', n => '✕ descartada' + (n === 1 ? '' : 's')) + pilha(V, 'u', () => 'por ver') || '<div class="pl pl-v"><span class="sd vz"></span><label>vazio</label></div>'}</div>
      <h3>${esc(M.nome)}</h3>${P && P.lugar ? `<p>${esc(P.lugar)}</p>` : ''}<p>${pl(M.fotos.length, 'foto', 'fotos')}</p>
    </div>`; }).join('') || '<p class="nada">Nenhum lote aqui.</p>'}</div>`;
}
function pinta(forca) {
  if (GR.mesa) { if (forca) mesaPinta(); return; }
  if (typeof mzLiga === 'function' && mzLiga()) { if (forca) mzPinta(); return; }   // álbum fechado: a mesa de luz com adesivos (mesa.js)
  if (typeof ordemLiga === 'function' && ordemLiga()) { if (forca) ordemPinta(); return; }   // álbum fechado no modo Ordem: a mesa de luz (ordem.js)
  const el = $('#grade'), top = el.scrollTop, H = el.clientHeight, L = GR.linhas, m = 500;
  let a = 0, b = L.length - 1;
  while (a < L.length && L[a].y + L[a].h < top - m) a++;
  b = a; while (b < L.length - 1 && L[b].y < top + H + m) b++;
  if (!forca && a === GR.de && b === GR.ate) return;
  GR.de = a; GR.ate = b;
  let h = '';
  for (let i = a; i <= b && i < L.length; i++) {
    const l = L[i];
    if (l.tipo === 'cab') h += cabecalho(l);
    else if (l.tipo === 'vazio') h += `<div class="lvz" data-g="${l.gi}"${l.g.cab.est ? ` data-solta="est:${l.g.cab.est}"` : ''} style="top:${l.y}px">${l.g.cab.est ? 'Nenhuma. Arraste fotos para cá.' : 'Capítulo vazio. Arraste fotos para cá.'}</div>`;
    else h += `<div class="l"${l.g.cab && l.g.cab.est ? ` data-solta="est:${l.g.cab.est}"` : ''} style="top:${l.y}px;height:${A.tam}px">${l.fotos.map((f, j) => celula(f, j * (A.tam + GR.gap))).join('')}</div>`;
  }
  $('#pista').innerHTML = h || `<p class="nada">${A.lista.length ? '' : 'Nenhuma foto aqui com este filtro.'}</p>`;
}
function mostra(p) {
  const q = GR.pos.get(p); if (!q) return; const l = GR.linhas[q.linha], el = $('#grade');
  if (l.y < el.scrollTop + 4) el.scrollTop = Math.max(0, l.y - 70); else if (l.y + l.h > el.scrollTop + el.clientHeight) el.scrollTop = l.y + l.h - el.clientHeight + 16;
}

/* ---------- barra de cima ---------- */
function barra() {
  const [t, sub] = titulo(), c = A.cont || {}, F = A.filtro, f = A.fonte, g = grupoAtual(), fe = fechado(), M = monteAtual(), anoTodo = !M, a = anoCtx();
  const seg = [['todas', 'Todas', c.todas], ['ver', 'Por ver', c.ver], ['sel', '✓ Selecionadas', c.sel], ['desc', '✕ Descartadas', c.desc], ['rem', 'Removidas', c.rem]]
    .filter(x => x[0] !== 'rem' || c.rem).map(x => `<button class="${F.flag === x[0] ? 'on' : ''} k-${x[0]}" data-filtro="${x[0]}">${x[1]} <i>${(x[2] || 0).toLocaleString('pt-BR')}</i></button>`).join('');
  const tinder = `<button class="forte" data-ac="tinder" title="Uma foto por vez: → seleciona, ← descarta">Triagem${c.ver ? ' · ' + c.ver + ' por ver' : ''} <kbd>T</kbd></button>`;
  let ac = tinder;
  if (M && !fe) ac = `${tinder}<button data-ac="ren">Renomear</button><button data-ac="divgrupos" title="Escolha em Agrupar (por dia, por pasta ou por momento). Cada grupo vira um lote.">Dividir pelos grupos</button><button data-ac="feito" title="${feito(M.k) ? 'Tira o carimbo' : 'Terminei este lote: ele ganha o carimbo Fechado e fica onde está'}">${feito(M.k) ? 'Reabrir lote' : 'Fechar lote'}</button><button class="forte lar" data-ac="fechar" title="Vira álbum: você põe em ordem e cria capítulos">Fechar como álbum</button>${M.tipo === 'album' ? '<button data-ac="apagar">Desmanchar</button>' : ''}`;
  if (fe) { const n = A.nSeq; ac = `<span class="conta${n > LIMITE ? ' muito' : ''}">${n} de ${LIMITE} por volume</span>${tinder}<button data-ac="magnum" title="Folha de contato do álbum: marque as que ficam e corte o resto">Contato</button>${typeof ordemBotao === 'function' ? ordemBotao() : ''}<button data-ac="cap">+ Capítulo <kbd>C</kbd></button><button data-ac="divcap">Dividir por capítulos</button><button data-ac="divaqui">Dividir aqui</button><button data-ac="ren">Renomear</button><button data-ac="reabrir" title="Volta a ser lote">Reabrir</button><button class="forte lab" data-ac="lab" title="Envelope do laboratório: PDF do álbum e fotos em alta">Revelar</button>`; }
  if (fe && typeof mzEtapas === 'function') ac = mzEtapas();   // a barra do álbum fechado em etapas (mesa.js)
  const ops = fe ? '' : `<label>Agrupar<select data-grupo>${(anoTodo ? [['monte', 'por lote']] : [['estado', 'em faixas'], ['nada', 'sem grupos'], ['pasta', 'por pasta']]).concat([['dia', 'por dia'], ['momento', 'por momento']]).map(x => `<option value="${x[0]}"${g === x[0] ? ' selected' : ''}>${x[1]}</option>`).join('')}</select></label>`;
  const semSeg = fe || (M && g === 'estado');
  $('#barra').innerHTML = `
    <div class="b1">${M ? `<button class="volta" data-ac="volta" title="Voltar para a mesa de lotes (Esc)">← ${a === 'fora' ? 'Fora' : esc(a)}</button>` : ''}<h1>${esc(t)}</h1>${M && feito(M.k) ? '<span class="carimbo">Fechado</span>' : ''}<small>${esc(sub)}</small><span class="b-ac">${ac}</span></div>
    <div class="b2">${semSeg ? `<span class="dica">${fe ? 'Álbum: arraste as fotos para pôr em ordem. Tudo o que está no álbum aparece aqui.' : 'Arraste as fotos de uma faixa para a outra. Nada some.'}</span>` : `<div class="seg">${seg}</div>`}
      <button class="tg${F.estrela ? ' on' : ''}" data-ac="festrela">${F.estrela ? '★'.repeat(F.estrela) + ' ou mais' : '★ Estrelas'}</button>
      <span class="esp"></span>${ops}<label>Tamanho <input type="range" min="96" max="340" step="4" value="${A.tam}" data-tam></label></div>`;
  rodape();
}
function rodape() {
  const n = A.sel.size, T = A.E.albuns[A.E.ui && A.E.ui.alvo];
  $('#rodape').innerHTML = `<span class="r-sel">${n ? pl(n, 'foto na mão', 'fotos na mão') : pl(A.lista.length, 'foto', 'fotos')}</span>
    <button class="r-b" data-ac="comparar"${n >= 2 && n <= 6 ? '' : ' hidden'}>Comparar lado a lado</button><span class="tec"><kbd>T</kbd> triagem <kbd>P</kbd> selecionar <kbd>X</kbd> descartar <kbd>U</kbd> limpar <kbd>R</kbd> remover <kbd>1</kbd>–<kbd>5</kbd> estrelas <kbd>E</kbd> revelar <kbd>N</kbd> lote novo${T ? ' <kbd>B</kbd> mandar para ' + esc(T.nome) : ''} <kbd>⌘Z</kbd> desfazer</span><button class="r-b" data-ac="ajuda">Como usar</button><span id="salvo">salvo</span>`;
}
function tudo(topo) {
  const i0 = A.foco && GR.pos.has(A.foco) ? GR.pos.get(A.foco).i : 0;
  monta(); lado(); barra(); leiaute(); GR.mesa = mesaLiga(); if (topo) $('#grade').scrollTop = 0;
  if (A.visao === 'lupa' && A.foco && !GR.pos.has(A.foco)) { const x = A.lista[Math.min(i0, A.lista.length - 1)]; A.foco = x ? x.p : null; A.sel.clear(); if (x) { A.sel.add(x.p); A.ancora = x.p; } }   // a foto saiu daqui (mudou de lote): sigo na seguinte
  pinta(true);
  if (A.visao === 'lupa') lupaPinta();
  abertura();   // a tela de início (js/abertura.js): aparece na rota 'inicio', some nas outras
  if (typeof estante === 'function') estante();   // a estante dos álbuns revelados (js/estante.js): rota 'estante'
  if (typeof laboratorio === 'function') laboratorio();   // o laboratório, um envelope por álbum fechado (js/livro.js): rota 'lab'
}
function repinta() { pinta(true); rodape(); if (A.visao === 'lupa') lupaPinta(); }

/* ---------- seleção ---------- */
function clicaFoto(p, e) {
  const L = A.lista, i = GR.pos.get(p).i;
  if (e.shiftKey && A.ancora && GR.pos.has(A.ancora)) { const a = GR.pos.get(A.ancora).i, [x, y] = a < i ? [a, i] : [i, a]; if (!(e.metaKey || e.ctrlKey)) A.sel.clear(); for (let k = x; k <= y; k++) A.sel.add(L[k].p); }
  else if (e.metaKey || e.ctrlKey) { A.sel.has(p) ? A.sel.delete(p) : A.sel.add(p); A.ancora = p; }
  else { A.sel.clear(); A.sel.add(p); A.ancora = p; }
  A.foco = p; repinta();
}
function anda(d, shift) {   // d em fotos: ±1, ±cols
  const L = A.lista; if (!L.length) return;
  let i = A.foco && GR.pos.has(A.foco) ? GR.pos.get(A.foco).i + d : 0; i = Math.max(0, Math.min(L.length - 1, i));
  const p = L[i].p;
  if (shift && A.ancora && GR.pos.has(A.ancora)) { const a = GR.pos.get(A.ancora).i, [x, y] = a < i ? [a, i] : [i, a]; A.sel.clear(); for (let k = x; k <= y; k++) A.sel.add(L[k].p); }
  else { A.sel.clear(); A.sel.add(p); A.ancora = p; }
  A.foco = p; mostra(p); repinta();
}
function depoisDeMarcar(pids) {   // marcou uma só: anda para a próxima, como nos programas de seleção
  if (pids.length !== 1) { monta(); barra(); leiaute(); pinta(true); return; }
  const antes = GR.pos.get(pids[0]), i = antes ? antes.i : 0;
  monta(); barra(); leiaute();
  const L = A.lista; if (!L.length) { A.foco = null; A.sel.clear(); pinta(true); if (A.visao === 'lupa') lupaFecha(); return; }
  const fica = GR.pos.has(pids[0]), ni = fica ? GR.pos.get(pids[0]).i : -1, j = Math.min(L.length - 1, fica && ni <= i ? i + 1 : i);   // nas faixas a foto marcada muda de lugar: a seguinte ocupa a vaga
  let p = L[j].p;
  if (A.visao === 'lupa') { const falta = L.some(x => A.E.flag[x.p] == null); if (!falta) { aviso('Pronto: não há mais fotos por ver aqui.'); lado(); return tinderFim(); } if (A.E.flag[p] != null) p = L.find(x => A.E.flag[x.p] == null).p; }
  lado();
  A.foco = p; A.sel.clear(); A.sel.add(p); A.ancora = p; mostra(p); pinta(true); rodape(); if (A.visao === 'lupa') lupaPinta();
}

/* ---------- arrastar ---------- */
const DR = { pids: null, monte: null };
document.addEventListener('dragstart', e => {
  const t = e.target.closest ? e.target : e.target.parentElement, g = $('#fantasma');
  const m = t.closest('.mf[data-p]') ? null : t.closest('[data-mk][draggable]');
  if (m) { DR.monte = m.dataset.mk; DR.pids = null; g.textContent = nomeDe(DR.monte); }
  else {
    const c = t.closest('.c[data-p],.mf[data-p]'), palco = t.closest('#l-palco'); if (!c && !(palco && A.foco)) return;
    const p = c ? c.dataset.p : A.foco; if (!A.sel.has(p)) { A.sel.clear(); A.sel.add(p); A.foco = p; A.ancora = p; if (c && c.classList.contains('c')) repinta(); }
    DR.pids = c && c.classList.contains('c') ? A.lista.filter(f => A.sel.has(f.p)).map(f => f.p) : [p]; DR.monte = null;
    g.textContent = pl(DR.pids.length, 'foto', 'fotos');
  }
  e.dataTransfer.setDragImage(g, -12, -12);
  e.dataTransfer.effectAllowed = 'copyMove'; e.dataTransfer.setData('text/plain', 'arq'); document.body.classList.add('arrastando');
});
document.addEventListener('dragend', () => { DR.pids = null; DR.monte = null; document.body.classList.remove('arrastando'); $$('.alvo,.antes,.depois').forEach(x => x.classList.remove('alvo', 'antes', 'depois')); rolaPara(); });
function rolaPara() { clearInterval(DR.rola); DR.rola = null; DR.v = 0; DR.vl = 0; }
// o navegador nem sempre avisa o fim do arrasto (a foto arrastada saiu da tela, soltou fora da janela): mouse solto mexendo = acabou
document.addEventListener('mousemove', () => { if (DR.rola) { rolaPara(); DR.pids = null; DR.monte = null; document.body.classList.remove('arrastando'); } });
document.addEventListener('drop', () => rolaPara(), true);
function alvoDe(e) {
  if (DR.monte) { const m = e.target.closest('[data-mk][data-solta]'); if (m) return m.dataset.mk !== DR.monte ? { el: m, cls: 'alvo' } : null; const col = e.target.closest('#c-albuns'); return col && !(A.E.albuns[chave(DR.monte).id] || {}).alb ? { el: col, cls: 'alvo' } : null; }
  const t = e.target.closest('[data-solta]'); if (t) return { el: t, cls: 'alvo' };
  if (fechado()) {
    const c = e.target.closest('.c[data-p]'); if (c) { const r = c.getBoundingClientRect(); return { el: c, cls: e.clientX < r.left + r.width / 2 ? 'antes' : 'depois' }; }
    const cb = e.target.closest('.cab.cap,.lvz'); if (cb) return { el: cb, cls: 'alvo' };
  }
  return null;
}
document.addEventListener('dragover', e => {
  if (!DR.pids && !DR.monte) return;
  const a = alvoDe(e); $$('.alvo,.antes,.depois').forEach(x => (!a || x !== a.el || !x.classList.contains(a.cls)) && x.classList.remove('alvo', 'antes', 'depois'));
  if (a) { e.preventDefault(); a.el.classList.add(a.cls); }
  const g = $('#grade'), r = g.getBoundingClientRect(), y = e.clientY; DR.v = e.clientX > r.left && y < r.top + 70 ? -(4 + (r.top + 70 - y) / 5) : e.clientX > r.left && y > r.bottom - 70 ? 4 + (y - (r.bottom - 70)) / 5 : 0;
  const L = $('#c-montes'), rl = L.getBoundingClientRect(); DR.vl = e.clientX < rl.right ? (y < rl.top + 60 ? -(3 + (rl.top + 60 - y) / 6) : y > rl.bottom - 60 ? 3 + (y - (rl.bottom - 60)) / 6 : 0) : 0;   // a lateral também rola enquanto arrasto
  DR.t = Date.now();
  if (!DR.rola) DR.rola = setInterval(() => { if (Date.now() - DR.t > 400) return rolaPara(); if (DR.v) $('#grade').scrollTop += DR.v; if (DR.vl) $('#c-montes').scrollTop += DR.vl; }, 16);
});
document.addEventListener('drop', e => {
  if (DR.monte) { const a = alvoDe(e); if (a) { e.preventDefault(); const k = DR.monte; a.el.id === 'c-albuns' ? fecha(k) : junta(k, a.el.dataset.mk); } return; }
  if (!DR.pids) return; const a = alvoDe(e), pids = DR.pids; if (!a) return; e.preventDefault();
  const d = a.el.dataset;
  if (d.solta) solta(d.solta, pids);
  else if (fechado()) {
    const B = A.E.albuns[A.fonte.id]; let pos;
    if (a.el.classList.contains('c')) { const ref = d.p; if (pids.includes(ref)) return; const i = B.itens.indexOf(ref); pos = a.cls === 'antes' ? i : i + 1; }
    else { const G = A.grupos[+d.g], cap = G.cab.cap; if (cap == null) return; let i = cap + 1; while (i < B.itens.length && typeof B.itens[i] === 'string') i++; pos = i; }
    faz(`Ordem mudada (${pl(pids.length, 'foto', 'fotos')})`, ['albuns', 'flag'], () => {
      pids.forEach(p => { if (A.E.flag[p] === 0 || A.E.flag[p] === 2) delete A.E.flag[p]; });
      const ref = B.itens[pos], s = new Set(pids); tiraDeAlbuns(pids);
      let i = ref === undefined || (typeof ref === 'string' && s.has(ref)) ? B.itens.length : B.itens.indexOf(ref); if (i < 0) i = B.itens.length;
      B.itens.splice(i, 0, ...pids);
    }, true);
    tudo();
  }
});
function solta(dest, pids) {
  if (dest.startsWith('est:')) { marcaFlag({ u: null, 1: 1, 0: 0, 2: 2 }[dest.slice(4)], pids); A.sel.clear(); }
  else if (dest === 'novoalb:') { const nome = prompt('Nome do álbum novo', 'Álbum novo'); if (!nome || !nome.trim()) return; novoAlbum(nome.trim(), pids, null, true); }
  else if (dest === 'novoalbum:') { const nome = prompt('Nome do lote novo', 'Lote novo'); if (!nome || !nome.trim()) return; novoAlbum(nome.trim(), pids); }
  else poeNoMonte(dest, pids);
  tudo();
}

/* ---------- laço: seleção por retângulo com o mouse, começando no espaço vazio ---------- */
const LC = { on: false, vivo: false, x0: 0, y0: 0, base: null, t: 0 };
function lacoPonto(e) { const r = $('#pista').getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
document.addEventListener('mousedown', e => {
  const g = $('#grade'); if (e.button !== 0 || GR.mesa || A.visao === 'lupa' || !g.contains(e.target)) return;
  if (e.target.closest('.c,button,a,select,input,.cab-ac')) return;
  if (e.clientX > g.getBoundingClientRect().left + g.clientWidth) return;   // barra de rolagem
  const p = lacoPonto(e); Object.assign(LC, { on: true, vivo: false, x0: p.x, y0: p.y, base: e.shiftKey || e.metaKey || e.ctrlKey ? new Set(A.sel) : new Set() });
});
document.addEventListener('mousemove', e => {
  if (!LC.on) return; const g = $('#grade'), p = lacoPonto(e);
  if (!LC.vivo) { if (Math.abs(p.x - LC.x0) < 5 && Math.abs(p.y - LC.y0) < 5) return; LC.vivo = true; document.body.classList.add('lacando'); g.insertAdjacentHTML('beforeend', '<div id="laco"></div>'); }
  e.preventDefault();
  const rg = g.getBoundingClientRect(); if (e.clientY < rg.top + 40) g.scrollTop -= 18; else if (e.clientY > rg.bottom - 40) g.scrollTop += 18;
  const x1 = Math.min(LC.x0, p.x), x2 = Math.max(LC.x0, p.x), y1 = Math.min(LC.y0, p.y), y2 = Math.max(LC.y0, p.y), t = A.tam, ps = $('#pista'), lz = $('#laco');
  lz.style.cssText = `left:${x1 + ps.offsetLeft}px;top:${y1 + ps.offsetTop}px;width:${x2 - x1}px;height:${y2 - y1}px`;
  const sel = new Set(LC.base);
  for (const l of GR.linhas) { if (l.tipo !== 'f' || l.y > y2 || l.y + t < y1) continue; l.fotos.forEach((f, j) => { const x = j * (t + GR.gap); if (x < x2 && x + t > x1) sel.add(f.p); }); }
  if (sel.size !== A.sel.size || [...sel].some(q => !A.sel.has(q))) { A.sel = sel; pinta(true); rodape(); }
});
document.addEventListener('mouseup', () => {
  if (!LC.on) return; LC.on = false; if (!LC.vivo) return;
  LC.vivo = false; LC.t = Date.now(); document.body.classList.remove('lacando'); const lz = $('#laco'); if (lz) lz.remove();
  if (A.sel.size) A.foco = [...A.sel][A.sel.size - 1]; repinta();
});
document.addEventListener('click', e => { if (Date.now() - LC.t < 120) { e.stopPropagation(); e.preventDefault(); } }, true);   // o clique que fecha o laço não limpa a seleção

/* ---------- fotos arrastadas do Finder: entram no lote e são copiadas para a pasta dele ---------- */
const FOTO_EXT = /\.(jpe?g|png|tiff?|dng|arw|nef|cr2|cr3|raf|orf|rw2)$/i;
const deFora = e => !DR.pids && !DR.monte && e.dataTransfer && [...e.dataTransfer.types].includes('Files');
function pastaDoMonte(k) { const c = chave(k); if (c.tipo === 'pasta') return c.id; const B = A.E.albuns[c.id]; return B && B.de && A.pastas.some(P => P.s === B.de) ? B.de : null; }
function alvoFinder(e) {
  const t = e.target.closest ? e.target : null; if (!t) return null;
  const m = t.closest('[data-mk]'); if (m) return { el: m, k: m.dataset.mk };
  const M = t.closest('#grade') && !GR.mesa && monteAtual(); return M ? { el: $('#grade'), k: M.k } : null;
}
const limpaF = () => $$('.alvo-f').forEach(x => x.classList.remove('alvo-f'));
document.addEventListener('dragover', e => {
  if (!deFora(e)) return; e.preventDefault();                       // sem isto o navegador abriria a foto no lugar do app
  const a = alvoFinder(e); limpaF(); e.dataTransfer.dropEffect = 'copy'; if (a) a.el.classList.add('alvo-f');   // fora de um lote: pasta nova (chegada.js)
});
document.addEventListener('dragleave', e => { if (!e.relatedTarget) limpaF(); });
async function arquivosDe(dt) {
  const ent = [...(dt.items || [])].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean), soltos = [...(dt.files || [])], L = [];
  if (!ent.length) return soltos.filter(f => FOTO_EXT.test(f.name));
  const anda = async en => {
    if (en.isFile) { if (FOTO_EXT.test(en.name) && !en.name.startsWith('.')) L.push(await new Promise((ok, no) => en.file(ok, no))); return; }
    const r = en.createReader(); for (;;) { const lote = await new Promise((ok, no) => r.readEntries(ok, no)); if (!lote.length) break; for (const x of lote) await anda(x); }
  };
  for (const en of ent) { try { await anda(en); } catch (x) {} }
  return L.sort((a, b) => a.name.localeCompare(b.name));
}
document.addEventListener('drop', async e => {
  if (!deFora(e)) return; e.preventDefault(); limpaF();
  const a = alvoFinder(e); if (!a) return chegadaPastas(e.dataTransfer);
  const slug = pastaDoMonte(a.k); if (!slug) return aviso('Este lote não é uma pasta de fotos. Solte as fotos num lote que veio de uma pasta.');
  const lendo = arquivosDe(e.dataTransfer), nomeM = nomeDe(a.k), Fs = await lendo;      // a lista tem de ser pedida antes de qualquer espera
  if (!Fs.length) return aviso('Não achei fotos no que você soltou.');
  let ok = 0, rep = 0, erro = 0, pasta = ''; const pids = [];
  for (let i = 0; i < Fs.length; i++) {
    aviso(`Copiando ${i + 1} de ${Fs.length} para "${nomeM}"…`);
    try {
      const r = await fetch('/importa/' + encodeURIComponent(slug) + '?nome=' + encodeURIComponent(Fs[i].name), { method: 'POST', body: Fs[i] }), j = await r.json();
      if (j.repetida) rep++; else if (j.ok) { ok++; pids.push(j.pid); pasta = j.pasta; } else erro++;
    } catch (x) { erro++; }
  }
  if (ok) { await recarregaCatalogo(); if (chave(a.k).tipo === 'album') faz(`${pl(ok, 'foto nova', 'fotos novas')} em "${nomeM}"`, ['albuns'], () => poeNoMonte(a.k, pids), true); tudo(); }
  aviso([ok ? `${pl(ok, 'foto entrou', 'fotos entraram')} em "${nomeM}", copiada${ok === 1 ? '' : 's'} para ${pasta}` : '', rep ? `${pl(rep, 'já estava', 'já estavam')} lá` : '', erro ? `${pl(erro, 'não pôde ser lida', 'não puderam ser lidas')}` : ''].filter(Boolean).join(' · '));
});
