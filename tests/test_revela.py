"""Arquivo v3 · laboratório (v3/revela.py): o envelope do álbum fechado, Revelar (PDF) e Ampliar (fotos em alta).
Roda com fotos de mentira numa pasta temporária; a saída vai para $ARQ_LAB dentro dela. Não toca em foto nem em estado real.
Uso: .venv/bin/python tests/test_v3_revela.py
"""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, sys, tempfile, threading, time, hashlib, shutil, urllib.request, urllib.error
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp(prefix='arq_lab_')
PREVIA = os.path.join(T, 'SISTEMA', 'previa'); LAB = os.path.join(T, 'saida_lab'); MAC = os.path.join(T, 'mac'); SSD = os.path.join(T, 'ssd')
os.environ['ARQ_LAB'] = LAB; os.environ.pop('ARQ_ESTADO', None); os.environ.pop('ARQ_ORIGENS', None)
for v in 'tcb': os.makedirs(os.path.join(PREVIA, 'PASTA_A', v))
os.makedirs(os.path.join(MAC, 'PASTA_A')); os.makedirs(os.path.join(SSD, '2020', 'PASTA_A'))


def original(caminho, i, barra=False):
    """1200x800: um degradê colorido; com barra, uma faixa branca em pé no meio, para ver para que lado a foto gira."""
    y, x = np.mgrid[0:800, 0:1200]
    a = np.dstack([x * 200 // 1200 + 20, y * 160 // 800 + 30 + i * 5, np.full_like(x, 60 + i * 20)]).astype(np.uint8)
    if barra: a[:] = 30; a[:, 590:610] = 255
    Image.fromarray(a).save(caminho, 'JPEG', quality=92)
    return a


fotos = []
for i in range(6):
    fid = '%04d.jpg' % i; o = os.path.join(MAC, 'PASTA_A', 'A%d.jpg' % i)
    onde = os.path.join(SSD, '2020', 'PASTA_A', 'A3.jpg') if i == 3 else o          # a 3 saiu do Mac: só existe no SSD, dentro do ano
    if i != 4:                                                                     # a 4 não tem original em lugar nenhum
        a = original(onde, i, barra=(i == 1))
        for v in 'tcb': Image.fromarray(a).resize((300, 200)).save(os.path.join(PREVIA, 'PASTA_A', v, fid), 'JPEG')
    else:
        for v in 'tcb': Image.new('RGB', (300, 200), (90, 40, 40)).save(os.path.join(PREVIA, 'PASTA_A', v, fid), 'JPEG')
    fotos.append({'id': fid, 'n': i + 1, 'web': 't/' + fid, 'w': 300, 'h': 200, 'dt': '2020-01-02T10:0%d:00' % i, 'bw': False, 'nota': 'A%d.jpg' % i, 'orig': o})
json.dump({'slug': 'PASTA_A', 'origem': os.path.join(MAC, 'PASTA_A'), 'photos': fotos}, open(os.path.join(PREVIA, 'PASTA_A', 'album.json'), 'w'))
DATA = {'gerado': 'teste', 'units': [{'slug': 'PASTA_A', 'titulo': 'A', 'ano': '2020', 'data': '2020-01-02', 'ordem': [], 'origem': os.path.join(MAC, 'PASTA_A')}],
        'pools': {'PASTA_A': {'origem': os.path.join(MAC, 'PASTA_A'), 'photos': fotos}}, 'montinhos': {}}
open(os.path.join(PREVIA, 'data.js'), 'w').write('window.DATA=' + json.dumps(DATA) + ';')
json.dump({'fontes': [SSD, MAC]}, open(os.path.join(PREVIA, '_config.json'), 'w'))
original(os.path.join(MAC, 'PASTA_A', 'ARRASTADA.jpg'), 9)                         # foto arrastada do Finder: só está no registro do app
json.dump({'PASTA_A': [{'id': 'i0000.jpg', 'w': 300, 'h': 200, 'dt': '2020-01-03T09:00:00', 'bw': False, 'nota': 'ARRASTADA.jpg', 'orig': os.path.join(MAC, 'PASTA_A', 'ARRASTADA.jpg'), 'sha': 'x'}]},
          open(os.path.join(PREVIA, '_arquivo_import.json'), 'w'))
p = lambda i: 'PASTA_A/%04d.jpg' % i
ESTADO = {'t': 1, 'flag': {p(2): 0, p(5): 2}, 'star': {}, 'temas': {}, 'sug': {}, 'ui': {}, 'presets': {},
          'aj': {p(0): {'v': 'b'}, p(1): {'ang': 3, 'fx': {'l': -0.5}}},
          'albuns': {'a1': {'nome': 'Álbum de Teste', 'ano': '2020', 'alb': True, 'ordenado': 1, 'itens': [p(0), {'cap': 'Dois'}, p(1), p(2), p(3), p(4), p(5), 'PASTA_A/i0000.jpg']},
                     'm1': {'nome': 'Montinho aberto', 'ano': '2020', 'itens': []}}}
json.dump(ESTADO, open(os.path.join(PREVIA, '_arquivo.json'), 'w'))


def somas():
    r = {}
    for base in (MAC, SSD, PREVIA):
        for d, _, fs in os.walk(base):
            for f in fs:
                if f.lower().endswith('.jpg'): r[os.path.join(d, f)] = hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest()
    return r


ANTES = somas()
sys.argv = ['serve.py', PREVIA, '8894']; sys.path.insert(0, os.path.join(AQUI, '..', 'app'))
import serve
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(('127.0.0.1', 8894), serve.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
B = 'http://localhost:8894'
def get(u, h={}):
    try: r = urllib.request.urlopen(urllib.request.Request(B + u, headers=h)); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')
def post(u, o, h={'Origin': B}):
    try: r = urllib.request.urlopen(urllib.request.Request(B + u, data=json.dumps(o).encode(), headers=dict({'Content-Type': 'application/json'}, **h))); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')
def espera(i):
    for _ in range(600):
        e = next((x for x in get('/fila')[1]['fila'] if x['id'] == i), None)
        if e and e['estado'] in ('pronto', 'erro', 'parado'): return e
        time.sleep(.1)
    return {'estado': 'não terminou', 'erros': []}
ok = True
def confere(nome, cond):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome); ok = ok and bool(cond)

# ---- o plano, antes de qualquer trabalho
c, P = post('/revelar/plano', {'album': 'a1'}); NOME = 'Magnum_2020_ALBUM_DE_TESTE'; D = os.path.join(LAB, NOME)
confere('plano: só a sequência conta (sem descartada, sem removida), com capítulo', c == 200 and (P['fotos'], P['capitulos'], P['descartadas'], P['removidas']) == (5, 1, 1, 1))
confere('plano: nome e pasta de destino, ainda sem criar nada', P['nome'] == NOME and P['destino'] == D and P['existe'] is False and not os.path.exists(LAB))
confere('plano: avisa o original que falta, e acha no SSD o que saiu do Mac', [f['pos'] for f in P['faltam']] == [4] and P['ajustadas'] == 2)
confere('recusa pedido sem origem, de outro site e de outro Host', post('/revelar', {'album': 'a1', 'tipo': 'ampliar'}, {})[0] == 403
        and post('/revelar', {'album': 'a1', 'tipo': 'ampliar'}, {'Origin': 'https://exemplo.com'})[0] == 403 and post('/revelar/plano', {'album': 'a1'}, {'Origin': B, 'Host': 'malvado.com'})[0] == 403
        and get('/fila', {'Origin': 'https://exemplo.com'})[0] == 403)
confere('recusa tipo que não existe, álbum que não existe e montinho que não foi fechado', post('/revelar', {'album': 'a1', 'tipo': 'apagar'})[0] == 400
        and post('/revelar', {'album': 'nao_existe', 'tipo': 'ampliar'})[0] == 400 and post('/revelar/plano', {'album': 'm1'})[0] == 400)
confere('nada entrou na fila com os pedidos recusados', get('/fila')[1]['fila'] == [])

# ---- ampliar
c, r = post('/revelar', {'album': 'a1', 'tipo': 'ampliar'}); e = espera(r['envelopes'][0]['id'])
arq = lambda n: os.path.join(D, '%s_%03d.jpg' % (NOME, n))
confere('ampliar: termina, conta as fotos feitas e diz qual faltou', c == 200 and e['estado'] == 'pronto' and e['feitas'] == 4 and e['total'] == 5 and any('faltou o original' in x and '004' in x for x in e['erros']))
confere('ampliar: nomes Magnum_<ano>_<ALBUM>_<PPP>.jpg na ordem do álbum', sorted(n for n in os.listdir(D) if n.endswith('.jpg') and '_contato_' not in n) == [os.path.basename(arq(n)) for n in (1, 2, 3, 5)])
a1 = np.asarray(Image.open(arq(1)).convert('RGB')).astype(int)
confere('ampliar: resolução cheia do original e meu P&B aplicado', Image.open(arq(1)).size == (1200, 800) and np.abs(a1[..., 0] - a1[..., 1]).max() <= 3 and np.abs(a1[..., 1] - a1[..., 2]).max() <= 3)
i2 = Image.open(arq(2)); a2 = np.asarray(i2.convert('L')).astype(float); w2, h2 = i2.size
confere('ampliar: endireitar corta o mínimo e mantém a proporção', 1000 < w2 < 1200 and abs(w2 / h2 - 1.5) < .01)
cx = lambda faixa: float(np.nonzero(faixa > 128)[1].mean())                           # onde está a faixa branca
confere('ampliar: gira para o mesmo lado da lupa e do app antigo (ângulo positivo = sentido anti-horário)', cx(a2[-80:]) - cx(a2[:80]) > 20)
confere('ampliar: o ajuste de luz foi aplicado (fundo mais escuro que no original)', np.median(a2) < 30 * .8)
confere('ampliar: achou no SSD a foto que saiu do Mac, e a arrastada do Finder entrou', os.path.exists(arq(3)) and os.path.exists(arq(5)) and Image.open(arq(5)).size == (1200, 800))
M = json.load(open(os.path.join(D, '_ampliado.json')))
confere('ampliar: o manifesto diz de que original saiu cada arquivo', [f['pid'] for f in M['fotos']] == [p(0), p(1), p(3), 'PASTA_A/i0000.jpg'] and M['fotos'][2]['orig'] == os.path.join(SSD, '2020', 'PASTA_A', 'A3.jpg') and M['album'] == 'a1')
confere('a fila não devolve o pedido inteiro e fica gravada ao lado do estado', all('pedido' not in x for x in get('/fila')[1]['fila']) and os.path.exists(os.path.join(PREVIA, '_arquivo_fila.json')))

# ---- revelar (PDF)
c, r = post('/revelar', {'album': 'a1', 'tipos': ['revelar']}); e = espera(r['envelopes'][0]['id'])
import pypdfium2 as pdfium
pdf = os.path.join(D, NOME + '.pdf')
confere('revelar: PDF e PDF leve na pasta, sem folha de contato separada (a prova fica dentro dos PDFs)', e['estado'] == 'pronto' and all(os.path.exists(os.path.join(D, NOME + s)) for s in ('.pdf', '_leve.pdf')) and not os.path.exists(os.path.join(D, NOME + '_contato.pdf')) and os.path.exists(os.path.join(D, '_manifesto.json')))
doc = pdfium.PdfDocument(pdf); n = len(doc); tam = [round(x) for x in doc[0].get_size()]; doc.close()
nc = n - 7   # as folhas da prova de contato, no fim do proprio PDF
confere('revelar: capa + página do capítulo + uma foto por página + as folhas de contato no fim, A4 paisagem', nc >= 1 and n == 1 + 1 + 5 + nc and tam == [842, 595])
confere('revelar: o PDF leve é menor, e a foto sem original entra em baixa com aviso', os.path.getsize(pdf[:-4] + '_leve.pdf') < os.path.getsize(pdf) and any('em baixa' in x and '004' in x for x in e['erros']))
confere('revelar: não deixa resto de trabalho na pasta', not [x for x in os.listdir(D) if x.startswith('.pdf_')])
c, P = post('/revelar/plano', {'album': 'a1'})
confere('plano de novo: a pasta já existe, com 4 fotos e o PDF, e nada a trocar', P['existe'] and P['ja'] == {'jpg': 4, 'pdf': True, 'trocam': 0})

# ---- o álbum mudou: a ordem trocou e uma foto saiu. O que estava ampliado não é apagado
c, E = get('/estado'); E['albuns']['a1']['itens'] = [p(1), p(0), {'cap': 'Dois'}, p(2), p(4), p(5), 'PASTA_A/i0000.jpg']
c, r = post('/estado', {'base': E['t'], 'estado': E}); velhos = {n: open(os.path.join(D, n), 'rb').read() for n in os.listdir(D) if n.endswith('.jpg') and '_contato_' not in n}
c, P = post('/revelar/plano', {'album': 'a1'})
confere('plano: diz quantas fotos antigas saem do lugar', P['ja']['trocam'] == 4 and P['fotos'] == 4)
c, r = post('/revelar', {'album': 'a1', 'tipo': 'ampliar'}); e = espera(r['envelopes'][0]['id'])
SB = os.path.join(D, '_substituidas')
confere('reampliar: as antigas vão para _substituidas, inteiras', e['estado'] == 'pronto' and os.path.isdir(SB) and all(open(os.path.join(SB, n), 'rb').read() == b for n, b in velhos.items()))
confere('reampliar: a pasta fica só com a sequência nova', sorted(n for n in os.listdir(D) if n.endswith('.jpg') and '_contato_' not in n) == [os.path.basename(arq(n)) for n in (1, 2, 4)] and Image.open(arq(2)).size == (1200, 800))
confere('o envelope velho do mesmo serviço sai da lista; tirar da lista não apaga a pasta', len([x for x in get('/fila')[1]['fila'] if x['tipo'] == 'ampliar']) == 1
        and post('/fila/tirar', {'id': e['id']})[1].get('ok') == 1 and os.path.exists(arq(1)) and not [x for x in get('/fila')[1]['fila'] if x['id'] == e['id']])

# ---- outro álbum com o mesmo nome não cai na mesma pasta
c, E = get('/estado'); E['albuns']['a2'] = {'nome': 'Álbum de teste', 'ano': '2020', 'alb': True, 'itens': [p(3)]}
post('/estado', {'base': E['t'], 'estado': E}); c, P = post('/revelar/plano', {'album': 'a2'})
confere('álbum diferente com o mesmo nome ganha outra pasta', P['nome'] == NOME + '_2' and P['existe'] is False)

confere('nenhum original e nenhuma prévia foi alterado', somas() == ANTES)
confere('nada foi escrito fora da pasta do laboratório e do estado do app', sorted(os.listdir(T)) == ['SISTEMA', 'mac', 'saida_lab', 'ssd'] and sorted(os.listdir(os.path.join(T, 'SISTEMA'))) == ['previa']
        and sorted(x for x in os.listdir(PREVIA) if x.startswith('_')) == ['_arquivo.json', '_arquivo_fila.json', '_arquivo_hist', '_arquivo_import.json', '_config.json'])
srv.shutdown()
shutil.rmtree(T, ignore_errors=True)
print('TUDO CERTO' if ok else 'HOUVE FALHA'); sys.exit(0 if ok else 1)
