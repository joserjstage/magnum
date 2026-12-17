"""Arquivo v3 · horizonte: a rodada de horizonte mora em _arquivo_horizonte.json, ao lado do estado, e só vale onde não havia giro proposto.
Prévia de mentira numa pasta temporária; não toca no estado real."""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.join(AQUI, '..', 'app')
ok = True
def confere(nome, cond, extra=''):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome + ('' if cond else ' ' + str(extra)[:300])); ok = ok and bool(cond)

with tempfile.TemporaryDirectory() as T:
    pv = os.path.join(T, 'previa'); est = os.path.join(T, 'est'); os.makedirs(pv); os.makedirs(est)
    fotos = [{'id': '1.jpg', 'w': 300, 'h': 200}, {'id': '2.jpg', 'w': 300, 'h': 200, 'aj': {'ang': 1.5}}, {'id': '3.jpg', 'w': 300, 'h': 200}, {'id': '4.jpg', 'w': 300, 'h': 200}]
    open(os.path.join(pv, 'data.js'), 'w').write('window.DATA = ' + json.dumps({'pools': {'S': {'photos': fotos}}, 'units': [{'slug': 'S', 'ano': 2026}]}) + ';')
    json.dump({'aj': {'S': {'4.jpg': {}}}}, open(os.path.join(pv, '_estado.json'), 'w'))
    json.dump({}, open(os.path.join(est, '_arquivo.json'), 'w'))
    COD = "import sys, json; sys.argv = ['serve.py', %r]; sys.path.insert(0, %r); import serve; C = json.loads(serve.catalogo()); print(json.dumps({f[0]: (f[7] if len(f) > 7 else 0) for p in C['pastas'] for f in p['f']}))" % (pv, V3)
    def cat():
        r = subprocess.run([sys.executable, '-c', COD], capture_output=True, text=True, env={**os.environ, 'ARQ_ESTADO': os.path.join(est, '_arquivo.json')})
        if r.returncode: print(r.stderr[-800:]); sys.exit(1)
        return json.loads(r.stdout.strip().splitlines()[-1])
    a = cat(); confere('sem o arquivo de horizonte o catálogo não muda', a == {'1.jpg': 0, '2.jpg': 1.5, '3.jpg': 0, '4.jpg': 0}, a)
    json.dump({'S/1.jpg': -5.5, 'S/2.jpg': 9, 'S/3.jpg': 'x', 'S/4.jpg': 2}, open(os.path.join(est, '_arquivo_horizonte.json'), 'w'))
    b = cat()
    confere('foto sem giro proposto ganha o da rodada de horizonte, com o mesmo sinal', b['1.jpg'] == -5.5, b)
    confere('giro que já existia no catálogo não é trocado', b['2.jpg'] == 1.5, b)
    confere('valor que não é número é ignorado', b['3.jpg'] == 0, b)
    confere('foto que o José ajustou no app antigo fica sem proposta', b['4.jpg'] == 0, b)
    confere('nada foi escrito no estado', json.load(open(os.path.join(est, '_arquivo.json'))) == {})
js = open(os.path.join(V3, 'js', 'dials.js'), encoding='utf-8').read(); css = open(os.path.join(V3, 'css', 'dials.css'), encoding='utf-8').read()
confere('o nível tem a foto apagada em volta da janela (fantasma)', 'function dlFantasma' in js and '#dl-fan' in css)
confere('nenhuma frase de instrução do nível antigo veio para a tela', 'Puxe as pontas' not in js and 'title="Gira a foto' not in js)
print('tudo certo' if ok else 'houve falha'); sys.exit(0 if ok else 1)
