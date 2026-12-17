/* J.R.J · Arquivo (v3) · a lateral (arquivo, temas, álbuns, sugestões), os comandos, o menu e o teclado. */
'use strict';

function lado() {
  const E = A.E, f = A.fonte, ano = anoCtx(), ca = $('#c-anos'), cm = $('#c-montes'), r1 = ca.scrollTop, r2 = cm.scrollTop;
  const nAno = {}; let nFora = 0; A.pastas.forEach(P => P.fora ? nFora += P.fotos.length : nAno[P.ano] = (nAno[P.ano] || 0) + P.fotos.length);
  ca.innerHTML = `<a class="marca" data-ir="inicio/" title="Voltar ao início">${esc(CONF.nome)}<span>Arquivo</span></a>
    ${A.anos.map(a => `<a class="it an ${corAno(a)}${ano === a ? ' on' : ''}" data-ir="ano/${a}"><span>${a}</span><i>${nAno[a].toLocaleString('pt-BR')}</i></a>`).join('')}
    <a class="it an menor${f.tipo === 'tudo' ? ' on' : ''}" data-ir="tudo/"><span>Tudo</span></a>`;
  if (!ano) cm.innerHTML = `<h2 class="cm-t">Todo o arquivo</h2><p class="vz">Escolha um ano na coluna ao lado para ver os lotes dele.</p>`;
  else {
    const Ms = montesDe(ano), alvo = E.ui && E.ui.alvo;
    const item = M => {
      let sel = 0, ver = 0; M.fotos.forEach(x => { const w = E.flag[x.p]; w === 1 ? sel++ : w == null && ver++; }); const n = M.fotos.length;
      return `<a class="it mt${f.tipo === M.tipo && f.id === M.id ? ' on' : ''}${M.alb ? ' alb' : ''}" draggable="true" data-mk="${esc(M.k)}" data-solta="${esc(M.k)}" data-menu="${esc(M.k)}" title="${esc(M.nome)}. Arraste fotos para cá. Arraste este lote em cima de outro para juntar os dois."><span>${alvo === M.id ? '<b class="alv" title="Lote-alvo: a tecla B manda as fotos para cá">◉</b> ' : ''}${esc(M.nome)}</span><em>${n}</em><i>${M.alb ? `<u class="${sel > LIMITE ? 'muito' : ''}">álbum · ${sel} de ${LIMITE}</u>` : !n ? 'vazio' : ver ? `<b>${ver} por ver</b>${sel ? ' · ✓ ' + sel : ''}` : `✓ ${sel} selecionada${sel === 1 ? '' : 's'}`}</i></a>`;
    };
    const al = Ms.filter(M => M.alb), mo = Ms.filter(M => !M.alb);
    cm.innerHTML = `<h2 class="cm-t"><a data-ir="${ano === 'fora' ? 'fora/' : 'ano/' + esc(ano)}" title="Voltar para a mesa de lotes">${ano === 'fora' ? 'Fora do arquivo' : esc(ano)}</a></h2>
      <a class="it novo" data-solta="novoalbum:" data-ac="novoalbum">+ Lote novo</a>
      <h3>Lotes <i>${mo.length}</i></h3>${mo.map(M => feito(M.k) ? item(M).replace('class="it mt', 'class="it mt feito') : item(M)).join('')}`;
  }
  ca.scrollTop = r1; cm.scrollTop = r2;
  // quarta coluna: os álbuns (lotes fechados), pelo nome, com uma amostra
  const cb = $('#c-albuns'), r3 = cb.scrollTop, Bs = montesDe(ano || '*').filter(M => M.alb).sort((a, b) => a.nome.localeCompare(b.nome, 'pt'));
  cb.innerHTML = `${typeof atalhos === 'function' ? atalhos() : ''}<h2 class="cm-t">Álbuns</h2>
    <a class="it novo" data-solta="novoalb:" data-ac="novoalb">+ Álbum novo</a>
    ${Bs.map(M => { const S = M.fotos.filter(x => E.flag[x.p] === 1), n = S.length;
      return `<a class="alc${f.tipo === 'album' && f.id === M.id ? ' on' : ''}" draggable="true" data-mk="${esc(M.k)}" data-solta="${esc(M.k)}" data-menu="${esc(M.k)}" title="Arraste fotos para cá: elas entram no álbum já selecionadas."><div class="alc-p">${S.slice(0, 3).map(x => `<img src="${url(x, true)}" loading="lazy" draggable="false" alt="">`).join('') || '<em>vazio</em>'}</div><span>${esc(M.nome)}</span><i class="${n > LIMITE ? 'muito' : ''}">${n} de ${LIMITE}</i></a>`; }).join('')}
    <p class="vz">${Bs.length ? '' : 'Nenhum álbum' + (ano && ano !== 'fora' ? ' em ' + esc(ano) : '') + ' ainda. '}Arraste um lote para esta coluna para fechar como álbum.</p>`;
  cb.scrollTop = r3;
}
function abreMonte(k) { const c = chave(k); if (A.visao === 'lupa') lupaFecha(); vai(c.tipo, c.id); }
function volta() { const a = anoCtx(); if (A.visao === 'lupa') lupaFecha(); a === 'fora' ? vai('fora', '') : vai('ano', a || A.anos[0]); }
function tinderAbre(quieto) {   // uma foto por vez, a partir da primeira que falta ver
  const L = A.lista; if (!L.length) return quieto || aviso('Nenhuma foto aqui.');
  const p = L.find(x => A.E.flag[x.p] == null) || (!quieto && (A.F.get(A.foco) || L[0]));
  if (!quieto) { A.modo = 'tinder'; localStorage.setItem('arq-modo', 'tinder'); }
  if (p) lupaAbre(p.p);
}
function tinderSai() { A.modo = 'grade'; localStorage.setItem('arq-modo', 'grade'); lupaFecha(); }

