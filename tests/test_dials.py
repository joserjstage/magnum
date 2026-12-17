"""Arquivo v3 · dials: o painel de girar guarda as mesmas faixas e passos das réguas, e a miniatura ajustada só custa para quem tem ajuste.
Roda o lupa.js e o dials.js no Node com uma página de mentira; não abre navegador nem toca no estado real."""
import os as _os; _os.environ['MAGNUM_CONFIG'] = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'config_teste.json')   # testes não leem o config.json de quem roda
import json, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.join(AQUI, '..', 'app')
JS = r"""
const vm = require('vm'), fs = require('fs'), V3 = process.argv[1];
const no = () => ({ addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], contains: () => false });
const P = { innerHTML: '', ...no() };
const ctx = vm.createContext({ document: { ...no(), activeElement: null, createElement: () => ({ dataset: {} }), body: no() }, window: {}, console, structuredClone, setTimeout, clearTimeout,
  $: s => s === '#l-painel' ? P : null, $$: () => [], esc: s => String(s).replace(/[&<>"]/g, c => '&#' + c.charCodeAt(0) + ';'),
  A: { E: { aj: {}, presets: { Minha: { v: 'b', fx: {} } } }, foco: 'S/1.jpg', clip: null }, url: (f, m) => '/' + (m ? 'mini' : 'img') + '/' + f.s + '/' + ((ctx.A.E.aj[f.p] || {}).v || 't') + '/' + f.id });
for (const a of ['lupa.js', 'dials.js']) vm.runInContext(fs.readFileSync(V3 + '/js/' + a, 'utf8'), ctx, { filename: a });
const R = {}, f = { p: 'S/1.jpg', s: 'S', id: '1.jpg', w: 300, h: 200, bw: false };
const reguas = () => [...P.innerHTML.matchAll(/<input type="range" data-rg="(\w+)" min="([-\d.]+)" max="([-\d.]+)" step="([\d.]+)" value="([-\d.]+)" hidden>/g)].map(m => m.slice(1).join(' '));
vm.runInContext('painel', ctx)(f); R.cor = reguas(); R.acoesCor = [...P.innerHTML.matchAll(/data-l="(\w+)"/g)].map(m => m[1]);
ctx.A.E.aj[f.p] = { v: 'b', fx: { l: -0.8, c: 0.35, f: 'laranja' }, ang: -1.8 }; vm.runInContext('painel', ctx)(f); R.pb = reguas(); R.acoesPb = [...P.innerHTML.matchAll(/data-l="(\w+)"/g)].map(m => m[1]);
R.rotulos = [...P.innerHTML.matchAll(/data-v="(\w+)">([^<]*)</g)].map(m => m[1] + '=' + m[2]);
const mini = vm.runInContext('dialMini', ctx);
R.miniFx = mini(f, 168, 128, 85); delete ctx.A.E.aj[f.p]; R.miniNada = mini(f, 168, 128, 85);
ctx.A.E.aj[f.p] = { v: 'c' }; R.miniSoVersao = mini(f, 168, 128, 85); ctx.A.E.aj[f.p] = { ang: 2.6 }; R.miniGiro = mini(f, 168, 128, 85);
R.fila = vm.runInContext('DM.c.size', ctx);
console.log(JSON.stringify(R));
"""
r = subprocess.run(['node', '-e', JS, V3], capture_output=True, text=True)
if r.returncode: print(r.stderr); sys.exit(1)
R = json.loads(r.stdout); ok = True
def confere(nome, cond):
    global ok; print(('ok   ' if cond else 'FALHA') + ' ' + nome); ok = ok and bool(cond)

confere('lupa.js chama o painel de dials', 'dialPainel(f)' in open(os.path.join(V3, 'js', 'lupa.js')).read())
confere('celula() da grade chama a miniatura ajustada', 'dialMini(f, t, iw, ih)' in open(os.path.join(V3, 'js', 'grade.js')).read())
confere('em cor: os 8 campos com as faixas e os passos das réguas', R['cor'] == ['e 0 1.4 0.01 1', 'l -1 1 0.01 0', 'c -1 1 0.01 0', 's -1 1 0.01 0', 'a -1 1 0.01 0', 'g 0 1 0.01 0', 'ang -20 20 0.1 0', 't -1 1 0.05 0'])
confere('em P&B: sem temperatura, com os valores da foto', R['pb'] == ['e 0 1.4 0.01 1', 'l -1 1 0.01 -0.8', 'c -1 1 0.01 0.35', 's -1 1 0.01 0', 'a -1 1 0.01 0', 'g 0 1 0.01 0', 'ang -20 20 0.1 -1.8'])
confere('versão, zerar, copiar, colar e receitas seguem pelas mesmas ações do lupa.js', R['acoesCor'] == ['vt', 'vc', 'vb', 'zera', 'copia', 'cola'] + ['pr'] * 6 + ['prnova'])
confere('em P&B aparecem os cinco filtros', [a for a in R['acoesPb'] if a.startswith('fi')] == ['fisem', 'fiamarelo', 'filaranja', 'fivermelho', 'fiverde'])
confere('o valor aparece escrito em cada botão', 'l=−0,80' in R['rotulos'] and 'c=+18' in R['rotulos'] and 'ang=−1,8°' in R['rotulos'])
confere('foto sem ajuste, ou só com versão, não ganha nada na grade', R['miniNada'] == '' and R['miniSoVersao'] == '')
confere('foto com giro: janela com rotate e scale, sem fila de canvas', 'rotate(-2.6deg) scale(1.0' in R['miniGiro'] and 'data-ajm' not in R['miniGiro'])
confere('foto com fx: usa a pasta da versão, entra na fila com chave foto+versão+ajuste', '/mini/S/b/1.jpg' in R['miniFx'] and 'data-ajm="S/1.jpg|b|{' in R['miniFx'] and 'rotate(1.8deg)' in R['miniFx'] and R['fila'] == 1)
print('tudo certo' if ok else 'houve falha'); sys.exit(0 if ok else 1)
