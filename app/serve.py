#!/usr/bin/env python3
"""Magnum. Servidor local do app novo.

Só lê as fotos da pasta de prévia; nunca altera foto nem o estado do app antigo.
O que o dono faz aqui mora num arquivo só: _arquivo.json (com cópias em _arquivo_hist/).
Uso:  .venv/bin/python v3/serve.py [pasta_previa] [porta]
"""
import json, os, sys, time, threading, re, shutil, io, glob
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import unquote, urlparse
import conf

AQUI = os.path.dirname(os.path.abspath(__file__))
PREVIA = os.path.abspath(next((a for a in sys.argv[1:] if not a.startswith("--") and not a.isdigit()), None) or conf.PREVIA)
PORTA = next((int(a) for a in sys.argv[1:] if a.isdigit()), 8800)
ESTADO = os.environ.get('ARQ_ESTADO') or os.path.join(PREVIA, '_arquivo.json')
HIST = os.path.join(os.path.dirname(ESTADO), '_arquivo_hist')
CACHE = os.path.join(AQUI, 'cache')
IMP_DIR = os.path.join(os.path.dirname(ESTADO), '_arquivo_imp')      # miniaturas das fotos arrastadas para o app (fora das pastas da esteira antiga)
IMP_JSON = os.path.join(os.path.dirname(ESTADO), '_arquivo_import.json')
FOTO_EXT = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.dng', '.arw', '.nef', '.cr2', '.cr3', '.raf', '.orf', '.rw2')
MINI = 360
TRAVA = threading.Lock()
TRAVA_IMP = threading.Lock()
TIPOS = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.jpg': 'image/jpeg', '.json': 'application/json', '.svg': 'image/svg+xml'}

try:
    from PIL import Image
except Exception:
    Image = None


def esc_html(t): return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def le_json(p, pad=None):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except Exception:
        return pad


def data_js():
    if not os.path.isfile(os.path.join(PREVIA, 'data.js')): return {'pools': {}, 'units': [], 'temas': {}, 'montinhos': {}, 'juncoes': {}}   # antes da primeira importação
    with open(os.path.join(PREVIA, 'data.js'), encoding='utf-8') as f: s = f.read()
    i = s.index('{'); j = s.rindex('}')
    return json.loads(s[i:j + 1])


_cat = {'m': 0, 'b': b''}


