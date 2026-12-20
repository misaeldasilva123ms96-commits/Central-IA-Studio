# Atualizações Desktop 0.8 e publicação

## Situação

O instalador b7e00dd não contém o novo atualizador. A instalação inicial de uma edição com a chave pública oficial será necessária para ingressar no canal integrado. Neste ramo a raiz de confiança continua vazia. Nenhuma credencial de produção foi criada. A compra de certificado, a aprovação de assinatura, o merge e a publicação são decisões separadas do proprietário.

## Uso

Em Configuração inicial, use Atualizações do Studio. Em instalações Desktop novas com chave oficial a consulta diária inicia automaticamente e pode ser desativada. Preferências gravadas prevalecem. Sem chave oficial, a consulta começa desativada. A consulta manual e a agenda verificam até cem releases públicas de misaeldasilva123ms96-commits/Central-IA-Studio. Tags vX.Y.Z precisam ser superiores à versão atual e oferecer o Setup x64 correspondente. O canal estável exclui pré-lançamentos. O experimental inclui ambos. Falhas de rede preservam o uso local. As notas são texto do catálogo do GitHub. O tamanho exibido soma os pacotes assinados ausentes ou alterados. A identidade dos componentes é autenticada por Ed25519.

O botão circular de download aparece no rodapé da barra lateral após validação do manifesto. **Mais tarde** fecha a janela e atenua o destaque por um dia, mantendo o botão disponível. **Atualizar agora** consulta a oferta novamente. O Desktop lê desktop.json e desktop.sig, confere canal, repositório, versão, esquema, tamanho e SHA-256. Cada arquivo grande de motor, runtime e modelo inicial tem seu próprio pacote. Arquivos do programa são agrupados. Componentes intactos são copiados localmente para manter a instalação anterior recuperável. Se nenhum componente puder ser reaproveitado, baixa-se o conjunto completo de pacotes. O WebView2 continua gerenciado pelo Windows. Modelos pessoais permanecem externos. O disco precisa acomodar a árvore completa mais o maior ZIP e o backup. O progresso mede bytes dos pacotes necessários. A instalação não continua com uma geração ou tarefa de mídia ativa.

O servidor cria um snapshot SQLite e verifica integrity_check antes de encerrar. A janela inicia StudioUpdate.exe fora do Job Object do backend. O atualizador verifica novamente o manifesto e todos os arquivos, executa --verify-install com dados temporários e reconfere a árvore. Com a versão anterior ainda ativa, inicia a janela real, aguarda o sinal de interface carregada por até 150 segundos e observa a execução por mais 15 segundos ou até o fechamento normal. Revalida a árvore antes da troca atômica de active.txt. A confirmação depende do ponteiro ativo. Uma falha antes da troca conserva a geração anterior. Falha de inicialização ou saída anormal durante o ensaio reabre a versão anterior. Falhas após a confirmação exigem recuperação assistida. A abertura seguinte pelo atalho valida a geração ativa. Uma geração alterada bloqueia a abertura.

## Limites de recuperação

- Não há restauração automática de bancos, projetos ou modelos. A cópia SQLite não contém os arquivos externos. Mantenha backup separado da pasta de dados, galerias e projetos. Consulte [Migração](MIGRACAO_DE_DADOS.md).
- Falhas tardias após o início do processo real, concorrência com outro processo local, atualizações que mudem o esquema, perda de energia em hardware real e limpeza de gerações antigas ainda exigem homologação. Uma interrupção pode deixar diretórios não utilizados. Não execute arquivos desses diretórios.
- Se o início falhar, preserve as duas gerações e todos os dados. Use uma instalação autenticada compatível em diretório separado para testar uma cópia dos dados. Não abra um esquema futuro em binário antigo. Não remova a origem.
- O mecanismo confia no computador e na instalação inicial. Não protege contra um invasor que já possa reescrever o próprio inicializador local ou restaurar um estado antigo de todo o disco.
- As rotas legadas de preparação do Setup continuam disponíveis para validação. O fluxo Desktop usa os pacotes separados. ONEDIR e ONEFILE seguem com testes independentes.

## Chave Ed25519

1. Somente após autorização, em uma estação controlada e fora da rede, crie um diretório privado em volume criptografado. Instale as dependências verificadas. Execute manualmente o comando abaixo apontando para arquivo novo fora da árvore de fontes. O script solicita uma frase secreta sem eco. Não passe a frase em argumentos, tickets ou variáveis do GitHub.

```powershell
python scripts/provision_update.py --generate-ed25519 $arquivoPrivado
```

