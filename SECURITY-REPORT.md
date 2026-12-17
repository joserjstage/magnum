# Segurança · Magnum

17/12/2026, antes de abrir o repositório.

- O servidor escuta só em 127.0.0.1 e recusa pedido com Host ou Origin de fora (`app/serve.py`, `local()`).
- Não há login, banco na nuvem, chave de API nem chamada a serviço externo. Sem IA dentro do app.
- Os originais só são lidos. Prévias, estado e livros ficam na pasta de dados de cada um, fora do git (`config.json` no `.gitignore`).
- Varredura do que está no git: sem chaves (gitleaks), sem caminhos ou nomes pessoais, sem fotos.
- Itens de app na nuvem (RLS, IDOR, 401, 429, backup do servidor) não se aplicam: o app roda só no Mac de quem instala.
- Sem auditoria das dependências (pip-audit não instalado). As bibliotecas são as de sempre: Pillow, NumPy, OpenCV, pypdfium2, rawpy, pillow-heif.
