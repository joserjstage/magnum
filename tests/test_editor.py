"""Arquivo v3 · editor (v3/editor.py + v3/js/editor.js): a proposta de ordem, capítulos e cortes do álbum fechado.
Tudo com dados de mentira numa pasta temporária. Não toca em foto nem em estado real.
  1. editor.py: folhas numeradas, decisão com números vira proposta com pids, arquivo ao lado do estado, GET /editor.
  2. editor.js no Node, com página de mentira: aceitar tudo, só a ordem, só os cortes, devolver uma cortada, desfazer, foto nova depois da proposta.
Uso: .venv/bin/python tests/test_v3_editor.py
"""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, shutil, subprocess, sys, tempfile, threading, hashlib, urllib.request
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.join(AQUI, '..', 'app')
T = tempfile.mkdtemp(prefix='arq_editor_')
PREVIA = os.path.join(T, 'previa'); ONDE = os.path.join(T, 'estado'); SAIDA = os.path.join(T, 'folhas')
os.makedirs(ONDE)
ESTADO = os.path.join(ONDE, '_arquivo.json')
os.environ['ARQ_ESTADO'] = ESTADO
ok = True
def confere(nome, cond):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome); ok = ok and bool(cond)

# ---- uma pasta com 10 fotos; álbum fechado com 9 (um capítulo do dono no meio, uma descartada, uma removida)
for v in 'tcb': os.makedirs(os.path.join(PREVIA, 'P', v))
fotos = []
for i in range(10):
    fid = 'f%d.jpg' % i
    for v in 'tcb': Image.new('RGB', (300, 200) if i != 3 else (200, 300), (20 + i * 20, 60, 200 - i * 15) if v != 'b' else (i * 25,) * 3).save(os.path.join(PREVIA, 'P', v, fid), 'JPEG')
    fotos.append({'id': fid, 'w': 300, 'h': 200, 'dt': '2026-01-0%dT10:00:00' % (1 + i % 9), 'bw': False, 'nota': 'IMG_%d.JPG' % i})
json.dump({'slug': 'P', 'origem': '/nao/existe/P', 'photos': fotos}, open(os.path.join(PREVIA, 'P', 'album.json'), 'w'))
open(os.path.join(PREVIA, 'data.js'), 'w').write('window.DATA=' + json.dumps({'gerado': 't', 'units': [{'slug': 'P', 'titulo': 'P', 'ano': '2026', 'data': '2026-01-01', 'ordem': []}], 'pools': {'P': {'origem': '/nao/existe/P', 'photos': fotos}}, 'montinhos': {}}) + ';')
p = lambda i: 'P/f%d.jpg' % i
AJ = {p(0): {'v': 'b'}, p(1): {'ang': 3, 'fx': {'l': -0.5}}}
E0 = {'t': 1, 'flag': {p(7): 0, p(8): 2}, 'star': {}, 'temas': {}, 'sug': {}, 'ui': {}, 'presets': {}, 'aj': AJ,
      'albuns': {'a1': {'nome': 'Álbum', 'ano': '2026', 'alb': True, 'ordenado': 1, 'itens': [p(0), p(1), p(2), {'cap': 'Do dono'}, p(3), p(4), p(5), p(6), p(7), p(8)]},
                 'm1': {'nome': 'Montinho', 'ano': '2026', 'itens': [p(9)]}}}
json.dump(E0, open(ESTADO, 'w'))
soma = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
ANTES = {os.path.join(d, f): soma(os.path.join(d, f)) for d, _, fs in os.walk(PREVIA) for f in fs}
ESTADO_ANTES = soma(ESTADO)

sys.path.insert(0, V3)
import editor

