"""Arquivo v3 · painel: o painel de ajuste do app antigo, inteiro, no v3.
O que é novo no ajuste (aj.rot, aj.crop) tem de dar o mesmo enquadramento na lupa, na miniatura e na revelação;
o giro de 90 e o corte que ficaram no app antigo valem como padrão calculado, sem gravar; o do dono vence.
Roda lupa.js e dials.js no Node com uma página de mentira e o laboratório numa prévia de mentira. Não toca no estado real."""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, math, os, re, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.join(AQUI, '..', 'app')
ok = True
def confere(nome, cond, extra=''):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome + ('' if cond else ' ' + str(extra)[:300])); ok = ok and bool(cond)

# ---------------------------------------------------------------- a tela
CASOS = [{}, {'ang': 2.5}, {'rot': 90}, {'rot': 270, 'ang': -1.2}, {'rot': 180, 'crop': {'ratio': 'orig', 'cx': .3, 'cy': .8, 'scale': .7}},
         {'ang': 3, 'crop': {'ratio': '1:1', 'cx': 1, 'cy': .5, 'scale': .9}}, {'rot': 90, 'ang': -4, 'crop': {'ratio': 'rot', 'cx': .2, 'cy': 0, 'scale': .6}},
         {'crop': {'ratio': 'rot', 'cx': .5, 'cy': .5, 'scale': 1}}]
