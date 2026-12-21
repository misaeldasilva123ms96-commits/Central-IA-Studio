# Manual do Central IA Studio 0.8.4 para Windows x64

## Antes de instalar

Use o Windows x64 a partir do build 17763 com .NET Framework 4.8 e WebView2. Prefira Windows 11 com suporte de segurança ativo. O motor de chat integrado exige AVX2, FMA, F16C e BMI2. O perfil mínimo de referência para chat é de dois núcleos e 8 GB de RAM. Reserve espaço para a instalação, a versão anterior, o download temporário, o backup e os modelos escolhidos. A memória livre no momento da tarefa é mais importante que a capacidade anunciada.

| Máquina | Comece com | Mídia experimental |
|---|---|---|
| 8 GB, CPU ou GPU integrada | Qwen 0,5B, 2 threads, contexto de 1.024 a 2.048 tokens | Imagem pequena. Sem garantia de vídeo |
| 16 GB, 4 núcleos ou mais | Coder 1,5B ou GGUF dentro da estimativa, até 4.096 tokens | Teste rápido se houver pelo menos 6 GiB livres |
| 32 GB ou mais | GGUF conforme a RAM livre, até 8.192 tokens | Perfil equilibrado com 6 núcleos, 12 GiB livres, GPU com 6 GiB dedicados e backend observado |

Essas indicações não certificam todas as máquinas. GPU com menos de 2 GiB dedicados recebe limites conservadores. Memória compartilhada consome a RAM do Windows. O orçamento da sonda DXGI não representa a capacidade interna do Wan. Dispositivo enumerado não garante inferência. Sem GPU, escolha CPU. Para trocar de backend, confirme o suporte pelo diagnóstico.

## Primeiro uso

1. Faça backup em Configurações e feche todas as instâncias. Para versões antigas, siga o [guia de migração](MIGRACAO_DE_DADOS.md). Não sobrescreva uma base existente.
2. Compare o resultado de `Get-FileHash .\CentralIAStudio-Setup-0.8.4-x64.exe -Algorithm SHA256` com o SHA-256 publicado. O Setup experimental ainda está sem Authenticode. Interrompa em caso de bloqueio.
3. Execute o Setup e abra o Studio. No perfil novo, aguarde a conexão com o Qwen integrado. Experimente uma conversa local antes de habilitar internet.
4. Em Modelos, expanda Perfil de hardware. Os limites para GGUF estimam o tamanho do arquivo, sem garantia para arquiteturas, contextos ou quantizações diferentes. Adicione a pasta do modelo existente, selecione o arquivo e ajuste contexto e threads se necessário. O Coder é opcional e o download requer confirmação.
5. Para anexar um documento, use o botão de arquivos. Verifique a resposta e as fontes. Para interromper a geração, use Parar. No agente, revise o plano antes de autorizar alterações. Importe apenas plugins confiáveis e confirme individualmente conexões MCP.
6. Em Studio Multimídia, importe ou baixe os pesos com atenção às licenças. Comece pelo perfil automático. Escolher um perfil manual preserva o controle dos parâmetros. O gerenciamento automático pode pausar o modelo local e retomar a sessão. Não encerra um motor externo. Se a memória for insuficiente, feche aplicativos dispensáveis ou continue no chat. Confira o resultado na galeria.
7. Em Configurações, escolha o canal de atualizações. O estável ignora pré-releases. Para homologação, selecione Experimental e ative a consulta automática ou verifique manualmente. Abra o botão circular, leia as notas, confirme o espaço e selecione Atualizar agora. Aguarde o backup, a verificação e o reinício. Uma nova tentativa pode baixar novamente os componentes.
8. Para remover o programa, feche-o e use Aplicativos instalados do Windows. Preserve o backup, a pasta de dados e os GGUFs externos. Não apague a origem de uma migração.

## O que permanece experimental

O chat local, anexos, histórico, biblioteca e controles de acesso são o núcleo já testado. A distribuição Desktop, as atualizações incrementais e a geração multimídia continuam em validação. Resultados dos modelos podem conter erros. A disponibilidade de busca, plugins e MCP depende dos serviços configurados. Consulte a [política de segurança](../SECURITY.md).
