# Auditoria de distribuição 0.9.0

**Revisão aberta.** A presença de um aviso comprova coleta documental. A decisão sobre redistribuição requer conferir o binário exato, os termos aplicáveis, eventuais modificações e as fontes ofertadas.

|Componente|Evidência e condição a conferir|
|---|---|
|Studio|AGPL-3.0-or-later. Fornecer LICENSE e fontes correspondentes completas, com scripts e modificações. Manter oferta de fontes aos usuários pela rede.|
|Central Engine e llama.cpp|MIT. Preservar engine/LICENSE, NOTICE.md e third-party-licenses.zip. Comparar revisão d1044bc e fontes do motor com o pacote final.|
|stable-diffusion.cpp CPU e Vulkan|MIT no upstream. Comparar component.json, licenças upstream e dependências vinculadas de cada arquivo pré-compilado em separado. Confirmar redistribuição do runtime Vulkan.|
|FFmpeg e FFprobe|Distribuição compartilhada 945159f identificada como LGPL-3.0-or-later. Conservar textos LGPL e GPL aplicáveis, permitir substituição das bibliotecas e depuração de alterações. Conferir configuração, patches, fontes e receitas de todas as bibliotecas habilitadas. O ZIP de fontes principal e receitas não comprova cobertura de todas as transitivas.|
|CPython e pacotes|Incluir licença do interpretador, textos dos pacotes e inventário da compilação. Revisar OpenSSL, SQLite, libffi, bibliotecas nativas das wheels, certifi MPL-2.0 com fontes da versão correspondente e exceção de distribuição do bootloader PyInstaller.|
|React, Vite e transitivas|Conferir package-lock.json e textos de terceiros. Uma dependência de build ausente do bundle não deve ser classificada como runtime. Conferir esbuild e Rollup e respectivos pacotes nativos Windows contra LICENSE.md dos projetos.|
|WebView2 e Windows|Preservar licença e avisos do SDK 1.0.2903.40 e assinatura do instalador offline Microsoft. Validar termos de redistribuição do runtime, DLLs VC/UCRT e exceção de biblioteca de sistema com a Fundação. Não aplicar a AGPL a esses binários.|
|Qwen e GGUF|Qwen2.5 0.5B Q4 no Setup, separado dos executáveis. Apache-2.0 e atribuição na pasta starter. Coder 1.5B opcional. GGUF é formato e não licença. Modelos externos e pesos Wan/SD não fazem parte da autorização de redistribuição do Setup. Conferir a licença de cada download.|
|Inno Setup e atualizador|Conferir versão e termos do compilador e componentes incorporados. Solicitar autorização para desinstalador assinado antes da montagem, depois Setup completo. Preservar assinaturas de terceiros.|

O inventário por dependência em licencas/dependency-evidence.json contém nome, versão, arquivos de aviso e SHA-256. O estado review exige análise manual. not-installed indica pacote do lock ausente no ambiente. O inventário Python também pode incluir ferramentas do ambiente. Cruzar com SBOM.cdx.json e o arquivo de fontes do mesmo commit antes de autorizar publicação. Não assinar fontes ou dependências de terceiros como próprias.

Referências [Python](https://docs.python.org/3/license.html), [FFmpeg](https://ffmpeg.org/legal.html), [WebView2](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) e [SignPath](https://signpath.org/terms).

## Verificações da candidata

O [alerta do Pillow](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) afeta operações de ImageMath. A versão 13.0.0 permanece sinalizada pelo pip-audit. O Studio não usa essas operações. A compilação exclui PIL.ImageMath e PIL._imagingmath e verifica separadamente o conteúdo congelado ONEFILE e ONEDIR. Repetir a auditoria e atualizar a dependência quando houver versão corrigida. A mitigação no empacotamento não corrige ambientes Python externos.

A inspeção do FFmpeg da 0.8.4 encontrou 43 opções --enable-lib*. Há receitas candidatas para as 43, incluindo openapv e oneVPL. É preciso conferir os fontes correspondentes e as licenças dos artefatos efetivos da 0.9.0. Se necessário, recompilar FFmpeg com o conjunto mínimo de codecs que passe nos testes de exportação, preservando os formatos atuais.

[Revisão dos artefatos e limites da distribuição](community/REPORT.md)
