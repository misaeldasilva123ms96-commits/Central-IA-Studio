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

## Perfil de conversa para 8 GB

O assistente e a tela Modelos destacam o Qwen3.5 2B Q4_K_M opcional com 7 a 8 GiB utilizáveis, dois núcleos físicos ou mais, AVX2, BMI2, F16C, FMA e pelo menos 4.096 MiB livres. O Qwen3.5 0.8B permanece integrado. A indicação específica usa o arquivo verificado do ensaio local, independentemente da classificação geral do catálogo. Nenhum modelo é baixado ou ativado automaticamente.

No Dell i5-7200U, o 2B concluiu 100 casos de central100-v1 com 24 tokens por resposta, contexto de 2.048, duas threads e lote de 128. Foram 34 respostas exatas e pico observado do processo de 1.911 MiB. A recomendação reserva pelo menos 2.048 MiB adicionais. Não extrapolar para outros arquivos ou contextos.

O Granite 4.2 3B e o Qwen3.5 4B Q4_K_M foram interrompidos durante a carga. A RAM livre caiu de 4.953 para 1.384 MiB e de 4.983 para 1.376 MiB, respectivamente. A queda inclui outros processos. A ferramenta de teste exige pelo menos a queda observada mais 2.048 MiB para cada hash. São pisos de tentativa, sem garantia de sucesso. A proteção interrompe o motor de teste abaixo de 1.536 MiB livres.

Para repetir o ensaio com respostas maiores, usar o módulo scripts.benchmark_chat com --suite central100-v1 --context 2048 --batch 128 --max-tokens 96 e diretório novo. Para uma tentativa separada com os dois modelos maiores, usar --context 1024 --batch 32. O lote reduzido também limita o microlote. Isso pode reduzir buffers, mas o tamanho dos pesos permanece o mesmo. Não misturar pontuações de configurações diferentes.

### Comparação no Dell com 96 tokens por resposta

Mesmos hashes de motor e modelos nas duas rodadas, 100 casos por modelo, temperatura zero, contexto de 2.048, duas threads e lote de 128. O pico é a memória residente observada do motor. A velocidade considera somente a geração.

| Modelo | Exatas 24 → 96 | Limite atingido em 96 | Pico em MiB com 96 | Tokens/s com 96 |
|---|---|---|---|---|
| Qwen3.5 2B | 34 → 34 | 6 | 1.912 | 9,99 |
| MiniCPM5 2B | 34 → 34 | 10 | 2.371 | 9,10 |
| Qwen3 1.7B | 18 → 18 | 31 | 1.890 | 11,52 |

O Qwen3.5 2B usou 459 MiB a menos no pico que o MiniCPM5. Em português foram 6 contra 4 acertos em 15, e nas tarefas de agente foram 12 contra 9 em 15. O MiniCPM5 acertou 5 de 5 em instruções contra 1 do Qwen. A correção por resposta exata não mede toda a qualidade das conversas.

Com 4.881 MiB livres, o pré-teste pulou o Granite e o Qwen3.5 4B. A economia do perfil reduzido continua sem medição.

## Biblioteca da PR 2

Dos 17 registros, sete entram para triagem nesta rodada. SmolLM2 e InternLM2.5 ampliam o chat leve. Phi, Mistral e Ministral são candidatos para instruções. DeepSeek e GLM são candidatos para raciocínio. Revisões e hashes estão no JSON. A conferência de metadados não comprova execução.

A comparação local inclui também o Qwen3.5 0.8B integrado (12/100, 824 MiB, 14,13 tokens/s). O equilíbrio maximiza o menor dos dois índices relativos de velocidade e acertos. Empates favorecem menor pico. O limite de RAM considera o pico mais 2.048 MiB. O perfil do catálogo só admite exceção ao filtro genérico de tamanho para a mesma identidade, tamanho e SHA-256 do piloto em máquinas com pelo menos 7 GiB utilizáveis. A comparação local não altera a pontuação assinada. Ferramentas aguardam ensaios de execução.

Em Meus modelos, ocultar retira a entrada da lista e preserva os arquivos. Restaurar desfaz a escolha. Cancelar mantém o arquivo parcial para retomada quando suportada pela origem. A instalação verifica o hash final. O destino opcional é uma subpasta de uma biblioteca local cadastrada.

### Fontes adicionais em avaliação

Estes projetos ficam fora da instalação automática. Antes de incluí-los é necessário revisar a licença aplicável ao arquivo, confirmar o formato e testar a tarefa no motor. Visão e documentos exigem ainda validar os componentes auxiliares.

| Fonte em revisão fixa | Licença declarada | Finalidade a testar |
|---|---|---|
| [bartowski/Falcon3-1B-Instruct-GGUF](https://huggingface.co/bartowski/Falcon3-1B-Instruct-GGUF/tree/9e280a1e3b7f287edb7248042e3d14f893227b21) | other | chat leve |
| [bartowski/Llama-3.2-1B-Instruct-GGUF](https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/tree/067b946cf014b7c697f3654f621d577a3e3afd1c) | llama3.2 | chat |
| [ggml-org/gemma-3-4b-it-GGUF](https://huggingface.co/ggml-org/gemma-3-4b-it-GGUF/tree/d0976223747697cb51e056d85c532013931fe52e) | gemma | instruções |
| [LiquidAI/LFM2-1.2B-Tool-GGUF](https://huggingface.co/LiquidAI/LFM2-1.2B-Tool-GGUF/tree/e7ec4149433c75d4bb53a0742ee1ebde7fcbd183) | other | ferramentas |
| [LoyalAI/loyal-6gb](https://huggingface.co/LoyalAI/loyal-6gb/tree/5a1e0aadca6e25468146e0ef18e1f191102de693) | apache-2.0 | arquitetura experimental |
| [NousResearch/Hermes-3-Llama-3.1-8B-GGUF](https://huggingface.co/NousResearch/Hermes-3-Llama-3.1-8B-GGUF/tree/307a5dfb59aa38d88b6cfd32f44b8ad7c1da9fb8) | llama3 | agente |
| [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf) | apache-2.0 | quantização ternária |
| [Qwen/Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct/tree/89644892e4d85e24eaac8bacfd4f463576704203) | apache-2.0 | visão e documentos |
| [TucanoBR/Tucano-2b4-Instruct](https://huggingface.co/TucanoBR/Tucano-2b4-Instruct/tree/fa186b3507acd65ee859956e31ee3e11f81fe726) | apache-2.0 | português brasileiro |
| [unsloth/gemma-3-1b-it-GGUF](https://huggingface.co/unsloth/gemma-3-1b-it-GGUF/tree/f0b45be0aac41bd6a100a4b5734cad5f67255bfb) | gemma | instruções |
