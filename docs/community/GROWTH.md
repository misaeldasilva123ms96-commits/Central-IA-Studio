# Plano de 90 dias e evidências de adoção

## Linha de base de 22/12/2026

[Dados públicos da API](baseline.json). 0 stars, 0 forks, 0 assinantes de notificações, 0 issues abertas ou concluídas, 0 discussões, 0 relatos externos registrados. O GitHub listou o titular e a conta Codex. Nenhum colaborador humano externo confirmado. Referências independentes ainda não verificadas.

|Release|Transferências de todos os assets|Setup|
|---|---:|---:|
|0.8.4|32|1|
|0.8.3|28|1|
|0.8.2|26|3|
|0.8.1|20|1|
|0.4.0|6|0|
|0.3.0|4|0|
|0.2.1|4|0|
|0.2.0|4|0|
|0.1.0|4|0|
|Total|128|6|

Uma atualização busca vários arquivos. CI, verificações internas e downloads repetidos podem contar. Os números não medem instalações, usuários distintos nem uso ativo. Nas releases antigas o Setup não era oferecido.

## Execução

|Período|Ação do mantenedor|Evidência e decisão|
|---|---|---|
|Dias 1–14|Revisar licenças e testar instruções em perfil limpo. Após autorização, publicar site e convite no Discussions.|Guardar URLs e resultados. Em caso de problema de integridade, suspender a divulgação.|
|15–30|Após aprovação individual, publicar uma demonstração em uma comunidade adequada. Responder perguntas em até dois dias úteis como meta. Abrir tarefas pequenas após aprovação.|Anotar dúvidas recorrentes e relatos reproduzíveis. Priorizar a maior barreira de instalação.|
|31–60|Convidar voluntários de 8, 16 e 32 GB. Publicar comparativo com metodologia e limitações apenas com dados e autorização.|Separar resultados próprios e externos, atualizar a matriz, corrigir falhas reproduzidas e agradecer com consentimento.|
|61–90|Revalidar correções, revisar a experiência de novos contribuidores e avaliar diretórios e candidatura.|Relatório de 90 dias com referências verificáveis e decisão de aguardar ou solicitar autorização.|

## Fechamento mensal

Na raiz, com Python e GitHub CLI autenticada para leitura, rode `python scripts/community_metrics.py`. O script cria um JSON agregado datado em docs/community e recusa substituir arquivo existente. Para coleta extraordinária passe um caminho novo. Nunca grave tokens ou respostas brutas. Compare na mesma data UTC com o mês anterior e copie o [modelo](MONTHLY.md). Primeiro recorte parcial.

Stars, forks, assinantes e discussões são saldos. Issues excluem PRs. A coluna concluída usa state_reason completed. Apure reaberturas e outros fechamentos à parte. Revise contas automatizadas antes de contar pessoas externas na branch padrão. Confira discussões de hardware e deduplique relatos da mesma máquina. Para downloads compare por tag e ativo, anotando substituições sem converter quedas em crescimento. Registre publicações independentes apenas com URL pública, data e contexto. Não rastreie visitantes.

## Dossiê para eventual nova candidatura

Segundo o mantenedor, em 22/12/2026 a SignPath Foundation recusou a candidatura por visibilidade e reconhecimento público insuficientes e incentivou nova tentativa após crescimento. Não existe certificação. A ausência de Authenticode não é, por si, um veto ao canal experimental.

Guardar por mês links para releases, CI, código correspondente, assinaturas, relatos independentes, PRs externas aceitas, discussões resolvidas e referências de terceiros. Para cada evidência registrar data, URL, contribuição observável, relação com o projeto e limites. Excluir autopromoção e automação da lista de endossos. Nenhum depoimento ou log privado sem consentimento. Anexar [política](../SIGNPATH.md), segurança, privacidade e auditoria. Revisar diversidade e continuidade dos sinais. Sem meta artificial de estrelas. Só reconsiderar com sinais externos relevantes e autorização expressa do titular.

## Acompanhamento de 26/12/2026

Consulta à API pública do GitHub em 26/12/2026. O [repositório](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio) registrava uma estrela, nenhum fork e Discussions habilitado. O contador do instalador [0.9.1](https://github.com/misaeldasilva123ms96-commits/Central-IA-Studio/releases/tag/v0.9.1) indicava três downloads. Verificações técnicas podem entrar nesse contador. Não há base para declarar três usuários ou instalações.

Nos primeiros 30 dias, convidar de cinco a dez voluntários com o [roteiro de avaliação](PILOTO_092.md) e registrar separadamente adesões, testes completos e problemas reproduzíveis. Entre 31 e 60 dias, repetir os casos de maior impacto em perfis distintos, documentar correções e pedir nova verificação aos participantes. Entre 61 e 90 dias, consolidar resultados por configuração, contribuições externas e relatos públicos autorizados. Preservar a linha de base acima. Qualquer nova candidatura à SignPath depende da autorização do mantenedor.
