"""J.R.J · Arquivo (v3) · o laboratório: o envelope do álbum fechado.

O José aprova um álbum e manda para o laboratório em dois envelopes, como no app antigo (revelacao.py):
  AMPLIAR = as fotos da sequência em alta, refeitas do ORIGINAL, com o ajuste que a lupa mostra.
  REVELAR = o PDF do álbum (uma foto por página), o PDF leve e a folha de contato.
Tudo sai em <dados>/LABORATORIO/<nome>/ (ou em $ARQ_LAB, para teste). Arquivo: <nome>_<PPP>.jpg, com nome = <PRE>_<ano>_<ALBUM> (conf.py).
O original nunca é tocado: só é lido. Foto antiga da pasta que não é mais do álbum vai para _substituidas/, não é apagada.
Uma linha de trabalho só: um envelope por vez. A fila mora em _arquivo_fila.json, ao lado do estado do app.

Ligado em serve.py por três linhas (import, GET, POST). As peças pesadas (numpy, export.py, hires.py, folha.py do app antigo)
só são carregadas quando o laboratório trabalha; nenhuma delas é alterada.
"""
import os, sys, json, time, threading, re, uuid, unicodedata, subprocess, shutil, tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import conf

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # ~/dev/jrj-foto, onde moram export.py, hires.py, folha.py
GET = ('fila',)
POST = ('revelar', 'fila')
TIPOS = ('revelar', 'ampliar')
VERSAO = {'c': 'cor', 'b': 'pb', 't': 'orig'}   # as três posições do aparelho, nos nomes do export.py
def ver_editor(f): return 'c'   # foto sem versão escolhida pelo José: a minha cor, como no app antigo. Tem de ser igual a edVer() em lupa.js
GIRO_LUPA = 1     # a lupa do v3 gira com CSS rotate(-ang), como o app antigo e como export._geometria.
LIMITE = 60
PAPEL, TINTA, CINZA, LAR = (246, 244, 239), (29, 26, 21), (125, 118, 106), (226, 86, 27)
PW, PH, PM = 3508, 2480, 200           # A4 paisagem a 300 dpi
_T = threading.Lock()


# ---------------------------------------------------------------- peças do app antigo, sem alterar
class _P: pass


def pecas():
    if getattr(_P, 'ok', False): return _P
    if RAIZ not in sys.path: sys.path.append(RAIZ)
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    import export, hires, folha, pastas
    _P.np, _P.Image, _P.ImageDraw, _P.ImageFont = np, Image, ImageDraw, ImageFont
    _P.export, _P.hires, _P.folha, _P.pastas = export, hires, folha, pastas
    _P.ok = True
    return _P


def serve_de(h):   # o módulo do servidor (roda como __main__ ou, no teste, como serve)
    return sys.modules[type(h).__module__]


def lab(S):
    if os.environ.get('ARQ_LAB'): return os.path.abspath(os.environ['ARQ_LAB'])
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(S.PREVIA))), 'LABORATORIO')    # o mesmo de pastas.lab(SISTEMA)


