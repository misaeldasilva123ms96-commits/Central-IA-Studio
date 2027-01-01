# Motores locais · 0.9.4 em desenvolvimento

O Central Engine continua como padrão, com o Qwen3.5 0.8B integrado. O caminho de configuração do KoboldCpp permanece em Configurações. O seletor em **Modelos → Meus modelos → Motores locais** afeta o processamento local do chat, agente, compactação e assistência de texto para mídia. Ele não muda o seletor Local/API da conversa. A geração de imagens e vídeos permanece no motor multimídia.

## Usar outro serviço

1. Salve o trabalho e pare o motor gerenciado antes de mudar. O Studio não instala nem encerra serviços de terceiros.
2. Inicie uma versão confiável do Ollama ou LM Studio, desative recursos de nuvem e carregue um modelo de texto local. Verifique se há RAM para ele. Outros processos podem continuar consumindo memória após a troca.
3. Escolha o serviço e a porta. Clique em **Detectar e testar conexão**. O teste consulta metadados, sem enviar uma conversa.
4. Escolha um modelo carregado e clique em **Usar este motor local**. Confira o indicador na conversa antes de enviar. O serviço escolhido recebe o histórico, instruções e conteúdo autorizado no modo local. A máquina de destino é sempre a própria. Um aplicativo de terceiros pode ter conexões próprias. Use somente servidores que você controla.
5. Para voltar, selecione **Central Engine / KoboldCpp**, confirme e inicie o modelo desejado. A seleção e a última porta e modelo de cada serviço persistem localmente. Se o serviço parar, não há troca automática nem reenvio.

## Compatibilidade da primeira etapa

- [Ollama](https://docs.ollama.com/api/ps) usa a porta 11434 por padrão. A lista vem de /api/ps e as [capacidades](https://docs.ollama.com/api/show) do selecionado vêm de /api/show. Registros identificados como remotos ou com marcador cloud são recusados.
- [LM Studio](https://lmstudio.ai/docs/developer/rest/list) usa a porta 1234 por padrão. A consulta /api/v1/models exige instância de texto carregada com tamanho e contexto informados. Modelos de embeddings ficam fora da lista.
- A seleção é explícita. A detecção verifica somente a porta indicada em 127.0.0.1, sem varrer a rede. Não aceita URL, cabeçalhos personalizados, redirecionamento, proxy de ambiente ou credenciais. Se o servidor exigir autenticação, mantenha a proteção habilitada e use o motor integrado. APIs HTTPS externas continuam separadas na aba API.
- O envio usa /v1/chat/completions com streaming SSE. Parar fecha a conexão do Studio. A liberação efetiva de recursos depende do servidor. Ferramentas declaradas pelo serviço passam pelas regras do agente. A contagem de entrada é aproximada. O serviço controla a alocação, o template e o raciocínio. Os perfis de lançamento do Studio são para executáveis gerenciados.
- Somente texto nos novos adaptadores. Para imagens anexadas, use o motor integrado com projetor compatível. Serviços antigos sem os campos necessários podem retornar lista vazia. A simples existência de um modelo no disco não basta.

## Validação

Os testes usam serviços simulados e conteúdo fictício. A homologação física deve conferir em cada serviço o identificador carregado, envio de texto em português, interrupção de uma resposta, modelo descarregado, troca após reiniciar, permissões de ferramentas e retorno ao motor integrado. Não atribuir compatibilidade física com base nesses testes automatizados.