JS = r"""
const vm = require('vm'), fs = require('fs'), V3 = process.argv[1], CASOS = JSON.parse(process.argv[2]);
const no = () => ({ addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], contains: () => false });
const P = { innerHTML: '', ...no() }, feitos = [], flags = [];
const ctx = vm.createContext({ document: { ...no(), activeElement: null, createElement: () => ({ dataset: {} }), body: no() }, window: {}, console, structuredClone, setTimeout, clearTimeout,
  $: s => s === '#l-painel' ? P : null, $$: () => [], esc: s => String(s).replace(/[&<>"]/g, c => '&#' + c.charCodeAt(0) + ';'),
  faz: (rotulo, partes, fn) => { feitos.push([rotulo, partes.join()]); return fn(); }, marcaFlag: (v, pids) => flags.push([v, pids.join()]), repinta() {},
  A: { E: { aj: {}, presets: {}, flag: {}, albuns: { a1: { nome: 'Paris', alb: true, itens: ['S/1.jpg'] } } }, F: new Map(), albumDe: new Map([['S/1.jpg', 'a1']]), foco: 'S/1.jpg', clip: null },
  urlV: (f, v) => '/img/' + f.s + '/' + v + '/' + f.id, url: (f, m) => '/' + (m ? 'mini' : 'img') + '/' + f.s + '/' + ((ctx.A.E.aj[f.p] || {}).v || 'c') + '/' + f.id });
for (const a of ['lupa.js', 'dials.js']) vm.runInContext(fs.readFileSync(V3 + '/js/' + a, 'utf8'), ctx, { filename: a });
ctx.lupaPinta = () => {}; ctx.lupaFoto = () => {};
const r = x => vm.runInContext(x, ctx), R = {}, aj = () => JSON.parse(JSON.stringify(ctx.A.E.aj));
const f = { p: 'S/1.jpg', s: 'S', id: '1.jpg', w: 300, h: 200, bw: false, ea: 1.5, nota: 'L1014046.JPG', why: 'banda sob o toldo', pasta: { t: 'Pasta' } };
const g = { p: 'S/2.jpg', s: 'S', id: '2.jpg', w: 300, h: 200, bw: true, ea: 0, g: { rot: 90, crop: { ratio: 'orig', cx: .4, cy: .5, scale: .8 } } };
ctx.A.F.set(f.p, f); ctx.A.F.set(g.p, g); ctx.f = f; ctx.g = g;
r('painel(f)'); R.painel = P.innerHTML;
ctx.A.E.aj[g.p] = { v: 'b' }; r('painel(g)'); R.painelPb = P.innerHTML; delete ctx.A.E.aj[g.p];
// o formato do que já está gravado não muda
const velhos = [{ ang: -1.8, fx: { l: -0.8, c: 0.35 }, v: 'b' }, { v: 'c' }, { ang: 0.4 }, { fx: { e: 0, c: -0.29 } }];
R.velhos = velhos.map(a => { r('ajPoe')('S/9.jpg', structuredClone(a)); return [a, structuredClone(ctx.A.E.aj['S/9.jpg'])]; }); delete ctx.A.E.aj['S/9.jpg'];
// rot e crop: gravar, limpar, e o zero do dono em foto com proposta
r('ajPoe')('S/1.jpg', { rot: 450, crop: { ratio: '1:1', cx: 2, cy: .25, scale: .1 } }); R.guarda = aj()['S/1.jpg'];
r('ajPoe')('S/1.jpg', { rot: 0, crop: { ratio: 'orig', cx: .5, cy: .5, scale: 1 } }); R.neutroSemProposta = aj()['S/1.jpg'] === undefined;
R.padrao = r('dlGeoDe(g)'); R.nadaGravado = aj()['S/2.jpg'] === undefined;
r('ajPoe')('S/2.jpg', { rot: 0, crop: { ratio: 'orig', cx: .5, cy: .5, scale: 1 } }); R.zeroComProposta = aj()['S/2.jpg']; R.zeroDe = r('dlGeoDe(g)');
r('ajPoe')('S/2.jpg', { rot: 180 }); R.soRot = r('dlGeoDe(g)'); delete ctx.A.E.aj['S/2.jpg'];
// a conta do enquadramento, caso a caso: o estilo que a lupa e a miniatura usam
R.geo = CASOS.map(q => { const G = r('dlGeo')(f, q); return { img: G.img, cw: G.cw, ch: G.ch, R: G.R }; });
// miniatura
R.miniPadrao = r('dialMini(g, 168, 128, 85)'); R.miniSem = r('dialMini')({ p: 'S/3.jpg', s: 'S', id: '3.jpg', w: 300, h: 200 }, 168, 128, 85);
ctx.A.E.aj[f.p] = { ang: 2.6 }; R.miniGiro = r('dialMini(f, 168, 128, 85)'); delete ctx.A.E.aj[f.p];
// as teclas: uma ação, um desfazer
const tecla = (dl, d = {}) => { const n = feitos.length; r('dlTecla')({ dataset: { dl, ...d } }); return [structuredClone(ctx.A.E.aj[ctx.A.foco] ?? null), feitos.length - n, feitos[feitos.length - 1]]; };
R.t = {};
R.t.girar = tecla('dr', { d: '90' }); R.t.girar2 = tecla('dr', { d: '-90' }); R.t.g180 = tecla('dr', { d: '180' }); delete ctx.A.E.aj[f.p];
R.t.quadrado = tecla('r', { r: '1:1' }); R.t.original = tecla('r', { r: 'orig' });
R.t.mais = tecla('da', { d: '0.1' }); R.t.menos1 = tecla('da', { d: '-1' }); R.t.zeroAng = tecla('da', { d: '0' }); R.t.hor = tecla('hor');
ctx.A.E.aj[f.p] = { v: 'b', ang: 3, rot: 90, crop: { ratio: '1:1', cx: .5, cy: .5, scale: .8 }, fx: { l: .2 } }; R.t.prop = tecla('prop');
ctx.A.E.aj[f.p] = { v: 'b', fx: { l: .2 } }; R.t.zero = tecla('zero'); delete ctx.A.E.aj[f.p];
ctx.A.foco = g.p; R.t.zeroG = tecla('zero'); R.t.propG = tecla('prop'); R.t.girarG = tecla('dr', { d: '90' }); delete ctx.A.E.aj[g.p]; ctx.A.foco = f.p;
tecla('inc'); tecla('tira'); R.flags = flags;
R.t.sangra = tecla('sangra'); R.lay = structuredClone(ctx.A.E.albuns.a1.lay ?? null); tecla('sangra'); R.laySai = ctx.A.E.albuns.a1.lay === undefined;
// tons: a curva (fx.p), a temperatura e o filtro saem da mesma conta do laboratório
const FX = [{ p: [10, -5, 8] }, { p: [-22, 0, 22], l: .3, c: .2 }, { t: .5, s: .4 }, { e: .6, a: -.5, t: -1 }, { f: 'vermelho', p: [0, 6, 0] }];
R.lut = FX.map(x => Array.from(r('ajLut')(x)));
const n = 256, ed = new Uint8ClampedArray(n * 4), or = new Uint8ClampedArray(n * 4);
for (let i = 0; i < n; i++) { ed[i * 4] = i; ed[i * 4 + 1] = (i * 7) % 256; ed[i * 4 + 2] = 255 - i; or[i * 4] = (i * 3) % 256; or[i * 4 + 1] = i; or[i * 4 + 2] = (i * 5) % 256; }
R.px = FX.map((x, k) => Array.from(r('ajPixels')(ed, or, x, k === 4)));
console.log(JSON.stringify(R));
"""
r = subprocess.run(['node', '-e', JS, V3, json.dumps(CASOS)], capture_output=True, text=True)
if r.returncode: print(r.stderr); sys.exit(1)
R = json.loads(r.stdout); H = R['painel']
ORDEM = ['Paris · nº 1 · L1014046.JPG', '>Pronto<', 'banda sob o toldo', '<i>01</i>Ajuste', 'Preto', 'Branco', '<canvas', 'editor <b>- - -</b>', 'data-dk="e"', 'data-dk="l"', 'data-dk="c"', 'data-dk="s"', 'data-dk="a"', 'data-dk="g"',
         '>Versão<', '>Cor<', '>Fria<', '>Fresca<', '>Neutra<', '>Morna<', '>Quente<', 'Negativo<', '>Volta ao editor<', '<i>02</i>Endireitar', 'data-dk="ang"', '>Nível e transferidor (N)<', '>Horizonte, pelo editor<',
         '>−1°<', '>−0,1°<', '>+0,1°<', '>+1°<', '>0<', '<i>03</i>Girar', '↺ 90°', '↻ 90°', '>180°<', '<i>04</i>Proporção do corte', '>Original<', '>Invertida<', '>Quadrado<',
         '<i>05</i>Corte', '>Tamanho<', '>Lado<', '>Altura<', '<i>06</i>Guias', '>Nenhuma<', '>Terços<', '>Grade fina<', '<i>07</i>Original ◂ ▸ minha edição', '>Cortina<',
         '>Proposta do editor<', '>Sem ajuste<', '>Incluir<', '>Tirar<', '>Sangra<']
