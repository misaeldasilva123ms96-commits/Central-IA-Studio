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
