# Continuidade da 0.9.2 Beta

Ler antes de retomar. Branch de integração **feat/central-ia-studio-0.9.2**, base 5e369b81759bca6b93e7dbd9e86dec0b6e5a9432. A PR 13 integrou o Desktop em ffb685b8 e a PR 14 integrou o consentimento em 15ac638e. A main só mudou documentação e site depois da tag 0.9.1. Referências anteriores são históricas. Não incorporar em bloco branches antigas divergentes.

## Inventário inicial

H significa concluído e homologado no cenário indicado, I implementado aguardando homologação, P parcial, N pendente, E experimental e B bloqueado por dependência externa. Os nomes de testes correspondem a tests/test_*.py ou roteiros em tests/browser. A coluna main registra a base anterior ao desenvolvimento.

|Capacidade|0.9.0|0.9.1|main|Implementação|Testes de referência|Ação na 0.9.2|
|---|---|---|---|---|---|---|
|Consentimento de Internet|P|H|H|agent_tools, web, turns|web_consent|Preservar regras no backend e rever revogação|
|API local e sessões|I|I|I|app, runtime|desktop_session|Revalidar isolamento e autenticação|
|Chat, streaming, cancelamento|H|H|H|Chat, turns|chat_regressions|Comparar tempo e qualidade|
|Anexos e histórico|I|I|I|attachments, storage|attachment_pipe|Testar migração de vínculos não vazios|
|Contexto e memória|I|I|I|context_memory|context_memory|Medir KV e contextos 2048 e 4096|
|Agente, ferramentas, revisões|P|P|P|revisions, agent_tools|features04|Validar capacidades por modelo|
|MCP, plugins e habilidades|I|H|H|extensions, mcp_bridge|extensions, import_mcp|Repetir aprovação e isolamento|
|Qwen2.5 integrado|H|H|H|desktop_starter|desktop_starter|Preservar seleção e acesso no catálogo|
|Qwen3.5 de demonstração|N|N|N|Central Engine a validar|Sem homologação|Verificar template, licença, inferência e instalação|
|Primeiro acesso|P|P|P|desktop_starter, main.jsx|desktop_starter|Opções de descoberta e dispensa persistente|
|Biblioteca GGUF e Coder|P|P|P|chat_library, gguf|setup_library|Generalizar instalação, deduplicação e retomada|
|Catálogo assinado de modelos|N|N|N|online_catalog trata extensões|Sem teste específico|Separar assinatura, descoberta, cache e validação|
|Perfis e recomendações|P|P|P|media_budget, chat_library|hardware_profiles|RAM livre, disco, contexto e perfis por finalidade|
|CPU e Vulkan|P|P|P|engine, media_native|media_native|Separar capacidade do motor e da máquina|
|Demais aceleradores|B|B|B|Sem GPU dedicada no Dell|Sem teste físico|Avaliar redistribuição e fallback|
|Imagem, vídeo, galeria e exportação|E|E|E|media_service, media_exports|media_api, media_exports|Diagnóstico prévio e cancelamento|
|Áudio, visão, OCR e vetores|N|N|N|Avaliação por modalidade|Sem homologação conjunta|Pesquisar motores locais e licenças|
|Interface, temas e acessibilidade|P|P|P|frontend/src|chat_regressions, work_panel|Revisar telas, teclado e indicação do modelo|
|Migração e SQLite|I|I|I|data_paths, storage|distribution_next|Verificar cópias antigas e perfis isolados|
|Setup, ONEFILE e ONEDIR|H|H|H|desktop, windows.yml|packaging, runtime_distributions|Validar separadamente e incluir um modelo no Setup|
|Atualização incremental e recuperação|H|H|H|release_check, update_bundle, studio_updater|release_check, recovery_090, update_bundle|Validar canais, interrupções, troca do modelo e rollback|
|Benchmark e ranking|P|P|P|generation_stats|Sem matriz de 100 casos|Criar suíte reproduzível antes de classificar|
|Assinatura de atualização e SBOM|H|H|H|desktop_evidence, publish-preview|update_bundle|Assinar artefatos novos e catálogo separadamente|
|Authenticode|B|B|B|SignPath|Sem certificado|Reunir evidências de adoção sem reenviar candidatura|
|Site e comunidade|P|P|P|pages.yml, site, docs|check_pages_release|Preparar material bilíngue e recrutar 5 a 10 voluntários|

