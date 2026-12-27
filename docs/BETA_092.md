# Central IA Studio 0.9.2 — Beta | Segurança, Inteligência e Desempenho

Beta pública no canal estável para Windows x64. A indicação de canal define quais instalações recebem a oferta. O aplicativo continua em fase de testes.

## O que mudou

- O Setup inclui o Qwen3.5 0.8B Q4_K_M para experimentar o chat sem internet. É um modelo pequeno e pode errar mesmo em perguntas simples. Confira informações importantes.
- O assistente de primeiro acesso apresenta outras opções. O Qwen2.5 0.5B continua disponível como alternativa leve. O Qwen Coder 1.5B é opcional. Você também pode selecionar modelos GGUF existentes.
- O catálogo de chat v1 tem versão independente e assinatura Ed25519. A consulta exige confirmação. As recomendações usam medições de CPU e memória disponível. Elas não garantem o mesmo desempenho em outro computador.
- O chat preserva o consentimento de internet da 0.9.1. Em acesso total, o agente pode executar comandos, alterar arquivos e acessar a rede sem perguntar. Conteúdo malicioso pode apagar ou expor dados.

## Instalação e atualização

Use o arquivo CentralIAStudio-Setup-0.9.2-x64.exe em uma instalação nova. Compare o SHA-256 com SHA256SUMS.txt. O instalador não tem assinatura Authenticode. Mantenha as proteções do Windows ativas e interrompa a instalação se houver bloqueio.

Quem usa a edição Desktop 0.9.1 pode aguardar a consulta automática ou verificar atualizações no canal Estável. Clique no botão circular, confira as novidades e escolha Atualizar agora. O aplicativo verifica a assinatura, reaproveita componentes compatíveis e cria um backup antes da ativação. Se uma versão mais antiga não oferecer a atualização, preserve sua pasta de dados e consulte o [manual](MANUAL_092.md) antes de instalar. Não sobrescreva o perfil de origem.

## Limitações

Os testes físicos de CPU usaram um Dell com 8 GB de RAM. No conjunto de 108 perguntas curtas a 2.048 tokens, o Qwen3.5 integrado acertou 30 respostas exatas e o Qwen2.5 acertou 27. O Qwen2.5 foi mais rápido e usou menos memória. A comparação não mede inteligência geral. Modelos com raciocínio podem consumir um limite curto de saída antes de responder. Vídeo e aceleração dependem do hardware e continuam experimentais nos perfis sem homologação.

## English

Public beta on the stable channel for Windows x64. The interface is in Brazilian Portuguese. The installer includes a small offline Qwen3.5 demo. Qwen2.5, Qwen Coder and external GGUF models remain optional. Model catalog v1 is signed separately. Desktop 0.9.1 users can check the stable channel for updates. Verify the installer SHA-256 and keep Windows security enabled. The installer has no Authenticode signature. Video generation remains experimental on unverified hardware.
