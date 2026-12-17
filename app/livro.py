"""J.R.J · Arquivo (v3) · o livro: a revelação volta a ser o livro do app antigo.

O app antigo (app/app.js, pdfDoc e contato) montava o álbum em HTML e o Chrome imprimia: capa em serifada, página de
texto, folha vegetal de capítulo com a primeira foto velada, uma foto por página e, no fim, a PROVA DE CONTATO: tiras de
filme escuras, com o lápis vermelho nas fotos que entraram, o número da sequência à mão, a linha amarela do horizonte, o
retângulo amarelo do corte e as notas de tom. O v3 tinha refeito isso em Pillow (revela.py) e perdeu o livro. Aqui ele volta,
portado do JavaScript para o Python, linha por linha onde deu.

  fotos das páginas = revela.pronta(): a foto editada como a lupa mostra (cor, ajustes, giro, corte), refeita do original.
  quadros da prova  = a prévia do original da câmera (src(u, p, 'orig') no app antigo); as marcas dizem o que foi feito.
  fonte             = B.txt.fonte (seletor na Ficha da mesa); padrão Cormorant Garamond. Arquivos em v3/fontes, sem rede.

REVELAR grava dois arquivos: <nome>.pdf e <nome>_leve.pdf, com a prova nas últimas páginas (não há mais _contato.pdf; o antigo vai para o Lixo).
AMPLIAR grava, além dos JPG das fotos, a prova em imagem: <nome>_contato_01.jpg, uma por folha.
O Laboratório (js/livro.js) lista um envelope por álbum fechado: GET /fila/lab. Revelar o ano inteiro: POST /revelar/todos {ano, tipo}.

Ligado em revela.py por cinco ganchos de uma linha: escolhas() em monta, revelar() no começo de Fila._revelar, folhas() no fim de
Fila._ampliar, get() em get e post() em post. Sem o Chrome na máquina, revelar() devolve None e vale o PDF simples de revela.py, com aviso.
"""
import os, sys, re, json, math, time, base64, shutil, subprocess, tempfile, pathlib
from html import escape as esc
import conf as C
from concurrent.futures import ThreadPoolExecutor, as_completed

AQUI = os.path.dirname(os.path.abspath(__file__))
FDIR = os.path.join(AQUI, 'fontes')
FONTES = {   # FONTES de app/app.js
    'cormorant': {'nome': 'Cormorant Garamond', 'fam': '"Cormorant Garamond",Garamond,serif', 'serif': 1},
    'garamond': {'nome': 'EB Garamond', 'fam': '"EB Garamond",Garamond,serif', 'serif': 1},
    'baskerville': {'nome': 'Libre Baskerville', 'fam': '"Libre Baskerville",Baskerville,serif', 'serif': 1},
    'newsreader': {'nome': 'Newsreader', 'fam': 'Newsreader,Georgia,serif', 'serif': 1},
    'lato': {'nome': 'Lato', 'fam': 'Lato,"Helvetica Neue",Arial,sans-serif', 'serif': 0},
}
FORMATOS = {'a4p': (297, 210), 'sq': (210, 210), 'a4r': (210, 297)}
ROM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX']
LONG, LEVE, QUADRO = 3600, 1400, 480   # lado maior: foto em alta (A4 a ~300 dpi, como hires.py), foto do PDF leve, quadro da prova
CHROMES = ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium',
           '/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge')
SEM_CHROME = 'Sem o Chrome nesta máquina: saiu o PDF simples, sem o livro e sem a prova de contato.'


def chrome():
    """o Chrome que imprime o livro; None se não há. $ARQ_CHROME escolhe outro (vazio = nenhum, para testar o caminho simples)."""
    if 'ARQ_CHROME' in os.environ:
        c = os.environ['ARQ_CHROME']; return c if c and os.path.isfile(c) else None
    return next((c for c in CHROMES if os.path.isfile(c)), None)


def escolhas(B):
    """o que o álbum escolheu para o livro: a fonte e o formato. Vai no pedido, ao lado dos textos."""
    t = B.get('txt') if isinstance(B.get('txt'), dict) else {}
    return {'fonte': t.get('fonte') if t.get('fonte') in FONTES else 'cormorant', 'formato': t.get('formato') if t.get('formato') in FORMATOS else 'a4p'}


# ---------------------------------------------------------------- fontes, embutidas no próprio HTML
_css = {}


def css_fontes(fonte):
    """@font-face da fonte do álbum e da Caveat (a letra à mão da prova), com os arquivos de v3/fontes dentro do CSS."""
    if fonte in _css: return _css[fonte]
    quer = {FONTES[fonte]['nome'], 'Caveat'}; out = []
    try:
        with open(os.path.join(FDIR, 'fontes.css'), encoding='utf-8') as f: t = f.read()
    except OSError: t = ''
    for blk in re.findall(r'@font-face\s*\{.*?\}', t, re.S):
        m = re.search(r"font-family:\s*'([^']+)'", blk); u = re.search(r'url\(([^)]+\.woff2)\)', blk)
        if not m or not u or m.group(1) not in quer: continue
        try:
            with open(os.path.join(FDIR, os.path.basename(u.group(1))), 'rb') as f: b = base64.b64encode(f.read()).decode()
        except OSError: continue
        out.append(blk.replace(u.group(0), 'url(data:font/woff2;base64,%s)' % b))
    _css[fonte] = '\n'.join(out)
    return _css[fonte]


# ---------------------------------------------------------------- as contas do app antigo
def _imul(a, b): return ((a & 0xffffffff) * (b & 0xffffffff)) & 0xffffffff


def hrand(seed):
    """o mesmo sorteio de hrand() em app.js: a mesma foto ganha sempre o mesmo risco."""
    h = [2166136261]
    for c in str(seed):
        u = ord(c); h[0] = _imul(h[0] ^ (u if u < 0x10000 else 0xD800 + ((u - 0x10000) >> 10)), 16777619)

    def r():
        x = h[0]
        x = _imul(x ^ (x >> 15), 2246822507); x = _imul(x ^ (x >> 13), 3266489909); x ^= x >> 16
        h[0] = x; return x / 4294967296
    return r


