/* J.R.J · Arquivo (v3) · o livro: a fonte do álbum revelado (livro.py imprime o livro do app antigo).
   Fica em B.txt.fonte; sem escolha vale Cormorant Garamond. Gancho fora daqui: lvFicha(t) no fim de mzFicha() em mesa.js. */
'use strict';
const LV_FONTES = [['cormorant', 'Cormorant Garamond'], ['garamond', 'EB Garamond'], ['baskerville', 'Libre Baskerville'], ['newsreader', 'Newsreader'], ['lato', 'Lato']];
function lvFicha(t) {
  const v = LV_FONTES.some(f => f[0] === (t || {}).fonte) ? t.fonte : 'cormorant';
  return `<label class="mz-fl lv-fl"><span>Fonte</span><select data-lv="fonte">${LV_FONTES.map(([k, n]) => `<option value="${k}"${k === v ? ' selected' : ''}>${n}</option>`).join('')}</select></label>`;
}
document.addEventListener('change', e => {
  const t = e.target.closest && e.target.closest('#mzfi [data-lv="fonte"]'), B = typeof mzB === 'function' && mzB(); if (!t || !B) return;
  const v = t.value === 'cormorant' ? '' : t.value; if (v === ((B.txt || {}).fonte || '')) return;
  mzGrava('Fonte', () => mzTxtPoe(B, 'fonte', v));
});

/* ---------- o Laboratório: um envelope por álbum fechado (rota 'lab') ----------
   Cada envelope diz o que já está na pasta (PDF, PDF leve, imagens, folhas de contato) e tem dois serviços: Revelar e Exportar imagens.
   Ganchos fora daqui: labLado() em lado(), laboratorio() no fim de tudo() e a rota 'lab' em le() (index.html). */
