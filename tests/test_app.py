"""Arquivo v3: servidor novo. Roda com dados de mentira numa pasta temporária; não toca nas fotos nem no estado real."""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, sys, tempfile, threading, urllib.request, urllib.error
AQUI = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp(prefix='arq_teste_')
os.makedirs(os.path.join(T, 'PASTA_A', 't')); os.makedirs(os.path.join(T, 'J_x', 't'))
open(os.path.join(T, 'PASTA_A', 't', '0000.jpg'), 'wb').write(b'\xff\xd8\xff\xd9')
open(os.path.join(T, 'segredo.txt'), 'w').write('nao pode sair')
foto = lambda i, **k: dict({'id': i, 'n': 1, 'web': 't/' + i, 'w': 300, 'h': 200, 'dt': '2020-01-02T10:00:00', 'bw': False, 'nota': 'X.JPG'}, **k)
DATA = {'gerado': 'teste', 'units': [{'slug': 'PASTA_A', 'titulo': 'Álbum A', 'ano': '2020', 'data': '2020-01-02', 'ordem': ['0000.jpg'], 'origem': '/fotos/PASTA_A'}],
        'pools': {'PASTA_A': {'origem': '/fotos/PASTA_A', 'photos': [foto('0000.jpg'), foto('0001.jpg')]}, 'J_x': {'photos': [foto('0000.jpg', src='PASTA_A/0000.jpg')]}}, 'montinhos': {'2020': [{'id': 'm1', 'nome': 'Monte', 'fotos': ['PASTA_A/0000.jpg', 'PASTA_A/0001.jpg']}]}}
open(os.path.join(T, 'data.js'), 'w').write('window.DATA=' + json.dumps(DATA) + ';')
json.dump({'nova': {'voto': {'PASTA_A/0000.jpg': 1, 'PASTA_A/0001.jpg': 0, 'NAO_EXISTE/0.jpg': 1}}, 'aj': {'PASTA_A': {'0000.jpg': {'ang': 1.5, 'fx': {'l': -.2}}}}, 'ver': {'PASTA_A': {'0001.jpg': 'pb'}}}, open(os.path.join(T, '_estado.json'), 'w'))
sys.argv = ['serve.py', T, '8893']; sys.path.insert(0, os.path.join(AQUI, '..', 'app'))
import serve
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(('127.0.0.1', 8893), serve.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
B = 'http://localhost:8893'
def get(p, h={}):
    try: r = urllib.request.urlopen(urllib.request.Request(B + p, headers=h)); return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
def post(p, o, h={}):
    try: r = urllib.request.urlopen(urllib.request.Request(B + p, data=json.dumps(o).encode(), headers=dict({'Content-Type': 'application/json'}, **h))); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')
ok = True
def confere(nome, cond):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome); ok = ok and bool(cond)

c, b = get('/catalogo'); C = json.loads(b)
confere('catálogo traz a pasta do José e ignora a junção', c == 200 and [P['s'] for P in C['pastas']] == ['PASTA_A'] and len(C['pastas'][0]['f']) == 2)
confere('a sugestão do editor vem só como marca', C['pastas'][0]['f'][0][5] == 1 and C['pastas'][0]['f'][1][5] == 0)
c, b = get('/estado'); E = json.loads(b)
confere('importa as marcas do app antigo e ignora foto que não existe', E['flag'] == {'PASTA_A/0000.jpg': 1, 'PASTA_A/0001.jpg': 0})
confere('importa ajustes e versão', E['aj'].get('PASTA_A/0000.jpg') == {'ang': 1.5, 'fx': {'l': -.2}} and E['aj'].get('PASTA_A/0001.jpg') == {'v': 'b'})
confere('montinho do editor vira sugestão, não tema', len(E['sug']) == 1 and not E['temas'])
confere('o estado do app antigo não foi alterado', 'nova' in json.load(open(os.path.join(T, '_estado.json'))) and 'flag' not in json.load(open(os.path.join(T, '_estado.json'))))
E['flag']['PASTA_A/0001.jpg'] = 1
c, r = post('/estado', {'base': E['t'], 'estado': E}); t2 = r.get('t')
confere('grava', c == 200 and r.get('ok') == 1)
c, r = post('/estado', {'base': E['t'], 'estado': E})
confere('gravação com base velha é recusada (outra janela gravou)', c == 409 and r.get('conflito') == 1)
c, r = post('/estado', {'base': t2, 'estado': {'sem': 'flag'}})
confere('estado malformado é recusado', c == 400)
confere('gravou no disco', json.load(open(os.path.join(T, '_arquivo.json')))['flag']['PASTA_A/0001.jpg'] == 1)
confere('serve a foto', get('/img/PASTA_A/t/0000.jpg')[0] == 200)
confere('não sai da pasta de fotos', get('/img/..%2F/t/segredo.txt')[0] == 404 and get('/img/PASTA_A/t/..%2F..%2Fsegredo.txt')[0] == 404 and get('/js/..%2Fserve.py')[0] == 404)
confere('recusa pedido vindo de outro site', get('/estado', {'Origin': 'https://exemplo.com'})[0] == 403 and post('/estado', {'base': t2, 'estado': E}, {'Origin': 'https://exemplo.com'})[0] == 403)
confere('recusa outro Host', get('/estado', {'Host': 'malvado.com'})[0] == 403)
# ---- foto arrastada do Finder para um montinho
import io, urllib.parse
from PIL import Image as _Im
DEST = os.path.join(T, 'destino'); os.environ['ARQ_DESTINO'] = DEST
def jpg(cor):
    b = io.BytesIO(); _Im.new('RGB', (600, 400), cor).save(b, 'JPEG'); return b.getvalue()
