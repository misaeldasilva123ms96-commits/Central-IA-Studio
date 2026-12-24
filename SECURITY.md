# Segurança do Central IA Studio

Relate vulnerabilidades pelo [canal privado do GitHub](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/security/advisories/new). Informe versão, origem do pacote, Windows, impacto e reprodução mínima com dados fictícios. Remova caminhos pessoais, tokens, conversas e documentos. Nunca anexe chaves privadas ou credenciais. O mantenedor avaliará a reprodução em isolamento, preparará correção e testes e coordenará a divulgação após disponibilizar uma versão segura.

A 0.9.0 Beta Oficial está no canal estável. As versões Desktop 0.8.x eram experimentais. Priorize o pacote mais recente do canal escolhido. Versões antigas não recebem garantia de correções retroativas. Não ignore bloqueios do Windows. Compare o SHA-256 com a página da versão antes de executar. O instalador da beta não possui Authenticode. O atualizador valida manifestos Ed25519 e rejeita versão igual ou anterior. Em suspeita de comprometimento, suspenda a atualização, preserve a instalação anterior e consulte o [plano de revogação e recuperação](docs/ATUALIZACOES_0_8.md).

## Privacidade e permissões

O chat integrado processa os dados localmente. Conversas, anexos e backups podem conter informações pessoais. Restrinja o acesso ao perfil do Windows. A consulta automática de versões é opcional, desativada por padrão e usa o GitHub. Downloads de modelos consultam seus provedores. Pesquisas, leitura de páginas e serviços MCP podem enviar consultas e conteúdo para terceiros. Revise destinos, fontes e permissões antes de ativá-los. O WebView2 segue as políticas da Microsoft. Não instale extensões desconhecidas. Mantenha a solicitação de aprovação do agente para operações que alterem arquivos ou executem comandos.

Para a candidata 0.9.0, consulte o [procedimento de recuperação em pasta nova](docs/MANUAL_090.md) e a [política de privacidade](docs/PRIVACIDADE.md). Em caso de falha, preserve a instalação original e os backups. Não envie bases, tokens ou dados pessoais em relatos.

Os instaladores experimentais 0.8.4 e 0.9.0 interna estão sem Authenticode. Confira o SHA-256 da versão exata. Se houver bloqueio, interrompa a instalação. [Verificações](docs/community/REPORT.md).
