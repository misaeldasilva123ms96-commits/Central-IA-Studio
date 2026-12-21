# Code signing policy · proposta para avaliação do SignPath Foundation

**Parecer preliminar** — a elegibilidade do instalador completo permanece em aberto. Não houve envio de solicitação, aprovação ou contratação. A [AGPL-3.0](https://opensource.org/license/agpl-3-0) é reconhecida pela OSI. Os [termos da Fundação](https://signpath.org/terms) também exigem manutenção, publicação anterior no formato solicitado, reputação verificável, política de assinatura, origem de compilação auditável, revisão e aprovação manual. Os instaladores [0.8.1](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.8.1) e [0.8.2](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.8.2) já são públicos. A Fundação deve confirmar se essas pré-releases atendem ao requisito de distribuição. A reputação ainda é limitada. Em 21/12/2026 o repositório tinha zero estrelas e zero forks.

O mantenedor [misaeldasilva123ms96-commits](https://github.com/misaeldasilva123ms96-commits) declarou ser o único responsável por commits, revisão e aprovação manual e usar MFA no GitHub. Confirmar com a Fundação se aceita o acúmulo de papéis. Não alegar revisão independente. Solicitar cadastro pelo [formulário oficial](https://signpath.org/apply) somente após o titular revisar os dados de contato, termos e escopo. Ativar MFA também na SignPath.

### Evidências para o formulário

|Setup x64|Commit de origem|SHA-256 do executável|
|---|---|---|
|0.8.1|a3de4de61d7d32082b3e6f47e6453df869a80463|2e45401365545597a51857db9d35b8a93bceefb68e7496d374c92ddd3e19d494|
|0.8.2|d461413cd2c094a83890c07df66b05059902480d|fbd6d359ca5edec548f61e4b4bdb8bb4e3adcf2418f25dfa56fd4e747999f57e|

Descrever na página de download o chat local, as extensões e a geração multimídia. Informar que o Studio pode consultar o GitHub para verificar atualizações e documentar a opção de desativar a consulta. Revisar o aviso de privacidade no Setup e as conexões de provedores, extensões e downloads antes do envio.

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

Usar a [integração GitHub Actions do SignPath](https://docs.signpath.io/trusted-build-systems/github) com organização, projeto, política e configuração de artefato fornecidos pela Fundação. Restringir o app GitHub ao repositório oficial. A etapa de build produz um artefato imutável por commit e o job autorizado envia seu identificador. Exigir aprovação manual conforme a política aceita pela Fundação. Baixar o resultado assinado, validar editor e carimbo, reconstruir o pacote somente com componentes autorizados e conferir novamente os hashes finais. O job separado signpath-review em windows.yml requer execução manual com request_signpath, tag protegida e os três jobs de testes aprovados. Manter prepare_signed desligado, pois ele seleciona a rota anterior com SignTool. Configurar o ambiente signpath-review com aprovador obrigatório, tags restritas, segredo SIGNPATH_API_TOKEN e variáveis SIGNPATH_ORGANIZATION, SIGNPATH_PROJECT, SIGNPATH_POLICY e SIGNPATH_CERT_SHA256 (impressão do certificado em hexadecimal). Ativar SIGNPATH_ENABLED=true somente após aprovação. Na configuração padrão do projeto SignPath, permitir exclusivamente os três nomes próprios, validar origem, impedir assinaturas aninhadas e exigir aprovação manual. Não enviar DLLs, motores, pesos, WebView2 ou Setup. O resultado é um artefato de revisão com validade de dois dias, sem publicação. O instalador e o desinstalador precisam de avaliação adicional e nova homologação depois de assinados.

## Minuta de solicitação

Projeto Central IA Studio, repositório [oficial](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio), licença AGPL-3.0. Aplicativo Windows de IA local com chat e geração de mídia. Solicitamos análise prévia dos três executáveis próprios e orientação sobre a inclusão do WebView2, pesos Qwen e componentes upstream no instalador offline. Podemos fornecer revisão de fonte, workflows, inventário de componentes, proveniência por commit, histórico de distribuição e responsáveis por aprovação. Anexar os comprovantes faltantes antes de enviar.

## Alternativas

A documentação de [Microsoft Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) limita a validação individual Public Trust aos EUA e Canadá. O Brasil não consta da lista de organizações elegíveis consultada. A existência de endpoint no Brasil não confirma elegibilidade. Confirmar a localização e entidade do titular antes de considerar o serviço. Private Trust exige confiança gerenciada nos computadores clientes.

Um [certificado comercial com proteção de chave](https://knowledge.digicert.com/general-information/new-private-key-storage-requirement-for-standard-code-signing-certificates-november-2022) pode usar token ou serviço de assinatura em hardware compatível. Verificar validação de identidade, integração com SignTool, renovação e custos. Nenhuma dessas alternativas garante reputação imediata do SmartScreen.

## Code signing policy

O [mantenedor do repositório](https://github.com/misaeldasilva123ms96-commits) administra a proposta e revisa o código. O responsável independente pela aprovação de assinatura ainda precisa ser designado e identificado publicamente. Nenhuma entidade está autorizada a assinar hoje. Após autorização, exigir MFA, aprovação independente por versão, tag protegida, revisão das alterações e dos workflows, conferência de testes e proveniência, registro de versão, hash, aprovador e carimbo. Rejeitar arquivos inesperados ou metadados PE divergentes. Suspender o fluxo em caso de incidente e seguir o [procedimento de recuperação](ATUALIZACOES_0_8.md). Publicar a atribuição da Fundação e os links dos responsáveis somente após aceitação.

Na consulta às [releases](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases), as cinco versões até v0.4.0 não listavam ativos .exe diretos. Falta comprovar distribuição pública anterior do Setup, reputação suficiente e elegibilidade de todos os componentes. Os termos consultados não asseguram aceitação a desenvolvedores brasileiros. A seleção é individual por projeto. Confirmar a ausência de licenciamento duplo do projeto e conferir nome e versão dos recursos PE de cada executável.

## Integração preparada e inativa

A [ação local](../.github/actions/signpath/action.yml) não tem chamador. Após aceitação e autorização, instalar o aplicativo GitHub autorizado pela Fundação e configurar o [build confiável](https://docs.signpath.io/trusted-build-systems/github). Definir artefato raiz zip-file com lista fechada de PEs próprios. Produzir os binários de uma tag protegida em runner GitHub hospedado, com ações revisadas e fixadas por SHA. Transferir o ID do upload da mesma execução para artifact. Usar um job manual protegido por desktop-signing e revisores, com actions read e contents read. Mapear organization, project e policy aos identificadores aprovados e token exclusivamente ao segredo de ambiente SIGNPATH_API_TOKEN. Só habilitar SIGNPATH_ENABLED após revisão. Validar assinaturas e carimbos em work/signpath-reviewed, reempacotar e tratar desinstalador e Setup em etapas aprovadas separadas. Nunca dar o token ao build de PR. O caminho existente de certificado próprio é independente.

Regenerar [inventário](dependencies.json) com python scripts/dependency_inventory.py no ambiente limpo após instalar requirements-dev.txt e npm ci. Inclui ferramentas e pacotes opcionais do lock, inclusive de outras plataformas. Conferir o conteúdo realmente distribuído com os relatórios de build, fontes, NOTICES e os dois arquivos THIRD_PARTY. Complementar com WebView2 SDK 1.0.2903.40, runtime offline, .NET Framework 4.8, PyInstaller e motores nativos do artefato específico. Revisar manualmente termos e compatibilidade antes de submeter.

## Privacidade

O atualizador consulta o GitHub e seus servidores de ativos por HTTPS. O provedor recebe IP, cabeçalhos e recursos solicitados. O manifesto e os pacotes não exigem enviar chats, modelos, anexos ou o banco. A consulta diária pode ser desativada nas configurações. Backups ficam no perfil local e podem conter conversas. Proteja-os como o original. Downloads de modelos, ferramentas de internet, extensões e servidores MCP podem transmitir dados aos serviços escolhidos conforme suas permissões. Confira o destino e o conteúdo antes de autorizar. O WebView2 segue a política da Microsoft. Consulte a [privacidade do GitHub](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement) e a [privacidade da Microsoft](https://privacy.microsoft.com/privacystatement).

## Opções no Brasil

Como alternativa gratuita, assinaturas Git e Ed25519 permitem conferir origem do código e atualizações a partir de uma base confiável. O Windows continua sem editor Authenticode verificado. Para contratação, [Sectigo Brasil](https://www.sectigo.com.br/produtos/order.php) e [GlobalSign](https://shop.globalsign.com/pt-br/code-signing) são pontos de consulta. Confirmar por escrito se aceitam CPF ou exigem pessoa jurídica, documentação brasileira, entrega do token ou HSM remoto, carimbo e custo de renovação. Nenhuma contratação ou candidatura foi realizada.

## Dossiê para revisão antes do envio

O pedido continua em preparação. Apresentar como evidência o histórico de [ações do projeto](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/workflows/windows.yml), as versões publicadas no mesmo formato quando existirem, os commits verificados e a matriz de testes de cada pacote. Os ensaios Ed25519 são independentes do certificado Authenticode. Não atribuir à Fundação autoria ou aprovação dos instaladores experimentais.

Antes de enviar, preencher a lista com links públicos auditáveis.

- [ ] Identificar integrantes, funções e substitutos da equipe mantenedora e o aprovador independente com MFA.
- [ ] Apresentar histórico de distribuição do instalador e evidências de uso e reputação. Pré-releases recentes não garantem aceitação.
- [ ] Confirmar direitos, ausência de licenciamento comercial duplo e elegibilidade de cada componente, incluindo a exceção do runtime WebView2 e o empacotamento dos pesos. Qwen2.5 Coder 1,5B é opcional e externo. O modelo oficial tem [licença Apache 2.0](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF).
- [ ] Anexar SBOM, fontes, configurações de build, versões PE, hashes e relação fechada dos executáveis próprios. Resolver exceções com a Fundação antes da assinatura.
- [ ] Revisar a política de privacidade e publicar o contato de segurança. Proteger tags e ambiente com revisores e concluir a integração do build confiável após aprovação.
- [ ] Obter aprovação expressa para envio da candidatura. Não instalar aplicativo externo nem enviar dados da equipe sem ela.
