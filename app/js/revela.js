/* J.R.J · Arquivo (v3) · o laboratório: o envelope do álbum fechado.
   Revelar = PDF do álbum, PDF leve e folha de contato. Ampliar = as fotos em alta, refeitas do original.
   O servidor (revela.py) monta o pedido a partir do estado gravado; aqui é só o envelope, o plano e a fila.
   Nada começa sem o José confirmar. Ganchos fora daqui: o botão "Revelar" em barra() e o case 'lab' em comando(). */
'use strict';
const TIPOS_RV = ['revelar', 'ampliar'];
const RV = { aberto: false, album: null, plano: null, erro: '', entregue: false, mandando: false, marc: { revelar: true, ampliar: false }, fila: [], lab: '', t: null, vez: 0, vivos: new Set() };
document.body.insertAdjacentHTML('beforeend', '<div id="revela" hidden></div><button id="rv-pino" hidden title="Abrir a fila do laboratório"></button>');

async function rvPost(u, o) {
  const r = await fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(o) }), j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.msg || 'O laboratório não respondeu.');
  return j;
}
async function rvGravaJa() {   // o pedido sai do estado gravado: gravo o que estiver pendente antes de pedir o plano
  clearTimeout(gravaT); await envia();
  for (let i = 0; i < 60 && (gravando || pendente); i++) await new Promise(ok => setTimeout(ok, 100));
}
async function revelaAbre(id) {
  if (A.visao === 'lupa') lupaFecha();
  Object.assign(RV, { aberto: true, album: id || null, plano: null, erro: '', entregue: false, mandando: false });
  $('#revela').hidden = false; rvPinta(); rvFila();
  if (!id) return;
  const vez = ++RV.vez;
  try {
    await rvGravaJa();
    const p = await rvPost('/revelar/plano', { album: id }); if (vez !== RV.vez) return;
    RV.plano = p; RV.marc = { revelar: !p.na_fila.includes('revelar'), ampliar: false };
  } catch (e) { if (vez !== RV.vez) return; RV.erro = e.message; }
  rvPinta();
}
function revelaFecha() { RV.aberto = false; RV.vez++; $('#revela').hidden = true; rvPino(); }

