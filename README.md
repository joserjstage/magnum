<img src="app/logo.svg" width="64" alt="">

# Magnum

Um arquivo de fotografia para o Mac. Você aponta a pasta das suas fotos, escolhe, junta em álbuns, põe em ordem e revela cada álbum como um livro em PDF, com a prova de contato no fim.

Tudo roda no seu computador. As fotos não sobem para lugar nenhum, e os originais nunca são alterados.

## O caminho de uma foto

O passo a passo está no [MANUAL.md](MANUAL.md). No app, cada passo grande mostra uma instrução curta, uma vez só.

1. **Lotes.** Cada pasta de fotos vira um lote, separado por ano. Para trazer fotos novas, arraste uma pasta do Finder para a janela.
2. **Triagem.** Uma foto por vez: fica, sai ou fica para depois.
3. **Álbum.** As escolhidas viram um álbum. Arraste para ordenar, crie capítulos, monte páginas com várias fotos (de 2 a 9).
4. **Ajustes.** Cor ou preto e branco, luz, contraste, horizonte e corte. O original fica intacto.
5. **Laboratório.** Revelar gera o livro em PDF. Ampliar gera as fotos em alta, prontas para imprimir.
6. **Estante.** Os álbuns revelados, um livro por lombada.

## Instalar no Mac

Use Python 3.10 ou mais recente e internet durante a instalação. Confira a versão no Terminal com `python3 --version`. Se necessário, [instale o Python](https://www.python.org/downloads/macos/).

Para a janela própria, use macOS 13 ou superior e instale as ferramentas da Apple com `xcode-select --install`. Aguarde a conclusão antes de continuar. Para gerar o livro completo com prova de contato, instale Google Chrome, Chromium, Chrome Canary ou Microsoft Edge em Aplicativos. Sem um navegador compatível, o Magnum gera um PDF simples.

### Se você baixou o ZIP

1. Descompacte o ZIP e mova a pasta para um lugar permanente, como Documentos.
2. Abra o Terminal, digite `cd ` com um espaço no fim, arraste a pasta descompactada para o Terminal e pressione Enter.
3. Execute `zsh instalar.sh`.

### Se você usa Git

```bash
git clone https://github.com/joserjstage/magnum.git magnum
cd magnum
zsh instalar.sh
```

### Primeira abertura

Informe o nome do arquivo, o autor, a pasta dos originais e a pasta de dados. Pressione Enter para aceitar cada sugestão. Prefira uma pasta com as fotos que quer organizar. A primeira importação percorre todas as subpastas e pode demorar.

O instalador cria o ambiente Python em `.venv` e salva as escolhas em `config.json`. Por padrão, os dados ficam em `~/Library/Application Support/Magnum`. Para abrir essa pasta no Finder, pressione ⌘⇧G e cole o caminho.

Se a compilação terminar com sucesso, arraste `nativo/saida/Magnum.app` para Aplicativos ou para o Dock. **Mantenha a pasta do projeto no lugar.** A janela usa o código e o Python dessa pasta. Se mover a pasta, recrie o ambiente virtual no novo local, rode o instalador novamente e substitua o app em Aplicativos.

Para usar pelo navegador, execute `.venv/bin/python app/serve.py` na pasta do projeto, mantenha o Terminal aberto e acesse [localhost:8800](http://localhost:8800). Use Ctrl+C para encerrar.

### Se você já usa o Magnum

Feche o aplicativo e faça uma cópia de segurança de `config.json` e da pasta de dados. Atualize o código na mesma pasta e execute `zsh instalar.sh`. O instalador mantém a configuração existente. Se copiou o aplicativo para Aplicativos, substitua-o pela nova compilação.

Mesmo se os dados estiverem dentro da pasta de fotos, a importação ignora `<dados>/sistema/previa` e `<dados>/LABORATORIO`. O índice é reconstruído sem os lotes gerados por engano. Os arquivos antigos permanecem no disco. Confira álbuns que usavam fotos desses lotes antes de qualquer limpeza. Não apague a pasta de prévias, pois ela também contém o estado dos álbuns.

## Formatos

JPEG, PNG, TIFF, HEIC (iPhone) e RAW (DNG, CR2, CR3, NEF, ARW, RAF, RW2, ORF).

## Onde fica cada coisa

| | |
|---|---|
| Os originais | onde já estão. O Magnum só lê. |
| Prévias e estado | `<dados>/sistema/previa/` |
| Livros e ampliações | `<dados>/LABORATORIO/` |

O estado do app (`_arquivo.json`) guarda cópias em `_arquivo_hist/`. Para levar o trabalho a outro Mac, copie a pasta de dados.

## O editor (opcional)

O app não tem IA dentro. Se você usa o [Claude Code](https://claude.com/claude-code), ele pode fazer o papel de editor: olha o álbum em folhas de contato e propõe abertura, ordem, capítulos e cortes. A proposta aparece no app e só vale se você aceitar. Veja [EDITOR.md](EDITOR.md).

## Testes

```bash
for t in tests/test_*.py; do .venv/bin/python $t || break; done
```

Alguns testes usam o Node. Os que geram PDF usam o Google Chrome, se houver.

## Licença

MIT. Veja [LICENSE](LICENSE).