# ---- 1. a máquina em Python
seq, caps = editor.sequencia(E0, 'a1')
confere('a sequência que o editor vê não tem descartada nem removida', seq == [p(i) for i in range(7)] and caps == {p(3): 'Do dono'})
confere('o arquivo do editor mora ao lado do estado (ARQ_ESTADO)', editor.caminho(ESTADO) == os.path.join(ONDE, '_arquivo_editor.json'))
F = editor.folhas(PREVIA, ESTADO, 'a1', SAIDA, por=4)
base = json.load(open(os.path.join(SAIDA, 'a1', 'base.json')))
lista = open(os.path.join(SAIDA, 'a1', 'lista.txt')).read().strip().split('\n')
confere('folhas numeradas: 7 fotos em folhas de 4 dão 2 folhas, com lista e base', len(F) == 2 and all(os.path.getsize(f) > 2000 for f in F) and base['base'] == seq and len(lista) == 7 and lista[3].startswith('4 | P/f3.jpg') and 'CAP Do dono' in lista[3] and 'v=b' in lista[0])
confere('as folhas saem na pasta de trabalho; a prévia e o estado ficam como estavam', ANTES == {f: soma(f) for f in ANTES} and soma(ESTADO) == ESTADO_ANTES and not os.path.exists(os.path.join(PREVIA, '_arquivo_editor.json')))

# decisão com os números da folha: abre na 5, corta a 2 (sem lugar na ordem: fica depois da 1) e a 6; capítulo na 4
DEC = {'ordem': [5, 1, 3, 4, 6, 7], 'capitulos': [[4, 'II · Serra']], 'cortes': {'2': 'repete a 1', '6': 'foco perdido'}, 'abertura': 5, 'sequencia': 'Abre no silêncio. Fecha na serra.', 'notas': {'5': 'vazio e luz'}}
P = editor.monta(base['base'], DEC)
confere('a proposta guarda base, ordem com todas as fotos (cortada ao lado da vizinha), capítulos, cortes, abertura e notas',
        P['base'] == seq and P['ordem'] == [p(4), p(0), p(1), p(2), p(3), p(5), p(6)] and P['capitulos'] == [{'antes': p(3), 'nome': 'II · Serra'}]
        and P['cortes'] == {p(1): 'repete a 1', p(5): 'foco perdido'} and P['abertura'] == p(4) and P['notas'] == {p(4): 'vazio e luz'} and P['sequencia'].startswith('Abre'))
def recusa(dec):
    try: editor.monta(base['base'], dec); return False
    except ValueError: return True
confere('recusa decisão que some com foto, repete foto, usa número que não existe, corta a abertura ou abre capítulo em foto cortada',
        recusa({'ordem': [1, 2, 3]}) and recusa({'ordem': [1, 1, 2, 3, 4, 5, 6, 7]}) and recusa({'ordem': [1, 2, 3, 4, 5, 6, 9]}) and recusa(dict(DEC, abertura=2)) and recusa(dict(DEC, capitulos=[[6, 'x']])))
confere('faixa de cortes "a-b" vale para todas', set(editor.monta(base['base'], {'cortes': {'2-4': 'série fraca'}})['cortes']) == {p(1), p(2), p(3)})
editor.guarda(ESTADO, 'a1', P); editor.guarda(ESTADO, 'outro', dict(P, sequencia='x'))
G = json.load(open(os.path.join(ONDE, '_arquivo_editor.json')))
confere('guardar uma proposta não apaga a dos outros álbuns e não toca no estado', set(G) == {'a1', 'outro'} and G['a1'] == P and soma(ESTADO) == ESTADO_ANTES)

# ---- GET /editor no servidor
sys.argv = ['serve.py', PREVIA, '8823']
import serve
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(('127.0.0.1', 0), serve.H); threading.Thread(target=srv.serve_forever, daemon=True).start()   # porta livre qualquer
URL = 'http://localhost:%d/editor' % srv.server_address[1]
r = urllib.request.urlopen(URL); J = json.loads(r.read())
confere('GET /editor devolve as propostas', r.status == 200 and J['a1']['ordem'] == P['ordem'] and J['a1']['cortes'] == P['cortes'])
os.rename(os.path.join(ONDE, '_arquivo_editor.json'), os.path.join(ONDE, 'guardado.json'))
confere('sem arquivo de propostas, GET /editor devolve vazio', json.loads(urllib.request.urlopen(URL).read()) == {})
srv.shutdown()

