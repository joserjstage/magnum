"""Varre um álbum: lê fotos (JPG/HEIC/DNG/CR2), mede luz, nitidez, cor e horizonte,
agrupa as parecidas e gera folhas de contato para revisão visual.

uso: python scan.py <pasta_album> <slug>
saída: work/<slug>/scan.json, work/<slug>/sheet_XX.jpg
"""
import sys, os, json, re, math
from datetime import datetime
import numpy as np, cv2
from PIL import Image, ImageOps, ImageDraw, ImageFont, ExifTags
import pillow_heif, rawpy

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
EXT_IMG = {'.jpg', '.jpeg', '.heic', '.png', '.tif', '.tiff'}
EXT_RAW = {'.dng', '.cr2', '.nef', '.arw'}
ROOT = os.path.dirname(os.path.abspath(__file__))


def collect(album):
    """Uma entrada por foto. Se existe JPG e RAW com o mesmo nome, usa o JPG para análise
    e guarda o RAW. Se existe 'X-EDT', usa a edição do autor."""
    byk = {}
    for r, ds, fs in os.walk(album):
        ds[:] = [d for d in ds if not d.startswith('.')]
        for f in fs:
            if f.startswith('.'):
                continue
            stem, ext = os.path.splitext(f)
            ext = ext.lower()
            if ext not in EXT_IMG | EXT_RAW:
                continue
            edt = stem.upper().endswith('-EDT')
            base = re.sub(r'-EDT$', '', stem, flags=re.I)
            key = os.path.join(r, base)
            e = byk.setdefault(key, {})
            p = os.path.join(r, f)
            if ext in EXT_RAW:
                e['raw'] = p
            elif edt:
                e['edt'] = p
            else:
                e['img'] = p
    # RAW sozinho numa pasta (ex.: DNG/) casa com o JPG de mesmo nome em outra pasta do álbum
    by_stem = {}
    for key, e in byk.items():
        by_stem.setdefault(os.path.basename(key).lower(), []).append(key)
    for stem, keys in by_stem.items():
        raws = [k for k in keys if set(byk[k]) == {'raw'}]
        imgs = [k for k in keys if ('img' in byk[k] or 'edt' in byk[k]) and 'raw' not in byk[k]]
        if len(raws) == 1 and len(imgs) == 1:
            byk[imgs[0]]['raw'] = byk[raws[0]]['raw']; del byk[raws[0]]
    out = []
    for key, e in sorted(byk.items()):
        src = e.get('edt') or e.get('img') or e.get('raw')
        out.append({'key': os.path.relpath(key, album), 'src': src,
                    'raw': e.get('raw'), 'author_edit': 'edt' in e})
    return out


def load_small(path, long=1400):
    ext = os.path.splitext(path)[1].lower()
    if ext in EXT_RAW:
        with rawpy.imread(path) as r:
            im = None
            try:
                t = r.extract_thumb()
                if t.format == rawpy.ThumbFormat.JPEG:
                    import io
                    im = Image.open(io.BytesIO(t.data))
                else:
                    im = Image.fromarray(t.data)
                if max(im.size) < 1000:
                    im = None   # miniatura embutida pequena demais (M8): revela de verdade
            except Exception:
                im = None
            if im is None:
                im = Image.fromarray(r.postprocess(half_size=True, use_camera_wb=True))   # rawpy já aplica a orientação
            else:
                try:
                    o = Image.open(path).getexif().get(274, 1)
                    im = im.transpose({3: Image.ROTATE_180, 6: Image.ROTATE_270, 8: Image.ROTATE_90}[o]) if o in (3, 6, 8) else im
                except Exception:
                    pass
        full = None
    else:
        im = Image.open(path)
        full = im.size
        try:
            im.draft('RGB', (long, long))
        except Exception:
            pass
        im = ImageOps.exif_transpose(im)
    im = im.convert('RGB')
    im.thumbnail((long, long), Image.LANCZOS)
    return im


def exif_info(path):
    d = {}
    try:
        im = Image.open(path)
        ex = im.getexif()
        sub = ex.get_ifd(0x8769)
        dt = sub.get(36867) or ex.get(306)
        if dt:
            d['dt'] = datetime.strptime(str(dt)[:19], '%Y:%m:%d %H:%M:%S').isoformat()
        d['cam'] = str(ex.get(272) or '').strip()
        w, h = im.size
        o = ex.get(274, 1)
        d['size'] = [h, w] if o in (5, 6, 7, 8) else [w, h]
    except Exception:
        pass
    if 'dt' not in d:
        d['dt'] = datetime.fromtimestamp(os.path.getmtime(path)).isoformat()
    return d


def dhash(gray, n=16):
    s = cv2.resize(gray, (n + 1, n), interpolation=cv2.INTER_AREA)
    return (s[:, 1:] > s[:, :-1]).flatten()


def horizon(gray):
    """Ângulo dominante de linhas quase horizontais/verticais (graus; + = girar anti-horário)."""
    h, w = gray.shape
    e = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
    L = cv2.HoughLinesP(e, 1, np.pi / 720, threshold=80,
                        minLineLength=int(min(h, w) * 0.25), maxLineGap=8)
    if L is None:
        return None, 0
    angs, wts = [], []
    for x1, y1, x2, y2 in L.reshape(-1, 4):
        a = math.degrees(math.atan2(y2 - y1, x2 - x1))
        ln = math.hypot(x2 - x1, y2 - y1)
        a = (a + 90) % 180 - 90
        if abs(a) < 10:
            angs.append(a); wts.append(ln * 1.5)  # horizontais pesam mais
        elif abs(abs(a) - 90) < 6:
            angs.append(a - 90 if a > 0 else a + 90); wts.append(ln)
    if not angs:
        return None, 0
    angs, wts = np.array(angs), np.array(wts)
    hist, edges = np.histogram(angs, bins=80, range=(-10, 10), weights=wts)
    i = hist.argmax()
    sel = (angs >= edges[max(i - 1, 0)]) & (angs <= edges[min(i + 2, 80)])
    a = float(np.average(angs[sel], weights=wts[sel]))
    conf = float(wts[sel].sum() / (wts.sum() + 1e-6))
    return round(a, 2), round(conf, 2)


