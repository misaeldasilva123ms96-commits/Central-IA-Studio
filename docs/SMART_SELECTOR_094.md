# Central IA Smart Model Selector · desenvolvimento da 0.9.4

## Linha de base

A versão pública de referência é a 0.9.3. A branch parte de 2e83b42. Antes dos novos testes, a suíte no Windows registrou 797 aprovações e um teste ignorado.

O instalador continua com Qwen3.5 0.8B Q4_K_M. O código em desktop_starter.py mantém o nome, o tamanho e o SHA-256 de referência. A biblioteca e o assistente usam a RAM total utilizável como aproximação para navegação. Sem leitura não há categoria. Acima de 128 GiB a última faixa permanece visível e o orçamento interno continua granular.

| Perfil | Até | Candidatos | Arquivo até |
|---|---|---|---|
| Essencial | 8 GB | 0,5–3B | 4 GiB |
| Intermediário | 16 GB | 1,5–8B | 10 GiB |
| Avançado | 32 GB | 7–20B | 24 GiB |
| Profissional | 64 GB | 14–40B | 50 GiB |
| Especialista | 128 GB | 30–70B ou mais | 96 GiB |

Os filtros são cumulativos. A estimativa conservadora de execução em media_budget.py continua separada. O filtro não aumenta o orçamento nem habilita aceleração. A recomendação do catálogo em chat_recommendations.py compara medições da mesma suíte, hardware e contexto. O catálogo assinado continua sendo validado por model_catalog.py. O [catálogo candidato](CATALOGO_094.md) permanece separado da revisão pública.

## Triagem de modelos ternários

- [LoyalAI/loyal-6gb](https://huggingface.co/LoyalAI/loyal-6gb) apresenta pesos ternários e exige suporte à transformação dos pesos. É preciso confirmar a implementação no motor distribuído.
- [Ternary Bonsai 2.5 27B GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) oferece Q2_0. A indicação de suporte no llama.cpp não comprova o funcionamento no Central Engine incluído.

Ambas as fichas indicam Apache 2.0. Nenhum desses modelos foi baixado, executado, pontuado ou incluído nas recomendações. Em uma máquina de 8 GB, ainda é preciso reservar memória para o sistema, a interface, o contexto e o motor.

## Segunda etapa

O assistente percorre diagnóstico, escolha e confirmação. Usa resultados do catálogo local da mesma revisão e não instala um modelo ou ativa um provedor ao mudar de etapa. O usuário pode adiar a configuração. O estado de instalação indica presença e tamanho do arquivo. A seleção do modelo integrado ainda exige SHA-256 válido.

As abas de Modelos mantêm a seleção dos painéis e aceitam setas, Home e End. O servidor aplica o filtro de tamanho antes de calcular os destaques. Na lista, Recomendado identifica o equilíbrio entre respostas exatas e velocidade no conjunto comparável, Compatível indica elegibilidade, Experimental indica evidência incompleta e Não recomendado indica restrição de memória, disco ou versão do motor. A preferência de velocidade ou qualidade pode destacar outro candidato. A barra de download exibe a velocidade média e o tempo restante quando há medições.

## Avaliação local

O comando abaixo usa somente arquivos confiáveis locais, uma pasta nova para resultados e a CPU. Substitua os caminhos de exemplo. Sem a opção de suíte, o comando preserva as 108 questões anteriores.

```
python -m scripts.benchmark_chat --suite central100-v1 --context 2048 --engine CAMINHO/central-engine-nocuda.exe --out RESULTADOS_NOVOS CAMINHO/modelo.gguf
```

A suíte central100-v1 mede 25 respostas de programação, 20 de lógica, 15 de português, 15 decisões de permissões, 10 de matemática, 10 de leitura de documentos curtos e 5 de instruções. Não executa código gerado nem aciona ferramentas. A correção exata de respostas curtas não equivale à homologação de um agente real ou de contexto longo.

A pontuação experimental reserva 25 pontos à proporção conjunta de acertos em lógica, matemática, documentos e instruções, 20 à programação, 10 à decisão de ferramentas e 10 ao português. Os demais pontos exigem métricas normalizadas de velocidade (15), eficiência (15) e estabilidade (5). Sem essas três medidas ou sem elegibilidade confirmada, não há nota geral. A calibração por hardware e a integração das notas no catálogo estão pendentes.

## Ensaio preliminar no Dell

Dois testes locais independentes com a suíte central100-v1 no Windows, Core i5-7200U, 8 GB, CPU com duas threads, contexto 2.048, temperatura zero, limite de 24 tokens e raciocínio explícito desligado quando disponível. O mesmo Central Engine CPU da 0.9.3 foi usado nas duas execuções. Ambos os arquivos foram conferidos por SHA-256 antes do carregamento.

| Modelo Q4_K_M | Exatas | Carga | Mediana até o primeiro texto | Pico residente do motor | Tokens/s na geração |
|---|---:|---:|---:|---:|---:|
| Qwen3.5 0.8B | 12/100 | 4,55 s | 594 ms | 824 MiB | 17,41 |
| Qwen2.5 0.5B Instruct | 7/100 | 1,00 s | 407 ms | 489 MiB | 25,09 |

A velocidade divide a soma dos tokens pelos tempos de geração dos 100 registros de avaliação do motor, sem incluir o processamento da pergunta. O pico não inclui a interface. As duas execuções tiveram 43 registros com 24 tokens. O protocolo penaliza explicações extras. Não foi registrada a causa de encerramento de cada resposta, portanto não se pode atribuir todos os erros a truncamento. São ensaios de formato curto, sem nota global e sem alteração do catálogo assinado.

| Componente | SHA-256 |
|---|---|
| Central Engine | `9e087e0cca087e918dbb6d778afa6ef6b9140d5407d0b81b4b274664ab05c5ac` |
| Qwen3.5 | `bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517` |
| Qwen2.5 | `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` |

## Pendências de homologação

Validar os demais candidatos individualmente e registrar a revisão, licença, quantização, digest e motor. Testar inferência real antes de atribuir compatibilidade. Medir as 100 questões por modelo e só publicar notas com evidência reproduzível. Completar os controles de transferência e recuperação, o ajuste de inferência, a avaliação de hardware, os rankings por finalidade e a validação física das diferentes categorias. Validar migração, ONEFILE, ONEDIR e instalador antes da distribuição.