def sobe(slug, nome, dados, h={'Origin': B}):
    try: r = urllib.request.urlopen(urllib.request.Request(B + '/importa/' + urllib.parse.quote(slug) + '?nome=' + urllib.parse.quote(nome), data=dados, headers=h)); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')
F1 = jpg((200, 30, 30))
c, r = sobe('PASTA_A', 'NOVA.JPG', F1)
pasta = os.path.join(DEST, 'PASTA_A')
confere('foto arrastada é copiada para a pasta do montinho', c == 200 and r.get('pid') == 'PASTA_A/i0000.jpg' and open(os.path.join(pasta, 'NOVA.JPG'), 'rb').read() == F1)
C = json.loads(get('/catalogo')[1]); f = C['pastas'][0]['f']
confere('a foto nova aparece no catálogo', len(f) == 3 and f[2][0] == 'i0000.jpg' and f[2][6] == 'NOVA.JPG' and f[2][1:3] == [600, 400])
confere('serve a miniatura da foto nova, em cor e em P&B', all(get('/img/PASTA_A/%s/i0000.jpg' % v)[0] == 200 for v in 'tcb') and get('/mini/PASTA_A/t/i0000.jpg')[0] == 200)
c, r = sobe('PASTA_A', 'NOVA.JPG', F1)
confere('a mesma foto não entra duas vezes', c == 200 and r.get('repetida') == 1 and len(json.loads(get('/catalogo')[1])['pastas'][0]['f']) == 3)
c, r = sobe('PASTA_A', 'NOVA.JPG', jpg((30, 30, 200)))
confere('nome igual com foto diferente não passa por cima', c == 200 and r.get('nome') == 'NOVA (2).JPG' and open(os.path.join(pasta, 'NOVA.JPG'), 'rb').read() == F1 and sorted(os.listdir(pasta)) == ['NOVA (2).JPG', 'NOVA.JPG'])
confere('recusa o que não é foto', sobe('PASTA_A', 'virus.sh', b'#!/bin/sh')[0] == 400 and sobe('PASTA_A', 'falsa.jpg', b'isto nao e foto')[0] == 400 and sorted(os.listdir(pasta)) == ['NOVA (2).JPG', 'NOVA.JPG'])
c, r = sobe('PASTA_A', '../../fora.jpg', jpg((1, 2, 3)))
confere('nome com caminho não sai da pasta', c == 200 and r.get('nome') == 'fora.jpg' and not os.path.exists(os.path.join(T, 'fora.jpg')) and os.path.exists(os.path.join(pasta, 'fora.jpg')))
confere('recusa montinho que não existe', sobe('NAO_EXISTE', 'a.jpg', F1)[0] == 409)
confere('recusa envio de outro site ou sem origem', sobe('PASTA_A', 'b.jpg', F1, {'Origin': 'https://exemplo.com'})[0] == 403 and sobe('PASTA_A', 'b.jpg', F1, {})[0] == 403)
srv.shutdown()
import shutil; shutil.rmtree(T, ignore_errors=True)
print('TUDO CERTO' if ok else 'HOUVE FALHA'); sys.exit(0 if ok else 1)
