# Preparação Desktop 0.8 no Dell

## Chat

i5-7200U, 8 GB, CPU, Central Engine do build b7e00dd, modelos Q4_K_M locais, duas threads, contexto 1024, batch 32, temperatura zero, streaming e seis perguntas independentes. A pontuação exige o conteúdo e o formato curto solicitado. TTFT é a mediana até o primeiro trecho. Pico é a memória residente do motor observada.

|Modelo|Acertos inicial → curto|TTFT inicial → curto|Pico MiB|Carga curta|
|---|---|---|---|---|
|Qwen2.5 Instruct 0,5B|3 → 4|344 → 375 ms|480|1,83 s|
|Qwen2.5 Coder Instruct 1,5B|5 → 6|829 → 727 ms|1623|11,16 s|
|Qwen2.5 Coder Instruct 3B|interrompido|sem resposta|3189|587 MiB livres|

A segunda rodada usou instrução curta em português e penalidade de repetição 1. O 0,5B acertou 17 + 26 nas duas rodadas. Para 20 reais menos 7, respondeu 7 na primeira e 13 na segunda. Ainda errou a cor do céu e desrespeitou um pedido de resposta curta. Não há evidência de quebra do template nativo GGUF. Os modelos têm especializações distintas e as duas intervenções não foram isoladas. A amostra não demonstra precisão matemática geral. Use a calculadora para conferir valores.

Mantemos 0,5B para início offline e menor pressão de memória. O 1,5B externo é preferível para essas tarefas curtas com RAM disponível. O modo Preciso aplica temperatura zero e penalidade neutra. O texto padrão usa português brasileiro e mantém pedidos em outros idiomas. Configurações personalizadas continuam disponíveis.

## Atualização

Na janela real, duas versões instrumentadas da árvore de desenvolvimento usaram um transporte local que simula o GitHub e uma chave Ed25519 descartável. A oferta automática apareceu nos dois temas. Mais tarde manteve o botão acessível. A primeira tentativa falhou de propósito na leitura do ZIP e manteve a base. Tentar novamente transferiu apenas studio-app.zip (47,5 MiB) além dos manifestos. A captura visual intermediária foi interrompida. A confirmação de 0.8.2 apareceu após reinício e o chat reconectou. A árvore instalada passou na verificação, o SQLite no integrity_check e os hashes das tabelas de teste coincidiram, incluindo oito conversas, dezesseis mensagens, extensões, MCP e galeria. Falhas de processo antes e após o sinal de janela são simuladas nos testes automatizados. Ainda falta a cadeia completa com release e assinaturas reais.

## Mídia

O histórico local registra sucesso anterior com Vulkan a84dbfc1c, 256 × 256, cinco quadros, oito passos em 552,8 s. A falha com Vulkan 5f88a89e8 e a falha CPU ocorreram após codificação de texto, apesar de aproximadamente 3,7 GiB disponíveis no início. O encoder UMT5 sozinho ocupa 3.655.145.312 bytes em disco. Mapeamento de arquivos, orçamento do motor, GPU integrada e concorrência afetam a memória utilizável. O hash diferente impede atribuir causalidade apenas à RAM. O novo perfil Wan leve reduz passos para dois e threads para duas. Isso não elimina o custo fixo do encoder. Descarregue o chat antes do teste. O supervisor interrompe o motor de geração se observar menos de 512 MiB disponíveis. Vídeo permanece experimental.

## Ensaios experimentais 0.8.1 e 0.8.2

A biblioteca oferece o [Qwen2.5 Coder Instruct 1,5B Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) em Apache 2.0. Revisão f86cb2c1fa58255f8052cc32aeede1b7482d4361, 1.117.320.768 bytes e SHA-256 cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046. A recomendação considera núcleos físicos, RAM total e disponível e a presença de GPU com pouca memória dedicada. O limiar é heurístico. O motor de texto usa a configuração escolhida pelo usuário. Detecção de GPU pelo Studio Multimídia não garante aceleração do chat.

A instalação solicitada procura o mesmo SHA-256 nas pastas cadastradas antes de baixar. A consulta parcial anônima ao endereço oficial retornou HTTP 206, o tamanho esperado e a identificação GGUF. O ensaio no Dell verificou e reutilizou o modelo existente sem duplicá-lo. O fluxo de rede completo foi testado com respostas simuladas. Um download em local novo usa a pasta chat-packages do perfil. Arquivos externos permanecem nas pastas originais.

Na amostra ampliada de 12 perguntas no Dell, 0,5B obteve 7 acertos e Coder 1,5B obteve 11. Os dois erraram a ordem das operações em 3 + 4 × 5. Outro conjunto de perguntas no CI da versão anterior teve resultados diferentes. Não há garantia de acerto. Para cálculos, confira o resultado com a calculadora local.

### Perfis de vídeo e memória

|Faixa nominal de RAM|Perfil automático|Quadros|Passos|
|---|---|---|---|
|8 GB|Amostra 192 × 192|5|8|
|16 GB|Teste rápido 256 × 256|9|8|
|32 GB|Equilibrado 384 × 256|33|20|

O perfil automático pausa somente o motor de texto gerenciado pelo Studio e tenta retomá-lo com o modelo e parâmetros anteriores se houver folga. Um servidor externo exige intervenção do usuário ou permissão prévia de concorrência. A base de conversas permanece salva. O cache de inferência em RAM é reconstruído. A fila executa uma geração por vez. Em baixa memória, o Studio usa mapeamento de pesos, reduz a pré-busca e desliga o cache de condicionamento conforme suporte da CLI. A ordem interna de carregamento é definida pelo motor. Nenhum parâmetro de qualidade de um perfil manual é reduzido silenciosamente.

A estimativa reserva 3 GiB para o estágio de texto, 768 MiB para o sistema e uma margem variável de grafo por área e número de quadros. Não mede o orçamento interno de cada dispositivo. Em 0.8.2 há duas conferências, antes de ler os pesos e antes do processo nativo. O monitor também interrompe o processo próprio se observar menos de 768 MiB livres durante a geração.

No Dell de 8 GB, o ensaio isolado de 0.8.1 liberou o chat e atingiu 3.145 MiB livres. O pedido de 192 × 192 foi recusado por memória em 44,3 s. Com a nova ordem de 0.8.2 e até 3.119 MiB livres, a recusa ocorreu em 2,9 s. As duas sessões reconectaram o mesmo modelo com o mesmo perfil. Não houve inferência Wan nessas recusas. O sucesso histórico em 256 × 256 continua sem reprodução recente.

O ensaio anterior com o mesmo motor Vulkan a84dbfc1c e oito passos, sem pré-busca, falhou ao pedir 311.431.232 bytes com orçamento de 94.126.080 bytes. No perfil leve, a codificação do WebM em 192 × 192 passou, porém o quadro observado tinha ruído e não representava a cena solicitada. O SD 1.5 produziu imagens reconhecíveis a 256 × 256 em 100,5 s com Vulkan e 174,6 s com CPU. O mínimo de RAM livre foi 879 MiB e 2.185 MiB, respectivamente. As duas faixas maiores de RAM têm testes de lógica, sem homologação física neste Dell.
