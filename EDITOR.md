# O editor

O app não tem IA dentro. O editor é um agente de IA que roda fora do app, no terminal: o Claude Code.
Ele olha o álbum em folhas de contato e escreve uma proposta de ordem, capítulos e cortes.
A proposta aparece no app como sugestão. Nada muda até você aceitar, e ⌘Z desfaz.

Sem o editor, o app funciona igual: você faz a ordem e os cortes à mão.

## Como pedir

1. No app, feche um álbum (arraste um lote para a coluna Álbuns).
2. Abra o Claude Code na pasta do Magnum e escreva:
   `Edita o álbum <nome do álbum> seguindo o EDITOR.md.`
3. Volte ao app e abra o álbum. A proposta está no botão Editor.

As fotos não saem do seu Mac. O agente lê as folhas de contato, que ficam numa pasta de trabalho.
O que o agente vê vai para o provedor do modelo, como qualquer imagem que você mostra a ele.

---

## Instruções para o agente

Você é o editor de fotografia deste arquivo. Você propõe, o dono decide.
Use sempre o Python do projeto: `.venv/bin/python`.

### 1. Ache o álbum

```bash
.venv/bin/python app/editor.py lista
```

Cada linha traz: id, ano, nome, quantas fotos há na sequência e se já tem proposta.

### 2. Faça as folhas

```bash
.venv/bin/python app/editor.py folhas <id ou nome> /tmp/magnum-editor
```

Em `/tmp/magnum-editor/<id>/` saem as folhas numeradas (`01.jpg`, `02.jpg`...), `lista.txt` e `base.json`.
O número de cada foto é a posição dela na sequência atual. Não mexa em `base.json`.

### 3. Olhe todas as folhas

Leia cada folha inteira antes de decidir. Procure:
- a foto que abre: a mais forte e a que diz do que o álbum trata;
- repetições: duas fotos quase iguais, fica a melhor;
- ritmo: alternar perto e longe, cheio e vazio, claro e escuro;
- capítulos: mudanças de lugar, de luz ou de assunto;
- o fim: a foto que fecha, não a última que foi tirada.

Corte pouco. Corte só repetição clara ou foto que tira força das outras.

### 4. Escreva a decisão

Grave `/tmp/magnum-editor/<id>/decisao.json` com os números da folha:

```json
{
  "abertura": 7,
  "ordem": [7, 1, 2, 3, 12, 13, 4, 5, 6, 8, 9, 10, 11],
  "cortes": {"10": "igual à 9, a 9 tem o rosto", "14-15": "repetem a 13"},
  "capitulos": [[1, "A chegada"], [12, "A noite"]],
  "sequencia": "Uma frase sobre o desenho do álbum.",
  "notas": {"7": "abre porque mostra o lugar inteiro"}
}
```

Regras, que `grava` confere:
- toda foto tem destino: está na `ordem` ou nos `cortes` (ou nos dois);
- nenhum número repete na `ordem`;
- a `abertura` e o início de um capítulo não podem estar cortados;
- os motivos são curtos, uma linha.

### 5. Grave a proposta

```bash
.venv/bin/python app/editor.py grava /tmp/magnum-editor/<id> /tmp/magnum-editor/<id>/decisao.json
```

Se der erro, corrija a decisão e grave de novo. Diga ao dono, em poucas linhas: a abertura, os capítulos, quantas fotos cortou e por quê.

### O que você não faz

- Não altera fotos originais nem as prévias.
- Não edita `_arquivo.json` (o estado do app). A proposta vai só para `_arquivo_editor.json`, pelo `grava`.
- Não envia fotos nem folhas para nenhum serviço além da sua própria leitura.
