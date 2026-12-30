# Manual do Central IA Studio 0.9.3 Beta Oficial para Windows x64

[Baixar a Beta para Windows x64](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.9.3) · [Notas da versão](BETA_093.md) · [Histórico de testes da 0.9.2](CONTINUIDADE_092.md#atualização-pública-no-dell)

Se você já usa a edição Desktop 0.9.2, consulte [Atualização pelo Studio](#atualização-pelo-studio). Para uma instalação nova, use o Setup. Os arquivos studio-*.zip são componentes do atualizador.

## Antes de instalar

Use o Windows x64 a partir do build 17763 com .NET Framework 4.8 e WebView2. Prefira Windows 11 com suporte de segurança ativo. O motor de chat integrado exige AVX2, FMA, F16C e BMI2. O perfil mínimo de referência para chat é de dois núcleos e 8 GB de RAM. Reserve espaço para a instalação, a versão anterior, o download temporário, o backup e os modelos escolhidos. A memória livre no momento da tarefa é mais importante que a capacidade anunciada.

| Máquina | Comece com | Mídia experimental |
|---|---|---|
| 8 GB, CPU ou GPU integrada | Qwen3.5 0,8B integrado ou Qwen2.5 0,5B opcional, 2 threads, contexto de 1.024 a 2.048 tokens | Imagem pequena. Sem garantia de vídeo |
| 16 GB, 4 núcleos ou mais | Coder 1,5B ou GGUF dentro da estimativa, até 4.096 tokens | Teste rápido se houver pelo menos 6 GiB livres |
| 32 GB ou mais | GGUF conforme a RAM livre, até 8.192 tokens | Perfil equilibrado com 6 núcleos, 12 GiB livres, GPU com 6 GiB dedicados e backend observado |

Essas indicações não certificam todas as máquinas. GPU com menos de 2 GiB dedicados recebe limites conservadores. Memória compartilhada consome a RAM do Windows. O orçamento da sonda DXGI não representa a capacidade interna do Wan. Dispositivo enumerado não garante inferência. Sem GPU, escolha CPU. Para trocar de backend, confirme o suporte pelo diagnóstico.

## Primeiro uso

1. Se já usa o Studio, faça backup em Configurações e feche todas as instâncias. Para versões antigas, siga o [guia de migração](MIGRACAO_DE_DADOS.md). Não sobrescreva uma base existente.
2. Compare o resultado de `Get-FileHash .\CentralIAStudio-Setup-0.9.3-x64.exe -Algorithm SHA256` com o SHA-256 do instalador da 0.9.3, `0cf5b1b42ec4b33ee046746d42a35dd86dd1d945240a0f1393e16667e74488da`. O instalador da beta ainda está sem Authenticode. Interrompa em caso de bloqueio.
3. Execute o Setup e abra o Studio. No perfil novo, aguarde a conexão com o Qwen3.5 0,8B Q4_K_M integrado. Experimente uma conversa local antes de habilitar internet.
4. Em Modelos, expanda Perfil de hardware. Os limites para GGUF estimam o tamanho do arquivo, sem garantia para arquiteturas, contextos ou quantizações diferentes. Adicione a pasta do modelo existente, selecione o arquivo e ajuste contexto e threads se necessário. O Coder é opcional e o download requer confirmação.
5. Para anexar um documento, use o botão de arquivos. Verifique a resposta e as fontes. Para interromper a geração, use Parar. No agente, revise o plano antes de autorizar alterações. Importe apenas plugins confiáveis e confirme individualmente conexões MCP.
6. Em Studio Multimídia, importe ou baixe os pesos com atenção às licenças. Comece pelo perfil automático. Escolher um perfil manual preserva o controle dos parâmetros. O gerenciamento automático pode pausar o modelo local e retomar a sessão. Não encerra um motor externo. Se a memória for insuficiente, feche aplicativos dispensáveis ou continue no chat. Confira o resultado na galeria.

## Catálogo de modelos

O catálogo de chat v1 tem numeração própria. Quando você confirma a consulta, o Studio busca os metadados no GitHub e verifica a assinatura Ed25519. Depois da primeira atualização válida, é possível consultar a cópia local offline. Para baixar os pesos, confira o tamanho e a licença. Se já possui um GGUF, adicione a pasta antes de baixar.

As recomendações usam medições de CPU com contexto de 2.048 tokens. O Qwen2.5 0,5B usou menos memória no [teste do Dell](CONTINUIDADE_092.md#comparação-física-de-texto-em-cpu). Se um modelo com raciocínio terminar sem resposta visível, confira o limite de saída antes de repetir.

## Atualização pelo Studio

Para receber a 0.9.3 Beta Oficial a partir da 0.9.2, mantenha o canal estável em Configurações. Ative a consulta automática ou verifique manualmente. O canal experimental inclui também pré-lançamentos. Se já usa a 0.9.3, a mudança de canal não exige reinstalação. Abra o botão circular, leia as notas, confirme o espaço e selecione Atualizar agora. Aguarde o backup, a verificação e o reinício. Uma nova tentativa pode baixar novamente os componentes.

Se o GitHub limitar as consultas públicas, o Studio adia a consulta automática por uma hora. Você pode continuar usando o chat local e verificar manualmente mais tarde. O download público dispensa login no GitHub.

## Desinstalação

Para remover o programa, feche-o e use Aplicativos instalados do Windows. Preserve o backup, a pasta de dados e os GGUFs externos. Não apague a origem de uma migração.

## O que permanece experimental

O chat local, anexos, histórico, biblioteca e controles de acesso são o núcleo já testado. A distribuição Desktop, as atualizações incrementais e a geração multimídia continuam em validação. Resultados dos modelos podem conter erros. A disponibilidade de busca, plugins e MCP depende dos serviços configurados. Consulte a [política de segurança](../SECURITY.md).


## Recuperação controlada

A versão anterior permanece ativa durante a validação da janela. A partir do atualizador 0.9.0, a janela candidata deve confirmar acesso ao backend e sobreviver ao período de observação. O atualizador da versão de origem governa a transição. Uma atualização iniciada pela 0.8.4 ainda usa o atualizador antigo.

Se houver falha, feche todas as janelas, aguarde o encerramento do atualizador e abra o atalho normal. Não edite active.txt nem apague versões. Se houver alerta de incompatibilidade ou corrupção, interrompa as tentativas. Copie o diretório de dados completo com o Studio fechado para uma pasta protegida, incluindo arquivos SQLite auxiliares, extensões e galeria. Não altere a origem.

Localize a pasta backup-update-* correspondente à atualização. Ela contém o banco, não uma cópia integral da mídia externa. Use a ferramenta de migração do executável ONEFILE ou ONEDIR da versão compatível para restaurar em diretório novo, por exemplo, no PowerShell, ajustando os dois caminhos antes de executar.

```
.\CentralIAStudio.exe --migrate-from "D:\Copia\backup-update-EXEMPLO" --data-dir "D:\Recuperado-novo"
```

Confira conversas, anexos e configurações antes de continuar. Religue pastas de modelos preservadas e restaure arquivos externos somente na cópia, sem sobrescrever dados. Para reabrir a cópia use --data-dir com o mesmo destino. Se o backup for incompatível, preserve ambas as bases e solicite suporte. Alterações após o backup podem existir somente na origem.


## API e permissões

Veja o [guia da API opcional](API_CONFIG_093.md). Em caso de resposta truncada, verifique o limite por resposta e o contexto. Uma interrupção por limite de geração não implica falta de saldo. Escolha Manual se o catálogo não informar o contexto. O modo Local não usa a chave do provedor.

## Modelos e histórico de mídia

Em Studio Multimídia, escolha Gerenciar modelo e confira a pasta. Coloque nela arquivos GGUF, Safetensors ou checkpoints compatíveis de fonte confiável. Em Texto para imagem ou Texto para vídeo, selecione o arquivo e confira os componentes sugeridos antes de verificar. O hash local detecta alterações posteriores, mas não comprova a procedência. Confirme a licença e o hash com o fornecedor.

Se faltar um componente, abra Modelos, use Desvincular e confira os arquivos antes de refazer o vínculo. Não exclua os arquivos compartilhados. Com RAM abaixo da estimativa, a geração pode falhar. Se a memória disponível estiver crítica, feche outros programas ou escolha um modelo menor.

Use Excluir geração para retirar uma tarefa encerrada do histórico e da galeria. Os arquivos da pasta de resultados ficam no disco. Se ainda existirem exportações derivadas, remova essas entradas primeiro. A exclusão individual de um resultado na galeria pode apagar o arquivo gerado.
