<div align="center">
<img src="site/assets/mark.png" width="84" alt="Central IA Studio">

# Central IA Studio

**IA local em português para Windows x64**

Converse offline, consulte documentos e use seus modelos GGUF sem movê-los.

[![Baixar o Setup da Beta Oficial para Windows x64](site/assets/download.svg)](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/download/v0.9.2/CentralIAStudio-Setup-0.9.2-x64.exe)

[Ver a release](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.9.2) · [Instalar](#instalação) · [English](#english) · [Comunidade](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/discussions) · [Contribuir](CONTRIBUTING.md)

</div>

> **Candidata interna 0.9.3 em validação.** O botão de download continua na 0.9.2. A candidata inicia em Local e oferece [API opcional e pesquisas por conversa](docs/API_CONFIG_093.md). O uso externo pode enviar dados ao provedor e gerar custos.

> [Novidades e limitações da Beta](docs/BETA_092.md) · A busca pede confirmação para consultas reformuladas pelo modelo.

> **0.9.2 — Beta Oficial · canal estável · sem Authenticode.** [Site oficial](https://misaeldasilva123ms96-commits.github.io/Central-IA-Studio/). Confira o hash do instalador e interrompa se o Windows bloquear.

[![O Qwen responde a uma pergunta em português na tela de conversa](site/assets/chat.png)](site/assets/demo.webm)

[Assistir à demonstração real de 22 segundos](site/assets/demo.webm) · [Plugins e habilidades](site/assets/plugins.png) · [Studio Multimídia](site/assets/studio.png)

Capturas da interface web empacotada na candidata 0.9.0 em perfil de teste. Na gravação sem áudio, o Qwen responde “Paris” e a navegação mostra o catálogo de extensões e a área de mídia.

## O que você pode fazer

| Recurso | Como começar |
|---|---|
| Chat local | Qwen3.5 0,8B Q4_K_M acompanha o Setup como demonstração. O catálogo v1 também oferece o Qwen2.5 0,5B. Veja a resposta enquanto é gerada e interrompa quando precisar. |
| Biblioteca | Aponte para uma pasta GGUF existente. Qwen Coder 1,5B é opcional e depende de recursos livres. |
| Documentos | Anexe TXT, PDF ou PNG. Confira as respostas no documento original. |
| Agente e extensões | Revise ações e permissões. Use apenas plugins, habilidades e servidores MCP de confiança. |
| Imagens e vídeos | Experimentais. Exigem pesos adicionais. [Exemplo real do Wan no CI, cinco quadros](site/assets/wan.mp4). |

## Instalação

1. Feche o Studio e faça backup da pasta de dados. [Migração de versões anteriores](docs/MIGRACAO_DE_DADOS.md).
2. Baixe o instalador único da [Beta Oficial 0.9.2](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.9.2). Os ZIPs de componentes são usados pelo atualizador. ONEFILE e ONEDIR continuam disponíveis para testes e compatibilidade.
3. Na pasta do download, rode no PowerShell e compare o resultado com a linha do instalador em [SHA256SUMS.txt](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/download/v0.9.2/SHA256SUMS.txt).

```powershell
Get-FileHash .\CentralIAStudio-Setup-0.9.2-x64.exe -Algorithm SHA256
```


4. Se o hash conferir e o Windows permitir, execute o Setup. Abra o aplicativo e aguarde a conexão com o modelo local. [Manual completo](docs/MANUAL_092.md).

## Atualização

A 0.9.1 recebe a 0.9.2 pelo canal **Estável**. O canal **Experimental** também inclui pré-lançamentos. Quem já usa a 0.9.2 não precisa reinstalar. O botão circular abre as novidades e o tamanho da transferência. Selecione **Atualizar agora** e aguarde a verificação, o backup e a reinicialização. Não é necessário login no GitHub. Se a rede limitar consultas, tente mais tarde.

Na [atualização pública da 0.9.1 para a 0.9.2](docs/CONTINUIDADE_092.md#atualização-pública-no-dell), o Studio baixou cinco dos nove componentes (633.485.562 bytes) e reutilizou quatro. A economia varia conforme a versão de origem. [Procedimento de recuperação](docs/MANUAL_092.md#recuperação-controlada).

## Requisitos e desempenho

Windows x64 build 17763 ou posterior, .NET Framework 4.8 e WebView2. O motor integrado exige AVX2, FMA, F16C e BMI2. Comece com 8 GB de RAM e dois núcleos. Recomendamos Windows 11 com suporte, SSD, quatro núcleos e 16 GB para mais margem. Reserve espaço para modelos, backup e instalação anterior.

**Dell Inspiron 5566, Core i5-7200U, 8 GB, Intel HD 620.** Na 0.8.4, o pico observado durante uma resposta foi de 1.093 MiB de RSS somado e 339 MiB de memória residente exclusiva. O vídeo ficou bloqueado por memória insuficiente. [Método, limites e matriz de hardware](docs/community/HARDWARE.md) · [Testes Windows](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/51026917791) · [Testes Linux](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/51026917755).

## Perguntas frequentes

**Preciso de internet?** O chat integrado funciona offline. Na candidata 0.9.3, com Internet ativa, é possível [permitir pesquisas sem revisão apenas nesta conversa](SECURITY.md). Atualizações, busca, serviços externos e downloads usam rede. [Privacidade](docs/PRIVACIDADE.md).

**O histórico é apagado ao atualizar?** O Studio mantém os dados fora da instalação por padrão. Preserve backups e não mescle bancos manualmente.

**Preciso de placa dedicada?** O chat pode usar CPU. Geração de vídeo depende de RAM livre, backend, orçamento de memória e modelo. Não force o limite.

## Code signing policy

Windows installers are currently **not signed with Authenticode**. Central IA Studio is not certified by SignPath. The updater verifies Ed25519 manifests and component hashes. A signed Git commit does not authenticate a Windows executable.

O mantenedor revisa as distribuições. A chave privada permanece fora do repositório. [Política de assinatura](docs/SIGNPATH.md) · [Segurança](SECURITY.md) · [Licença AGPL-3.0-or-later](LICENSE) · [Atribuições](NOTICES.md) · [Revisão de redistribuição em andamento](docs/DISTRIBUICAO_090.md).

## English

Central IA Studio is an open-source Windows x64 app with a Brazilian Portuguese interface. Try the bundled Qwen3.5 0.8B offline, bring existing GGUF files, attach documents and review agent actions. Image and video generation are experimental. Linux runs automated tests. The desktop installer targets Windows.

[Download 0.9.2 Beta](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.9.2), back up your data and verify the installer hash against SHA256SUMS.txt. The beta installer has no Authenticode signature. Stop if Windows blocks it. The 0.9.2 Official Beta is available on the stable channel. Existing 0.9.2 installations need no reinstall. No GitHub login is needed. [Report a problem](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/issues) · [Ask a question](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/discussions).

## Participar

[Primeira contribuição](CONTRIBUTING.md) · [Código de conduta](CODE_OF_CONDUCT.md) · [Guia técnico e histórico](DEVELOPMENT.md) · [Relato voluntário de hardware](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/discussions) · [Falhas de segurança em privado](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/security/advisories/new).

[Distribuição, relatórios e comunidade](docs/community/README.md)

[Notas e testes da beta / Beta testing](docs/BETA_092.md)
