# Manual do Magnum

O caminho é sempre o mesmo: **as fotos chegam, você escolhe, monta o álbum, ajusta e revela.**
Cada passo grande tem uma instrução curta, que aparece na tela uma vez só. Este manual tem as mesmas instruções, com um pouco mais de detalhe.

Os originais nunca são alterados. Tudo o que você faz no app se desfaz com <kbd>⌘Z</kbd>.

---

## 1. O arquivo

Na instalação você escolheu uma **pasta de fotos**. Ela é a base de tudo.

- Cada pasta com fotos dentro vira um **lote**.
- Organize como quiser: por ano (`2026/Praia`), por assunto (`Japão`) ou as duas coisas.
- O ano de cada lote sai do caminho (uma pasta `2026`). Sem ano no caminho, sai da data da primeira foto.

**Para trazer fotos novas**, há dois jeitos. Os dois dão no mesmo:
- arraste uma pasta do Finder para a janela do Magnum, fora de qualquer lote. As fotos são **copiadas** para a pasta de fotos, num lote com o nome da pasta;
- ou coloque a pasta direto na pasta de fotos, pelo Finder. O app importa sozinho da próxima vez que abrir.

Enquanto as prévias são feitas, um aviso embaixo mostra o andamento.

## 2. Lotes

- Clique num ano, depois num lote.
- Arraste fotos de um lote para outro para mudar de lugar.
- Arraste um lote em cima de outro para juntar os dois: a festa feita em dois cartões, a viagem com dois lugares.
- Fotos soltas do Finder, arrastadas em cima de um lote, entram nele.
- **Agrupar** divide um lote grande por dia, por pasta ou por momento.

## 3. Triagem

Uma foto por vez, para decidir rápido. Abra um lote e aperte <kbd>T</kbd>.

| Tecla | |
|---|---|
| <kbd>→</kbd> | fica (selecionada) |
| <kbd>←</kbd> | sai (descartada, mas continua na prova de contato) |
| <kbd>R</kbd> | remove (nem na prova de contato) |
| <kbd>⌫</kbd> | volta uma foto |
| <kbd>Esc</kbd> | para |

Nada é apagado do disco. Descartar é só uma etiqueta.

## 4. Álbum

- Arraste um lote para a coluna **Álbuns**: as selecionadas viram o álbum.
- Arraste para pôr em ordem. <kbd>C</kbd> abre um capítulo.
- **Páginas com várias fotos:** escolha de 2 a 9 fotos seguidas e aperte <kbd>M</kbd>. Aperte de novo para trocar a forma (par, tríptico, quadro, mosaico). Elas saem juntas na mesma página do livro.
- Um volume tem até 60 fotos. Passou disso, o app sugere dividir pelos capítulos.

## 5. Ajustes

Abra uma foto grande e aperte <kbd>E</kbd>.

- Cor ou preto e branco, luz, contraste, horizonte e corte.
- Segure <kbd>\</kbd> para ver o original.
- <kbd>⌘⇧C</kbd> copia o ajuste. <kbd>⌘⇧V</kbd> cola nas fotos selecionadas.

O ajuste fica guardado no app. O arquivo original não muda.

## 6. Laboratório

Com o álbum pronto, mande para o **Laboratório**.

- **Revelar** faz o livro em PDF: capa com o seu nome, as fotos na ordem, os capítulos, as páginas montadas e a prova de contato no fim. Precisa do Google Chrome instalado. Sem ele, sai um PDF simples.
- **Ampliar** faz as fotos em alta, a partir dos originais, prontas para imprimir.

Tudo sai em `<dados>/LABORATORIO/<nome do álbum>/`.

## 7. Estante

Os álbuns revelados, um livro por lombada, separados por ano. Clique para folhear.

---

## O editor (opcional)

Se você usa o Claude Code, ele pode propor a abertura, a ordem, os capítulos e os cortes de um álbum. A proposta aparece no botão **Editor** do álbum e só vale se você aceitar. Veja [EDITOR.md](EDITOR.md).

## Perguntas

**Onde ficam as minhas fotos?** Onde já estavam. O Magnum lê a pasta de fotos e guarda só prévias pequenas na pasta de dados.

**Posso mudar a pasta de fotos?** Pode. Edite `fotos` em `config.json` e abra o app de novo.

**Troquei de Mac.** Copie a pasta de fotos e a pasta de dados, instale o Magnum e aponte as duas em `config.json`.

**Quero ver as instruções de novo.** Elas aparecem uma vez só. Estão todas neste manual.