def F2(x): return '%.2f' % x
def f1(x): return ('%.1f' % (math.floor(x * 10 + .5) / 10)).replace('.', ',')


def laco(cx, cy, rx, ry, r):
    """laço de lápis dermatográfico: não fecha certinho, passa do ponto."""
    n = 30; a0 = r() * 6.283; over = .3 + r() * .5; tilt = (r() - .5) * .45; w = r() * 6; d = ''
    for i in range(n + 1):
        t = a0 + (6.283 + over) * i / n; k = 1 + .05 * math.sin(t * 2 + w) + (r() - .5) * .04 + .05 * i / n
        x = rx * k * math.cos(t); y = ry * k * math.sin(t)
        d += ('L' if i else 'M') + F2(cx + x * math.cos(tilt) - y * math.sin(tilt)) + ' ' + F2(cy + x * math.sin(tilt) + y * math.cos(tilt))
    return d


def risco_poly(pts, r, j=.45, omax=9):
    """retângulo à mão: cada lado é um traço que passa da quina, no máximo omax mm (para não riscar o quadro vizinho)."""
    d = ''
    for i in range(len(pts)):
        a = pts[i]; b = pts[(i + 1) % len(pts)]; dx = b[0] - a[0]; dy = b[1] - a[1]; om = omax / (math.hypot(dx, dy) or 1)
        o1 = min(.04 + r() * .09, om); o2 = min(.04 + r() * .12, om)
        sx = a[0] - dx * o1 + (r() - .5) * j; sy = a[1] - dy * o1 + (r() - .5) * j; ex = b[0] + dx * o2 + (r() - .5) * j; ey = b[1] + dy * o2 + (r() - .5) * j
        d += 'M%s %sQ%s %s %s %s' % (F2(sx), F2(sy), F2((sx + ex) / 2 + (r() - .5) * j * 1.6), F2((sy + ey) / 2 + (r() - .5) * j * 1.6), F2(ex), F2(ey))
    return d


def geo(w, h, a):
    """geo() de app.js: giro de 90, endireitar com recorte mínimo, corte em proporção. Medidas na escala da prévia."""
    a = a or {}; rot = int(a.get('rot') or 0) % 360; ang = float(a.get('ang') or 0)
    W1, H1 = (h, w) if rot % 180 else (w, h)
    th = abs(ang) * math.pi / 180; lo, hi = min(W1, H1), max(W1, H1)
    s = lo / (lo * math.cos(th) + hi * math.sin(th)) if th else 1
    Ws, Hs = W1 * s, H1 * s; c = a.get('crop') or {}
    R = 1 if c.get('ratio') == '1:1' else (H1 / W1 if c.get('ratio') == 'rot' else W1 / H1)
    if R > Ws / Hs: cw, ch = Ws, Ws / R
    else: ch, cw = Hs, Hs * R
    sc = min(1, max(.3, c.get('scale') or 1)); cw *= sc; ch *= sc
    cx = c.get('cx') if c.get('cx') is not None else .5; cy = c.get('cy') if c.get('cy') is not None else .5
    return {'R': cw / ch, 'cw': cw, 'ch': ch, 'ox': (cx - .5) * (Ws - cw), 'oy': (cy - .5) * (Hs - ch), 'rot': rot, 'ang': ang}


