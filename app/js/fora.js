/* tirar um lote inteiro do arquivo (e devolver). Nada é apagado: ele passa a morar em "Fora".
   Pasta: A.E.ui.fora[slug] = 1. Lote criado no app: B.ano = 'fora', com o ano de antes em B.anoDe. */
function foraAplica() {
  const F = (A.E && A.E.ui && A.E.ui.fora) || {};
  A.pastas.forEach(P => { P.fora = F[P.s] ? 1 : 0; });
  A.anos = [...new Set(A.pastas.filter(P => !P.fora).map(P => P.ano))].sort().reverse();
}
function foraEsta(k) { const c = chave(k); if (c.tipo === 'pasta') { const P = A.pastas.find(x => x.s === c.id); return !!(P && P.fora); } const B = A.E.albuns[c.id]; return !!(B && B.ano === 'fora'); }
function foraMuda(k) {
  const c = chave(k), nome = nomeDe(k), era = foraEsta(k), aberto = monteAtual(), aqui = aberto && aberto.k === k, ano = anoCtx();
  faz(era ? `"${nome}" voltou para o arquivo` : `"${nome}" saiu do arquivo`, ['ui', 'albuns'], () => {
    if (c.tipo === 'pasta') { const u = A.E.ui ||= {}; u.fora ||= {}; era ? delete u.fora[c.id] : u.fora[c.id] = 1; }
    else { const B = A.E.albuns[c.id]; if (!B) return; if (era) { B.ano = B.anoDe || A.anos[0]; delete B.anoDe; } else { B.anoDe = B.ano; B.ano = 'fora'; } }
  });
  foraAplica();
  if (aqui) return era ? tudo() : (A.anos.includes(ano) ? vai('ano', ano) : vai('inicio', ''));
  if (A.fonte.tipo === 'ano' && !A.anos.includes(A.fonte.id)) return vai('inicio', '');
  if (A.fonte.tipo === 'fora' && !A.pastas.some(P => P.fora) && !Object.values(A.E.albuns).some(B => B.ano === 'fora')) return vai('inicio', '');
  tudo();
}
tudo = (antes => function () { foraAplica(); return antes.apply(this, arguments); })(tudo);
