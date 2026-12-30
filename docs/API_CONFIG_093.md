# Manual da candidata interna 0.9.3 para Windows x64

Use o [manual da 0.9.2](MANUAL_092.md) para requisitos, modelos locais e cópias de segurança. Os links de download desse manual são da versão pública anterior. Para testar a candidata, confira a origem e o SHA-256 do Setup da compilação em análise e use um ambiente isolado com dados fictícios. Interrompa se o Windows bloquear a instalação. Não substitua o perfil real por uma base de teste.

## Configuração opcional de API

O chat começa em Local. O modo API é opcional. O agente também começa local. A assistência de mídia permanece sempre local. Abrir o painel e salvar a configuração não consultam o provedor.

## Primeiro acesso

O assistente usa a RAM disponível e a estimativa de espaço para modelos GGUF. Se houver pouca memória para o modelo de demonstração ou para o Qwen Coder, feche programas e tente novamente ou selecione **Configurar API**. Essa opção apenas abre o painel. O modo Local é o padrão e **Concluir sem baixar modelo** não exige chave nem download. O modelo de demonstração incluído na instalação continua disponível.

O cabeçalho mostra **Local** ou **API** com o domínio selecionado, separadamente para conversa e agente. O aplicativo sempre inicia em Local, mesmo com credencial salva. Remover ou substituir a chave durante uma sessão de API bloqueia novos envios e mostra **API indisponível**. Escolha Local explicitamente ou configure a API e selecione **Reler configuração**. A remoção não cancela cobranças de pedidos já enviados.

## Procedimento para o proprietário

1. No Windows, abra **Modelos → Configurar API externa**. Escolha OpenRouter, OpenAI, Groq, DeepSeek ou Personalizado. Para Personalizado, informe a base HTTPS sem parâmetros, credenciais ou o sufixo `/chat/completions`. Ao colar uma chave com prefixo `sk-or-v1-` com o endereço vazio, o painel sugere OpenRouter. Confira o domínio antes de continuar.
2. Informe a chave e clique em **Carregar modelos**. Confira o destino e confirme **Consultar modelos**. A consulta envia a chave para buscar os identificadores, sem enviar conversas nem iniciar inferência. Filtre pelo nome ou por `:free` no OpenRouter e selecione o modelo. A lista pode incluir modelos incompatíveis com chat ou ferramentas. Confira limites e preços no provedor. Se não houver catálogo, digite o identificador manualmente. Ajuste os limites e clique em **Salvar no cofre** para substituir a configuração anterior. Trocar de provedor limpa os campos da chave e do modelo. Uma chave salva só pode ser reutilizada no mesmo endereço.
3. Selecione **Testar conexão da API**. Confira destino, modelo e aviso de cobrança. Cancelar antes de confirmar não envia nada. Cada confirmação autoriza uma única solicitação com uma mensagem fixa e até 128 tokens de saída, respeitando o limite configurado. Respostas cortadas pelo limite são inconclusivas. Se o provedor recusar `max_tokens`, selecione **Tentar max_completion_tokens** e confirme novamente. Um teste bem-sucedido guarda o parâmetro no cofre para esse endereço e modelo. Alterar um deles restaura `max_tokens`. Mesmo uma tentativa interrompida pode ter custo.
4. A verificação opcional de ferramentas pede uma chamada fictícia sem executá-la. Uma resposta textual não comprova incompatibilidade. Se necessário, desmarque a opção e confirme um novo teste simples. Não há reenvio automático. Antes de enviar, o aplicativo pode tentar outro IP validado se a conexão falhar. Um erro de certificado interrompe o teste. HTTP 402 indica saldo insuficiente.
5. Use **Remover credencial** e confirme. Para invalidar a chave também no servidor, revogue-a no provedor. Nunca inclua chaves ou cabeçalhos em relatos de erro.

## Ajuste de tokens

Ao selecionar um modelo do catálogo, **Automático pelo modelo** usa o menor contexto informado pelo modelo e pelo provedor, limitado a 2.097.152 tokens. Reserva até 2.048 tokens para a resposta, sem superar um quarto do contexto nem o limite de saída anunciado. Se o catálogo omitir o contexto, a interface avisa e permite ajuste manual. Os limites locais iniciais de 512 para resposta e 4.096 para contexto não representam a capacidade confirmada do modelo. **Padrão** aplica 512 e 4.096. **Manual** permite editar os dois valores. O cofre guarda o modo e os números escolhidos. Para registros antigos sem modo, 512 e 4.096 correspondem ao Padrão. Outras combinações são preservadas em Manual. Para recalcular, recarregue o catálogo e selecione Automático. O filtro de modelos gratuitos do OpenRouter verifica o nome, sem garantir disponibilidade ou saldo.

## Limites e segurança

O Gerenciador de Credenciais do Windows guarda uma única configuração por usuário neste computador, sob `CentralIAStudio/API/v1`. Outros processos da mesma conta podem ter acesso. Sem esse cofre, a operação falha. Não há arquivo alternativo nem cofre Linux. Os testes usam dados sintéticos.

O teste usa TLS com verificação de nome, restringe o destino a IPs públicos, fixa o IP para a conexão e rejeita redirecionamentos. O usuário precisa confiar no domínio escolhido. A resposta é limitada e convertida em resultados predefinidos. Não são enviados histórico, anexos, memória ou ferramentas reais.

