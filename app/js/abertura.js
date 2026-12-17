/* J.R.J · Arquivo (v3) · a abertura: o começo do app. O arquivo de anos como gaveta de pastas suspensas,
   uma pasta por ano, na cor do ano (a paleta das pastas do app antigo). Clicar numa pasta entra na mesa do ano. */
'use strict';

const corAno = a => /^\d{4}$/.test(String(a)) ? 'c' + (+a % 5) : '';   // a cor é do ano, não da posição: não muda quando entra ano novo

function aberturaConta(ano) {   // o que a etiqueta da pasta diz
  const Ms = montesDe(ano), mo = Ms.filter(M => !M.alb), al = Ms.filter(M => M.alb);
  let fotos = 0; A.pastas.forEach(P => { if (!P.fora && P.ano === ano) fotos += P.fotos.length; });
  return { fotos, montes: mo.length, albuns: al.length, feitos: mo.filter(M => feito(M.k)).length, fechado: mo.length > 0 && mo.every(M => feito(M.k)) };
}
// os dois atalhos, no início e no alto da coluna dos álbuns: a estante (lombada) e o laboratório (envelope)
function atalhos() {
  const t = A.fonte.tipo, ne = typeof ES !== 'undefined' && ES.livros ? ES.livros.length : 0, nl = Object.values(A.E.albuns || {}).filter(B => B.alb).length;
  return `<nav class="at"><a class="at-b at-es${t === 'estante' ? ' on' : ''}" data-ir="estante/" href="#estante/"><b>Estante</b><i>${ne || ''}</i></a><a class="at-b at-lb${t === 'lab' ? ' on' : ''}" data-ir="lab/" href="#lab/"><b>Laboratório</b><i>${nl || ''}</i></a></nav>`;
}
function abertura() {   // chamada no fim de tudo(): mostra a gaveta quando a rota é o início, esconde nas outras
  let el = $('#abertura'); const on = A.fonte.tipo === 'inicio';
  if (!el) { if (!on) return; document.body.insertAdjacentHTML('beforeend', '<div id="abertura" hidden></div>'); el = $('#abertura'); }
  el.hidden = !on; if (!on) { el.innerHTML = ''; return; }
  const n = x => x.toLocaleString('pt-BR'), C = A.anos.map(a => [a, aberturaConta(a)]);
  const tf = C.reduce((s, x) => s + x[1].fotos, 0), tm = C.reduce((s, x) => s + x[1].montes, 0), ta = C.reduce((s, x) => s + x[1].albuns, 0);
  const ys = A.anos.filter(a => /^\d{4}$/.test(a)).sort(); 
  const pasta = ([a, c], i) => `<a class="ab-f ${corAno(a)}${c.fechado ? ' fechado' : ''}" data-ir="ano/${esc(a)}" href="#ano/${esc(a)}" style="--i:${i};--x:${(i * 23) % 78}%" title="Abrir a mesa de ${esc(a)}">
      <span class="ab-aba"><span class="ab-num">${n(c.fotos)}</span><b>${esc(a)}</b><span class="ab-sub">${pl(c.montes, 'lote', 'lotes')}${c.albuns ? ' · ' + pl(c.albuns, 'álbum fechado', 'álbuns fechados') : ''}</span>${c.fechado ? '<span class="ab-car">Ano fechado</span>' : c.feitos ? `<span class="ab-and">${c.feitos} de ${c.montes} com carimbo</span>` : ''}</span></a>`;
  el.innerHTML = `<div class="ab">
    <header class="ab-cab"><h1>Arquivo<br><span>${esc(CONF.nome)} · Fotografias</span></h1></header>
    <div class="ab-abas" style="--n:${C.length}">${C.map(pasta).join('')}</div>
    <section class="ab-face"><div class="ab-pe">${atalhos()}<span class="ab-big">${n(tf)}</span><span class="ab-bl">fotos<br>no arquivo</span><span class="ab-sp"></span>
      <span class="ab-bl r">${pl(tm, 'lote', 'lotes')} · ${pl(ta, 'álbum fechado', 'álbuns fechados')}<br>${ys.length ? ys[0] + ' a ' + ys[ys.length - 1] : ''}</span></div>
      <nav class="ab-mais"><a data-ir="tudo/" href="#tudo/">Tudo</a></nav></section>
  </div>`;
  el.scrollTop = 0; const p = el.querySelector('.ab-f'); if (p) p.focus({ preventScroll: true });
}
// no início as teclas da grade não valem (não há foto na mão): setas andam pelas pastas, Enter abre
addEventListener('keydown', e => {
  const el = $('#abertura'); if (!el || el.hidden) return;
  if (!$('#ajuda').hidden || !$('#menu').hidden) return;
  if (e.metaKey || e.ctrlKey || e.altKey || e.key === 'Tab') return;   // ⌘Z, ⌘R e companhia seguem como sempre
  e.stopImmediatePropagation();
  const L = $$('.ab-f', el), i = L.indexOf(document.activeElement), foca = x => x && x.focus();
  if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); foca(L[Math.min(L.length - 1, i + 1)]); }
  else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); foca(L[Math.max(0, i - 1)]); }
  else if (e.key === 'Enter' || e.key === ' ') { const a = document.activeElement && document.activeElement.closest('#abertura [data-ir]'); if (a) { e.preventDefault(); a.click(); } }
}, true);
