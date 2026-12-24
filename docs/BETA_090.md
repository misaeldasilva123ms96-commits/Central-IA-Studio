# Central IA Studio 0.9.0 — Beta Oficial

Windows x64 · canal estável · sem assinatura Authenticode

Baixe a [0.9.0 Beta Oficial](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.9.0). O instalador único contém o ambiente de execução e o Qwen2.5 0.5B Q4 separado dos executáveis. Não é preciso instalar Python ou Node.js. Consulte os [requisitos](MANUAL_090.md) antes de baixar.

## Novidades desde a 0.8.4

- Recuperação de inicialização com verificação do backend e da compatibilidade do banco. Na primeira transição, o processo que aplica a atualização ainda é o da versão instalada.
- Leitor de documentos atualizado para pypdf 7.2.0 para corrigir [consumo excessivo de memória na leitura de PDFs](https://github.com/py-pdf/pypdf/security/advisories/GHSA-vxwm-8m4v-3m2w).
- Exportação com FFmpeg compilado para as operações do Studio. Fontes, configurações e avisos acompanham a distribuição. Para outros codecs use a seleção manual de FFmpeg compatível.
- [Guia da comunidade](community/README.md), canal de relatos e inventário de dependências.

## Teste voluntário

1. Use uma conta de teste e dados fictícios. Faça backup antes de atualizar. Guarde o instalador anterior. Não abra a mesma base com duas versões.
2. Compare o SHA-256 do Setup com a linha correspondente em SHA256SUMS.txt. Interrompa se o hash divergir ou houver bloqueio de segurança. Ed25519 autentica os manifestos do atualizador. O instalador ainda não identifica o editor no Windows.
3. Na 0.8.4, mantenha o canal estável e consulte as atualizações em Configurações. Abra o botão circular, confira as novidades, adie e depois retome. Aguarde a reinicialização. A opção experimental também recebe esta versão. Se já instalou a 0.9.0, não é preciso reinstalar.
4. Teste uma pergunta offline, cancele uma resposta e reabra a conversa. Vincule um documento de teste e confirme o vínculo após reiniciar. Verifique os caminhos dos modelos, permissões de ferramentas e galeria. Não autorize ações de agente ou MCP sem conferir o pedido.
5. Vídeo e imagem são experimentais. No Dell de 8 GB a falta de memória pode bloquear vídeo mesmo em baixa resolução. Não force a execução. Relate recusas com a memória disponível e o perfil utilizado.
6. Se a inicialização falhar, aguarde a recuperação. Não apague versões, banco ou backup-update. Siga o [guia de recuperação](MANUAL_090.md) em uma cópia isolada. Não tente fazer downgrade sobre a base.

## Suporte

Use [Discussions](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/discussions) para dúvidas e [Issues](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/issues/new/choose) para reprodução e hardware. Compartilhe somente versão, sistema, CPU, RAM livre, GPU, modelo, tarefa e tempo. Remova nomes, caminhos, anexos, prompts, credenciais e identificadores de qualquer captura. Para segurança utilize [denúncia privada](../SECURITY.md).

A triagem prioriza perda de dados, instalação, segurança e regressões no chat. Em incidente crítico, interromper promoção e preparar nova versão assinada, preservando a tag anterior. [Plano de 90 dias](community/GROWTH.md).

## Beta testing in English

The 0.9.0 Official Beta for Windows x64 is available on the stable channel. Back up first. Match the installer SHA-256 with SHA256SUMS.txt. There is no Authenticode signature. Stop if Windows blocks setup. Update manifests use Ed25519. From 0.8.4, check for updates and use the circular button on either channel. If you already have 0.9.0, no reinstall is needed.

Use disposable test data. Test offline Qwen chat, cancellation, document links and persistence across restart. Keep previous versions and backups intact if recovery starts. Never force video generation under memory pressure. Share reproducible steps and hardware voluntarily, without private content. Report security issues privately.
