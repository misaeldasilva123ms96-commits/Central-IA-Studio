# Auditoria independente do ponto de partida do PR #13

Este registro histórico avalia exclusivamente `789a47fb8a59914d4d12aab2876b86ba6053b36c`.
Correções e novos artefatos posteriores exigem evidências associadas ao respectivo SHA.
A base é `efe7da57f100d4b65707d9633e4bd94b1ca21681`, merge do PR #12.
A comparação de 21 arquivos mostra mudanças na distribuição, inicialização, dependências,
testes e proteção de instalações multimídia. Nenhum componente React foi removido.
Isso não comprova paridade de comportamento dentro de uma janela nativa.

## Critério de evidência

Foram consultadas as etapas das execuções [Windows do PR](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/50526031385)
e [interface do PR](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/50526031356).
Os arquivos BUILD_REPORT.json, TEST_RESULTS.json e work/test-{onedir,onefile}.json
de Diagnostico-dos-testes-Windows foram lidos para esse PR e para a
[base 0.7](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/50523842827).
Os dois relatórios de build identificam os SHAs acima. A aprovação das etapas
do GitHub é evidência remota. A revisão local ocorreu em Linux, sem executar o Setup Windows.

As classificações abaixo se aplicam somente ao escopo indicado em cada linha.
**V** significa implementado e validado, **I** implementado, mas não validado,
**P** parcialmente implementado, **N** não implementado e **B** bloqueado por
limitação técnica ou de ambiente.

## Matriz dos 25 grupos solicitados

| Grupo | Estado | Evidência e limite |
|---|---|---|
| 1. Repositório | V | Histórico, diferença da main, workflows, testes, AGENTS.md e PRs identificados. |
| 2. Desktop único | P | Existe Setup x64, mas o primeiro chat exige pesos externos. |
| 3. Regras | P | PR em rascunho, sem merge do PR #13. A mudança de política de distribuição ocorreu cedo demais. |
| 4. Auditoria e base | V | PR #12 já integrado. Branch independente feat/desktop-0.8 com estabilização em 17fab41 antes da janela. |
| 5. Camada nativa | V | React, FastAPI, Uvicorn, SQLite, PyInstaller ONEDIR e WinForms com WebView2 chegaram à interface no runner. |
| 5. PyWebView | N | Não há prova de conceito PyWebView nem comparação com Tauri. A prova WinForms não responde pela compatibilidade desses outros renderizadores. |
| 6. Janela | V | CentralDesktop.exe inicializa o backend oculto, espera a porta local e verifica .app-shell. O smoke fecha a janela e procura o serviço remanescente. |
| 6. Recursos de janela | I | Controles padrão WinForms, atalhos e portabilidade do perfil via DataLock. Falta verificar pelo menu Iniciar com duas instâncias. |
| 6. Personalização | N | Studio.cs cria janela 1280×840 centralizada em toda abertura. Falta restaurar posição, exibir progresso e fornecer diagnóstico no navegador pela janela. |
| 7. Dependências | P | ONEDIR inclui frontend, Python, motores, mídia e bibliotecas. build_desktop.ps1 acrescenta .NET Framework 4.8 como pré-requisito e WebView2 offline com Authenticode. Faltam prova em máquina limpa e inventário binário fechado. |
| 7. WebView2 ausente | B | HasWebView2 e PrepareToInstall estão implementados. O teste não registrou execução real sem o runtime anterior. |
| 8. Assistente | P | Inno Setup em pt-BR com instalação por usuário e atalho opcional. DisableDirPage=yes. Faltam seleção de bibliotecas, modelos, espaço por volume, licenças, diagnóstico e recuperação guiada. |
| 9. Texto inicial | N | Setup não adiciona GGUF. O teste do motor usa pesos aleatórios externos. A verificação .app-shell não envia mensagem. |
| 10. Imagem e vídeo | V | Execução CPU com SD 1.5 e Wan 2.1 nos dois formatos internos, galeria compartilhada, exportação e reprodução, descritas abaixo. |
| 10. Componentes opcionais | P | media_downloads.py valida autorização, espaço, checkpoints, redirecionamentos, tamanho e hash no aplicativo. Falta escolher os modelos no Setup. |
| 11. Otimização | P | Há perfis, diagnóstico DXGI, threads, filas e cancelamento. Faltam medições de toda a árvore, política de pressão de RAM com chat carregado e comprovação de execução em cada GPU. |
| 11. Dell e outras máquinas | B | Não há medições no i5-7200U com 8 GB e HD 620, nem comparação controlada de 16 e 32 GB, Vulkan e CUDA. |
| 12. Migração | V | data_paths.py usa quick_check, backup SQLite, estágio e recusa destino não vazio. Os testes de distribuição registraram preservação de origem e intercâmbio bidirecional dos formatos 0.7 compatíveis com o esquema. |
| 12. Migração pelo Setup | P | Reutiliza o padrão em LOCALAPPDATA. Falta provar passagem de instalação anterior completa, caminhos externos em outro disco e isolamento entre usuários pelo instalador. |
| 13. Atualizações | N | publish-preview.yml anexa a rascunho manualmente. Não fornece canais ao usuário, busca configurável, assinatura de pacote, bloqueio de downgrade, backup e reversão. |
| 14. Segurança | P | Há controles de origem, operações de escrita e processos. A API de leitura e os componentes externos exigem ações abaixo. |
| 14. Assinatura confiável | B | Sem certificado autorizado do editor. O SHA-256 e a assinatura Microsoft do runtime não autenticam o Setup do Studio. |
| 15. Licenças | P | AGPL-3.0-or-later, avisos Python/npm, fontes do motor e FFmpeg existentes. Falta fechar redistribuição de cada componente do Setup, incluindo WebView2, avisos do wrapper e modelos. |
| 16. Linux | P | Backend e testes de navegador compartilhados. WinForms/Inno são específicos de Windows. Avaliar .deb com dependências declaradas e AppImage com runtime privado após testar renderizador e motores no Linux. |
| 17. UX | P | Chat, configurações, agente, extensões, MCP, galeria e Studio existentes. Faltam central de atualizações, reparação guiada e paridade funcional validada dentro da janela. |
| 18. Reinstalação | V | test_desktop.ps1 instala duas vezes a mesma versão em caminho com espaços, abre, desinstala e confere preserve.txt. |
| 18. Reparação | P | Reinstalar substitui arquivos. Não foi validada recuperação após interrupção, preservação de uma biblioteca real completa ou exclusão de dados com confirmação separada. |
| 19. CI | P | Compila, testa, instala, verifica e publica artefato experimental. Faltam atualização entre versões, máquina limpa, chat treinado instalado e cobertura de assinatura. |
| 20. Testes | P | Há testes de streaming, anexos, persistência, MCP, ACL, mídia e encerramento. Faltam cenários físicos e falhas de instalação listados abaixo. |
| 21. Transição | P | Preservou scripts e testes. AGENTS.md e workflow já retiraram os dois pacotes de aplicativo dos novos artefatos públicos antes da homologação. |
| 22. Fases | P | Commits separados para estabilização, shell e dependências. Faltam critérios de saída das etapas seguintes. |
| 23. Entregáveis | P | Artefatos de Setup, hashes, diagnóstico, fontes e mídia separados. Faltam SBOM integrado, resultados específicos do desktop e guias completos de atualização e recuperação. |
| 24. Homologação | B | Chat inicial, segurança, atualização e aceitação física pendentes. Não liberar. |
| 25. Autonomia | V | PR #13 aberto em rascunho, preservando a main. Não autoriza merge ou publicação. |