def metrics(im):
    a = np.asarray(im)
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(np.float32)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    L = lab[..., 0] / 2.55
    # nitidez: melhor bloco de uma grade 4x4 (o assunto pode estar em qualquer lugar)
    g = cv2.resize(gray, (1024, int(1024 * gray.shape[0] / gray.shape[1])))
    lap = cv2.Laplacian(g, cv2.CV_64F)
    hh, ww = lap.shape
    tiles = [lap[y:y + hh // 4, x:x + ww // 4].var()
             for y in range(0, hh - hh // 4 + 1, hh // 4) for x in range(0, ww - ww // 4 + 1, ww // 4)]
    sat = hsv[..., 1].astype(np.float32) / 255
    ang, conf = horizon(gray)
    return {
        'lum_mean': round(float(L.mean()), 1),
        'lum_p5': round(float(np.percentile(L, 5)), 1),
        'lum_p50': round(float(np.percentile(L, 50)), 1),
        'lum_p95': round(float(np.percentile(L, 95)), 1),
        'clip_hi': round(float((gray > 250).mean() * 100), 2),
        'clip_lo': round(float((gray < 5).mean() * 100), 2),
        'sharp': round(float(np.percentile(tiles, 90)), 1),
        'sat': round(float(sat.mean()), 3),
        'bw': bool(sat.mean() < 0.04),
        'warm': round(float((lab[..., 2] - 128).mean()), 1),   # + amarelo / - azul
        'tint': round(float((lab[..., 1] - 128).mean()), 1),   # + magenta / - verde
        'horizon': ang, 'horizon_conf': conf,
    }, gray


def group(items, gap_s=8, ham=0.22):
    """Mesmo grupo: tiradas em sequência (gap curto) e visualmente parecidas."""
    gid, last = 0, None
    for it in items:
        if last is not None:
            dt = abs((datetime.fromisoformat(it['dt']) - datetime.fromisoformat(last['dt'])).total_seconds())
            d = np.mean(np.array(it['_h']) != np.array(last['_h']))
            if not ((dt <= gap_s and d < 0.38) or d < ham):
                gid += 1
        it['group'] = gid
        last = it


def sheets(items, outdir, cols=6, tw=320):
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    except Exception:
        font = ImageFont.load_default()
    per = cols * 5
    for s in range(0, len(items), per):
        chunk = items[s:s + per]
        rows = math.ceil(len(chunk) / cols)
        th = tw + 40
        sheet = Image.new('RGB', (cols * tw, rows * th), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for i, it in enumerate(chunk):
            im = Image.open(it['_thumb'])
            im.thumbnail((tw - 8, tw - 8))
            x, y = (i % cols) * tw, (i // cols) * th
            sheet.paste(im, (x + (tw - im.width) // 2, y + 4 + (tw - 8 - im.height) // 2))
            hz = it['horizon']
            lbl = f"#{it['i']} g{it['group']} L{it['lum_p50']:.0f} S{it['sharp']:.0f}"
            lbl2 = (f"hz {hz:+.1f} ({it['horizon_conf']:.1f})" if hz is not None else 'hz -') + \
                   (' EDT' if it['author_edit'] else '')
            d.text((x + 6, y + tw), lbl, fill=(230, 230, 230), font=font)
            d.text((x + 6, y + tw + 18), lbl2, fill=(160, 160, 160), font=font)
        sheet.save(os.path.join(outdir, f'sheet_{s // per:02d}.jpg'), quality=85)


def main(album, slug):
    out = os.path.join(ROOT, 'work', slug)
    th = os.path.join(out, 'thumbs')
    os.makedirs(th, exist_ok=True)
    items = collect(album)
    for n, it in enumerate(items):
        try:
            im = load_small(it['src'])
        except Exception as e:
            print('erro', it['src'], e); it['error'] = str(e); continue
        it.update(exif_info(it['src']))
        m, gray = metrics(im)
        it.update(m)
        it['_h'] = dhash(gray).tolist()
        tp = os.path.join(th, f'{n:04d}.jpg')
        im.save(tp, quality=85)
        it['_thumb'] = tp
        if n % 50 == 0:
            print(f'{n}/{len(items)}', flush=True)
    items = [i for i in items if 'error' not in i]
    items.sort(key=lambda i: (i['dt'], i['key']))
    for k, it in enumerate(items):
        it['i'] = k
    group(items)
    sheets(items, out)
    for it in items:
        it.pop('_h', None)
    json.dump({'album': album, 'slug': slug, 'items': items}, open(os.path.join(out, 'scan.json'), 'w'),
              ensure_ascii=False, indent=1)
    lum = np.array([i['lum_p50'] for i in items])
    print(f"{len(items)} fotos, {items[-1]['group'] + 1} grupos | luz mediana {np.median(lum):.0f}/100 | "
          f"P&B {sum(i['bw'] for i in items)} | edições do autor {sum(i['author_edit'] for i in items)}")


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
