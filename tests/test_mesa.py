"""Arquivo v3 · mesa: as contas da mesa de luz (v3/js/mesa.js) rodam no Node; os textos do álbum (v3/mesa.py) chegam às páginas do PDF.
Não sobe servidor e não toca em estado nenhum. Uso: python tests/test_v3_mesa.py  (ou pytest)"""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, '..')
sys.path.insert(0, os.path.join(RAIZ, 'app'))
import mesa

JS = r"""
const M = require(process.argv[1]);
const E = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const fora = new Set(E.fora), G = M.mzGradePos(E.seq, new Set(E.abre), E.cols);
console.log(JSON.stringify({ MS: M.MS, grade: G, ordem: M.mzOrdemDaMesa(E.seq, E.p), reitens: M.mzReitens(E.itens, E.nova, p => !fora.has(p)),
  completa: M.mzCompleta(E.seq, E.parcial, E.cols), volta: M.mzOrdemDaMesa(E.seq, G.p) }));
"""


def node(**E):
    r = subprocess.run(['node', '-e', JS, os.path.join(RAIZ, 'app', 'js', 'mesa.js')], input=json.dumps(E), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_contas():
    seq = [f'p/{i:02d}' for i in range(12)]
    # na mesa: duas fileiras tortas. p/05 foi levado para o começo da primeira, p/00 para o fim da segunda
    p = {s: [100 + (i % 6) * 176, 100 + (i // 6) * 196 + (i % 3) * 9, 3] for i, s in enumerate(seq)}
    p['p/05'] = [20, 95, 0]; p['p/00'] = [2000, 300, 0]
    itens = ['p/d0', {'cap': 'A'}, 'p/00', 'p/01', 'p/d1', 'p/02', {'cap': 'B'}, 'p/03', 'p/04', 'p/05', 'p/06', 'p/07', 'p/08', 'p/09', 'p/10', 'p/11', {'cap': 'Solto'}]
    nova = ['p/03', 'p/00', 'p/01', 'p/02'] + seq[4:]
    parcial = {s: [80 + (i + 1) * 176, 90, 0] for i, s in enumerate(seq[:3])}; parcial.pop('p/01')
    r = node(seq=seq, abre=['p/00', 'p/07'], cols=5, p=p, itens=itens, nova=nova, fora=['p/d0', 'p/d1'], parcial=parcial)
    MS, G = r['MS'], r['grade']['p']

    # fileiras: ninguém em cima de ninguém, capítulo começa fileira nova com vão para o adesivo, e ler a mesa arrumada devolve a mesma ordem
    assert len(G) == 12 and len({(q[0], q[1]) for q in G.values()}) == 12 and all(q[2] == 0 for q in G.values())
    assert G['p/00'][0] == G['p/07'][0] == MS['X0'] + MS['PAS'], 'slide que abre capítulo começa a fileira'
    assert G['p/05'][1] - G['p/00'][1] == MS['LIN'] and G['p/07'][1] - G['p/05'][1] == MS['LIN'] + MS['CAP']
    assert max(sum(1 for q in G.values() if q[1] == y) for y in {q[1] for q in G.values()}) <= 5
    assert r['volta'] == seq, 'arrumar e ler a ordem não pode mudar a ordem'

    # ler a ordem da mesa: de cima para baixo, da esquerda para a direita; fileira torta continua fileira
    assert r['ordem'] == ['p/05', 'p/01', 'p/02', 'p/03', 'p/04', 'p/06', 'p/07', 'p/08', 'p/09', 'p/10', 'p/11', 'p/00']

    # reescrever os itens: nada some, nada entra; o capítulo segue o slide que abria; a descartada segue a foto que vinha antes
    R = r['reitens']
    assert sorted(json.dumps(x, sort_keys=True) for x in R) == sorted(json.dumps(x, sort_keys=True) for x in itens)
    assert [x for x in R if isinstance(x, str) and not x.startswith('p/d')] == nova
    assert R[0] == 'p/d0' and R[R.index('p/03') - 1] == {'cap': 'B'} and R[R.index('p/00') - 1] == {'cap': 'A'}
    assert R[R.index('p/01') + 1] == 'p/d1' and R[-1] == {'cap': 'Solto'}

    # quem chega depois entra ao lado do anterior quando há vaga; sem vaga, embaixo. Ninguém cai em cima de ninguém
    C = r['completa']
    assert len(C) == 12 and C['p/00'] == parcial['p/00'] and C['p/02'] == parcial['p/02'], 'quem tinha lugar não sai do lugar'
    assert C['p/01'] == [parcial['p/00'][0] + MS['PAS'], 90, 0]
    pts = list(C.values()); assert all(abs(a[0] - b[0]) >= 40 or abs(a[1] - b[1]) >= 40 for i, a in enumerate(pts) for b in pts[i + 1:])


class _Rev:   # o que mesa.py usa de revela.py, sem carregar o laboratório
    PAPEL, TINTA, CINZA, LAR = (246, 244, 239), (29, 26, 21), (125, 118, 106), (226, 86, 27)
    PW, PH, PM = 3508, 2480, 200


def _rev():
    try: import revela; return revela
    except Exception: return None


def test_textos():
    B = {'nome': 'Teste', 'itens': ['a/1', {'cap': 'Serra'}, 'a/2'],
         'txt': {'sobre': '  Era janeiro.\nChovia.  ', 'lugar': 'Iporanga', 'caps': {'Serra': 'Subida', 'Vazio': '  '}, 'fecho': ''},
         'mesa': {'p': {'a/1': [0, 0, 0]}, 'n': [{'k': 'ini', 'x': 0, 'y': 0}, {'k': 'nota', 'x': 1, 'y': 1, 't': 'rascunho'}, {'k': 'nota', 'x': 1, 'y': 1, 't': 'O portão', 'p': 'a/2'},
                                                 {'k': 'nota', 'x': 1, 'y': 1, 't': ' ', 'p': 'a/1'}]}}
    T = mesa.textos(B)
    assert T['sobre'] == 'Era janeiro.\nChovia.' and T['fecho'] == '' and T['lugar'] == 'Iporanga'
    assert T['caps'] == {'Serra': 'Subida'} and T['leg'] == {'a/2': 'O portão'}, 'só a nota colada num slide é legenda'
    V = mesa.textos({'itens': []}); assert V == {'sobre': '', 'fecho': '', 'lugar': '', 'equip': '', 'creditos': '', 'caps': {}, 'leg': {}}
    assert mesa.textos({'txt': 'x', 'mesa': []}) == V, 'estado torto não derruba a revelação'

    base = [('capa', None), ('foto', 1), ('cap', 'Serra'), ('foto', 2)]
    assert mesa.paginas({'txt': V}, list(base)) == base and mesa.paginas({}, list(base)) == base, 'álbum sem texto: o PDF sai igual'
    P = mesa.paginas({'txt': T}, list(base))
    assert P == [('capa', None), ('txt', 'sobre'), ('foto', 1), ('cap', 'Serra'), ('foto', 2), ('txt', 'fecho')], 'abertura depois da capa; o lugar da ficha pede a página do fim'

    R = _rev()
    if R is None: return 'sem revela'
    from PIL import Image, ImageDraw, ImageFont
    class Pil: pass
    Pil.Image, Pil.ImageDraw, Pil.ImageFont = Image, ImageDraw, ImageFont
    job = {'titulo': 'Teste', 'ano': '2026', 'fotos': [{'pid': 'a/1', 'pos': 1, 'cap': ''}, {'pid': 'a/2', 'pos': 2, 'cap': 'Serra'}], 'caps': ['Serra'], 'txt': T}
    tinta = lambda pg, cx: sum(1 for px in pg.crop(cx).resize((200, 100)).getdata() if sum(px) < 500)
    a = mesa.pagina(R, Pil, job, 'txt', 'sobre'); f = mesa.pagina(R, Pil, job, 'txt', 'fecho')
    assert a.size == (R.PW, R.PH) and tinta(a, (R.PM, R.PM + 100, R.PW - R.PM, R.PH - R.PM)) > 20, 'a abertura tem de estar escrita'
    assert tinta(f, (R.PM, R.PH - R.PM - 200, R.PW - R.PM, R.PH - R.PM)) > 5, 'a ficha (lugar) vai no pé da página do fim'
    c0 = R.pg_capitulo(Pil, job, 'Serra', 1); c1 = mesa.pagina(R, Pil, job, 'cap', 'Serra', c0.copy())
    assert c0.tobytes() != c1.tobytes(), 'o texto do capítulo entra na página do capítulo'
    im = Image.new('RGB', (900, 600), (90, 90, 90))
    f1 = R.pg_foto(Pil, job, job['fotos'][0], im); f2 = R.pg_foto(Pil, job, job['fotos'][1], im)
    assert mesa.pagina(R, Pil, job, 'foto', job['fotos'][0], f1.copy()).tobytes() == f1.tobytes(), 'foto sem legenda não muda'
    g2 = mesa.pagina(R, Pil, job, 'foto', job['fotos'][1], f2.copy())
    assert g2.tobytes() != f2.tobytes() and g2.crop((0, 0, R.PW, R.PH - R.PM)).tobytes() == f2.crop((0, 0, R.PW, R.PH - R.PM)).tobytes(), 'a legenda fica no pé, sem encostar na foto'
    job0 = dict(job, txt=V)
    assert mesa.pagina(R, Pil, job0, 'cap', 'Serra', c0.copy()).tobytes() == c0.tobytes()
    longo = dict(job, txt=dict(T, sobre='palavra ' * 900))
    assert mesa.pagina(R, Pil, longo, 'txt', 'sobre').size == (R.PW, R.PH), 'texto comprido demais não estoura a página'


if __name__ == '__main__':
    test_contas(); print('ok   mesa: fileiras, ordem lida da mesa, capítulos presos aos slides, ninguém some')
    r = test_textos(); print('ok   mesa: abertura, capítulo, legenda e fecho' + (' (páginas não desenhadas: revela.py não carregou)' if r else ' chegam às páginas do PDF'))
