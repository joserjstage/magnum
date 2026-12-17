#!/bin/zsh
# Magnum · primeira rodada: instala o que o app usa, pergunta o nome do arquivo, o autor e as pastas,
# importa as fotos e monta o app do Mac. Pode rodar de novo: o que já existe é aproveitado.
set -e
set -o pipefail
cd "$(dirname "$0")"
RAIZ="$(pwd)"

echo "Magnum · instalação"
echo

# 1. Python e as bibliotecas, num ambiente só do projeto (.venv)
PY=$(command -v python3 || true)
[ -z "$PY" ] && { echo "Falta o Python 3. Instale em https://www.python.org/downloads/ e rode de novo."; exit 1; }
if [ -d .venv ]; then
  PY="$RAIZ/.venv/bin/python"
fi
if ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
  echo "É necessário Python 3.10 ou mais recente. Confira $PY e recrie .venv se necessário." >&2
  exit 1
fi
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
echo "Bibliotecas instaladas."

# 2. A configuração (config.json fica só no seu Mac, fora do git)
pergunta() {   # pergunta "texto" "padrão"
  local r; printf "%s [%s]: " "$1" "$2" >&2; read -r r || { echo "Instalação interrompida." >&2; return 1; }; printf '%s\n' "${r:-$2}"
}
if [ -f config.json ]; then
  echo "Já existe config.json; mantido. Apague o arquivo para responder de novo."
else
  NOME=$(pergunta "Nome do arquivo (aparece no app e nos livros)" "Magnum")
  AUTOR=$(pergunta "Seu nome (sai na capa dos livros)" "$(id -F 2>/dev/null || whoami)")
  FOTOS=$(pergunta "Pasta das fotos (cada subpasta vira uma pasta no app)" "$HOME/Pictures")
  DADOS=$(pergunta "Onde guardar prévias e álbuns revelados" "$HOME/Library/Application Support/Magnum")
  NOME="$NOME" AUTOR="$AUTOR" FOTOS="$FOTOS" DADOS="$DADOS" .venv/bin/python - <<'P'
import json, os
c = {k: os.environ[k.upper()] for k in ('nome', 'autor', 'fotos', 'dados')}
for k in ('fotos', 'dados'):
    c[k] = os.path.abspath(os.path.expanduser(c[k].strip()))
if not os.path.isdir(c['fotos']):
    raise SystemExit('Pasta de fotos inexistente. Confira o caminho e rode o instalador novamente.')
json.dump(c, open('config.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
P
  echo "Configuração gravada em config.json."
fi

# 3. As fotos: prévias em <dados>/sistema/previa. Os originais só são lidos.
.venv/bin/python importar.py

# 4. O app do Mac (precisa do Swift: xcode-select --install). Sem ele, o app abre no navegador.
navegador() {
  echo "Para usar no navegador, execute na pasta do projeto:"
  echo "  .venv/bin/python app/serve.py   e depois http://localhost:8800"
}
if [[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 13 ]] && xcrun --find swiftc >/dev/null 2>&1; then
  APP="nativo/saida/Magnum.app"
  if ! zsh nativo/monta.sh || [[ ! -x "$APP/Contents/MacOS/magnum" ]] || ! codesign --verify "$APP"; then
    echo "Falha ao montar ou verificar o Magnum.app. Confira as ferramentas da Apple." >&2
    navegador
    exit 1
  fi
  echo "Pronto. O app está em $RAIZ/$APP"
  echo "Arraste para Aplicativos ou para o Dock. Mantenha a pasta $RAIZ no lugar."
else
  echo "A janela nativa requer macOS 13 ou superior e as ferramentas da Apple (xcode-select --install)."
  navegador
fi
echo "Fotos novas: arraste uma pasta para a janela do app, ou ponha na pasta de fotos."