def rolos(ids):
    """a pasta em rolos de 36, como filme; a sobra pequena (até 5) fica no último rolo. rolosDe() de app.js."""
    n = len(ids); teto = max(0, n // 36 - 1) if n % 36 and n % 36 <= 5 else 99
    return {i: min(k // 36, teto) for k, i in enumerate(ids)}


def tom(P, im):
    """média e desvio da luz, numa miniatura 48x32: a conta de tons() em app.js."""
    a = P.np.asarray(im.convert('RGB').resize((48, 32)), dtype=float); y = .2126 * a[..., 0] + .7152 * a[..., 1] + .0722 * a[..., 2]
    return float(y.mean()), float(y.std())


# ---------------------------------------------------------------- os quadros da prova de contato
def quadros(S, R, job):
    """o filme inteiro de cada foto que está ou esteve no álbum (a sequência e as descartadas), mesmo que só uma saia dele;
    pasta longa vai em rolos de 36. quadrosEnv() de app.js. As removidas não entram."""
    E = S.le_estado(); flag = E.get('flag') or {}
    cat = {P['s']: P for P in json.loads(S.catalogo())['pastas']}
    try: D = S.data_js()
    except Exception: D = {}
    un = {}
    for u in D.get('units') or []: un.setdefault(u.get('slug'), u)
    por = {}
    for f in job['fotos'] + job['desc']: por.setdefault(f['slug'], set()).add(f['id'])
    out = []
    for s in sorted(por, key=lambda s: (str((un.get(s) or {}).get('data') or (cat.get(s) or {}).get('d') or ''), s)):
        P = cat.get(s)
        if not P: continue
        u = un.get(s) or {}; pool = {p.get('id'): p for p in ((D.get('pools') or {}).get(s) or {}).get('photos') or []}
        filme = (str(u.get('equip_filme') or '').split(',')[0] or (C.NOME + ' ' + u['equip_cam'] if u.get('equip_cam') else C.NOME)).strip().upper()
        fr = []
        for k, f in enumerate(P['f']):
            r = pool.get(f[0]) or R.registro(S, s, f[0]) or {}
            fr.append({'slug': s, 'id': f[0], 'pid': s + '/' + f[0], 'w': f[1], 'h': f[2], 'bw': bool(f[4]), 'n': r.get('n') or k + 1, 'novo': bool(r.get('novo')), 'filme': filme})
        fr.sort(key=lambda p: p['n'])
        rl = rolos([p['id'] for p in fr]); quer = {rl[i] for i in por[s] if i in rl}
        for p in fr:
            if rl[p['id']] in quer and flag.get(p['pid']) != 2: p['rolo'] = '%s#%d' % (s, rl[p['id']]); out.append(p)
    return out


def contato(job, fr, TN, W, H):
    """a prova de contato: contato() de app.js. fr = os quadros (cada um com 'src'), TN = as notas de tom por pid."""
    if not fr: return []
    seq = {f['pid']: f for f in job['fotos']}; ord_ = [f['pid'] for f in job['fotos']]; pos_de = {p: i for i, p in enumerate(ord_)}
    FW, FH, RB = 36, 24, 3.4; SH = FH + 2 * RB; GAP = 2
    cols = max(4, int((W - 18) // (FW + GAP))); rows = max(3, int((H - 16) // (SH + 1))); per = cols * rows
    rl = []                                                             # cada rolo começa folha nova
    for p in fr:
        if not rl or rl[-1][0] != p['rolo']: rl.append((p['rolo'], []))
        rl[-1][1].append(p)
    fls = [f[i:i + per] for _, f in rl for i in range(0, len(f), per)]; np_ = len(fls)
    x0 = (W - cols * (FW + GAP) + GAP) / 2; y0 = 12.5 + (H - 14.5 - rows * (SH + 1)) / 2
    RED = ['#e3412b', '#ea5a2a', '#d93a32']; YEL = '#e2dc4c'; BLU = '#bfe1f3'
    pages = []
    for pg, part in enumerate(fls):
        body = ''; svg = ''
        for r_ in range((len(part) + cols - 1) // cols):
            ys = y0 + r_ * (SH + 1); n_ = min(cols, len(part) - r_ * cols); sw = n_ * (FW + GAP) - GAP + 4
            nh = math.ceil((sw - 2.2) / 4.75)
            holes = ('<defs><pattern id="fu%d_%d" x="1.2" y="0" width="4.75" height="%s" patternUnits="userSpaceOnUse"><rect y=".75" width="1.9" height="1.35" rx=".35"/>'
                     '<rect y="%s" width="1.9" height="1.35" rx=".35"/></pattern></defs><rect x="1.2" width="%s" height="%s" fill="url(#fu%d_%d)"/>') % (pg, r_, F2(SH), F2(SH - 2.1), F2((nh - 1) * 4.75 + 1.9), F2(SH), pg, r_)
            body += ('<div class="strip" style="left:%smm;top:%smm;width:%smm;height:%smm"><svg viewBox="0 0 %s %s" style="position:absolute;inset:0;width:100%%;height:100%%"><g fill="#060606">%s</g></svg></div>'
                     % (F2(x0 - 2), F2(ys), F2(sw), F2(SH), F2(sw), F2(SH), holes))
        for i, p in enumerate(part):
            c = i % cols; rw = i // cols; fx = x0 + c * (FW + GAP); fy = y0 + rw * (SH + 1) + RB; Rz = p['w'] / p['h']; port = Rz < 1
            if not port: dx, dy = (FW, FW / Rz) if Rz > FW / FH else (FH * Rz, FH)   # tamanho da foto na janela do filme
            else:
                Rr = 1 / Rz; dx, dy = (FW, FW / Rr) if Rr > FW / FH else (FH * Rr, FH)
            ix = fx + (FW - dx) / 2; iy = fy + (FH - dy) / 2

            def mapa(uu, vv, port=port, ix=ix, iy=iy, dx=dx, dy=dy): return [ix + vv * dx, iy + (1 - uu) * dy] if port else [ix + uu * dx, iy + vv * dy]
            if p.get('src'):
                im = ('<img src="%s" style="position:absolute;left:50%%;top:50%%;width:%smm;height:%smm;transform:translate(-50%%,-50%%) rotate(-90deg)">' % (p['src'], F2(dy), F2(dx)) if port
                      else '<img src="%s" style="position:absolute;left:%smm;top:%smm;width:%smm;height:%smm">' % (p['src'], F2((FW - dx) / 2), F2((FH - dy) / 2), F2(dx), F2(dy)))
            else: im = ''
            body += '<div class="cf" data-id="%s" style="left:%smm;top:%smm">%s</div>' % (esc(p['pid']), F2(fx), F2(fy), im)
            body += '<span class="ed" style="left:%smm;top:%smm">▸ %s</span><span class="ed" style="left:%smm;top:%smm">%sA</span>' % (F2(fx + 1), F2(fy + FH + .45), p['n'], F2(fx + FW * .62), F2(fy + FH + .45), p['n'])
            if c % 3 == 0: body += '<span class="ed" style="left:%smm;top:%smm">%s</span>' % (F2(fx + 4), F2(fy - RB + .55), esc(p['filme']))
            pos = pos_de.get(p['pid'], -1)
            if p.get('novo') and pos < 0: svg += '<text x="%s" y="%s" fill="#e2561b" font-size="4.2" font-weight="600">NOVO</text>' % (F2(fx + FW - 10.5), F2(fy + 4.6))   # chegou depois da edição; some quando entra no álbum
            if pos < 0: continue                                         # descartada ou vizinha de filme: o quadro fica, sem marca
            # ---- marcas do editor ----
            f = seq[p['pid']]; a = f.get('aj') or {}; r = hrand(job['album'] + p['pid']); col = RED[int(r() * len(RED))]; cx = fx + FW / 2; cy = fy + FH / 2
            sw_ = float('%.2f' % (.55 + r() * .25))
            d = laco(cx, cy, FW * .58, FH * .66, r) if r() < .55 else risco_poly([[fx - .8, fy - .8], [fx + FW + .8, fy - .8], [fx + FW + .8, fy + FH + .8], [fx - .8, fy + FH + .8]], r, .7, .9)
            svg += '<path d="%s" stroke="%s" stroke-width="%s" opacity=".9"/><path d="%s" stroke="%s" stroke-width="%s" opacity=".45" transform="translate(%s %s)"/>' % (d, col, F2(sw_), d, col, F2(sw_ * .5), F2((r() - .5) * .5), F2((r() - .5) * .5))
            if pos == 0: svg += '<path d="%s" stroke="%s" stroke-width=".5" opacity=".8"/>' % (laco(cx, cy, FW * .66, FH * .76, r), col)   # a abertura do álbum: laço duplo
            svg += '<text class="t" x="%s" y="%s" fill="%s" font-size="6.4" transform="rotate(%s %s %s)">%d</text>' % (F2(fx + 1.2), F2(fy + 5.2), col, F2((r() - .5) * 14), F2(fx), F2(fy), pos + 1)
            # corte e horizonte: o retângulo da foto final, girado como ficou
            g = geo(p['w'], p['h'], a); rot = g['rot']; ang = g['ang']; crop = a.get('crop')
            giro = '<text class="t" x="%s" y="%s" fill="%s" font-size="3.7">%s %s°</text>' % (F2(fx + FW - 8), F2(fy + FH + RB + 2.4), YEL, '↻' if ang > 0 else '↺', f1(abs(ang))) if ang else ''
            if not rot and ang and not crop:                             # só horizonte: uma linha amarela na inclinação corrigida
                th = ang * math.pi / 180; L = FW * .62; yy = fy + FH * (.42 + r() * .16)
                x1 = cx - L / 2 * math.cos(th); y1 = yy - L / 2 * math.sin(th); x2 = cx + L / 2 * math.cos(th); y2 = yy + L / 2 * math.sin(th)
                svg += '<path d="M%s %sQ%s %s %s %s" stroke="%s" stroke-width=".62" opacity=".95"/>' % (F2(x1), F2(y1), F2(cx + (r() - .5) * .6), F2(yy + (r() - .5) * .5), F2(x2), F2(y2), YEL)
                svg += giro
            elif not rot and crop:
                W1, H1 = p['w'], p['h']; ccx = W1 / 2 + g['ox']; ccy = H1 / 2 + g['oy']; th = ang * math.pi / 180; hw = g['cw'] / 2; hh = g['ch'] / 2
                pts = [mapa((ccx + x * math.cos(th) - y * math.sin(th)) / W1, (ccy + x * math.sin(th) + y * math.cos(th)) / H1) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
                svg += '<path d="%s" stroke="%s" stroke-width=".62" opacity=".95"/>' % (risco_poly(pts, r, .35), YEL)
                svg += giro
            elif rot: svg += '<text x="%s" y="%s" fill="%s" font-size="3.7">↻ %d°</text>' % (F2(fx + FW - 7), F2(fy + FH + RB + 2.4), YEL, rot)
            tn = TN.get(p['pid']) or {}; notas = []
            if tn.get('dm', 1) > 1.05: notas.append('+ luz')
            elif tn.get('dm', 1) < .95: notas.append('+ sombra')
            if tn.get('ds', 1) > 1.22: notas.append('+ contraste')
            if notas: svg += '<text class="t" x="%s" y="%s" fill="%s" font-size="3.6" transform="rotate(%s %s %s)">%s</text>' % (F2(fx + .5), F2(fy + FH + RB + 2.4), col, F2((r() - .5) * 6), F2(fx), F2(fy + FH), '  '.join(notas))
            if tn.get('v') == 'pb' and not p['bw']:
                svg += '<path d="%s" stroke="%s" stroke-width=".55"/><text x="%s" y="%s" fill="%s" font-size="4.2">PB</text>' % (laco(fx + FW - 3, fy + 3.2, 4.4, 3, r), BLU, F2(fx + FW - 6.2), F2(fy + 4.4), BLU)
        pages.append(('<section class="pg cs"><p class="csh"><span>' + esc(C.NOME).replace('%', '%%') + ' · prova de contato · %s</span><span>%d/%d</span></p>%s<svg class="mk" viewBox="0 0 %s %s" fill="none" stroke-linecap="round" stroke-linejoin="round">'
                      '<defs><filter id="cera%d" x="-2%%" y="-2%%" width="104%%" height="104%%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="2" seed="%d" result="w"/>'
                      '<feDisplacementMap in="SourceGraphic" in2="w" scale=".32" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency="3.6 4.6" numOctaves="2" seed="%d" result="g"/>'
                      '<feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.8 0 0 0 -.35" result="gm"/><feComposite in="d" in2="gm" operator="arithmetic" k1=".8" k2=".38" k3="0" k4="0" result="c"/>'
                      '<feGaussianBlur in="c" stdDeviation=".04"/></filter></defs><g filter="url(#cera%d)">%s</g></svg></section>')
                     % (esc(job['titulo']), pg + 1, np_, body, W, H, pg, pg + 3, pg + 11, pg, svg))
    return pages


# ---------------------------------------------------------------- as páginas do livro
def css_livro(fonte, W, H):
    """o CSS de pdfDoc() em app.js, com a fonte do álbum. Só a legenda da foto (.lg) é nova: a mesa do v3 tem legenda, o app antigo não tinha."""
    FN = FONTES[fonte]; C = fonte == 'cormorant'; s = FN['serif']
    return css_fontes(fonte) + '''
@page{size:%(W)smm %(H)smm;margin:0}*{box-sizing:border-box}html{-webkit-print-color-adjust:exact;print-color-adjust:exact}body{margin:0;font-family:%(fam)s;color:#1A1A1A;font-weight:%(peso)s}
.pg{width:%(W)smm;height:%(H)smm;position:relative;overflow:hidden;break-after:page;background:#fff;display:flex;align-items:center;justify-content:center}
.bx{position:relative;overflow:hidden}.bx img{display:block;width:100%%;height:100%%}
.cover,.cred,.txt{background:#F5F0E4}
.cover{flex-direction:column;justify-content:space-between;align-items:stretch;padding:20mm 22mm}
.eb,.by{margin:0;font-size:%(eb)spt;letter-spacing:.24em;text-transform:uppercase;font-weight:%(ebw)s;color:#5A5550}.by{color:#1A1A1A}
.rule{display:block;width:24mm;height:2pt;background:#B16D51;margin:0 0 7mm}
.cover h1{margin:0 0 4mm;line-height:1.04;%(h1)s}
.cover .d{margin:0;font-size:%(d)spt;color:#5A5550}
.cred{align-items:flex-end;justify-content:flex-start;padding:22mm}.cred p{margin:0 0 1.6mm;font-size:%(cred)spt;line-height:1.6}.cred p:first-of-type{margin-bottom:5mm;color:#5A5550}
.txt{padding:30mm}.txt p{max-width:120mm;font-size:%(txt)spt;line-height:1.6}.end p{font-size:%(end)spt;text-align:center}
.cs{background:#0a0a0a;display:block}.cs .strip{position:absolute;background:#1a1816}.cs .cf{position:absolute;width:36mm;height:24mm;overflow:hidden;background:#000}.cs .cf img{display:block;max-width:none}
.cs .ed{position:absolute;font:600 4.4pt/1 'Helvetica Neue',Arial,sans-serif;letter-spacing:.08em;color:#d6c79a;opacity:.75;white-space:nowrap}
.csh{position:absolute;left:14mm;right:14mm;top:5.5mm;margin:0;display:flex;justify-content:space-between;font:500 6.5pt 'Helvetica Neue',Arial,sans-serif;letter-spacing:.22em;text-transform:uppercase;color:#8d877c}
.cs .mk{position:absolute;inset:0;width:100%%;height:100%%;overflow:visible;font-family:Caveat,cursive;font-weight:600}
.cs .mk text{stroke:none;opacity:.93}
.veg{background:#fbfaf6}.veg .vb{opacity:.55;filter:blur(1.2px) grayscale(.35)}.veg .veu{position:absolute;inset:0;background:linear-gradient(180deg,rgba(251,250,246,.80),rgba(246,244,238,.86));box-shadow:inset 0 0 40mm rgba(255,255,255,.6)}
.veg .vt{position:absolute;left:22mm;bottom:22mm;max-width:150mm}.veg .vt .eb{margin:0 0 6mm}.veg .vt .rule{margin:0 0 5mm}
.veg h2{margin:0;line-height:1.05;%(h2)s}.veg .vn{margin:3mm 0 0;font-size:%(vn)spt;color:#5A5550}
.n{position:absolute;bottom:7mm;right:10mm;font-size:7pt;color:#aaa}
.grd{display:block}.grd .c{position:absolute;display:flex;align-items:center;justify-content:center}
.lg{position:absolute;left:16mm;bottom:6mm;right:30mm;margin:0;font-size:%(lg)spt;line-height:1.25;color:#5A5550;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
''' % {'W': W, 'H': H, 'fam': FN['fam'], 'peso': (500 if C else 400) if s else 300, 'eb': 8.5 if s else 7, 'ebw': 600 if s else 700,
       'h1': 'font-weight:%d;font-size:%dpt;letter-spacing:-.01em' % (500 if C else 400, 48 if C else 44) if s else 'font-weight:900;text-transform:uppercase;font-size:34pt;letter-spacing:-.02em',
       'd': 13 if s else 10, 'cred': 10.5 if s else 9, 'txt': 13 if s else 11, 'end': 17 if s else 14,
       'h2': 'font-weight:%d;font-size:%dpt' % (500 if C else 400, 34 if C else 30) if s else 'font-weight:900;text-transform:uppercase;font-size:24pt;letter-spacing:-.02em',
       'vn': 12 if s else 10, 'lg': 9.5 if s else 8}


PAG_MAX = 9


def pag_validas(B, seq):
    """as páginas com várias fotos que ainda valem (pagValidas em js/mesa.js): 2 a 9 fotos da sequência, seguidas na ordem,
    sem capítulo começando no meio. seq = as fotos da sequência, na ordem, cada uma com 'pid' e 'cap'."""
    pos = {f['pid']: i for i, f in enumerate(seq)}; usado = set(); out = []
    for g in (B.get('pag') or []) if isinstance(B.get('pag'), list) else []:
        if not isinstance(g, dict) or not isinstance(g.get('fotos'), list): continue
        ix = sorted(pos[p] for p in g['fotos'] if isinstance(p, str) and p in pos)
        if len(ix) != len(g['fotos']) or not 2 <= len(ix) <= PAG_MAX or ix[-1] - ix[0] != len(ix) - 1 or usado & set(ix): continue
        if any(seq[i]['cap'] != seq[ix[0]]['cap'] for i in ix[1:]): continue
        usado |= set(ix); out.append({'forma': 'mosaico' if g.get('forma') == 'mosaico' and len(ix) >= 3 else 'grade', 'fotos': [seq[i]['pid'] for i in ix]})
    return out


def pag_casas(n, forma, W, H):
    """as casas da página, em mm: (x, y, largura, altura). Margem 14, vão 4, como grade() do app antigo; a mesma conta de pagCasas em js/mesa.js."""
    M, GAP = 14, 4; AW, AH = W - 2 * M, H - 2 * M; land = W > H; out = []

    def tab(q, x0, y0, w, h, cols, rows):
        cw = (w - GAP * (cols - 1)) / cols; ch = (h - GAP * (rows - 1)) / rows
        for k in range(q): out.append((M + x0 + (k % cols) * (cw + GAP), M + y0 + (k // cols) * (ch + GAP), cw, ch))
    if forma == 'mosaico' and n >= 3:
        bw = AW * (.58 if land else 1); bh = AH if land else AH * .58; r = n - 1; c = 1 if r <= 2 else 2; rw = -(-r // c)
        out.append((M, M, bw, bh))
        if land: tab(r, bw + GAP, 0, AW - bw - GAP, AH, c, rw)
        else: tab(r, 0, bh + GAP, AW, AH - bh - GAP, rw, c)
    else:
        c, rw = ((2, 1) if land else (1, 2)) if n <= 2 else ((3, 1) if land else (1, 3)) if n == 3 else (2, 2) if n <= 4 else ((3, 2) if land else (2, 3)) if n <= 6 else (3, 3)
        tab(n, 0, 0, AW, AH, c, rw)
    return out


def br(t): return '<br>'.join(esc(str(t)).replace('\r', '').split('\n'))


def paginas(job, img, W, H):
    """as páginas do livro, na ordem: capa, abertura, [folha vegetal do capítulo] e uma foto por página, fecho, créditos.
    img[pid] = (endereço da foto pronta, proporção). Foto que não saiu fica sem página."""
    T = job.get('txt') or {}; ttl = esc(job['titulo'])

    def box(f, mw, mh):
        src, Rz = img[f['pid']]; bw, bh = mw, mw / Rz
        if bh > mh: bh = mh; bw = mh * Rz
        return '<div class="bx" style="width:%.2fmm;height:%.2fmm"><img src="%s"></div>' % (bw, bh, src)
    ano = job.get('ano') if job.get('ano') and job.get('ano') != '0000' else ''
    pg = ['<section class="pg cover"><p class="eb">Fotografias</p><div><i class="rule"></i><h1>%s</h1><p class="d">%s</p></div><p class="by">%s</p></section>' % (ttl, esc(ano), esc(C.AUTOR))]
    if T.get('sobre'): pg.append('<section class="pg txt"><p>%s</p></section>' % br(T['sobre']))
    cap = ''; nc = 0; leg = T.get('leg') or {}; notas = T.get('caps') or {}
    grupo = {g['fotos'][0]: g for g in job.get('pag') or [] if all(p in img for p in g['fotos'])}; por = {f['pid']: f for f in job['fotos']}; pula = set()
    for f in job['fotos']:
        if f['pid'] in pula: continue
        tem = f['pid'] in img
        if f.get('cap') and f['cap'] != cap:
            cap = f['cap']; t = re.sub(r'^[IVXLC]+\s*[·.:–-]\s*', '', cap).strip(); nota = notas.get(cap)
            tit = (ROM[nc] if nc < len(ROM) else str(nc + 1)) + (' · ' + t if t else ''); nc += 1
            # folha vegetal: papel translúcido com o nome do capítulo; a primeira foto do capítulo aparece velada por trás
            pg.append('<section class="pg veg">%s<i class="veu"></i><div class="vt"><p class="eb">%s</p><i class="rule"></i><h2>%s</h2>%s</div></section>'
                      % ('<div class="vb">%s</div>' % box(f, W - 32, H - 32) if tem else '', ttl, esc(tit), '<p class="vn">%s</p>' % br(nota) if nota else ''))
        if not tem: continue
        if f['pid'] in grupo:   # página com várias fotos: cada uma na sua casa, inteira
            g = grupo[f['pid']]; fs = [por[p] for p in g['fotos']]; pula |= set(g['fotos'][1:])
            cs = ''.join('<div class="c" style="left:%.2fmm;top:%.2fmm;width:%.2fmm;height:%.2fmm">%s</div>' % (x, y, w, h, box(q, w, h)) for q, (x, y, w, h) in zip(fs, pag_casas(len(fs), g['forma'], W, H)))
            pg.append('<section class="pg grd">%s<span class="n">%d–%d</span></section>' % (cs, fs[0]['pos'], fs[-1]['pos'])); continue
        lg = '<p class="lg">%s</p>' % esc(leg[f['pid']].replace('\n', ' · ')) if leg.get(f['pid']) else ''
        pg.append('<section class="pg frame">%s%s<span class="n">%d</span></section>' % (box(f, W - 32, H - 32), lg, f['pos']))
    if T.get('fecho'): pg.append('<section class="pg txt end"><p>%s</p></section>' % br(T['fecho']))
    cred = [T.get('lugar') or ''] if T.get('lugar') else []
    if T.get('equip'): cred.append('Equipamento: ' + T['equip'])
    cred += [l for l in str(T.get('creditos') or '').replace('\r', '').split('\n') if l.strip()]
    if cred: pg.append('<section class="pg cred"><div><i class="rule"></i>%s</div></section>' % ''.join('<p>%s</p>' % esc(l) for l in cred))
    return pg


def documento(job, css, pg):
    return '<!DOCTYPE html><html><head><meta charset="utf-8"><title>%s</title><style>%s</style></head><body>%s</body></html>' % (esc(job['titulo']), css, ''.join(pg))


# ---------------------------------------------------------------- o Chrome imprime
LOTE = 40   # páginas por impressão do Chrome


def imprime(html, pdf, parar=lambda: False, limite=1500):
    """imprime o HTML no tamanho do @page, como o serve.py antigo. Devolve '' se saiu, 'parado', ou a frase do erro."""
    c = chrome()
    if not c: return SEM_CHROME
    if os.path.exists(pdf): os.remove(pdf)
    prof = tempfile.mkdtemp(prefix='jrjpdf-')
    try:
        p = subprocess.Popen([c, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--user-data-dir=' + prof,
                              '--no-pdf-header-footer', '--virtual-time-budget=60000', '--run-all-compositor-stages-before-draw',
                              '--print-to-pdf=' + pdf, pathlib.Path(html).as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        t0 = time.time()
        while p.poll() is None:
            if parar() or time.time() - t0 > limite:
                p.kill(); p.wait()
                return 'parado' if parar() else 'o Chrome demorou demais para imprimir'
            time.sleep(.25)
        err = (p.stderr.read() or b'').decode(errors='ignore')
    except OSError as x: return 'o Chrome não abriu: ' + str(x)[:160]
    finally: shutil.rmtree(prof, ignore_errors=True)
    if not os.path.exists(pdf) or os.path.getsize(pdf) < 200: return 'o Chrome não imprimiu: ' + err.strip()[-200:]
    return ''


# ---------------------------------------------------------------- o que a revelação e a ampliação têm em comum
def lixo(arq):
    """arquivo velho vai para o Lixo do Mac (o mesmo da estante: $ARQ_LIXO no teste). Nunca apaga."""
    est = __import__('estante'); lx = est.lixeira(); alvo = os.path.join(lx, os.path.basename(arq))
    if os.path.exists(alvo): alvo = os.path.join(lx, time.strftime('%H.%M.%S ') + os.path.basename(arq))
    try: os.makedirs(lx, exist_ok=True); shutil.move(arq, alvo); return True
    except Exception: return bool(not os.environ.get('ARQ_LIXO') and est._finder(arq)) or not os.path.exists(arq)   # sem licença na pasta do Lixo: peço ao Finder


def tons(R, P, S, f):
    """as notas de tom de uma foto: a editada contra o negativo, as duas na prévia e sem corte (tons() de app.js)."""
    aj = f.get('aj') or {}; neg = P.Image.open(S.foto_de(f['slug'], 't', f['id']))
    ed = R.pronta(dict(f, orig='', aj={x: aj[x] for x in ('v', 'fx') if aj.get(x)}), P, S)[0]
    a, b = tom(P, neg), tom(P, ed)
    return {'dm': (b[0] + 1) / (a[0] + 1), 'ds': (b[1] + 1) / (a[1] + 1), 'v': R.VERSAO.get(aj.get('v') or R.ver_editor(f), 'orig')}


def prova(F, e, job, P, tmp, TN, W, H):
    """as folhas da prova de contato, em HTML: os quadros são o negativo (a prévia do original), pequenos, gravados em tmp."""
    R = sys.modules[type(F).__module__]; S = F.S
    fr = quadros(S, R, job)
    for k, p in enumerate(fr):
        if e.get('parar'): return []
        try:
            m = P.Image.open(S.foto_de(p['slug'], 't', p['id'])).convert('RGB'); m.thumbnail((QUADRO, QUADRO)); n = 'c%04d.jpg' % k
            m.save(os.path.join(tmp, n), 'JPEG', quality=78); p['src'] = pathlib.Path(os.path.join(tmp, n)).as_uri()
        except Exception: p['src'] = ''
    return contato(job, fr, TN, W, H)


def formato(job):
    L = job.get('livro') or {}; fonte = L.get('fonte') if L.get('fonte') in FONTES else 'cormorant'; fm = L.get('formato') if L.get('formato') in FORMATOS else 'a4p'
    return fonte, fm, FORMATOS[fm]


# ---------------------------------------------------------------- REVELAR: os dois PDFs
def revelar(F, e, job, dst, P, erros):
    """REVELAR pelo livro: <nome>.pdf (alta), <nome>_leve.pdf e _manifesto.json. A prova de contato fica dentro dos dois, nas últimas páginas.
    Devolve quantas fotos saíram; None se o Chrome não existe ou não imprimiu (aí revela.py faz o PDF simples, e o aviso vai no envelope)."""
    if not chrome(): erros.append(SEM_CHROME); return None
    R = sys.modules[type(F).__module__]; S = F.S; Image = P.Image
    fonte, fm, (W, H) = formato(job)
    tmp = tempfile.mkdtemp(prefix='.pdf_', dir=dst)
    uri = lambda n: pathlib.Path(os.path.join(tmp, n)).as_uri()
    try:
        fotos = job['fotos']; feitas = [0]; baixa = []; alta = {}; leve = {}; TN = {}

        def uma(k):
            if e.get('parar'): return
            f = fotos[k]
            if not f['orig']: baixa.append(f['pos'])
            im, _, icc = R.pronta(f, P, S); im = im.convert('RGB'); Rz = im.width / im.height; kw = {'icc_profile': icc} if icc else {}
            im.thumbnail((LONG, LONG), Image.LANCZOS); im.save(os.path.join(tmp, 'a%04d.jpg' % k), 'JPEG', quality=92, subsampling=0, **kw)
            im.thumbnail((LEVE, LEVE), Image.LANCZOS); im.save(os.path.join(tmp, 'l%04d.jpg' % k), 'JPEG', quality=72, **kw)
            alta[f['pid']] = (uri('a%04d.jpg' % k), Rz); leve[f['pid']] = (uri('l%04d.jpg' % k), Rz)
            try: TN[f['pid']] = tons(R, P, S, f)
            except Exception: pass
            with F.lock: feitas[0] += 1
            F._set(e, feitas=feitas[0])
        with ThreadPoolExecutor(3) as ex:
            for fu in as_completed([ex.submit(uma, k) for k in range(len(fotos))]):
                try: fu.result()
                except Exception as x: erros.append('página do PDF: ' + str(x)[:200])
        if e.get('parar'): return 0
        if baixa: erros.append('%d foto(s) do PDF sem original, ficaram em baixa: nº %s' % (len(baixa), ', '.join('%03d' % n for n in sorted(baixa))))
        if not alta: return 0
        F._set(e, fase='folha de contato'); cont = []
        try: cont = prova(F, e, job, P, tmp, TN, W, H)
        except Exception as x: erros.append('folha de contato: ' + str(x)[:200])
        if e.get('parar'): return 0
        css = css_livro(fonte, W, H); pdfs = {}
        for nome, fase, pg in (('alta', 'pdf', paginas(job, alta, W, H) + cont), ('leve', 'pdf leve', paginas(job, leve, W, H) + cont)):   # a prova de contato fecha o álbum
            F._set(e, fase=fase); partes = []
            for i in range(0, len(pg), LOTE):                              # álbum grande derruba o Chrome numa impressão só: vai em lotes e junta
                h = os.path.join(tmp, '%s%03d.html' % (nome, i)); q = os.path.join(tmp, '%s%03d.pdf' % (nome, i))
                with open(h, 'w', encoding='utf-8') as fh: fh.write(documento(job, css, pg[i:i + LOTE]))
                r = imprime(h, q, lambda: bool(e.get('parar')))
                if r and r != 'parado': r = imprime(h, q, lambda: bool(e.get('parar')))   # uma segunda tentativa
                if r == 'parado': return 0
                if r: erros.append('O livro não saiu (%s). Saiu o PDF simples.' % r); return None
                partes.append(q)
            pdfs[nome] = os.path.join(tmp, nome + '.pdf'); R.junta_pdf(partes, pdfs[nome])
        alto = os.path.join(dst, job['nome'] + '.pdf')
        os.replace(pdfs['alta'], alto); os.replace(pdfs['leve'], alto[:-4] + '_leve.pdf')
        velho = alto[:-4] + '_contato.pdf'                                # a folha separada do v3 antigo não existe mais: vai para o Lixo
        if os.path.isfile(velho) and not lixo(velho): erros.append('não consegui mandar o _contato.pdf antigo para o Lixo')
        caps = []
        for f in fotos:
            if f.get('cap') and f['cap'] not in caps: caps.append(f['cap'])
        with open(os.path.join(dst, '_manifesto.json'), 'w', encoding='utf-8') as fh:   # o que foi revelado
            json.dump({'album': job['album'], 'titulo': job['titulo'], 'ano': job['ano'], 'nome': job['nome'], 'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'capitulos': caps,
                       'livro': {'fonte': FONTES[fonte]['nome'], 'formato': fm, 'contato': len(cont)},
                       'fotos': [{'pid': f['pid'], 'pos': f['pos'], 'nota': f['nota'], 'cap': f['cap'], 'aj': f['aj']} for f in fotos],
                       'descartadas': [f['pid'] for f in job['desc']]}, fh, ensure_ascii=False, indent=1)
        F._set(e, saida=['PDF', 'PDF leve'])
        return feitas[0] if os.path.exists(alto) else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- AMPLIAR: as folhas de contato como imagem
RX_FOLHA = re.compile(re.escape(C.PRE) + r'_.+_contato_\d{2}\.jpg')


def folhas(F, e, job, dst, P, erros):
    """junto das fotos em alta, a prova de contato em JPG, uma por folha: <nome>_contato_01.jpg... Anota em _ampliado.json e no envelope."""
    if e.get('parar'): return
    if not chrome(): erros.append('Sem o Chrome nesta máquina: as folhas de contato não saíram.'); return
    R = sys.modules[type(F).__module__]; S = F.S
    _, _, (W, H) = formato(job); fonte = formato(job)[0]
    F._set(e, fase='folha de contato')
    tmp = tempfile.mkdtemp(prefix='.pdf_', dir=dst)
    try:
        TN = {}
        for f in job['fotos']:
            if e.get('parar'): return
            try: TN[f['pid']] = tons(R, P, S, f)
            except Exception: pass
        pg = prova(F, e, job, P, tmp, TN, W, H)
        if not pg or e.get('parar'): return
        h = os.path.join(tmp, 'contato.html'); pdf = os.path.join(tmp, 'contato.pdf')
        with open(h, 'w', encoding='utf-8') as fh: fh.write(documento(job, css_livro(fonte, W, H), pg))
        r = imprime(h, pdf, lambda: bool(e.get('parar')))
        if r == 'parado': return
        if r: erros.append('folha de contato: ' + r); return
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(pdf); nomes = []
        for i in range(len(doc)):
            n = '%s_contato_%02d.jpg' % (job['nome'], i + 1); t = os.path.join(tmp, n)
            doc[i].render(scale=300 / 72).to_pil().convert('RGB').save(t, 'JPEG', quality=90, dpi=(300, 300)); nomes.append(n)
        doc.close()
        for n in nomes: os.replace(os.path.join(tmp, n), os.path.join(dst, n))
        for n in sorted(os.listdir(dst)):                                 # folha que sobrou de uma prova mais longa: Lixo
            if RX_FOLHA.fullmatch(n) and n.startswith(job['nome'] + '_contato_') and n not in nomes: lixo(os.path.join(dst, n))
        a = os.path.join(dst, '_ampliado.json')
        try:
            with open(a, encoding='utf-8') as fh: M = json.load(fh)
            M['contato'] = nomes
            with open(a + '.tmp', 'w', encoding='utf-8') as fh: json.dump(M, fh, ensure_ascii=False, indent=1)
            os.replace(a + '.tmp', a)
        except Exception: pass
        F._set(e, saida=list(e.get('saida') or []) + ['%d folha%s de contato' % (len(nomes), '' if len(nomes) == 1 else 's')])
    except Exception as x: erros.append('folha de contato: ' + str(x)[:200])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- o Laboratório: um envelope por álbum fechado
def envelopes(S, R):
    """os álbuns fechados e o que cada um já tem na pasta do LABORATORIO."""
    E = S.le_estado(); flag = E.get('flag') or {}; out = []
    for i, B in (E.get('albuns') or {}).items():
        if not isinstance(B, dict) or not B.get('alb'): continue
        ano = str(B.get('ano') or ''); ano = ano if re.fullmatch(r'\d{4}', ano) else '0000'
        d = R.destino(S, C.PRE + '_%s_%s' % (ano, R.limpa(B.get('nome'))), i); nome = os.path.basename(d)
        try: ar = os.listdir(d)
        except OSError: ar = []
        q = lambda n: int(os.path.getmtime(os.path.join(d, n))) if n in ar else 0
        out.append({'album': i, 'titulo': str(B.get('nome') or 'Álbum'), 'ano': ano, 'nome': nome, 'existe': bool(ar),
                    'fotos': sum(1 for x in B.get('itens') or [] if isinstance(x, str) and flag.get(x) not in (0, 2)),
                    'pdf': q(nome + '.pdf'), 'leve': q(nome + '_leve.pdf'), 'jpg': sum(1 for n in ar if R.RX_ARQ.fullmatch(n)),
                    'contato': sum(1 for n in ar if RX_FOLHA.fullmatch(n)), 'ampliado': q('_ampliado.json')})
    out.sort(key=lambda b: (b['ano'], b['titulo'].lower()))
    return out


def todos(S, R, ano, tipo):
    """manda para a fila todos os álbuns fechados do ano, um envelope por álbum; a fila trabalha um por vez."""
    F = R.fila(S); env = []; fora = []
    for b in envelopes(S, R):
        if b['ano'] != ano: continue
        try: env.append(F.mandar(R.monta(S, b['album']), tipo))
        except Exception as x: fora.append({'album': b['album'], 'titulo': b['titulo'], 'msg': str(x)[:200]})
    return {'ok': 1, 'envelopes': env, 'fora': fora}


def get(h, S, R):   # GET /fila/lab
    R._manda(h, {'fila': R.fila(S).lista(), 'lab': R.lab(S), 'albuns': envelopes(S, R), 'chrome': bool(chrome())})


def post(h, S, R, seg, b):   # POST /revelar/todos {ano, tipo} · POST /revelar/pasta {album}
    if seg == ['revelar', 'pasta']:                                     # mostra a pasta do álbum no Finder
        x = next((x for x in envelopes(S, R) if x['album'] == str(b.get('album') or '')), None); d = x and os.path.join(R.lab(S), x['nome'])
        if not d or not os.path.isdir(d) or os.path.dirname(os.path.realpath(d)) != os.path.realpath(R.lab(S)): return R._manda(h, {'ok': 0}, 404)
        if not os.environ.get('ARQ_LAB'): subprocess.Popen(['open', d])
        return R._manda(h, {'ok': 1})
    ano = str(b.get('ano') or ''); tipo = b.get('tipo') or 'revelar'
    if not re.fullmatch(r'\d{4}', ano) or tipo not in R.TIPOS: return R._manda(h, {'erro': 'pedido', 'msg': 'Ano ou serviço inválido.'}, 400)
    R._manda(h, todos(S, R, ano, tipo))
