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
