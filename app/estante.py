"""J.R.J · Arquivo (v3) · a estante: os álbuns já revelados, um livro por pasta de LABORATORIO.

Trazida do app antigo (estante.py da raiz). Um livro = LABORATORIO/<nome>/ com o que o laboratório (revela.py) gravou:
<nome>.pdf, <nome>_leve.pdf, <nome>_contato.pdf, <nome>_NNN.jpg, _manifesto.json e _ampliado.json (os dois trazem o id do álbum).
Para folhear, as páginas do PDF leve viram JPG com pypdfium2, uma por vez, na hora em que são pedidas, e ficam guardadas
em v3/cache/_estante/ (ou em $ARQ_ESTANTE, para teste). Nada é gravado dentro de LABORATORIO nem na prévia.
Jogar fora MOVE a pasta da revelação para o Lixo do Mac ($ARQ_LIXO no teste). Nunca apaga. O álbum e os originais ficam.
Só vale nome que a própria listagem devolveu, nunca caminho vindo da tela.

Ligado em serve.py por duas linhas (GET e POST).
"""
import os, sys, json, re, time, shutil, subprocess, threading, hashlib

NOME = re.compile(r'[\w.+-]{3,120}')
LADO = 1800                      # lado maior da página folheada, em pixels
_PDF = threading.Lock()          # o pdfium não aguenta duas linhas ao mesmo tempo
_n = {}                          # (pdf, mtime) -> número de páginas


def serve_de(h): return sys.modules[type(h).__module__]


def lab(S):
    import revela
    return revela.lab(S)


def cache(S):
    return os.path.abspath(os.environ.get('ARQ_ESTANTE') or os.path.join(S.CACHE, '_estante'))


def lixeira():
    return os.path.abspath(os.environ.get('ARQ_LIXO') or os.path.expanduser('~/.Trash'))


def _json(p):
    try:
        with open(p, encoding='utf-8') as f: a = json.load(f)
        return a if isinstance(a, dict) else {}
    except Exception:
        return {}


def paginas_de(pdf):
    if not pdf: return 0
    k = (pdf, os.path.getmtime(pdf))
    if k not in _n:
        import pypdfium2 as pdfium
        with _PDF:
            try:
                doc = pdfium.PdfDocument(pdf); _n[k] = len(doc); doc.close()
            except Exception:
                _n[k] = 0
    return _n[k]


def livros(S):
    """{nome: livro}. Chaves com _ na frente são caminhos e não saem para a tela."""
    L = {}; base = lab(S)
    if not os.path.isdir(base): return L
    for n in sorted(os.listdir(base)):
        d = os.path.join(base, n)
        if n.startswith(('.', '_')) or os.path.islink(d) or not os.path.isdir(d) or not NOME.fullmatch(n): continue
        tem = lambda suf: (os.path.join(d, n + suf) if os.path.isfile(os.path.join(d, n + suf)) else None)
        b = {'nome': n, '_pasta': d, '_pdf': tem('.pdf'), '_leve': tem('_leve.pdf'), '_contato': tem('_contato.pdf')}
        try: arqs = os.listdir(d)
        except OSError: continue
        jpg = sorted(x for x in arqs if re.fullmatch(re.escape(n) + r'_\d{3}\.jpg', x))
        man, amp = _json(os.path.join(d, '_manifesto.json')), _json(os.path.join(d, '_ampliado.json'))
        m = man or amp
        if not (b['_pdf'] or b['_leve'] or jpg or m): continue           # pasta que não é revelação não vira livro
        fm = m.get('fotos') if isinstance(m.get('fotos'), list) else []
        a = re.match(re.escape(__import__('conf').PRE) + r'_(\d{4})_', n)
        b.update(album=str(man.get('album') or amp.get('album') or ''), titulo=str(m.get('titulo') or ''),
                 ano=str(m.get('ano') or '') if re.fullmatch(r'\d{4}', str(m.get('ano') or '')) else (a[1] if a else ''),
                 fotos=len(fm) or len(jpg), jpg=len(jpg))
        vistos = [x for x in (b['_pdf'], b['_leve']) if x] or ([os.path.join(d, jpg[0])] if jpg else [d])
        b['quando'] = max(os.path.getmtime(x) for x in vistos)           # a data é a do PDF; a pasta muda sozinha
        L[n] = b
    return L