/* ---------- comandos ---------- */
const pede = (t, v = '') => { const r = prompt(t, v); return r && r.trim() ? r.trim() : null; };
function renomeia(k) { const n = pede('Nome do lote', nomeDe(k)); if (!n) return; faz('Nome mudado', ['albuns'], () => { A.E.albuns[idDe(k)].nome = n; }, true); tudo(); }
function desmancha(k) {
  const c = chave(k), B = A.E.albuns[c.id]; if (c.tipo !== 'album' || !B) return aviso('Este lote é a própria pasta. Para esvaziar, arraste as fotos para outro.');
  if (!confirm(`Desmanchar "${B.nome}"?\nAs fotos voltam para as pastas de onde vieram, com as marcas que têm.`)) return;
  faz(`"${B.nome}" desmanchado`, ['albuns'], () => { delete A.E.albuns[c.id]; });
  A.fonte.id === c.id ? vai(B.ano === 'fora' ? 'fora' : 'ano', B.ano === 'fora' ? '' : B.ano || A.anos[0]) : tudo();
}
function fecha(k) {
  const pids = fotosDe(k); if (!pids.length) return aviso('Este lote está vazio.');
  let id; faz(`"${nomeDe(k)}" virou álbum`, ['albuns'], () => {
    id = idDe(k); const B = A.E.albuns[id]; B.alb = true;
    if (!B.ordenado) { B.itens = B.itens.filter(x => typeof x !== 'string').length ? B.itens : B.itens.slice().sort((a, b) => porData(A.F.get(a) || { p: a }, A.F.get(b) || { p: b })); B.ordenado = 1; }
  });
  if (A.visao === 'lupa') lupaFecha(); vai('album', id);
}
function reabre(id) { const B = A.E.albuns[id]; if (!B) return; faz(`"${B.nome}" reaberto`, ['albuns'], () => { B.alb = false; }); tudo(true); }
function comando(ac, el) {
  const E = A.E, f = A.fonte, M = monteAtual(), B = M && M.B, fe = fechado(), gi = el && el.closest && el.closest('[data-g]') ? +el.closest('[data-g]').dataset.g : null, G = gi != null ? A.grupos[gi] : null;
  switch (ac) {
    case 'desfazer': return desfaz();
    case 'selgrupo': A.sel = new Set(G.fotos.map(x => x.p)); A.foco = G.fotos[0] && G.fotos[0].p; A.ancora = A.foco; return repinta();
    case 'temagrupo': { const n = pede('Nome do lote', (M ? M.nome + ' · ' : '') + G.cab.t.replace(/ \d{4}$/, '')); if (n) { novoAlbum(n, G.fotos.map(x => x.p), M && M.ano !== 'fora' ? M.ano : G.fotos[0].pasta.ano); tudo(); } return; }
    case 'novoalbum': { const n = pede('Nome do lote novo', 'Lote novo'); if (n) { const pids = el && el.dataset && el.dataset.comsel ? ordenados(alvoPids()) : []; const id = novoAlbum(n, pids); pids.length ? tudo() : vai('album', id); } return; }
    case 'novoalb': { const n = pede('Nome do álbum novo', 'Álbum novo'); if (n) { const pids = el && el.dataset && el.dataset.comsel ? ordenados(alvoPids()) : []; const id = novoAlbum(n, pids, null, true); vai('album', id); } return; }
    case 'festrela': A.filtro.estrela = (A.filtro.estrela + 1) % 6; return tudo(true);
    case 'volta': return volta();
    case 'feito': { if (!M) return; const k = M.k, era = feito(k); faz(era ? `"${M.nome}" reaberto` : `"${M.nome}" fechado`, ['ui'], () => { const u = A.E.ui ||= {}; u.feitos ||= {}; era ? delete u.feitos[k] : u.feitos[k] = 1; }); return tudo(); }
    case 'ren': return M && renomeia(M.k);
    case 'apagar': return M && desmancha(M.k);
    case 'fechar': return M && fecha(M.k);
    case 'reabrir': return B && reabre(f.id);
    case 'lab': return fe && typeof revelaAbre === 'function' && revelaAbre(f.id);
    case 'tinder': return tinderAbre();
    case 'divgrupos': {
      if (!M) return; const g = grupoAtual(); if (g === 'nada' || g === 'estado') return aviso('Escolha primeiro em "Agrupar": por dia, por pasta ou por momento. Depois cada grupo vira um lote.');
      const pids = fotosDe(M.k), Gs = agrupaLista(pids.map(p => A.F.get(p)).filter(Boolean).sort(porData), g);
      if (Gs.length < 2) return aviso('Com este agrupamento as fotos ficam todas num grupo só.');
      if (Gs.length > 30 && !confirm(`Isto cria ${Gs.length} lotes. Continuar?`)) return;
      let primeiro = null;
      faz(`"${M.nome}" dividido em ${Gs.length} lotes`, ['albuns'], () => {
        tiraDeAlbuns(pids); if (M.tipo === 'album') delete E.albuns[M.id];
        Gs.forEach(G2 => { const id = novoId('a'); primeiro ||= id; E.albuns[id] = { nome: `${M.nome} · ${G2.cab.t.replace(/ \d{4}$/, '')}`, ano: M.ano, itens: G2.fotos.map(x => x.p), criado: hoje() }; });
      });
      return vai('album', primeiro);
    }
    case 'cap': {
      if (!fe) return; const n = pede('Nome do capítulo', 'Capítulo'); if (!n) return;
      faz(`Capítulo "${n}"`, ['albuns'], () => { const i = A.foco ? B.itens.indexOf(A.foco) : -1; B.itens.splice(i < 0 ? B.itens.length : i, 0, { cap: n }); }, true); return tudo();
    }
    case 'rencap': { if (!fe || !G || G.cab.cap == null) return; const n = pede('Nome do capítulo', G.cab.t); if (n) { faz('Capítulo renomeado', ['albuns'], () => { B.itens[G.cab.cap] = { cap: n }; }, true); tudo(); } return; }
    case 'apcap': { if (!fe || !G || G.cab.cap == null) return; faz('Capítulo tirado (as fotos ficam)', ['albuns'], () => { B.itens.splice(G.cab.cap, 1); }); return tudo(); }
    case 'divcap': {
      if (!fe) return; const Gs = A.grupos.filter(g => g.fotos.length && !(g.cab && g.cab.est)); if (Gs.length < 2) return aviso('Crie capítulos primeiro: cada capítulo vira um álbum.');
      let primeiro = null;
      faz(`"${B.nome}" dividido em ${Gs.length} álbuns`, ['albuns'], () => {
        const Gs0 = Gs; const resto = new Set(B.itens.filter(x => typeof x === 'string')); Gs0.forEach(g => g.fotos.forEach(x => resto.delete(x.p)));
        Gs.forEach((g, i) => { const id = novoId('a'); primeiro ||= id; E.albuns[id] = { nome: `${B.nome} · ${g.cab ? g.cab.t : 'Abertura'}`, ano: B.ano, itens: g.fotos.map(x => x.p), criado: hoje(), alb: true, ordenado: 1 }; });
        if (resto.size) E.albuns[novoId('a')] = { nome: `${B.nome} · fora do álbum`, ano: B.ano, itens: [...resto], criado: hoje() };   // as que não estavam selecionadas não se perdem
        delete E.albuns[f.id];
      });
      return vai('album', primeiro);
    }
    case 'divaqui': {
      if (!fe) return; const i = A.foco ? B.itens.indexOf(A.foco) : -1; if (i < 1) return aviso('Clique na foto que vai abrir o segundo álbum e tente de novo.');
      const id = novoId('a');
      faz(`"${B.nome}" dividido em dois`, ['albuns'], () => { E.albuns[id] = { nome: B.nome + ' II', ano: B.ano, itens: B.itens.splice(i), criado: hoje(), alb: true, ordenado: 1 }; });
      return vai('album', id);
    }
    case 'tirar': {
      const pids = alvoPids(); if (!pids.length || !B) return;
      faz(`${pl(pids.length, 'foto voltou', 'fotos voltaram')} para a pasta`, ['albuns'], () => tiraDeAlbuns(pids)); A.sel.clear(); return tudo();
    }
    case 'alvo': { const id = el.dataset.id; E.ui ||= {}; E.ui.alvo = E.ui.alvo === id ? null : id; grava(); lado(); rodape(); return aviso(E.ui.alvo ? `Lote-alvo: ${E.albuns[id].nome}. A tecla B manda as fotos para ele.` : 'Sem lote-alvo.'); }
    case 'poealvo': { const id = E.ui && E.ui.alvo; if (!id || !E.albuns[id]) return aviso('Escolha um lote-alvo: botão direito num lote, "Lote-alvo".'); poeNoMonte('album:' + id, alvoPids()); return tudo(); }
    case 'grade': if (A.visao === 'lupa') tinderSai(); return;
    case 'magnum': return mgAbre();
    case 'editor': return typeof edAbre === 'function' && edAbre();   // a proposta do editor (editor.js)
    case 'comparar': return compAbre();
    case 'ordem': return ordemComando(el);   // modo Ordem do álbum fechado e os botões da mesa (ordem.js)
    case 'ajuda': return ajuda();
  }
}
const ordenados = pids => { const s = new Set(pids); return A.lista.filter(x => s.has(x.p)).map(x => x.p); };
function flagTecla(v) {
  const pids = alvoPids(); if (!pids.length || LP.voa) return;
  const vai2 = () => { LP.voa = 0; marcaFlag(v, pids); depoisDeMarcar(pids); lado(); };
  const el = A.visao === 'lupa' && (v === 0 || v === 1) && $('#l-palco .l-q');
  if (el && el.animate) { LP.voa = 1; el.animate([{ translate: '0 0', opacity: 1 }, { translate: (v === 1 ? '' : '-') + '45% 0', opacity: 0 }], { duration: 150, easing: 'ease-in' }); setTimeout(vai2, 140); } else vai2();   // a foto sai para o lado: direita fica, esquerda sai
}

