# Auditoria inicial — Multimídia 0.7

Base auditada: commit 993c59fe4708d08bf5c4ee667e0781604f91eddb da main, versão 0.6.0.
Branch de trabalho: feat/central-ia-studio-0.7-multimedia. A atualização permanece experimental e não está liberada para merge/release.

## Estado observado antes da implementação

- React 19.1.0/Vite 6.3.5, FastAPI 0.115.12, Python 3.12 e SQLite WAL. Não há Electron.
- Central Engine 0.3.0 compilado estaticamente com llama.cpp d1044bc82712fbf08996080bef6298b24a27e9c7; CPU com AVX2/FMA/F16C. KoboldCpp externo continua opcional.
- O launcher separa recursos de dados persistentes, trata freeze_support antes do backend, mantém lock da base e Windows Job Object para seus descendentes.
- Engine possui locks de geração e ciclo de vida, conexão HTTP local e propriedade explícita do processo. Um motor externo não pode ser descarregado pelo Studio.
- Persistência no esquema 1 guarda conversas, anexos, perfis, revisões, plugins e MCP. ONEFILE e ONEDIR usam a mesma base em LocalAppData; GGUFs permanecem externos.
- A biblioteca atual descobre GGUF sem reconhecer pacotes de difusão. Os metadados não comprovam compatibilidade. Componentes Wan não devem ser oferecidos ao motor textual.
- Não existe fila multimídia, armazenamento de mídia, instalador de pesos com SHA/retomada, adaptação sd-cli nem exportação FFmpeg.
- Ambos os formatos usam o mesmo build_resources.py, código e versão. O workflow só disponibiliza arquivos depois dos dois testes e intercâmbio. Esse contrato será mantido.
- A segurança existente exige Host/Origin local e token para mutações, proíbe shell na CLI textual e mantém aprovações de Agente/MCP. Novas rotas precisam passar pela mesma proteção.

## Linha de base executada novamente

A execução foi iniciada nos workflows existentes, sem modificar código da main:

- Windows: https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/44001989135
- Interface: https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/44001989172

Windows concluído com sucesso: 135 testes aprovados e um skip preexistente específico de plataforma; os dois formatos foram compilados/testados separadamente, com intercâmbio bidirecional da base, mesma versão/commit/esquema/payload e inferência textual real com fixture de pesos aleatórios. Não se trata de inferência multimídia.
Após fixar Ubuntu 24.04, o workflow inicial da branch (run 46905725658) aprovou 136 testes de backend e as cinco suítes de navegador existentes.

O build React da main passou. A suíte Linux não chegou ao navegador: ubuntu-latest passou para Ubuntu 26.04 e o Playwright 1.58.0 fixado rejeitou esse sistema. A correção é fixar ubuntu-24.04, sem alterar dependências de produção. Não apresentar essa falha de infraestrutura como regressão funcional da 0.7.

O ambiente Codex desta conversa falhou no provisionamento (environment_startup_failed), sem terminal utilizável. Os testes acessíveis são executados pelo GitHub Actions. Não há evidência de uma RX 550 disponível; a certificação física dessa GPU permanece pendente.

## Riscos e decisões de integração

1. Separar os dois motores por processo, diretório e ciclo de vida. Não carregar as duas revisões de GGML no Python ou no mesmo link C++.
2. Acrescentar armazenamento e migrações com backup consistente, preservando tabelas existentes. Mídia fica em arquivos gerenciados; o banco guarda metadados.
3. Registrar componentes por função (difusão, encoder, VAE) e compartilhar arquivos existentes, sem duplicar downloads.
4. Congelar revisões e hashes obtidos das fontes; uma ausência de SHA ou revisão impede instalação. Nenhum hash deve ser estimado.
5. Capturar --help e resultados reais de diagnóstico da revisão instalada. A revisão candidata consultada do upstream é f93d45bb33bccf15ccfd8df63202b63431c7dc83; ela NÃO é certificação de inferência nem seleção automática de master para produção.
6. A documentação atual distingue Wan T2V, I2V e VACE. T2V sozinho não habilita imagem para vídeo. Opções antigas de flash attention e backends não podem ser presumidas.
7. Instalação de modelos e componentes exige autorização explícita no app. A auditoria de metadados não baixa pesos. Inferência local não depende de contas ou chaves externas.
8. Uma fila com concorrência um deve coordenar recursos textuais/multimídia. Descarregar só processo textual próprio e somente após consentimento; não parar servidor externo.
9. Exportação deve verificar codecs e conservar o original se falhar. FPS muda a reprodução, não cria quadros.
10. Perfis RX 550 são candidatos experimentais. Detecção de GPU/VRAM não habilita selo de compatibilidade; qualidade de 832x480/49 quadros não será recomendada automaticamente para 4 GB.
11. Retenção menor se aplica aos novos artefatos temporários. Não remover artefatos ou Releases anteriores. Cancelar execuções obsoletas da mesma PR sem interromper branches diferentes.

## Sequência de desenvolvimento e critérios de evidência

- Testes de domínio e manifestos: validação de quadros/resolução, funções dos componentes e rejeição de argumentos inseguros.
- Instalação: download autorizado, SHA-256, arquivos parciais/retomada, espaço em disco e cancelamento.
- Engine, recursos e fila: capacidades da CLI, processos próprios, persistência e recuperação após falha.
- API e Studio Multimídia: instalação/importação, modos simples/avançado, progresso real e galeria.
- Exportação, diagnóstico RX 550 e benchmarks exportáveis.
- Regressão de backend/navegador e teste separado dos dois formatos Windows.

Mocks de falhas e fixtures de exportação não comprovam inferência. A geração real de imagem/vídeo depende de modelos compatíveis verificados e execução documentada. O diagnóstico no computador de destino será necessário para qualquer afirmação sobre a RX 550. Nenhuma dessas capacidades está declarada entregue por esta auditoria.