/* ---------- o envelope ---------- */
function rvNotas(p) {
  const N = [], n = p.fotos;
  if (p.faltam.length) N.push(['ruim', `${pl(p.faltam.length, 'original não foi achado', 'originais não foram achados')} (nº ${p.faltam.slice(0, 8).map(x => String(x.pos).padStart(3, '0')).join(', ')}${p.faltam.length > 8 ? '…' : ''}). O SSD está ligado? No PDF entram em baixa. Na ampliação ficam de fora.`]);
  if (p.sem.length) N.push(['ruim', `${pl(p.sem.length, 'foto do álbum não está', 'fotos do álbum não estão')} mais no arquivo e ${p.sem.length === 1 ? 'fica' : 'ficam'} de fora.`]);
  if (n > p.limite) N.push(['', `São ${n} fotos. O volume tem teto de ${p.limite}: dá para dividir o álbum antes.`]);
  if (p.existe) N.push(['', `A pasta já existe${p.ja.jpg ? `, com ${pl(p.ja.jpg, 'foto ampliada', 'fotos ampliadas')}` : ''}${p.ja.pdf ? (p.ja.jpg ? ' e o PDF' : ', com o PDF') : ''}. O PDF novo entra no lugar do antigo.${p.ja.trocam ? ` Ao ampliar, ${pl(p.ja.trocam, 'foto antiga que saiu do álbum ou mudou de lugar vai', 'fotos antigas que saíram do álbum ou mudaram de lugar vão')} para _substituidas. Nada é apagado.` : ''}`]);
  if (p.descartadas) N.push(['', `${pl(p.descartadas, 'descartada entra', 'descartadas entram')} só na folha de contato.`]);
  if (p.na_fila.length) N.push(['', `Este álbum já está na fila para ${p.na_fila.join(' e ')}.`]);
  N.push(['', 'Os originais são só lidos. Nenhum é alterado.']);
  return N.map(x => `<li class="${x[0]}">${esc(x[1])}</li>`).join('');
}
function rvEnvelope() {
  const p = RV.plano, B = A.E.albuns[RV.album] || {}, topo = '<i class="rv-aba"></i><i class="rv-bot"></i><p class="rv-lab"><span>' + esc(CONF.nome) + ' · Laboratório</span><span>Envelope de serviço</span></p>';
  if (RV.erro) return `<section class="rv-env">${topo}<div class="rv-etq"><small>Álbum</small><h2>${esc(B.nome || '')}</h2></div><ul class="rv-obs"><li class="ruim">${esc(RV.erro)}</li></ul><footer><button data-rv="fecha">Fechar</button></footer></section>`;
  if (!p) return `<section class="rv-env">${topo}<div class="rv-etq"><small>Álbum</small><h2>${esc(B.nome || '')}</h2></div><p class="rv-esp">Conferindo as fotos e os originais…</p></section>`;
  const cx = (k, nome, txt) => { const ja = p.na_fila.includes(k), on = RV.marc[k] && !ja; return `<button class="rv-cx${on ? ' on' : ''}" data-rv="m-${k}" role="checkbox" aria-checked="${on}"${ja || RV.entregue ? ' disabled' : ''}><i></i><b>${nome}</b><span>${txt}</span></button>`; };
  const algum = TIPOS_RV.some(k => RV.marc[k] && !p.na_fila.includes(k)), pode = algum && p.fotos > 0 && !RV.mandando;
  return `<section class="rv-env${RV.entregue ? ' entregue' : ''}">${topo}
    <div class="rv-etq"><small>Álbum</small><h2>${esc(p.titulo)}</h2>
      <dl><div><dt>Ano</dt><dd>${esc(p.ano)}</dd></div><div><dt>Fotos</dt><dd>${p.fotos}</dd></div><div><dt>Capítulos</dt><dd>${p.capitulos || '–'}</dd></div><div><dt>Ajustadas</dt><dd>${p.ajustadas || '–'}</dd></div></dl>
      <p class="rv-pasta"><small>Pasta de destino${p.existe ? ' · já existe' : ' · nova'}</small><code>${esc(p.destino)}</code></p>
      ${RV.entregue ? '<span class="rv-car">Entregue</span>' : ''}
    </div>
    <div class="rv-serv"><h4>Serviço</h4>
      ${cx('revelar', 'Revelar', 'PDF do álbum, PDF leve e folha de contato')}
      ${cx('ampliar', 'Ampliar', `${pl(p.fotos - p.faltam.length, 'foto', 'fotos')} em alta, do original, com os seus ajustes (JPG)`)}
    </div>
    <ul class="rv-obs">${rvNotas(p)}</ul>
    <footer>${RV.entregue ? '<span class="rv-dito">Está na fila. Pode fechar: o laboratório trabalha sozinho.</span><button class="rv-vai" data-rv="fecha">Fechar</button>'
      : `<button data-rv="fecha">Agora não</button><button class="rv-vai" data-rv="manda"${pode ? '' : ' disabled'}>${RV.mandando ? 'Mandando…' : 'Mandar para o laboratório'}</button>`}</footer>
  </section>`;
}

