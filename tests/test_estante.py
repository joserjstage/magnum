"""Arquivo v3 · estante (v3/estante.py): os álbuns revelados, um livro por pasta de LABORATORIO.
Roda com um laboratório de mentira numa pasta temporária ($ARQ_LAB), o Lixo em $ARQ_LIXO e o cache das páginas em $ARQ_ESTANTE.
Não toca no LABORATORIO de verdade, nem no Lixo do Mac, nem em foto ou estado real.
Uso: .venv/bin/python tests/test_v3_estante.py
"""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, sys, tempfile, threading, hashlib, shutil, io, urllib.request, urllib.error
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp(prefix='arq_est_')
PREVIA = os.path.join(T, 'SISTEMA', 'previa'); LAB = os.path.join(T, 'lab'); LIXO = os.path.join(T, 'lixo'); CACHE = os.path.join(T, 'paginas')
os.environ['ARQ_LAB'] = LAB; os.environ['ARQ_LIXO'] = LIXO; os.environ['ARQ_ESTANTE'] = CACHE
for k in ('ARQ_ESTADO', 'ARQ_ORIGENS', 'ARQ_DESTINO'): os.environ.pop(k, None)
os.makedirs(PREVIA)
open(os.path.join(PREVIA, 'data.js'), 'w').write('window.DATA=' + json.dumps({'gerado': 'teste', 'units': [], 'pools': {}, 'montinhos': {}}) + ';')
ESTADO = {'t': 1, 'flag': {}, 'star': {}, 'aj': {}, 'ui': {}, 'albuns': {'a1': {'nome': 'Álbum A', 'ano': '2020', 'alb': True, 'itens': []}}}
json.dump(ESTADO, open(os.path.join(PREVIA, '_arquivo.json'), 'w'))


def pdf(caminho, n, tam=(842, 595)):
    P = [Image.new('RGB', tam, (40 + 60 * i, 90, 120)) for i in range(n)]
    P[0].save(caminho, 'PDF', save_all=True, append_images=P[1:])


def livro(nome, alto=0, leve=0, contato=False, man=None, jpg=0, amp=None):
    d = os.path.join(LAB, nome); os.makedirs(d)
    if alto: pdf(os.path.join(d, nome + '.pdf'), alto)
    if leve: pdf(os.path.join(d, nome + '_leve.pdf'), leve)
    if contato: pdf(os.path.join(d, nome + '_contato.pdf'), 1)
    if man: json.dump(man, open(os.path.join(d, '_manifesto.json'), 'w'))
    if amp: json.dump(amp, open(os.path.join(d, '_ampliado.json'), 'w'))
    for i in range(jpg): Image.new('RGB', (30, 20), (9, 9, 9)).save(os.path.join(d, '%s_%03d.jpg' % (nome, i + 1)))
    return d


def somas(base):
    r = {}
    for d, _, fs in os.walk(base):
        for f in (x for x in fs if not os.path.islink(os.path.join(d, x))): r[os.path.relpath(os.path.join(d, f), base)] = hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest()
    return r


sys.argv = ['serve.py', PREVIA, '8897']; sys.path.insert(0, os.path.join(AQUI, '..', 'app'))
import serve, estante, revela
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(('127.0.0.1', 8897), serve.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
B = 'http://localhost:8897'
def get(u, h={}, cru=False):
    try: r = urllib.request.urlopen(urllib.request.Request(B + u, headers=h)); b = r.read(); return r.status, (b if cru else json.loads(b))
    except urllib.error.HTTPError as e: return e.code, e.read()
def post(u, o, h={'Origin': B}):
    try: r = urllib.request.urlopen(urllib.request.Request(B + u, data=json.dumps(o).encode(), headers=dict({'Content-Type': 'application/json'}, **h))); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')
ok = True
def confere(nome, cond):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome); ok = ok and bool(cond)

# ---- sem laboratório ainda
c, r = get('/estante')
confere('sem pasta de laboratório: estante vazia, e a pasta não é criada', c == 200 and r['livros'] == [] and r['lab'] == LAB and not os.path.exists(LAB))

