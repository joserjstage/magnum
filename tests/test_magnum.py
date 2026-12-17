"""Arquivo v3 · Magnum: a lógica da folha de contato (marcar, placar, filtro, duelo, corte, desfazer).
Roda os scripts do app no Node com uma página de mentira; não sobe servidor, não toca em foto nem em estado real."""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import os, shutil, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__))
JS = os.path.join(AQUI, '..', 'app', 'js')
NODE = shutil.which('node')
if not NODE: print('sem node: teste do Magnum pulado'); sys.exit(0)

PROVA = r"""
const fs = require('fs'), vm = require('vm'), path = require('path'), JS = process.argv[2];
const els = new Map();
function el(nome) {            // um elemento que aceita tudo e guarda o que recebe
  const o = { nome, hidden: false, innerHTML: '', textContent: '', scrollTop: 0, clientWidth: 1200, clientHeight: 800, style: { setProperty() {} }, dataset: {}, disabled: false, className: '',
    classList: { s: new Set(), add(...a) { a.forEach(x => this.s.add(x)); }, remove(...a) { a.forEach(x => this.s.delete(x)); }, toggle(x, v) { (v === undefined ? !this.s.has(x) : v) ? this.s.add(x) : this.s.delete(x); }, contains(x) { return this.s.has(x); } },
    addEventListener() {}, insertAdjacentHTML() {}, remove() {}, append() {}, appendChild(x) { return x; }, prepend() {}, setAttribute() {}, removeAttribute() {}, getAttribute: () => null, focus() {}, blur() {}, children: [], scrollIntoView() {}, getBoundingClientRect: () => ({ left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }), closest: () => null, matches: () => false, querySelector: s => q(s), querySelectorAll: () => [], animate() {} };
  return o;
}
const q = s => { if (s === '#magnum' && !els.has(s) && !criou) return null; if (!els.has(s)) els.set(s, el(s)); return els.get(s); };
let criou = false;
const document = { head: el('head'), documentElement: el('html'), getElementById: i => q('#' + i), querySelector: q, querySelectorAll: () => [], addEventListener() {}, body: Object.assign(el('body'), { insertAdjacentHTML(_, h) { if (/id="magnum"/.test(h)) criou = true; } }), createElement: () => el('novo') };
const ctx = { document, console, setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {}, requestAnimationFrame() {}, structuredClone, location: { hash: '', href: 'http://x/' }, history: { replaceState() {} },
  localStorage: { getItem: () => null, setItem() {} }, addEventListener() {}, fetch: async () => ({ status: 200, json: async () => ({ ok: 1, t: 1 }) }), prompt: () => null, confirm: () => true, innerWidth: 1200, innerHeight: 800, Image: function () {} };
ctx.window = ctx; ctx.globalThis = ctx; vm.createContext(ctx);
const ordem = [...fs.readFileSync(path.join(JS, '..', 'index.html'), 'utf8').matchAll(/<script src="\/js\/([\w.-]+)"/g)].map(m => m[1]);   // todos os scripts do app, na ordem da página
const MEUS = ['nucleo.js', 'grade.js', 'lupa.js', 'lado.js', 'magnum.js'];
for (const f of ordem) { try { vm.runInContext(fs.readFileSync(path.join(JS, f), 'utf8'), ctx, { filename: f }); } catch (e) { if (MEUS.includes(f)) throw e; console.log('(peça ' + f + ' não carregou na página de mentira: ' + e.message + ')'); } }
const R = c => vm.runInContext(c, ctx);
let ok = true; const confere = (nome, cond) => { console.log((cond ? 'ok   ' : 'FALHA') + ' ' + nome); ok = ok && !!cond; };

// catálogo de mentira: uma pasta com 10 fotos; álbum fechado com 9 delas, um capítulo no meio, uma já descartada
const fotos = Array.from({ length: 10 }, (_, i) => ['f' + i + '.jpg', i === 3 ? 200 : 300, i === 3 ? 300 : 200, '2026-01-0' + (1 + i % 9) + 'T10:00:00', false, 0, 'IMG_' + i + '.JPG']);
R('poeCatalogo')({ gerado: 't', pastas: [{ s: 'P', t: 'Pasta', ano: '2026', d: '2026-01-01', lugar: '', f: fotos }] });
const p = i => 'P/f' + i + '.jpg';
R('poeEstado')({ t: 1, flag: { [p(8)]: 0 }, star: {}, albuns: { a1: { nome: 'Álbum', ano: '2026', alb: true, ordenado: 1, itens: [p(0), p(1), p(2), { cap: 'Dois' }, p(3), p(4), p(5), p(6), p(7), p(8)] } }, aj: {}, ui: {} });
R("A.fonte = { tipo: 'album', id: 'a1' }; tudo(true)");
const A = R('A'), MG = R('MG');

confere('a barra do álbum fechado tem o botão Magnum', /data-ac="magnum"/.test(q('#barra').innerHTML));
R("comando('magnum')");
confere('o comando abre o Magnum no álbum fechado', MG.on && MG.id === 'a1' && q('#magnum').hidden === false);
confere('a folha mostra a sequência inteira, sem a descartada', R('mgSeq(false)').length === 8 && (q('#mg-f').innerHTML.match(/class="mg-q/g) || []).length === 8);
confere('o capítulo aparece na folha', /class="mg-cap">Dois</.test(q('#mg-f').innerHTML));
confere('placar: 8 na sequência, 0 marcadas, alvo 60', (c => c.n === 8 && c.m === 0 && c.d === 1 && c.alvo === 60)(R('mgConta()')));
R('mgCorta()');
confere('sem marca nenhuma o corte não faz nada', Object.keys(A.E.flag).length === 1);

R(`mgMarca(1, '${p(0)}'); mgMarca(2, '${p(2)}'); mgMarca(3, '${p(4)}')`);
confere('1, 2 e 3 gravam a marca como estrela', A.E.star[p(0)] === 1 && A.E.star[p(2)] === 2 && A.E.star[p(4)] === 3);
R(`MG.foco = '${p(4)}'; mgFolha()`);
const h = q('#mg-f').innerHTML;
confere('a foto marcada ganha o traço de lápis; a abertura tem três passadas e a estrela', (h.match(/class="mg-l"/g) || []).length === 3 && /mg-q n3 foco/.test(h));
R(`mgMarca(0, '${p(2)}')`);
confere('0 tira a marca', !(p(2) in A.E.star));
R('desfaz()');
confere('desfazer devolve a marca', A.E.star[p(2)] === 2);

R('MG.so = true; mgFolha()');
confere('só as marcadas: a folha mostra a sequência que fica, renumerada', (q('#mg-f').innerHTML.match(/class="mg-q/g) || []).length === 3 && /▸ 3</.test(q('#mg-f').innerHTML) && !/▸ 4</.test(q('#mg-f').innerHTML));
confere('o capítulo passa para a primeira marcada depois dele', /mg-cap">Dois<\/h3><div class="mg-q n3/.test(q('#mg-f').innerHTML.replace(/>\s+</g, '><')));
R('MG.so = false; mgFolha()');

// alvo próprio do álbum
R("(A.E.ui.mgAlvo ||= {}).a1 = 2");
confere('alvo digitado vale para o álbum e o placar acusa o excesso', R('mgConta()').alvo === 2 && (R('mgPlacar()'), q('#mg-d').textContent === '1 acima do alvo'));

// duelo entre vizinhas
R(`MG.foco = '${p(5)}'; mgDuAbre()`);
confere('duelo abre com a foto em foco e a vizinha', MG.du[0] === p(5) && MG.du[1] === p(6) && q('#comp').hidden === false && /Fica esta/.test(q('#comp').innerHTML));
R("mgDuAc('dir')");
confere('a da direita fica: ganha a marca, a outra não; a vencedora enfrenta a seguinte', A.E.star[p(6)] === 1 && !(p(5) in A.E.star) && MG.du[0] === p(6) && MG.du[1] === p(7));
R("mgDuAc('esq')");
confere('fim da folha fecha o duelo', MG.du === null && q('#comp').hidden === true && A.E.star[p(6)] === 1 && !(p(7) in A.E.star));

// corte
const ordemAntes = JSON.stringify(A.E.albuns.a1.itens);
R('mgCorta()');
confere('o corte põe flag 0 nas não marcadas e não mexe nas marcadas', [1, 3, 5, 7].every(i => A.E.flag[p(i)] === 0) && [0, 2, 4, 6].every(i => !(p(i) in A.E.flag)));
confere('nada some: o álbum guarda as mesmas fotos, na mesma ordem', JSON.stringify(A.E.albuns.a1.itens) === ordemAntes);
confere('a sequência do álbum fica só com as marcadas e o resto vai para Descartadas', A.nSeq === 4 && A.grupos.some(g => g.cab && g.cab.est === '0' && g.fotos.length === 5));
confere('a folha acompanha o corte', R('mgSeq(false)').length === 4 && (q('#mg-f').innerHTML.match(/class="mg-q/g) || []).length === 4 && q('#mg-z').hidden === false);
R('desfaz()');
confere('desfazer o corte devolve a sequência inteira e a descartada antiga continua descartada', R('mgSeq(false)').length === 8 && A.E.flag[p(8)] === 0 && Object.keys(A.E.flag).length === 1 && MG.on);
confere('as marcas continuam depois de desfazer o corte', A.E.star[p(0)] === 1 && A.E.star[p(4)] === 3);

R('mgFecha()');
confere('fechar volta para o álbum', !MG.on && q('#magnum').hidden === true && A.fonte.id === 'a1');
R("A.E.albuns.a1.alb = false; tudo(); comando('magnum')");
confere('montinho aberto não entra no Magnum', !MG.on);
process.exit(ok ? 0 : 1);
"""
with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(PROVA); arq = f.name
try: r = subprocess.run([NODE, arq, JS])
finally: os.unlink(arq)
print('\nTUDO CERTO' if r.returncode == 0 else '\nHOUVE FALHA'); sys.exit(r.returncode)
