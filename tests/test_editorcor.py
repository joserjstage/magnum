"""Arquivo v3 · a edição do editor é o padrão (como no app antigo).
Foto sem escolha do dono aparece na minha cor ('c') com o giro que o editor propôs; o que o dono guardou vence e não é reescrito.
A regra tem de ser a mesma na tela (lupa.js, dials.js, nucleo.js) e no laboratório (revela.py). Não toca no estado real."""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.join(AQUI, '..', 'app')
ok = True
def confere(nome, cond):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome); ok = ok and bool(cond)

# ---------------------------------------------------------------- a tela
JS = r"""
const vm = require('vm'), fs = require('fs'), V3 = process.argv[1];
const no = () => ({ addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], contains: () => false });
const P = { innerHTML: '', ...no() };
const ctx = vm.createContext({ document: { ...no(), activeElement: null, createElement: () => ({ dataset: {} }), body: no() }, window: {}, console, structuredClone, setTimeout, clearTimeout,
  $: s => s === '#l-painel' ? P : null, $$: () => [], esc: s => String(s).replace(/[&<>"]/g, c => '&#' + c.charCodeAt(0) + ';'),
  A: { E: { aj: {}, presets: {} }, F: new Map(), foco: 'S/1.jpg', clip: null } });
const nucleo = fs.readFileSync(V3 + '/js/nucleo.js', 'utf8');
vm.runInContext(nucleo.split('\n').filter(l => /^const urlV? = /.test(l)).join('\n'), ctx);          // só as duas linhas do endereço da foto
for (const a of ['lupa.js', 'dials.js']) vm.runInContext(fs.readFileSync(V3 + '/js/' + a, 'utf8'), ctx, { filename: a });
const r = x => vm.runInContext(x, ctx), R = {};
const f = { p: 'S/1.jpg', s: 'S', id: '1.jpg', w: 300, h: 200, bw: false, ea: 2.5 }, g = { p: 'S/2.jpg', s: 'S', id: '2.jpg', w: 300, h: 200, bw: true, ea: 0 };
ctx.A.F.set(f.p, f); ctx.A.F.set(g.p, g); ctx.f = f; ctx.g = g;
R.padrao = r('ajDe(f)'); R.url = r('url(f, true)'); R.urlPb = r('url(g, false)'); R.padraoPb = r('ajDe(g)');
R.mini = r('dialMini(f, 168, 128, 85)'); R.miniSem = r('dialMini(g, 168, 128, 85)');
r('painel(f)'); R.painel = P.innerHTML;
ctx.A.E.aj[f.p] = { ang: -1, fx: { e: 0 } }; R.jose = r('ajDe(f)'); R.miniJose = r('dialMini(f, 168, 128, 85)'); R.fila = r('DM.q[0]');
ctx.A.E.aj[f.p] = { v: 'b' }; R.soVersao = r('ajDe(f)'); R.urlB = r('url(f, true)');
ctx.A.E.aj[f.p] = { v: 't' }; R.original = r('ajDe(f)'); R.urlT = r('url(f, true)');
r("ajPoe('S/1.jpg', { ang: 0, fx: {} })"); R.zero = ctx.A.E.aj[f.p]; R.zeroDe = r('ajDe(f)');
r("ajPoe('S/1.jpg', { fx: { l: -0.4 } })"); R.soLuz = ctx.A.E.aj[f.p]; R.soLuzDe = r('ajDe(f)');
r("ajPoe('S/2.jpg', { ang: 0, fx: {} })"); R.zeroSemProposta = ctx.A.E.aj[g.p] === undefined;
r("ajPoe('S/1.jpg', {})"); R.limpo = ctx.A.E.aj[f.p] === undefined;
console.log(JSON.stringify(R));
"""
r = subprocess.run(['node', '-e', JS, V3], capture_output=True, text=True)
if r.returncode: print(r.stderr); sys.exit(1)
R = json.loads(r.stdout)
confere('sem escolha: minha cor e o giro proposto pelo editor', R['padrao'] == {'v': 'c', 'fx': {}, 'ang': 2.5, 'pb': False} and R['url'] == '/mini/S/c/1.jpg')
confere('foto P&B sem escolha: a mesma regra, com o filtro de P&B no aparelho', R['padraoPb']['v'] == 'c' and R['padraoPb']['pb'] is True and R['urlPb'] == '/img/S/c/2.jpg')
confere('a miniatura da grade gira com o giro proposto; sem giro e sem ajuste não ganha nada', 'rotate(-2.5deg) scale(1.0' in R['mini'] and '/mini/S/c/1.jpg' in R['mini'] and R['miniSem'] == '')
confere('aparelho: Original, Cor e P&B, com a do editor marcada', [x in R['painel'] for x in ('data-l="vt">Original<', 'class="on ed" data-l="vc"', '>Cor<', 'data-l="vb">P&amp;B<')] == [True] * 4 and 'Editor<' not in R['painel'])
confere('aparelho sem frase de instrução', '<p class="pd">' not in R['painel'])
confere('o aparelho mostra o giro que está valendo', 'data-rg="ang" min="-20" max="20" step="0.1" value="2.5"' in R['painel'])
confere('ajuste do dono vence o do editor', R['jose']['ang'] == -1 and R['jose']['fx'] == {'e': 0} and 'rotate(1deg)' in R['miniJose'])
confere('a base do Efeito é o original da câmera (t), na miniatura e na lupa', R['fila']['uor'] == '/mini/S/t/1.jpg' and "pegaPx(urlV(f, 't'))" in open(os.path.join(V3, 'js', 'lupa.js')).read())
confere('só a versão escolhida: o giro proposto continua', R['soVersao'] == {'v': 'b', 'fx': {}, 'ang': 2.5, 'pb': True} and R['urlB'] == '/mini/S/b/1.jpg')
confere('Original é a foto como veio da câmera', R['original']['v'] == 't' and R['urlT'] == '/mini/S/t/1.jpg')
confere('giro zerado pelo dono em foto com proposta fica zero', R['zero'] == {'ang': 0} and R['zeroDe']['ang'] == 0)
confere('mexer só na luz não apaga o giro proposto', R['soLuz'] == {'fx': {'l': -0.4}} and R['soLuzDe']['ang'] == 2.5)
confere('nada é gravado por causa do padrão', R['zeroSemProposta'] and R['limpo'])