def lista(S):
    out = []
    for n, b in livros(S).items():
        t = int(b['quando']); u = lambda k, q: ('/estante/arq/%s/%s?t=%d' % (n, q, t) if b[k] else '')
        out.append({'nome': n, 'titulo': b['titulo'], 'album': b['album'], 'ano': b['ano'], 'fotos': b['fotos'], 'jpg': b['jpg'], 'quando': b['quando'],
                    'pdf': u('_pdf', 'pdf'), 'leve': u('_leve', 'leve'), 'contato': u('_contato', 'contato'),
                    'folhear': bool(b['_leve'] or b['_pdf'])})
    return out


def _fonte(b): return b and (b.get('_leve') or b.get('_pdf'))


def _dir(S, b, fonte):
    """a pasta das páginas deste livro no cache: muda quando o PDF muda (ou quando é outro LABORATORIO com o mesmo nome)."""
    k = hashlib.sha1(('%s|%d|%d' % (os.path.realpath(fonte), os.path.getmtime(fonte), os.path.getsize(fonte))).encode()).hexdigest()[:10]
    return os.path.join(cache(S), b['nome'], k)


def paginas(S, nome):
    b = livros(S).get(nome); fonte = _fonte(b)
    if not fonte: return {'ok': 0, 'n': 0, 'paginas': []}
    n = paginas_de(fonte); t = int(os.path.getmtime(fonte))
    return {'ok': 1, 'n': n, 'paginas': ['/estante/pg/%s/%03d.jpg?t=%d' % (nome, i + 1, t) for i in range(n)]}


def pagina(S, nome, i):
    """o JPG da página i (de 1 em diante), feito na hora se ainda não existe. Devolve o caminho ou None."""
    b = livros(S).get(nome); fonte = _fonte(b)
    if not fonte or i < 1 or i > paginas_de(fonte): return None
    d = _dir(S, b, fonte); out = os.path.join(d, '%03d.jpg' % i)
    if os.path.isfile(out): return out
    import pypdfium2 as pdfium
    with _PDF:
        if os.path.isfile(out): return out
        os.makedirs(d, exist_ok=True)
        pai = os.path.dirname(d)
        for velho in os.listdir(pai):                                    # o PDF foi refeito: as páginas velhas saem do cache
            if velho != os.path.basename(d): shutil.rmtree(os.path.join(pai, velho), ignore_errors=True)
        doc = pdfium.PdfDocument(fonte)
        try:
            pg = doc[i - 1]; w, h = pg.get_size()
            im = pg.render(scale=LADO / max(w, h)).to_pil().convert('RGB')
        finally:
            doc.close()
        tmp = out + '.tmp'; im.save(tmp, 'JPEG', quality=86); os.replace(tmp, out)
    return out


def arquivo(S, nome, qual):
    b = livros(S).get(nome)
    return b and b.get({'pdf': '_pdf', 'leve': '_leve', 'contato': '_contato'}.get(qual, ''))


def abrir(S, nome):
    b = livros(S).get(nome)
    if not b: return {'ok': 0}
    subprocess.Popen(['open', b['_pasta']])
    return {'ok': 1}


