"""Nenhum volume passa de TETO fotos. Volume maior é repartido nas fronteiras dos capítulos, na ordem do dono;
capítulo maior que o teto é repartido em partes iguais. Nenhuma foto sai, nenhuma entra.
Uso: python limite.py <previa> [slug ...]   (sem slug: todos os álbuns de work/cur)"""
import json, os, sys, re, time, glob, math

HERE = os.path.dirname(os.path.abspath(__file__))
TETO = 60
RO = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX']
nome = lambda t: re.sub(r'^[IVXLC]+\s*·\s*', '', t or '').strip()


def _titulo(tt):
    tt = list(dict.fromkeys(tt))
    if len(tt) == 1: return tt[0]
    if len(tt) <= 3: return ', '.join(tt[:-1]) + ' e ' + tt[-1]
    return tt[0] + ' a ' + tt[-1]


def _grupos(segs, teto, corte=400):
    """segs: [(titulo, nota, [ids])] na ordem. Corta em volumes de no máximo teto fotos. Custo (teto - tamanho)² por volume,
    mais `corte` por volume que começa no meio de um capítulo: volumes cheios e parecidos, sem sobra pequena."""
    fot = [(k, x) for k, sg in enumerate(segs) for x in sg[2]]; N = len(fot)
    borda = {0} | {i for i in range(1, N) if fot[i][0] != fot[i - 1][0]}
    INF = float('inf'); best = [0] + [INF] * N; cut = [0] * (N + 1)
    for j in range(1, N + 1):
        for i in range(max(0, j - teto), j):
            c = best[i] + (teto - (j - i)) ** 2 + (0 if i in borda else corte) + (0 if j == N or j in borda else corte)
            if c < best[j]: best[j], cut[j] = c, i
    pares, j = [], N
    while j > 0: pares.append((cut[j], j)); j = cut[j]
    gs = []
    for i, j in pares[::-1]:
        g = []
        for k, x in fot[i:j]:
            if g and g[-1][3] == k: g[-1][2].append(x)
            else: g.append([segs[k][0], segs[k][1], [x], k])
        gs.append([(t, nt, ids) for t, nt, ids, _ in g])
    return gs


def limita(previa, slugs=None, teto=TETO):
    fe = os.path.join(previa, '_estado.json'); E = json.load(open(fe)); U = E['units']; mud = []
    for f in sorted(glob.glob(os.path.join(HERE, 'work', 'cur', '*.json'))):
        s = os.path.basename(f)[:-5]
        if slugs and s not in slugs: continue
        fa = os.path.join(previa, s, 'album.json')
        if not os.path.exists(fa): continue
        try: c = json.load(open(f))
        except Exception: continue
        if c.get('sem_teto'): continue   # o dono pediu este álbum inteiro num volume só
        vols = c.get('volumes') or []
        ids = [p['id'] for p in json.load(open(fa))['photos']]
        def ordem(i, v):   # álbum de um volume só: a ordem do dono fica na chave do slug, sem ~1
            u = (U.get(f'{s}~{i}') if len(vols) > 1 else U.get(s)) or {}
            return u, (u.get('order') or [ids[n - 1] for n in v.get('fotos') or [] if 0 < n <= len(ids)])
        if all(len(ordem(i, v)[1]) <= teto for i, v in enumerate(vols, 1)): continue
        nv, nu = [], {}
        for i, v in enumerate(vols, 1):
            u, o = ordem(i, v)
            if len(o) <= teto: nv.append(v); nu[len(nv)] = u; continue
            if u.get('caps'):
                caps = [(cp['inicio'], nome(cp['titulo']), cp.get('nota', '')) for cp in u['caps'] if cp['inicio'] in o]
            else:
                caps = [(ids[cp[0] - 1], nome(cp[1]), cp[2] if len(cp) > 2 else '') for cp in v.get('capitulos') or []
                        if 0 < cp[0] <= len(ids) and ids[cp[0] - 1] in o]
            st = sorted({o.index(x[0]): x for x in caps}.items())
            if not st or st[0][0] != 0: st = [(0, (o[0], '', ''))] + st
            segs = [(cp[1], cp[2], o[p:(st[k + 1][0] if k + 1 < len(st) else len(o))]) for k, (p, cp) in enumerate(st)]
            base = nome(v.get('titulo')) or s
            gs = _grupos(segs, teto)
            tits = [_titulo([t for t, _, _ in g if t]) if any(t for t, _, _ in g) else '' for g in gs]
            for gi, g in enumerate(gs, 1):
                fo = [x for _, _, sg in g for x in sg]; fs = set(fo)
                tt = [t for t, _, _ in g if t]
                tit = tits[gi - 1] or base
                if len(gs) > 1 and [t or base for t in tits].count(tit) > 1:
                    tit = f'{tit} {[t or base for t in tits][:gi].count(tit)}'
                cs = [{'inicio': sg[0], 'titulo': f'{RO[k]} · {t}', 'nota': nt} for k, (t, nt, sg) in enumerate([x for x in g if x[0]])] if len(tt) > 1 else []
                nv.append({'titulo': tit, 'sequencia': v.get('sequencia', ''), 'fotos': [ids.index(x) + 1 for x in fo], 'capitulos': []})
                m = u.get('mesa')
                nu[len(nv)] = {'order': fo, 'caps': cs, 'pag': [p for p in u.get('pag', []) if set(p['fotos']) <= fs],
                               'mesa': {k: x for k, x in m.items() if k in fs} if isinstance(m, dict) else {}, 'meta': {'titulo': tit}}
        os.replace(f, f + '.antes_limite') if not os.path.exists(f + '.antes_limite') else None
        for k in [k for k in U if k.startswith(s + '~') or k == s]: del U[k]
        for n, u in nu.items():
            if u: U[f'{s}~{n}'] = u
        c['volumes'] = nv
        json.dump(c, open(f, 'w'), ensure_ascii=False, indent=1)
        mud.append((s, len(vols), len(nv)))
    if mud:
        E['t'] = int(time.time() * 1000)
        tmp = fe + '.tmp'; json.dump(E, open(tmp, 'w'), ensure_ascii=False); os.replace(tmp, fe)
    return mud


if __name__ == '__main__':
    for s, a, b in limita(sys.argv[1], sys.argv[2:] or None): print(f'{s}: {a} -> {b} volumes')
