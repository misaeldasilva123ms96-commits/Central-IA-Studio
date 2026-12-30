# Central IA Studio 0.9.3 Beta Oficial

Windows x64 · Canal estável · Sem assinatura Authenticode

## O que mudou desde a 0.9.2

- **Chat local ou API.** O Qwen integrado continua disponível offline. Para usar um provedor externo, abra Modelos, configure a API, escolha um modelo e selecione API no chat. O Studio não troca de modo sozinho.
- **Mais controle sobre os envios.** A opção de lembrar a confirmação começa desmarcada. O agente pede confirmação por tarefa. Mensagens, histórico, conteúdo autorizado e resultados de ferramentas podem sair do computador e gerar custos. Parar não desfaz processamento já realizado.
- **Tokens.** Escolha Automático, Padrão ou Manual. Se o provedor não divulgar o contexto, confirme os limites com ele e use Manual. O atalho para ampliar a resposta pode manter 512 tokens quando o catálogo não informa o limite. As estimativas não garantem um teto de gastos.
- **Pesquisas.** É possível liberar consultas na conversa atual e revogar a escolha. Com a permissão ativa, o modelo pode enviar dados da conversa ou de arquivos nas consultas. A autorização expira ao fechar o aplicativo.
- **Multimídia experimental.** O Studio procura modelos locais de imagem e vídeo e permite selecionar componentes separados. Um arquivo detectado pode não funcionar com o motor ou com a memória disponível. Agora é possível desvincular modelos sem excluir os arquivos e remover gerações encerradas do histórico. Para preservar os quadros originais, remova primeiro as exportações derivadas.

## Instalação ou atualização

Faça uma cópia dos dados. No Desktop 0.9.2, abra Atualizações, verifique o canal estável e use o botão circular para revisar e aplicar a atualização. Para instalar do zero, baixe o Setup x64 e compare seu SHA-256 com SHA256SUMS.txt. Respeite os alertas do Windows e interrompa se houver bloqueio. Os manifestos do atualizador usam Ed25519. O instalador não possui Authenticode.

A API é opcional e requer chave própria no cofre do Windows. Não compartilhe chaves em relatórios. A capacidade de gerar vídeo depende da arquitetura, dos componentes, da memória livre e do dispositivo. Não há garantia de vídeo em computadores de 8 GB.

## English

Windows x64 official beta on the stable channel. Offline chat remains the default. Optional provider APIs can transmit authorized content and incur charges. This update adds model discovery, token settings, per-conversation search controls and safer media exports. Media generation remains experimental. Back up your data and compare the installer SHA-256 with SHA256SUMS.txt. Setup has no Authenticode signature. Stop if Windows blocks installation.
