#!/usr/bin/env python3
"""Magnum · importar: lê a pasta de fotos da configuração e monta as prévias que o app mostra.

Cada pasta que tem fotos dentro vira uma pasta no app, com o nome dela. O ano vem do caminho (uma pasta 2026/
no meio) ou, sem isso, da data da primeira foto. Para cada foto saem três prévias de 1100 px:
  t/  a foto como saiu da câmera     c/  cor editada     b/  preto e branco
Os originais só são lidos, nunca alterados. Rodar de novo só acrescenta o que é novo: foto que já tem prévia
fica como está, e o número dela no app não muda.

Uso:  python importar.py              (a pasta de fotos de config.json)
      python importar.py <pasta>      (outra pasta, só desta vez)
Grava em <dados>/sistema/previa/: uma pasta por pasta de fotos (album.json, t/, c/, b/) e o índice data.js.
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, 'app')]
import conf

EXT = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.heic', '.heif', '.dng', '.cr2', '.cr3', '.nef', '.arw', '.raf', '.rw2', '.orf')
RAW = ('.dng', '.cr2', '.cr3', '.nef', '.arw', '.raf', '.rw2', '.orf')
LADO = 1100


def le_json(p, pad):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except Exception:
        return pad


def grava_json(p, d, js=False):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(('window.DATA=' if js else '') + json.dumps(d, ensure_ascii=False, separators=(',', ':') if js else None, indent=None if js else 1) + (';' if js else ''))
    os.replace(tmp, p)


def slug_de(rel, usados):
    s = re.sub(r'[^\w.-]+', '_', rel.replace(os.sep, '__')).strip('_.') or 'pasta'
    if re.match(r'^[JTM]_', s): s = 'p_' + s            # J_, T_ e M_ são nomes reservados do catálogo
    base, n = s, 2
    while s in usados: s = '%s_%d' % (base, n); n += 1
    usados.add(s); return s


def pastas_de(raiz, previa_dir):
    """as pastas que têm fotos, com as fotos de cada uma; pastas e arquivos ocultos ficam de fora."""
    # Compare por identidade no disco (aliases por symlink e maiúsculas no Mac).
    # Ignore só as saídas, pois há instalações com originais dentro de <dados>.
    dados = os.path.dirname(os.path.dirname(os.path.abspath(previa_dir)))
    saidas = (previa_dir, os.path.join(dados, 'LABORATORIO'))
    def identidade(path):
        st = os.stat(path)
        return st.st_dev, st.st_ino

    excluidas = {identidade(p) for p in saidas if os.path.isdir(p)}
    atual = os.path.realpath(raiz)
    while True:
        if identidade(atual) in excluidas:
            raise SystemExit('Escolha uma pasta de fotos fora das prévias e do LABORATORIO.')
        pai = os.path.dirname(atual)
        if pai == atual: break
        atual = pai

    out = []
    for d, subs, arqs in os.walk(raiz):
        if identidade(d) in excluidas:
            subs.clear()
            continue
        subs[:] = sorted(x for x in subs if not x.startswith('.'))
        fs = sorted(a for a in arqs if not a.startswith('.') and os.path.splitext(a)[1].lower() in EXT)
        if fs: out.append((d, fs))
    return out


def data_de(path, im=None):
    try:
        ex = (im or __import__('PIL.Image', fromlist=['Image']).open(path)).getexif()
        dt = ex.get_ifd(0x8769).get(36867) or ex.get(306)
        if dt: return datetime.strptime(str(dt)[:19], '%Y:%m:%d %H:%M:%S').isoformat()
    except Exception:
        pass
    return datetime.fromtimestamp(os.path.getmtime(path)).isoformat(timespec='seconds')


def previa(path, dest, fid):
    """as três prévias de uma foto. Devolve (largura, altura, é P&B) ou None se não deu para ler."""
    import numpy as np
    from PIL import Image
    import grade, hires
    try:
        im = hires.abrir(path); im.thumbnail((LADO, LADO))
    except ImportError as e:
        print('  sem suporte para %s (%s): instale rawpy ou pillow-heif' % (os.path.basename(path), e.name), flush=True); return None
    except Exception:
        print('  não consegui ler %s' % os.path.basename(path), flush=True); return None
    for v in ('t', 'c', 'b'): os.makedirs(os.path.join(dest, v), exist_ok=True)
    rgb = np.asarray(im)
    im.save(os.path.join(dest, 't', fid), 'JPEG', quality=82)
    Image.fromarray(grade.grade_color(rgb)).save(os.path.join(dest, 'c', fid), 'JPEG', quality=82)
    Image.fromarray(grade.grade_bw(rgb), 'L').save(os.path.join(dest, 'b', fid), 'JPEG', quality=82)
    hsv = np.asarray(im.resize((48, 48)).convert('HSV'))
    return im.size[0], im.size[1], float(hsv[..., 1].mean()) < 12


def importa(raiz, previa_dir, conta=None):
    """conta(pasta, feitas, total): chamada a cada foto nova, para o app mostrar o andamento."""
    raiz = os.path.abspath(os.path.expanduser(raiz))
    if not os.path.isdir(raiz): raise SystemExit('A pasta de fotos não existe: %s' % raiz)
    os.makedirs(previa_dir, exist_ok=True)
    idx = le_json(os.path.join(previa_dir, 'data.js.json'), {})      # origem -> slug, para o slug não mudar entre rodadas
    usados = set(idx.values()); pastas = pastas_de(raiz, previa_dir)
    print('%d pastas com fotos em %s' % (len(pastas), raiz), flush=True)
    pools, units, total, novas = {}, [], 0, 0
    for d, fs in pastas:
        slug = idx.get(d) or slug_de(os.path.relpath(d, raiz), usados); idx[d] = slug
        dest = os.path.join(previa_dir, slug); A = le_json(os.path.join(dest, 'album.json'), {}) or {}
        ja = {p['orig']: p for p in A.get('photos') or [] if p.get('orig')}
        n = max([int(p['id'][:4]) for p in ja.values() if re.match(r'\d{4}\.jpg$', p['id'])] or [-1]) + 1
        faltam = [os.path.join(d, a) for a in fs if os.path.join(d, a) not in ja]
        ids = {}
        for p in faltam: ids[p] = '%04d.jpg' % n; n += 1
        if faltam: print('%s: %d fotos novas' % (os.path.relpath(d, raiz), len(faltam)), flush=True)
        nome_p, feitas = os.path.basename(d), [0]
        def uma(p):
            r = previa(p, dest, ids[p]); feitas[0] += 1
            if conta: conta(nome_p, feitas[0], len(faltam))
            return r
        with ThreadPoolExecutor(max(2, min(8, (os.cpu_count() or 4)))) as ex:
            res = dict(zip(faltam, ex.map(uma, faltam)))
        for p, r in res.items():
            if not r: continue
            w, h, bw = r
            ja[p] = {'id': ids[p], 'web': 't/' + ids[p], 'cor': 'c/' + ids[p], 'pb': 'b/' + ids[p], 'w': w, 'h': h, 'bw': bw,
                     'nota': os.path.basename(p), 'orig': p, 'dt': data_de(p)}
            novas += 1
        fotos = sorted((x for x in ja.values() if os.path.exists(x['orig'])), key=lambda x: (x['dt'], x['nota']))
        if not fotos: continue
        m = re.search(r'(?:^|/)((?:19|20)\d{2})(?:/|$)', os.path.relpath(d, raiz).replace(os.sep, '/'))
        ano = m.group(1) if m else fotos[0]['dt'][:4]
        titulo = os.path.basename(d) if d != raiz else os.path.basename(raiz)
        A = {'slug': slug, 'titulo': titulo, 'origem': d, 'ano': ano, 'data': fotos[0]['dt'][:10], 'photos': fotos}
        os.makedirs(dest, exist_ok=True); grava_json(os.path.join(dest, 'album.json'), A)
        pools[slug] = {'base': slug + '/', 'photos': fotos, 'origem': d}
        units.append({'slug': slug, 'key': slug, 'titulo': titulo, 'ano': ano, 'data': A['data'], 'origem': d}); total += len(fotos)
    grava_json(os.path.join(previa_dir, 'data.js.json'), idx)
    cf = le_json(os.path.join(previa_dir, '_config.json'), {}) or {}          # onde o laboratório procura um original que mudou de lugar
    if raiz not in (cf.get('fontes') or []): cf['fontes'] = (cf.get('fontes') or []) + [raiz]; grava_json(os.path.join(previa_dir, '_config.json'), cf)
    grava_json(os.path.join(previa_dir, 'data.js'), {'gerado': time.strftime('%Y-%m-%dT%H:%M'), 'pools': pools, 'units': units, 'temas': {}, 'montinhos': {}, 'juncoes': {}}, js=True)
    print('Pronto: %d fotos em %d pastas (%d novas). Prévias em %s' % (total, len(pools), novas, previa_dir), flush=True)
    return novas


if __name__ == '__main__':
    pasta = sys.argv[1] if len(sys.argv) > 1 else conf.C['fotos']
    if not pasta: sys.exit('Falta a pasta de fotos: rode ./instalar.sh ou escreva "fotos" em config.json.')
    importa(pasta, conf.PREVIA)
