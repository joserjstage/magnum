/* J.R.J · Arquivo (v3) · Contato: a passada dura no álbum fechado.
   A sequência do álbum vira folha de contato em tiras de filme. O lápis vermelho marca as que ficam.
   A marca é a estrela (A.E.star): 1 fica, 2 forte, 3 abertura. O corte põe flag 0 nas não marcadas:
   elas saem da sequência e continuam no álbum, na faixa Descartadas. Nada some, tudo se desfaz. */
'use strict';
const MG = { on: false, id: null, foco: null, so: false, du: null, corte: null, tam: +(localStorage.getItem('arq-mg-tam') || 132) };
const MG_LADO = 5;                                   // respiro entre quadros, em px (a borda do filme está no CSS)
const MG_COR = ['#e3412b', '#ea5a2a', '#d93a32'];    // lápis dermatográfico
const MG_NOME = ['sem marca', 'fica', 'forte', 'abertura'];

const mgNv = p => Math.min(3, A.E.star[p] || 0);
const mgAlbum = () => A.E.albuns[MG.id];
function mgAlvo() { const u = A.E.ui || {}, n = u.mgAlvo && +u.mgAlvo[MG.id]; return n > 0 ? n : LIMITE; }
function mgSeq(soMarcadas) {   // a sequência do álbum (sem descartadas nem removidas), na ordem do José; cap = capítulo que abre naquela foto
  const B = mgAlbum(), R = []; if (!B) return R; let cap = null;
  for (const x of B.itens) {
    if (typeof x !== 'string') { cap = x.cap; continue; }
    const f = A.F.get(x), v = A.E.flag[x]; if (!f || v === 0 || v === 2) continue;
    if (soMarcadas && !mgNv(x)) continue;
    R.push({ f, cap }); cap = null;
  }
  return R;
}
const mgVista = () => mgSeq(MG.so);
function mgConta() {
  const S = mgSeq(false), B = mgAlbum(); let m = 0, d = 0; S.forEach(x => mgNv(x.f.p) && m++);
  if (B) B.itens.forEach(x => typeof x === 'string' && A.E.flag[x] === 0 && d++);
  return { n: S.length, m, d, alvo: mgAlvo() };
}

/* ---------- o traço: cera de lápis, à mão (a mesma conta da prova de contato do app antigo, em px) ---------- */
function mgRand(seed) { let h = 2166136261; for (const c of String(seed)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; }; }
const mgF = x => x.toFixed(1);
function mgRisco(pts, r, j, omax) {   // retângulo à mão: cada lado é um traço que passa um pouco da quina
  let d = '';
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i], b = pts[(i + 1) % pts.length], dx = b[0] - a[0], dy = b[1] - a[1], om = omax / (Math.hypot(dx, dy) || 1), o1 = Math.min(.03 + r() * .07, om), o2 = Math.min(.03 + r() * .09, om);
    const sx = a[0] - dx * o1 + (r() - .5) * j, sy = a[1] - dy * o1 + (r() - .5) * j, ex = b[0] + dx * o2 + (r() - .5) * j, ey = b[1] + dy * o2 + (r() - .5) * j;
    d += `M${mgF(sx)} ${mgF(sy)}Q${mgF((sx + ex) / 2 + (r() - .5) * j * 1.6)} ${mgF((sy + ey) / 2 + (r() - .5) * j * 1.6)} ${mgF(ex)} ${mgF(ey)}`;
  }
  return d;
}
function mgEstrela(cx, cy, R, r) {   // estrela de cinco pontas num traço só, torta como sai da mão
  const a0 = -Math.PI / 2 + (r() - .5) * .5; let d = '';
  for (let i = 0; i <= 5; i++) { const t = a0 + i * 4 * Math.PI / 5, k = R * (1 + (r() - .5) * .22); d += (i ? 'L' : 'M') + mgF(cx + k * Math.cos(t)) + ' ' + mgF(cy + k * Math.sin(t)); }
  return d;
}
function mgLapis(p, W, H, nv) {
  if (!nv) return '';
  const r = mgRand(MG.id + p), col = MG_COR[Math.floor(r() * MG_COR.length)], sw = 2.3 + r() * .9, m = 3;
  const q = e => [[-e, -e], [W + e, -e], [W + e, H + e], [-e, H + e]];
  const d1 = mgRisco(q(m), r, 2.4, 6);
  let s = `<path d="${d1}" stroke-width="${mgF(sw)}" opacity=".92"/><path d="${d1}" stroke-width="${mgF(sw * .5)}" opacity=".45" transform="translate(${mgF((r() - .5) * 1.6)} ${mgF((r() - .5) * 1.6)})"/>`;
  if (nv >= 2) s += `<path d="${mgRisco(q(m + 3.5), r, 3, 6)}" stroke-width="${mgF(sw * .85)}" opacity=".85"/>`;   // forte: segunda passada do lápis
  if (nv >= 3) { const R = Math.max(9, Math.min(18, H * .13)); s += `<path d="${mgEstrela(W - R - 5, R + 6, R, r)}" stroke-width="${mgF(sw * .8)}" opacity=".95"/>`; }   // abertura: estrela no canto
  return `<svg class="mg-l" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" fill="none" stroke="${col}" stroke-linecap="round" stroke-linejoin="round"><g filter="url(#mg-cera)">${s}</g></svg>`;
}