/* ---------- a fila ---------- */
const rvVivo = e => e.estado === 'na fila' || e.estado === 'revelando';
function rvCartao(e) {
  const pc = e.total ? Math.round(e.feitas / e.total * 100) : 0, viv = e.estado === 'revelando', pronto = e.estado === 'pronto';
  const cls = { 'na fila': 'nafila', revelando: 'revelando', pronto: 'pronto', erro: 'erro', parado: 'parado' }[e.estado] || '';
  const car = { 'na fila': 'Na fila', revelando: e.tipo === 'ampliar' ? 'Ampliando' : 'Revelando', pronto: 'Pronto', erro: 'Erro', parado: 'Parado' }[e.estado] || e.estado;
  const fase = viv ? (e.fase === 'fotos' || e.fase === 'pdf' ? `${e.feitas} de ${e.total} fotos` : e.fase || 'começando') : e.estado === 'na fila' ? 'esperando a vez' : pronto ? (e.saida || []).join(' · ') : e.estado === 'parado' ? `parou em ${e.feitas} de ${e.total}` : 'não saiu';
  const h = e.fim || e.inicio || e.entrada, hora = h ? new Date(h * 1000).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : '';
  const er = e.erros || [];
  return `<article class="rv-e ${cls}"><p class="rv-lab"><span>${e.tipo === 'ampliar' ? 'Ampliar' : 'Revelar'}</span><span>${hora}</span></p><h3>${esc(e.titulo)}</h3><span class="rv-car">${car}</span>
    <div class="rv-pr"><i style="width:${pronto ? 100 : pc}%"></i></div><p class="rv-fase">${esc(fase)}</p>
    ${er.length ? `<p class="rv-erros">${er.slice(0, 3).map(esc).join('<br>')}${er.length > 3 ? `<br>e mais ${er.length - 3}` : ''}</p>` : ''}
    ${pronto || e.estado === 'parado' || er.length ? `<p class="rv-cam"><code>${esc(e.destino)}</code></p>` : ''}
    <div class="rv-ac">${pronto || e.estado === 'parado' ? `<button data-rv="abrir" data-id="${esc(e.id)}">Abrir a pasta</button>` : ''}${viv ? `<button data-rv="parar" data-id="${esc(e.id)}">Parar</button>` : `<button data-rv="tirar" data-id="${esc(e.id)}" title="Sai só desta lista. A pasta fica.">Tirar da lista</button>`}</div>
  </article>`;
}
function rvFilaHtml() {
  const o = e => e.estado === 'revelando' ? 0 : e.estado === 'na fila' ? 1 : 2;
  const L = RV.fila.map((e, i) => [e, i]).sort((a, b) => o(a[0]) - o(b[0]) || (o(a[0]) === 2 ? (b[0].fim || 0) - (a[0].fim || 0) : a[1] - b[1])).map(x => x[0]);
  return `<h3 class="rv-ft">Fila do laboratório</h3>${L.length ? L.map(rvCartao).join('') : '<p class="rv-vz">Nenhum envelope na fila.</p>'}${RV.album ? '' : '<button class="rv-x" data-rv="fecha">Fechar</button>'}`;
}
function rvPinta() {
  if (!RV.aberto) return;
  $('#revela').innerHTML = `<div class="rv-mesa${RV.album ? '' : ' so-fila'}">${RV.album ? rvEnvelope() : ''}<aside class="rv-fila">${rvFilaHtml()}</aside></div>`;
}
function rvPino() {
  const el = $('#rv-pino'), V = RV.fila.filter(rvVivo), e = V.find(x => x.estado === 'revelando') || V[0];
  el.hidden = !e || RV.aberto; if (!e) return;
  el.innerHTML = `<b>Laboratório</b> ${esc(e.titulo)} · ${e.estado === 'revelando' ? `${e.feitas} de ${e.total}` : 'na fila'}${V.length > 1 ? ` · +${V.length - 1}` : ''}`;
}
async function rvFila() {
  clearTimeout(RV.t);
  try {
    const j = await fetch('/fila').then(r => r.json()); RV.fila = j.fila || []; RV.lab = j.lab || '';
    for (const e of RV.fila) {   // acabou enquanto eu olhava outra coisa: aviso
      if (rvVivo(e)) RV.vivos.add(e.id);
      else if (RV.vivos.delete(e.id) && !RV.aberto) aviso(e.estado === 'pronto' ? `Laboratório: "${e.titulo}" pronto. ${(e.saida || []).join(', ')} em ${e.destino}` : `Laboratório: "${e.titulo}" não saiu. Abra a fila para ver.`);
    }
  } catch (x) {}
  if (RV.aberto) { const f = $('#revela .rv-fila'); if (f) f.innerHTML = rvFilaHtml(); }
  rvPino();
  clearTimeout(RV.t);
  if (RV.aberto || RV.fila.some(rvVivo)) RV.t = setTimeout(rvFila, RV.fila.some(rvVivo) ? 900 : 4000);
}
async function rvManda() {
  const p = RV.plano; if (!p || RV.mandando) return;
  const tipos = TIPOS_RV.filter(k => RV.marc[k] && !p.na_fila.includes(k)); if (!tipos.length) return;
  RV.mandando = true; rvPinta();
  try { await rvGravaJa(); await rvPost('/revelar', { album: RV.album, tipos }); RV.entregue = true; }
  catch (e) { RV.erro = e.message; }
  RV.mandando = false; rvPinta(); rvFila();
}
$('#revela').addEventListener('click', async e => {
  e.stopPropagation();
  if (e.target.id === 'revela') return revelaFecha();
  const b = e.target.closest('[data-rv]'); if (!b || b.disabled) return; const k = b.dataset.rv, id = b.dataset.id;
  if (k === 'fecha') return revelaFecha();
  if (k.startsWith('m-')) { const t = k.slice(2); RV.marc[t] = !RV.marc[t]; return rvPinta(); }
  if (k === 'manda') return rvManda();
  try {
    if (k === 'abrir') { await rvPost('/fila/abrir', { id }); return; }
    if (k === 'parar') await rvPost('/fila/parar', { id });
    if (k === 'tirar') await rvPost('/fila/tirar', { id });
  } catch (x) { aviso(x.message); }
  rvFila();
});
$('#rv-pino').addEventListener('click', e => { e.stopPropagation(); revelaAbre(fechado() ? A.fonte.id : null); });
addEventListener('keydown', e => {   // com o envelope aberto, as teclas da grade não valem
  if (!RV.aberto) return;
  if (e.key === 'Escape') { e.preventDefault(); revelaFecha(); }
  e.stopImmediatePropagation();
}, true);
setTimeout(rvFila, 1200);   // ao abrir o app: se o laboratório ainda trabalha, o aviso aparece