pos = []; i = 0
for t in ORDEM:
    j = H.find(t, i); pos.append(j); i = j + 1 if j >= 0 else i
confere('painel inteiro, na ordem do app antigo, de cima para baixo', all(p >= 0 for p in pos), [t for t, p in zip(ORDEM, pos) if p < 0])
confere('no P&B, a faixa da cor vira os cinco filtros', all('data-l="fi%s"' % k in R['painelPb'] for k in ('sem', 'amarelo', 'laranja', 'vermelho', 'verde')) and '>Fria<' not in R['painelPb'] and '>Filtro<' in R['painelPb'])
confere('as réguas novas (corte e cortina) não se misturam com as do lupa.js', re.findall(r'data-rx="(\w+)" min="([-\d.]+)" max="([-\d.]+)" step="([\d.]+)" value="([-\d.]+)"', H) == [('esc', '30', '100', '1', '100'), ('ecx', '0', '100', '0.5', '50'), ('ecy', '0', '100', '0.5', '50'), ('cmp', '0', '100', '1', '0')])
confere('sem frase de instrução no painel', '<p class="pd">' not in H and 'title="Arraste' in H and len(re.findall(r'<p\b', H)) == 1)
confere('o formato dos ajustes que já existem não muda', len(R['velhos']) == 4 and all(a == b for a, b in R['velhos']), R['velhos'])
confere('rot e crop entram no ajuste, arredondados e dentro dos limites', R['guarda'] == {'rot': 90, 'crop': {'ratio': '1:1', 'cx': 1, 'cy': 0.25, 'scale': 0.3}}, R['guarda'])
confere('giro zero e corte neutro não gravam nada em foto sem proposta', R['neutroSemProposta'])
confere('giro de 90 e corte do app antigo valem como padrão, sem gravar', R['padrao'] == {'rot': 90, 'ang': 0, 'crop': {'ratio': 'orig', 'cx': 0.4, 'cy': 0.5, 'scale': 0.8}} and R['nadaGravado'], R['padrao'])
confere('zerados pelo dono em foto com proposta ficam zerados', R['zeroComProposta'] == {'rot': 0, 'crop': {'ratio': 'orig', 'cx': 0.5, 'cy': 0.5, 'scale': 1}} and R['zeroDe']['rot'] == 0 and R['zeroDe']['crop']['scale'] == 1, R['zeroComProposta'])
confere('campo a campo: o dono muda o giro e o corte proposto continua', R['soRot']['rot'] == 180 and R['soRot']['crop']['scale'] == 0.8)
T_ = R['t']
confere('girar: 90 à direita, de volta, 180; um desfazer por toque', T_['girar'][0] == {'rot': 90} and T_['girar2'][0] is None and T_['g180'][0] == {'rot': 180} and [T_[k][1] for k in ('girar', 'girar2', 'g180')] == [1, 1, 1] and T_['girar'][2] == ['Giro de 90°', 'aj'], T_['girar'])
confere('proporção: Quadrado grava o corte; Original sem aperto volta a não ter corte', T_['quadrado'][0] == {'crop': {'ratio': '1:1', 'cx': 0.5, 'cy': 0.5, 'scale': 1}} and T_['original'][0] is None, T_['quadrado'])
confere('passos do endireitar partem do giro que está valendo (o proposto)', T_['mais'][0] == {'ang': 1.6} and T_['menos1'][0] == {'ang': 0.6} and T_['zeroAng'][0] == {'ang': 0}, T_['mais'])
confere('Horizonte, pelo editor: aplica o giro proposto', T_['hor'][0] == {'ang': 1.5})
confere('Proposta do editor tira o ajuste do dono e deixa a versão', T_['prop'][0] == {'v': 'b'}, T_['prop'][0])
confere('Sem ajuste: zera tons e enquadramento, deixa a versão (o zero do giro proposto fica escrito)', T_['zero'][0] == {'v': 'b', 'ang': 0}, T_['zero'][0])
confere('Sem ajuste em foto com giro de 90 e corte propostos: o zero fica escrito; Proposta do editor devolve', T_['zeroG'][0] == {'rot': 0, 'crop': {'ratio': 'orig', 'cx': 0.5, 'cy': 0.5, 'scale': 1}} and T_['propG'][0] is None and T_['girarG'][0] == {'rot': 180}, T_['zeroG'])
confere('Incluir e Tirar marcam a foto (1 e 0)', R['flags'] == [[1, 'S/1.jpg'], [0, 'S/1.jpg']])
confere('Sangra fica guardada no álbum (lay, como no app antigo) e sai sem deixar resto', R['lay'] == {'S/1.jpg': 'bleed'} and R['laySai'] and T_['sangra'][2] == ['Sangra', 'albuns'])
confere('miniatura: giro de 90 e corte propostos mudam a janela (em pé) e o estilo', 'width:85px;height:128px' in R['miniPadrao'] and 'rotate(90deg)' in R['miniPadrao'] and R['miniSem'] == '', R['miniPadrao'])
confere('miniatura só com giro fino continua como era', 'rotate(-2.6deg) scale(1.0' in R['miniGiro'] and 'width:128px;height:85px' in R['miniGiro'])