## Desempenho medido e preservação das funcionalidades

Duas aberturas por formato. Cada célula com duas medidas preserva a ordem das
execuções. Windows Server 2022, 2 núcleos e 4 processadores lógicos, aproximadamente
16 GiB. A 0.7 rodou em AMD e a 0.8 em Intel, sem limpeza forçada de cache.

| Base e formato | Início (s) | RSS ocioso só do gerenciador (MiB) | Encerramento (s) | Bytes instalados |
|---|---|---|---|---:|
| 0.7 ONEDIR | 1,214 / 1,187 | 73,6 / 73,6 | 0,287 / 0,343 | 637116628 |
| 0.8 ONEDIR | 1,174 / 1,163 | 78,8 / 77,4 | 0,366 / 0,280 | 641832351 |
| 0.7 ONEFILE | 4,972 / 4,446 | 72,8 / 73,8 | 0,647 / 0,674 | 264636650 |
| 0.8 ONEFILE | 5,463 / 4,922 | 76,6 / 76,7 | 0,737 / 0,739 | 267898265 |

Esses valores não medem WinForms, WebView2, um GGUF treinado ou o instalador.
A diferença de hardware impede atribuir as variações ao código. Os limites de
10 s e 500 MB continuam em aberto. Comparar compressão LZMA2 em builds do mesmo
SHA com a mesma versão do redistribuível, registrando também espaço temporário,
pico de memória e duração. Preservar instalador offline, licenças e fontes.

Os relatórios internos registram engine SSE, aborto e retomada, texto/PNG/PDF,
plugins e skills preservados, servidor MCP stdio, desligamento normal e forçado,
recuperação SQLite e motor externo preservado. Remover Python e Node do PATH
do teste não equivale a removê-los do Windows. Os seis scripts Playwright
passaram no navegador. Testar separadamente o agente, Markdown, streaming,
clipboard, seletor de arquivos e pastas, uploads, downloads, temas, atalhos,
plugins, MCP e exportações dentro da janela. Não inferir equivalência só pelo DOM.

O job media-proof pulou a inferência Wan avulsa. CPU e Vulkan reutilizaram
artefatos ou cache em vez de recompilar. A etapa distinta de inferência
congelada executou scripts/test_frozen_media_generation.py. A revisão baixou
Evidencia-Studio-Multimidia (17325237321) e conferiu o commit dos relatórios.