/* ---------- menu do botão direito ---------- */
function menu(x, y, itens) {
  let m = $('#menu'); m.innerHTML = itens.map((it, i) => it === '-' ? '<hr>' : it.h ? `<h4>${esc(it.h)}</h4>` : `<button data-i="${i}">${it.t}</button>`).join('');
  m._itens = itens; m.hidden = false; const r = m.getBoundingClientRect();
  m.style.left = Math.max(6, Math.min(x, innerWidth - r.width - 8)) + 'px'; m.style.top = Math.max(6, Math.min(y, innerHeight - r.height - 8)) + 'px';
}
function menuFoto(e, p) {
  if (!A.sel.has(p)) { A.sel.clear(); A.sel.add(p); A.foco = p; A.ancora = p; repinta(); }
  const pids = ordenados([...A.sel]), n = pids.length, E = A.E, f = A.fonte, um = n === 1, v = um ? E.flag[p] : undefined, F = A.F.get(p);
  const it = [{ h: pl(n, 'foto', 'fotos') },
    { t: (v === 1 ? '● ' : '') + '✓ Selecionar <kbd>P</kbd>', f: () => flagTecla(1) }, { t: (v === 0 ? '● ' : '') + '✕ Descartar (vai para a folha de contato) <kbd>X</kbd>', f: () => flagTecla(0) },
    { t: 'Limpar a marca <kbd>U</kbd>', f: () => flagTecla(null) }, { t: 'Remover (nem folha de contato) <kbd>R</kbd>', f: () => flagTecla(2) }, '-',
    { t: 'Ver grande <kbd>Espaço</kbd>', f: () => lupaAbre(p) }, { t: 'Revelar <kbd>E</kbd>', f: () => lupaAbre(p, true) }, '-',
    { t: 'Lote novo com ' + (um ? 'esta foto' : 'estas fotos') + '… <kbd>N</kbd>', f: () => comando('novoalbum', { dataset: { comsel: 1 } }) }];
  const a = anoCtx() || F.pasta.ano, Ms = montesDe(a).filter(M => !(M.tipo === f.tipo && M.id === f.id)).slice(0, 40);
  if (Ms.length) { it.push({ h: 'Mover para' }); Ms.forEach(M => it.push({ t: (M.alb ? '✓ ' : '') + esc(M.nome), f: () => { poeNoMonte(M.k, pids); tudo(); } })); }
  if (f.tipo === 'album') it.push('-', { t: 'Devolver para a pasta de origem <kbd>⌫</kbd>', f: () => comando('tirar') });
  menu(e.clientX, e.clientY, it);
}
function menuLado(e, k) {
  const c = chave(k), E = A.E, B = c.tipo === 'album' ? E.albuns[c.id] : null;
  const it = [{ h: nomeDe(k) }, { t: 'Abrir', f: () => abreMonte(k) }, { t: 'Renomear…', f: () => renomeia(k) }];
  it.push(B && B.alb ? { t: 'Reabrir (volta a ser lote)', f: () => reabre(c.id) } : { t: 'Fechar como álbum', f: () => fecha(k) });
  if (B) it.push({ t: (E.ui && E.ui.alvo === c.id ? '● ' : '') + 'Lote-alvo (a tecla B manda para cá)', f: () => comando('alvo', { dataset: { id: c.id } }) }, '-', { t: 'Desmanchar…', f: () => desmancha(k) });
  if (typeof foraMuda === 'function' && !(B && B.alb)) it.push('-', { t: foraEsta(k) ? 'Devolver ao arquivo' : 'Tirar do arquivo', f: () => foraMuda(k) });
  menu(e.clientX, e.clientY, it);
}