## Evidências e decisões

- Tag v0.9.1 verificada localmente. Os tamanhos e SHA-256 declarados pelo GitHub para os 19 arquivos conferem com o inventário da publicação. CI Windows 51662351866, interface 51662351800 e Pages 51668711324 concluídos com sucesso.
- Referência histórica no Dell com Qwen2.5 e perfil isolado da 0.9.1. Uma resposta curta levou 5,27 s, primeiro token em 4,18 s, RSS observado de 605 MiB sem a interface WebView2 completa. Uma amostra não permite classificação. A atualização 0.9.0 para 0.9.1 exigiu 143.231.426 bytes de componentes.
- [Modelo original](https://huggingface.co/Qwen/Qwen3.5-0.8B) e [GGUF candidato](https://huggingface.co/ggml-org/Qwen3.5-0.8B-GGUF/tree/1c0b5292de5ccd62235595d1557c0d70d46c3d9d) declaram Apache-2.0. O mantenedor escolheu Q4_0 da ggml-org para o teste. Não assumir suporte a visão apenas pelo modelo de texto. Verificar redistribuição e avisos antes da inclusão.
- Manter o site publicado e a 0.9.1 intactos. Não promover a candidata com verificações críticas pendentes. Não publicar resultados de hardware indisponível.

## Registro

Auditoria inicial da base e inventário por domínio concluídos. Em curso a regressão local e a validação do modelo candidato. Próxima ação após conferir a integridade do GGUF é testar a inferência no motor distribuído e comparar com a referência antes de alterar o instalador. Reproduzir o histórico com git log --oneline 5e369b8..HEAD.
Regressão Windows da base 5e369b8 com 469 aprovações, um teste exclusivo de POSIX pulado e um aviso.

## Comparação física de texto em CPU

Dell Inspiron 5566, i5-7200U, 8 GB, Windows 11. Central Engine CPU da 0.9.1, duas threads, lote 128, cache KV q8_0, Jinja, temperatura zero, raciocínio desativado quando suportado. Cada modelo recebeu as mesmas 108 perguntas com contexto configurado em 2.048 e no máximo 24 tokens novos. [Resultados por categoria](BENCHMARK_092.json).

|Modelo|Respostas exatas|Pico RSS do motor (MiB)|Carga (s)|Mediana até primeiro texto (s)|Mediana total (s)|Decodificação (tokens/s)|
|---|---:|---:|---:|---:|---:|---:|
|Qwen2.5 0.5B Q4_K_M|27/108|488|0,94|0,453|0,899|22,44|
|Qwen3.5 0.8B Q4_0|16/108|958|1,55|0,578|1,821|15,42|
|Qwen3.5 0.8B Q4_K_M|30/108|825|1,52|0,563|1,337|15,49|

A pontuação mede adesão a respostas curtas. Explicações extras, blocos Markdown e truncamentos podem invalidar respostas com o conteúdo certo. Há nove variações por categoria. As questões de ferramentas medem decisões em texto. A segurança real é avaliada em testes de backend. Decodificação calculada pela soma dos tokens dividida pelo tempo agregado de geração dos logs do motor. Uma passagem por configuração, sem medir VRAM ou WebView2.

O [Q4_K_M da Unsloth](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/tree/6ab461498e2023f6e3c1baea90a8f0fe38ab64d0) é o candidato preferido entre os dois Qwen3.5. SHA-256 bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517, 532.517.120 bytes. O Q4_0 da ggml-org tem SHA-256 57d1997790d1744fba5b40a7317df71ea5e2acee28c47e78f0cce39c0703f8cf, 563.036.064 bytes. Ambos conferidos. O Qwen2.5 permanece a referência mais leve. A troca no instalador depende de homologação.

A primeira tentativa a 4.096 tokens parou por proteção de memória aos 1.485 MiB disponíveis durante o Q4_0. As duas execuções seguintes foram puladas por memória insuficiente. Repetir somente após liberação de memória. Usar uma pasta de saída inédita e os três modelos locais com python -m scripts.benchmark_chat --engine CAMINHO_DO_MOTOR --out PASTA_NOVA --context 4096 MODELO1 MODELO2 MODELO3.

O catálogo em desenvolvimento exige assinatura, confirmação de acesso à rede e revisão crescente. A publicação do catálogo, a integração de interface e a homologação de downloads permanecem pendentes.

## Retomada com 4.096 tokens

Após liberação de memória pelo mantenedor, cada modelo completou os mesmos 108 casos. São 648 respostas nas duas configurações, com as mesmas 108 perguntas repetidas nas seis execuções. O tamanho de contexto configurado não significa que cada pergunta ocupou toda a janela.

|Modelo|Exatas|Pico RSS do motor (MiB)|Carga (s)|Mediana até primeiro texto (s)|Mediana total (s)|Decodificação (tokens/s)|
|---|---:|---:|---:|---:|---:|---:|
|Qwen2.5 0.5B Q4_K_M|27/108|501|0,84|0,453|0,844|23,63|
|Qwen3.5 0.8B Q4_0|16/108|971|2,27|0,594|1,875|15,17|
|Qwen3.5 0.8B Q4_K_M|30/108|837|1,45|0,579|1,571|14,27|

Decisão de engenharia para a PR 15 iniciada em a05d22c. Usar Qwen3.5 Q4_K_M como demonstração de texto na candidata, a 2.048 tokens. O Qwen2.5 fica opcional. A amostra privilegia respostas curtas e cumprimento de formato. Não há evidência de superioridade geral ou de aptidão para agentes. Tempos são indicativos e a segunda rodada teve tarefas de desenvolvimento concorrentes.

A integração do catálogo local e da tela de boas-vindas está em teste. Pendências incluem testar o Setup da candidata, as atualizações de versões antigas, a assinatura real do catálogo e a interface com modelos verificados. Os checks 51670101951 e 51670101843 cobrem apenas o inventário inicial.

## Correção do chat de demonstração

A primeira candidata e5acae8 passou em 514 testes Windows (um exclusivo de POSIX pulado), 515 Linux e seis roteiros Chromium. Na execução física pelo código-fonte com o motor da 0.9.1 e o novo GGUF, a pergunta sobre a capital da França esgotou o limite de 64 tokens sem resposta visível. Reproduzido com o perfil original em controle isolado. Ao desativar o raciocínio implícito somente no chat simples do modelo integrado, a resposta correta foi persistida em sete deltas, com 1,56 s até o primeiro token. A escolha explícita de raciocínio é preservada. Repetir no instalador compilado com a correção. Perfis personalizados, modelos externos e o modo agente não devem herdar esse ajuste.

## Integração das recomendações

A correção 224b9e0 preserva a geração visível no modelo de demonstração. Os perfis do catálogo usam somente resultados comparáveis por suíte, hardware, contexto e amostra. O perfil Equilíbrio maximiza o menor valor relativo entre taxa de geração e respostas exatas. O teste de CPU não mede a GPU do destinatário. A [pesquisa de modelos](PESQUISA_MODELOS_092.md) cobre 40 fontes e não é uma lista de homologação. O piloto está em [preparação](community/PILOTO_092.md).

Regressão local com recomendações e descoberta em 26/12/2026. Windows com 527 aprovações e uma exceção POSIX. Linux em WSL com 528 aprovações. Sete roteiros Chromium aprovados, incluindo o catálogo com chave temporária e o assistente. Aguardando validação Windows dos pacotes desta revisão. Manter separadas as evidências da revisão anterior. A 0.9.1 permanece pública.
