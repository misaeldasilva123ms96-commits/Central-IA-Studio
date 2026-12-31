# Catálogo candidato da 0.9.4

A revisão 2 em [chat-v2.json](../catalog/chat-v2.json) é uma proposta para homologação. Os arquivos chat.json e chat.sig continuam atendendo clientes até a 0.9.3. A partir da 0.9.4 a consulta explícita solicita chat-v2.json e chat-v2.sig. Antes da publicação, a assinatura de produção deve ser gerada e verificada para os bytes finais. A cópia local anterior permanece em uso se faltar assinatura ou houver erro. Uma revisão 2 só poderá ser substituída por uma superior.

O campo released dos candidatos registra a data de criação do repositório de distribuição no Hugging Face. validated registra a conferência da fonte, e min_engine indica a versão mínima do Studio para oferta pelo novo catálogo. Esses campos não certificam o motor. A estimativa inicial usa o tamanho do GGUF em MiB, arredondado para cima, mais 384 MiB e uma reserva de 2.048 MiB. O seletor aplica também os limites do perfil. Cada entrada nova permanece sem pontuação até haver medição comparável e homologação.

| Adição | Evidência inicial |
|---|---|
| Qwen3 0.6B Q8_0 | Conversão oficial, SHA-256 e inferência local |
| LFM2.5 1.2B Instruct Q4_K_M | Conversão oficial, SHA-256 e inferência local. Consultar [LFM Open License v1.0](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct/blob/main/LICENSE) antes do uso comercial |
| Qwen3 1.7B Q4_K_M | Arquivo local confere com a conversão Unsloth |
| Qwen2.5 Coder 1.5B Instruct Q4_K_M | Mesma referência SHA-256 da oferta opcional do Studio |
| Qwen3.5 2B Q4_K_M | Arquivo local confere com a conversão de bartowski |
| MiniCPM5 2B Q4_K_M | Arquivo local confere com a distribuição OpenBMB |
| Granite 4.2 3B Q4_K_M | Arquivo local confere com a distribuição IBM |
| Qwen3.5 4B Q4_K_M | Arquivo local confere com a conversão Unsloth |

A revisão candidata mantém Qwen3.5 0.8B e Qwen2.5 0.5B. Não inclui pesos, executáveis, código remoto ou chaves. As origens, revisões e hashes ficam no manifesto. O arquivo local do Ministral não coincidiu com as conversões consultadas. O DeepSeek local coincidiu com a distribuição de bartowski, mas os termos dessa conversão precisam de revisão.

## Ensaio de respostas curtas no Dell

Windows, i5-7200U, 8 GB, CPU com duas threads, contexto 2.048, temperatura zero e 24 tokens de saída. Foi usado o mesmo motor e protocolo [central100-v1](SMART_SELECTOR_094.md) do ensaio anterior. Cada modelo rodou sozinho. Os picos representam o processo do motor, sem WebView2.

| GGUF | Exatas | Carga | Mediana até primeiro texto | Pico | Geração |
|---|---:|---:|---:|---:|---:|
| Qwen3 0.6B Q8_0 | 14/100 | 2,28 s | 562 ms | 797 MiB | 16,90 tokens/s |
| LFM2.5 1.2B Q4_K_M | 19/100 | 1,84 s | 813 ms | 1.236 MiB | 17,56 tokens/s |

Em 15 e 8 respostas, respectivamente, o motor registrou 24 tokens. Explicações extras contam como erro. O ensaio não avalia a qualidade geral do chat e não autoriza substituir o modelo integrado. Decisões sobre ferramentas nas questões são respostas textuais. Nenhum comando sugerido foi executado.

## Investigação dos modelos ternários

Esta é uma análise de arquivos e requisitos, sem inferência de 27B no Dell. O mínimo de pré-teste é o tamanho do arquivo arredondado para MiB mais 2.048 MiB, antes de custos específicos do motor. O Windows no Dell reporta cerca de 8.090 MiB utilizáveis no total. A memória compartilhada da Intel HD 620 já faz parte desse total.

| Distribuição sem MTP | Arquivo em MiB | RAM livre para pré-teste em MiB | Motor informado pelo desenvolvedor |
|---|---:|---:|---|
| [Loyal 6GB](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693) | 5.879 | 7.927 | Revisão específica de llama.cpp com transformação adicional |
| [Bonsai 2.5 27B](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf) PTQ1_0 | 5.717 | 7.765 | Fork PrismML |
| Bonsai PQ2_0 | 6.918 | 8.966 | Fork PrismML |
| Bonsai Q2_0 | 7.318 | 9.366 | llama.cpp com suporte à família e às transformações exigidas |

Nenhum dos quatro atingiu a margem de segurança. A compatibilidade com o Central Engine distribuído permanece pendente. Priorizar o Q2_0 em uma máquina com maior folga de RAM. Avaliar motores modificados somente após revisão independente e de forma isolada. As fichas indicam Apache-2.0 para os pesos. Não se instalou ou executou código desses repositórios.