# ---- 2. a tela, no Node com página de mentira
NODE = shutil.which('node')
if not NODE:
    print('sem node: a parte da tela foi pulada'); shutil.rmtree(T, ignore_errors=True); sys.exit(0 if ok else 1)

PROVA = r"""
const fs = require('fs'), vm = require('vm'), path = require('path'), JS = process.argv[2], D = JSON.parse(fs.readFileSync(0, 'utf8'));
const els = new Map(); let criou = false;
function el(nome) {
  const o = { nome, hidden: false, innerHTML: '', textContent: '', scrollTop: 0, clientWidth: 1200, clientHeight: 800, style: { setProperty() {} }, dataset: {}, disabled: false, className: '',
    classList: { s: new Set(), add(...a) { a.forEach(x => this.s.add(x)); }, remove(...a) { a.forEach(x => this.s.delete(x)); }, toggle(x, v) { (v === undefined ? !this.s.has(x) : v) ? this.s.add(x) : this.s.delete(x); }, contains(x) { return this.s.has(x); } },
    addEventListener() {}, insertAdjacentHTML() {}, remove() {}, append() {}, appendChild(x) { return x; }, prepend() {}, setAttribute() {}, removeAttribute() {}, getAttribute: () => null, focus() {}, blur() {}, children: [], scrollIntoView() {}, getBoundingClientRect: () => ({ left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }), closest: () => null, matches: () => false, querySelector: s => q(s), querySelectorAll: () => [], animate() {} };
  return o;
}
const q = s => { if (s === '#editor' && !els.has(s) && !criou) return null; if (!els.has(s)) els.set(s, el(s)); return els.get(s); };
const document = { head: el('head'), documentElement: el('html'), getElementById: i => q('#' + i), querySelector: q, querySelectorAll: () => [], addEventListener() {}, body: Object.assign(el('body'), { insertAdjacentHTML(_, h) { if (/id="editor"/.test(h)) criou = true; } }), createElement: () => el('novo') };
let avisos = [];
const ctx = { document, console, setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {}, requestAnimationFrame() {}, structuredClone, location: { hash: '', href: 'http://x/' }, history: { replaceState() {} },
  localStorage: { getItem: () => null, setItem() {} }, addEventListener() {}, fetch: async u => ({ status: 200, json: async () => (u === '/editor' ? D.props : { ok: 1, t: 1 }) }), prompt: () => null, confirm: () => true, innerWidth: 1200, innerHeight: 800, Image: function () {} };
ctx.window = ctx; ctx.globalThis = ctx; vm.createContext(ctx);
const ordem = [...fs.readFileSync(path.join(JS, '..', 'index.html'), 'utf8').matchAll(/<script src="\/js\/([\w.-]+)"/g)].map(m => m[1]);
const MEUS = ['nucleo.js', 'grade.js', 'lupa.js', 'lado.js', 'editor.js'];
for (const f of ordem) { try { vm.runInContext(fs.readFileSync(path.join(JS, f), 'utf8'), ctx, { filename: f }); } catch (e) { if (MEUS.includes(f)) throw e; console.log('(peça ' + f + ' não carregou na página de mentira: ' + e.message + ')'); } }
const R = c => vm.runInContext(c, ctx);
let ok = true; const confere = (nome, cond) => { console.log((cond ? 'ok   ' : 'FALHA') + ' ' + nome); ok = ok && !!cond; };
const p = i => 'P/f' + i + '.jpg', J = x => JSON.stringify(x);

(async () => {
  R('poeCatalogo')({ gerado: 't', pastas: [{ s: 'P', t: 'Pasta', ano: '2026', d: '2026-01-01', lugar: '', f: D.fotos }] });
  const zera = () => { R('poeEstado')(JSON.parse(J(D.estado))); R("A.desf = []; A.fonte = { tipo: 'album', id: 'a1' }; tudo(true)"); };
  zera();
  const A = R('A'), ED = R('ED'), AJ = J(D.estado.aj);
  await R('edCarrega()');
  confere('as propostas chegam de GET /editor', !!R("edProposta('a1')") && !R("edProposta('m1')"));
  confere('o botão da barra: com proposta diz Editor; sem proposta diz Sem proposta, desligado', />Editor</.test(R('edBotao()')) && (R("A.fonte = { tipo: 'album', id: 'm1' }"), /disabled[^>]*>Sem proposta</.test(R('edBotao()'))));
  R("A.fonte = { tipo: 'album', id: 'a1' }");

  R("comando('editor')");
  confere('o comando editor abre a prova do álbum fechado', ED.on && ED.id === 'a1' && q('#editor').hidden === false);
  const h = q('#ed-f').innerHTML;
  confere('a prova mostra a sequência proposta: 7 quadros, 2 riscados com o porquê, a abertura, o capítulo e o texto',
    (h.match(/<figure class="ed-q/g) || []).length === 7 && (h.match(/class="ed-q ed-fora/g) || []).length === 2 && /repete a 1/.test(h) && /foco perdido/.test(h) && /class="ed-q ed-ab"/.test(h) && /ed-cap">II · Serra</.test(h) && /Abre no silêncio/.test(h));
  confere('a primeira da prova é a abertura e as cortadas levam o número em vermelho', /^[\s\S]*?data-ep="P\/f4\.jpg"/.test(h) && h.indexOf('data-ep="P/f4.jpg"') < h.indexOf('data-ep="P/f0.jpg"') && (h.match(/class="ed-bx"/g) || []).length === 2);
  confere('placar: 5 ficam, 2 cortes, 1 capítulo', q('#ed-n').textContent === 5 && q('#ed-k').textContent === 2 && q('#ed-cp').textContent === 1);
  confere('abrir a proposta não muda nada no estado', J(A.E.albuns.a1.itens) === J(D.estado.albuns.a1.itens) && J(A.E.flag) === J(D.estado.flag) && A.desf.length === 0);

  // aceitar tudo
  R("edAceita('tudo')");
  const tudoItens = [p(4), p(0), p(1), p(2), { cap: 'II · Serra' }, p(3), p(5), p(6), p(7), p(8)];
  confere('aceitar tudo: ordem do editor, capítulo dele no lugar do antigo, descartada e removida do dono no fim', J(A.E.albuns.a1.itens) === J(tudoItens));
  confere('aceitar tudo: corte é flag 0, a foto continua no álbum', A.E.flag[p(1)] === 0 && A.E.flag[p(5)] === 0 && A.E.flag[p(7)] === 0 && A.E.flag[p(8)] === 2 && [0, 2, 3, 4, 6].every(i => !(p(i) in A.E.flag)));
  confere('nada some: o álbum guarda as mesmas 9 fotos', J(A.E.albuns.a1.itens.filter(x => typeof x === 'string').sort()) === J(D.estado.albuns.a1.itens.filter(x => typeof x === 'string').sort()));
  confere('a sequência do álbum fica com 5 e as cortadas vão para Descartadas', A.nSeq === 5 && A.grupos.some(g => g.cab && g.cab.est === '0' && g.fotos.length === 3));
  confere('é um passo só no desfazer, e a prova fecha', A.desf.length === 1 && !ED.on && q('#editor').hidden === true);
  confere('nunca mexe em A.E.aj', J(A.E.aj) === AJ);
  R('desfaz()');
  confere('desfazer devolve ordem, capítulo e marcas', J(A.E.albuns.a1.itens) === J(D.estado.albuns.a1.itens) && J(A.E.flag) === J(D.estado.flag));

  // só a ordem
  R("comando('editor'); edAceita('ordem')");
  confere('só a ordem: reordena e põe o capítulo, nenhuma marca muda', J(A.E.albuns.a1.itens) === J(tudoItens) && J(A.E.flag) === J(D.estado.flag) && A.desf.length === 1);
  R("comando('editor')");
  confere('com a ordem aceita, sobram só os cortes para aceitar', q('#ed-o').disabled === true && q('#ed-x').disabled === false && q('#ed-a').disabled === false);
  R("edFecha(); desfaz()");

  // só os cortes
  R("comando('editor'); edAceita('cortes')");
  confere('só os cortes: flag 0 nas duas, ordem e capítulo do dono intactos', A.E.flag[p(1)] === 0 && A.E.flag[p(5)] === 0 && J(A.E.albuns.a1.itens) === J(D.estado.albuns.a1.itens) && J(A.E.aj) === AJ);
  R('desfaz()');
  confere('desfazer os cortes', J(A.E.flag) === J(D.estado.flag));

  // foto a foto: devolver uma cortada
  R("comando('editor'); edDevolve('P/f1.jpg')");
  confere('devolver uma cortada: ela volta a contar na sequência', q('#ed-n').textContent === 6 && q('#ed-k').textContent === 1 && /class="ed-q ed-dev"/.test(q('#ed-f').innerHTML));
  R("edAceita('tudo')");
  confere('aceitar com uma devolvida: só a outra é cortada', !(p(1) in A.E.flag) && A.E.flag[p(5)] === 0 && J(A.E.albuns.a1.itens) === J(tudoItens));
  R('desfaz()');

  // foto nova depois da proposta, e uma foto da proposta que saiu do álbum
  R("faz('entra', ['albuns'], () => { tiraDeAlbuns(['P/f9.jpg']); A.E.albuns.a1.itens.splice(1, 0, 'P/f9.jpg'); tiraDeAlbuns(['P/f3.jpg']); A.E.albuns.m1.itens.push('P/f3.jpg'); }, true); tudo()");
  R("comando('editor')");
  confere('foto que entrou depois aparece no fim da prova; a que saiu do álbum não aparece', /class="ed-q ed-nova" data-ep="P\/f9\.jpg"/.test(q('#ed-f').innerHTML) && !/data-ep="P\/f3\.jpg"/.test(q('#ed-f').innerHTML));
  R("edAceita('tudo')");
  confere('foto nova fica no fim da sequência, antes das descartadas; o capítulo passa para a foto seguinte; a que saiu não volta',
    J(A.E.albuns.a1.itens) === J([p(4), p(0), p(1), p(2), { cap: 'II · Serra' }, p(5), p(6), p(9), p(7), p(8)]) && A.E.albuns.m1.itens.includes(p(3)) && !(p(9) in A.E.flag));
  R('desfaz()');

  // álbum sem proposta
  R("vai('album', 'm1'); A.E.albuns.m1.alb = true; tudo()");
  await R("comando('editor')");
  confere('álbum sem proposta: não abre nada', !ED.on);
  process.exit(ok ? 0 : 1);
})().catch(e => { console.error(e); process.exit(1); });
"""
cat_fotos = [[f['id'], f['w'], f['h'], f['dt'], False, 0, f['nota']] for f in fotos]
with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(PROVA); prova = f.name
r = subprocess.run([NODE, prova, os.path.join(V3, 'js')], input=json.dumps({'props': {'a1': P}, 'estado': E0, 'fotos': cat_fotos}), capture_output=True, text=True)
os.unlink(prova); shutil.rmtree(T, ignore_errors=True)
print(r.stdout.strip())
if r.returncode: print(r.stderr.strip()[-3000:])
ok = ok and r.returncode == 0
print('TUDO CERTO' if ok else 'HÁ FALHA')
sys.exit(0 if ok else 1)