/* ---------- cliques ---------- */
document.addEventListener('click', e => {
  const m = $('#menu'); if (!m.hidden) { const b = e.target.closest('#menu button'); m.hidden = true; if (b) { const it = m._itens[+b.dataset.i]; it && it.f && it.f(); } e.preventDefault(); return; }
  const t = e.target;
  if (t.closest('#comp')) return compClique(e);
  if (t.closest('#ajuda')) { if (t.closest('[data-fecha]') || t.id === 'ajuda') $('#ajuda').hidden = true; return; }
  if (t.closest('#lupa')) return lupaClique(e);
  if (A.visao === 'lupa' && t.closest('[data-ir]')) lupaFecha();
  const s = t.closest('[data-abre]'); if (s) { e.preventDefault(); e.stopPropagation(); return abre(s.dataset.abre); }
  const ac = t.closest('[data-ac]'); if (ac) { e.preventDefault(); return comando(ac.dataset.ac, ac); }
  const mk = t.closest('[data-mk]'); if (mk) { e.preventDefault(); abreMonte(mk.dataset.mk); if (t.closest('[data-pilha="u"]')) tinderAbre(true); return; }   // a pilha por ver abre direto no Triagem
  const ir = t.closest('[data-ir]'); if (ir) { e.preventDefault(); const [tp, ...r] = ir.dataset.ir.split('/'); return vai(tp, r.join('/')); }
  const fl = t.closest('[data-filtro]'); if (fl) { A.filtro.flag = fl.dataset.filtro; return tudo(true); }
  const c = t.closest('.c[data-p]'); if (c) return clicaFoto(c.dataset.p, e);
  if (t.closest('#pista') || t.id === 'grade') { if (A.sel.size) { A.sel.clear(); repinta(); } }
});
document.addEventListener('dblclick', e => { const c = e.target.closest('.c[data-p]'); if (c && !e.target.closest('#lupa')) lupaAbre(c.dataset.p); });
document.addEventListener('contextmenu', e => {
  const c = e.target.closest('.c[data-p]'), l = e.target.closest('[data-menu]');
  if (c) { e.preventDefault(); menuFoto(e, c.dataset.p); } else if (l) { e.preventDefault(); menuLado(e, l.dataset.menu); } else if (e.target.closest('#lupa')) { e.preventDefault(); if (A.foco) menuFoto(e, A.foco); }
});
document.addEventListener('change', e => { const g = e.target.closest('[data-grupo]'); if (g) { A.grupo[A.fonte.tipo === 'album' ? 'pasta' : A.fonte.tipo] = g.value; tudo(true); } });
document.addEventListener('input', e => {
  const t = e.target.closest('[data-tam]'); if (!t) return;
  A.tam = +t.value; localStorage.setItem('arq-tam', A.tam); const foco = A.foco || (A.lista[0] && A.lista[0].p); leiaute(); if (foco) mostra(foco); pinta(true);
});
addEventListener('resize', () => { leiaute(); pinta(true); });

