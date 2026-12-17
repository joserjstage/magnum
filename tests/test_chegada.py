"""Magnum · chegada (app/chegada.py): a pasta arrastada vira um lote só, nada sobrescreve, nada sai da pasta de fotos."""
import os, sys, tempfile, json
T = tempfile.mkdtemp(prefix='magnum-chegada-'); FOTOS = os.path.join(T, 'fotos'); os.makedirs(FOTOS)
CF = os.path.join(T, 'config.json'); json.dump({'nome': 'Magnum', 'fotos': FOTOS, 'dados': os.path.join(T, 'dados')}, open(CF, 'w'))
os.environ['MAGNUM_CONFIG'] = CF
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import chegada

falhas = []
def confere(nome, ok, extra=''):
    print(('ok    ' if ok else 'FALHA ') + nome, '' if ok else extra); ok or falhas.append(nome)

c, r = chegada.nova('Japão'); c2, r2 = chegada.nova('Japão'); c3, r3 = chegada.nova('../fora')
confere('pasta nova, e a segunda com o mesmo nome ganha (2)', r['pasta'] == 'Japão' and r2['pasta'] == 'Japão (2)')
confere('nome com barra não sai da pasta de fotos', c3 == 200 and os.path.dirname(os.path.join(FOTOS, r3['pasta'])) == FOTOS and '/' not in r3['pasta'])

chegada.foto('Japão', 'dia1/A.jpg', b'um'); chegada.foto('Japão', 'dia2/A.jpg', b'dois'); _, rep = chegada.foto('Japão', 'outro/A.jpg', b'um')
confere('subpastas entram achatadas num lote só', sorted(os.listdir(os.path.join(FOTOS, 'Japão'))) == ['A (2).jpg', 'A.jpg'])
confere('mesmo nome, outra foto: não sobrescreve', open(os.path.join(FOTOS, 'Japão', 'A.jpg'), 'rb').read() == b'um' and open(os.path.join(FOTOS, 'Japão', 'A (2).jpg'), 'rb').read() == b'dois')
confere('a mesma foto duas vezes: entra uma vez', rep.get('repetida') == 1)

c4, _ = chegada.foto('..', 'x.jpg', b'x'); c5, _ = chegada.foto('Japão', '../../x.jpg', b'x'); c6, _ = chegada.foto('Japão', 'nota.txt', b'x'); c7, _ = chegada.foto('Nao existe', 'x.jpg', b'x')
confere('recusa pasta "..", texto e pasta que não foi criada', c4 == 400 and c6 == 400 and c7 == 409)
confere('"../../x.jpg" fica dentro do lote', c5 == 200 and os.path.exists(os.path.join(FOTOS, 'Japão', 'x.jpg')) and not os.path.exists(os.path.join(T, 'x.jpg')))

if falhas: print('HOUVE FALHA'); sys.exit(1)