/* ---------- a folha ---------- */
function mgQuadro(x, n, i) {
  const f = x.f, p = f.p, h = MG.tam, r = Math.max(.4, Math.min(3.2, (f.w || 3) / (f.h || 2))), W = Math.round(h * r), nv = mgNv(p);
  const num = String(f.id).replace(/\.\w+$/, '').slice(-5);
  return `<div class="mg-q${nv ? ' n' + nv : ''}${MG.foco === p ? ' foco' : ''}" data-mp="${esc(p)}" style="width:${W + 2 * MG_LADO}px" title="${esc(f.nota)}${f.dt ? ' · ' + dia(f.dt) : ''}${nv ? ' · ' + MG_NOME[nv] : ''}">
    ${i % 4 === 0 ? `<span class="mg-e t">${esc(CONF.nome)} · ${esc(f.pasta.t)}</span>` : ''}<div class="mg-j" style="width:${W}px;height:${h}px"><img src="${url(f, h <= 230)}" style="${ajGiro(f)}" loading="lazy" draggable="false" alt=""></div>
    <span class="mg-e n">▸ ${n}</span><span class="mg-e a">${esc(num)}</span>${mgLapis(p, W, h, nv)}
  </div>`;
}
function mgCria() {
  if ($('#magnum')) return;
  document.body.insertAdjacentHTML('beforeend', `<div id="magnum" hidden>
    <svg class="mg-defs" width="0" height="0" aria-hidden="true"><defs><filter id="mg-cera" x="-12%" y="-12%" width="124%" height="124%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="2" seed="5" result="w"/><feDisplacementMap in="SourceGraphic" in2="w" scale="2.4" xChannelSelector="R" yChannelSelector="G" result="d"/>
      <feTurbulence type="fractalNoise" baseFrequency=".85 1.05" numOctaves="2" seed="13" result="g"/><feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.8 0 0 0 -.35" result="gm"/>
      <feComposite in="d" in2="gm" operator="arithmetic" k1=".8" k2=".38" k3="0" k4="0" result="c"/><feGaussianBlur in="c" stdDeviation=".25"/></filter></defs></svg>
    <header id="mg-b"></header><div id="mg-f" tabindex="-1"></div><footer id="mg-p"></footer></div>`);
  const el = $('#magnum');
  el.addEventListener('click', mgClique);
  el.addEventListener('input', e => {
    const t = e.target;
    if (t.matches('[data-mg-tam]')) { MG.tam = +t.value; localStorage.setItem('arq-mg-tam', MG.tam); mgFolha(); return mgMostra(); }
    if (t.matches('[data-mg-alvo]')) { const n = Math.floor(+t.value), u = A.E.ui ||= {}; u.mgAlvo ||= {}; if (n > 0 && n !== LIMITE) u.mgAlvo[MG.id] = n; else delete u.mgAlvo[MG.id]; grava(); mgPlacar(); }
  });
  el.addEventListener('contextmenu', e => { e.preventDefault(); e.stopPropagation(); });
  $('#comp').addEventListener('click', e => { if (!MG.du) return; e.stopPropagation(); e.preventDefault(); const b = e.target.closest('[data-mgd]'); if (b) mgDuAc(b.dataset.mgd); });
}
function mgAbre() {
  if (!fechado()) return aviso('O Contato é para álbum fechado. Feche o lote como álbum primeiro.');
  mgCria(); if (A.visao === 'lupa') lupaFecha();
  MG.id = A.fonte.id; MG.so = false; MG.du = null; MG.corte = null;
  const S = mgSeq(false); if (!S.length) return aviso('Este álbum não tem fotos na sequência.');
  MG.foco = S.some(x => x.f.p === A.foco) ? A.foco : S[0].f.p; MG.on = true;
  $('#magnum').hidden = false; document.body.classList.add('no-magnum'); mgPinta(); $('#mg-f').scrollTop = 0; mgMostra();
}
function mgSome() { MG.on = false; $('#magnum').hidden = true; document.body.classList.remove('no-magnum'); }
function mgFecha() {
  if (!MG.on) return; if (MG.du) mgDuFecha(true);
  mgSome();
  if (MG.foco && A.F.has(MG.foco)) { A.foco = MG.foco; A.sel.clear(); A.sel.add(MG.foco); A.ancora = MG.foco; }
  tudo(); if (A.foco && GR.pos.has(A.foco)) { mostra(A.foco); pinta(true); }
}
function mgSinc() {   // o estado mudou por fora (desfazer, outra janela): a folha acompanha; se o álbum deixou de existir, saio
  const B = mgAlbum(), f = A.fonte;
  if (!B || !B.alb || f.tipo !== 'album' || f.id !== MG.id) { if (MG.du) mgDuFecha(true); return mgSome(); }
  mgPinta(); if (MG.du) mgDuPinta();
}
function mgPinta() { mgBarra(); mgFolha(); }
function mgBarra() {
  const B = mgAlbum() || {};
  $('#mg-b').innerHTML = `<button data-mg="sai" title="Voltar para o álbum">← Álbum <kbd>Esc</kbd></button>
    <div class="mg-t"><b>Contato</b><small>${esc(B.nome || '')} · folha de contato</small></div>
    <div class="mg-pl"><span class="mg-c"><b id="mg-n"></b><i>na sequência</i></span><span class="mg-c v"><b id="mg-m"></b><i>marcadas</i></span>
      <label class="mg-c al" title="Quantas fotos o álbum deve ter. O padrão é ${LIMITE} por volume."><input type="number" min="1" max="999" step="1" value="${mgAlvo()}" data-mg-alvo><i>alvo</i></label>
      <span class="mg-med" title="Marcadas contra o alvo"><u id="mg-u"></u><s></s></span><span id="mg-d"></span></div>
    <span class="esp"></span>
    <button data-mg="so" id="mg-so" title="Mostra só as marcadas, na ordem: é a sequência que fica depois do corte">Só as marcadas <kbd>F</kbd></button>
    <button data-mg="duelo" title="A foto em foco contra a vizinha da direita">Duelo <kbd>D</kbd></button>
    <label class="mg-tm">Tamanho <input type="range" min="84" max="320" step="4" value="${MG.tam}" data-mg-tam></label>
    <button data-mg="desfaz" id="mg-z" hidden>Desfazer o corte</button>
    <button class="corta" data-mg="corta" id="mg-k" title="As não marcadas saem da sequência e vão para a faixa Descartadas do álbum. Nada some.">Cortar para as marcadas</button>`;
  $('#mg-p').innerHTML = `<span><kbd>←</kbd><kbd>→</kbd><kbd>↑</kbd><kbd>↓</kbd> andar</span><span><kbd>1</kbd> fica</span><span><kbd>2</kbd> forte</span><span><kbd>3</kbd> abertura</span><span><kbd>0</kbd> tira a marca</span><span>clique marca e desmarca</span><span><kbd>D</kbd> duelo com a vizinha</span><span><kbd>F</kbd> só as marcadas</span><span><kbd>⌘Z</kbd> desfazer</span><span class="esp"></span><span id="mg-desc"></span>`;
  mgPlacar();
}
function mgPlacar() {
  const c = mgConta(), dif = c.m - c.alvo, fora = c.n - c.m, set = (id, t) => { const el = $(id); if (el) el.textContent = t; };
  set('#mg-n', c.n); set('#mg-m', c.m);
  const d = $('#mg-d'); if (d) { d.textContent = !c.m ? 'nenhuma marcada ainda' : dif > 0 ? `${dif} acima do alvo` : dif < 0 ? `cabem mais ${-dif}` : 'no alvo'; d.className = dif > 0 ? 'muito' : dif === 0 && c.m ? 'certo' : ''; }
  const u = $('#mg-u'); if (u) { u.style.width = Math.min(100, c.m / c.alvo * 66.6667).toFixed(1) + '%'; u.className = dif > 0 ? 'muito' : ''; }   // o risco do alvo fica a dois terços da régua
  const k = $('#mg-k'); if (k) { k.disabled = !c.m || !fora; k.textContent = c.m && fora ? `Cortar para as marcadas · ${pl(fora, 'sai', 'saem')}` : 'Cortar para as marcadas'; }
  const z = $('#mg-z'); if (z) z.hidden = !(MG.corte && A.desf[A.desf.length - 1] === MG.corte);
  const so = $('#mg-so'); if (so) so.classList.toggle('on', MG.so);
  set('#mg-desc', c.d ? `${pl(c.d, 'descartada', 'descartadas')} na faixa de baixo do álbum` : '');
}
function mgFolha() {
  const L = mgVista(), el = $('#mg-f'), top = el.scrollTop;
  if (MG.foco && !L.some(x => x.f.p === MG.foco) && L[0]) MG.foco = L[0].f.p;
  let h = '', i = 0;
  L.forEach((x, k) => { if (x.cap != null) { h += `<h3 class="mg-cap">${esc(x.cap)}</h3>`; i = 0; } h += mgQuadro(x, k + 1, i++); });
  el.style.setProperty('--h', MG.tam + 'px');
  el.innerHTML = h ? `<div class="mg-s">${h}</div>` : `<p class="mg-nada">${MG.so ? 'Nenhuma marcada ainda. Ande com as setas e aperte 1 na foto que fica.' : 'Nenhuma foto na sequência.'}</p>`;
  el.scrollTop = top; mgPlacar();
}
const mgEl = p => $$('#mg-f .mg-q').find(q => q.dataset.mp === p);
function mgMostra() { const q = MG.foco && mgEl(MG.foco); if (q && q.scrollIntoView) q.scrollIntoView({ block: 'nearest' }); }
function mgTroca(p) {   // repinta um quadro só (marcar não pode sacudir a folha inteira)
  if (MG.so) return mgFolha();
  const q = mgEl(p), L = mgVista(), k = L.findIndex(x => x.f.p === p); if (!q || k < 0) return mgFolha();
  let i = 0; for (let j = k; j > 0 && L[j].cap == null; j--) i++;
  q.outerHTML = mgQuadro(L[k], k + 1, i); mgPlacar();
}
function mgFoco(p) {
  if (!p || p === MG.foco) return; const a = MG.foco && mgEl(MG.foco), b = mgEl(p);
  if (a) a.classList.remove('foco'); if (b) b.classList.add('foco'); MG.foco = p; mgMostra();
}
function mgAnda(d, vert) {
  const Q = $$('#mg-f .mg-q'); if (!Q.length) return; const i = Q.findIndex(q => q.dataset.mp === MG.foco); if (i < 0) return mgFoco(Q[0].dataset.mp);
  if (!vert) return mgFoco(Q[Math.max(0, Math.min(Q.length - 1, i + d))].dataset.mp);
  const r0 = Q[i].getBoundingClientRect(), cx = r0.left + r0.width / 2; let y = null, melhor = -1, dist = 1e9;   // a tira de cima ou de baixo, no quadro mais alinhado
  for (let j = i + d; j >= 0 && j < Q.length; j += d) {
    const r = Q[j].getBoundingClientRect(); if (Math.abs(r.top - r0.top) < 4) continue;
    if (y == null) y = r.top; else if (Math.abs(r.top - y) > 4) break;
    const k = Math.abs(r.left + r.width / 2 - cx); if (k < dist) { dist = k; melhor = j; }
  }
  if (melhor >= 0) mgFoco(Q[melhor].dataset.mp);
}