def catalogo():
    """O arquivo inteiro, compacto: pastas do dono com as fotos, e o que o editor sugeriu (só como sugestão)."""
    p = os.path.join(PREVIA, 'data.js'); m = (os.path.getmtime(p) if os.path.exists(p) else 0, os.path.getmtime(PREVIA) if os.path.isdir(PREVIA) else 0, os.path.getmtime(IMP_JSON) if os.path.exists(IMP_JSON) else 0)
    if _cat['m'] == m: return _cat['b']
    D = data_js(); velho = le_json(os.path.join(PREVIA, '_estado.json'), {}) or {}
    fora = velho.get('fora') or {}
    vaj = velho.get('aj') or {}; vprop = velho.get('prop') or {}; hor = le_json(os.path.join(os.path.dirname(ESTADO), '_arquivo_horizonte.json'), {}) or {}
    def ea(s, f):   # o giro que o editor propôs, pela regra do app antigo (AJ em app.js): ajuste do dono vence, depois ST.prop, depois a curadoria (aj em data.js)
        i = f['id']
        if i in (vaj.get(s) or {}): return []
        a = (vprop.get(s) or {})[i] if i in (vprop.get(s) or {}) else f.get('aj')
        try: g = round(float((a or {}).get('ang') or 0), 2)
        except (TypeError, ValueError, AttributeError): g = 0
        if abs(g) <= .04 and isinstance(hor.get(s + '/' + i), (int, float)): g = round(float(hor[s + '/' + i]), 2)   # rodada de horizonte: _arquivo_horizonte.json {pid: ang}, só onde não havia proposta
        return [g] if abs(g) > .04 else []
    por = {}
    for u in D['units']: por.setdefault(u.get('slug'), []).append(u)
    pastas = []
    for s, P in D['pools'].items():
        F = [f for f in P['photos'] if not f.get('src')]          # foto emprestada de outra pasta (junção) não conta duas vezes
        if not F or re.match(r'^[JTM]_', s): continue
        us = por.get(s) or [{}]; u = us[0]
        sug = set(x for q in us for x in (q.get('ordem') or []))
        ano = str(u.get('ano') or '') or (F[0].get('dt') or '')[:4] or '0000'
        pastas.append({'s': s, 't': os.path.basename((P.get('origem') or u.get('origem') or s).rstrip('/')) or s, 'alb': u.get('titulo') or '', 'ano': ano,
                       'd': u.get('data') or '', 'lugar': u.get('lugar') or '', 'fora': 0,   # nada fica de fora: as pastas aparecem como estão no disco
                       'f': [[f['id'], f.get('w') or 3, f.get('h') or 2, (f.get('dt') or '')[:16], 1 if f.get('bw') else 0, 1 if f['id'] in sug else 0, f.get('nota') or ''] + ea(s, f) for f in F]})
        pastas[-1].update(__import__('painel').extra(velho, s, F))   # painel de ajuste: giro de 90 e corte propostos (g) e a nota do editor (y), de painel.py
    tirar =set(le_json(os.path.join(PREVIA, '_arquivo_fora.json'), []) or [])   # pastas duplicadas que o dono mandou tirar
    for af in sorted(glob.glob(os.path.join(PREVIA, '*', 'album.json'))):   # pasta com prévia que o índice antigo deixou de fora: entra também
        s = os.path.basename(os.path.dirname(af))
        if s in D['pools'] or s in tirar or re.match(r'^[JTM]_', s): continue
        a = le_json(af, {}) or {}; F = a.get('photos') or []
        if not F: continue
        pastas.append({'s': s, 't': os.path.basename((a.get('origem') or s).rstrip('/')) or s, 'alb': '', 'ano': str(a.get('ano') or '') or (a.get('data') or '')[:4] or '0000',
                       'd': a.get('data') or '', 'lugar': '', 'fora': 0,
                       'f': [[f['id'], f.get('w') or 3, f.get('h') or 2, (f.get('dt') or '')[:16], 1 if f.get('bw') else 0, 0, f.get('nota') or ''] for f in F]})
    imp = le_json(IMP_JSON, {}) or {}          # fotos que o dono arrastou para dentro do app
    for p_ in pastas:
        p_['f'] += [[f['id'], f.get('w') or 3, f.get('h') or 2, (f.get('dt') or '')[:16], 1 if f.get('bw') else 0, 0, f.get('nota') or ''] for f in imp.get(p_['s'], [])]
    pastas.sort(key=lambda x: (x['ano'], x['d'] or x['ano'], x['s']))
    b = json.dumps({'gerado': D.get('gerado'), 'pastas': pastas}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    _cat['m'] = m; _cat['b'] = b
    return b


def importa():
    """Primeira vez: traz o que o dono já decidiu no app antigo. O app antigo não é tocado."""
    V = le_json(os.path.join(PREVIA, '_estado.json'), {}) or {}
    D = data_js(); nova = V.get('nova') or {}
    validas = set(s + '/' + f['id'] for s, P in D['pools'].items() for f in P['photos'] if not f.get('src') and not re.match(r'^[JTM]_', s))
    ok = lambda L: [p for p in (L or []) if p in validas]
    E = {'t': int(time.time() * 1000), 'flag': {}, 'star': {}, 'temas': {}, 'albuns': {}, 'sug': {}, 'aj': {}, 'ui': {}, 'importado': time.strftime('%Y-%m-%d')}
    for p, v in (nova.get('voto') or {}).items():
        if p in validas and v in (0, 1, 2): E['flag'][p] = v
    hoje = time.strftime('%Y-%m-%d'); n = [0]
    ano_pasta = {}
    for u in D['units']: ano_pasta.setdefault(u.get('slug'), str(u.get('ano') or ''))
    def ano_de(fotos, pad=''):          # o ano do grupo é o ano das pastas das fotos, não o dia em que o grupo foi criado
        c = {}
        for p in fotos: a = ano_pasta.get(p.rsplit('/', 1)[0]) or ''; c[a] = c.get(a, 0) + 1
        return max(c, key=c.get) if c else pad
    def novo(pre): n[0] += 1; return '%s%s%03d' % (pre, format(int(time.time()), 'x'), n[0])
    # o que o dono montou à mão vira tema; o que o editor montou em lote vira sugestão (não entra nos temas dele)
    meus = V.get('meus') or {}; apag = V.get('meusApagados') or {}; units = V.get('units') or {}
    base = {}
    for k in meus: base.setdefault(re.sub(r'\d$', '', k), []).append(k)
    for k, m in meus.items():
        if k in apag: continue
        fotos = ok((units.get(k) or {}).get('order'))
        if not fotos: continue
        lote = len(base[re.sub(r'\d$', '', k)]) > 1
        item = {'nome': m.get('titulo') or k, 'ano': ano_de(fotos, str(m.get('ano') or '')), 'fotos': fotos, 'criado': m.get('criado') or hoje}
        if lote: E['sug'][novo('s')] = dict(item, de='editor')
        else: E['temas'][novo('t')] = item
    for e in (nova.get('env') or {}).values():
        fotos = ok((e.get('sel') or []) + (e.get('folha') or []))
        E['temas'][novo('t')] = {'nome': e.get('nome') or 'Envelope', 'ano': str(e.get('ano') or ''), 'fotos': fotos, 'criado': e.get('criado') or hoje}
    for i, m in (nova.get('mts') or {}).items():
        fotos = ok([p for p, d in (nova.get('move') or {}).items() if d == i])
        E['temas'][novo('t')] = {'nome': m.get('nome') or 'Lote', 'ano': str(m.get('ano') or ''), 'fotos': fotos, 'criado': hoje}
    # lotes do editor: sugestões por ano
    mont = dict(D.get('montinhos') or {}); mont.update(V.get('mont') or {})
    visto = set()
    for ano, L in sorted(mont.items()):
        for m in L or []:
            fotos = [p for p in ok(m.get('fotos')) if p not in visto]; visto.update(fotos)
            if len(fotos) < 2: continue
            E['sug'][novo('s')] = {'nome': m.get('nome') or 'Lote', 'ano': ano_de(fotos, str(ano)), 'fotos': fotos, 'lugar': m.get('lugar') or '', 'de': 'editor'}
    # ajustes e versão (cor / P&B) que ele já tinha escolhido
    for s, d in (V.get('aj') or {}).items():
        for i, a in (d or {}).items():
            p = s + '/' + i
            if p not in validas or not isinstance(a, dict): continue
            o = {}
            if a.get('ang'): o['ang'] = a['ang']
            if a.get('fx'): o['fx'] = a['fx']
            if o: E['aj'][p] = o
    for s, d in (V.get('ver') or {}).items():
        for i, v in (d or {}).items():
            p = s + '/' + i
            if p in validas and v in ('pb', 'cor'): E['aj'].setdefault(p, {})['v'] = 'b' if v == 'pb' else 'c'
    return E


def le_estado():
    with TRAVA:
        E = le_json(ESTADO)
        if E is None:
            E = importa(); grava(E)
        return E


def grava(E):
    os.makedirs(os.path.dirname(ESTADO), exist_ok=True)
    if os.path.exists(ESTADO):
        os.makedirs(HIST, exist_ok=True)
        ult = sorted(os.listdir(HIST))[-1:] or ['']
        carimbo = time.strftime('%Y%m%d-%H%M')
        if ult[0][:13] < carimbo[:12] + '0' or not ult[0]:            # uma cópia a cada 10 minutos
            shutil.copy2(ESTADO, os.path.join(HIST, carimbo[:12] + '0.json'))
            for velho in sorted(os.listdir(HIST))[:-200]: os.remove(os.path.join(HIST, velho))
    tmp = ESTADO + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(E, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, ESTADO)


def dentro(base, *partes):
    p = os.path.realpath(os.path.join(base, *partes))
    return p if p.startswith(os.path.realpath(base) + os.sep) else None


def foto_de(slug, v, fid):   # a miniatura mora na prévia; a de foto arrastada para o app, na pasta do app
    p = dentro(PREVIA, slug, v, fid)
    if p and os.path.isfile(p): return p
    return dentro(IMP_DIR, slug, v, fid) if fid.startswith('i') else p


def pasta_destino(slug):
    """A pasta de fotos do lote: a da pasta de fotos, se existir com o mesmo nome; senão a de origem."""
    P = next((x for x in json.loads(catalogo())['pastas'] if x['s'] == slug), None)
    if not P: return None
    if os.environ.get('ARQ_DESTINO'):
        d = os.path.join(os.environ['ARQ_DESTINO'], P['t']); os.makedirs(d, exist_ok=True); return d
    D = data_js(); org = (D['pools'].get(slug) or {}).get('origem') or (le_json(os.path.join(PREVIA, slug, 'album.json'), {}) or {}).get('origem') or ''
    nome = os.path.basename(org.rstrip('/')) or P['t']
    fontes = (le_json(os.path.join(PREVIA, '_config.json'), {}) or {}).get('fontes') or []
    for f in fontes:
        for c in (os.path.join(f, P['ano'], nome), os.path.join(f, nome)):
            if os.path.isdir(c): return c
    return org if org and os.path.isdir(org) else None


def importa_foto(slug, nome, dados):
    """Copia a foto para a pasta do lote e prepara as miniaturas. Não toca em nenhum arquivo que já existe."""
    import hashlib
    nome = os.path.basename(nome.replace('\\', '/')).lstrip('.').replace('\x00', '')
    if not nome or os.path.splitext(nome)[1].lower() not in FOTO_EXT: return 400, {'erro': 'tipo', 'msg': 'Só entram fotos (JPG, PNG, TIFF, DNG e outros RAW).'}
    with TRAVA_IMP:
        dest = pasta_destino(slug)
        if not dest: return 409, {'erro': 'pasta', 'msg': 'A pasta deste lote não está ligada (disco desconectado?).'}
        sha = hashlib.sha256(dados).hexdigest()
        imp = le_json(IMP_JSON, {}) or {}; L = imp.setdefault(slug, [])
        if any(f.get('sha') == sha for f in L): return 200, {'ok': 1, 'repetida': 1}
        alvo = dentro(dest, nome)
        if not alvo: return 400, {'erro': 'nome'}
        copiou = False
        if os.path.exists(alvo):
            with open(alvo, 'rb') as f: igual = hashlib.sha256(f.read()).hexdigest() == sha
            if igual:                                                    # já está na pasta: se o app já mostra, não entra de novo
                P = next(x for x in json.loads(catalogo())['pastas'] if x['s'] == slug)
                if any(f[6] == nome for f in P['f']): return 200, {'ok': 1, 'repetida': 1}
            else:
                b, e = os.path.splitext(nome); n = 2
                while os.path.exists(os.path.join(dest, f'{b} ({n}){e}')): n += 1
                nome = f'{b} ({n}){e}'; alvo = os.path.join(dest, nome)
        if not os.path.exists(alvo):
            tmp = os.path.join(dest, '.' + nome + '.parte')
            with open(tmp, 'wb') as f: f.write(dados)
            os.replace(tmp, alvo); copiou = True
        try:
            sys.path.insert(0, os.path.dirname(AQUI)) if os.path.dirname(AQUI) not in sys.path else None
            try:
                from scan import load_small, exif_info
                im = load_small(alvo, 1400); dt = (exif_info(alvo) or {}).get('dt') or ''
            except ImportError:
                from PIL import ImageOps
                im = ImageOps.exif_transpose(Image.open(alvo)).convert('RGB'); dt = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(os.path.getmtime(alvo)))
            im.thumbnail((1100, 1100))
            fid = 'i%04d.jpg' % (max([int(f['id'][1:5]) for f in L] or [-1]) + 1)
            for v in ('t', 'c', 'b'): os.makedirs(os.path.join(IMP_DIR, slug, v), exist_ok=True)
            im.save(os.path.join(IMP_DIR, slug, 't', fid), 'JPEG', quality=80)
            try:
                import numpy as np; from grade import grade_color, grade_bw
                rgb = np.asarray(im); cor = Image.fromarray(grade_color(rgb)); pb = Image.fromarray(grade_bw(rgb), 'L')
            except Exception:
                cor = im; pb = im.convert('L')
            cor.save(os.path.join(IMP_DIR, slug, 'c', fid), 'JPEG', quality=82); pb.save(os.path.join(IMP_DIR, slug, 'b', fid), 'JPEG', quality=82)
            px = im.resize((32, 32)).convert('HSV').getdata(1); bw = sum(px) / len(px) < 12
        except Exception as e:
            if copiou: os.remove(alvo)                                   # não era foto legível: não fica lixo na pasta
            return 400, {'erro': 'foto', 'msg': 'Não consegui ler esta foto.'}
        L.append({'id': fid, 'w': im.size[0], 'h': im.size[1], 'dt': dt, 'bw': bool(bw), 'nota': nome, 'orig': alvo, 'sha': sha})
        tmp = IMP_JSON + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(imp, f, ensure_ascii=False)
        os.replace(tmp, IMP_JSON)
        return 200, {'ok': 1, 'pid': slug + '/' + fid, 'pasta': dest, 'nome': nome}


