# Avaliação em português do modelo inicial

Teste do código de serviço de ec0dd8bcb9d27dcba4c7ca6443ab99671f26cd2b
no Linux, pela API desktop privada, com Central Engine CPU, duas threads,
temperatura zero, até 128 tokens por resposta e sem ferramentas. A janela Windows
não participou. Cada pergunta abriu uma conversa descartável, exceto as duas
últimas, que compartilharam o histórico. Foram obtidas 24 respostas reais.
Os relatórios [0,5B](qwen-05-pt.json) e [1,5B](qwen-15-pt.json) contêm os
enunciados, as respostas completas, os hashes dos GGUF e as medidas por turno.

| Medida | Qwen2.5 0,5B | Qwen2.5 1,5B |
|---|---:|---:|
| Conhecimento geral com formato pedido | 1/2 | 0/2 |
| Cálculos | 1/2 | 2/2 |
| Interpretação | 2/2 | 1/2 |
| Instruções de formato | 1/2 | 1/2 |
| Conversa em dois turnos | 2/2 | 2/2 |
| Total de respostas curtas exatas | 7/10 | 6/10 |
| Maior RSS do motor ao final de um turno em MiB | 588,8 | 1797,2 |
| Mediana até o primeiro trecho em segundos | 0,29 | 0,58 |
| Tokens gerados por segundo, incluindo preparação | 24,64 | 14,15 |

A comparação exata desconsidera caixa e pontuação final simples fora dos dois
itens de instrução. O modelo maior acertou Júpiter, mas usou uma frase quando
se pediu apenas o nome. Sua resposta sobre o continente americano também não
correspondeu à referência mais específica América do Sul. O menor inventou um
continente amazônico, errou o troco e falhou ao ordenar. Ambos lembraram a cor.

Nos dois itens abertos, avaliados separadamente por leitura, nenhuma versão
cumpriu todos os requisitos. No resumo, o menor afirmou fechamento na quinta
e o maior inventou o horário das 14h. Nos convites, ambos excederam duas frases
e introduziram detalhes ausentes. O menor terminou no meio de uma frase e o
maior inventou data e local. Recomenda-se revisar fatos e cálculos manualmente.

A amostra é pequena, uma execução por modelo, sem garantia de generalização.
Não houve vantagem global clara que justifique trocar o padrão em PCs com 8 GB.
Os valores de RAM são amostras do processo do motor no Linux, sem a janela,
e não representam medições físicas no Dell.

## Reprodução

Use o lançador de desenvolvimento que executa run.py a partir da pasta de
trabalho, com o motor compilado em engine e o GGUF oficial em starter.
O arquivo de saída precisa ser novo.

```bash
python scripts/avaliar_portugues.py /caminho/Studio resultados.json
```

A execução de referência usou Qwen/Qwen2.5-0.5B-Instruct-GGUF na revisão
9217f5db79a29953eb74d5343926648285ec7e67. Para a comparação, uma segunda
árvore temporária usou o mesmo motor e alterou exclusivamente FILENAME,
SIZE e SHA256 em backend/desktop_starter.py para Qwen/Qwen2.5-1.5B-Instruct-GGUF
da revisão 91cad51170dc346986eccefdc2dd33a9da36ead9, arquivo
qwen2.5-1.5b-instruct-q4_k_m.gguf com 1117320736 bytes e SHA-256
6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e.
Isso mantém o mesmo caminho lógico de chat simples para os dois modelos.
O modelo alternativo não é redistribuído.
