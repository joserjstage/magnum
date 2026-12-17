"""Exportação final em alta. Refaz cada foto do álbum a partir do ORIGINAL, em resolução cheia,
com a mesma edição do app: minha cor / meu P&B (com rosto protegido), giro, horizonte, corte e knobs.
Nome: J.R.J_ANO_NNN_ASSUNTO_PPP.jpg (PPP = posição no álbum). Grava em J.R.J_FOTO/LABORATORIO/<nome do álbum>/.
Nunca altera o original. Copia o EXIF do original (com orientação zerada, porque a foto já sai girada).

Manifesto (vem do app): {"albuns": [{"nome": "J.R.J_2017_004_ASIA_INLE_A_AGUA", "slug": "ASIA",
  "fotos": [{"web": "...", "slug": "pasta de origem, só nos atalhos", "pos": 1, "v": "cor|pb|orig", "aj": {rot, ang, crop, fx}}]}]}
"""
import os, re, sys, json, math
import pastas
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import grade, hires


def _orig_full(p):
    im = hires.abrir_cheio(p['orig'])
    rw = p['w'] / p['h']; W, H = im.size          # mesmo enquadramento da prévia (miniatura do RAW pode diferir)
    if abs(W / H - rw) / rw > 0.01:
        if W / H > rw: nw = round(H * rw); im = im.crop(((W - nw) // 2, 0, (W - nw) // 2 + nw, H))
        else: nh = round(W / rw); im = im.crop((0, (H - nh) // 2, W, (H - nh) // 2 + nh))
    return im


def _edicao(slug, p, rgb, v):
    k = max(rgb.shape[:2]) / max(p['w'], p['h'])
    rs = grade.rostos_de(slug, p['web'])
    if v == 'cor': return grade.proteger_rostos(rgb, grade.grade_color(rgb), rs)
    if v == 'pb':
        y = grade.proteger_rostos(rgb, hires.grade_bw_k(rgb, k), rs)
        return np.repeat(y[..., None], 3, axis=2) if y.ndim == 2 else y
    return rgb


AJF = {'sem': (.3, .59, .11), 'amarelo': (.42, .5, .08), 'laranja': (.52, .42, .06), 'vermelho': (.64, .33, .03), 'verde': (.24, .66, .1)}


def _num(fx, k, pad=0.0):
    try: return float(fx.get(k, pad))
    except (TypeError, ValueError): return pad


def _lut(fx):
    """a mesma tabela de 256 tons de ajLut() em ajuste.js: efeito > 1, luz, sombras, altas, curva, contraste."""
    e, l, c, s, h = _num(fx, 'e', 1), _num(fx, 'l'), _num(fx, 'c'), _num(fx, 's'), _num(fx, 'a')
    p = fx.get('p') or [0, 0, 0]
    a = np.arange(256, dtype=np.float64) / 255
    if e > 1: a = (a - .5) * (1 + (e - 1) * .7) + .5; a = a * (1 - (e - 1) * .38)
    a = np.clip(a, 0, 1)
    if l: a = a ** (1 / 2 ** (l * .6))
    if s: a = a + s * 60 / 255 * 2.2 * (1 - a) ** 2.2 * a
    if h: a = a + h * 50 / 255 * 2.2 * a ** 2.2 * (1 - a)
    v = a * 255; bump = lambda c0: np.exp(-((v - c0) ** 2) / (2 * 34 * 34))
    a = a + (float(p[0]) * bump(64) + float(p[1]) * bump(128) + float(p[2]) * bump(192)) / 255
    if c: a = (np.clip(a, 0, 1) - .5) * (1 + c * .5) + .5
    return np.clip(a * 255, 0, 255).astype(np.float32)


def _fx(orig, ed, fx, v, k=1.0):
    """mesma conta do painel de ajuste (ajuste.js, ajPixels): filtro, tons, temperatura, efeito < 1, grão.
    k = resolução cheia / prévia: o grão sai do mesmo tamanho que na tela."""
    if not fx or v == 'orig': return ed
    o = orig.astype(np.float32); a = ed.astype(np.float32)
    F = AJF.get(fx.get('f')) if v == 'pb' else None
    if F and fx.get('f') != 'sem':
        N = AJF['sem']; d = o[..., 0] * (F[0] - N[0]) + o[..., 1] * (F[1] - N[1]) + o[..., 2] * (F[2] - N[2])
        a = a + d[..., None]
    L = _lut(fx); a = L[np.clip(a, 0, 255).astype(np.uint8)]
    t = _num(fx, 't') if v != 'pb' else 0
    if t: a[..., 0] *= 1 + t * .06; a[..., 2] *= 1 - t * .06
    e = _num(fx, 'e', 1)
    if e < 1: a = o * (1 - e) + a * e
    g = _num(fx, 'g') * 22
    if g:
        H, W = a.shape[:2]; h0, w0 = max(1, round(H / k)), max(1, round(W / k))
        rng = np.random.default_rng(7); z = ((rng.random((h0, w0)) - .5) * 2.4).astype(np.float32)
        if (h0, w0) != (H, W): z = np.asarray(Image.fromarray(z, mode='F').resize((W, H), Image.BILINEAR))
        y = a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11
        a = a + (z * g * (1 - np.abs(y - 128) / 160))[..., None]
    return (np.clip(a, 0, 255) + .5).astype(np.uint8)


def _geometria(im, p, aj):
    """reproduz geo() do app: giro 90, endireitar (recorte mínimo que cobre), corte em proporção, posição."""
    aj = aj or {}; rot = int(aj.get('rot') or 0) % 360; ang = float(aj.get('ang') or 0)
    if rot == 90: im = im.transpose(Image.ROTATE_270)
    elif rot == 180: im = im.transpose(Image.ROTATE_180)
    elif rot == 270: im = im.transpose(Image.ROTATE_90)
    W1p, H1p = (p['h'], p['w']) if rot % 180 else (p['w'], p['h'])   # medidas da prévia, como no app
    F = im.size[0] / W1p                                               # prévia -> resolução cheia
    if ang: im = im.rotate(ang, resample=Image.BICUBIC, expand=False)  # PIL anti-horário = CSS rotate(-ang)
    th = abs(ang) * math.pi / 180; lo, hi = min(W1p, H1p), max(W1p, H1p)
    s = lo / (lo * math.cos(th) + hi * math.sin(th)) if th else 1
    Ws, Hs = W1p * s, H1p * s; c = aj.get('crop') or {}
    R = 1 if c.get('ratio') == '1:1' else (H1p / W1p if c.get('ratio') == 'rot' else W1p / H1p)
    if R > Ws / Hs: cw, ch = Ws, Ws / R
    else: ch, cw = Hs, Hs * R
    sc = min(1, max(.3, c.get('scale') or 1)); cw *= sc; ch *= sc
    ox = ((c.get('cx', .5) if c.get('cx') is not None else .5) - .5) * (Ws - cw)
    oy = ((c.get('cy', .5) if c.get('cy') is not None else .5) - .5) * (Hs - ch)
    X, Y = im.size[0] / 2 + ox * F, im.size[1] / 2 + oy * F
    box = (round(X - cw * F / 2), round(Y - ch * F / 2), round(X + cw * F / 2), round(Y + ch * F / 2))
    return im.crop(box)


PP_COR = (246, 244, 239)   # papel quente, quase branco


def passe_partout(im, m=0.06, base=1.25):
    """Margem leve em volta da foto: 6% do lado maior, um pouco mais embaixo, como no passe-partout de quadro."""
    im = im.convert('RGB'); w, h = im.size; b = round(max(w, h) * m); bb = round(b * base)
    c = Image.new('RGB', (w + 2 * b, h + b + bb), PP_COR); c.paste(im, (b, b)); return c


def uma(root, slug, f, destino, nome):
    slug = f.get('slug') or slug                  # foto que é atalho (meu álbum, junção) diz de que pasta veio
    p = hires.album(root, slug).get(os.path.basename(f['web']))
    if not p or not p.get('orig') or not os.path.exists(p['orig']):
        return f"faltou o original: nº {f.get('n', '?')}"
    arq = f.get('arq')                            # ampliação de uma foto só: o arquivo leva o nome que o José deu
    if arq and not re.fullmatch(r'[\w.+-]{1,120}', arq): return 'nome de arquivo inválido'
    out = os.path.join(destino, f"{arq}.jpg" if arq else f"{nome}_{int(f['pos']):03d}.jpg")
    src = _orig_full(p); rgb = np.asarray(src.convert('RGB'))
    v = f.get('v') or 'cor'; ed = _edicao(slug, p, rgb, v)
    ed = _fx(rgb, ed, (f.get('aj') or {}).get('fx'), v, max(rgb.shape[:2]) / max(p['w'], p['h']))
    im = _geometria(Image.fromarray(ed), p, f.get('aj'))
    if f.get('pp'): im = passe_partout(im)
    exif = None
    try:
        ex = Image.open(p['orig']).getexif(); ex[0x0112] = 1; exif = ex.tobytes()
    except Exception: pass
    tmp = out + '.tmp.jpg'
    im.save(tmp, quality=95, subsampling=0, dpi=(300, 300), **({'exif': exif} if exif else {})); os.replace(tmp, out)
    return None


def exportar(root, man, so_plano=False, log=print):
    res = []
    for a in man['albuns']:
        destino = os.path.join(pastas.lab(root), a['nome']); n = len(a['fotos'])
        res.append({'nome': a['nome'], 'destino': destino, 'fotos': n, 'ja_existe': os.path.isdir(destino)})
        if so_plano: continue
        os.makedirs(destino, exist_ok=True)
        with ThreadPoolExecutor(3) as ex:
            erros = [e for e in ex.map(lambda f: uma(root, a['slug'], f, destino, a['nome']), a['fotos']) if e]
        json.dump(a, open(os.path.join(destino, '_manifesto.json'), 'w'), ensure_ascii=False, indent=1)
        res[-1]['erros'] = erros; log(a['nome'], n, 'fotos', len(erros), 'erros')
    return res


if __name__ == '__main__':
    root, mf = sys.argv[1], sys.argv[2]
    print(json.dumps(exportar(root, json.load(open(mf)), '--plano' in sys.argv), ensure_ascii=False, indent=1))