/* ---------- teclado ---------- */
addEventListener('keydown', e => {
  if (e.target.closest && e.target.closest('input:not([type=range]),textarea,select')) return;
  if (!$('#menu').hidden && e.key === 'Escape') { $('#menu').hidden = true; return; }
  const k = e.key, K = k.length === 1 ? k.toLowerCase() : k, cmd = e.metaKey || e.ctrlKey, lupa = A.visao === 'lupa';
  const pára = () => { e.preventDefault(); };
  if (cmd && K === 'z') { pára(); return desfaz(); }
  if (cmd && K === 'a') { pára(); A.sel = new Set(A.lista.map(x => x.p)); return repinta(); }
  if (cmd && e.shiftKey && K === 'c') { pára(); return ajCopia(); }
  if (cmd && e.shiftKey && K === 'v') { pára(); return ajCola(); }
  if (cmd || e.altKey) return;
  if (K === 'p' || K === 's') { pára(); return flagTecla(1); }
  if (K === 'x' || K === 'd') { pára(); return flagTecla(0); }
  if (K === 'u') { pára(); return flagTecla(null); }
  if (K === 'r') { pára(); return flagTecla(2); }
  if (/^[0-5]$/.test(K)) { pára(); marcaEstrela(+K); return repinta(); }
  if (/^Arrow/.test(K) && e.target.matches && e.target.matches('input[type=range]')) return;
  if (lupa && K === 'ArrowRight') { pára(); return flagTecla(1); }      // Triagem: → seleciona, ← descarta, ⌫ volta
  if (lupa && K === 'ArrowLeft') { pára(); return flagTecla(0); }
  if (lupa && K === 'Backspace') { pára(); return anda(-1); }
  if (K === 'ArrowRight') { pára(); return anda(1, e.shiftKey); }
  if (K === 'ArrowLeft') { pára(); return anda(-1, e.shiftKey); }
  if (K === 'ArrowDown') { pára(); return anda(lupa ? 1 : GR.cols, e.shiftKey); }
  if (K === 'ArrowUp') { pára(); return anda(lupa ? -1 : -GR.cols, e.shiftKey); }
  if (!$('#comp').hidden) { if (K === 'Escape' || K === ' ') { pára(); compFecha(); } return; }
  if ((K === ' ' || K === 'Enter') && !lupa && A.sel.size >= 2 && A.sel.size <= 6) { pára(); return compAbre(); }
  if (K === ' ' || K === 'Enter') { pára(); return lupa ? tinderSai() : A.foco ? lupaAbre(A.foco) : A.lista[0] && lupaAbre(A.lista[0].p); }
  if (K === 'Escape') { pára(); if (lupa) return tinderSai(); if (A.sel.size) { A.sel.clear(); return repinta(); } return monteAtual() ? volta() : null; }
  if (K === 'e') { pára(); return lupa ? lupaRevelar() : A.foco && lupaAbre(A.foco, true); }
  if (K === 'g') { pára(); return lupa && tinderSai(); }
  if (K === 't') { pára(); return lupa ? tinderSai() : tinderAbre(); }
  if (K === 'n') { pára(); return comando('novoalbum', { dataset: { comsel: 1 } }); }
  if (K === 'b') { pára(); return comando('poealvo'); }
  if (K === 'c' && fechado()) { pára(); return comando('cap'); }
  if (K === 'Backspace' || K === 'Delete') { pára(); return comando('tirar'); }
  if (K === '\\' && lupa) { pára(); return lupaAntes(true); }
});
addEventListener('keyup', e => { if (e.key === '\\' && A.visao === 'lupa') lupaAntes(false); });

