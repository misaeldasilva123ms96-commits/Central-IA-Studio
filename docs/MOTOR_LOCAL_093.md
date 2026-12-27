# Dependências do motor local na 0.9.2

Levantamento da base `366d41e`, antes da abstração. O objetivo desta primeira PR é separar inferência de gerenciamento do processo sem mudar a API HTTP ou a interface visual.

| Caminho | Responsabilidade e dependência | Cobertura existente |
| --- | --- | --- |
| `backend/app.py` e `engine.py` | Uma instância por aplicação, pool HTTP, estado em /api/engine e /api/metrics, preparação da geração, eventos SSE, estatísticas e /api/abort. Central Engine interrompe por desconexão. KoboldCpp usa a chave da requisição. | test_central, test_desktop_session, check_chat_regressions |
| `backend/turns.py` | Chat simples e agente com ferramentas nativas ou em texto. Reutiliza a chave de geração nas rodadas. Propaga o mesmo sinal de interrupção a aprovações e execução. | test_features04, test_web_consent |
| `backend/context_memory.py` | Consulta contexto e controle de raciocínio. Prepara com tolerância a excesso para avaliar compactação. Gera resumos em fluxo, com a mesma chave e cancelamento. | test_context_memory, check_presets_context |
| `backend/attachments.py`, `storage.py`, `app.py` | Extração, associação à mensagem e montagem do histórico ocorrem antes da preparação. O motor recebe o conteúdo já selecionado. | test_attachment_pipe, test_runtime_distributions |
| `backend/agent_tools.py`, `extensions.py`, `mcp_bridge.py` | O agente mantém o controle de permissões, scripts, conexões e aprovação. A trava de geração impede alterações concorrentes na configuração. | test_extensions, test_import_mcp, test_web_consent |
| `backend/desktop_starter.py`, `chat_library.py`, `gguf.py`, `domain.py`, `runtime.py` | Seleção do modelo inicial, biblioteca, validação do endereço local, carregamento e processo. O assistente usa a API interna. | test_desktop_starter, test_model_catalog, check_welcome_catalog |
| `backend/media_api.py`, `media_service.py`, `release_check.py` | Assistência de prompts usa texto local. Pausa e retomada por memória e bloqueios durante atualização dependem do motor e das travas originais. Motores de imagem e vídeo são independentes. | test_media_api, test_release_check, check_media_studio |
| `frontend/src` | main, api, Chat, Composer, Modules, ModelCatalog, MediaStudio e SidebarFooter consomem estado e eventos da API interna. | Roteiros de navegador em tests/browser |
| `scripts` e `engine/tests` | measure_optimizations usa Engine diretamente. avaliar_portugues, test_desktop_chat, test_windows_distribution e test_engine_http exercitam os contratos HTTP. | Testes de distribuição e inferência |

## Limite da abstração

`InferenceProvider` descreve estado, capacidade de raciocínio, preparação, fluxo e interrupção. `LocalProvider` delega ao mesmo `Engine` exposto por `app.state.engine`. A criação da chave, a limpeza do sinal e a exclusão mútua continuam sob responsabilidade dos chamadores originais. O adaptador devolve o iterador original para preservar fechamento, exceções e cancelamento. Não cria processo, cliente HTTP, configuração ou rota.

Os testes de caracterização em `tests/test_local_provider.py` usam um servidor em loopback. Os quatro casos iniciais passaram na base sem o adaptador. A integração deve manter o mesmo estado, os mesmos limites e eventos e os dois protocolos de interrupção.
