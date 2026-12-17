"""Magnum · a chegada das fotos: a importação ao abrir o app e a pasta arrastada do Finder para a janela.

  GET  /importar               o andamento: {rodando, pasta, feitas, total, novas, fim, erro}
  POST /importar               importa de novo a pasta de fotos (importar.py), em segundo plano
  POST /pasta/nova?nome=X      cria <fotos>/X (ou "X (2)" se já existe) e devolve o nome que ficou
  POST /pasta/foto?pasta=X&arq=sub/a.jpg   copia o arquivo para <fotos>/X/a.jpg (um lote só); nunca sobrescreve
A pasta de fotos vem de config.json (conf.py). As fotos são copiadas: o original arrastado fica onde estava.
"""
import json, os, re, sys, threading, time
from urllib.parse import parse_qs, urlparse

import conf

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.heic', '.heif', '.dng', '.cr2', '.cr3', '.nef', '.arw', '.raf', '.rw2', '.orf')
EST = {'rodando': 0, 'pasta': '', 'feitas': 0, 'total': 0, 'novas': 0, 'fim': 0, 'erro': ''}
TRAVA = threading.Lock()


def fotos():
    f = conf.C.get('fotos') or ''
    return os.path.abspath(f) if f else ''


def importa(previa):
    """roda importar.py numa linha à parte; uma de cada vez."""
    with TRAVA:
        if EST['rodando']: return False
        EST.update(rodando=1, pasta='', feitas=0, total=0, novas=0, erro='')
    def vai():
        try:
            if RAIZ not in sys.path: sys.path.insert(0, RAIZ)
            import importar
            if not fotos() or not os.path.isdir(fotos()): raise SystemExit('A pasta de fotos não foi achada: %s' % (fotos() or 'sem pasta em config.json'))
            def conta(p, i, n): EST.update(pasta=p, feitas=i, total=n)
            EST['novas'] = importar.importa(fotos(), previa, conta) or 0
        except BaseException as e:
            EST['erro'] = str(e)
        finally:
            EST.update(rodando=0, fim=int(time.time() * 1000))
    threading.Thread(target=vai, daemon=True).start()
    return True


def limpa(nome):
    nome = re.sub(r'[\x00-\x1f/\\:]+', ' ', str(nome or '')).strip().lstrip('.').strip()
    return nome[:120]


def nova(nome):
    base = fotos()
    if not base or not os.path.isdir(base): return 409, {'erro': 'pasta', 'msg': 'A pasta de fotos não foi achada. Confira config.json.'}
    nome = limpa(nome) or time.strftime('Pasta %Y-%m-%d')
    n, final = 2, nome
    while os.path.exists(os.path.join(base, final)): final = '%s (%d)' % (nome, n); n += 1
    os.makedirs(os.path.join(base, final))
    return 200, {'ok': 1, 'pasta': final}


def foto(pasta, arq, dados):
    base = fotos(); pasta = limpa(pasta)
    partes = [limpa(x) for x in str(arq or '').replace('\\', '/').split('/')]
    partes = [x for x in partes if x and x != '..']
    if not base or not pasta or not partes: return 400, {'erro': 'nome'}
    if os.path.splitext(partes[-1])[1].lower() not in EXT: return 400, {'erro': 'tipo'}
    raiz = os.path.realpath(os.path.join(base, pasta))
    if not os.path.isdir(raiz) or os.path.dirname(raiz) != os.path.realpath(base): return 409, {'erro': 'pasta'}
    nome = partes[-1]                                                     # a pasta arrastada vira um lote só: subpastas entram achatadas
    alvo = os.path.realpath(os.path.join(raiz, nome))
    if not alvo.startswith(raiz + os.sep): return 400, {'erro': 'nome'}
    b, e = os.path.splitext(nome); k = 2
    while os.path.exists(alvo):
        with open(alvo, 'rb') as f:
            if f.read() == dados: return 200, {'ok': 1, 'repetida': 1}
        alvo = os.path.join(raiz, '%s (%d)%s' % (b, k, e)); k += 1       # mesmo nome, outra foto (IMG_0001 de dois cartões)
    tmp = os.path.join(os.path.dirname(alvo), '.' + os.path.basename(alvo) + '.parte')
    with open(tmp, 'wb') as f: f.write(dados)
    os.replace(tmp, alvo)
    return 200, {'ok': 1}


def get(h):
    h.manda(json.dumps(EST, ensure_ascii=False).encode('utf-8'))


def post(h, seg, n):
    if not h.headers.get('Origin'): return h.manda(b'{}', cod=403)          # só a própria página (serve.py confere a origem)
    S = sys.modules[type(h).__module__]
    q = parse_qs(urlparse(h.path).query)
    if seg == ['importar']:
        h.rfile.read(n); return h.manda(json.dumps({'ok': 1, 'comecou': importa(S.PREVIA)}).encode())
    if seg == ['pasta', 'nova']:
        h.rfile.read(n); cod, r = nova((q.get('nome') or [''])[0])
        return h.manda(json.dumps(r, ensure_ascii=False).encode('utf-8'), cod=cod)
    if seg == ['pasta', 'foto']:
        if n <= 0 or n > 400_000_000: return h.manda(b'{}', cod=413)
        cod, r = foto((q.get('pasta') or [''])[0], (q.get('arq') or [''])[0], h.rfile.read(n))
        return h.manda(json.dumps(r, ensure_ascii=False).encode('utf-8'), cod=cod)
    h.manda(b'{}', cod=404)
