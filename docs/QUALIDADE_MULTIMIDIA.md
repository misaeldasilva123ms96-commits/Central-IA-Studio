# Avaliação de imagem e vídeo na PR #13

## O que o ensaio anterior mostrou

No artefato 17325237321 do [build 50526031385](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/actions/runs/50526031385), o texto foi “A small sailboat moving across a sunlit blue lake”. A imagem SD 1.5 mostra faixas coloridas saturadas. O primeiro quadro do Wan mostra um gradiente azul. Nenhum dos dois permite identificar o veleiro. O PNG e o MP4 de cinco quadros comprovam execução técnica. A aderência visual a esse pedido falhou na amostra examinada.

Em ambos os casos, o teste sobrescrevia os valores do formulário com 128 × 128, duas etapas e seed 42. Isso limita os detalhes espaciais e a remoção do ruído inicial. A combinação é uma hipótese para o problema observado. Duas etapas não permitem atribuí-lo ao modelo, à quantização ou a um componente isolado.

## Perfis experimentais

| Perfil | SD 1.5 | Wan 2.1 |
| --- | --- | --- |
| Diagnóstico rápido | 128 × 128, 2 etapas | 128 × 128, 5 quadros, 2 etapas |
| Econômico | 384 × 384, 16 etapas | 256 × 256, 17 quadros, 12 etapas |
| Equilibrado | 512 × 512, 20 etapas | 384 × 256, 33 quadros, 20 etapas |
| Qualidade | 512 × 512, 32 etapas | 832 × 480, 49 quadros, 30 etapas |

O vídeo conserva Teste rápido e Leve e acrescenta Amostra curta com 192 × 192, cinco quadros e oito etapas. Leve usa CFG 1 e dispensa a orientação negativa para aliviar o consumo de memória. Os demais perfis de vídeo usam CFG 6 e flow shift 3. O SD usa CFG 7. Um perfil com mais etapas pode custar mais tempo sem melhorar o resultado.

## Como comparar

O script scripts/test_frozen_media_generation.py conserva os dois ensaios mínimos, incluindo reprodução até o fim, exportação GIF e intercâmbio da galeria. Para cada motor repete a inferência pela API do programa congelado com os mesmos arquivos já instalados. O SD usa Econômico e o Wan usa Amostra curta. O Studio confere SHA-256 antes da inferência. O relatório compara identidade do motor, seed, prompt, prompt negativo vazio, Euler, CFG, CPU, threads e quadros. A agenda de ruído é a padrão do motor fixado. O teste varia resolução e etapas simultaneamente, por isso não mede o efeito isolado de cada variável.

O artefato Evidencia-Studio-Multimidia conserva os originais sd15.png e wan.mp4, mais sd15-economico.png, wan-amostra.mp4, quadros originais em ZIP, tira de contato e relatórios JSON com hashes, componentes e parâmetros efetivos. Confira o SHA do commit antes de usar uma execução. É necessária revisão humana para avaliar forma do barco, vela, iluminação, reflexos, coerência entre quadros e deslocamento. Registre separadamente cada falha. Cinco quadros a 8 FPS duram apenas 0,625 s.

Se o resultado continuar insuficiente, mantenha o restante fixo ao testar primeiro 512 × 512 e depois 32 etapas no SD. No Wan teste mais quadros e depois mais etapas quando houver memória. Repita com outra seed antes de concluir. Experimente descrição mais específica e depois um negativo curto, cada um em uma tentativa separada. Não altere silenciosamente as descrições do usuário.

## Limites de interpretação

SD 1.5 usa checkpoint Q4_0 único. Wan usa difusão Q4_K_S, encoder UMT5 Q4_K_M e VAE Wan 2.1 separado. O catálogo fixa revisões, papéis, tamanhos e hashes. A integridade dos bytes não comprova a fidelidade de uma conversão. Para medir perda de quantização seria necessário comparar com os mesmos pesos em outra precisão. O teste atual mantém pesos, sampler e scheduler constantes. O encoder sozinho tem cerca de 3,4 GiB. O compartilhamento da RAM com a GPU integrada, outras aplicações e a memória virtual do Windows podem impedir a alocação. Não há certificação para vídeo com 8 GB.
