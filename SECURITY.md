# Segurança do Central IA Studio

Relate vulnerabilidades pelo [canal privado do GitHub](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/security/advisories/new). Informe versão, origem do pacote, Windows, impacto e reprodução mínima com dados fictícios. Remova caminhos pessoais, tokens, conversas e documentos. Nunca anexe chaves privadas ou credenciais. O mantenedor avaliará a reprodução em isolamento, preparará correção e testes e coordenará a divulgação após disponibilizar uma versão segura.

A 0.9.2 Beta está no canal estável. Priorize o pacote mais recente do canal escolhido. Versões antigas não recebem garantia de correções retroativas. Não ignore bloqueios do Windows. Compare o SHA-256 com a página da versão antes de executar. O instalador da beta não possui Authenticode. O atualizador valida manifestos Ed25519 e rejeita versão igual ou anterior. Em suspeita de comprometimento, suspenda a atualização, preserve a instalação anterior e consulte o [plano de revogação e recuperação](docs/ATUALIZACOES_0_8.md).

## Privacidade e permissões

O chat integrado processa os dados localmente. Conversas, anexos e backups podem conter informações pessoais. Restrinja o acesso ao perfil do Windows. A consulta automática de versões é opcional, desativada por padrão e usa o GitHub. Downloads de modelos consultam seus provedores. Pesquisas, leitura de páginas e serviços MCP podem enviar consultas e conteúdo para terceiros. Revise destinos, fontes e permissões antes de ativá-los. O WebView2 segue as políticas da Microsoft. Não instale extensões desconhecidas. Mantenha a solicitação de aprovação do agente para operações que alterem arquivos ou executem comandos.

### Candidata interna 0.9.3

A 0.9.3 não foi publicada. O instalador de teste não tem Authenticode. O modo Local continua padrão. No chat por API, a confirmação pode valer para as próximas mensagens na mesma conversa enquanto a configuração estiver ativa. É possível voltar a confirmar cada envio. A permissão não se estende a tarefas do agente nem à compactação. A [API opcional](docs/API_CONFIG_093.md) usa o Gerenciador de Credenciais do Windows e exige confirmação antes de enviar dados. No agente, histórico, arquivos lidos e resultados podem ir ao provedor em várias chamadas cobradas. Revise o domínio e as permissões antes de confirmar. Remover a chave local não a revoga no provedor.

Os provedores predefinidos são atalhos de configuração. O Studio não testa uma chave em vários domínios. Ao confirmar **Consultar modelos**, ele autentica uma consulta HTTPS ao catálogo do provedor selecionado. O OpenRouter usa `/models/user` e os demais usam `/models`. Essa consulta não inclui mensagens, ferramentas ou anexos. Os identificadores são filtrados e ficam na memória da interface até a troca de configuração ou o fechamento do painel. O resultado não garante acesso ao modelo nem disponibilidade de saldo.

### Permissões de internet

O botão Internet começa desligado em novas conversas. Desligado, impede `web_search` e `web_fetch` em todos os níveis de acesso. Ele não bloqueia a rede de comandos ou processos externos.

Por padrão, em `ask` e `auto`, com Internet ativa, apenas a consulta exata digitada na mensagem atual pode ser pesquisada sem confirmação. Por exemplo, “Pesquise: documentação Python” autoriza “documentação Python”. Se o agente mudar a consulta, confira o texto completo antes de permitir o envio ao provedor. Anexos, páginas, respostas e resumos não concedem essa permissão. A leitura automática só vale para o endereço HTTP(S) exato digitado pelo usuário ou listado nos resultados de busca desta conversa. Cada outro endereço exige aprovação, inclusive destinos de redirecionamentos, links de páginas, anexos ou respostas do modelo. Confira a URL completa, inclusive parâmetros. Recusar impede a requisição ao destino pendente. Uma aprovação individual não autoriza futuras chamadas. Na candidata 0.9.3, a pontuação de frase é descartada no fim de links digitados. Para preservar pontuação final intencional, delimite o endereço com sinais de menor e maior, como `<https://example.org/a.>`.

Na candidata 0.9.3, **Permitir pesquisas nesta conversa** autoriza somente `web_search`. Consultas geradas pelo modelo podem enviar dados da conversa ou de arquivos sem revisão. A autorização fica na memória do servidor apenas nesta conversa e pode ser desativada em um clique, inclusive durante uma tarefa. Não desfaz requisições iniciadas. Desligar a Internet também revoga a autorização. Fechar o aplicativo encerra a sessão. O controle não libera páginas desconhecidas, comandos, arquivos, plugins ou MCP e não altera o acesso completo.

Em `full`, o agente pode executar comandos, alterar arquivos e acessar a internet sem perguntar, conforme as ferramentas disponíveis. Conteúdo malicioso pode apagar ou vazar dados. Mantenha a internet desligada ao lidar com informações sensíveis.

Ferramentas MCP e scripts de habilidades exigem aprovação própria fora de `full`. Revise os argumentos. Scripts podem usar a rede com as permissões do seu usuário. A autorização da web não controla o tráfego desses processos.

A correção da aprovação web ainda não faz parte do instalador 0.9.0 publicado. Nessa versão, mantenha a internet desativada ao trabalhar com dados privados.

Para a edição Desktop, consulte o [procedimento de recuperação em pasta nova](docs/MANUAL_090.md) e a [política de privacidade](docs/PRIVACIDADE.md). Em caso de falha, preserve a instalação original e os backups. Não envie bases, tokens ou dados pessoais em relatos.

Os instaladores 0.8.4, 0.9.0, 0.9.1 e 0.9.2 Beta estão sem Authenticode. Confira o SHA-256 da versão exata. Se houver bloqueio, interrompa a instalação. [Verificações](docs/community/REPORT.md).
