# 0.9.4 Beta • Auditoria da base e plano de integração

## Decisão

Avançar somente mediante revisão. A 0.9.3 continua pública. Esta primeira entrega documenta a base, sem mudanças no produto, catálogo servido, instalador ou site. Os números das etapas são do plano e não correspondem aos números de PR do GitHub.

## Identidade e evidência

- [Release v0.9.3](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.9.3), publicada em 30/12/2026 no canal estável como Beta. A tag anotada aponta para `8b52b4b9fc3ace5fb391e2b02883fce7301e14c5`.
- [Base da auditoria](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/commit/2e83b428fc972fc7ed837fb7f15fbfbcc45292b4) em main. A comparação com a tag mostra 11 arquivos de documentação, site e Pages. Nenhuma alteração de execução.
- SHA-256 do Setup de 926.853.076 bytes recalculado na cópia local e comparado com o digest do GitHub. Coincide em `0cf5b1b42ec4b33ee046746d42a35dd86dd1d945240a0f1393e16667e74488da`. Isto verifica identidade dos bytes. Authenticode é uma verificação separada.
- [PR #25](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/pull/25) em rascunho, única aberta no levantamento. Em `993c44e`, passaram chat-ui, media-proof, media-vulkan, video-codecs e windows. sign-desktop e signpath-review foram puladas. Esses resultados não cobrem alterações locais posteriores.
- Quatro arquivos em `.github/workflows` na base. O GitHub também lista o fluxo Testes em `checks.yml`, ausente da árvore auditada. Não contabilizá-lo como verificação executada. O fluxo chat-ui roda pytest e oito roteiros Chromium. windows separa ONEFILE e ONEDIR. pages e publish-preview são de distribuição e ficaram fora da execução.
- A prévia de desenvolvimento já contém trabalho de seleção, API, mídia e instalação. Preservar as alterações locais em separado e revisar por assunto. Antes de integrar, comparar cada mudança com a main e com a #25. Uma versão impressa na tela não identifica a árvore de código.

## Mapa do que aproveitar

| Área | Evidência na base | Consequência para a 0.9.4 |
|---|---|---|
| Interface e desktop | React/Vite em `frontend/src`, WinForms/WebView2 em `desktop/Studio.cs`, FastAPI em `backend/app.py` | Manter recursos empacotados e testar teclado, janelas pequenas e WebView2 sem Node em produção. |
| Inferência | `providers.py` define preparação, fluxo e cancelamento. `engine.py` distingue Central Engine e KoboldCpp. `engine/src/main.cpp` usa CPU. | Preservar o motor padrão, medir cancelamento e separar capacidades de texto das de GPU multimídia. |
| API | `api_config.py`, `api_vault.py`, `api_probe.py`, `api_chat.py`, `api_tasks.py` | Reutilizar cofre Windows, HTTPS, validação de IP, recusa de redirecionamentos e limite de chamadas. Usar simuladores isolados. Não ampliar acesso à rede local no conector externo. |
| Agente | `agent_tools.py` expõe escrita e comando em Build. `turns.py` controla pedidos e `revisions.py` registra mudanças. | Testar Plan também com habilidades, MCP e consultas externas. Aprovar uma ferramenta não isola o processo no sistema operacional. |
| Extensões | `extensions.py`, `import_packages.py`, `mcp_bridge.py` e tabelas próprias | Manter aprovação por ação e revisar ciclo de vida, revogação e dependências de terceiros. |
| Dados | `storage.py` usa SQLite WAL, vínculos de mensagens e anexos, revisões e backup SQLite. `data_paths.py` copia a base e verifica integridade. | Testar recuperação com origem preservada, incluindo mídia, índices e extensões. Evitar cópia simples de banco aberto. |
| Documentos e memória | `attachments.py` lê texto, PDF, DOCX, imagens e XLSX limitado a dez planilhas e 2.000 linhas. `context_memory.py` valida resumos por conversa. | Separar anexos e resumos de uma futura biblioteca semântica persistente. Exigir referências e isolamento por projeto. |
| Modelos | `desktop_starter.py` e `scripts/build_desktop.ps1` confirmam Qwen3.5 0.8B Q4_K_M externo aos executáveis. `gguf.py`, `chat_library.py`, `chat_recommendations.py`, `model_catalog.py` | A revisão 1 do catálogo passou na verificação Ed25519 e contém Qwen3.5 0.8B e Qwen2.5 0.5B. O Coder 1.5B tem caminho próprio. Não servir a revisão 2 sem assinatura. |
| Recursos | `domain.py`, `engine.py`, `media_budget.py`, `media_service.py` | Tratar perfis como estimativas, medir picos de inicialização e impedir competição entre chat e mídia. Memória compartilhada faz parte da RAM. |
| Multimídia | `media_catalog.py`, `media_native.py`, `media_exports.py`, `media_store.py` | A base aceita o identificador imagem para vídeo no esquema, mas não oferece esse fluxo completo. Validar a prévia TI2V com motor e hardware reais. Não confundir seleção de imagem com inferência. |
| Atualizações | `release_check.py`, `update_bundle.py`, `scripts/studio_updater.py` | A consulta automática pode ser habilitada por padrão quando há chave e StudioUpdate.exe. O modo offline explícito deve incluir essa tarefa, catálogos, downloads e extensões. Validar rollback e downgrade em perfis descartáveis. |

## Medições do Dell

Evidência histórica local do motor distribuído na 0.9.3, separada das novas suítes de regressão. Dell i5-7200U, 8 GB, Intel HD 620. Central Engine CPU, duas threads, contexto 2.048, temperatura zero, 100 casos central100-v1 com 24 tokens por resposta. GGUF `bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517`. Motor `9e087e0cca087e918dbb6d778afa6ef6b9140d5407d0b81b4b274664ab05c5ac`.

| Medida | Resultado |
|---|---:|
| Casos concluídos | 100/100 |
| Respostas exatas | 12/100 |
| Primeiro texto, mediana / p95 por posto | 0,594 / 0,718 s |
| Resposta completa, mediana / p95 por posto | 1,680 / 2,079 s |
| Memória residente máxima observada do motor | 824 MiB |

O pico exclui WebView2, backend e outros processos. O ensaio de 96 tokens do integrado também teve 12 acertos e 824 MiB. O 2B Q4_K_M teve 34 acertos, 1.912 MiB e 9,99 tokens/s com 96 tokens. É um candidato para máquinas com folga, sem substituição automática. O Granite 3B e o Qwen 4B foram interrompidos na carga com 24 tokens e não iniciados no ensaio de 96 por insuficiência de memória. Não inferir compatibilidade a partir do tamanho. Não há comparação válida com concorrentes nesta auditoria.

Para repetir, usar o executor da #25 com os mesmos hashes e parâmetros, lote 128 e uma saída nova por execução. Medir depois com o Studio completo, computador ocioso, mesmo plano de energia, tempos frios e aquecidos separados. Registrar memória total disponível, árvore de processos, falhas, cancelamentos e recuperação. Evitar comparar tempos de suítes simultâneas como desempenho do motor.

## Dependências e distribuição

O inventário da base fixa 11 dependências Python diretas em requirements.txt. A verificação offline de compatibilidade encontrou 52 pacotes compatíveis no ambiente Windows. No package-lock do frontend há 107 entradas de produção além da raiz, sendo 104 MIT, duas ISC e uma BSD-3-Clause. Conferir pelo campo dev do lock, sem contar ferramentas de build como componentes enviados. Compatibilidade de versões não certifica ausência de vulnerabilidades.

O [inventário de distribuição](LICENCAS_E_ORIGENS.md) identifica o Studio como AGPL-3.0-or-later e o motor como integração de llama.cpp/ggml MIT. Preservar o acesso às fontes correspondentes e os avisos em ONEFILE, ONEDIR, Setup e atualização. Os dois modelos do catálogo v1 declaram Apache-2.0. Não estender essa licença a outros pesos. Revisar licenças dos componentes do Wan, Stable Diffusion, FFmpeg e codecs, runtime Visual C++, WebView2 e binários transitivos por hash do pacote final. Atualizar THIRD_PARTY_FRONTEND.txt e THIRD_PARTY_PYTHON.txt com os builds. Não houve parecer jurídico, consulta a bases de vulnerabilidades ou revalidação de todos os artefatos de terceiros nesta etapa.

## Validação da base

| Plataforma | Ambiente | Aprovados | Falhas | Ignorados | Tempo |
|---|---|---:|---:|---:|---:|
| Windows 11 | Dell físico, Python 3.12 | 797 | 0 | 1 | 230,67 s |
| Ubuntu 24.04 | WSL no mesmo Dell, Python 3.12 | 797 | 0 | 1 | 166,50 s |

As duas execuções usaram `python -m pytest -q --durations=8 --junitxml=resultado.xml` em árvores isoladas da mesma revisão, com ambientes pré-existentes. A contagem representa o mesmo conjunto em dois ambientes. O Windows pulou `test_process_lifecycle_owned_only` por usar executável POSIX. O WSL pulou `test_native_vault_isolated_target` por depender do Credential Manager. Cada suíte emitiu um aviso de depreciação de httpx no TestClient do Starlette. Avaliar a migração do cliente de testes em separado. Manter os testes de processo dos pacotes Windows no CI. Utilizar credenciais sintéticas nos testes.

No Chromium do WSL passaram os oito roteiros do fluxo chat-ui em `tests/browser`. Foram executados check_chat_regressions, check_features04, check_catalog05, check_work_panel, check_presets_context, check_welcome_catalog, check_api_config e check_media_studio. Os roteiros usam dados controlados. Não comprovam inferência de vídeo, uso de API comercial nem compatibilidade com outra GPU.

## Sequência de revisão e aceitação

| Etapa | Escopo e dependências | Evidência mínima antes de integrar |
|---|---|---|
| 1 | Esta auditoria | Identificar a base, registrar medições e separar mudanças locais, remotas e publicadas. |
| 2 | Continuar a #25. Biblioteca unificada e recomendações por finalidade | Validar cinco faixas até 8, 16, 32, 64 e 128 GB e preservar resolução acima disso. Testar fronteiras de RAM, CPU e VRAM, contexto, KV e modelo desconhecido. Conferir hash, origem, licença, revisão, retomada e remoção sem apagar originais. Isolar Loyal, Bonsai e candidatos sem inferência comprovada. |
| 3 | Perfis adaptativos e baixo consumo sobre 2 | Testar os seis perfis, concorrência, recuperação e descarregamento opcional. Não mudar geração ativa. Medir RAM e latência em CPU antes de investigar GPU. |
| 4 | Central de motores sobre 3 | Ollama e LM Studio opcionais, seleção explícita, listagem, estado, cancelamento e falhas isoladas. Preservar Central Engine, KoboldCpp e API HTTPS sem troca automática. Incorporar e testar separadamente os ajustes locais de tokens. |
| 5 | Bibliotecas de conhecimento sobre 3 e 4 | Indexação local incremental, busca híbrida, citações por página e trecho, OCR opcional, ausência de evidência, exclusão e recuperação de índices. |
| 6 | Agente e programação sobre 4 e 5 | Plan somente leitura. Build com prévia, aprovação e reversão verificável. Testar Git em leitura, escopo de arquivos, limites, comandos, interrupção e instruções não confiáveis. |
| 7 | Assistentes, projetos e memória sobre 5 e 6 | Isolar ferramentas, modelos, fontes e memória por projeto e assistente. Exigir escolha transparente, edição, exclusão, exportação e proteção de credenciais. |
| 8 | Comparações sobre 2 a 4 | Repetir tarefas por finalidade com parâmetros e hashes iguais, em série. Registrar TTFT, vazão, CPU, GPU, RAM, acurácia e falhas. Sem alegações competitivas sem ensaio equivalente. |
| 9 | Extensões sobre 6 e 7 | Catálogo curado, origem, licença, compatibilidade, consentimento e revogação por extensão. Verificar MCP, eventos, desativação e remoção sem execução implícita. |
| 10 | Multimídia sobre 3 e 4 | Reaproveitar a prévia de imagens, vídeo, galeria e configuração inicial. Validar imagem para imagem e TI2V com pesos reais em equipamento adequado, fila, cancelamento e exportação. Avaliar ComfyUI e voz em separado, desligados por padrão. |
| 11 | Interface sobre as anteriores | Testar navegação, pesquisa, temas, teclado, português e inglês, indicadores, assistente e início offline em tela pequena. Preservar o visual aprovado do seletor. |
| 12 | Segurança e recuperação transversais | Bloquear tráfego externo iniciado pelo aplicativo no modo offline explícito. Documentar limites de subprocessos. Revisar credenciais, permissões, downloads, assinaturas, dependências, origem de arquivos, restauração e Authenticode. |
| 13 | Homologação e distribuição após as anteriores | Provar instalação limpa, migração incremental real 0.9.3 → 0.9.4 e rollback com dados fictícios. Verificar paridade ONEFILE e ONEDIR, Setup, hashes, manifestos e catálogo assinados, fontes, manual, site e notas. Exigir aprovação do proprietário. |

P0 cobre preservação, catálogo, perfis, estabilidade, offline, segurança e recuperação. P1 cobre provedores, documentos, agente, projetos, memória, assistentes, benchmarks e experiência de uso. P2 inclui aceleração, modelos experimentais, ComfyUI, voz e mídia avançada. Nenhum item experimental deve ser ativado por padrão. O número da etapa não adia os controles de segurança de uma mudança.

Cada etapa deve usar branch própria, testes de comportamento antes da implementação, regressão, revisão de segurança, desempenho e licenças, documentação, commit assinado quando disponível e PR para revisão. Integrar somente após autorização e verificações obrigatórias. Sem lançamentos públicos intermediários.

## Pendências

Não houve nova instalação, atualização ou restauração real nesta auditoria. A homologação anterior não cobre o próximo instalador. Faltam medições completas da 0.9.4 no Dell, equipamentos adicionais de 16 a 128 GB, GPU dedicada, auditoria final de dependências, validação de pacotes, revisão das extensões e consentimentos, catálogo assinado e ensaio de recuperação. Identificar separadamente simulações, WSL e máquinas físicas. A 0.9.4 ainda não está homologada.
