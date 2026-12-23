# Relatório técnico e de segurança · 22/12/2026

A [PR 13](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/pull/13) estava em rascunho sobre main, com o código da candidata [c82d34e](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/commit/c82d34ef8868ed0850dd673effd1db6f3edae4f8). O repositório tinha 15 branches e [9 releases](baseline.json). Esta revisão acrescenta documentação, site e coleta manual de métricas públicas. Não substitui binários.

## Integridade

|Setup x64|SHA-256|Defender · nova varredura do EXE|Authenticode|
|---|---|---|---|
|[0.8.4 experimental pública](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.8.4)|79e25c1f09c8063f1cc001849a5ede59ea5cae0bd0c539cc33e252c06477f52b|Sem detecção|NotSigned|
|0.9.0 interna|c9e9acee1b75912506b576279fad527038406cfdd5395b92302fbc7570a572ef|Sem detecção|NotSigned|

Em ambos os pacotes locais, a chave pública oficial validou desktop.json e studio.json com suas assinaturas Ed25519. Conferidos tag, commit, tamanho e hash do Setup e das 13 partes de cada atualização. Uma varredura sem detecção não garante segurança futura. O Windows não identifica o editor via Authenticode. Não contorne bloqueios. Compare a saída de `Get-FileHash -Algorithm SHA256 -LiteralPath .\CentralIAStudio-Setup-0.8.4-x64.exe` com a tabela antes de abrir. [Política](../SIGNPATH.md).

## Evidências do aplicativo

- [Windows 0.8.4](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/50947878038) e [Linux](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/50947877881). Atualização real 0.8.3 → 0.8.4. [Matriz e medições](HARDWARE.md).
- Candidata [Windows](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/51026917791) com 322 testes aprovados e um pulado, ONEFILE, ONEDIR e Setup. [Linux](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/51026917755) com 323 aprovados. O Setup mantém o Qwen pequeno à parte. Os dois formatos de compatibilidade usam GGUF externos.
- Ensaio prévio de migração em cópias de oito origens, 0.4.0 ONEDIR, 0.7.0 ONEFILE e ONEDIR e desktop 0.8.0 a 0.8.4. Seis bases continham vínculos de anexos. A cobertura não se estende a toda combinação de dados de terceiros.
- No Dell, o código do atualizador novo operou sobre uma cópia isolada da 0.8.4. Três mutações de manifesto rejeitadas. Binário corrompido e encerramento após comunicação com backend levaram à reabertura da 0.8.4. Com o pacote íntegro e 15 s de confirmação, a candidata permaneceu ativa. SQLite íntegro, chaves estrangeiras verificadas e 11 tabelas iguais às do backup. Nesse ensaio as tabelas de vínculos e perfis de agente estavam vazias. Nenhum processo do Studio permaneceu após fechar.
- A passagem pública 0.8.4 → 0.9.0 pelo botão circular segue sem ensaio real. Não houve nova release. A [captura](../../site/assets/demo.webm) usa dados de laboratório da 0.9.0. Site testado em 360, 768 e 1440 px, nos dois idiomas, incluindo tema, galeria, reprodução e destino do download. Vídeo Wan permanece experimental, bloqueado no Dell por falta de margem de RAM.

## Redistribuição da candidata

O SBOM de 726 registros tem SHA-256 c93b90119de97e716988ff866e716a0ab1257672c751e30fa78c102b0ea6ab01. Dos itens, 725 pertencem à atualização e o WebView2 offline é exclusivo do Setup. Pacote de fontes e documentação com SHA-256 895bad0f265634912d059ca76d35e2edc4bc42584989cba62f2a0d321d84076f.

O [inventário por pacote](inventory.csv) foi extraído de _internal/licencas/dependency-evidence.json. Há 177 registros com avisos entre CPython, 59 pacotes Python e 117 npm. Dos demais npm, 51 não estavam instalados e três exigem revisão. Conferir a cobertura das licenças dos pacotes pais para os binários de compilação esbuild win32-x64 e Rollup win32-x64 GNU e MSVC. Diferenciar ferramentas e código efetivamente incorporado. O hash de um aviso comprova o arquivo encontrado, sem decidir suficiência jurídica.

|Grupo|Verificação e decisão pendente|
|---|---|
|Central Engine, llama.cpp e stable-diffusion.cpp|Manter código da revisão, avisos dos motores e dependências nativas. Associar cada binário pré-compilado à revisão e às opções de compilação.|
|Python e bibliotecas|Conservar [licença e histórico Python](https://docs.python.org/3/license.html), avisos dos pacotes e exceção de empacotamento do PyInstaller. Verificar fontes dos arquivos MPL incluídos.|
|WebView2 e runtimes Microsoft|Preservar assinaturas e validar termos do [redistribuível](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) e de cada DLL VC++.|
|Qwen e GGUF|Manter licença e origem da quantização embarcada. Modelos adicionais têm termos próprios. Não empacotar arquivos pessoais.|
|FFmpeg compartilhado|O arquivo de fontes inclui FFmpeg e receitas de build. Existem [43 correspondências de receitas](ffmpeg.json). Falta provar correspondência dos fontes transitivos com os binários, reunir os avisos e verificar os textos GPLv3 e LGPLv3 aplicáveis. Conferir possibilidade de substituição das bibliotecas e instruções de compilação conforme [FFmpeg](https://ffmpeg.org/legal.html) e [LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html).|

**Parecer** · Manter testes isolados da candidata. Antes de ampliar a distribuição, fechar a revisão acima, inclusive para os componentes comuns à 0.8.4, e repetir a validação de qualquer pacote alterado sob número inédito. Preservar os artefatos já publicados. A falta de Authenticode não é impedimento isolado para testes experimentais. Não recomendar lançamento estável. [Detalhes da candidata](../DISTRIBUICAO_090.md).
