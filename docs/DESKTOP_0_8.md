# Central IA Studio 0.8.0 Desktop Edition

## Base e estabilização

A main efe7da57f100d4b65707d9633e4bd94b1ca21681 contém o merge do PR #12.
A árvore coincide com eec98b146f7fc9bc6bba494c3199c672c94d22bd da branch
feat/central-ia-studio-0.7-multimedia. O checkout estava limpo. A release
mais recente observada foi v0.4.0. Os commits anteriores tratavam do
encoder Wan, dos quadros e da biblioteca de modelos.

No [build do PR](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/50522284963)
foram verificados SHA-256 do GitHub, CRC do ZIP e commit de BUILD_REPORT.json
para os artefatos 17324206509 e 17323828100. O job media-proof pulou a
inferência avulsa. A compilação Vulkan e a compilação do motor CPU usaram
cache. A evidência de mídia válida vem do teste dos executáveis congelados
em CPU. O merge tem SHA próprio e exige sua própria verificação.

A base passou em 243 testes Linux. A estabilização 17fab41 serializa instalações
de mídia que compartilham componentes, impede a troca enquanto houver tarefa
pendente do modelo e preserva arquivos substituídos pelo usuário na remoção.
A regressão de preservação usa um arquivo efetivamente alterado. A suíte com
essa regressão passou em 244 testes antes da atualização das dependências.

## Implementação

O comando de CI scripts/build_desktop.ps1 utiliza o ZIP ONEDIR já verificado,
confere o commit e a versão, acrescenta a janela WinForms x64 em .NET Framework
4.8 e compila desktop/setup.iss no Inno Setup 6. A instalação em
%LOCALAPPDATA%\Programs\Central IA Studio inclui o WebView2 Evergreen offline
x64 da Microsoft, verificado por Authenticode na compilação. O runtime é
compartilhado e fica instalado. O computador precisa de Windows x64 compatível
com WebView2 e .NET Framework 4.8. O Setup do Studio requer assinatura própria
para comprovar editor. A assinatura Microsoft cobre apenas o redistribuível.

O atalho abre CentralDesktop.exe. A janela inicia o serviço oculto com
--desktop --no-browser, obtém a porta e um segredo de sessão pelo pipe privado e hospeda a interface React
na origem 127.0.0.1. A janela permite navegação interna na mesma origem.
Links externos HTTP e HTTPS acionados pelo usuário abrem no navegador padrão.
A janela usa %LOCALAPPDATA%\CentralIAStudio-WebView2 para dados do navegador.
Os controles de Agente, MCP, aprovação, token local e política de origem continuam
no backend. Fechar a janela encerra a entrada do serviço e inicia o desligamento.
Após 30 segundos o lançador força a saída do processo que iniciou.
O Job Object protege os descendentes. O encerramento pelo menu também fecha a janela.
O teste Linux abriu duas portas efêmeras e recuperou a conversa após reiniciar.

O banco continua em %LOCALAPPDATA%\CentralIAStudio. Dados em antigas pastas
portáteis exigem o procedimento de MIGRACAO_DE_DADOS.md. O desinstalador
remove arquivos instalados, mantendo os dados do aplicativo e modelos externos.
Guarde modelos e arquivos pessoais fora do diretório do programa.

## Dependências, escopo e evidências

pip-audit indicou avisos em Starlette 0.46.2, pytest 8.3.5 e pip 25.0.1.
Foram atualizados FastAPI, Starlette e pytest, além do pip do ambiente local.
A versão de PyYAML nos testes do motor foi alinhada à do aplicativo.
A nova consulta pip-audit local e npm audit --omit=dev retornaram zero
avisos conhecidos. Esse escopo exclui binários nativos e ferramentas de terceiros.

O CI mantém ONEFILE e ONEDIR disponíveis como artefatos durante a homologação para validar migração,
paridade e recursos. O artefato de aplicação é CentralIAStudio-Setup-0.8.0-x64,
com EXE, SHA256SUMS.txt e desktop-report.json. Fontes, motor de desenvolvimento
e evidências são artefatos técnicos. A etapa de prévia anexa apenas ao rascunho
autorizado para o SHA verificado. A publicação é manual.

