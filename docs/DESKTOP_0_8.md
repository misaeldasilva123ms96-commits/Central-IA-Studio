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
--desktop --no-browser, obtém a porta pelo stdout e hospeda a interface React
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

O CI mantém ONEFILE e ONEDIR como entradas internas para validar migração,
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