# ---------------------------------------------------------------- o laboratório
T = tempfile.mkdtemp(prefix='v3pn_'); PREVIA = os.path.join(T, 'previa'); os.makedirs(os.path.join(PREVIA, 'PASTA_A', 't'))
import numpy as np
from PIL import Image
CR = {'ratio': 'orig', 'cx': 0.3, 'cy': 0.5, 'scale': 0.8}
AJ0 = [{'rot': 90}, {'crop': CR, 'ang': 1.0}, {'rot': 270, 'crop': {'ratio': 'orig'}}, {'crop': {'ratio': '1:1', 'scale': 0.5}}, {}, {'rot': 180}]
fotos = []
for i in range(6):
    a = np.zeros((200, 300, 3), np.uint8); a[..., 0] = 90 + i * 10; a[..., 1] = np.linspace(40, 200, 300)[None, :]; a[..., 2] = np.linspace(30, 220, 200)[:, None]
    fid = '%04d.jpg' % i; o = os.path.join(T, 'orig', 'A%d.jpg' % i); os.makedirs(os.path.dirname(o), exist_ok=True)
    Image.fromarray(a).resize((1200, 800)).save(o, quality=95); Image.fromarray(a).save(os.path.join(PREVIA, 'PASTA_A', 't', fid))
    fotos.append({'id': fid, 'web': 't/' + fid, 'w': 300, 'h': 200, 'dt': '2020-01-02T10:00:00', 'bw': False, 'nota': 'A%d.jpg' % i, 'orig': o, 'aj': AJ0[i], 'why': ['abre a série', '', 'fora do tema', '', '', ''][i]})