# ---- os livros
A_, V_, S_ = 'Magnum_2020_ALBUM_A', 'Magnum_2019_VELHO', 'Magnum_2020_SO_FOTOS'
DA = livro(A_, alto=3, leve=3, contato=True, man={'album': 'a1', 'titulo': 'Álbum A', 'ano': '2020', 'nome': A_, 'fotos': [{'pid': 'x/1'}, {'pid': 'x/2'}]})
DV = livro(V_, leve=2, jpg=4)                                                       # revelação sem manifesto: conta os JPG, não liga a álbum nenhum
DS = livro(S_, jpg=3, amp={'album': 'a9', 'titulo': 'Só fotos', 'ano': '2020', 'fotos': [{'arq': 'x'}] * 3})   # só ampliado: sem PDF para folhear
os.makedirs(os.path.join(LAB, '_substituidas')); os.makedirs(os.path.join(LAB, '.oculta')); os.makedirs(os.path.join(LAB, 'notas')); open(os.path.join(LAB, 'notas', 'a.txt'), 'w').write('x')
open(os.path.join(LAB, 'solto.pdf'), 'w').write('x'); os.symlink(DA, os.path.join(LAB, 'Magnum_2020_ATALHO'))
ANTES = somas(LAB)
c, r = get('/estante'); L = {b['nome']: b for b in r['livros']}
confere('um livro por pasta de revelação; pasta comum, escondida, atalho e arquivo solto não entram', c == 200 and sorted(L) == sorted([A_, V_, S_]))
a, v, s = L[A_], L[V_], L[S_]
confere('o manifesto dá o álbum, o título, o ano e a conta de fotos', (a['album'], a['titulo'], a['ano'], a['fotos']) == ('a1', 'Álbum A', '2020', 2))
confere('sem manifesto: ano pelo nome da pasta, fotos pelos JPG, sem álbum', (v['album'], v['titulo'], v['ano'], v['fotos'], v['jpg']) == ('', '', '2019', 4, 4))
confere('só ampliado: o álbum vem do _ampliado.json, e não há o que folhear', (s['album'], s['fotos'], s['folhear'], s['pdf'], s['leve'], s['contato']) == ('a9', 3, False, '', '', ''))
confere('o que existe tem endereço, o que não existe vem vazio', a['pdf'] and a['leve'] and a['contato'] and a['folhear'] and v['pdf'] == '' and v['leve'] and v['contato'] == '' and v['folhear'])
confere('a listagem não entrega caminho do disco', not any(k.startswith('_') or (isinstance(x, str) and T in x) for b in r['livros'] for k, x in b.items()))
confere('recusa pedido de outro site, de outro Host e POST sem origem', get('/estante', {'Origin': 'https://exemplo.com'})[0] == 403 and get('/estante', {'Host': 'malvado.com'})[0] == 403
        and post('/estante/paginas', {'nome': A_}, {})[0] == 403 and post('/estante/lixo', {'nome': A_}, {})[0] == 403 and post('/estante/lixo', {'nome': A_}, {'Origin': 'https://exemplo.com'})[0] == 403)

# ---- folhear
c, P = post('/estante/paginas', {'nome': A_})
confere('folhear: uma imagem por página do PDF leve', c == 200 and P['n'] == 3 and len(P['paginas']) == 3 and P['paginas'][0].startswith('/estante/pg/%s/001.jpg' % A_))
c, b1 = get(P['paginas'][0], cru=True); im = Image.open(io.BytesIO(b1)) if c == 200 else None
confere('a página vem em JPG, no tamanho de tela, na proporção do PDF', c == 200 and im.format == 'JPEG' and max(im.size) == estante.LADO and abs(im.size[0] / im.size[1] - 842 / 595) < .01)
c, b3 = get(P['paginas'][2], cru=True)
confere('cada página é a sua (a 1 e a 3 são diferentes)', c == 200 and Image.open(io.BytesIO(b1)).getpixel((50, 50)) != Image.open(io.BytesIO(b3)).getpixel((50, 50)))
guard = [os.path.join(d, f) for d, _, fs in os.walk(CACHE) for f in fs]
confere('as páginas ficam guardadas fora do laboratório, só as que foram pedidas', sorted(os.path.basename(x) for x in guard) == ['001.jpg', '003.jpg'] and somas(LAB) == ANTES)
m0 = os.path.getmtime(guard[0]); get(P['paginas'][0], cru=True)
confere('a página guardada não é refeita', os.path.getmtime(guard[0]) == m0)
confere('página que não existe, livro que não existe e nome torto: 404', get('/estante/pg/%s/004.jpg' % A_, cru=True)[0] == 404 and get('/estante/pg/%s/000.jpg' % A_, cru=True)[0] == 404
        and get('/estante/pg/NAO_EXISTE/001.jpg', cru=True)[0] == 404 and get('/estante/pg/..%2F..%2Fx/001.jpg', cru=True)[0] == 404 and get('/estante/pg/_substituidas/001.jpg', cru=True)[0] == 404
        and get('/estante/pg/%s/001.jpg' % S_, cru=True)[0] == 404)
confere('livro sem PDF: nada a folhear', post('/estante/paginas', {'nome': S_})[1]['n'] == 0 and post('/estante/paginas', {'nome': 'NAO_EXISTE'})[1]['n'] == 0)
c, P2 = post('/estante/paginas', {'nome': V_})
confere('sem PDF leve não há páginas do pesado; com leve, folheia o leve', P2['n'] == 2)

# ---- as teclas PDF, PDF leve, Contato
for q, arq in (('pdf', A_ + '.pdf'), ('leve', A_ + '_leve.pdf'), ('contato', A_ + '_contato.pdf')):
    c, b = get('/estante/arq/%s/%s' % (A_, q), cru=True)
    confere('tecla %s: entrega o arquivo da pasta, inteiro' % q, c == 200 and b == open(os.path.join(DA, arq), 'rb').read())
