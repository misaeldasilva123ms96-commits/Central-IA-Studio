# Matriz pública de compatibilidade

|Ambiente|Evidência|Resultado e limite|
|---|---|---|
|Dell Inspiron 5566, Windows 11, i5-7200U, HD 620, 8 GB|Físico, 0.8.4|Qwen 0,5B, ferramentas, anexos e atualização 0.8.3 → 0.8.4 testados. Wan 256 × 256 × 5 bloqueado por RAM livre em CPU e Vulkan.|
|Mesmo Dell, 0.9.0 interna|Físico, perfil de teste|2,68 s até o primeiro token num chat curto. 16,81 s no agente. Medições individuais, sem garantia de velocidade.|
|8, 16, 32 e 64 GB, CPU, GPU compartilhada e dedicada|[Simulação](../../tests/test_hardware_profiles.py)|Cobertura de recomendações. Não mede inferência em GPUs reais.|
|Windows Server 2022|[Executor virtual do CI](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/51026917791)|ONEFILE, ONEDIR e Setup. Teste Wan curto em CPU. Não comprova vídeo no Dell.|
|Ubuntu 24.04|WSL e [CI](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/51026917755)|Regressão de software. Não há certificação desktop Linux.|

## Memória no Dell, 0.8.4

Amostras de maior RSS em três janelas, incluindo WebView2, gerenciador, motor e filhos. RSS pode somar páginas compartilhadas repetidas. A memória exclusiva conta páginas privadas residentes. Os valores são observações do mantenedor.

|Estado|RSS total (MiB)|Exclusiva (MiB)|
|---|---:|---:|
|Sem modelo|571,0|204,3|
|Qwen 0,5B carregado|1.008,7|285,4|
|Durante resposta|1.093,0|339,1|

Para repetir, use uma pasta nova, registre versão, RAM disponível, modelo, quantização, contexto e threads. Meça a árvore completa em repouso, com modelo pronto e durante “Liste 30 cidades brasileiras em ordem alfabética”. Anote intervalo e duração da amostra. Não force mídia se o diagnóstico recusar.

Envie apenas o que quiser em [Discussions](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/discussions). Sugestão de formato: versão, SO, CPU, GPU, RAM, modelo, tarefa, resultado, tempo e método. Não inclua identificadores, chats, documentos ou capturas com nomes. Marcar relatos externos como autodeclarados até reprodução. O Studio não envia esses dados automaticamente.
