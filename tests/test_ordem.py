"""Arquivo v3 · ordem: a conta dos volumes (v3/js/ordem.js) roda no Node e tem de dar o mesmo que limite.py.
Não sobe servidor e não toca em estado nenhum. Uso: python tests/test_v3_ordem.py  (ou pytest)"""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, random, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, '..')
sys.path.insert(0, RAIZ)
import limite

JS = r"""
const { odVolumes, odReparte } = require(process.argv[1]);
const E = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const fora = new Set(E.fora);
console.log(JSON.stringify({ vol: E.casos.map(s => odVolumes(s, E.teto)), rep: E.itens.map(it => odReparte(it, p => !fora.has(p), E.teto)) }));
"""


def node(casos, itens=(), fora=(), teto=60):
    r = subprocess.run(['node', '-e', JS, os.path.join(RAIZ, 'app', 'js', 'ordem.js')], input=json.dumps({'casos': casos, 'itens': list(itens), 'fora': list(fora), 'teto': teto}),
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def segs(*caps):   # ('Nome', 30), ('', 50)... -> [[titulo, [ids]]]
    n, R = 0, []
    for t, q in caps: R.append([t, [f'p/{i:04d}' for i in range(n, n + q)]]); n += q
    return R


def tam(vols): return [sum(len(ids) for _, ids in v) for v in vols]
def plano(vols): return [x for v in vols for _, ids in v for x in ids]


def test_volumes():
    assert shutil.which('node'), 'falta o node'
    c176, c3, c130 = segs(('', 176)), segs(('Praia', 30), ('Serra', 50), ('Volta', 20)), segs(('Festa', 130))
    rnd = random.Random(7); soltos = []
    for _ in range(60): soltos.append(segs(*[(rnd.choice(['', 'A', 'B', 'C', 'D']) + str(k), rnd.randint(1, 140)) for k in range(rnd.randint(1, 7))]))
    casos = [c176, c3, c130, segs(('', 60)), segs(('', 61)), segs(('A', 30), ('B', 30)), segs(('A', 20), ('B', 130), ('C', 10)), []] + soltos

    # um álbum de verdade: capítulos, descartadas no meio, uma antes de tudo
    itens = ['p/d0'] + [f'p/{i:04d}' for i in range(40)] + [{'cap': 'Serra'}] + [f'p/{i:04d}' for i in range(40, 75)] + ['p/d1', 'p/d2'] + [f'p/{i:04d}' for i in range(75, 100)] + [{'cap': 'Vazio'}, {'cap': 'Volta'}] + [f'p/{i:04d}' for i in range(100, 150)] + ['p/d3']
    fora = ['p/d0', 'p/d1', 'p/d2', 'p/d3']
    curto = [f'p/{i:04d}' for i in range(48)] + [{'cap': 'Fim'}, 'p/x']
    R = node(casos, [itens, curto, [f'p/{i:04d}' for i in range(176)]], fora)

    for c, v in zip(casos, R['vol']):
        py = [[[t, ids] for t, _, ids in g] for g in limite._grupos([(t, '', ids) for t, ids in c], 60)]
        assert v == py, ('difere de limite.py', tam(v), tam(py))
        assert plano(v) == [x for _, ids in c for x in ids], 'foto saiu, entrou ou mudou de lugar'
        assert all(0 < n <= 60 for n in tam(v)), tam(v)

    v176, v3, v130 = R['vol'][:3]
    assert sorted(tam(v176)) == [58, 59, 59], tam(v176)                       # 176 sem capítulo: três partes iguais
    assert sorted(tam(v130)) == [43, 43, 44], tam(v130)                       # capítulo de 130: três partes iguais
    assert all([t for t, _ in v] == ['Festa'] for v in v130)                  # o capítulo cortado leva o nome para cada volume
    assert tam(v3) == [50, 50], tam(v3)                                       # 30+50+20: dois volumes cheios em vez de três, um deles com 20 (regra de limite.py)
    assert [[t for t, _ in v] for v in v3] == [['Praia', 'Serra'], ['Serra', 'Volta']]
    assert tam(R['vol'][3]) == [60] and sorted(tam(R['vol'][4])) == [30, 31] and tam(R['vol'][5]) == [60]

    a, b, c = R['rep']
    fotos = lambda it: [x for x in it if isinstance(x, str)]
    assert [x for v in a for x in fotos(v)] == fotos(itens), 'a repartição perdeu ou trocou foto'          # nada sai, nada entra, descartada inclusive
    assert all(len([x for x in fotos(v) if x not in fora]) <= 60 for v in a) and len(a) == 3
    assert 'p/d0' in a[0] and all({'cap': 'Vazio'} not in v for v in a)       # descartada do começo fica no volume I; capítulo vazio some
    assert sum(1 for v in a for x in v if x == {'cap': 'Volta'}) >= 1
    for v in a:                                                                # descartada segue a foto que vinha antes dela
        for d in ('p/d1', 'p/d2', 'p/d3'):
            if d in v: assert v.index(d) > 0
    assert b == [curto], 'álbum que cabe num volume não pode mudar'
    assert sorted(len(v) for v in c) == [58, 59, 59] and [x for v in c for x in v] == [f'p/{i:04d}' for i in range(176)]


if __name__ == '__main__':
    test_volumes(); print('ok   ordem: volumes iguais aos de limite.py, nenhuma foto sai nem entra')