# ---------------------------------------------------------------- do estado do v3 ao pedido
def limpa(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_').upper()[:80] or 'ALBUM'


_cat = {'b': None, 'm': {}}


def catalogo(S):
    b = S.catalogo()
    if _cat['b'] is not b:
        m = {}
        for P in json.loads(b)['pastas']:
            for f in P['f']: m[P['s'] + '/' + f[0]] = {'w': f[1], 'h': f[2], 'dt': f[3], 'bw': bool(f[4]), 'nota': f[6], 'ea': f[7] if len(f) > 7 else 0, 'g': (P.get('g') or {}).get(f[0])}   # ea: o giro que o editor propôs; g: giro de 90 e corte propostos (painel.py)
        _cat['b'], _cat['m'] = b, m
    return _cat['m']


_alb = {}


def registro(S, slug, fid):
    """de onde veio a foto: {orig, w, h, web}. Foto arrastada do Finder (id i....) está no registro do app, não na prévia."""
    if fid.startswith('i'):
        r = next((x for x in (S.le_json(S.IMP_JSON, {}) or {}).get(slug, []) if x.get('id') == fid), None)
        return dict(r, web='t/' + fid) if r else None
    if not slug or slug.startswith('.') or '/' in slug or '\\' in slug or '\0' in slug: return None
    f = os.path.join(S.PREVIA, slug, 'album.json')
    try: m = os.path.getmtime(f)
    except OSError: return None
    if slug not in _alb or _alb[slug][0] != m:
        a = S.le_json(f, {}) or {}
        _alb[slug] = (m, {(p.get('id') or os.path.basename(p.get('web') or '')): p for p in a.get('photos') or []})
    return _alb[slug][1].get(fid)


_anos = {}


def fontes(S):
    if os.environ.get('ARQ_ORIGENS'): return [x for x in os.environ['ARQ_ORIGENS'].split(os.pathsep) if x]
    return (S.le_json(os.path.join(S.PREVIA, '_config.json'), {}) or {}).get('fontes') or []


def acha_orig(S, orig):
    """o original. Se saiu de onde estava (o Mac vai ser esvaziado), procuro o mesmo arquivo, na mesma pasta, dentro do SSD."""
    if not orig: return None
    if os.path.isfile(orig): return orig
    F = [f.rstrip('/') for f in fontes(S)]
    cand = [orig[len(f) + 1:] for f in F if orig.startswith(f + '/')]
    partes = orig.strip('/').split('/')
    cand += ['/'.join(partes[-n:]) for n in (4, 3, 2) if len(partes) > n]
    for c in list(cand):
        if re.match(r'\d{4}/', c): cand.append(c[5:])                    # a pasta pode estar no SSD sem o ano na frente
    for f in F:
        if not os.path.isdir(f): continue
        if f not in _anos or time.time() - _anos[f][0] > 60:
            _anos[f] = (time.time(), [os.path.join(f, a) for a in sorted(os.listdir(f)) if re.fullmatch(r'\d{4}', a)])
        for c in cand:
            for base in [f] + _anos[f][1]:                                 # ...ou dentro da pasta do ano
                p = os.path.join(base, c)
                if os.path.isfile(p): return p
    return None


def dono(d):
    for n in ('_ampliado.json', '_manifesto.json'):
        try:
            with open(os.path.join(d, n), encoding='utf-8') as f: a = json.load(f).get('album')
            if a: return a
        except Exception: pass
    return None


def destino(S, nome, album):
    """a pasta do álbum no LABORATORIO. Se já existe uma com este nome e é de outro álbum, a nova ganha _2, _3..."""
    L = lab(S); d = os.path.join(L, nome); k = 2
    while os.path.isdir(d) and dono(d) not in (None, album):
        d = os.path.join(L, '%s_%d' % (nome, k)); k += 1
    return d


def monta(S, album):
    """o pedido: as fotos da sequência do álbum, na ordem do José, cada uma com o ajuste e o original."""
    E = S.le_estado(); B = (E.get('albuns') or {}).get(album)
    if not isinstance(B, dict): raise ValueError('Não achei este álbum.')
    if not B.get('alb'): raise ValueError('Feche o lote como álbum antes de mandar para o laboratório.')
    C = catalogo(S); flag = E.get('flag') or {}; AJ = E.get('aj') or {}
    seq, desc, caps, sem = [], [], [], []; cap = ''; rem = 0
    for x in B.get('itens') or []:
        if isinstance(x, dict):
            cap = str(x.get('cap') or ''); caps.append(cap); continue
        if not isinstance(x, str) or '/' not in x: continue
        slug, fid = x.rsplit('/', 1); c = C.get(x); v = flag.get(x)
        if v == 2: rem += 1; continue
        r = registro(S, slug, fid) if c else None
        if not c or not r: sem.append(x); continue
        a = AJ.get(x) or {}; aj = {k: a[k] for k in ('ang', 'fx', 'v') if a.get(k)}
        if a.get('ang') is None and c.get('ea'): aj['ang'] = c['ea']    # sem giro do José vale o que o editor propôs (ajDe em lupa.js); o zero do José fica zero
        __import__('painel').quadro(aj, a, c)                           # giro de 90 e corte: os do José, senão os propostos (dlGeoDe em dials.js)
        f = {'pid': x, 'meu': bool(a), 'slug': slug, 'id': fid, 'w': r.get('w') or c['w'], 'h': r.get('h') or c['h'], 'bw': c['bw'], 'nota': c['nota'], 'web': r.get('web') or 't/' + fid,
             'aj': aj, 'orig': acha_orig(S, r.get('orig')), 'orig0': r.get('orig') or ''}
        if v == 0: desc.append(f)
        else: f['cap'] = cap; f['pos'] = len(seq) + 1; seq.append(f)
    ano = str(B.get('ano') or ''); ano = ano if re.fullmatch(r'\d{4}', ano) else '0000'
    d = destino(S, conf.PRE + '_%s_%s' % (ano, limpa(B.get('nome'))), album); nome = os.path.basename(d)
    for f in seq: f['arq'] = '%s_%03d.jpg' % (nome, f['pos'])
    return {'album': album, 'titulo': str(B.get('nome') or 'Álbum'), 'ano': ano, 'nome': nome, 'destino': d, 'fotos': seq, 'desc': desc,
            'pag': __import__('livro').pag_validas(B, seq),   # as páginas com várias fotos (livro.py)
            'caps': [c for c in caps if any(f['cap'] == c for f in seq)], 'removidas': rem, 'sem': sem,
            'txt': __import__('mesa').textos(B),   # os textos escritos na mesa do álbum (mesa.py)
            'livro': __import__('livro').escolhas(B)}   # a fonte e o formato do livro (livro.py)


RX_ARQ = re.compile(re.escape(conf.PRE) + r'_.+_\d{3}\.jpg')


def antigas(job):
    """arquivos de ampliação que já estão na pasta e que esta ampliação tira do lugar: a foto saiu do álbum ou mudou de posição."""
    d = job['destino']
    if not os.path.isdir(d): return []
    try:
        with open(os.path.join(d, '_ampliado.json'), encoding='utf-8') as f: velho = {x['arq']: x['pid'] for x in json.load(f).get('fotos', [])}
    except Exception: velho = {}
    novo = {f['arq']: f['pid'] for f in job['fotos']}
    return sorted(n for n in os.listdir(d) if RX_ARQ.fullmatch(n) and velho.get(n) != novo.get(n))


def plano(S, album):
    job = monta(S, album); d = job['destino']; ex = os.path.isdir(d); F = job['fotos']
    ar = sorted(os.listdir(d)) if ex else []
    return {'ok': 1, 'album': album, 'titulo': job['titulo'], 'ano': job['ano'], 'nome': job['nome'], 'destino': d, 'existe': ex,
            'fotos': len(F), 'capitulos': len(job['caps']), 'descartadas': len(job['desc']), 'removidas': job['removidas'],
            'ajustadas': sum(1 for f in F if f.get('meu')), 'limite': LIMITE,
            'faltam': [{'pos': f['pos'], 'nota': f['nota'], 'orig': f['orig0']} for f in F if not f['orig']],
            'sem': job['sem'], 'ja': {'jpg': sum(1 for n in ar if RX_ARQ.fullmatch(n)), 'pdf': job['nome'] + '.pdf' in ar, 'trocam': len(antigas(job))},
            'na_fila': [e['tipo'] for e in fila(S).lista() if e['album'] == album and e['estado'] in ('na fila', 'revelando')]}


# ---------------------------------------------------------------- uma foto, igual à lupa
def pronta(f, P, S=None):
    """A foto como a lupa do v3 mostra, em resolução cheia, a partir do original. Devolve (imagem, exif, icc).
    Regras da lupa (lupa.js, ajDe e lupaFoto): versão v = 'c' minha cor, 'b' meu P&B, 't' original da câmera;
    ausente = a do editor, que é a minha cor (o padrão do app antigo). Os ajustes (fx) valem nas três;
    'P&B' para o filtro e a temperatura é v == 'b' ou foto que já é P&B sem a cor escolhida;
    a base que o Efeito e o filtro usam é o original da câmera, como a lupa e o app antigo fazem."""
    np, Image, ex = P.np, P.Image, P.export
    src = f['orig']; baixa = False
    if not src and S is not None:                                       # sem original: só o PDF aceita, com a prévia
        src = S.foto_de(f['slug'], 't', f['id']); baixa = True
    if not src or not os.path.isfile(src): raise FileNotFoundError('faltou o original')
    p = {'orig': src, 'w': f['w'], 'h': f['h'], 'web': f['web']}
    rgb = np.asarray(ex._orig_full(p).convert('RGB'))
    aj = f.get('aj') or {}; v = aj.get('v'); fx = aj.get('fx') or {}
    ed = ex._edicao(f['slug'], p, rgb, VERSAO.get(v or ver_editor(f), 'orig'))
    if fx:
        pb = v == 'b' or (v != 'c' and f.get('bw'))
        ed = ex._fx(rgb, ed, fx, 'pb' if pb else 'cor', max(rgb.shape[:2]) / max(p['w'], p['h']))
    im = Image.fromarray(ed)
    ang = float(aj.get('ang') or 0)
    if ang or aj.get('rot') or aj.get('crop'): im = ex._geometria(im, p, {'ang': GIRO_LUPA * ang, 'rot': aj.get('rot'), 'crop': aj.get('crop')})       # mesmo recorte: o maior retângulo, na proporção da foto, que cabe na foto girada
    exif = icc = None
    if not baixa:
        try:
            o = Image.open(src); icc = o.info.get('icc_profile'); e = o.getexif(); e[0x0112] = 1; exif = e.tobytes()
        except Exception: pass
    return im, exif, icc


def amplia(f, dst, P):
    """grava a foto em alta. Devolve None, ou a frase do erro."""
    if not f.get('orig') or not os.path.isfile(f['orig']): return 'faltou o original: nº %03d (%s)' % (f['pos'], f['nota'])
    im, exif, icc = pronta(f, P)
    out = os.path.join(dst, f['arq']); tmp = out + '.tmp.jpg'; k = {}
    if exif: k['exif'] = exif
    if icc: k['icc_profile'] = icc
    im.save(tmp, quality=95, subsampling=0, dpi=(300, 300), **k); os.replace(tmp, out)
    return None


# ---------------------------------------------------------------- o PDF do álbum
_fontes = {}


def fonte(P, nome, tam):
    k = (nome, tam)
    if k not in _fontes:
        arq, i = {'b': ('/System/Library/Fonts/Helvetica.ttc', 1), 'r': ('/System/Library/Fonts/Helvetica.ttc', 0), 'm': ('/System/Library/Fonts/Menlo.ttc', 0)}[nome]
        try: _fontes[k] = P.ImageFont.truetype(arq, tam, index=i)
        except Exception:
            try: _fontes[k] = P.ImageFont.truetype('DejaVuSans.ttf', tam)
            except Exception: _fontes[k] = P.ImageFont.load_default()
    return _fontes[k]


def escreve(d, x, y, t, f, cor, esp=0, direita=False):
    """texto com espaço entre letras (para as legendas em caixa alta). devolve a largura."""
    larg = sum(d.textlength(c, font=f) + esp for c in t) - (esp if t else 0)
    if direita: x -= larg
    for c in t:
        d.text((x, y), c, font=f, fill=cor); x += d.textlength(c, font=f) + esp
    return larg


def cabe(d, P, t, nome, tam, larg):
    while tam > 40 and d.textlength(t, font=fonte(P, nome, tam)) > larg: tam -= 8
    return fonte(P, nome, tam)


def pagina(P): return P.Image.new('RGB', (PW, PH), PAPEL)


def pg_capa(P, job):
    pg = pagina(P); d = P.ImageDraw.Draw(pg); n = len(job['fotos']); c = len(job['caps'])
    d.text((PM, PM - 20), conf.NOME, font=fonte(P, 'b', 76), fill=TINTA)
    escreve(d, PM, PM + 78, 'ARQUIVO', fonte(P, 'm', 30), CINZA, 9)
    t = job['titulo']; f = cabe(d, P, t, 'b', 250, PW - 2 * PM); y = PH // 2 - 150
    d.text((PM - 8, y), t, font=f, fill=TINTA)
    y += f.size + 70; d.rectangle((PM, y, PM + 150, y + 8), fill=LAR)
    linha = [job['ano'], '%d FOTOGRAFIA%s' % (n, '' if n == 1 else 'S')] + (['%d CAPÍTULO%s' % (c, '' if c == 1 else 'S')] if c else [])
    escreve(d, PM, y + 60, '  ·  '.join(linha), fonte(P, 'm', 40), TINTA, 6)
    meses = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']; h = time.localtime()
    escreve(d, PM, PH - PM - 20, 'REVELADO EM %d %s %d' % (h.tm_mday, meses[h.tm_mon - 1].upper(), h.tm_year), fonte(P, 'm', 28), CINZA, 6)
    return pg


def pg_capitulo(P, job, cap, i):
    pg = pagina(P); d = P.ImageDraw.Draw(pg); n = sum(1 for f in job['fotos'] if f['cap'] == cap)
    y = PH // 2 - 140
    escreve(d, PM, y - 70, 'CAPÍTULO %d' % i, fonte(P, 'm', 32), LAR, 8)
    f = cabe(d, P, cap, 'b', 170, PW - 2 * PM); d.text((PM - 5, y), cap, font=f, fill=TINTA)
    escreve(d, PM, y + f.size + 50, '%d FOTOGRAFIA%s' % (n, '' if n == 1 else 'S'), fonte(P, 'm', 32), CINZA, 6)
    return pg


def pg_foto(P, job, f, im):
    pg = pagina(P); d = P.ImageDraw.Draw(pg); bw, bh = PW - 2 * PM, PH - 2 * PM - 40
    k = min(bw / im.width, bh / im.height); im = im.convert('RGB').resize((max(1, round(im.width * k)), max(1, round(im.height * k))), P.Image.LANCZOS)
    pg.paste(im, ((PW - im.width) // 2, PM - 30 + (bh - im.height) // 2))
    y = PH - PM + 50
    escreve(d, PM, y, '%02d' % f['pos'], fonte(P, 'm', 30), TINTA, 4)
    escreve(d, PW - PM, y, '  ·  '.join(x.upper() for x in (job['titulo'], f.get('cap')) if x), fonte(P, 'm', 26), CINZA, 5, direita=True)
    return pg


def mini(im, pasta, nome):
    """uma cópia pequena da foto pronta, para o quadro da folha de contato."""
    m = im.convert('RGB'); m.thumbnail((900, 900)); p = os.path.join(pasta, nome); m.save(p, 'JPEG', quality=88); return p


def junta_pdf(paginas, out):
    """junta os PDFs de uma página num só, sem carregar tudo na memória."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument.new()
    for p in paginas:
        with open(p, 'rb') as fh: src = pdfium.PdfDocument(fh.read())
        doc.import_pages(src); src.close()
    tmp = out + '.tmp.pdf'; doc.save(tmp); doc.close(); os.replace(tmp, out)


# ---------------------------------------------------------------- a fila do laboratório
class Fila:
    def __init__(self, S):
        self.S = S
        self.f = os.path.join(os.path.dirname(S.ESTADO), '_arquivo_fila.json')
        self.lock, self.ev = threading.RLock(), threading.Event()
        self.env = S.le_json(self.f, []) or []
        for e in self.env:                                              # o servidor caiu no meio: volta para a fila
            if e.get('estado') == 'revelando': e.update(estado='na fila', feitas=0, fase='')
        threading.Thread(target=self._lab, daemon=True).start()
        if any(e.get('estado') == 'na fila' for e in self.env): self.ev.set()

    def _grava(self):
        tmp = self.f + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(self.env, f, ensure_ascii=False)
        os.replace(tmp, self.f)

    def lista(self):
        with self.lock: return [{k: v for k, v in e.items() if k != 'pedido'} for e in self.env]

    def mandar(self, job, tipo):
        if tipo not in TIPOS: raise ValueError('tipo inválido')
        if not job['fotos']: raise ValueError('Este álbum não tem fotos na sequência.')
        with self.lock:
            e = next((x for x in self.env if x['album'] == job['album'] and x['tipo'] == tipo and x['estado'] == 'na fila'), None)
            if not e:                                                   # o mesmo álbum ainda na fila: troca o pedido, não duplica
                e = {'id': uuid.uuid4().hex[:10]}; self.env.append(e)
            e.update({'album': job['album'], 'tipo': tipo, 'titulo': job['titulo'], 'nome': job['nome'], 'destino': job['destino'],
                      'total': len(job['fotos']), 'feitas': 0, 'estado': 'na fila', 'fase': '', 'entrada': time.time(), 'inicio': None, 'fim': None,
                      'erros': [], 'saida': [], 'parar': False, 'pedido': job})
            self.env[:] = [x for x in self.env if x is e or not (x['album'] == e['album'] and x['tipo'] == tipo and x['estado'] in ('pronto', 'erro', 'parado'))]   # o envelope velho do mesmo serviço sai da lista
            self._grava(); r = {k: v for k, v in e.items() if k != 'pedido'}
        self.ev.set(); return r

    def tirar(self, i):
        with self.lock:
            e = next((x for x in self.env if x['id'] == i), None)
            if not e or e['estado'] == 'revelando': return False
            self.env.remove(e); self._grava()                           # só sai da lista; a pasta revelada fica
        return True

    def parar(self, i):
        with self.lock:
            e = next((x for x in self.env if x['id'] == i), None)
            if not e or e['estado'] != 'revelando': return False
            e['parar'] = True; self._grava()
        return True

    def destino(self, i):
        with self.lock: e = next((x for x in self.env if x['id'] == i), None)
        return e and e['destino']

    def _set(self, e, **k):
        with self.lock: e.update(k); self._grava()

    def _lab(self):
        while True:
            self.ev.wait(5); self.ev.clear()
            while True:
                with self.lock: e = next((x for x in self.env if x['estado'] == 'na fila'), None)
                if not e: break
                try: self._trabalha(e)
                except Exception as x: self._set(e, estado='erro', fase='', fim=time.time(), erros=e['erros'] + [str(x)[:300]])
                with self.lock: e.pop('pedido', None); self._grava()       # envelope terminado não guarda mais o pedido

    def _trabalha(self, e):
        job = e['pedido']; dst = e['destino']; L = os.path.realpath(lab(self.S))
        if os.path.dirname(os.path.realpath(dst)) != L: raise ValueError('pasta fora do LABORATORIO')
        P = pecas(); os.makedirs(dst, exist_ok=True)
        amp = e['tipo'] == 'ampliar'
        self._set(e, estado='revelando', fase='fotos' if amp else 'pdf', inicio=time.time(), feitas=0, erros=[], saida=[])
        erros = []
        feitas = self._ampliar(e, job, dst, P, erros) if amp else self._revelar(e, job, dst, P, erros)
        if e.get('parar'): return self._set(e, estado='parado', fase='', fim=time.time(), erros=erros, parar=False)
        self._set(e, estado='pronto' if feitas else 'erro', fase='', fim=time.time(), erros=erros)   # nada saiu: o envelope não diz PRONTO
        if not os.environ.get('ARQ_LAB'):
            try:
                msg = '%s: %s' % (e['titulo'], '%d fotos ampliadas' % feitas if amp else 'PDF e folha de contato revelados')
                subprocess.run(['osascript', '-e', 'display notification %s with title "Laboratório"' % json.dumps(msg, ensure_ascii=False)], timeout=10, capture_output=True)
            except Exception: pass

    def _ampliar(self, e, job, dst, P, erros):
        velhas = antigas(job)                                           # separa, não apaga
        if velhas:
            sb = os.path.join(dst, '_substituidas'); os.makedirs(sb, exist_ok=True)
            for n in velhas:
                alvo = os.path.join(sb, n)
                if os.path.exists(alvo): alvo = os.path.join(sb, '%s %s.jpg' % (n[:-4], time.strftime('%Y%m%d-%H%M%S')))
                os.replace(os.path.join(dst, n), alvo)
        feitas = []

        def uma(f):
            if e.get('parar'): return f, 'parado'
            try: return f, amplia(f, dst, P)
            except Exception as x: return f, 'nº %03d (%s): %s' % (f['pos'], f['nota'], str(x)[:160])
        with ThreadPoolExecutor(3) as ex:
            for fu in as_completed([ex.submit(uma, f) for f in job['fotos']]):
                f, r = fu.result()
                if r is None: feitas.append(f)                          # foto com erro não conta como ampliada
                elif r != 'parado': erros.append(r)
                self._set(e, feitas=len(feitas))
        feitas.sort(key=lambda f: f['pos'])
        with open(os.path.join(dst, '_ampliado.json'), 'w', encoding='utf-8') as fh:   # o que foi ampliado, e de que original
            json.dump({'album': job['album'], 'titulo': job['titulo'], 'ano': job['ano'], 'nome': job['nome'], 'quando': time.strftime('%Y-%m-%dT%H:%M:%S'),
                       'fotos': [{'arq': f['arq'], 'pid': f['pid'], 'pos': f['pos'], 'nota': f['nota'], 'cap': f['cap'], 'aj': f['aj'], 'orig': f['orig']} for f in feitas]}, fh, ensure_ascii=False, indent=1)
        self._set(e, saida=['%d JPG' % len(feitas)] + (['%d em _substituidas' % len(velhas)] if velhas else []))
        if feitas: __import__('livro').folhas(self, e, job, dst, P, erros)   # a prova de contato em imagem, uma por folha (livro.py)
        return len(feitas)

    def _revelar(self, e, job, dst, P, erros):
        r = __import__('livro').revelar(self, e, job, dst, P, erros)   # o livro do app antigo, impresso pelo Chrome (livro.py). None = sem Chrome: vale o PDF simples, abaixo
        if r is not None: return r
        tmp = tempfile.mkdtemp(prefix='.pdf_', dir=dst); pags = []; caps = []
        try:
            pags.append(('capa', None)); cap = ''
            for f in job['fotos']:
                if f['cap'] and f['cap'] != cap:
                    cap = f['cap']; caps.append(cap); pags.append(('cap', cap))
                pags.append(('foto', f))
            pags = __import__('mesa').paginas(job, pags)   # abertura depois da capa, fecho no fim (mesa.py)
            feitas = [0]; baixa = []; minis = {}

            def uma(i):
                if e.get('parar'): return
                t, x = pags[i]
                if t == 'txt': pg = None
                elif t == 'capa': pg = pg_capa(P, job)
                elif t == 'cap': pg = pg_capitulo(P, job, x, caps.index(x) + 1)
                else:
                    if not x['orig']: baixa.append(x['pos'])
                    im, _, _ = pronta(x, P, self.S)
                    pg = pg_foto(P, job, x, im)
                    minis[x['pid']] = mini(im, tmp, 'm%04d.jpg' % i)   # a mesma foto editada vai para a folha de contato
                pg = __import__('mesa').pagina(sys.modules[__name__], P, job, t, x, pg)   # página de texto, texto do capítulo, legenda (mesa.py)
                pg.save(os.path.join(tmp, 'a%04d.pdf' % i), 'PDF', resolution=300, quality=92)
                pg.resize((PW // 2, PH // 2), P.Image.LANCZOS).save(os.path.join(tmp, 'l%04d.pdf' % i), 'PDF', resolution=150, quality=74)
                if t == 'foto':
                    with self.lock: feitas[0] += 1
                    self._set(e, feitas=feitas[0])
            with ThreadPoolExecutor(3) as ex:
                for fu in as_completed([ex.submit(uma, i) for i in range(len(pags))]):
                    try: fu.result()
                    except Exception as x: erros.append('página do PDF: ' + str(x)[:200])
            if e.get('parar'): return 0
            if baixa: erros.append('%d foto(s) do PDF sem original, ficaram em baixa: nº %s' % (len(baixa), ', '.join('%03d' % n for n in sorted(baixa))))
            ok = lambda pre: [p for p in (os.path.join(tmp, '%s%04d.pdf' % (pre, i)) for i in range(len(pags))) if os.path.exists(p)]
            alto = os.path.join(dst, job['nome'] + '.pdf'); saida = []
            self._set(e, fase='folha de contato'); cont = []
            try:
                r = self._folha(job, dst, P, minis, tmp)
                if r: cont = [r]
            except Exception as x: erros.append('folha de contato: ' + str(x)[:200])
            self._set(e, fase='pdf'); junta_pdf(ok('a') + cont, alto); saida.append('PDF')              # as folhas de contato fecham o álbum
            self._set(e, fase='pdf leve'); junta_pdf(ok('l') + cont, alto[:-4] + '_leve.pdf'); saida.append('PDF leve')
            if cont: saida.append('folha de contato')
            with open(os.path.join(dst, '_manifesto.json'), 'w', encoding='utf-8') as fh:   # o que foi revelado
                json.dump({'album': job['album'], 'titulo': job['titulo'], 'ano': job['ano'], 'nome': job['nome'], 'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'capitulos': caps,
                           'fotos': [{'pid': f['pid'], 'pos': f['pos'], 'nota': f['nota'], 'cap': f['cap'], 'aj': f['aj']} for f in job['fotos']],
                           'descartadas': [f['pid'] for f in job['desc']]}, fh, ensure_ascii=False, indent=1)
            self._set(e, saida=saida)
            return feitas[0] if os.path.exists(alto) else 0
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _folha(self, job, dst, P, minis=None, tmp=None):
        """folha de contato do app antigo (folha.py): a sequência e, depois, as descartadas. As removidas não entram.
        Cada quadro é a foto como a lupa mostra (cor, giro, corte): a da sequência vem da página já feita, a descartada é feita da prévia."""
        V = VERSAO; todas = job['fotos'] + job['desc']; minis = dict(minis or {})
        if tmp:
            for k, f in enumerate(job['desc']):
                try: minis[f['pid']] = mini(pronta(dict(f, orig=''), P, self.S)[0], tmp, 'd%04d.jpg' % k)
                except Exception: pass
        man = {'nome': job['nome'], 'titulo': job['titulo'], 'slug': todas[0]['slug'],
               'fotos': [{'pos': i + 1, 'web': 't/' + f['id'], 'slug': f['slug'], 'v': V.get(f['aj'].get('v') or ver_editor(f), 'orig'), 'n': '', 'prev': minis.get(f['pid'])} for i, f in enumerate(todas) if not f['id'].startswith('i')]}
        if not man['fotos']: return None
        return P.folha.folha(os.path.dirname(os.path.abspath(self.S.PREVIA)), man, dst)


_fila = {}


def fila(S):
    with _T:
        if S.ESTADO not in _fila: _fila[S.ESTADO] = Fila(S)
        return _fila[S.ESTADO]


# ---------------------------------------------------------------- as rotas (chamadas de serve.py)
def _manda(h, o, cod=200): h.manda(json.dumps(o, ensure_ascii=False).encode('utf-8'), cod=cod)


def get(h, seg):
    S = serve_de(h)
    if seg == ['fila']: return _manda(h, {'fila': fila(S).lista(), 'lab': lab(S)})
    if seg == ['fila', 'lab']: return __import__('livro').get(h, S, sys.modules[__name__])   # o Laboratório: um envelope por álbum fechado (livro.py)
    h.manda(b'nao achei', 'text/plain', 404)


def post(h, seg, n):
    S = serve_de(h)
    if n > 200_000: h.close_connection = True; return h.manda(b'{}', cod=413)
    try: b = json.loads(h.rfile.read(n) or b'{}')
    except Exception: return h.manda(b'{"erro":"json"}', cod=400)
    if not h.headers.get('Origin'): return h.manda(b'{}', cod=403)       # só a própria página manda para o laboratório
    if not isinstance(b, dict): return h.manda(b'{"erro":"json"}', cod=400)
    try:
        if seg == ['revelar', 'plano']: return _manda(h, plano(S, str(b.get('album') or '')))
        if seg in (['revelar', 'todos'], ['revelar', 'pasta']): return __import__('livro').post(h, S, sys.modules[__name__], seg, b)   # o ano inteiro para a fila; a pasta do álbum (livro.py)
        if seg == ['revelar']:
            tipos = b.get('tipos') if isinstance(b.get('tipos'), list) else [b.get('tipo')]
            if not tipos or any(t not in TIPOS for t in tipos): return _manda(h, {'erro': 'tipo', 'msg': 'Escolha Revelar ou Ampliar.'}, 400)
            job = monta(S, str(b.get('album') or ''))
            return _manda(h, {'ok': 1, 'envelopes': [fila(S).mandar(job, t) for t in TIPOS if t in tipos]})
        if seg == ['fila', 'tirar']: return _manda(h, {'ok': 1 if fila(S).tirar(str(b.get('id') or '')) else 0})
        if seg == ['fila', 'parar']: return _manda(h, {'ok': 1 if fila(S).parar(str(b.get('id') or '')) else 0})
        if seg == ['fila', 'abrir']:                                    # mostra a pasta no Finder
            d = fila(S).destino(str(b.get('id') or ''))
            if not d or not os.path.isdir(d) or os.path.dirname(os.path.realpath(d)) != os.path.realpath(lab(S)): return _manda(h, {'ok': 0}, 404)
            subprocess.Popen(['open', d]); return _manda(h, {'ok': 1})
    except ValueError as x:
        return _manda(h, {'erro': 'pedido', 'msg': str(x)}, 400)
    except Exception as x:
        return _manda(h, {'erro': str(x)[:300]}, 500)
    h.manda(b'{}', cod=404)
