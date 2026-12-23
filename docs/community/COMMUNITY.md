# Comunidade e primeiras tarefas

O [Discussions](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/discussions) está habilitado. Usar Q&A para dúvidas, Ideas para propostas e Show and tell para relatos, conforme as categorias disponíveis. Formulários só aparecem automaticamente após chegarem à branch padrão. Criar o rótulo hardware quando autorizado.

## Convite de abertura para revisão

Como o Central IA Studio se comporta no seu PC? Se quiser participar, informe versão, CPU, RAM livre, GPU e modelo usado. Diga qual tarefa executou, quanto demorou e se precisou alterar algo. Se não funcionou, o estágio em que parou já é útil. Não envie arquivos pessoais, conversas ou caminhos. Para vulnerabilidades use o canal privado.

## Issues propostas, ainda não publicadas

Antes de abrir, conferir duplicatas e reproduzir na revisão vigente. Aplicar o rótulo `good first issue` aos itens confirmados.

### 1. Mostrar quando a cota de consulta pública será renovada

Na 0.8.4, a cota esgotada gerou aviso genérico. Em backend/release_check.py, distinguir resposta 403 com X-RateLimit-Remaining igual a zero de outras recusas. Testar cabeçalho válido, ausente e inválido. Apresentar horário local quando possível, sem repetição agressiva, login ou alteração de verificação de assinatura.

### 2. Distinguir dependências de compilação no inventário

scripts/license_evidence.py registra três módulos nativos npm sem aviso na própria pasta. Registrar a flag dev do lock e apontar o documento do projeto pai quando a relação for verificada. Testar pasta opcional ausente. Preservar a revisão pendente quando faltar aviso próprio.

### 3. Testar navegação por teclado na galeria

Adicionar teste automatizado para os três links usando Tab e Enter. Recarregar #plugins e verificar foco visível e texto alternativo nos dois idiomas. Usar servidor local e nenhuma chamada ao GitHub. Confirmar também a leitura sem JavaScript.

## Triagem

Confirmar versão e reprodução, priorizar risco de perda de dados e classificar como bug, documentação ou melhoria. Pedir exemplos mínimos. Mover assuntos sensíveis para o canal privado. Responder em inglês a relatos em inglês. Fechar após evidência. [Guia de contribuição](../../CONTRIBUTING.md).
