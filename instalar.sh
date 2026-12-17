#!/bin/zsh
# Magnum · primeira rodada: instala o que o app usa, pergunta o nome do arquivo, o autor e as pastas,
# importa as fotos e monta o app do Mac. Pode rodar de novo: o que já existe é aproveitado.
set -e
cd "$(dirname "$0")"
RAIZ="$(pwd)"

echo "Magnum · instalação"
echo

# 1. Python e as bibliotecas, num ambiente só do projeto (.venv)
PY=$(command -v python3 || true)
[ -z "$PY" ] && { echo "Falta o Python 3. Instale em https://www.python.org/downloads/ e rode de novo."; exit 1; }
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
echo "Bibliotecas instaladas."

# 2. A configuração (config.json fica só no seu Mac, fora do git)
pergunta() {   # pergunta "texto" "padrão"
  local r; printf "%s [%s]: " "$1" "$2" >&2; read -r r; echo "${r:-$2}"
}
if [ -f config.json ]; then
  echo "Já existe config.json; mantido. Apague o arquivo para responder de novo."
else
  NOME=$(pergunta "Nome do arquivo (aparece no app e nos livros)" "Magnum")
  AUTOR=$(pergunta "Seu nome (sai na capa dos livros)" "$(id -F 2>/dev/null || whoami)")
  FOTOS=$(pergunta "Pasta das fotos (cada subpasta vira uma pasta no app)" "$HOME/Pictures")
  DADOS=$(pergunta "Onde guardar prévias e álbuns revelados" "$HOME/Pictures/Magnum")
  NOME="$NOME" AUTOR="$AUTOR" FOTOS="$FOTOS" DADOS="$DADOS" .venv/bin/python - <<'P'
import json, os
c = {k: os.environ[k.upper()] for k in ('nome', 'autor', 'fotos', 'dados')}
c['fotos'] = os.path.expanduser(c['fotos']); c['dados'] = os.path.expanduser(c['dados'])
json.dump(c, open('config.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
P
  echo "Configuração gravada em config.json."
fi

# 3. As fotos: prévias em <dados>/sistema/previa. Os originais só são lidos.
.venv/bin/python importar.py

# 4. O app do Mac (precisa do Swift: xcode-select --install). Sem ele, o app abre no navegador.
if command -v swiftc >/dev/null 2>&1; then
  APP=$(nativo/monta.sh | tail -1)
  echo
  echo "Pronto. O app está em $RAIZ/nativo/$APP"
  echo "Arraste para a pasta Aplicativos ou para o Dock."
else
  echo
  echo "Pronto. Sem o Swift, abra pelo navegador:"
  echo "  .venv/bin/python app/serve.py   e depois http://localhost:8800"
fi
echo "Fotos novas: arraste uma pasta para a janela do app, ou ponha na pasta de fotos."