# ---------------------------------------------------------------- o catálogo e o laboratório
T = tempfile.mkdtemp(prefix='v3ec_'); PREVIA = os.path.join(T, 'previa'); os.makedirs(os.path.join(PREVIA, 'PASTA_A', 't'))
import numpy as np
from PIL import Image
fotos = []
for i in range(5):
    a = np.zeros((200, 300, 3), np.uint8); a[..., 0] = 90 + i * 10; a[..., 1] = np.linspace(40, 200, 300)[None, :]; a[..., 2] = np.linspace(30, 220, 200)[:, None]
    fid = '%04d.jpg' % i; o = os.path.join(T, 'orig', 'A%d.jpg' % i); os.makedirs(os.path.dirname(o), exist_ok=True)
    Image.fromarray(a).resize((1200, 800)).save(o, quality=95); Image.fromarray(a).save(os.path.join(PREVIA, 'PASTA_A', 't', fid))
    fotos.append({'id': fid, 'web': 't/' + fid, 'w': 300, 'h': 200, 'dt': '2020-01-02T10:00:00', 'bw': False, 'nota': 'A%d.jpg' % i, 'orig': o,
                  'aj': [{'ang': 0.36}, {'ang': 2.0}, {'ang': 1.0, 'crop': {'ratio': 'orig'}}, {}, {'ang': 3.0}][i]})
