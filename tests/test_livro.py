"""Arquivo v3 · o livro (v3/livro.py): a revelação imprime o livro do app antigo, com a prova de contato no fim.
As contas e o HTML são conferidos sem Chrome; a impressão de verdade só roda se houver Chrome na máquina.
Fotos de mentira numa pasta temporária; a saída vai para $ARQ_LAB dentro dela. Não toca em foto nem em estado real.
Uso: .venv/bin/python tests/test_v3_livro.py
"""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, re, sys, tempfile, threading, time, shutil, urllib.request, urllib.error
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp(prefix='arq_livro_')
PREVIA = os.path.join(T, 'SISTEMA', 'previa'); LAB = os.path.join(T, 'saida_lab'); MAC = os.path.join(T, 'mac'); LIXO = os.path.join(T, 'lixo')
os.environ['ARQ_LAB'] = LAB; os.environ['ARQ_LIXO'] = LIXO
for k in ('ARQ_ESTADO', 'ARQ_ORIGENS', 'ARQ_CHROME'): os.environ.pop(k, None)
for v in 'tcb': os.makedirs(os.path.join(PREVIA, 'PASTA_A', v))
os.makedirs(os.path.join(MAC, 'PASTA_A'))
N = 40                                                                   # 40 fotos: dois rolos (36 + 4, e a sobra pequena fica no último)
fotos = []
for i in range(N):
    fid = '%04d.jpg' % i; o = os.path.join(MAC, 'PASTA_A', 'A%d.jpg' % i)
    y, x = np.mgrid[0:400, 0:600]; a = np.dstack([x * 200 // 600 + 20, y * 160 // 400 + 30, np.full_like(x, 60 + i * 4)]).astype(np.uint8)
    if i < 8: Image.fromarray(a).save(o, 'JPEG', quality=90)             # só as do álbum precisam de original
    for v in 'tcb': Image.fromarray(a).resize((300, 200)).save(os.path.join(PREVIA, 'PASTA_A', v, fid), 'JPEG')
    fotos.append({'id': fid, 'n': i + 1, 'web': 't/' + fid, 'w': 300, 'h': 200, 'dt': '2020-01-02T10:00:00', 'bw': False, 'nota': 'A%d.jpg' % i, 'orig': o})
json.dump({'slug': 'PASTA_A', 'origem': os.path.join(MAC, 'PASTA_A'), 'photos': fotos}, open(os.path.join(PREVIA, 'PASTA_A', 'album.json'), 'w'))
DATA = {'gerado': 'teste', 'units': [{'slug': 'PASTA_A', 'titulo': 'A', 'ano': '2020', 'data': '2020-01-02', 'ordem': [], 'equip_cam': 'Ricoh GR III', 'origem': os.path.join(MAC, 'PASTA_A')}],
        'pools': {'PASTA_A': {'origem': os.path.join(MAC, 'PASTA_A'), 'photos': fotos}}, 'montinhos': {}}
open(os.path.join(PREVIA, 'data.js'), 'w').write('window.DATA=' + json.dumps(DATA) + ';')
json.dump({'fontes': [MAC]}, open(os.path.join(PREVIA, '_config.json'), 'w'))
p = lambda i: 'PASTA_A/%04d.jpg' % i
ESTADO = {'t': 1, 'flag': {p(3): 0, p(6): 2}, 'star': {}, 'temas': {}, 'sug': {}, 'ui': {}, 'presets': {},
          'aj': {p(0): {'v': 'b'}, p(1): {'ang': 3, 'fx': {'l': 0.8}}, p(2): {'crop': {'ratio': '1:1', 'cx': .3, 'cy': .5, 'scale': .8}}, p(4): {'rot': 90}},
          'albuns': {'a1': {'nome': 'Ilhas & <mar>', 'ano': '2020', 'alb': True, 'ordenado': 1,
                            'itens': [p(0), {'cap': 'I · Travessia'}, p(1), p(2), p(3), {'cap': 'Mata'}, p(4), p(5), p(6)],
                            'txt': {'sobre': 'Abertura do livro', 'fecho': 'Fim', 'lugar': 'Ilha', 'equip': 'Ricoh', 'creditos': 'Fotos: J\nAno: 2020', 'fonte': 'baskerville', 'caps': {'Mata': 'Nota da mata'}},
                            'mesa': {'p': {}, 'n': [{'k': 'nota', 'p': p(1), 't': 'Legenda da dois', 'x': 0, 'y': 0}]}},
                     'a0': {'nome': 'Sem nada', 'ano': '2020', 'alb': True, 'itens': [p(5)]}}}
json.dump(ESTADO, open(os.path.join(PREVIA, '_arquivo.json'), 'w'))

sys.argv = ['serve.py', PREVIA, '8826']; sys.path.insert(0, os.path.join(AQUI, '..', 'app'))
import serve, revela, livro
ok = True
def confere(nome, cond):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome); ok = ok and bool(cond)

# ---- as contas do app antigo
r = livro.hrand('amxqytsgv2abIlha_e_Iporanga_2026/0003.jpg'); q = livro.hrand('álbum/ção')
confere('o sorteio é o do app antigo (hrand de app.js, valores tirados do Node)', ['%.9f' % r() for _ in range(4)] == ['0.394123972', '0.732260934', '0.312545927', '0.797305003'] and ['%.9f' % q() for _ in range(2)] == ['0.621799634', '0.284604414'])
g = livro.geo(300, 200, {'ang': 3}); g2 = livro.geo(300, 200, {'crop': {'ratio': '1:1', 'cx': .3, 'cy': .5, 'scale': .8}}); g3 = livro.geo(300, 200, {'rot': 90})
confere('geo(): endireitar mantém a proporção, corte 1:1 fica quadrado e deslocado, giro de 90 troca os lados', abs(g['R'] - 1.5) < 1e-9 and g['cw'] < 300 and abs(g2['R'] - 1) < 1e-9 and abs(g2['cw'] - 160) < 1e-6 and g2['ox'] < 0 and abs(g3['R'] - 2 / 3) < 1e-9)
rl = livro.rolos(list(range(40))); rl2 = livro.rolos(list(range(80)))
confere('rolos de 36; a sobra de até 5 fica no último rolo', set(rl.values()) == {0} and rl2[35] == 0 and rl2[36] == 1 and rl2[79] == 2)
confere('escolhas: fonte do álbum, padrão Cormorant, formato A4 paisagem', livro.escolhas(ESTADO['albuns']['a1']) == {'fonte': 'baskerville', 'formato': 'a4p'} and livro.escolhas({'txt': {'fonte': 'comic'}}) == {'fonte': 'cormorant', 'formato': 'a4p'} and livro.escolhas({}) == {'fonte': 'cormorant', 'formato': 'a4p'})
css = livro.css_livro('cormorant', 297, 210); cb = livro.css_livro('lato', 297, 210)
confere('as fontes vão dentro do HTML, sem rede: a do álbum e a Caveat', "font-family: 'Cormorant Garamond'" in css and "font-family: 'Caveat'" in css and 'data:font/woff2;base64,' in css and 'http' not in css
        and "font-family: 'Lato'" in cb and "'Cormorant Garamond'" not in cb and '@page{size:297mm 210mm' in css)
confere('as cinco fontes do app antigo estão em v3/fontes', all(re.search(r"font-family: '%s'" % f['nome'], open(os.path.join(livro.FDIR, 'fontes.css')).read()) for f in livro.FONTES.values()))

# ---- o pedido e as páginas
job = revela.monta(serve, 'a1')
confere('o pedido leva a escolha do livro', job['livro'] == {'fonte': 'baskerville', 'formato': 'a4p'} and [f['pid'] for f in job['fotos']] == [p(0), p(1), p(2), p(4), p(5)] and [f['pid'] for f in job['desc']] == [p(3)])
img = {f['pid']: ('file:///x/%d.jpg' % f['pos'], 1.5) for f in job['fotos']}
pg = livro.paginas(job, img, 297, 210); cls = [re.search(r'class="pg ([a-z ]+)"', x).group(1) for x in pg]
confere('ordem do livro: capa, abertura, foto, vegetal, fotos, vegetal, fotos, fecho, créditos', cls == ['cover', 'txt', 'frame', 'veg', 'frame', 'frame', 'veg', 'frame', 'frame', 'txt end', 'cred'])
confere('capa do app antigo, com o título escapado', '<p class="eb">Fotografias</p>' in pg[0] and '<h1>Ilhas &amp; &lt;mar&gt;</h1>' in pg[0] and '<p class="by">Autora de Teste</p>' in pg[0] and '<p class="d">2020</p>' in pg[0])
confere('folha vegetal: numeral romano, nome, nota do capítulo e a primeira foto por trás', '<h2>I · Travessia</h2>' in pg[3] and 'file:///x/2.jpg' in pg[3] and '<h2>II · Mata</h2>' in pg[6] and '<p class="vn">Nota da mata</p>' in pg[6] and 'class="veu"' in pg[3])
confere('legenda só na foto que tem, número da sequência em todas', '<p class="lg">Legenda da dois</p>' in pg[4] and 'class="lg"' not in pg[5] and '<span class="n">3</span>' in pg[5])
confere('créditos: lugar, equipamento e as linhas do dono', pg[-1].count('<p>') == 4 and 'Equipamento: Ricoh' in pg[-1])
j0 = revela.monta(serve, 'a0'); p0 = livro.paginas(j0, {p(5): ('x', 1.5)}, 297, 210)
confere('álbum sem texto: só a capa e as fotos', len(p0) == 2 and 'cover' in p0[0] and 'frame' in p0[1])
confere('foto que não saiu fica sem página, sem derrubar o livro', len(livro.paginas(job, {k: v for k, v in img.items() if k != p(1)}, 297, 210)) == len(pg) - 1)

# ---- a prova de contato
fr = livro.quadros(serve, revela, job)
confere('prova: o filme inteiro das fotos do álbum, sem as removidas, na ordem do filme', len(fr) == N - 1 and p(6) not in [x['pid'] for x in fr] and [x['n'] for x in fr] == sorted(x['n'] for x in fr) and fr[0]['filme'] == 'MAGNUM RICOH GR III')
for x in fr: x['src'] = 'file:///q/' + x['id']
TN = {p(0): {'dm': 1, 'ds': 1, 'v': 'pb'}, p(1): {'dm': 1.3, 'ds': 1.3, 'v': 'cor'}, p(2): {'dm': .8, 'ds': 1, 'v': 'cor'}}
C = livro.contato(job, fr, TN, 297, 210); c0 = C[0]
quadro = lambda pid: c0.index('data-id="%s"' % pid)
confere('prova: 42 quadros por folha A4 (7 x 6), tiras com furos, nome do filme e números do quadro', len(C) == 1 and c0.count('class="cf"') == 39 and c0.count('class="strip"') == 6 and 'MAGNUM RICOH GR III' in c0 and '▸ 1</span>' in c0 and '>1A</span>' in c0 and 'prova de contato · Ilhas &amp; &lt;mar&gt;' in c0 and '1/1' in c0 and len(livro.contato(job, fr + [dict(x, rolo='outro#0') for x in fr[:3]], TN, 297, 210)) == 2)
marcas = re.findall(r'<text class="t"[^>]*font-size="6.4"[^>]*>(\d+)</text>', c0)
confere('prova: lápis vermelho e número da sequência só nas fotos do álbum; a descartada fica sem marca', sorted(marcas) == ['1', '2', '3', '4', '5'] and len(re.findall(r'stroke="#e[0-9a-f]{5}"|stroke="#d93a32"', c0)) >= 10)
svg = c0[c0.index('<svg class="mk"'):]
confere('prova: laço duplo na abertura, linha amarela e ↻ 3,0° no horizonte, ↻ 90° no giro', svg.count('stroke-width=".5" opacity=".8"') == 1 and '↻ 3,0°' in svg and '↻ 90°' in svg and svg.count('stroke="#e2dc4c"') == 2)
confere('prova: notas de tom e selo PB', '+ luz  + contraste' in svg and '+ sombra' in svg and svg.count('>PB</text>') == 1)
confere('prova: os quadros mostram o negativo (a prévia do original), não a foto editada', all('src="file:///q/' in x for x in re.findall(r'<div class="cf"[^>]*>.*?</div>', c0)))
confere('álbum sem quadro nenhum não faz folha', livro.contato(job, [], {}, 297, 210) == [])

# ---- sem Chrome: avisa e deixa o PDF simples sair
os.environ['ARQ_CHROME'] = ''; er = []
confere('sem Chrome: revelar() devolve None e põe o aviso no envelope', livro.chrome() is None and livro.revelar(None, {}, job, T, None, er) is None and er == [livro.SEM_CHROME])
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(('127.0.0.1', 8826), serve.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
B = 'http://localhost:8826'
def get(u): return json.loads(urllib.request.urlopen(B + u).read())
def post(u, o): return json.loads(urllib.request.urlopen(urllib.request.Request(B + u, data=json.dumps(o).encode(), headers={'Content-Type': 'application/json', 'Origin': B})).read())
def revela_e_espera(album):
    i = post('/revelar', {'album': album, 'tipo': 'revelar'})['envelopes'][0]['id']
    for _ in range(1200):
        e = next((x for x in get('/fila')['fila'] if x['id'] == i), None)
        if e and e['estado'] in ('pronto', 'erro', 'parado'): return e
        time.sleep(.1)
    return {'estado': 'não terminou', 'erros': []}
import pypdfium2 as pdfium
def paginas_de(f):
    d = pdfium.PdfDocument(f); n = len(d); t = [d[i].get_textpage().get_text_range() for i in range(n)]; tam = [round(x) for x in d[0].get_size()]; d.close(); return n, t, tam
e = revela_e_espera('a0'); D0 = os.path.join(LAB, 'Magnum_2020_SEM_NADA')
confere('sem Chrome: o envelope fica pronto com o PDF simples e o aviso', e['estado'] == 'pronto' and livro.SEM_CHROME in e['erros'] and os.path.exists(os.path.join(D0, 'Magnum_2020_SEM_NADA.pdf')))
for x in os.listdir(D0):
    if x.endswith('_contato.pdf'): os.remove(os.path.join(D0, x))   # a folha simples do caminho sem Chrome, feita na pasta do teste
os.environ.pop('ARQ_CHROME')

# ---- o Laboratório: um envelope por álbum fechado, e o ano inteiro para a fila
L = get('/fila/lab'); la = {x['album']: x for x in L['albuns']}
confere('laboratório: um envelope por álbum fechado, com o que já há na pasta', set(la) == {'a0', 'a1'} and la['a1']['fotos'] == 5 and la['a1']['pdf'] == 0 and la['a1']['jpg'] == 0 and la['a0']['pdf'] > 0 and la['a0']['nome'] == 'Magnum_2020_SEM_NADA' and 'fila' in L)
try: post('/revelar/todos', {'ano': '20', 'tipo': 'revelar'}); ruim = False
except urllib.error.HTTPError as x: ruim = x.code == 400
confere('revelar todos: recusa ano inválido', ruim)

# ---- com Chrome: o livro de verdade
if livro.chrome():
    NOME = 'Magnum_2020_ILHAS_MAR'; D = os.path.join(LAB, NOME); f = lambda s: os.path.join(D, NOME + s)
    os.makedirs(D); open(f('_contato.pdf'), 'wb').write(b'%PDF-1.4 folha antiga')          # a folha separada de uma revelação antiga
    r = post('/revelar/todos', {'ano': '2020', 'tipo': 'revelar'}); ids = {x['album']: x['id'] for x in r['envelopes']}
    confere('revelar todos: um envelope por álbum fechado do ano', set(ids) == {'a0', 'a1'} and r['fora'] == [])
    for _ in range(1500):
        Fl = {x['id']: x for x in get('/fila')['fila']}
        if all(Fl.get(i, {}).get('estado') in ('pronto', 'erro', 'parado') for i in ids.values()): break
        time.sleep(.1)
    e = Fl[ids['a1']]
    confere('livro: pronto, só com PDF, PDF leve e manifesto', e['estado'] == 'pronto' and e['saida'] == ['PDF', 'PDF leve'] and sorted(os.listdir(D)) == [NOME + '.pdf', NOME + '_leve.pdf', '_manifesto.json'] and not any('Chrome' in x for x in e['erros']))
    confere('livro: o _contato.pdf antigo foi para o Lixo, inteiro', os.listdir(LIXO) == [NOME + '_contato.pdf'] and open(os.path.join(LIXO, NOME + '_contato.pdf'), 'rb').read() == b'%PDF-1.4 folha antiga')
    n, t, tam = paginas_de(f('.pdf')); nl, tl, _ = paginas_de(f('_leve.pdf'))
    confere('livro: 11 páginas do álbum + a folha da prova no fim, A4 paisagem, nos dois PDFs', n == 12 == nl and tam == [842, 595])
    confere('livro: o texto é texto (capa, abertura, capítulo, legenda, fecho, créditos)', 'Ilhas & <mar>' in t[0] and 'Abertura do livro' in t[1] and 'Travessia' in t[3] and 'Legenda da dois' in t[4] and 'Nota da mata' in t[6] and 'Fim' in t[9] and 'Equipamento: Ricoh' in t[10])
    junto = lambda x: re.sub(r'\s+', '', x).upper()
    confere('livro: a prova de contato fecha os dois PDFs', all('PROVADECONTATO' in junto(x[-1]) and 'RICOHGRIII' in junto(x[-1]) for x in (t, tl)) and 'PROVADECONTATO' not in junto(t[10]))
    confere('livro: o leve é menor que o de alta', os.path.getsize(f('_leve.pdf')) < os.path.getsize(f('.pdf')))
    doc = pdfium.PdfDocument(f('.pdf')); a = np.asarray(doc[2].render(scale=.5).to_pil().convert('RGB')).astype(int); doc.close()
    meio = a[a.shape[0] // 2, a.shape[1] // 2]
    confere('livro: a foto da página é a editada (a primeira está no meu P&B)', abs(meio[0] - meio[1]) <= 6 and abs(meio[1] - meio[2]) <= 6 and tuple(a[5, 5]) == (255, 255, 255))
    M = json.load(open(os.path.join(D, '_manifesto.json')))
    confere('livro: o manifesto diz a fonte e guarda as descartadas', M['livro'] == {'fonte': 'Libre Baskerville', 'formato': 'a4p', 'contato': 1} and M['descartadas'] == [p(3)] and M['capitulos'] == ['I · Travessia', 'Mata'] and M['album'] == 'a1')
    confere('o álbum sem texto também virou livro', paginas_de(os.path.join(LAB, 'Magnum_2020_SEM_NADA', 'Magnum_2020_SEM_NADA.pdf'))[0] == 1 + 1 + 1)
    # ---- exportar imagens: as fotos em alta e as folhas de contato em JPG
    i = post('/revelar', {'album': 'a1', 'tipo': 'ampliar'})['envelopes'][0]['id']
    for _ in range(1500):
        e = next((x for x in get('/fila')['fila'] if x['id'] == i), {})
        if e.get('estado') in ('pronto', 'erro', 'parado'): break
        time.sleep(.1)
    jpg = sorted(x for x in os.listdir(D) if x.endswith('.jpg')); folhas = [NOME + '_contato_01.jpg']
    confere('exportar: as fotos em alta e uma imagem por folha de contato', e.get('estado') == 'pronto' and e['saida'] == ['5 JPG', '1 folha de contato'] and jpg == ['%s_%03d.jpg' % (NOME, k) for k in range(1, 6)] + folhas)
    fo = Image.open(os.path.join(D, folhas[0])); px = np.asarray(fo.convert('RGB')).astype(int)
    confere('exportar: a folha é A4 a 300 dpi, escura, com lápis vermelho', fo.size[0] == 3508 and abs(fo.size[1] - 2480) <= 1 and px[20, 20].max() < 30 and ((px[..., 0] > 120) & (px[..., 1] < 90) & (px[..., 2] < 80)).sum() > 2000)
    confere('exportar: o registro das imagens traz as folhas', json.load(open(os.path.join(D, '_ampliado.json'))).get('contato') == folhas)
    la = {x['album']: x for x in get('/fila/lab')['albuns']}['a1']
    confere('laboratório: o envelope mostra PDF, PDF leve, imagens e folhas', la['pdf'] > 0 and la['leve'] > 0 and la['jpg'] == 5 and la['contato'] == 1 and la['existe'])
    confere('não deixa resto de trabalho na pasta', not [x for x in os.listdir(D) if x.startswith('.pdf_')])
else:
    print('     (sem Chrome nesta máquina: a impressão do livro não foi testada)')
srv.shutdown()
shutil.rmtree(T, ignore_errors=True)
print('TUDO CERTO' if ok else 'HOUVE FALHA'); sys.exit(0 if ok else 1)
