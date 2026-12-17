"""Folha de contato do álbum, composta: as fotos vão em tiras de filme, uma tira por rolo de origem
(a pasta do original). Álbum com fotos de vários filmes sai numa folha só, com tiras de filmes diferentes juntas.
Usa as prévias da versão escolhida (minha cor, meu P&B ou original). Nunca toca o original.
Saída: <destino>/<nome>_contato.pdf (A4 paisagem, 300 dpi).
"""
import os, sys, json
from PIL import Image, ImageDraw, ImageFont
import hires

W, H, M = 3508, 2480, 150                  # A4 paisagem a 300 dpi, margem
POR_TIRA = 6                               # quadros por tira; as tiras por folha saem da altura
PASTA_V = {'cor': 'c', 'pb': 'b', 'orig': 't'}
try:
    F_T = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 42)
    F_P = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 30)
    F_N = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 24)
except Exception:
    F_T = F_P = F_N = ImageFont.load_default()


def _rolos(root, a):
    """[(nome do rolo, [(pos, nº, caminho da prévia)])] na ordem em que o rolo aparece no álbum."""
    ordem, por = [], {}
    for f in sorted(a['fotos'], key=lambda f: int(f['pos'])):
        slug = f.get('slug') or a['slug']
        p = hires.album(root, slug).get(os.path.basename(f['web']))
        if not p: continue
        prev = os.path.join(root, 'previa', slug, PASTA_V.get(f.get('v') or 'cor', 'c'), os.path.basename(f['web']))
        if not os.path.exists(prev): prev = os.path.join(root, 'previa', slug, f['web'])
        if f.get('prev') and os.path.exists(f['prev']): prev = f['prev']   # a foto já editada (v3)
        if not os.path.exists(prev): continue
        rolo = os.path.basename(os.path.dirname(p.get('orig') or '')) or slug
        if rolo not in por: por[rolo] = []; ordem.append(rolo)
        por[rolo].append((int(f['pos']), f.get('n') or p.get('n') or '', prev))
    return [(r, por[r]) for r in ordem]


def _tiras(rolos):
    for r, fs in rolos:
        for i in range(0, len(fs), POR_TIRA):
            yield (r if i == 0 else r + ' · cont.'), fs[i:i + POR_TIRA]


def folha(root, a, destino):
    tiras = list(_tiras(_rolos(root, a)))
    if not tiras: return None
    gap = 26; qw = (W - 2 * M - gap * (POR_TIRA - 1)) // POR_TIRA; qh = qw * 2 // 3   # quadro 3:2 ocupando a tira toda
    fh = qh + 84; th = fh + 62; por_pg = max(1, (H - 2 * M - 60) // th)
    np_ = (len(tiras) + por_pg - 1) // por_pg; pags = []
    for k in range(np_):
        pg = Image.new('RGB', (W, H), (238, 233, 222)); d = ImageDraw.Draw(pg)
        d.text((M, M - 70), f"{__import__('conf').NOME} · folha de contato · {a.get('titulo') or a['nome']}", font=F_T, fill=(33, 27, 18))
        d.text((W - M, M - 62), f"{k + 1}/{np_}", font=F_P, fill=(110, 102, 88), anchor='ra')
        for j, (rolo, fs) in enumerate(tiras[k * por_pg:(k + 1) * por_pg]):
            y = M + 10 + j * th
            d.text((M, y), rolo, font=F_P, fill=(110, 102, 88))
            ty = y + 44; d.rectangle((M - 20, ty, W - M + 20, ty + fh), fill=(18, 16, 14))
            for x in range(M, W - M, 46):  # perfurações
                d.rounded_rectangle((x, ty + 10, x + 22, ty + 26), 3, fill=(238, 233, 222))
                d.rounded_rectangle((x, ty + fh - 26, x + 22, ty + fh - 10), 3, fill=(238, 233, 222))
            for i, (pos, n, prev) in enumerate(fs):
                x = M + i * (qw + gap); qy = ty + (fh - qh) // 2
                try:
                    im = Image.open(prev).convert('RGB'); im.thumbnail((qw, qh), Image.LANCZOS)
                    pg.paste(im, (x + (qw - im.width) // 2, qy + (qh - im.height) // 2))
                except Exception: pass
                d.text((x + 4, ty + fh - 34), f"{pos:02d}", font=F_N, fill=(232, 100, 27))
                if n != '': d.text((x + qw - 4, ty + fh - 34), str(n), font=F_N, fill=(200, 192, 176), anchor='ra')
        pags.append(pg)
    out = os.path.join(destino, f"{a['nome']}_contato.pdf"); tmp = out + '.tmp.pdf'
    pags[0].save(tmp, 'PDF', resolution=300, save_all=True, append_images=pags[1:]); os.replace(tmp, out)
    return out


if __name__ == '__main__':
    root, mf, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    print(folha(root, json.load(open(mf)), dst))
