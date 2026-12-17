/* Magnum · a chegada das fotos (chegada.py): ao abrir, o app importa o que entrou na pasta de fotos;
   uma pasta arrastada do Finder para fora de um lote é copiada para a pasta de fotos e vira lote novo.
   Fotos soltas em cima de um lote continuam em grade.js. */
const CH = { vendo: false }, CH_EXT = /\.(jpe?g|png|tiff?|heic|heif|dng|arw|nef|cr2|cr3|raf|orf|rw2)$/i;

async function chegadaVe(avisaFim) {
  if (CH.vendo) return; CH.vendo = true;
  let viu = false;   // só fala do fim de uma importação que esta página viu rodar, ou que acabou agora
  try {
    for (;;) {
      const s = await fetch('/importar').then(r => r.json());
      if (s.rodando) viu = true;
      if (!s.rodando) {
        if (!viu && !(s.fim > Date.now() - 15000)) break;
        if (s.erro) aviso(s.erro);
        else if (s.novas) { await recarregaCatalogo(); tudo(); aviso(`${pl(s.novas, 'foto nova chegou', 'fotos novas chegaram')} ao arquivo`); }
        else if (avisaFim) aviso('Nada novo na pasta de fotos');
        break;
      }
      if (s.total) aviso(`Prévias · ${s.pasta} · ${s.feitas} de ${s.total}`);
      await new Promise(ok => setTimeout(ok, 1000));
    }
  } catch (x) {} finally { CH.vendo = false; }
}

async function chegadaPastas(dt) {
  const ent = [...(dt.items || [])].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);   // pedido antes de qualquer espera
  const pastas = ent.filter(e => e.isDirectory), soltas = ent.filter(e => e.isFile && CH_EXT.test(e.name));
  if (!pastas.length && !soltas.length) return aviso('Não achei fotos no que você soltou.');
  const lista = async en => {   // [{arq: caminho dentro da pasta, en}]
    const L = [], anda = async (x, cam) => {
      if (x.isFile) { if (CH_EXT.test(x.name) && !x.name.startsWith('.')) L.push({ arq: cam + x.name, en: x }); return; }
      const r = x.createReader(); for (;;) { const lote = await new Promise((ok, no) => r.readEntries(ok, no)); if (!lote.length) break; for (const y of lote) await anda(y, cam + x.name + '/'); }
    };
    if (en.isDirectory) { const r = en.createReader(); for (;;) { const lote = await new Promise((ok, no) => r.readEntries(ok, no)); if (!lote.length) break; for (const y of lote) await anda(y, ''); } }
    else await anda(en, '');
    return L;
  };
  const grupos = pastas.map(p => ({ nome: p.name, ent: [p] }));
  if (soltas.length) grupos.push({ nome: 'Chegada ' + new Date().toISOString().slice(0, 10), ent: soltas });
  let total = 0;
  for (const g of grupos) {
    const Fs = []; for (const en of g.ent) Fs.push(...await lista(en));
    if (!Fs.length) continue;
    const n = await fetch('/pasta/nova?nome=' + encodeURIComponent(g.nome), { method: 'POST' }).then(r => r.json());
    if (!n.ok) { aviso(n.msg || 'Não consegui criar a pasta.'); return; }
    for (let i = 0; i < Fs.length; i++) {
      aviso(`Copiando "${n.pasta}" · ${i + 1} de ${Fs.length}`);
      try {
        const f = await new Promise((ok, no) => Fs[i].en.file(ok, no));
        const r = await fetch('/pasta/foto?pasta=' + encodeURIComponent(n.pasta) + '&arq=' + encodeURIComponent(Fs[i].arq), { method: 'POST', body: f });
        if (r.ok) total++;
      } catch (x) {}
    }
  }
  if (!total) return aviso('Nenhuma foto foi copiada.');
  await fetch('/importar', { method: 'POST' });
  chegadaVe();
}

chegadaVe();
