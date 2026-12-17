"""J.R.J · Arquivo (v3) · mesa: os textos que o José escreve na mesa do álbum, levados para o PDF da revelação.

Na mesa (js/mesa.js) o álbum guarda:
  B.txt  = {sobre, fecho, lugar, equip, creditos, caps: {nome do capítulo: texto}}
  B.mesa = {p: {pid: [x, y, giro]}, n: [{k: 'ini'|'fim'|'nota', x, y, r, t, c, p}]}
A nota colada num cromo (n.p) é a legenda da foto. A nota solta é rascunho: fica só na mesa.

Ligado em revela.py por três linhas: textos() no pedido, paginas() na lista de páginas, pagina() no desenho.
Álbum sem texto nenhum sai exatamente como saía.
"""

FICHA = (('lugar', 'LUGAR'), ('equip', 'EQUIPAMENTO'), ('creditos', 'CRÉDITOS'))


def _s(v): return v.strip() if isinstance(v, str) else ''


def textos(B):
    """o que há de texto no álbum, já limpo. Sempre o mesmo formato, mesmo vazio."""
    t = B.get('txt') if isinstance(B.get('txt'), dict) else {}
    R = {k: _s(t.get(k)) for k in ('sobre', 'fecho', 'lugar', 'equip', 'creditos')}
    c = t.get('caps') if isinstance(t.get('caps'), dict) else {}
    R['caps'] = {str(k): _s(v) for k, v in c.items() if _s(v)}
    leg = {}; m = B.get('mesa') if isinstance(B.get('mesa'), dict) else {}
    for n in m.get('n') or []:
        if isinstance(n, dict) and n.get('k') == 'nota' and isinstance(n.get('p'), str) and _s(n.get('t')):
            leg[n['p']] = (leg[n['p']] + '\n' if n['p'] in leg else '') + _s(n['t'])
    R['leg'] = leg
    return R


def tem_fim(T): return bool(T and (T.get('fecho') or any(T.get(k) for k, _ in FICHA)))


def paginas(job, pags):
    """a abertura entra logo depois da capa; o fecho (com a ficha) é a última página. Sem texto, a lista volta igual."""
    T = job.get('txt') or {}
    if T.get('sobre'): pags.insert(1 if pags and pags[0][0] == 'capa' else 0, ('txt', 'sobre'))
    if tem_fim(T): pags.append(('txt', 'fecho'))
    return pags


def quebra(d, t, f, larg, max_linhas=0):
    """parte o texto em linhas que cabem na largura; respeita as quebras que o José deu."""
    L = []
    for par in str(t).replace('\r', '').split('\n'):
        lin = ''
        for w in par.split():
            if lin and d.textlength(lin + ' ' + w, font=f) > larg: L.append(lin); lin = w
            else: lin = (lin + ' ' + w) if lin else w
        L.append(lin)
    while L and not L[-1]: L.pop()
    if max_linhas and len(L) > max_linhas:
        L = L[:max_linhas]; u = L[-1]
        while u and d.textlength(u + '…', font=f) > larg: u = u[:-1]
        L[-1] = u.rstrip() + '…'
    return L


def _bloco(R, P, d, x, y, t, tam, larg, max_linhas=0, cor=None):
    f = R.fonte(P, 'r', tam); passo = round(tam * 1.42)
    for lin in quebra(d, t, f, larg, max_linhas):
        d.text((x, y), lin, font=f, fill=cor or R.TINTA); y += passo
    return y


def pg_texto(R, P, job, qual):
    """página só de texto: a abertura, ou o fecho com a ficha embaixo."""
    T = job.get('txt') or {}; pg = R.pagina(P); d = P.ImageDraw.Draw(pg); PW, PH, PM = R.PW, R.PH, R.PM
    t = T.get(qual) or ''; larg = round((PW - 2 * PM) * .62)
    R.escreve(d, PM, PM - 10, 'ABERTURA' if qual == 'sobre' else 'FECHO', R.fonte(P, 'm', 32), R.LAR, 8)
    R.escreve(d, PW - PM, PM - 10, job['titulo'].upper(), R.fonte(P, 'm', 26), R.CINZA, 5, direita=True)
    ficha = [(r, T[k]) for k, r in FICHA if T.get(k)] if qual == 'fecho' else []
    alto = PH - 2 * PM - 160 - (len(ficha) * 150 if ficha else 0); tam = 76
    while tam > 36 and len(quebra(d, t, R.fonte(P, 'r', tam), larg)) * round(tam * 1.42) > alto: tam -= 4
    if t:
        n = len(quebra(d, t, R.fonte(P, 'r', tam), larg)); h = n * round(tam * 1.42)
        y = max(PM + 150, PM + 150 + (alto - h) // 3); d.rectangle((PM, y - 70, PM + 150, y - 62), fill=R.LAR)
        _bloco(R, P, d, PM, y, t, tam, larg, max(1, alto // round(tam * 1.42)))
    y = PH - PM - 40 - len(ficha) * 150 + 60
    for rot, v in ficha:
        R.escreve(d, PM, y, rot, R.fonte(P, 'm', 26), R.CINZA, 6)
        _bloco(R, P, d, PM + 520, y - 8, v, 36, PW - 2 * PM - 520, 3); y += 150
    return pg


def pagina(R, P, job, t, x, pg=None):
    """o gancho do desenho: faz a página de texto, ou escreve por cima da página pronta o texto do capítulo e a legenda da foto."""
    if t == 'txt': return pg_texto(R, P, job, x)
    T = job.get('txt') or {}
    if pg is None or not T: return pg
    PW, PH, PM = R.PW, R.PH, R.PM
    if t == 'cap' and (T.get('caps') or {}).get(x):
        d = P.ImageDraw.Draw(pg); f = R.cabe(d, P, x, 'b', 170, PW - 2 * PM)
        _bloco(R, P, d, PM, PH // 2 - 140 + f.size + 50 + 130, T['caps'][x], 46, round((PW - 2 * PM) * .55), 9)
    elif t == 'foto' and (T.get('leg') or {}).get(x.get('pid')):
        d = P.ImageDraw.Draw(pg); fm = R.fonte(P, 'm', 26)
        dir_ = '  ·  '.join(s.upper() for s in (job['titulo'], x.get('cap')) if s)
        ld = sum(d.textlength(c, font=fm) + 5 for c in dir_)
        x0 = PM + 170; _bloco(R, P, d, x0, PH - PM + 44, T['leg'][x['pid']].replace('\n', ' · '), 32, max(300, PW - PM - ld - 90 - x0), 2)
    return pg
