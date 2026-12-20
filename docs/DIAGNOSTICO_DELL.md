# Homologação local em Windows 11

Use o PowerShell do Windows como usuário comum. Feche o Studio, confirme a origem do
instalador e do script e mantenha as proteções do Windows ativas. Use o script da
mesma revisão do Setup que oferece a opção interna `--verify-install`. Escolha
um diretório local gravável e execute o script extraído do artefato.

```powershell
.\Homologar-Studio.ps1
```

Para outra localização do programa, informe a pasta que contém CentralDesktop.exe.
Para inventário sem abrir o Studio, acrescente `-SomenteHardware`.

```powershell
.\Homologar-Studio.ps1 -Instalacao 'D:\Programas\Central IA Studio' -Destino 'D:\Testes'
```

O diretório de destino precisa existir. Em caso de bloqueio por política de execução
ou antivírus, interrompa e peça a avaliação do administrador. Não ignore o alerta.

O script cria uma subpasta exclusiva com diagnostico.json e diagnostico.md.
O código de saída 1 indica ao menos uma falha. Estados ignorados não contam como
aprovação. O relatório evita nomes de usuário, caminhos, chaves, números de série,
mensagens privadas, respostas e texto bruto de erros. Nada é enviado pela ferramenta.
O teste usa perfis descartáveis novos em TEMP, que podem permanecer após a execução.
Nenhum perfil de trabalho precisa ser movido ou excluído.

- Confira o processador, a memória disponível, a GPU detectada e os discos. A RAM
  visível costuma ser inferior à nominal. Os volumes e discos físicos são listas
  independentes. Tipo de mídia não informado pelo Windows permanece indeterminado.
- O teste da janela abre WebView2, verifica o motor e fecha. A duração inclui todo
  esse ciclo. O teste do serviço verifica o hash do GGUF, inicia o motor, espera
  60 segundos, mede memória e CPU, envia um cálculo fixo via chat com SSE e
  verifica a resposta e o encerramento. Espere alguns minutos.
- A memória e a CPU do chat abrangem serviço e motor, sem WebView2. RSS agregado
  pode contar páginas compartilhadas duas vezes. A memória privada indica
  compromisso virtual. O pico usa amostragem, sem garantia de capturar todos os
  máximos. Consulte o relatório de CI para as medições da árvore da janela.
- O resultado vale para o equipamento testado. Uma falha de coleta de hardware
  pode indicar indisponibilidade de CIM ou dos comandos de armazenamento. GPU
  detectada não comprova execução Vulkan. Este roteiro não gera vídeo, não testa
  a qualidade de imagem e não homologa Wan em 8 GB.
