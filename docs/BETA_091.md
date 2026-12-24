# Central IA Studio 0.9.1 — Beta — Atualização de Segurança

Windows x64 · canal experimental · sem Authenticode

## O que muda

O Chat e o Agente verificam o destino antes de abrir páginas e seguir redirecionamentos. Uma conversa nova começa com Internet desligada. Com o botão ligado, nos modos Solicitar aprovação e Aprovar por mim, a busca pode enviar a consulta digitada na mensagem atual. Para outra formulação, revise o texto completo antes de autorizar. Uma URL digitada ou listada nos resultados de busca da mesma conversa pode ser lida diretamente. Outros destinos pedem aprovação. Negar uma ação impede o envio ao destino pendente.

O acesso completo exibe um aviso antes da ativação. Comandos e processos externos podem acessar a rede mesmo com Internet desligada. O botão controla as ferramentas web. Em redes que dependem de um leitor intermediário, uma leitura pode falhar se o aplicativo não puder conferir os redirecionamentos.

Continuam disponíveis o Qwen integrado, os modelos GGUF externos, anexos, plugins, habilidades, MCP e galeria. Imagem e vídeo são experimentais e dependem da memória livre. Consulte o [manual Desktop](MANUAL_090.md) para requisitos e recuperação.

## Atualização a partir da 0.9.0

1. Faça backup e preserve os modelos externos. Em Configurações, escolha **Incluir experimentais**. O canal Estável não oferece pré-lançamentos.
2. Quando a 0.9.1 estiver publicada, aguarde a consulta automática ou verifique manualmente. Abra o botão circular, confira a versão e o espaço necessário e selecione Atualizar agora.
3. Aguarde a verificação Ed25519, o backup e a reinicialização. Confirme a versão e os dados. Se houver falha, preserve a instalação anterior e o backup. Evite abrir a mesma base com duas versões.
4. Para instalação manual, compare o SHA-256 do instalador com SHA256SUMS.txt da mesma release. Se houver divergência ou bloqueio do Windows, interrompa a instalação. Não desative as proteções.

## English · 0.9.1 Beta security update

New conversations start with Internet off. In Ask and Auto, the app checks search text and page destinations, including redirects. Review generated queries and unfamiliar addresses before sharing data. Full access now displays a warning. External commands can use the network independently of the web toggle.

Offline chat, local models, attachments, plugins, skills, MCP and the gallery remain available. Image and video generation are experimental. Some proxy networks may prevent verified page reads.

Back up your data. From 0.9.0, select **Incluir experimentais** (include pre-releases) and check for updates after publication. Use the circular update button, review the notes and select Update now. Wait for verification, backup and restart. This pre-release is not offered on the stable channel. The Windows x64 installer has no Authenticode signature. Verify its SHA-256 and stop if Windows blocks installation.
