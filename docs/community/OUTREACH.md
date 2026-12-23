# Divulgação para revisão do mantenedor

Rascunhos bilíngues. Escolha uma língua e adapte ao canal após autorização. Confira as regras locais de autopromoção e divulgue o vínculo com o projeto. Evite republicações em massa. Anexe somente a [gravação real](../../site/assets/demo.webm) identificada como teste da candidata interna. Use o rodapé correspondente em cada publicação.

**PT** · [Código e suporte](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio) · [Windows x64 experimental 0.8.4](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.8.4). Sem Authenticode. Compare o SHA-256 e respeite bloqueios do Windows.

**EN** · [Source and support](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio) · [Experimental Windows x64 build 0.8.4](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.8.4). No Authenticode signature. Check SHA-256 and stop if Windows blocks installation.

## Reddit · r/LocalLLaMA

**Quanto custa um chat local em um notebook de 8 GB?** Desenvolvo o Central IA Studio. No i5-7200U com HD 620, medi 1.093 MiB de RSS somado no pico durante uma resposta do Qwen 0,5B. Páginas compartilhadas entram mais de uma vez. A memória residente exclusiva chegou a 339 MiB. Quem usa GGUF em CPU consegue comparar as duas medidas indicando quantização e contexto? [Método](HARDWARE.md).

**What does local chat cost on an 8 GB laptop?** I maintain Central IA Studio. During a Qwen 0.5B reply on an i5-7200U with HD 620, summed RSS peaked at 1,093 MiB. Shared pages can be counted repeatedly. Exclusive resident memory reached 339 MiB. If you run GGUF on CPU, how do these measures compare at your quantization and context length?

## TabNews

**Como medi a RAM do chat local no Windows**. No aplicativo que desenvolvo, olhar só o processo principal deixa de fora o WebView2 e o motor. Medi o conjunto antes e durante uma resposta e publiquei o método na matriz de hardware. Gostaria de saber quais outras medições ajudariam a avaliar máquinas antigas.

**Measuring Windows memory for local chat**. In my app, watching only the main process misses WebView2 and the inference engine. I tracked the process tree before and during a reply. The hardware matrix explains the method. What else would help evaluate older laptops?

## dev.to

**Testando a primeira abertura após uma atualização**. No Central IA Studio, que mantenho, testei uma atualização em uma cópia isolada. Interrompi a candidata e comparei os dados após a recuperação. Para reproduzir, use dados sintéticos, guarde o hash dos anexos e confira também os vínculos no SQLite. [Evidências](REPORT.md).

**Testing first launch after an update**. I maintain Central IA Studio. I interrupted a candidate build in an isolated upgrade test and compared the recovered data. To repeat the experiment, use synthetic records, hash the attachments and check their SQLite links as well.

## LinkedIn

Estou desenvolvendo o Central IA Studio para quem quer experimentar IA local no Windows. Procuro relatos voluntários de compatibilidade em equipamentos de 8, 16 e 32 GB. Informe apenas hardware, versão, modelo e desempenho. Guarde suas conversas e documentos em privado.

I’m building Central IA Studio for people exploring local AI on Windows. I welcome voluntary compatibility reports from 8, 16 and 32 GB machines. Share hardware, version, model and performance only. Keep your chats and files private.

## YouTube

**Chat local com Qwen em um Dell de 8 GB**. Mostro meu projeto, a conferência do instalador público e o chat em uma sessão de laboratório da candidata interna 0.9.0. Veja também quando a geração de vídeo é bloqueada por memória. [Capítulos e roteiro](VIDEO.md).

**Local Qwen chat on an 8 GB Dell**. I show my project, how to verify the public installer and a lab session running the internal 0.9.0 candidate. Learn when the memory check stops video generation.

## Comunidades de IA / AI groups

Mantenho uma interface para Qwen e GGUF locais. Qual modelo quantizado responde melhor em português na sua CPU? Compartilhe o modelo, o contexto e o tempo até o primeiro token com uma pergunta pública de teste.

I maintain a local Qwen and GGUF interface. Which quantized model works best for Portuguese on your CPU? Share model, context length and time to first token using a public test question.

## Software livre / Free software

Mantenho o Central IA Studio sob AGPL-3.0. Procuro revisão das receitas de compilação e da correspondência entre fontes e binários do FFmpeg. O inventário separa ferramentas de compilação e evidências dos pacotes. [Como colaborar](../../CONTRIBUTING.md).

I maintain Central IA Studio under AGPL-3.0. I welcome reviews of the FFmpeg build recipes and corresponding sources. The inventory identifies build tools and package evidence. Please see the contribution guide.

## AlternativeTo

Central IA Studio · Windows x64 · interface de código aberto para conversar localmente com Qwen e selecionar modelos GGUF. Inclui galeria e ferramentas multimídia. Vídeo experimental sujeito à memória disponível. Listagem proposta pelo mantenedor.

Central IA Studio · Windows x64 · open source interface for local Qwen chat and external GGUF models. Includes a gallery and media tools. Experimental video depends on available memory. Submitted by the maintainer.

## Listas curadas / Curated lists

Categoria sugerida · Interfaces locais para LLMs. Confirmar critérios de maturidade antes de propor a entrada e declarar autoria na PR.

- [Central IA Studio](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio) — Cliente Windows para chat local com Qwen e GGUF externos. AGPL-3.0. Experimental.
- [Central IA Studio](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio) — Windows desktop client for local Qwen chat and external GGUF models. AGPL-3.0. Experimental.
