# Motor adaptativo · 0.9.4 em desenvolvimento

Em **Modelos → Meus modelos**, selecione um GGUF de conversa, escolha o perfil e clique em **Iniciar**. Confira a prévia antes de confirmar. Cancelar a prévia preserva os valores atuais. A escolha vale para a inicialização em questão. O primeiro acesso continua usando o modelo integrado e este fluxo não envia mensagens para APIs.

| Perfil | Threads máximas | Contexto máximo | Lote máximo | Limite de saída | Cache adicional máximo | Compactação |
|---|---:|---:|---:|---:|---:|---:|
| Personalizado (padrão) | manual | manual | manual | manual | manual | manual |
| Econômico | 2 | 2048 | 32 | 384 | 0 MiB | 65% |
| Rápido | 6 | 2048 | 128 | 512 | 0 MiB | 75% |
| Equilibrado | 6 | 4096 | 128 | 768 | 64 MiB | 80% |
| Alta qualidade | 8 | 8192 | 128 | 2048 | 128 MiB | 85% |
| Desempenho máximo | 16 | 8192 | 512 | 1536 | 256 MiB | 80% |

Os nomes expressam objetivos. Não há garantia de velocidade ou qualidade. O plano limita threads aos núcleos físicos, conserva uma margem para a interface e limita a resposta a metade do contexto. Econômico reduz animações, desativa o reaproveitamento de prompt e consulta métricas a cada 12 segundos em vez de 4. Para sair desse modo, reinicie o motor com outro perfil.

## Memória e concorrência

A estimativa soma modelo e projetor identificado, reserva de 2048 MiB para o sistema, 256 MiB de base, margem de 1 MiB por item do lote, cache adicional e provisão de KV de 128 KiB por token (256 KiB em f16 ou bf16). O consumo real depende da arquitetura, das páginas residentes e do runtime. Um projetor de tamanho desconhecido exige confirmação de risco. A RAM é conferida de novo antes da partida. Se a margem cair após a prévia, abra uma nova prévia. Não há redimensionamento durante a resposta.

Com menos de 2048 MiB restantes após arquivos e reserva, os perfis automáticos limitam contexto a 2048, lote a 128 e cache adicional a zero. A partir de 4096 MiB restantes, Alta qualidade usa f16. Nos demais casos os planos automáticos usam q8_0 e Flash Attention. Somente o Central Engine recebe o argumento de cache adicional.

O carregamento usa os bloqueios de geração e ciclo de vida. A fila multimídia dá uma janela de 100 ms às solicitações interativas antes de disputar o motor. Não interrompe uma tarefa que já começou.

O descarregamento é opcional, desativado inicialmente. O Studio verifica a cada 30 segundos se o processo que iniciou já ficou pronto e continua ocioso. Tarefas que usam o bloqueio de geração reiniciam a contagem. Um servidor iniciado fora do Studio permanece intacto. Após descarregar, inicie o modelo manualmente. A retomada automática após pausa multimídia conserva o perfil e o prazo.

Em caso de encerramento inesperado, consulte Monitoramento e confira RAM disponível, paginação e logs. Tente o perfil Econômico ou um GGUF menor. Uma nova partida fecha o registro da execução anterior. Não há reenvio automático de mensagens.

## Aceleração

O [build atual](../engine/CMakeLists.txt) desativa CUDA, Vulkan, SYCL e Metal. O [lançador](../engine/src/main.cpp) aceita zero camadas GPU. O suporte Vulkan do motor multimídia não demonstra suporte no chat. Os perfis automáticos usam CPU. Um KoboldCpp compatível mantém seus controles manuais em Personalizado. Uma variante acelerada precisaria de binário verificado, validação de drivers, orçamento de VRAM separado da RAM compartilhada e comparação de estabilidade com a CPU. Nenhuma variante foi instalada ou homologada aqui.