json.dump({'slug': 'PASTA_A', 'origem': T, 'photos': fotos}, open(os.path.join(PREVIA, 'PASTA_A', 'album.json'), 'w'))
open(os.path.join(PREVIA, 'data.js'), 'w').write('window.DATA=' + json.dumps({'gerado': 'teste', 'units': [{'slug': 'PASTA_A', 'titulo': 'A', 'ano': '2020', 'ordem': []}], 'pools': {'PASTA_A': {'origem': T, 'photos': fotos}}, 'montinhos': {}}) + ';')
# app antigo: o dono ajustou a 1 (o giro dele vence), o editor acertou a 2 a pedido (ST.prop vence a curadoria), e o dono zerou a 4
json.dump({'aj': {'PASTA_A': {'0001.jpg': {'ang': -4}, '0004.jpg': {}}}, 'prop': {'PASTA_A': {'0002.jpg': {'ang': -1.5}}}}, open(os.path.join(PREVIA, '_estado.json'), 'w'))
p = lambda i: 'PASTA_A/%04d.jpg' % i
ESTADO = {'t': 1, 'flag': {}, 'star': {}, 'temas': {}, 'sug': {}, 'ui': {}, 'presets': {}, 'aj': {p(1): {'ang': -4}, p(3): {'v': 't'}},
          'albuns': {'a1': {'nome': 'Teste', 'ano': '2020', 'alb': True, 'itens': [p(0), p(1), p(2), p(3), p(4)]}}}
json.dump(ESTADO, open(os.path.join(PREVIA, '_arquivo.json'), 'w')); antes = open(os.path.join(PREVIA, '_arquivo.json')).read()
os.environ.pop('ARQ_ESTADO', None); os.environ['ARQ_LAB'] = os.path.join(T, 'lab')
sys.argv = ['serve.py', PREVIA, '8895']; sys.path.insert(0, V3)
import serve, revela
C = {f[0]: f for f in json.loads(serve.catalogo())['pastas'][0]['f']}
confere('catálogo: o giro proposto vai na oitava casa, só quando existe', C['0000.jpg'][7:] == [0.36] and len(C['0003.jpg']) == 7)
confere('catálogo: regra do app antigo (ajuste do dono cala a proposta; ST.prop vence a curadoria)', len(C['0001.jpg']) == 7 and len(C['0004.jpg']) == 7 and C['0002.jpg'][7:] == [-1.5])
job = revela.monta(serve, 'a1'); F = {f['id']: f for f in job['fotos']}
confere('laboratório: sem ajuste do dono vale o giro do editor; o do dono vence', F['0000.jpg']['aj'] == {'ang': 0.36} and F['0001.jpg']['aj'] == {'ang': -4} and F['0002.jpg']['aj'] == {'ang': -1.5} and F['0003.jpg']['aj'] == {'v': 't'})
confere('laboratório: "ajustadas" conta só as do dono', revela.plano(serve, 'a1')['ajustadas'] == 2)
P = revela.pecas(); ex = P.export
def foto(i, aj): f = dict(F['%04d.jpg' % i], aj=aj); return np.asarray(revela.pronta(f, P)[0].convert('RGB')).astype(int)
rgb = np.asarray(ex._orig_full({'orig': fotos[3]['orig'], 'w': 300, 'h': 200, 'web': 't/0003.jpg'}).convert('RGB'))
cor = ex._edicao('PASTA_A', {'w': 300, 'h': 200, 'web': 't/0003.jpg'}, rgb, 'cor').astype(int)
confere('laboratório: sem versão escolhida sai a minha cor', np.array_equal(foto(3, {}), cor) and not np.array_equal(cor, rgb.astype(int)))
confere('laboratório: Original sai como veio da câmera', np.array_equal(foto(3, {'v': 't'}), rgb.astype(int)))
confere('laboratório: Efeito 0% devolve o original da câmera (a base é o original)', np.abs(foto(3, {'fx': {'e': 0}}) - rgb.astype(int)).max() <= 1)
confere('o estado não foi reescrito', open(os.path.join(PREVIA, '_arquivo.json')).read() == antes)
import shutil; shutil.rmtree(T, ignore_errors=True)
print('tudo certo' if ok else 'houve falha'); sys.exit(0 if ok else 1)
