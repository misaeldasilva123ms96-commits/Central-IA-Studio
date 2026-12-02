# Multimídia 0.7 — estado de desenvolvimento e pré-diagnóstico

Esta branch é uma implementação incremental **incompleta**, em PR draft. A versão
do aplicativo continua 0.6.0 até os critérios da 0.7 serem atendidos. Não há
geração de vídeo/imagem habilitada na interface e nenhum resultado de inferência
multimídia foi obtido nesta etapa. Não confundir artefatos de teste desta branch
com um lançamento da 0.7 funcional.

## Componentes implementados

- backend/media_domain.py: parâmetros tipados, quatro perfis experimentais, regras
  geométricas do Wan e capacidades observadas em uma saída de --help.
- backend/media_catalog.py: pacote Wan de três componentes com revisões imutáveis,
  tamanhos e SHA-256 obtidos dos metadados LFS das fontes. Cópias independentes
  do catálogo; armazenamento compartilhado por hash e proteção de caminhos.
- backend/media_downloads.py: função de download autorizado por componente, progresso
  por bytes reais, cancelamento, checkpoint com hash do arquivo parcial, retomada
  validada, reinício se o servidor ignorar Range, verificação final e publicação
  atômica do arquivo. Redirecionamentos restritos a HTTPS de Hugging Face/CDN.
  Ainda não existe instalador integrado à interface.
- backend/media_native.py: argumentos separados sem shell, rejeição de flags ausentes,
  encoder/VAE em CPU por escolha explícita, auto-fit desligado, processo independente
  com stdout/stderr, cancelamento e amostragem de RAM. No Windows, um Job Object
  por execução é associado antes de retomar a thread suspensa; no POSIX, um grupo
  próprio permite encerrar os filhos mesmo depois da saída do processo principal. A seleção de GPU exige um
  dispositivo observado; fallback para CPU exige configuração explícita.
- backend/media_diagnostics.py e run.py: pré-diagnóstico offline, sem abrir a base,
  sem baixar modelos e sem ligar o servidor HTTP.

As funções novas não substituem o Central Engine textual, KoboldCpp, conversas,
perfis, plugins, habilidades, MCP ou os controles de aprovação. Nenhuma migração
de banco foi introduzida nesta etapa. Nenhum modelo é incluído no Git.

## Executar o pré-diagnóstico

Nos pacotes de teste desta branch, tanto ONEFILE como ONEDIR:

```powershell
.\CentralIAStudio.exe --media-diagnostic --media-report ".\diagnostico-multimidia.json"
```

O arquivo deve ser novo; um relatório existente não é sobrescrito. Se desejar
medir espaço em outro disco, informe também --data-dir "D:\\MODELO LOCAL".
Isso não cria banco nem migra dados durante o pré-diagnóstico.

Para consultar **um executável de confiança já instalado**, autorize a execução:

```powershell
.\CentralIAStudio.exe --media-diagnostic --media-engine "D:\\Central Media\\sd-cli.exe" --allow-engine-execution --media-report ".\diagnostico-motor.json"
```

Em fontes com as dependências de desenvolvimento já instaladas, substitua o EXE
por python run.py. Sem --allow-engine-execution, o motor selecionado não é
executado. Não selecione scripts desconhecidos ou executáveis não confiáveis.

O relatório separa dispositivos observados de inferência validada. VRAM
disponível permanece nula quando não medida; ausência dessa informação não é
zero VRAM nem certificação. Este diagnóstico ainda **não gera vídeo**. A
verificação de arquivos instalados e o benchmark real do Wan serão etapas
posteriores. Não são fornecidas estimativas de duração sem medições.

## Fontes fixadas do Wan

Pacote: wan21-t2v-1.3b-q4. Família Wan 2.1 T2V 1.3B, quantização Q4_K_S.
Uso: texto para vídeo. Não habilita imagem para vídeo ou VACE.
Licença declarada das fontes: Apache-2.0. Total exato: **4.725.021.654 bytes**.
Os hashes abaixo foram conferidos nos metadados das fontes; ainda não houve
download completo e verificação local desses pesos neste trabalho.

| Papel | Arquivo | Bytes | Revisão |
| --- | --- | ---: | --- |
| Difusão | Wan2.1-T2V-1.3B-calibrated-Q4_K_S.gguf | 816061024 | 1ba777b2426d5717dd0fddb1100078604a9d4667 |
| Encoder | umt5-xxl-encoder-Q4_K_M.gguf | 3655145312 | 18b5ae5e93799acd6cd20819f898ff60f4b822d1 |
| VAE | wan_2.1_vae.safetensors | 253815318 | 18b5ae5e93799acd6cd20819f898ff60f4b822d1 |