/* ---------- marcar e cortar ---------- */
function mgMarca(n, p = MG.foco) {
  if (!p || !A.F.has(p) || mgNv(p) === n) return;
  faz(n ? `Marcada: ${MG_NOME[n]}` : 'Marca tirada', ['star'], () => { n ? A.E.star[p] = n : delete A.E.star[p]; }, true);
  mgTroca(p);
}
function mgCorta() {
  const S = mgSeq(false), fora = S.filter(x => !mgNv(x.f.p)).map(x => x.f.p), fica = S.length - fora.length;
  if (!fica) return aviso('Marque primeiro as que ficam.');
  if (!fora.length) return aviso('Todas as fotos da sequência estão marcadas. Nada para cortar.');
  faz(`Corte Contato: ${pl(fica, 'fica', 'ficam')}, ${pl(fora.length, 'foi', 'foram')} para Descartadas`, ['flag'], () => { fora.forEach(p => { A.E.flag[p] = 0; }); });
  MG.corte = A.desf[A.desf.length - 1]; MG.so = false; tudo(); $('#mg-f').scrollTop = 0; mgMostra();
}
function mgClique(e) {
  e.stopPropagation();
  const t = e.target, b = t.closest('[data-mg]');
  if (b) {
    const ac = b.dataset.mg;
    if (ac === 'sai') return mgFecha();
    if (ac === 'so') { MG.so = !MG.so; mgFolha(); return mgMostra(); }
    if (ac === 'duelo') return mgDuAbre();
    if (ac === 'corta') return mgCorta();
    if (ac === 'desfaz') return desfaz();
    return;
  }
  const q = t.closest('.mg-q'); if (!q) return;
  const p = q.dataset.mp; mgFoco(p); mgMarca(mgNv(p) ? 0 : 1, p);
}