def mini(slug, v, fid):
    src = foto_de(slug, v, fid)
    if not src or not os.path.isfile(src): return None
    if Image is None: return src
    dst = os.path.join(CACHE, re.sub(r'[^A-Za-z0-9._+-]', '_', slug), v, fid)
    if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            im = Image.open(src); im.thumbnail((MINI, MINI)); im = im.convert('RGB')
            tmp = dst + '.%d.tmp' % threading.get_ident(); im.save(tmp, 'JPEG', quality=78); os.replace(tmp, dst)
        except Exception:
            return src
    return dst


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass

    def manda(self, b, tipo='application/json', cod=200, cache='no-store'):
        self.send_response(cod); self.send_header('Content-Type', tipo); self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', cache); self.send_header('X-Content-Type-Options', 'nosniff'); self.end_headers()
        if self.command != 'HEAD': self.wfile.write(b)

    def arquivo(self, p, cache='no-store'):
        if not p or not os.path.isfile(p): return self.manda(b'nao achei', 'text/plain', 404)
        with open(p, 'rb') as f: b = f.read()
        self.manda(b, TIPOS.get(os.path.splitext(p)[1].lower(), 'application/octet-stream'), 200, cache)

    def pagina(self):   # a página com o nome do arquivo e o autor, da configuração (conf.py)
        with open(os.path.join(AQUI, 'index.html'), encoding='utf-8') as f: h = f.read()
        c = json.dumps({'nome': conf.NOME, 'autor': conf.AUTOR, 'pre': conf.PRE}, ensure_ascii=False).replace('<', '\\u003c')
        h = h.replace('<title>Magnum</title>', '<title>%s</title><script>window.CONF=%s</script>' % (esc_html(conf.NOME), c), 1)
        self.manda(h.encode('utf-8'), 'text/html; charset=utf-8')

    def local(self):   # só a própria página fala com o servidor
        h = (self.headers.get('Host') or '').split(':')[0]
        if h not in ('localhost', '127.0.0.1'): return False
        o = self.headers.get('Origin')
        return not o or urlparse(o).hostname in ('localhost', '127.0.0.1')

    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        if not self.local(): return self.manda(b'{}', cod=403)
        path = unquote(urlparse(self.path).path); seg = [s for s in path.split('/') if s]
        try:
            if not seg: return self.pagina()
            if seg[0] in ('js', 'css') and len(seg) == 2: return self.arquivo(dentro(AQUI, seg[0], seg[1]))
            if seg == ['logo.svg']: return self.arquivo(os.path.join(AQUI, 'logo.svg'), 'max-age=3600')
            if seg[0] == 'catalogo': return self.manda(catalogo())
            if seg == ['importar']: import chegada; return chegada.get(self)          # o andamento da importação (chegada.py)
            if seg[0] == 'estado': return self.manda(json.dumps(le_estado(), ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
            if seg[0] == 'fila': import revela; return revela.get(self, seg)          # a fila do laboratório (revela.py)
            if seg[0] == 'editor': import editor; return editor.get(self, seg)        # as propostas do editor (editor.py)
            if seg[0] == 'estante': import estante; return estante.get(self, seg)     # os álbuns revelados (estante.py)
            if seg[0] in ('img', 'mini') and len(seg) == 4 and seg[2] in ('t', 'c', 'b'):
                p = mini(seg[1], seg[2], seg[3]) if seg[0] == 'mini' else foto_de(seg[1], seg[2], seg[3])
                return self.arquivo(p, 'private, max-age=86400')
        except Exception as e:
            return self.manda(json.dumps({'erro': str(e)}).encode(), cod=500)
        self.manda(b'nao achei', 'text/plain', 404)

    def do_POST(self):
        if not self.local(): return self.manda(b'{}', cod=403)
        n = int(self.headers.get('Content-Length') or 0)
        u = urlparse(self.path); seg = [x for x in unquote(u.path).split('/') if x]
        if len(seg) == 2 and seg[0] == 'importa':                        # foto arrastada do Finder para um lote
            if not self.headers.get('Origin'): return self.manda(b'{}', cod=403)
            if n <= 0 or n > 400_000_000: return self.manda(b'{}', cod=413)
            from urllib.parse import parse_qs
            nome = (parse_qs(u.query).get('nome') or [''])[0]; dados = self.rfile.read(n)
            try: cod, r = importa_foto(seg[1], nome, dados)
            except Exception as e: cod, r = 500, {'erro': str(e)}
            return self.manda(json.dumps(r, ensure_ascii=False).encode('utf-8'), cod=cod)
        if seg and seg[0] in ('importar', 'pasta'): import chegada; return chegada.post(self, seg, n)   # importar de novo e a pasta arrastada (chegada.py)
        if seg and seg[0] in ('revelar', 'fila'): import revela; return revela.post(self, seg, n)   # o envelope do laboratório (revela.py)
        if seg and seg[0] == 'estante': import estante; return estante.post(self, seg, n)   # a estante dos revelados (estante.py)
        if n > 40_000_000: return self.manda(b'{}', cod=413)
        try: b = json.loads(self.rfile.read(n) or b'{}')
        except Exception: return self.manda(b'{"erro":"json"}', cod=400)
        if urlparse(self.path).path == '/estado':
            E = b.get('estado')
            if not isinstance(E, dict) or not isinstance(E.get('flag'), dict): return self.manda(b'{"erro":"estado"}', cod=400)
            with TRAVA:
                atual = le_json(ESTADO) or {}
                if atual.get('t') and b.get('base') != atual.get('t'):          # outra aba gravou antes: não passa por cima
                    return self.manda(json.dumps({'conflito': 1, 't': atual.get('t')}).encode(), cod=409)
                E['t'] = int(time.time() * 1000); grava(E)
            return self.manda(json.dumps({'ok': 1, 't': E['t']}).encode())
        self.manda(b'{}', cod=404)


def aquece():   # prepara as miniaturas em segundo plano, da pasta mais nova para a mais velha
    if Image is None: return
    try:
        C = json.loads(catalogo())
        for P in reversed(C['pastas']):
            for f in P['f']:
                mini(P['s'], 't', f[0]); time.sleep(0.002)
    except Exception:
        pass


if __name__ == '__main__':
    if '--importar' in sys.argv:
        E = importa(); print(json.dumps({k: (len(v) if hasattr(v, '__len__') else v) for k, v in E.items()}, ensure_ascii=False)); sys.exit(0)
    os.makedirs(PREVIA, exist_ok=True)
    if conf.C.get('fotos'): import chegada; chegada.importa(PREVIA)        # ao abrir: o que entrou na pasta de fotos desde a última vez
    threading.Thread(target=aquece, daemon=True).start()
    print('%s em http://localhost:%d  (prévias: %s)' % (conf.NOME, PORTA, PREVIA), flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORTA), H).serve_forever()