A aceitação exige que o workflow Windows execute inferência congelada, testes
dos dois formatos, instalação, abertura do React no WebView2, reinstalação,
encerramento sem serviço órfão e desinstalação preservando um marcador de dados.
Consulte a execução do commit para verificar cada etapa. Um job verde com
essas etapas puladas é insuficiente. O teste de reinstalação usa a mesma versão.
A instalação sem WebView2 prévio, a aprovação por SmartScreen, o desempenho
em Intel HD 620 ou UHD 770 e a geração Wan com 8 GB exigem validação específica.
O modelo UMT5 ocupa aproximadamente 3,4 GiB em pesos. O perfil Leve usa CFG 1
e mapeamento de memória, com possível perda de fidelidade. O limite dinâmico de
memória do Windows pode impedir a inferência mesmo nesse perfil.

## Dependências e testes locais

O pip-audit apontou problemas nas versões anteriores de Starlette, pytest
e pip do ambiente. Atualizamos FastAPI e Starlette em conjunto, pytest e o
pip do ambiente de teste. A instalação dos testes do motor revertia o PyYAML
da aplicação. A árvore 572b04b502029c0f7ae8790b38ae0104932a9c5d altera somente
essa dependência de teste em relação à af6a8fecca0582bc0b33b535fc57f5c2075a890f.
A fixture MCP passou a registrar o middleware pelo método add_middleware.
Após a correção, pytest passou em 244 testes com um aviso do TestClient.
pip check, pip-audit do ambiente e npm audit --omit=dev do frontend não
indicaram problemas. Isso não certifica os binários nem substitui antivírus.

## Instalação experimental após a auditoria do PR #13

A [auditoria](AUDITORIA_13.md) descreve a primeira versão experimental.
O instalador posterior inclui Qwen2.5 0.5B Instruct Q4_K_M, distribuído pela
equipe Qwen sob Apache 2.0 na revisão 9217f5db79a29953eb74d5343926648285ec7e67.
O arquivo de 491.400.032 bytes aumenta o pacote. A distribuição básica exige
esse custo para iniciar o chat sem rede. A pasta starter pertence à instalação.
O Studio valida o hash antes do carregamento automático e usa duas threads
por padrão. Não guarde modelos pessoais nessa pasta.

1. No GitHub Actions, abra o artefato Desktop do SHA desejado. Extraia o ZIP e
   compare o resultado de Get-FileHash no PowerShell com o SHA-256 do EXE.
   Isso verifica integridade. O instalador ainda não tem assinatura do editor.
   Respeite bloqueios do Windows ou do navegador.
2. Execute o Setup como usuário comum, escolha a pasta do programa no SSD e,
   se desejar, o atalho. Abra pelo menu Iniciar. Em um perfil novo, aguarde o
   motor ficar conectado. Pergunte qual é a capital da França. Confirme se a
   resposta aparece aos poucos e persiste depois de reabrir.
3. Perfis existentes mantêm suas configurações. Para usar o modelo incluído,
   adicione a pasta starter à biblioteca e selecione o GGUF em Modelos.
   Adicione pastas do HD para modelos pessoais. Imagem e vídeo exigem pesos
   separados, disponíveis pela biblioteca após consentimento.

## Atualização manual e recuperação

Em Configurações, consulte GitHub Releases sob demanda. O canal experimental
inclui pré-lançamentos com tag numérica. A busca lê até 100 entradas e descarta
versões iguais ou anteriores e assets com nomes inesperados. Os metadados não
autorizam a execução. Instalação automática, assinatura do editor e rollback
atômico permanecem pendentes. Não use o hash como prova de autoria.

Antes de uma intervenção, encerre o Studio e seus motores. Copie o diretório
de dados inteiro, incluindo arquivos SQLite auxiliares, para uma pasta nova
e guarde os arquivos externos separadamente. Confira a cópia com PRAGMA
integrity_check. Para reparar arquivos do programa, execute o mesmo Setup
verificado no diretório original. Para recuperar uma base, siga
[Migração](MIGRACAO_DE_DADOS.md) em um destino vazio. Nunca restaure sobre
uma base ativa. Não use uma versão antiga com esquema mais novo.

## Segurança e evidência

A janela WinForms existente usa WebView2 em modo privado. Um segredo aleatório
de 256 bits por sessão protege inclusive leituras. O cookie é HttpOnly e
SameSite Strict. O cabeçalho de mutação continua obrigatório. O escopo não
abrange o modo navegador legado nem o protocolo próprio do motor. O teste de
rede restringe o Setup, a janela, o servidor e o motor CPU por programa no
firewall do runner. Isso não equivale a uma máquina desconectada sem ferramentas.
O inventário CycloneDX cobre arquivos e hashes, não todas as dependências
transitivas de cada binário. Os tempos em performance.json contam até o React,
com o motor carregando. inference.json mede separadamente até o motor responder.