2. Mantenha o PEM PKCS#8 cifrado e sua cópia de recuperação fora do repositório, em cofres com acesso restrito e frase secreta separada. Teste a restauração em máquina isolada. Revise por segundo canal os 32 bytes públicos em hexadecimal. Incorpore somente esses bytes em PUBLIC_KEY de backend/update_bundle.py com bytes.fromhex. Reconstrua tanto o backend como o atualizador. Teste assinatura inválida e chave desconhecida antes do uso.
3. Rotação planejada requer nova instalação de confiança para trocar a chave do inicializador permanente. Distribua a nova base com Authenticode verificado e confira o novo fingerprint por canal independente. Para revogar, suspenda a distribuição e o runner, remova credenciais e acrescente o SHA-256 hexadecimal dos bytes públicos à tupla REVOKED. Substitua PUBLIC_KEY e reconstrua. Clientes offline antigos não aprendem a revogação automaticamente. Não use a chave comprometida para recuperar a confiança.

## Preparação de release sem publicação

1. Confira licenças e fontes. Atualize de forma consistente frontend/package.json, lockfile, desktop/CentralDesktop.csproj, desktop/setup.iss, scripts/build_desktop.ps1, scripts/test_desktop.ps1 e os nomes de artefatos no workflow. Revise o commit e assine a tag correspondente. A tag por si só não publica nada.
2. Restrinja o ambiente desktop-signing a tags protegidas e exija revisores independentes. Permita apenas a execução do workflow revisado em um runner Windows descartável e exclusivo central-signing. Nunca dê acesso a código de PR ou forks. Provisione Python 3.12 com dependências, Inno Setup, Windows SDK e o certificado Code Signing do usuário com chave não exportável. O runner deve ser recriado sem segredos após o uso.
3. Configure localmente STUDIO_SIGNTOOL e STUDIO_ISCC com caminhos absolutos verificados, STUDIO_THUMBPRINT com o certificado aprovado e STUDIO_TIMESTAMP com o endereço HTTPS RFC 3161 da autoridade. STUDIO_KEY_PATH aponta para o PEM externo cifrado. STUDIO_CREDENTIAL_PATH aponta para PSCredential protegida por DPAPI, criada pela conta do runner com Get-Credential e Export-Clixml fora da pasta de trabalho. Não habilite transcrição, debug ou logs de segredos. A senha passa por stdin. Não use essa opção em máquinas compartilhadas.
4. Execute manualmente windows.yml na tag, escolha channel e habilite prepare_signed. A validação inclui os dois formatos Windows, mídia, instalação e reinstalação. Após aprovação, o trabalho de assinatura verifica o SHA do commit, assina CentralDesktop.exe, CentralIAStudio.exe e StudioUpdate.exe, configura o Inno para assinar o desinstalador e Setup e verifica o carimbo do instalador. Não substitua assinaturas de terceiros. Audite separadamente a autoria dos motores e do utilitário de hardware.
5. scripts/pack_update.py cria arquivos studio-*.zip e desktop.json. scripts/sign_update.py valida os hashes e gera desktop.sig, studio.json e studio.sig a partir dos bytes finais. Faça a conferência independente do SHA256SUMS.txt e das assinaturas do Setup, unins000.exe instalado, backend, janela e atualizador. Teste o resultado assinado em Windows limpo. Qualquer divergência impede a aprovação.
6. O artefato desktop-signed é privado ao fluxo de revisão conforme as permissões do repositório. Ele não é uma release. Após autorização explícita futura, confira que o rascunho contém os pacotes, manifestos, assinaturas, fontes correspondentes, notas e Setup. Marque experimental como pré-lançamento. Só depois da revisão publique. Nunca publique pacotes gerados com chaves de teste.

## Evidências

tests/test_release_check.py e tests/test_update_bundle.py cobrem corrupção, interrupção, downgrade, caminhos inválidos, canal, assinatura, falta de disco, arquivos bloqueados, troca de ponteiro e fallback integral. Em laboratório no Windows, duas compilações instrumentadas do Studio (0.8.1 e 0.8.2) usaram um catálogo local simulado com assinatura Ed25519 efêmera. O clique na janela baixou apenas studio-app.zip, criou o snapshot, encerrou o serviço, verificou o chat em perfil descartável e reabriu a versão nova. As tabelas de conversas, mensagens, extensões, MCP e galeria permaneceram iguais. O primeiro ensaio revelou que o modelo inicial não reconectava após a mudança de pasta. A correção limita a migração aos perfis padrão intactos. Resta o ensaio com GitHub Releases real e assinaturas de produção.
