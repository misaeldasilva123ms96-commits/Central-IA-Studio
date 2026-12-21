# Notas da versão 0.8.4 experimental

O Central IA Studio é um aplicativo Windows para conversas locais, documentos, assistência em projetos e geração multimídia por IA.

- Recomendações de contexto, threads e tamanho de GGUF para 8, 16 e 32 GB ou mais. Configuração manual mantida.
- Diagnóstico de CPU, VRAM, memória compartilhada e backends de mídia. Imagens e vídeos têm seleção automática de perfil.
- O diagnóstico de falha do Wan distingue memória disponível no motor e no Windows. Vídeo continua experimental, sobretudo em máquinas de 8 GB.
- Orientação adicional para cálculos em português. Qwen 0,5B integrado e Coder 1,5B opcional.
- Identificação uniforme dos executáveis próprios no Windows. O Setup não possui Authenticode. O atualizador continua usando Ed25519.

Para testar a partir da 0.8.3, faça backup e habilite o canal experimental. Não contorne alertas de segurança. Consulte o [manual](MANUAL_0_8_4.md) e a [política de segurança](../SECURITY.md).