| Motor CPU e formato | Resultado | Tempo da tarefa | SHA-256 do arquivo |
|---|---|---:|---|
| Wan 2.1 Q4 ONEDIR | MP4 128×128, 5 quadros, 0,625 s | 77,87 s | a0cc03ccc4101ff4d8fcc8bb87786f5beea2da8d68bfdd0c4d9b0e74fc1fb5a5 |
| SD 1.5 Q4 ONEFILE | PNG 128×128 | 12,33 s | 14d68f8b28670f8f26cc7905ad28a5f62b07d7f53f719018f5e22a410e2c6299 |

O teste do navegador aguarda o evento ended, exporta GIF e verifica a galeria
entre os formatos. A inspeção local com ffprobe e FFmpeg decodificou os cinco
quadros com checksums distintos. ImageMagick identificou o PNG. A amostra não
mede qualidade, produção de 30 segundos ou execução na GPU integrada.

## Revisão de segurança do SHA inicial

- Prioridade alta. Em backend/app.py, local_security verifica Host, Origin,
  CSP, no-store e token nas escritas. GET /api/bootstrap entrega o próprio
  token, configurações, caminhos e extensões sem prova de posse da sessão.
  Exigir autenticação desde a leitura, inclusive em mídias e downloads.
  A porta dinâmica de run.py evita conflitos, porém não identifica o cliente.
- Studio.cs restringe navegação à origem local e abre HTTP(S) externo mediante
  interação. O perfil WebView2 é compartilhado entre bases do mesmo usuário.
  Validar isolamento, expiração das sessões, permissões e limpeza após falhas.
  ReadToEndAsync acumula saída do serviço por toda a sessão. Evitar armazenar
  erros privados completos e limitar o tamanho dos diagnósticos.
- backend/process_guard.py usa Job Object para descendentes do backend.
  A árvore do renderizador fica fora dessa garantia. O teste de remoção
  mede somente CentralIAStudio por nome. Registrar PIDs e horários de criação,
  sem fechar programas externos ou instâncias de outros perfis.
- mcp_bridge.py mantém credenciais de conexão em memória. O modo full dispensa
  confirmação de chamadas. Auditar concessão desse modo, herança de ambiente,
  argumentos privados em logs e permissões de cada plugin. Não habilitar
  automaticamente servidores externos importados.
- import_packages.py restringe destinos e rejeita links simbólicos. Conferir
  junctions e diretórios ancestrais no Windows. web.py filtra endereços não
  públicos e fixa o IP verificado em cada redirecionamento. Validar também
  proxies corporativos e demais clientes HTTP antes da liberação.
- O runtime Evergreen tem URL móvel e validação Authenticode da Microsoft.
  Registrar versão e hash por compilação. Auditar inventários de bibliotecas
  nativas, npm, Python e NuGet por SHA. Não confundir ausência de avisos no
  gerenciador de pacotes com aprovação do Defender ou reputação SmartScreen.
  Se houver bloqueio, interromper a instalação e guardar o nome da detecção,
  versão das definições e hash. Não criar exclusões ou desativar a proteção.

## Roteiro de aceite físico e recuperação

1. Usar VM descartável Windows 11 x64 em conta padrão, sem ferramentas de
   desenvolvimento e sem dependências instaladas manualmente. Registrar
   build, espaço, DLLs e versões antes do teste. Testar imagem sem WebView2
   somente se disponível, sem remover componentes do computador pessoal.
2. Conferir a assinatura do editor e o hash do artefato contra origem
   autenticada. Desconectar a rede, instalar em caminho com espaços e acentos,
   abrir pelo menu Iniciar e enviar pergunta em português. Registrar modelo,
   revisão, tempo até o primeiro token, tokens/s, resposta, cancelamento e
   persistência após reinício. Repetir com segunda instância e porta ocupada.
3. Repetir no Dell indicado. Amostrar a árvore completa por PID a cada segundo,
   inclusive processos msedgewebview2, motores e FFmpeg. Registrar CPU, RAM
   privada, RSS separado, E/S, disco livre e tempo até a interface interativa.
   Medir a frio e em três reaberturas, após 60 s ocioso, em inferência e após
   fechar. Não somar memória compartilhada como se fosse toda privada.
4. Usar cópias de perfis 0.7 de cada formato, com anexos, extensões, galeria e
   modelos em D:. Fechar o aplicativo e guardar cópia consistente da pasta e
   dos caminhos externos. Conferir PRAGMA integrity_check, contagens e hashes
   antes e depois. Testar duas contas. Recusar destino ocupado ou banco
   inválido. Para recuperação, restaurar em pasta vazia com versão compatível,
   mantendo origem e banco atualizado intactos.
5. Em VM com snapshot, testar disco insuficiente, rede interrompida, arquivo
   inválido, interrupção da instalação, atualização, reinício forçado, reparo,
   reinstalação e remoção. Verificar recuperação e preservação arquivo por
   arquivo. Sem atualizador confiável, não iniciar atualização automática.
6. Repetir chat e mídia com modelo e parâmetros idênticos no mesmo hardware,
   alternando texto e vídeo. Reproduzir o MP4 até o fim, conferir quadros e
   exportação. Guardar evidências sem dados pessoais e reprovar qualquer perda
   de dados, processo órfão, queda de qualidade oculta ou leitura sem sessão.
