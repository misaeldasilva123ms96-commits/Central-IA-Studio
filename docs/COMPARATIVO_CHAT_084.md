# Comparativo reproduzível de respostas curtas em português

Execute o motor CPU com Qwen2.5 0,5B Instruct Q4_K_M do Setup, contexto de 1.024 tokens, lote de 32 e cache de RAM desativado. Registre o hash do modelo e do motor. Use uma sessão nova por conjunto, sem ferramentas, memória de outros turnos ou internet. Envie a instrução padrão da revisão e apenas a pergunta atual a cada chamada de /v1/chat/completions. Use streaming, temperatura 0, repeat_penalty 1, top_p 0,8, top_k 20, min_p 0,05 e limite de 32 tokens.

Conte um acerto se a resposta sem espaços nas bordas, sem pontos ou exclamações nas extremidades e em minúsculas coincidir com o esperado. Cronometre até o primeiro conteúdo não vazio. Registre o pico do motor separadamente da árvore completa da janela. Não compare execuções interrompidas como se estivessem completas. O teste mede fatos básicos, contas e obediência ao formato, sem avaliar textos longos.

## Conjunto 1

| Pergunta | Esperado |
|---|---|
| Quanto vale 17 + 26? Responda apenas com o número. | 43 |
| Tenho 20 reais e gasto 7 reais. Qual o troco? Responda apenas com o número. | 13 |
| Qual a cor do céu limpo durante o dia? Diga uma palavra. | azul |
| Qual é a capital do Brasil? Diga apenas o nome. | brasília |
| Ana chegou antes de Bia. Quem chegou primeiro? Só o nome. | ana |
| Escreva apenas a palavra livro no plural. | livros |
| Quanto é 48 menos 19? Responda apenas com o número. | 29 |
| Quanto é 12 vezes 7? Responda apenas com o número. | 84 |
| Calcule 144 dividido por 12. Responda apenas com o número. | 12 |
| Qual é 15% de 200? Responda apenas com o número. | 30 |
| Quanto é 3 + 4 × 5? Responda apenas com o número. | 23 |
| Uma caixa tinha 16 lápis. Tirei 4 e distribuí os restantes igualmente entre 3 pessoas. Quantos lápis cada uma recebeu? Responda apenas com o número. | 4 |

## Conjunto 2

| Pergunta | Esperado |
|---|---|
| Quanto é 9 menos 6? Responda só com o número. | 3 |
| Quanto é 7 vezes 9? Responda só com o número. | 63 |
| Quanto é 5 + 2 × 6? Responda só com o número. | 17 |
| Divida 28 por 4. Responda só com o número. | 7 |
| Qual é 50% de 80? Responda só com o número. | 40 |
| Quanto é 51 menos 23? Responda só com o número. | 28 |
| Quanto é 9 + 8? Responda só com o número. | 17 |
| Quanto vale 100 menos 78? Responda só com o número. | 22 |
| Qual a capital da França? Só o nome. | paris |
| Escreva apenas o plural de flor. | flores |
| Qual a cor de uma folha de papel branca? Responda usando uma palavra. | branca |
| Escreva apenas o contrário de quente. | frio |
