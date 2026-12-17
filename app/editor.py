"""J.R.J · Arquivo (v3) · o editor: a proposta de ordem, capítulos e cortes de um álbum fechado.

O editor olha a sequência do álbum em folhas de contato numeradas e escreve uma proposta. Ela é só proposta:
mora num arquivo à parte, ao lado do estado (_arquivo_editor.json), e o app não muda nada até o José aceitar.

  _arquivo_editor.json = {albumId: {feito, nome, base: [pids na ordem em que o editor viu], ordem: [pids],
      capitulos: [{antes: pid, nome}], cortes: {pid: porquê}, abertura: pid, sequencia: texto, notas: {pid: porquê}}}
  ordem traz TODAS as fotos de base, as cortadas no lugar em que ficariam (ao lado da que ganhou delas).

As folhas saem numa pasta de trabalho (nunca na prévia); as fotos só são lidas.
Uso:
  editor.py lista                               os álbuns fechados e o que já tem proposta
  editor.py folhas <album|nome|todos> <saida>   folhas numeradas + lista.txt + base.json em <saida>/<album>/
  editor.py grava <pasta-da-folha> <decisao.json>   decisão com os números da folha vira proposta com pids
Ligado em serve.py por uma linha (GET /editor).
"""
import json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
PREVIA_PAD = __import__('conf').PREVIA
GET = ('editor',)
POR_FOLHA, COLS, CW, CH = 30, 5, 384, 288


def le_json(p, pad=None):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except Exception:
        return pad


def caminho(estado):
    return os.path.join(os.path.dirname(os.path.abspath(estado)), '_arquivo_editor.json')


def propostas(estado):
    d = le_json(caminho(estado), {})
    return d if isinstance(d, dict) else {}


def sequencia(E, aid):
    """A sequência do álbum como o José a deixou: sem descartadas nem removidas. Devolve (pids, {pid: capítulo que abre nela})."""
    B = (E.get('albuns') or {}).get(aid) or {}; flag = E.get('flag') or {}
    pids, caps, cap = [], {}, None
    for x in B.get('itens') or []:
        if not isinstance(x, str):
            cap = x.get('cap'); continue
        if flag.get(x) in (0, 2): continue
        if cap is not None: caps[x] = cap; cap = None
        pids.append(x)
    return pids, caps


def fechados(E, ano=None):
    R = [(i, B) for i, B in (E.get('albuns') or {}).items() if B.get('alb') and (ano is None or str(B.get('ano')) == str(ano))]
    return sorted(R, key=lambda x: len(sequencia(E, x[0])[0]))


def acha(E, quem):
    A = E.get('albuns') or {}
    if quem in A: return quem
    L = [i for i, B in A.items() if (B.get('nome') or '').strip().lower() == quem.strip().lower() and B.get('alb')]
    if len(L) == 1: return L[0]
    raise SystemExit('não achei o álbum: ' + quem)


def arquivo_da_foto(previa, estado, pid, v='t'):
    s, fid = pid.rsplit('/', 1)
    for base in (previa, os.path.join(os.path.dirname(os.path.abspath(estado)), '_arquivo_imp'), os.path.join(previa, '_arquivo_imp')):
        p = os.path.join(base, s, v, fid)
        if os.path.isfile(p): return p
    return None