json.dump({'slug': 'PASTA_A', 'origem': T, 'photos': fotos}, open(os.path.join(PREVIA, 'PASTA_A', 'album.json'), 'w'))
open(os.path.join(PREVIA, 'data.js'), 'w').write('window.DATA=' + json.dumps({'gerado': 'teste', 'units': [{'slug': 'PASTA_A', 'titulo': 'A', 'ano': '2020', 'ordem': []}], 'pools': {'PASTA_A': {'origem': T, 'photos': fotos}}, 'montinhos': {}}) + ';')
p = lambda i: 'PASTA_A/%04d.jpg' % i
# app antigo: o dono cortou a 0 (vence a curadoria), o editor acertou a 1 a pedido (ST.prop vence), o dono deixou a 5 sem ajuste; a nota da 3 veio de um pedido de álbum (whyA)
json.dump({'aj': {'PASTA_A': {'0000.jpg': {'ang': 0.5, 'crop': {'ratio': 'rot', 'cx': 0.5, 'cy': 0.2, 'scale': 0.9}}, '0005.jpg': {}}}, 'prop': {'PASTA_A': {'0001.jpg': {'rot': 180}}}, 'whyA': {p(3): 'repete a 2'}},
          open(os.path.join(PREVIA, '_estado.json'), 'w'))
velho = open(os.path.join(PREVIA, '_estado.json')).read()
# v3: o dono girou a 2 (vence o proposto) e zerou o corte da 3
ESTADO = {'t': 1, 'flag': {}, 'star': {}, 'temas': {}, 'sug': {}, 'ui': {}, 'presets': {},
          'aj': {p(2): {'rot': 90, 'v': 'b'}, p(3): {'crop': {'ratio': 'orig', 'cx': 0.5, 'cy': 0.5, 'scale': 1}}, p(4): {'rot': 90, 'crop': {'ratio': '1:1', 'cx': 0.5, 'cy': 0.5, 'scale': 0.5}}},
          'albuns': {'a1': {'nome': 'Teste', 'ano': '2020', 'alb': True, 'itens': [p(i) for i in range(6)]}}}
