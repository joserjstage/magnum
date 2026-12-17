/* Magnum · uma instrução por passo grande, mostrada uma vez só. Fechou, não volta (localStorage 'mg-dicas').
   Os passos: o arquivo, os lotes, a triagem, o álbum, os ajustes, o laboratório e a estante. */
const DICAS = {
  inicio: ['01', 'O arquivo', 'Cada pasta de fotos virou um lote, guardado no ano das fotos. Para trazer fotos novas, arraste uma pasta do Finder para esta janela.'],
  lotes: ['02', 'Lotes', 'Clique num lote para abrir. Arraste fotos de um lote para outro, ou um lote em cima de outro para juntar os dois.'],
  triagem: ['03', 'Triagem', 'Uma foto por vez. <kbd>→</kbd> fica, <kbd>←</kbd> sai, <kbd>⌫</kbd> volta uma. Nada é apagado e tudo se desfaz com <kbd>⌘Z</kbd>.'],
  album: ['04', 'Álbum', 'As que ficaram viram o álbum. Arraste para ordenar, <kbd>C</kbd> abre um capítulo. Escolha de 2 a 9 fotos e aperte <kbd>M</kbd> para montar uma página.'],
  ajustes: ['05', 'Ajustes', '<kbd>E</kbd> abre os ajustes: cor ou P&B, luz, horizonte e corte. Segure <kbd>\\</kbd> para ver o original, que nunca é alterado.'],
  lab: ['06', 'Laboratório', 'Revelar faz o livro em PDF, com a prova de contato no fim. Ampliar faz as fotos em alta para imprimir.'],
  estante: ['07', 'Estante', 'Os álbuns revelados, um livro por lombada. Clique para folhear.'],
};
const DC = { vistas: new Set(JSON.parse(localStorage.getItem('mg-dicas') || '[]')) };

function dica(k) {
  const d = DICAS[k]; if (!d || DC.vistas.has(k) || $('#dica')) return;
  const el = document.createElement('aside'); el.id = 'dica';
  el.innerHTML = `<p class="dc-n">${d[0]} · ${esc(d[1])}</p><p class="dc-t">${d[2]}</p><button class="dc-ok">Entendi</button>`;
  el.querySelector('.dc-ok').onclick = () => { DC.vistas.add(k); localStorage.setItem('mg-dicas', JSON.stringify([...DC.vistas])); el.remove(); };
  document.body.appendChild(el);
}

(() => {
  const qual = () => {
    const t = A.fonte && A.fonte.tipo;
    if (t === 'inicio' || !t) return 'inicio';
    if (t === 'lab' || t === 'estante') return t;
    if (t === 'album' && fechado()) return 'album';
    if (t === 'ano' || t === 'pasta' || t === 'album' || t === 'tudo') return 'lotes';
    return null;
  };
  const tudo0 = tudo; tudo = function () { const r = tudo0.apply(this, arguments); setTimeout(() => dica(qual()), 400); return r; };
  const tin0 = tinderAbre; tinderAbre = function () { const r = tin0.apply(this, arguments); setTimeout(() => dica('triagem'), 400); return r; };
  const pn = $('#l-painel'); if (pn) new MutationObserver(() => { if (!pn.hidden) setTimeout(() => dica('ajustes'), 400); }).observe(pn, { attributes: true, attributeFilter: ['hidden'] });
})();
