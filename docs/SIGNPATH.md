# Code signing policy · proposta para avaliação do SignPath Foundation

**Parecer preliminar** — a elegibilidade do instalador completo permanece em aberto. Não houve envio de solicitação, aprovação ou contratação. A [AGPL-3.0](https://opensource.org/license/agpl-3-0) é reconhecida pela OSI. Os [termos da Fundação](https://signpath.org/terms) também exigem manutenção, publicação anterior no formato solicitado, reputação verificável, política de assinatura, origem de compilação auditável, revisão e aprovação manual. A distribuição de um Setup experimental dentro de um PR não basta para demonstrar histórico público desse formato.

## Escopo sugerido

Solicitar primeiro análise dos binários próprios CentralDesktop.exe, CentralIAStudio.exe e StudioUpdate.exe. Apresentar separadamente as alterações próprias nos motores, o código de detecção de hardware, os componentes produzidos a partir de upstream e o empacotamento do desinstalador e do Setup. Não assinar com o certificado da Fundação binários de terceiros. Conservar as assinaturas do editor original.

|Componente|Evidência e ação antes da candidatura|
|---|---|
|Backend e interface|Juntar LICENSE, NOTICES.md, THIRD_PARTY_PYTHON.txt, THIRD_PARTY_FRONTEND.txt, fontes do commit, inventário SBOM e metadados PE. Conferir bootloader PyInstaller, SDK e todas as dependências.|
|WebView2|O runtime Microsoft é redistribuído no Setup offline. Solicitar avaliação expressa da exceção de biblioteca de sistema e do SDK. Se não admitidos, separar o pré-requisito da distribuição submetida.|
|Motores|Documentar forks, patches, revisões, artefatos pré-compilados reutilizados e fontes correspondentes de llama.cpp e stable-diffusion.cpp. Evitar reassinar código upstream.|
|FFmpeg|O projeto identifica o pacote compartilhado como LGPL-3.0-or-later. Anexar saída de licença, configuração, fontes, receitas e hashes da compilação distribuída. Não solicitar assinatura do executável de terceiros.|
|Qwen e mídia|Anexar a licença Apache-2.0 do Qwen distribuído e o hash do GGUF. Distinguir pesos de código. Documentar os downloads opcionais, inclusive CreativeML OpenRAIL-M do SD 1.5. Não presumir que a licença do aplicativo cubra pesos, modelos ou restrições de uso.|
|Histórico e equipe|Juntar releases, downloads, revisores com autenticação forte, política de segurança, tratamento de vulnerabilidades e declarações de privacidade. Publicar a política e a atribuição exigida somente após aprovação.|

## Integração proposta

Usar a [integração GitHub Actions do SignPath](https://docs.signpath.io/trusted-build-systems/github) com organização, projeto, política e configuração de artefato fornecidos pela Fundação. Restringir o app GitHub ao repositório oficial. A etapa de build produz um artefato imutável por commit e o job autorizado envia seu identificador. Revisores independentes conferem origem e aprovam manualmente. Baixar o resultado assinado, validar editor e carimbo, reconstruir o pacote somente com componentes autorizados e conferir novamente os hashes finais. O fluxo atual usa SignTool e um runner protegido. Ele não autentica no SignPath nem simula a autorização da Fundação.

## Minuta de solicitação

Projeto Central IA Studio, repositório [oficial](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio), licença AGPL-3.0. Aplicativo Windows de IA local com chat e geração de mídia. Solicitamos análise prévia dos três executáveis próprios e orientação sobre a inclusão do WebView2, pesos Qwen e componentes upstream no instalador offline. Podemos fornecer revisão de fonte, workflows, inventário de componentes, proveniência por commit, histórico de distribuição e responsáveis por aprovação. Anexar os comprovantes faltantes antes de enviar.

## Alternativas

A documentação de [Microsoft Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) limita a validação individual Public Trust aos EUA e Canadá. O Brasil não consta da lista de organizações elegíveis consultada. A existência de endpoint no Brasil não confirma elegibilidade. Confirmar a localização e entidade do titular antes de considerar o serviço. Private Trust exige confiança gerenciada nos computadores clientes.

Um [certificado comercial com proteção de chave](https://knowledge.digicert.com/general-information/new-private-key-storage-requirement-for-standard-code-signing-certificates-november-2022) pode usar token ou serviço de assinatura em hardware compatível. Verificar validação de identidade, integração com SignTool, renovação e custos. Nenhuma dessas alternativas garante reputação imediata do SmartScreen.