json.dump(ESTADO, open(os.path.join(PREVIA, '_arquivo.json'), 'w')); antes = open(os.path.join(PREVIA, '_arquivo.json')).read()
os.environ.pop('ARQ_ESTADO', None); os.environ['ARQ_LAB'] = os.path.join(T, 'lab')
sys.argv = ['serve.py', PREVIA, '8896']; sys.path.insert(0, V3)
import serve, revela, painel
PA = json.loads(serve.catalogo())['pastas'][0]
confere('catálogo: giro de 90 e corte pela regra do app antigo (dono, depois o acerto do editor, depois a curadoria), só de quem tem',
        PA.get('g') == {'0000.jpg': {'crop': {'ratio': 'rot', 'cx': 0.5, 'cy': 0.2, 'scale': 0.9}}, '0001.jpg': {'rot': 180}, '0002.jpg': {'rot': 270}, '0003.jpg': {'crop': {'ratio': '1:1', 'cx': 0.5, 'cy': 0.5, 'scale': 0.5}}}, PA.get('g'))
confere('catálogo: a nota do editor de cada foto (a do pedido de álbum vence)', PA.get('y') == {'0000.jpg': 'abre a série', '0002.jpg': 'fora do tema', '0003.jpg': 'repete a 2'}, PA.get('y'))
confere('catálogo: as casas da foto continuam como eram (o acerto do editor na 1 não tinha giro fino)', [len(f) for f in PA['f']] == [7] * 6 and set(PA) == {'s', 't', 'alb', 'ano', 'd', 'lugar', 'fora', 'f', 'g', 'y'}, [len(f) for f in PA['f']])
job = revela.monta(serve, 'a1'); F = {f['id']: f for f in job['fotos']}
confere('laboratório: sem escolha do dono valem o giro de 90 e o corte propostos', F['0000.jpg']['aj'] == {'crop': {'ratio': 'rot', 'cx': 0.5, 'cy': 0.2, 'scale': 0.9}} and F['0001.jpg']['aj'] == {'rot': 180}, [F['0000.jpg']['aj'], F['0001.jpg']['aj']])
confere('laboratório: o giro e o corte do dono vencem; o corte que ele zerou fica zerado', F['0002.jpg']['aj'] == {'v': 'b', 'rot': 90} and F['0003.jpg']['aj'] == {} and F['0004.jpg']['aj'] == {'rot': 90, 'crop': {'ratio': '1:1', 'cx': 0.5, 'cy': 0.5, 'scale': 0.5}}, [F[k]['aj'] for k in ('0002.jpg', '0003.jpg', '0004.jpg')])
P = revela.pecas(); ex = P.export
tam = lambda i: revela.pronta(F['%04d.jpg' % i], P)[0].size
confere('ampliação: em pé com o giro de 90, quadrada com o corte, inteira sem nada', tam(2) == (800, 1200) and tam(4) == (400, 400) and tam(3) == (1200, 800) and tam(5) == (1200, 800), [tam(i) for i in (2, 4, 3, 5)])
confere('ampliação: corte invertido proposto (em pé, 90% do que cabe)', tam(0) == (480, 720), tam(0))