def lixo(S, nome):
    """O José jogou o livro fora: a pasta da revelação vai inteira para o Lixo do Mac. O álbum e os originais ficam."""
    b = livros(S).get(nome)
    if not b: return {'ok': 0, 'erro': 'Este livro não está na estante.'}
    d = b['_pasta']
    if os.path.dirname(os.path.realpath(d)) != os.path.realpath(lab(S)): return {'ok': 0, 'erro': 'Fora do LABORATORIO.'}
    import revela
    F = revela.fila(S)
    with F.lock:
        mesmos = [x for x in F.env if x.get('destino') and os.path.realpath(x['destino']) == os.path.realpath(d)]
        if any(x.get('estado') in ('revelando', 'na fila') for x in mesmos): return {'ok': 0, 'erro': 'Tem revelação deste álbum em andamento.'}
        lx = lixeira(); alvo = os.path.join(lx, nome)
        if os.path.exists(alvo): alvo += time.strftime(' %H.%M.%S')
        try:
            os.makedirs(lx, exist_ok=True); shutil.move(d, alvo)
        except Exception as e:
            if os.path.isdir(alvo) and not os.path.isdir(d): pass          # foi; só faltou alguma sobra
            elif os.path.isdir(d) and not os.environ.get('ARQ_LIXO') and _finder(d): alvo = ''   # sem licença na pasta do Lixo: peço ao Finder
            else: return {'ok': 0, 'erro': 'Não consegui mandar para o Lixo: ' + str(e)[:160]}
        for x in mesmos: F.env.remove(x)                                  # o envelope pronto deste livro sai da fila junto
        if mesmos: F._grava()
    shutil.rmtree(os.path.join(cache(S), nome), ignore_errors=True)       # só as páginas guardadas, que se refazem
    return {'ok': 1, 'lixo': alvo}


def _finder(d):
    try:
        r = subprocess.run(['osascript', '-e', 'tell application "Finder" to delete (POSIX file %s as alias)' % json.dumps(d, ensure_ascii=False)], capture_output=True, timeout=30)
        return r.returncode == 0 and not os.path.isdir(d)
    except Exception:
        return False


# ---------------------------------------------------------------- as rotas (chamadas de serve.py)
def _manda(h, o, cod=200): h.manda(json.dumps(o, ensure_ascii=False).encode('utf-8'), cod=cod)


def _corre(h, p, tipo, nome=None):
    """arquivo grande (PDF de centenas de MB): vai em pedaços, sem carregar inteiro na memória."""
    n = os.path.getsize(p)
    h.send_response(200); h.send_header('Content-Type', tipo); h.send_header('Content-Length', str(n))
    h.send_header('Cache-Control', 'private, max-age=86400'); h.send_header('X-Content-Type-Options', 'nosniff')
    if nome: h.send_header('Content-Disposition', 'inline; filename="%s"' % nome)
    h.end_headers()
    if h.command == 'HEAD': return
    with open(p, 'rb') as f: shutil.copyfileobj(f, h.wfile, 1 << 20)


def get(h, seg):
    S = serve_de(h)
    if seg == ['estante']: return _manda(h, {'livros': lista(S), 'lab': lab(S)})
    if len(seg) == 4 and seg[1] == 'pg' and NOME.fullmatch(seg[2]) and re.fullmatch(r'\d{3}\.jpg', seg[3]):
        p = pagina(S, seg[2], int(seg[3][:3]))
        if p: return _corre(h, p, 'image/jpeg')
    if len(seg) == 4 and seg[1] == 'arq' and NOME.fullmatch(seg[2]):
        p = arquivo(S, seg[2], seg[3])
        if p: return _corre(h, p, 'application/pdf', os.path.basename(p))
    h.manda(b'nao achei', 'text/plain', 404)


def post(h, seg, n):
    S = serve_de(h)
    if n > 10_000: h.close_connection = True; return h.manda(b'{}', cod=413)
    try: b = json.loads(h.rfile.read(n) or b'{}')
    except Exception: return h.manda(b'{"erro":"json"}', cod=400)
    if not h.headers.get('Origin'): return h.manda(b'{}', cod=403)       # só a própria página mexe na estante
    if not isinstance(b, dict): return h.manda(b'{"erro":"json"}', cod=400)
    nome = str(b.get('nome') or '')
    try:
        if seg == ['estante', 'paginas']: return _manda(h, paginas(S, nome))
        if seg == ['estante', 'abrir']: r = abrir(S, nome); return _manda(h, r, 200 if r['ok'] else 404)
        if seg == ['estante', 'lixo']: r = lixo(S, nome); return _manda(h, r, 200 if r['ok'] else 409)
    except Exception as x:
        return _manda(h, {'ok': 0, 'erro': str(x)[:300]}, 500)
    h.manda(b'{}', cod=404)