## Regressão de qualidade no primeiro chat

No build ec0d7a9, o teste de transporte contou oito trechos e persistiu uma
resposta incorreta sobre a capital da França. O modelo respondeu Bruxelas no
Windows e Brusque no Linux. A conversa incluía instruções e definições de
ferramentas mesmo sem necessidade. No Linux, a primeira execução processou
706 tokens de entrada e levou 5,95 s até o primeiro trecho. No mesmo motor,
com o mesmo GGUF e parâmetros, o chat simples sem essas definições respondeu
“A capital da França é Paris.” em oito trechos, com 0,57 s até o primeiro.
São observações individuais do ambiente de desenvolvimento.

O chat do modelo inicial oferece uma caixa para incluir ferramentas e habilidades
automáticas. Selecionar uma habilidade, anexar documento ou ativar internet
também habilita esse fluxo. Outros modelos e o modo Agente mantêm o comportamento
anterior. O CI exige a presença de Paris na resposta, streaming e persistência.
Esse caso de regressão isolado não mede a qualidade geral do português.

## Prova de conceito Linux separada da distribuição

scripts/poc_pywebview_linux.py usa PyWebView 6.2.1, QtPy e PyQt6-WebEngine em
um ambiente de testes separado. Configure QT_API=pyqt6. Passe como argumento
o caminho absoluto de um lançador executável de run.py que repasse os argumentos.
A árvore de testes deve conter o Central Engine compilado em engine, o GGUF
verificado em starter e o frontend compilado. Use uma sessão gráfica isolada
ou xvfb-run -a. O teste cria um perfil temporário e deve rodar em ambiente
descartável. A janela usa a sessão privada e o serviço real. A CSP bloqueou
evaluate_js, por isso os controles do teste usam run_js. Houve um aviso do
Qt sobre destruição do perfil ao sair. Não distribuímos o Qt nesse instalador.
A prova não atesta PyWebView no Windows, nem renderização Vulkan ou CUDA.
Para um futuro pacote Linux, avaliar primeiro .deb com dependências da distro.
AppImage exige tratar separadamente bibliotecas do sistema e isolamento do
renderizador. O backend e a interface React continuam compartilhados.

A consulta de versões usa o proxy do ambiente para o endpoint público do GitHub,
sem enviar a sessão local. As conexões aos motores permanecem sem proxy.
O levantamento no pacote ec0d7a9 apontou 211.279.414 bytes de conteúdo
repetido no disco, principalmente DLLs privadas dos motores de mídia e FFmpeg
também coletadas pelo PyInstaller. Isso não equivale ao tamanho comprimido.
Mantivemos os caminhos de carga até haver prova de paridade sem essas cópias.
O Setup passa a usar compressão LZMA2 normal. O ícone da janela e do Setup
vem da marca já usada pelo frontend.

## Revisão posterior a ec0dd8b

Consulte a [matriz atual](MATRIZ_13.md), o [manual de atualização e recuperação](ATUALIZACOES_0_8.md),
o [diagnóstico do Dell](DIAGNOSTICO_DELL.md), a [comparação de texto](QUALIDADE_QWEN_PT.md)
e o [protocolo multimídia](QUALIDADE_MULTIMIDIA.md). Estas instruções substituem
a descrição anterior da consulta exclusivamente manual.

O Setup verifica o chat em uma janela temporária. Se falhar, confirme se o
Windows possui .NET Framework 4.8, libere memória e execute novamente o mesmo
instalador verificado. A reinstalação repõe componentes do aplicativo. Não a
use como substituição do backup antes de uma troca de versão.

Na instalação interativa, escolha a biblioteca depois dessa verificação. É possível
prosseguir somente com Qwen. Para os pacotes opcionais, escolha uma pasta local,
leia as licenças e autorize os downloads. A pasta passa a integrar a lista de
GGUF e a receber os novos pacotes de mídia. Seus arquivos não são movidos.
O assistente compara hashes e confere espaço disponível. A pausa é cooperativa,
pode aguardar a leitura atual e preserva checkpoints. Retome na mesma pasta.
Se sair, abra o Studio para concluir os downloads ou execute CentralDesktop.exe
com o argumento --library com o Studio fechado. A instalação silenciosa ignora
a biblioteca opcional. Modelos já importados de diretórios externos permanecem
externos. Nunca selecione a pasta do programa para armazenar arquivos pessoais.