/* ---------- comparar lado a lado (2 a 6 fotos na mão) ---------- */
function compAbre() {
  const L = ordenados([...A.sel]).slice(0, 6); if (L.length < 2) return aviso('Pegue de 2 a 6 fotos para comparar.');
  A.comp = L; $('#comp').hidden = false; compPinta();
}
function compPinta() {
  const E = A.E, n = A.comp.length;
  $('#comp').innerHTML = `<header><button data-c="fecha">← Grade <kbd>Esc</kbd></button><span>Clique na foto para selecionar. As outras você descarta no ✕.</span><span class="esp"></span><button data-c="resto">Selecionar as marcadas e descartar o resto</button></header>
    <div class="cp-g" style="--n:${n <= 3 ? n : Math.ceil(n / 2)}">${A.comp.map(p => { const f = A.F.get(p), v = E.flag[p]; return `<figure class="${v === 1 ? 'f1' : v === 0 ? 'f0' : ''}" data-cp="${esc(p)}"><div><img src="${url(f, false)}" alt=""></div><figcaption><button class="${v === 0 ? 'on' : ''}" data-c="x">✕ Descartar</button><span>${esc(f.nota)}</span><button class="s${v === 1 ? ' on' : ''}" data-c="s">✓ Selecionar</button></figcaption></figure>`; }).join('')}</div>`;
}
function compFecha() { $('#comp').hidden = true; A.comp = null; tudo(); }
function compClique(e) {
  const b = e.target.closest('[data-c]'), fg = e.target.closest('[data-cp]'), p = fg && fg.dataset.cp, E = A.E;
  if (b && b.dataset.c === 'fecha') return compFecha();
  if (b && b.dataset.c === 'resto') { const sim = A.comp.filter(x => E.flag[x] === 1); if (!sim.length) return aviso('Selecione pelo menos uma antes.'); marcaFlag(0, A.comp.filter(x => E.flag[x] !== 1)); return compFecha(); }
  if (!p) return;
  const v = b && b.dataset.c === 'x' ? (E.flag[p] === 0 ? null : 0) : (E.flag[p] === 1 ? null : 1);
  marcaFlag(v, [p]); compPinta();
}
function ajuda() { $('#ajuda').hidden = false; }
