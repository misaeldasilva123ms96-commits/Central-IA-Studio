# Central IA Smart Model Selector · desenvolvimento da 0.9.4

## Linha de base

A versão pública de referência é a 0.9.3. A branch parte de 2e83b42. Antes dos novos testes, a suíte no Windows registrou 797 aprovações e um teste ignorado.

O instalador continua com Qwen3.5 0.8B Q4_K_M. O código em desktop_starter.py mantém o nome, o tamanho e o SHA-256 de referência. A biblioteca local continua oferecendo perfis personalizados e importação de GGUF. O Coder é uma opção para programação. Seu download requer confirmação.

## Primeira etapa

A biblioteca e o assistente usam o mesmo resumo local. A RAM utilizável reportada pelo sistema pode ser menor do que a instalada. A categoria de navegação usa uma aproximação baseada na RAM total utilizável. Computadores acima de 32 e abaixo de 64 GiB ficam na categoria de 32. Se a memória total for desconhecida, o resumo não atribui categoria.

| Categoria | Referência | Filtro por tamanho do GGUF |
|---|---:|---:|
| Ultra leve | 4 GB | até 1 GiB |
| Forte e leve | 8 GB | até 4 GiB |
| Equilibrado | 16 GB | até 10 GiB |
| Forte e pesado | 32 GB | até 24 GiB |
| Máxima inteligência | 64 GB ou mais | até 50 GiB |

Os filtros são cumulativos. A estimativa conservadora de execução em media_budget.py continua separada. O filtro não aumenta o orçamento nem habilita aceleração. A recomendação do catálogo em chat_recommendations.py compara medições da mesma suíte, hardware e contexto. O catálogo assinado continua sendo validado por model_catalog.py. Nenhuma alteração de catálogo ou modelo acompanha esta etapa.

## Triagem de modelos ternários

- [LoyalAI/loyal-6gb](https://huggingface.co/LoyalAI/loyal-6gb) apresenta pesos ternários e exige suporte à transformação dos pesos. É preciso confirmar a implementação no motor distribuído.
- [Ternary Bonsai 2.5 27B GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) oferece Q2_0. A indicação de suporte no llama.cpp não comprova o funcionamento no Central Engine incluído.

Ambas as fichas indicam Apache 2.0. Nenhum desses modelos foi baixado, executado, pontuado ou incluído nas recomendações. Em uma máquina de 8 GB, ainda é preciso reservar memória para o sistema, a interface, o contexto e o motor.

## Pendências de homologação

Validar os demais candidatos individualmente e registrar a revisão, licença, quantização, digest e motor. Testar inferência real antes de atribuir compatibilidade. Medir as 100 questões por modelo e só publicar notas com evidência reproduzível. Completar os controles de transferência e recuperação, o ajuste de inferência, a avaliação de hardware, os rankings por finalidade e o assistente em etapas. Comparar a interface com as prévias em diferentes tamanhos de tela. Validar migração, ONEFILE, ONEDIR e instalador antes da distribuição.
