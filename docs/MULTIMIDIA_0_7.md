# Studio Multimídia experimental

## Seu primeiro vídeo

1. Abra **CentralIAStudio.exe**. Quem escolher o ZIP deve extrair a pasta inteira antes de abrir o programa.
2. Entre em **Studio Multimídia → Texto para vídeo**. Em **Armazenamento e diagnóstico**, escolha uma pasta com espaço para os modelos e outra para seus resultados. As duas distribuições usam o mesmo cadastro.
3. Clique em **Instalar gerador de vídeos**. Confira as licenças e o tamanho dos três componentes do Wan, **4.725.021.654 bytes** no total. Clique em **Aceitar licenças e instalar**. É possível pausar e continuar. Se os componentes já estiverem em outro disco, use **Importar pasta** para verificar e usar os arquivos no local.
4. Para o primeiro teste, use **Teste rápido**. Em **Ajustes avançados**, selecione CPU ou um backend observado pelo motor. Na seleção automática, a caixa de fallback permite usar CPU quando não houver GPU disponível. Para testar a RX 550, escolha Vulkan e execute **Armazenamento e diagnóstico → Executar teste rápido de vídeo**. Aguarde a conclusão antes de aumentar a carga.
5. Após o teste, selecione **Econômico**. Escreva, por exemplo, “Um pequeno barco cruza um lago ao amanhecer, com a câmera parada”. Selecione MP4, clique em **Gerar vídeo** e confirme. Os quadros são gerados localmente. A instalação completa permite trabalhar offline.
6. Acompanhe a **Fila e histórico**. Clique em **Visualizar resultado → Salvar arquivo**. A galeria permite reabrir o vídeo depois de reiniciar. O perfil Econômico gera 17 quadros a 8 FPS, com 2,125 segundos de reprodução.

## Modelos, memória e armazenamento

Wan T2V usa difusão Q4_K_S, encoder UMT5 Q4_K_M e VAE Wan. Um único registro reúne os três arquivos. Stable Diffusion 1.5 usa o checkpoint Q4_0 da biblioteca de imagens. O manifesto fixa revisão, licença, tamanho e SHA-256 por arquivo. O instalador verifica o conteúdo antes de registrar o pacote. Wan T2V recebe texto. O modo de animação por imagem aguarda validação com um pacote apropriado.

O Central Media Engine inicia o sd-cli em processo separado. Central Engine e KoboldCpp continuam disponíveis para texto. A fila compartilha a exclusão de geração com o chat. Para liberar o modelo textual gerenciado, marque a opção de descarregamento antes de gerar. Em caso de falha de alocação, use Teste rápido, encoder textual e VAE na CPU, VAE em blocos e menos quadros. Os perfis são experimentais; o de Qualidade pode exceder a memória da placa.

O histórico multimídia usa tabelas adicionais no SQLite do aplicativo. O Studio preserva uma cópia da base existente ao inicializar o esquema multimídia. Modelos, originais de geração, exportações e logs ficam em pastas externas ao executável. Na conversão de vídeo, o Studio mantém os PNG originais. As tarefas interrompidas por encerramento inesperado ficam registradas. Para reexportar uma tarefa com quadros completos, use a exportação da galeria ou a rota de reexportação.

## Teste real do motor CPU no Windows

Runner Windows Server 2022, CPU AMD com 4 processadores lógicos, 16 GiB de RAM. Prompt processado pelo Wan 2.1 T2V Q4, quatro threads, seed 42 e 8 FPS. O teste decodificou os PNG, gerou GIF e MP4 AV1, verificou a contagem de quadros e reproduziu o MP4 até o fim no Chromium.

| Resolução | Quadros | Steps | Execução nativa | Pico RSS amostrado | Exportação MP4 | Reprodução |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 × 128 | 5 | 2 | 54,703 s | 4.048.719.872 bytes | 0,062 s | 0,625 s |
| 256 × 256 | 9 | 8 | 244,125 s | 4.047.355.904 bytes | 0,204 s | 1,125 s |

A medição cobre o processo nativo e filhos. A RX 550, o i5-9400F e o i5-7200U precisam de medições próprias. VRAM indisponível aparece como desconhecida. Uma GPU detectada pelo DXGI ainda precisa aparecer no motor Vulkan e concluir inferência nessa máquina. [Evidência com MP4, GIF, quadros e relatório](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/46919271948/artifacts/15629506862).

## Motores e licenças

- stable-diffusion.cpp usa a revisão `f93d45bb33bccf15ccfd8df63202b63431c7dc83`, licença MIT. O pacote CPU vem do release fixado. O pipeline compila Vulkan dessa revisão com o SDK LunarG 1.4.328.1. [Fontes](https://github.com/leejet/stable-diffusion.cpp/tree/f93d45bb33bccf15ccfd8df63202b63431c7dc83).
- FFmpeg usa a compilação compartilhada n8.1.3-1018-g945159fc5b. O binário informa LGPL versão 3 ou posterior em `ffmpeg -L`. A exportação testa o encoder presente e verifica os quadros com ffprobe. O teste de CPU usou libaom-av1. [Fontes da revisão](https://github.com/FFmpeg/FFmpeg/tree/945159fc5ba05803b630b64bfe62ace6d50b85ad) · [Distribuição e receitas de build](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/tag/autobuild-2026-11-30-12-45).
- Os pesos do Wan usam Apache-2.0. O checkpoint SD 1.5 usa CreativeML OpenRAIL-M. A instalação apresenta as fontes e as licenças de cada componente.

## Diagnóstico sem abrir a interface

Para suporte técnico, execute `CentralIAStudio.exe --media-diagnostic --media-report diagnostico.json`. O pré-diagnóstico grava um arquivo novo. A avaliação real de inferência é feita no Studio e aparece na fila. Exporte o histórico de benchmarks em CSV ou JSON pelo painel de diagnóstico.
