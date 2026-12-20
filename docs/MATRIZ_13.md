# Matriz atual de homologação da PR #13

A auditoria histórica AUDITORIA_13.md descreve 789a47f. Esta matriz considera
ec0dd8b e o lote posterior incluído neste checkout. Os resultados de execução
valem exclusivamente para o commit identificado nos relatórios do artefato.
Aprovação de um componente não equivale à homologação de todo o produto.

| Grupo | Estado | Evidência e lacuna |
|---|---|---|
| 1. Repositório | Validado | Base efe7da57 inclui PR #12. PR #13 independente e em rascunho. |
| 2. Distribuição | Parcial | Setup autônomo com Qwen, formatos anteriores mantidos até homologação. |
| 3. Regras | Validado nesta rodada | Sem merge, publicação, compra ou descarte de perfis. |
| 4. Estabilização | Validado na base | 17fab41 protege a instalação de mídia. Ver testes de biblioteca e migração. |
| 5. Arquitetura | Parcial | WinForms com WebView2 no Windows. PyWebView e Qt testados no Linux, sem homologação Windows desse renderizador. |
| 6. Janela | Parcial | Inicialização, sessão privada, posição e bloqueio por perfil. Ver launch-*.json. Falta paridade total com o navegador. |
| 7. Dependências | Parcial | Python privado, frontend, motores, FFmpeg e WebView2 offline. Exige .NET Framework 4.8. Falta máquina limpa. |
| 8. Assistente | Implementado, validação parcial | Inno verifica unidade do aplicativo, faz chat temporário e abre biblioteca opcional em instalação interativa. Testar cancelamento físico e retomada com outro volume. |
| 9. Chat | Validado no serviço | Qwen verificado no pacote e por hash, SSE e persistência. A bateria de português documenta erros factuais. |
| 10. Mídia | Parcial | Quatro níveis de perfil, componentes versionados, pausa e retomada. Comparar visualmente as amostras em Evidencia-Studio-Multimidia. |
| 11. Desempenho | Parcial | Coleta da árvore, inclusive WebView2. Ociosidade após 60 s, RSS, USS e E/S. RSS menos USS é estimativa, não soma física. Falta Dell real. |
| 12. Migração | Parcial | SQLite com backup e integridade, origem preservada, testes de intercâmbio. Faltam múltiplos usuários e biblioteca real em outro disco. |
| 13. Atualizações | Parcial | Consulta periódica opcional, seleção de canal, área de preparação, Ed25519 e backup. Bloqueado sem chave aprovada. Troca e rollback automáticos dos binários ausentes. |
| 14. Segurança | Parcial | Cookie desktop, CSRF, origem, hashes, Job Object e SBOM. Assinatura do editor bloqueada. Modo legado e motor têm fronteiras de segurança próprias. |
| 15. Licenças | Parcial | Avisos do aplicativo e das dependências, Apache 2.0 e Open RAIL-M. Revisão legal final pendente. |
| 16. Linux | Parcial | Serviço e experimento gráfico testados. Sem pacote desktop Linux homologado. |
| 17. Interface | Parcial | Configuração de atualizações, controles da biblioteca, perfis e painel de mídia. Verificar interação nativa completa. |
| 18. Manutenção | Parcial | Teste de reinstalação restaura um aviso ausente. Dados externos preservados. Não há prova de recuperação após falha elétrica. |
| 19. CI | Parcial | Testes dos três formatos, inventário e evidências. Distinguir inferência congelada do job opcional pulado. |
| 20. Testes | Parcial | DesktopCheck.cs exercita a janela. Abrir painéis não prova execução completa de agente, plugins ou MCP. Anexos inseridos pelo DOM não validam o diálogo nativo. |
| 21. Transição | Validado | ONEFILE e ONEDIR permanecem na esteira. Nenhuma descontinuação. |
| 22. Organização | Parcial | Commits por área, aprovação condicionada às pendências físicas e de segurança. |
| 23. Entrega | Parcial | Setup, SBOM, manuais, diagnósticos, evidências e relatórios. Sem assinatura de produção. |
| 24. Aceite | Bloqueado | Windows 11 limpo, hardware de referência, qualidade e atualização real entre versões seguem pendentes. |
| 25. Autorização | Validado | PR em rascunho, nenhuma release oficial. |

## Leitura dos resultados

O código do assistente de mídia utiliza a sessão local do usuário e o catálogo
fixado. O teste silencioso do Setup não baixa os modelos opcionais. A instalação
manual desses pacotes, seus diálogos de licença, o uso de duas unidades e a
retomada de vários GB devem ser verificados em máquina de ensaio. A rotina
de verificação cria perfil temporário e exige inferência real antes do fim
da instalação. O CI também exercita a janela em perfil isolado, em separado.

Mantenha um snapshot de uma VM Windows 11 x64 sem ferramentas, com conta comum,
sem rede e, quando possível, sem WebView2. Registre a versão do SO, teste
instalação com acentos, primeiro chat, encerramento e reinício. Restaure o
snapshot entre ensaios de pouco espaço, perda de energia, instalação interrompida
e conflito de versão. Teste em outra conta sem abrir perfis pessoais. Na máquina
de referência use DIAGNOSTICO_DELL.md. Não publique bases, históricos ou logs
com caminhos pessoais. O teste com firewall no runner não substitui esta matriz.
