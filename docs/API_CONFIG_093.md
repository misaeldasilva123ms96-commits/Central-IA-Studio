# Configuração opcional de API na 0.9.3 em desenvolvimento

Esta etapa permite testar um provedor. O chat e o agente continuam locais. Abrir o painel e salvar a configuração não consultam o provedor.

## Procedimento para o proprietário

1. No Windows, abra **API externa opcional** nas configurações. Confira o domínio e o caminho HTTPS na documentação do provedor. Informe a base (por exemplo, `https://provider.example/v1`), sem parâmetros, credenciais ou o sufixo `/chat/completions`.
2. Digite o identificador do modelo, os limites e uma chave de teste com permissões mínimas. Configure um teto de gasto no provedor se disponível. Salve no cofre. Mudar o endereço exige digitar a chave novamente.
3. Selecione **Testar conexão da API**. Confira destino, modelo e aviso de cobrança. Cancelar antes de confirmar não envia nada. Cada confirmação autoriza uma única solicitação com uma mensagem fixa e até 128 tokens de saída, respeitando o limite configurado. Respostas cortadas pelo limite são inconclusivas. Se o provedor recusar `max_tokens`, selecione **Tentar max_completion_tokens** e confirme novamente. Um teste bem-sucedido guarda o parâmetro no cofre para esse endereço e modelo. Alterar um deles restaura `max_tokens`. Mesmo uma tentativa interrompida pode ter custo.
4. A verificação opcional de ferramentas pede uma chamada fictícia sem executá-la. Uma resposta textual não comprova incompatibilidade. Se necessário, desmarque a opção e confirme um novo teste simples. Não há reenvio automático. Antes de enviar, o aplicativo pode tentar outro IP validado se a conexão falhar. Um erro de certificado interrompe o teste. HTTP 402 indica saldo insuficiente.
5. Use **Remover credencial** e confirme. Para invalidar a chave também no servidor, revogue-a no provedor. Nunca inclua chaves ou cabeçalhos em relatos de erro.

## Limites e segurança

O Gerenciador de Credenciais do Windows guarda uma única configuração por usuário neste computador, sob `CentralIAStudio/API/v1`. Outros processos da mesma conta podem ter acesso. Sem esse cofre, a operação falha. Não há arquivo alternativo nem cofre Linux. Os testes usam dados sintéticos.

O teste usa TLS com verificação de nome, restringe o destino a IPs públicos, fixa o IP para a conexão e rejeita redirecionamentos. O usuário precisa confiar no domínio escolhido. A resposta é limitada e convertida em resultados predefinidos. Não são enviados histórico, anexos, memória ou ferramentas reais.

O resultado avalia a solicitação com a chave e o modelo informados. Um servidor que aceite acesso anônimo ou omita a identidade do modelo limita essa comprovação. Um nome de modelo divergente, inclusive um alias resolvido, gera resultado incompatível. O teste não mede saldo nem garante acesso futuro.
