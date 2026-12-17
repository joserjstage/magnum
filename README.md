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

## Instalar

Precisa de um Mac com Python 3.10 ou mais novo.
Para a janela própria do app, precisa também das ferramentas de linha de comando da Apple (`xcode-select --install`).

```bash
git clone <endereço deste repositório> magnum
cd magnum
./instalar.sh
```

O instalador:
- cria um ambiente Python só do projeto (`.venv`) e instala as bibliotecas;
- pergunta o nome do arquivo, o seu nome (vai na capa dos livros), a pasta das fotos e onde guardar o trabalho;
- faz as prévias de todas as fotos (pode levar um tempo na primeira vez);
- monta o `Magnum.app` em `nativo/saida/`. Arraste para Aplicativos ou para o Dock.

As respostas ficam em `config.json`. Para mudar, edite esse arquivo ou apague e rode `./instalar.sh` de novo.

Fotos novas entram sozinhas: o app importa o que mudou na pasta de fotos toda vez que abre.

Sem a janela própria, o app abre no navegador: `.venv/bin/python app/serve.py` e depois `http://localhost:8800`.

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
