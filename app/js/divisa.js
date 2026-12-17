/* divisas arrastáveis: a largura da coluna dos lotes e a da coluna dos álbuns. Duplo clique volta ao padrão. */
(() => {
  const R = document.documentElement, L = { lado: [250, 720, 390], alb: [200, 640, null] };
  const st = document.createElement('style');
  st.textContent = '.divisa{position:fixed;top:0;bottom:0;width:11px;margin-left:-5px;cursor:col-resize;z-index:40}' +
    '.divisa::after{content:"";position:absolute;top:0;bottom:0;left:5px;width:1px;background:transparent;transition:background .12s,width .12s}' +
    '.divisa:hover::after,.divisa.puxa::after{background:var(--lar,#e8641b);width:2px;left:4px}' +
    'body.puxando{cursor:col-resize}body.puxando *{pointer-events:none}body.na-lupa .divisa{display:none}';
  document.head.append(st);
  const px = k => parseFloat(getComputedStyle(R).getPropertyValue('--' + k)) || 0;
  const poe = (k, v) => { const [mi, ma] = L[k]; R.style.setProperty('--' + k, Math.round(Math.max(mi, Math.min(ma, Math.min(v, innerWidth * .6)))) + 'px'); };
  const D = {};
  const lugar = () => { D.lado.style.left = px('lado') + 'px'; D.alb.style.left = (innerWidth - px('alb')) + 'px'; D.alb.hidden = !px('alb'); };
  for (const k of ['lado', 'alb']) {
    const g = localStorage.getItem('arq-larg-' + k); if (g && px(k)) poe(k, +g);
    const d = D[k] = document.createElement('div'); d.className = 'divisa'; d.title = 'Arraste para mudar a largura. Dois cliques voltam ao padrão.'; document.body.append(d);
    d.addEventListener('mousedown', e => {
      e.preventDefault(); d.classList.add('puxa'); document.body.classList.add('puxando');
      const anda = m => { poe(k, k === 'lado' ? m.clientX : innerWidth - m.clientX); lugar(); };
      const solta = () => { removeEventListener('mousemove', anda); removeEventListener('mouseup', solta); d.classList.remove('puxa'); document.body.classList.remove('puxando'); localStorage.setItem('arq-larg-' + k, px(k)); dispatchEvent(new Event('resize')); };
      addEventListener('mousemove', anda); addEventListener('mouseup', solta);
    });
    d.addEventListener('dblclick', () => { R.style.removeProperty('--' + k); localStorage.removeItem('arq-larg-' + k); lugar(); dispatchEvent(new Event('resize')); });
  }
  lugar(); addEventListener('resize', lugar);
})();