const LB = { on: false, d: null, t: null, vez: 0, ocup: new Set() };
const lbVivo = e => e.estado === 'na fila' || e.estado === 'revelando';
const lbData = t => t ? new Date(t * 1000).toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' }) : '–';
function labLado() {
  const n = Object.values(A.E.albuns || {}).filter(B => B.alb).length;
  return `<a class="it an lb-ir${A.fonte.tipo === 'lab' ? ' on' : ''}" data-ir="lab/"><span>Laboratório</span>${n ? `<i>${n}</i>` : ''}</a>`;
}
function laboratorio() {   // chamada no fim de tudo(): mostra o laboratório na rota 'lab', esconde nas outras
  let el = $('#labo'); const on = A.fonte.tipo === 'lab';
  if (!el) { if (!on) return; document.body.insertAdjacentHTML('beforeend', '<div id="labo" hidden></div>'); el = $('#labo'); el.addEventListener('click', lbClique); }
  el.hidden = !on;
  if (!on) { LB.on = false; clearTimeout(LB.t); el.innerHTML = ''; return; }
  if (!LB.on) { LB.on = true; lbCarrega(); }
  lbPinta();
}
async function lbCarrega() {
  clearTimeout(LB.t); const vez = ++LB.vez;
  try { const j = await fetch('/fila/lab').then(r => r.json()); if (vez !== LB.vez) return; LB.d = j; } catch (e) { if (vez !== LB.vez) return; }
  lbPinta();
  if (LB.on) LB.t = setTimeout(lbCarrega, LB.d && (LB.d.fila || []).some(lbVivo) ? 900 : 5000);
}
function lbEnvelope(b, fila) {
  const es = fila.filter(e => e.album === b.album), viv = es.filter(lbVivo), e = viv.find(x => x.estado === 'revelando') || viv[0], ult = es.filter(x => !lbVivo(x)).sort((x, y) => (y.fim || 0) - (x.fim || 0))[0];
  const tem = t => viv.some(x => x.tipo === t), rodando = e && e.estado === 'revelando', pc = rodando && e.total ? Math.round(e.feitas / e.total * 100) : 0;
  const car = rodando ? (e.tipo === 'ampliar' ? 'Exportando' : 'Revelando') : e ? 'Na fila' : ult && ult.estado === 'erro' ? 'Erro' : ult && ult.estado === 'parado' ? 'Parado' : b.pdf ? 'Revelado' : '';
  const cls = rodando ? 'revelando' : e ? 'nafila' : ult && ult.estado === 'erro' ? 'erro' : b.pdf ? 'pronto' : 'novo';
  const fase = rodando ? (e.fase === 'fotos' || e.fase === 'pdf' ? `${e.feitas} / ${e.total}` : e.fase || '') : '';
  const er = !e && ult && (ult.erros || []).length ? ult.erros : [];
  const d = (r, v, on) => `<div class="${on ? 'on' : ''}"><dt>${r}</dt><dd>${v}</dd></div>`;
  return `<article class="lb-e ${cls}" data-alb="${esc(b.album)}"><p class="lb-lab"><span>${esc(CONF.nome)} · Laboratório</span><span>${esc(b.ano)}</span></p>
    <h3>${esc(b.titulo)}</h3>${car ? `<span class="lb-car">${car}</span>` : ''}
    <dl>${d('Fotos', b.fotos, 1)}${d('PDF', lbData(b.pdf), b.pdf)}${d('PDF leve', lbData(b.leve), b.leve)}${d('Imagens', b.jpg || '–', b.jpg)}${d('Contato', b.contato || '–', b.contato)}</dl>
    <div class="lb-pr"><i style="width:${pc}%"></i></div><p class="lb-fase">${esc(fase)}</p>
    ${er.length ? `<p class="lb-erros">${er.slice(0, 2).map(esc).join('<br>')}${er.length > 2 ? `<br>+${er.length - 2}` : ''}</p>` : ''}
    <div class="lb-ac"><button data-lb="revelar"${tem('revelar') || !b.fotos ? ' disabled' : ''}>Revelar</button><button data-lb="ampliar"${tem('ampliar') || !b.fotos ? ' disabled' : ''}>Exportar imagens</button>${rodando ? `<button data-lb="parar" data-id="${esc(e.id)}">Parar</button>` : e ? `<button data-lb="tirar" data-id="${esc(e.id)}">Tirar da fila</button>` : ''}<span class="lb-sp"></span>${b.existe ? '<button data-lb="pasta">Pasta</button>' : ''}<button data-lb="album">Álbum</button></div>
  </article>`;
}
function lbPinta() {
  const el = $('#labo'); if (!el || el.hidden) return;
  const D = LB.d, cab = `<header class="lb-cab"><h1>Laboratório<br><span>${esc(CONF.nome)} · Envelopes</span></h1></header>`;
  if (!D) { el.innerHTML = `<div class="lb">${cab}</div>`; return; }
  const fila = D.fila || [], anos = {}; (D.albuns || []).forEach(b => (anos[b.ano] ||= []).push(b));
  const y = el.scrollTop, viv = fila.filter(lbVivo).length;
  el.innerHTML = `<div class="lb">${cab}${viv ? `<p class="lb-fila">Fila · ${viv}</p>` : ''}${Object.keys(anos).sort().reverse().map(a => {
    const L = anos[a], livres = L.filter(b => b.fotos && !fila.some(e => e.album === b.album && e.tipo === 'revelar' && lbVivo(e))).length;
    return `<section class="lb-ano"><h2>${esc(a)}<span>${L.length}</span><button data-lb="todos" data-ano="${esc(a)}"${livres ? '' : ' disabled'}>Revelar todos</button></h2><div class="lb-gr">${L.map(b => lbEnvelope(b, fila)).join('')}</div></section>`;
  }).join('') || '<p class="lb-fila">Nenhum álbum fechado</p>'}</div>`;
  el.scrollTop = y;
}
async function lbClique(ev) {
  const b = ev.target.closest('[data-lb]'); if (!b || b.disabled) return; ev.stopPropagation();
  const k = b.dataset.lb, alb = (b.closest('[data-alb]') || {}).dataset?.alb, chave = k + ':' + (alb || b.dataset.ano || b.dataset.id);
  if (k === 'album') return vai('album', alb);
  if (LB.ocup.has(chave)) return; LB.ocup.add(chave); b.disabled = true;
  try {
    if (k === 'revelar' || k === 'ampliar') { await rvGravaJa(); await rvPost('/revelar', { album: alb, tipo: k }); }
    else if (k === 'todos') { await rvGravaJa(); const r = await rvPost('/revelar/todos', { ano: b.dataset.ano, tipo: 'revelar' }); if ((r.fora || []).length) aviso(r.fora.map(x => `${x.titulo}: ${x.msg}`).join(' · ')); }
    else if (k === 'parar') await rvPost('/fila/parar', { id: b.dataset.id });
    else if (k === 'tirar') await rvPost('/fila/tirar', { id: b.dataset.id });
    else if (k === 'pasta') { const e = (LB.d.fila || []).find(x => x.album === alb && !lbVivo(x)); if (e) await rvPost('/fila/abrir', { id: e.id }); else await rvPost('/revelar/pasta', { album: alb }); }
  } catch (x) { aviso(x.message); }
  LB.ocup.delete(chave); lbCarrega(); if (typeof rvFila === 'function') rvFila();
}
