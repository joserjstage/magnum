# Magnum

App local de arquivo e edição de fotografia. Servidor Python sem dependências web (`app/serve.py`), página em JS puro (`app/js`), janela nativa do Mac (`nativo/`).

- Para editar um álbum, siga `EDITOR.md`.
- Use `.venv/bin/python`. A configuração mora em `config.json` (fora do git), lida por `app/conf.py`.
- Os originais nunca são alterados. O estado do app é `<dados>/sistema/previa/_arquivo.json`: não edite à mão.
- Testes: `for t in tests/test_*.py; do .venv/bin/python $t || break; done` (precisam do Node para as contas da mesa).
