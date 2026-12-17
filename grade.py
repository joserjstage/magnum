"""Duas edições por foto, na linha do José (escuro, contraste, sombra fechada):
  c/ = minha cor   (balanço de branco parcial, pontos de preto/branco, curva S suave, sem clarear o meio)
  b/ = meu P&B     (mistura com filtro avermelhado, contraste alto, preto profundo, um pouco abaixo)
Aplica por cima do ajuste de horizonte, quando houver. Só miniaturas da prévia.

uso: python grade.py <pasta_previa> [slug ...]
"""
import sys, os, json, glob
import numpy as np, cv2
from PIL import Image


def s_curve(x, k):
    # x em 0..1; k>0 aumenta contraste mantendo 0 e 1 fixos
    return np.clip(0.5 + (x - 0.5) * (1 + k) - k * 4 * (x - 0.5) ** 3, 0, 1)


def levels(x, lo, hi):
    return np.clip((x - lo) / max(hi - lo, 1e-3), 0, 1)


def grade_color(rgb):
    a = rgb.astype(np.float32) / 255
    lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    # balanço de branco parcial: tira metade da dominante média dos meios-tons
    # só pixels quase neutros servem de referência (cor dominante da cena, tipo madeira vermelha, não é dominante de luz)
    mid = (L > 20) & (L < 85) & (np.hypot(A, B) < 14)
    if mid.sum() > max(500, 0.03 * L.size):
        da, db = np.median(A[mid]), np.median(B[mid])
        A -= np.clip(0.5 * da, -4, 4); B -= np.clip(0.5 * db, -4, 4)
    lab = np.dstack([L, A, B])
    a = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB), 0, 1)
    # pontos de preto/branco pela luminância, sem mexer no meio
    y = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    lo, hi = np.percentile(y, 0.4), np.percentile(y, 99.7)
    med0 = np.median(y)
    a = levels(a, lo * 0.9, max(hi, 0.85))
    a = s_curve(a, 0.18)
    # não clarear: se a mediana subiu, devolve com gama
    y2 = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    med1 = np.median(y2)
    if med1 > med0 * 1.04 and med1 > 0.02:
        g = np.log(max(med0 * 1.02, 1e-3)) / np.log(med1)
        a = np.power(a, g)
    return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


def grade_bw(rgb):
    a = rgb.astype(np.float32) / 255
    y = a @ np.array([0.58, 0.38, 0.04], np.float32)          # filtro vermelho
    lo, hi = np.percentile(y, 1.0), np.percentile(y, 99.5)
    y = levels(y, lo, max(hi, 0.8))
    y = s_curve(y, 0.45)
    y = np.power(y, 1.28)                                      # um pouco abaixo, sombra fecha
    # microcontraste leve (clarity) para dar corpo ao grão
    blur = cv2.GaussianBlur(y, (0, 0), 12)
    y = np.clip(y + 0.25 * (y - blur), 0, 1)
    return (y * 255 + .5).astype(np.uint8)


# ---------- rostos: clarear só o rosto (dodge de laboratório), o resto continua escuro ----------
ROSTOS = {}   # slug -> {web: [[x, y, w, h], ...]} em fração; vem de work/rostos/<slug>.json


def rostos_de(slug, web):
    if slug not in ROSTOS:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'rostos', slug + '.json')
        ROSTOS[slug] = json.load(open(f)) if os.path.exists(f) else {}
    return ROSTOS[slug].get(web, [])


def _lum(a):
    return a if a.ndim == 2 else a @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def proteger_rostos(orig, out, boxes, ganho=1.06):
    """orig: RGB uint8 original; out: resultado (RGB ou L, uint8). Para cada rosto que escureceu,
    clareia uma elipse suave em volta dele até voltar à luz do original (+6%). Fora dela, nada muda."""
    if not boxes:
        return out
    H, W = out.shape[:2]
    o = _lum(orig.astype(np.float32) / 255); r = out.astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for x, y, w, h in boxes:
        if w * h < 0.0015:        # rosto minúsculo: não mexe
            continue
        cx, cy = (x + w / 2) * W, (y + h / 2) * H
        rx, ry = w * W * 0.5, h * H * 0.5
        inner = ((xx - cx) / max(rx, 1)) ** 2 + ((yy - cy) / max(ry, 1)) ** 2 <= 1
        if inner.sum() < 20:
            continue
        antes, depois = float(np.mean(o[inner])), float(np.mean(_lum(r)[inner]))
        alvo = min(antes * ganho, 0.85)
        if depois >= alvo * 0.98 or depois <= 0.005:
            continue
        g = np.log(alvo) / np.log(max(depois, 1e-3))          # gama que leva o rosto de volta
        claro = np.power(np.clip(r, 1e-4, 1), g)
        # máscara: elipse 1,7x o rosto (cabelo, testa, queixo), borda bem difusa
        d = np.sqrt(((xx - cx) / (rx * 1.7)) ** 2 + ((yy - cy) / (ry * 1.7)) ** 2)
        m = np.clip(1.6 - d * 1.2, 0, 1); m = m * m * (3 - 2 * m)
        if r.ndim == 3: m = m[..., None]
        r = r * (1 - m) + claro * m
    return (np.clip(r, 0, 1) * 255 + .5).astype(np.uint8)


def run(root, slugs=None):
    for f in sorted(glob.glob(os.path.join(root, '*', 'album.json'))):
        a = json.load(open(f)); d = os.path.dirname(f)
        if slugs and a['slug'] not in slugs:
            continue
        os.makedirs(os.path.join(d, 'c'), exist_ok=True); os.makedirs(os.path.join(d, 'b'), exist_ok=True)
        for p in a['photos']:
            if ONLY_ED and not p.get('ed'):
                continue
            # sempre a partir da miniatura sem geometria: giro, horizonte e corte são aplicados na tela (app)
            src = os.path.join(d, p['web'])
            name = os.path.basename(p['web'])
            rgb = np.asarray(Image.open(src).convert('RGB'))
            rs = rostos_de(a['slug'], p['web'])
            Image.fromarray(proteger_rostos(rgb, grade_color(rgb), rs)).save(os.path.join(d, 'c', name), quality=82)
            Image.fromarray(proteger_rostos(rgb, grade_bw(rgb), rs), 'L').save(os.path.join(d, 'b', name), quality=82)
            p['cor'] = f'c/{name}'; p['pb'] = f'b/{name}'
        json.dump(a, open(f, 'w'), ensure_ascii=False)
        print('ok', a['slug'], len(a['photos']), flush=True)


ONLY_ED = False
if __name__ == '__main__':
    args = sys.argv[1:]
    if '--so-ed' in args:
        ONLY_ED = True; args.remove('--so-ed')
    run(args[0], args[1:] or None)
