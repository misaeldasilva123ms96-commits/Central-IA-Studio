# Instalação Windows 11 x64

## Desktop 0.9.2 Beta no canal estável

Para instalar pela primeira vez, baixe `CentralIAStudio-Setup-0.9.2-x64.exe` na [release oficial](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.9.2). Confira o SHA-256 e os [requisitos do computador](MANUAL_092.md#antes-de-instalar). O instalador ainda não tem Authenticode. Interrompa se o Windows bloquear.

Se você já usa o Desktop 0.9.1, siga a [atualização integrada](MANUAL_092.md#atualização-pelo-studio). Para trazer dados de versões portáteis, consulte o [guia de migração](MIGRACAO_DE_DADOS.md) antes de iniciar.

## Pacote portátil ONEDIR

Se você recebeu o pacote Central-IA-Studio-Windows-x64.zip, extraia todo o conteúdo. Abra
CentralIAStudio\CentralIAStudio.exe por duplo clique, ou use
ABRIR_CENTRAL_IA.cmd. Extraia todo o ZIP e mantenha as pastas _internal,
engine e licencas ao lado do EXE. Não copie apenas o arquivo EXE para outra pasta.
Esse pacote inclui o runtime Python e o Central Engine; não execute
PREPARAR_WINDOWS.cmd para ele. Confira os hashes em SHA256SUMS.txt. O runner
Windows valida o EXE iniciando o motor incluído, SSE e persistência. Qualidade e
desempenho dos modelos treinados no notebook precisam ser medidos nele.

O ZIP Central-IA-Studio-Fontes-e-Documentacao.zip é opcional: reúne fontes completas
do Studio e motor, guias e prévias. O código-fonte do Studio também permanece
acessível offline em Configurações na interface.

## Alternativa: fontes com frontend compilado

No ZIP técnico, extraia Fontes/central-ia-studio-source.zip em pasta gravável (sugestão: `D:\Dev\Projetos\Central_IA_Studio`).
Requer Python 3.12 x64. Execute PREPARAR_WINDOWS.cmd, confirme o download de
dependências e aguarde. Esse passo é explícito, não ocorre durante o uso normal.
Depois abra INICIAR_CENTRAL_IA_STUDIO.cmd por duplo clique. Não precisa Node.js,
WSL, Docker ou GPU. O navegador abrirá em http://127.0.0.1:8765.

Se a porta estiver ocupada, feche a instância antiga ou execute
`.venv\Scripts\python.exe run.py --port 8766`.

Configurações: informe `http://127.0.0.1:5001`. Para um motor já aberto, teste a
conexão e use o chat. Parâmetros ↻ não mudam um processo externo. Para gerenciar o
motor, selecione o executável confiável local, adicione a pasta dos modelos,
selecione um modelo, ajuste o perfil e inicie. O Central nunca baixa o motor ou GGUF.
Se a porta do motor estiver ocupada, conecte ao existente ou troque a porta.

Recomendação inicial não medida: modelos pequenos quantizados (1,5–3B), contexto
4096, saída solicitada 4096 (efetiva pode ser menor), 2 threads, lote 128,
GPU layers 0. Um 7B pode pressionar 8 GB de RAM. Não há bloqueio por estimativa.
Não há garantia para famílias apenas pelo nome; veja metadados e erros do motor.

## Pacote portátil autossuficiente: build validado em CI

No GitHub, após revisar e enviar os arquivos, execute manualmente o workflow
“Validar e empacotar Windows x64”. Ele usa Windows 2022, Python 3.12 x64 e Node 22,
instala versões fixadas, compila frontend, testa, empacota com PyInstaller onedir,
valida inicialização HTTP do EXE e anexa o ZIP à execução. Não publica releases.
É pipeline repetível com versões fixadas de pacotes diretos e lock npm; ainda não
é build binário determinístico bit a bit, pois runner/Python patch/transitivos pip
podem variar. A primeira validação Windows passou no build 41644240036; consulte Actions para os builds posteriores.

Para build local em máquina de desenvolvimento Windows:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m pytest -q
python scripts/package_source.py
# Antes de empacotar: compile o motor e gere work/engine-package conforme engine/README.md.
./scripts/build_windows.ps1
```

No pacote compilado, basta extrair e abrir ABRIR_CENTRAL_IA.cmd.
O runtime Python e as bibliotecas estarão na pasta CentralIAStudio; preserve sua
estrutura. O motor CPU está incluído, e os modelos GGUF permanecem externos.
Esse fluxo é validado no runner Windows em cada build da PR.

## Dados e encerramento

Fontes: data ao lado de run.py. Executável: data ao lado do EXE.
Não extraia em Program Files nem em diretório somente leitura. Banco:
central.sqlite3; logs: central.log e engine.log. Crie backup em Configurações.
Para restaurar, feche o gerenciador, preserve toda a pasta data, substitua o banco
por uma cópia consistente do backup e remova/arquive os antigos arquivos -wal/-shm
apenas após encerramento completo. Não há restauração automática destrutiva.
Configuração inválida gera aviso; salve uma configuração válida para recuperar.
Banco corrompido é preservado e a inicialização falha, em vez de apagar dados.

Feche com Ctrl+C na janela do console. O shutdown encerra o processo próprio.
Fechar apenas a aba não encerra o gerenciador. Encerramento abrupto da janela ou
queda do sistema pode deixar motor órfão; confira o Gerenciador de Tarefas.

## Checklist definitivo no notebook

- Duplo clique inicia o gerenciador e navegador; nenhum serviço é exposto na rede.
- GGUF real aparece com metadados; motor confiável carrega sem erro.
- Chat transmite texto; interromper para a geração; troca de modelo libera recursos.
- Solicitar >2048 com contexto suficiente, conferir efetivo, usage e motivo.
- Comparar thinking on/off usando template específico do modelo e examinar retorno.
- Reabrir aplicativo e confirmar histórico/perfis, exportações e backup.
- Medir RAM, paginação, tempo de primeiro token e tokens/s com prompt registrado.

Nenhum desses testes de notebook foi executado na nuvem.