O resultado avalia a solicitação com a chave e o modelo informados. Um servidor que aceite acesso anônimo ou omita a identidade do modelo limita essa comprovação. Quando o nome retornado difere do configurado, o painel mostra o nome recebido. Isso pode ocorrer com aliases. O teste não mede saldo nem garante acesso futuro.

## Chat de texto por API

Selecione **API** no campo Modo da conversa. Confira o domínio e, se necessário, use **Reler configuração**. O Studio não troca de modo em caso de erro. Para parar de usar o provedor, selecione **Local**. Ao reabrir o aplicativo o modo inicial é Local.

A opção de lembrar o consentimento começa desmarcada em cada confirmação. Com **Não perguntar de novo nesta conversa** marcado, o chat continua enviando sem abrir a janela a cada mensagem. Clique em **Voltar a confirmar cada envio** para revogar. Mudar de conversa, voltar ao modo Local, alterar o provedor, mudar o pedido de consumo ou reiniciar exige nova confirmação. Agente e compactação exigem aprovação por tarefa. O servidor ainda valida a estimativa, o histórico e uma autorização de uso único a cada envio, válida por dois minutos. Ela cobre a mensagem atual, as instruções do sistema e todo o texto anterior da conversa. Esse texto pode incluir informações privadas de interações locais, inclusive trechos copiados de arquivos. Comece uma conversa vazia para evitar compartilhar o histórico. O chat comum não envia arquivos ou ferramentas. A assistência de mídia e os benchmarks não usam a API.

A estimativa considera a estrutura da solicitação, um token por três caracteres, margem mínima de 25% e a reserva de resposta. O Studio ajusta a margem com o uso informado quando disponível. O limite opcional por conversa vale durante a sessão do painel. O consumo acumulado é mantido localmente e usa a estimativa quando faltar o total. A contagem pode divergir da cobrança. Configure o teto financeiro no próprio provedor.

O botão de interrupção cancela a espera e fecha a conexão. O provedor ainda pode cobrar o processamento iniciado. Não há repetição automática. Em caso de erro, confira o histórico antes de enviar outra mensagem. O provedor deve aceitar streaming SSE de chat e informar o motivo de término. O teste simples de configuração não garante esse suporte.

**Solicitar consumo** começa ativado. O Studio envia `stream_options.include_usage=true` e aceita o consumo num bloco final sem escolhas. Se o provedor recusar a opção, desmarque-a, confira a mensagem e confirme novamente. A nova solicitação pode gerar cobrança. Não há reenvio automático. O limite de tokens é estimativo e não garante um teto de gastos.

O histórico destaca respostas com erro, interrompidas ou truncadas. Se houver anexos, o aviso de confirmação lembra que os arquivos não serão enviados. Trechos já incluídos nas mensagens continuam fazendo parte do texto do histórico.

## Agente e memória por API

Selecione **API** no agente, confira a pasta, as permissões e as ferramentas habilitadas. Plan continua sem edição ou comandos. Build segue as autorizações locais. A seleção de API no chat é independente da seleção no agente. Se o teste confirmar incompatibilidade com ferramentas, use o chat convencional.

Uma confirmação cobre a tarefa inteira e pode gerar várias chamadas cobradas. O histórico textual, as instruções de habilidades e os resultados das ferramentas, incluindo conteúdo lido, podem sair do computador. Em ask e auto, arquivos reconhecidos como sensíveis, caminhos externos, comandos, scripts e MCP exigem autorização separada. Carregar habilidades e ler seus recursos seguem as regras locais.

**Acesso completo** autoriza o envio de comandos e conteúdo de arquivos, inclusive sensíveis, ao provedor sem nova pergunta após confirmar a tarefa. Plan continua sem comandos ou escrita. A menção a `Authorization:` em documentação é aceita. A chave configurada é bloqueada mesmo em texto com escapes JSON. Não inclua credenciais de outros serviços no projeto ou no histórico. A detecção por caminho não reconhece todo segredo. Revise a pasta, o provedor e cada proposta antes de permitir.

O limite é de uma a oito chamadas por tarefa, quatro por padrão. A última chamada não executa novas ferramentas se não houver orçamento para encaminhar o resultado. O limite de chamadas não substitui o limite financeiro do provedor. **Parar** interrompe a espera, a aprovação e o ciclo. Não desfaz ações anteriores nem garante estorno.

**Compactar histórico na API** começa desmarcado. Com histórico, envia seu texto para uma chamada de resumo sem ferramentas, incluída no limite. O resumo temporário é usado como dados na tarefa atual. As mensagens originais e a memória compactada local são preservadas. Se o contexto ou orçamento não comportar uma solicitação, a operação para sem trocar de provedor.

## Pesquisas na conversa

No chat local ou no agente, ative Internet e escolha **Permitir pesquisas nesta conversa**. Leia o aviso antes de confirmar. O modelo poderá enviar consultas com dados da conversa ou dos arquivos ao buscador sem revisão. Clique em **Pesquisas sem revisão · Desativar** para voltar a revisar as próximas consultas, mesmo durante uma tarefa. Fechar o aplicativo encerra essa permissão. O acesso completo mantém suas próprias regras.

Essa escolha não autoriza outras ferramentas. Fora do acesso completo, um endereço desconhecido ainda precisa de aprovação. O Studio ignora pontuação de frase no fim do endereço digitado e preserva parênteses equilibrados. Se o endereço terminar de propósito com pontuação, use `<https://example.org/a.>`.