# a lupa e a ampliação mostram o mesmo pedaço da foto: o estilo CSS de dlGeo() contra export._geometria, ponto a ponto
W, Hh, K = 300, 200, 4
xs = (np.arange(W * K, dtype=np.float32) + .5) / K; ys = (np.arange(Hh * K, dtype=np.float32) + .5) / K
RX = Image.fromarray(np.repeat(xs[None, :], Hh * K, 0)); RY = Image.fromarray(np.repeat(ys[:, None], W * K, 1))
pior = 0; ruim = []
for q, G in zip(CASOS, R['geo']):
    m = re.search(r'width:([-\d.]+)%;left:([-\d.]+)%;top:([-\d.]+)%;transform:translate\(-50%,-50%\) rotate\(([-\d.]+)deg\)', G['img'])
    wp, lp, tp, th = (float(x) for x in m.groups()); cw, ch = G['cw'], G['ch']; t = math.radians(th); k = wp / 100 * cw / W        # px de tela por px da foto (a janela mede cw x ch)
    ox_ = ex._geometria(RX, {'w': W, 'h': Hh}, q); oy_ = ex._geometria(RY, {'w': W, 'h': Hh}, q); ax = np.asarray(ox_); ay = np.asarray(oy_)
    if abs(ox_.size[0] / ox_.size[1] - G['R']) > .01: ruim.append((q, 'proporção', ox_.size, G['R']))
    for u, v in ((.5, .5), (.12, .15), (.88, .15), (.12, .85), (.88, .85)):
        ix, iy = int(u * ox_.size[0]), int(v * ox_.size[1]); fu, fv = (ix + .5) / ox_.size[0], (iy + .5) / ox_.size[1]
        dx, dy = fu * cw - lp / 100 * cw, fv * ch - tp / 100 * ch                                                                    # do centro da imagem, na tela
        sx, sy = (dx * math.cos(t) + dy * math.sin(t)) / k + W / 2, (-dx * math.sin(t) + dy * math.cos(t)) / k + Hh / 2               # desfaz o rotate() do CSS
        d = max(abs(sx - ax[iy, ix]), abs(sy - ay[iy, ix])); pior = max(pior, d)
        if d > 1: ruim.append((q, (u, v), round(sx, 2), round(sy, 2), float(ax[iy, ix]), float(ay[iy, ix])))
confere('lupa e ampliação: o mesmo pedaço da foto em %d enquadramentos (pior diferença %.2f px da prévia)' % (len(CASOS), pior), not ruim, ruim[:3])

# tons: a curva de três pontos, a temperatura e o filtro dão o mesmo na tela e no laboratório
FX = [{'p': [10, -5, 8]}, {'p': [-22, 0, 22], 'l': .3, 'c': .2}, {'t': .5, 's': .4}, {'e': .6, 'a': -.5, 't': -1}, {'f': 'vermelho', 'p': [0, 6, 0]}]
dl = max(float(np.abs(np.asarray(R['lut'][i]) - ex._lut(fx)).max()) for i, fx in enumerate(FX))
confere('curva de tons: a tabela da tela é a do laboratório (diferença máxima %.4f)' % dl, dl < .01)
n = np.arange(256); ed = np.stack([n, (n * 7) % 256, 255 - n], 1).astype(np.uint8)[None]; orr = np.stack([(n * 3) % 256, n, (n * 5) % 256], 1).astype(np.uint8)[None]
dp = 0
for i, fx in enumerate(FX):
    js = np.asarray(R['px'][i]).reshape(256, 4)[:, :3]; py = ex._fx(orr, ed, fx, 'pb' if i == 4 else 'cor')[0].astype(int); dp = max(dp, int(np.abs(js - py).max()))
confere('pixels: curva, temperatura, efeito e filtro iguais na tela e no laboratório (diferença máxima %d)' % dp, dp <= 1)
confere('nada foi gravado: nem o estado do v3, nem o do app antigo', open(os.path.join(PREVIA, '_arquivo.json')).read() == antes and open(os.path.join(PREVIA, '_estado.json')).read() == velho)
confere('ganchos no lugar: lupa.js (ajPoe e lupaFoto), nucleo.js, serve.py e revela.py',
        all(s in open(os.path.join(V3, a)).read() for a, s in (('js/lupa.js', 'dlGuarda(o, a, f)'), ('js/lupa.js', 'dlQuadro(f)'), ('js/nucleo.js', 'P.g && P.g[f[0]]'), ('serve.py', "__import__('painel').extra(velho, s, F)"), ('revela.py', "__import__('painel').quadro(aj, a, c)"), ('revela.py', "'crop': aj.get('crop')"))))
import shutil; shutil.rmtree(T, ignore_errors=True)
print('tudo certo' if ok else 'houve falha'); sys.exit(0 if ok else 1)
