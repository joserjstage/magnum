"""Fotos em alta para o PDF: refaz cada foto a partir do original (JPEG ou DNG), com a mesma edição
da prévia (minha cor / meu P&B), em LONG px no lado maior. Giro, horizonte e corte continuam no HTML,
em porcentagem, então valem em qualquer resolução. Cache em previa/<slug>/hi/<c|b|t>/<nome>.
Nunca altera o original.
"""
import os, io, json, re, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageOps
import grade

LONG = 3600          # A4 paisagem a ~300 dpi
_ALB = {}
_TRAVAS = {}; _TL = threading.Lock()   # uma trava por arquivo de saída: o segundo pedido espera o primeiro e usa o mesmo arquivo


def _trava(out):
    with _TL: return _TRAVAS.setdefault(out, threading.Lock())


def album(root, slug):
    if not slug or slug.startswith('.') or '/' in slug or '\\' in slug or '\0' in slug: raise ValueError('slug inválido')   # o slug vem do pedido: nunca sai de previa/
    f = os.path.join(root, 'previa', slug, 'album.json')
    m = os.path.getmtime(f)
    if slug not in _ALB or _ALB[slug][0] != m:
        a = json.load(open(f)); _ALB[slug] = (m, {os.path.basename(p['web']): p for p in a['photos']})
    return _ALB[slug][1]


def abrir(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.dng', '.cr2', '.cr3', '.nef', '.arw', '.raf', '.rw2', '.orf'):
        import rawpy
        with rawpy.imread(path) as r:
            return Image.fromarray(r.postprocess(use_camera_wb=True, output_bps=8))   # rawpy aplica a orientação
    if ext in ('.heic', '.heif'):
        import pillow_heif; pillow_heif.register_heif_opener()
    im = Image.open(path)
    try: im.draft('RGB', (LONG, LONG))
    except Exception: pass
    return ImageOps.exif_transpose(im).convert('RGB')


def abrir_cheio(path):
    """original em resolução cheia (sem o atalho de draft), para a exportação final."""
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.dng', '.cr2', '.cr3', '.nef', '.arw', '.raf', '.rw2', '.orf'):
        import rawpy
        with rawpy.imread(path) as r:
            return Image.fromarray(r.postprocess(use_camera_wb=True, output_bps=8))
    if ext in ('.heic', '.heif'):
        import pillow_heif; pillow_heif.register_heif_opener()
    return ImageOps.exif_transpose(Image.open(path)).convert('RGB')


def gerar(root, slug, v, nome):
    """devolve o caminho relativo (a partir de root) da foto em alta, ou None se não der."""
    out = os.path.join(root, 'previa', slug, 'hi', v, nome)
    if os.path.exists(out):
        return out
    with _trava(out):
        if os.path.exists(out):
            return out
        return _faz(root, slug, v, nome, out)


def _faz(root, slug, v, nome, out):
    p = album(root, slug).get(nome)
    if not p or not p.get('orig') or not os.path.exists(p['orig']):
        return None
    im = abrir(p['orig'])
    # mesmo enquadramento da miniatura: se a proporção não bater (miniatura embutida do RAW), corta ao centro
    rw = p['w'] / p['h']; W, H = im.size
    if abs(W / H - rw) / rw > 0.01:
        if W / H > rw: nw = round(H * rw); im = im.crop(((W - nw) // 2, 0, (W - nw) // 2 + nw, H))
        else: nh = round(W / rw); im = im.crop((0, (H - nh) // 2, W, (H - nh) // 2 + nh))
    im.thumbnail((LONG, LONG), Image.LANCZOS)
    rgb = np.asarray(im)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    k = max(im.size) / max(p['w'], p['h'])           # escala em relação à prévia (blur do P&B acompanha)
    rs = grade.rostos_de(slug, p['web'])
    if v == 'c':
        res = Image.fromarray(grade.proteger_rostos(rgb, grade.grade_color(rgb), rs))
    elif v == 'b':
        res = Image.fromarray(grade.proteger_rostos(rgb, grade_bw_k(rgb, k), rs), 'L')
    else:
        res = im
    tmp = f'{out}.{os.getpid()}.{threading.get_ident()}.tmp.jpg'; res.save(tmp, quality=93, subsampling=0, dpi=(300, 300)); os.replace(tmp, out)
    return out


def grade_bw_k(rgb, k):
    import cv2
    a = rgb.astype(np.float32) / 255
    y = a @ np.array([0.58, 0.38, 0.04], np.float32)
    lo, hi = np.percentile(y, 1.0), np.percentile(y, 99.5)
    y = grade.levels(y, lo, max(hi, 0.8)); y = grade.s_curve(y, 0.45); y = np.power(y, 1.28)
    blur = cv2.GaussianBlur(y, (0, 0), 12 * k)
    y = np.clip(y + 0.25 * (y - blur), 0, 1)
    return (y * 255 + .5).astype(np.uint8)


RX = re.compile(r'src="(?:https?://[^"/]+)?/previa/([^"/]+)/([cbt])/([^"/?]+)"')


def trocar(root, html):
    """troca as miniaturas do HTML do PDF pelas fotos em alta. devolve (html, n_alta, faltaram[])."""
    alvos = sorted(set(RX.findall(html)))
    def um(x):
        slug, v, nome = x
        try: return x, gerar(root, slug, v, nome)
        except Exception as e: return x, None
    with ThreadPoolExecutor(3) as ex:
        res = dict(ex.map(um, alvos))
    falta = [f'{s}/{n}' for (s, v, n), r in res.items() if not r]
    def sub(m):
        r = res.get((m[1], m[2], m[3]))
        return f'src="/previa/{m[1]}/hi/{m[2]}/{m[3]}"' if r else m[0]
    return RX.sub(sub, html), len(alvos) - len(falta), falta