SHA-256:

```text
82788a4a3ce6e206edd3e8e5fe512b2a75344a3d272d80f07cd4e48b60b7aaf7  Wan2.1-T2V-1.3B-calibrated-Q4_K_S.gguf
17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40  umt5-xxl-encoder-Q4_K_M.gguf
2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b  wan_2.1_vae.safetensors
```

Fontes com revisão fixa:
[Wan](https://huggingface.co/off-grid-ai/Wan2.1-T2V-1.3B-GGUF/tree/1ba777b2426d5717dd0fddb1100078604a9d4667),
[companions](https://huggingface.co/off-grid-ai/Video-Companions-GGUF/tree/18b5ae5e93799acd6cd20819f898ff60f4b822d1).
As URLs de instalação completas estão no manifesto Python e usam resolve/revisão,
nunca resolve/main. Não executar conteúdo dos modelos.

## Motor candidato, créditos e isolamento

O adaptador referencia stable-diffusion.cpp em
**f93d45bb33bccf15ccfd8df63202b63431c7dc83**,
release upstream master-1171-f93d45b. É uma revisão candidata, consultada na
documentação e no código, **ainda sem validação do executável e de inferência
neste trabalho**. Não se acompanha master automaticamente em produção.

Créditos: [stable-diffusion.cpp / leejet](https://github.com/leejet/stable-diffusion.cpp/tree/f93d45bb33bccf15ccfd8df63202b63431c7dc83),
licença MIT, e seus componentes GGML e bibliotecas de mídia. Antes de distribuir
binários, incluir suas licenças e obrigações transitivas. Nenhum binário de
stable-diffusion.cpp ou FFmpeg foi incorporado nesta etapa.

O motor multimídia roda em processo e diretório próprios. Não vincular sua
revisão de GGML ao processo Python ou ao Central Engine/llama.cpp existente.
Preservar as DLLs de cada motor na própria pasta e verificar runtimes Windows.

## Perfis experimentais para pouca memória

| Perfil | Resolução | Quadros | FPS de reprodução | Steps | Threads |
| --- | --- | ---: | ---: | ---: | ---: |
| Teste rápido | 256×256 | 9 | 8 | 8 | 4 |
| Econômico | 256×256 | 17 | 8 | 12 | 4 |
| Equilibrado | 384×256 | 33 | 12 | 20 | 5 |
| Qualidade | 832×480 | 49 | 16 | 30 | 6 |

Candidatos com Vulkan, offload e VAE tiling quando suportados; nenhum está
certificado para RX 550. Qualidade exige diagnóstico de memória e não é
recomendação automática para 4 GB. Quadros devem seguir 4n+1; dimensões Wan
devem ser múltiplas de 16. FPS muda a duração de reprodução, não o número de
quadros gerados. Reduzir steps não garante redução do pico de memória.

## Evidências e limites

O desenvolvimento registra testes RED antes de implementar cada módulo; as
execuções ficam na PR. HTTP simulado testa falhas e retomada, não inferência.
Processos Python reais testam captura/cancelamento do adaptador, não geração.
Os testes geométricos validam os contratos candidatos, não viabilidade de VRAM.
A linha de base está em [AUDITORIA_MULTIMIDIA_0_7.md](AUDITORIA_MULTIMIDIA_0_7.md).

Pendentes: validação do executável fixado, geração real de imagem e vídeo,
modelo inicial SD 1.5 comprovado, instalação assistida integrada, identificação
de difusão na biblioteca textual, fila persistente e gerência compartilhada de
recursos, galeria/migrações, exportação FFmpeg e codecs, assistente inicial,
aprimoramento local de prompts, benchmarks e testes multimídia nos dois formatos.
O Studio Multimídia ainda não foi adicionado à navegação. VACE continua candidato
sem implementação ou suporte anunciado.

O ambiente Codex está indisponível; CI valida o código e os pacotes. Downloads
novos do motor/pesos dependem da autorização solicitada. Não há GPU RX 550
disponível no CI e sua validação física continua pendente. A publicação da 0.7
depende da conclusão destes itens e autorização do proprietário. Sem merge,
release ou exclusão de artefatos anteriores.
