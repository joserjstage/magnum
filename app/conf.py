"""Magnum · a configuração: o nome do arquivo, o autor e as pastas. Mora em config.json, na raiz do projeto (fora do git).

  config.json = {"nome": "Magnum", "autor": "Seu Nome", "fotos": "/caminho/das/fotos", "dados": "/caminho/dos/dados"}
  nome   aparece no app, no livro e no começo do nome dos arquivos revelados (Magnum_2026_ALBUM)
  autor  sai na capa do livro
  fotos  a pasta com os originais; cada subpasta vira uma pasta no app (importar.py)
  dados  onde o app guarda as prévias e o estado (dados/sistema/previa) e os álbuns revelados (dados/LABORATORIO)
Escrita por instalar.sh na primeira rodada. Para teste, MAGNUM_CONFIG aponta outro arquivo.
"""
import json, os, re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ = os.environ.get('MAGNUM_CONFIG') or os.path.join(RAIZ, 'config.json')
PAD = {'nome': 'Magnum', 'autor': '', 'fotos': '', 'dados': os.path.join(os.path.expanduser('~'), 'Pictures', 'Magnum')}


def le():
    try:
        with open(ARQ, encoding='utf-8') as f: c = json.load(f)
    except Exception:
        c = {}
    c = {k: (str(c.get(k)).strip() if c.get(k) else v) for k, v in PAD.items()}
    c['fotos'] = os.path.expanduser(c['fotos']) if c['fotos'] else ''
    c['dados'] = os.path.expanduser(c['dados'])
    return c


C = le()
NOME = C['nome']
AUTOR = C['autor']
PRE = re.sub(r'[^\w.-]+', '_', NOME).strip('_') or 'Magnum'       # o começo do nome das pastas e arquivos revelados
PREVIA = os.path.join(C['dados'], 'sistema', 'previa')           # o laboratório fica ao lado: dados/LABORATORIO (revela.lab)