confere('arquivo que o livro não tem, tipo que não existe e manifesto: 404', get('/estante/arq/%s/pdf' % V_, cru=True)[0] == 404 and get('/estante/arq/%s/contato' % V_, cru=True)[0] == 404
        and get('/estante/arq/%s/_manifesto.json' % A_, cru=True)[0] == 404 and get('/estante/arq/%s/..' % A_, cru=True)[0] == 404)

# ---- Pasta (o Finder não é aberto no teste)
aberto = []; Popen0 = estante.subprocess.Popen; estante.subprocess.Popen = lambda a, **k: aberto.append(a)
c1, _ = post('/estante/abrir', {'nome': A_}); c2, _ = post('/estante/abrir', {'nome': 'NAO_EXISTE'}); c3, _ = post('/estante/abrir', {'nome': '../lab'})
estante.subprocess.Popen = Popen0
confere('Pasta: abre a pasta do livro no Finder, e só pasta que a estante listou', (c1, c2, c3) == (200, 404, 404) and aberto == [['open', DA]])

# ---- Jogar fora
c, r = post('/estante/lixo', {'nome': 'NAO_EXISTE'}); c2, r2 = post('/estante/lixo', {'nome': '_substituidas'}); c3, r3 = post('/estante/lixo', {'nome': 'Magnum_2020_ATALHO'})
confere('jogar fora: recusa o que a estante não listou, e nada sai do lugar', (c, c2, c3) == (409, 409, 409) and somas(LAB) == ANTES and not os.path.exists(LIXO))
F = revela.fila(serve)
with F.lock: F.env.append({'id': 'e1', 'album': 'a1', 'tipo': 'revelar', 'titulo': 'Álbum A', 'nome': A_, 'destino': DA, 'estado': 'revelando', 'erros': []})
c, r = post('/estante/lixo', {'nome': A_})
confere('jogar fora: recusa enquanto o laboratório trabalha neste álbum', c == 409 and 'andamento' in r['erro'] and os.path.isdir(DA) and somas(LAB) == ANTES)
with F.lock: F.env[0]['estado'] = 'pronto'; F.env.append({'id': 'e2', 'album': 'zz', 'tipo': 'revelar', 'nome': V_, 'destino': DV, 'estado': 'pronto', 'erros': []})
SA = somas(DA); c, r = post('/estante/lixo', {'nome': A_})
confere('jogar fora: a pasta vai inteira para o Lixo, nada é apagado', c == 200 and r['ok'] == 1 and not os.path.exists(DA) and somas(os.path.join(LIXO, A_)) == SA)
confere('jogar fora: os outros livros e o resto do laboratório ficam como estavam', {k: x for k, x in somas(LAB).items()} == {k: x for k, x in ANTES.items() if not k.startswith(A_ + os.sep)})
confere('jogar fora: o livro sai da estante, e as páginas guardadas dele também', sorted(b['nome'] for b in get('/estante')[1]['livros']) == sorted([V_, S_]) and not os.path.exists(os.path.join(CACHE, A_)))
confere('jogar fora: o envelope pronto deste livro sai da fila; o dos outros fica', [x['id'] for x in F.lista()] == ['e2'])
confere('jogar fora: o álbum continua no estado do app', get('/estado')[1]['albuns'] == ESTADO['albuns'])
DA = livro(A_, leve=1, man={'album': 'a1', 'titulo': 'Álbum A', 'fotos': []}); c, r = post('/estante/lixo', {'nome': A_})
confere('jogar fora de novo o mesmo nome: não passa por cima do que já está no Lixo', c == 200 and len([x for x in os.listdir(LIXO) if x.startswith(A_)]) == 2 and somas(os.path.join(LIXO, A_)) == SA)

# ---- o PDF foi refeito: as páginas guardadas são as novas
get(P2['paginas'][0], cru=True); velhas = [d for d, _, fs in os.walk(os.path.join(CACHE, V_)) if fs]
pdf(os.path.join(DV, V_ + '_leve.pdf'), 5); os.utime(os.path.join(DV, V_ + '_leve.pdf'), (2_000_000_000, 2_000_000_000))
c, P3 = post('/estante/paginas', {'nome': V_}); c2, _ = get(P3['paginas'][4], cru=True)
novas = [d for d, _, fs in os.walk(os.path.join(CACHE, V_)) if fs]
confere('revelou de novo: conta as páginas do PDF novo e troca as guardadas', P3['n'] == 5 and c2 == 200 and len(velhas) == 1 and len(novas) == 1 and novas != velhas and os.listdir(novas[0]) == ['005.jpg'])

confere('nada foi escrito na prévia além do estado e da fila do app', sorted(os.listdir(PREVIA)) == ['_arquivo.json', '_arquivo_fila.json', 'data.js'])
confere('nada foi escrito fora das pastas do teste', sorted(os.listdir(T)) == ['SISTEMA', 'lab', 'lixo', 'paginas'])
srv.shutdown()
shutil.rmtree(T, ignore_errors=True)
print('TUDO CERTO' if ok else 'HOUVE FALHA'); sys.exit(0 if ok else 1)