/* ---------- duelo: duas vizinhas parecidas, lado a lado; a que fica ganha a marca, a outra perde ---------- */
function mgDuAbre() {
  const L = mgVista(), i = L.findIndex(x => x.f.p === MG.foco); if (L.length < 2 || i < 0) return aviso('O duelo precisa de duas fotos.');
  MG.du = i < L.length - 1 ? [L[i].f.p, L[i + 1].f.p] : [L[i - 1].f.p, L[i].f.p];
  const c = $('#comp'); c.classList.add('mg-du'); c.hidden = false; mgDuPinta();
}
function mgDuPinta() {
  const S = mgSeq(false), num = p => S.findIndex(x => x.f.p === p) + 1;
  if (!MG.du.every(p => num(p) > 0)) return mgDuFecha();
  $('#comp').innerHTML = `<header><button data-mgd="sai">← Folha <kbd>Esc</kbd></button><span>Duelo: qual das duas fica? <kbd>←</kbd> a da esquerda <kbd>→</kbd> a da direita <kbd>↓</kbd> as duas <kbd>↑</kbd> nenhuma <kbd>Espaço</kbd> pula</span><span class="esp"></span><button data-mgd="duas">Ficam as duas</button><button data-mgd="nenhuma">Nenhuma</button><button data-mgd="pula">Pular</button></header>
    <div class="cp-g" style="--n:2">${MG.du.map((p, k) => { const f = A.F.get(p), nv = mgNv(p); return `<figure class="${nv ? 'f1' : ''}" data-mgd="${k ? 'dir' : 'esq'}"><div><img src="${url(f, false)}" alt=""></div><figcaption><span>▸ ${num(p)} · ${esc(f.nota)}</span><span class="mg-dn">${nv ? MG_NOME[nv] : ''}</span><button class="s${nv ? ' on' : ''}" data-mgd="${k ? 'dir' : 'esq'}">Fica esta <kbd>${k ? '→' : '←'}</kbd></button></figcaption></figure>`; }).join('')}</div>`;
}
function mgDuFecha(quieto) {
  const c = $('#comp'); c.hidden = true; c.classList.remove('mg-du'); c.innerHTML = '';
  if (!MG.du) return; const p = MG.du.find(x => mgNv(x)) || MG.du[0]; MG.du = null;
  if (!quieto) { mgFolha(); if (mgVista().some(x => x.f.p === p)) mgFoco(p); mgMostra(); }
}
function mgDuAc(ac) {
  if (ac === 'sai') return mgDuFecha();
  const [a, b] = MG.du, L = mgVista(), ib = L.findIndex(x => x.f.p === b), n1 = L[ib + 1] && L[ib + 1].f.p, n2 = L[ib + 2] && L[ib + 2].f.p;
  const fica = { esq: [a], dir: [b], duas: [a, b], nenhuma: [], pula: null }[ac]; if (fica === undefined) return;
  if (fica) {
    const muda = [a, b].some(p => fica.includes(p) ? !mgNv(p) : mgNv(p));
    if (muda) faz(ac === 'duas' ? 'Duelo: ficam as duas' : ac === 'nenhuma' ? 'Duelo: nenhuma fica' : 'Duelo: fica uma, a outra perde a marca', ['star'], () => { [a, b].forEach(p => { if (fica.includes(p)) { if (!A.E.star[p]) A.E.star[p] = 1; } else delete A.E.star[p]; }); }, true);
  }
  const par = ac === 'esq' ? [a, n1] : ac === 'nenhuma' ? [n1, n2] : [b, n1];   // a que ficou enfrenta a vizinha seguinte
  if (!par[0] || !par[1]) { mgDuFecha(); return aviso('Fim da folha.'); }
  MG.du = par; mgPlacar(); mgDuPinta();
}