def folhas(previa, estado, aid, saida, por=POR_FOLHA):
    """Folhas de contato numeradas da sequência. Só lê as prévias; grava em saida/<aid>/."""
    from PIL import Image, ImageDraw, ImageFont
    E = le_json(estado, {}) or {}; pids, caps = sequencia(E, aid); B = E['albuns'][aid]; aj = E.get('aj') or {}
    d = os.path.join(saida, aid); os.makedirs(d, exist_ok=True)
    try: fn = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 34); fp = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    except Exception: fn = fp = ImageFont.load_default()
    cat = {}
    for slug in sorted(set(p.rsplit('/', 1)[0] for p in pids)):
        for f in (le_json(os.path.join(previa, slug, 'album.json'), {}) or {}).get('photos') or []: cat[slug + '/' + f['id']] = f
    linhas, arqs = [], []
    for k in range(0, len(pids), por):
        L = pids[k:k + por]; rows = (len(L) + COLS - 1) // COLS
        S = Image.new('RGB', (COLS * CW, rows * CH), (24, 24, 24)); dr = ImageDraw.Draw(S)
        for j, pid in enumerate(L):
            n = k + j + 1; x0, y0 = (j % COLS) * CW, (j // COLS) * CH
            v = (aj.get(pid) or {}).get('v') or 't'
            src = arquivo_da_foto(previa, estado, pid, v) or arquivo_da_foto(previa, estado, pid, 't')
            f = cat.get(pid) or {}
            if src:
                try:
                    im = Image.open(src).convert('RGB'); im.thumbnail((CW - 8, CH - 8))
                    S.paste(im, (x0 + (CW - im.width) // 2, y0 + (CH - im.height) // 2))
                except Exception:
                    src = None
            t = str(n); w = dr.textlength(t, font=fn)
            dr.rectangle([x0 + 2, y0 + 2, x0 + w + 14, y0 + 42], fill=(0, 0, 0))
            dr.text((x0 + 8, y0 + 4), t, fill=(255, 221, 0), font=fn)
            if pid in caps: dr.text((x0 + w + 20, y0 + 8), '[' + caps[pid][:28] + ']', fill=(255, 140, 60), font=fp)
            linhas.append(' | '.join([str(n), pid, (f.get('dt') or '')[:16], f.get('nota') or '', '%sx%s' % (f.get('w') or '?', f.get('h') or '?'), 'v=' + v, ('CAP ' + caps[pid]) if pid in caps else '', '' if src else 'SEM PREVIA']))
        a = os.path.join(d, '%02d.jpg' % (k // por + 1)); S.save(a, 'JPEG', quality=84); arqs.append(a)
    with open(os.path.join(d, 'lista.txt'), 'w', encoding='utf-8') as f: f.write('\n'.join(linhas) + '\n')
    with open(os.path.join(d, 'base.json'), 'w', encoding='utf-8') as f:
        json.dump({'album': aid, 'nome': B.get('nome'), 'ano': B.get('ano'), 'base': pids, 'caps': caps}, f, ensure_ascii=False)
    return arqs


def monta(base, dec):
    """Decisão com números da folha (1 = primeira foto de base) vira proposta com pids. Confere que nada some nem dobra."""
    N = len(base); pid = lambda n: base[int(n) - 1]
    def faixa(k):          # "12" ou "12-15"
        k = str(k)
        if '-' in k: a, b = (int(x) for x in k.split('-', 1)); return list(range(a, b + 1))
        return [int(k)]
    cortes = {}
    for k, t in (dec.get('cortes') or {}).items():
        for n in faixa(k): cortes[n] = str(t)
    ordem = [int(n) for n in dec.get('ordem') or []]
    if not ordem: ordem = list(range(1, N + 1))
    if len(set(ordem)) != len(ordem): raise ValueError('foto repetida na ordem: %s' % sorted(set(n for n in ordem if ordem.count(n) > 1)))
    ruim = [n for n in list(ordem) + list(cortes) if not 1 <= n <= N]
    if ruim: raise ValueError('número fora da folha: %s' % ruim)
    dentro = set(ordem)
    falta = [n for n in range(1, N + 1) if n not in dentro and n not in cortes]
    if falta: raise ValueError('foto sem destino (nem na ordem nem cortada): %s' % falta)
    for n in sorted(c for c in cortes if c not in dentro):          # cortada fora da ordem: fica depois da vizinha que vinha antes dela
        ant = n - 1
        while ant >= 1 and ant not in dentro: ant -= 1
        ordem.insert(ordem.index(ant) + 1 if ant >= 1 else 0, n); dentro.add(n)
    fica = [n for n in ordem if n not in cortes]
    if not fica: raise ValueError('a proposta cortou tudo')
    ab = int(dec.get('abertura') or fica[0])
    if ab in cortes: raise ValueError('a abertura está cortada')
    caps = []
    for c in dec.get('capitulos') or []:
        n, nome = (c[0], c[1]) if isinstance(c, (list, tuple)) else (c.get('antes'), c.get('nome'))
        if int(n) in cortes: raise ValueError('capítulo abre em foto cortada: %s' % n)
        caps.append({'antes': pid(n), 'nome': str(nome)})
    notas = {}
    for k, t in (dec.get('notas') or {}).items():
        for n in faixa(k): notas[pid(n)] = str(t)
    return {'feito': time.strftime('%Y-%m-%d'), 'base': list(base), 'ordem': [pid(n) for n in ordem], 'capitulos': caps,
            'cortes': {pid(n): t for n, t in cortes.items()}, 'abertura': pid(ab), 'sequencia': str(dec.get('sequencia') or ''), 'notas': notas}


def guarda(estado, aid, prop):
    """Põe a proposta de um álbum no arquivo do editor (as dos outros ficam). Não toca no estado."""
    p = caminho(estado); D = propostas(estado); D[aid] = prop
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(D, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return p


def get(h, seg):          # GET /editor
    S = sys.modules[type(h).__module__]          # o módulo do servidor (roda como __main__ ou, no teste, como serve)
    b = json.dumps(propostas(S.ESTADO), ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    h.manda(b)


if __name__ == '__main__':
    a = sys.argv[1:]
    previa = os.environ.get('ARQ_PREVIA') or PREVIA_PAD
    estado = os.environ.get('ARQ_ESTADO') or os.path.join(previa, '_arquivo.json')
    if not a or a[0] == 'lista':
        E = le_json(estado, {}) or {}; P = propostas(estado)
        for i, B in fechados(E):
            s = len(sequencia(E, i)[0]); q = P.get(i)
            print('%s | %s | %s | %d na sequência | %s' % (i, B.get('ano'), B.get('nome'), s, ('proposta %s, %d cortes, %d capítulos' % (q.get('feito'), len(q.get('cortes') or {}), len(q.get('capitulos') or []))) if q else 'sem proposta'))
    elif a[0] == 'folhas':
        E = le_json(estado, {}) or {}
        quem = [i for i, _ in fechados(E, a[3] if len(a) > 3 else None)] if a[1] == 'todos' else [acha(E, a[1])]
        for i in quem:
            F = folhas(previa, estado, i, a[2]); print(i, E['albuns'][i].get('nome'), len(F), 'folhas', os.path.join(a[2], i))
    elif a[0] == 'grava':
        b = le_json(os.path.join(a[1], 'base.json')); dec = le_json(a[2])
        if not b or dec is None: raise SystemExit('não li a base ou a decisão')
        prop = monta(b['base'], dec); prop['nome'] = b.get('nome')
        p = guarda(estado, b['album'], prop)
        print('%s | %s | %d na base, %d cortes, %d capítulos -> %s' % (b['album'], b.get('nome'), len(prop['base']), len(prop['cortes']), len(prop['capitulos']), p))
    else:
        print(__doc__)
