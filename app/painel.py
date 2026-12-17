"""J.R.J · Arquivo (v3) · painel: o que o painel de ajuste (js/dials.js) traz do app antigo, só de leitura.

No app antigo o enquadramento de cada foto vinha de três lugares, nesta ordem (AJ em app/app.js):
o ajuste do José (_estado.json, aj), o acerto que o editor fez a pedido (_estado.json, prop) e a curadoria (aj em data.js).
O giro fino (ang) já chega ao v3 como `ea` no catálogo. Aqui entram o giro de 90 (rot) e o corte (crop), como padrão calculado:
nada disso é gravado no estado do v3, e o que o José guardar no v3 (aj.rot, aj.crop) vence.
Também a nota do editor sobre a foto (why), que o cabeçalho do painel mostra.

Ligado por uma linha em serve.py (catalogo) e duas em revela.py (catalogo e monta).
"""


def corte(c):
    """o corte nos quatro números do app antigo; None se não corta nada."""
    if not isinstance(c, dict): return None
    def num(k, pad, lo, hi):
        try: v = float(c.get(k)) if c.get(k) is not None else pad
        except (TypeError, ValueError): v = pad
        return round(min(hi, max(lo, v)), 3)
    o = {'ratio': c.get('ratio') if c.get('ratio') in ('1:1', 'rot') else 'orig', 'cx': num('cx', .5, 0, 1), 'cy': num('cy', .5, 0, 1), 'scale': num('scale', 1, .3, 1)}
    if o['ratio'] == 'orig' and o['scale'] >= .999 and abs(o['cx'] - .5) < .001 and abs(o['cy'] - .5) < .001: return None
    return o


def giro90(r):
    try: r = int(round(float(r or 0) / 90)) * 90 % 360
    except (TypeError, ValueError): r = 0
    return r


def extra(velho, s, F):
    """para a pasta s: {'g': {id: {rot, crop}}, 'y': {id: nota do editor}}, só de quem tem."""
    vaj = (velho.get('aj') or {}).get(s) or {}; vprop = (velho.get('prop') or {}).get(s) or {}; vwhy = velho.get('whyA') or {}
    g = {}; y = {}
    for f in F:
        i = f['id']
        a = vaj[i] if i in vaj else vprop[i] if i in vprop else f.get('aj')
        if isinstance(a, dict):
            o = {}; r = giro90(a.get('rot')); c = corte(a.get('crop'))
            if r: o['rot'] = r
            if c: o['crop'] = c
            if o: g[i] = o
        w = vwhy.get(s + '/' + i) or f.get('why')
        if w and isinstance(w, str): y[i] = w
    o = {}
    if g: o['g'] = g
    if y: o['y'] = y
    return o


def quadro(aj, a, c):
    """o pedido do laboratório: giro de 90 e corte do José (a, de _arquivo.json); sem eles, os propostos (c['g'], do catálogo).
    A mesma regra de dlGeoDe() em dials.js: zero ou corte neutro do José valem como escolha dele."""
    g = (c or {}).get('g') or {}
    r = giro90(a.get('rot') if a.get('rot') is not None else g.get('rot'))
    k = corte(a.get('crop') if isinstance(a.get('crop'), dict) else g.get('crop'))
    if r: aj['rot'] = r
    if k: aj['crop'] = k
    return aj