/* ---------- teclado: com o Contato aberto, as teclas são dele ---------- */
addEventListener('keydown', e => {
  if (!MG.on) return;
  const t = e.target, campo = t && t.closest && t.closest('input:not([type=range]),textarea,select');
  const k = e.key, K = k.length === 1 ? k.toLowerCase() : k, cmd = e.metaKey || e.ctrlKey;
  e.stopImmediatePropagation();
  if (campo) { if (K === 'Enter' || K === 'Escape') { e.preventDefault(); campo.blur(); } return; }
  if (cmd && K === 'z') { e.preventDefault(); return desfaz(); }
  if (cmd || e.altKey) return;
  if (/^Arrow/.test(K) && t && t.matches && t.matches('input[type=range]')) return;
  const sim = () => e.preventDefault();
  if (MG.du) {
    if (K === 'ArrowLeft') { sim(); return mgDuAc('esq'); }
    if (K === 'ArrowRight') { sim(); return mgDuAc('dir'); }
    if (K === 'ArrowDown') { sim(); return mgDuAc('duas'); }
    if (K === 'ArrowUp') { sim(); return mgDuAc('nenhuma'); }
    if (K === ' ') { sim(); return mgDuAc('pula'); }
    if (K === 'Escape' || K === 'd' || K === 'Enter') { sim(); return mgDuFecha(); }
    return;
  }
  if (K === 'ArrowRight') { sim(); return mgAnda(1); }
  if (K === 'ArrowLeft') { sim(); return mgAnda(-1); }
  if (K === 'ArrowDown') { sim(); return mgAnda(1, true); }
  if (K === 'ArrowUp') { sim(); return mgAnda(-1, true); }
  if (/^[0-3]$/.test(K)) { sim(); return mgMarca(+K); }
  if (K === 'f') { sim(); MG.so = !MG.so; mgFolha(); return mgMostra(); }
  if (K === 'd' || K === ' ' || K === 'Enter') { sim(); return mgDuAbre(); }
  if (K === 'Escape') { sim(); return mgFecha(); }
}, true);

/* a folha acompanha tudo o que repinta o app (desfazer pelo aviso, recarga por outra janela) */
{ const tudo0 = tudo; tudo = function (...a) { const r = tudo0.apply(this, a); if (MG.on) mgSinc(); return r; }; }
