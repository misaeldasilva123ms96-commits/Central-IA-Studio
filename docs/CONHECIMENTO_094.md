# Central de Conhecimento e Documentos · 0.9.4 em desenvolvimento

Em **Conhecimento**, crie um projeto e importe documentos do computador. Pasta e categoria são rótulos virtuais definidos na importação. O Studio guarda uma cópia do arquivo no SQLite local. Alterações no arquivo externo não são sincronizadas. Use **Atualizar documento** para substituir a cópia e o índice em uma transação. Exporte antes a versão antiga se quiser conservá-la. A origem externa permanece intacta.

## Pesquisa e referências

- **Pesquisar** usa palavras do texto extraído, sem modelo carregado. A busca FTS5 aceita até 24 termos distintos e retorna até 12 trechos por relevância no projeto selecionado. Palavras comuns podem trazer resultados pouco relevantes.
- Cada fonte inclui nome, trecho, posição no texto extraído e SHA-256 do arquivo importado. Em PDFs, o número da página conta a partir de 1 e pode diferir da numeração impressa. Os trechos têm até 560 caracteres, com sobreposição de até 80 caracteres na mesma página.
- **Responder com Central Engine** envia no máximo os dois primeiros trechos e a pergunta ao processo integrado local, sem histórico, ferramentas ou API externa. É preciso iniciar o modelo integrado. Se não houver correspondências, o aplicativo informa a ausência de evidências sem chamar o modelo. A presença de um termo não confirma a resposta. Verifique os trechos exibidos e compare com o original. As referências numéricas na resposta são geradas pelo modelo e podem conter erros.
- **Parar** interrompe a resposta do projeto. As consultas não criam conversas. A busca continua acessível quando o motor está desligado.

## Dados e limites

O extrator isolado aceita até 8 MiB por arquivo e indexa até 60.000 caracteres. Aceita texto, código, Markdown, CSV, DOCX, XLSX (até 10 planilhas e 2.000 linhas) e PDFs com até 40 páginas. Arquivos antigos .doc e .xls exigem conversão. Imagens compatíveis e páginas digitalizadas sem texto não ganham transcrição. OCR, embeddings e busca semântica ficam fora desta etapa.

**Excluir índice** remove os trechos da busca. O documento, o texto extraído e os backups permanecem disponíveis. Não é exclusão segura de dados. **Recriar índice** usa o texto armazenado. **Exportar original** baixa a cópia do documento, inclusive quando o índice foi removido. **Criar backup da base completa** usa o backup consistente do SQLite já existente. Proteja a base e os backups como os documentos e conversas pessoais que contêm.

A biblioteca cria tabelas adicionais na primeira utilização. Tanto ONEFILE quanto ONEDIR usam a mesma base. Não há servidor vetorial, instalação adicional ou download de modelos. A busca exige um SQLite com FTS5.
