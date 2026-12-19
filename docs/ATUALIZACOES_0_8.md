# Atualizações, assinatura e recuperação do Studio 0.8

## O que está disponível

Em Configuração inicial, abra Atualizações do Studio. Selecione o canal estável
ou inclua versões experimentais. A consulta manual acessa as últimas 100 entradas
públicas do GitHub Releases do repositório oficial. Só entram versões numéricas
mais recentes, com o instalador x64 publicado. Notas e tamanho vêm do catálogo
e servem apenas para consulta. Nenhuma consulta envia a conversa ou o token local.

A verificação diária começa desativada. Quando habilitada, o backend verifica
a agenda a cada minuto enquanto está aberto. O resultado fica disponível ao
reabrir a tela. Um erro de rede adia a próxima tentativa por uma hora. Desmarcar
a opção impede novas consultas automáticas. Nenhum modelo ou executável é
baixado em segundo plano.

**O download integrado permanece bloqueado nesta compilação.** Não foi
fornecida chave pública oficial autorizada. O código não aceita chaves do
GitHub, do ambiente ou do perfil. Não foi comprado certificado e nenhum
binário recebeu assinatura do editor nesta etapa.

## Processo após habilitar a chave oficial

1. Consulte a versão, confira as notas, o canal e o tamanho. Inicie o download
   explicitamente. O backend consulta novamente o catálogo e recusa mudança
   de oferta. Busca studio.json e studio.sig por HTTPS na tag escolhida.
2. O backend verifica a assinatura Ed25519 do conteúdo exato com a chave
   incorporada ao código. Confere repositório, versão superior à atual,
   canal, nome, SHA-256 e tamanho. Só aceita redirecionamentos HTTPS do
   GitHub e dos domínios de ativos previstos. A assinatura prevalece sobre
   os dados de catálogo. O limite é 2 GiB por arquivo.
3. O tamanho recebido alimenta a barra de progresso. O aplicativo grava
   download.part em diretório privado novo do perfil. Só após conferir
   quantidade, digest e sincronizar o arquivo ele muda o nome para EXE e
   registra o pacote no SQLite. Uma falha não substitui o programa ou o
   registro de um pacote previamente concluído. Reinicie o download se
   interrompido. Restos de uma queda abrupta sem registro são ignorados.
4. Termine gerações e edições. Selecione **Verificar novamente e criar backup**.
   A assinatura e o conteúdo em disco são verificados outra vez. O SQLite
   faz uma cópia consistente com a API de backup em um diretório novo
   backup-update-* e valida PRAGMA integrity_check. Copie os caminhos
   exibidos. Use **Encerrar o Studio** e aguarde a saída dos processos.
   Preserve também a pasta inteira de dados e as bibliotecas externas. O
   backup SQLite não inclui arquivos soltos, modelos ou projetos.
5. Confira no PowerShell o arquivo imediatamente antes de executá-lo.
   Compare o hash com o exibido após a verificação e confira o editor esperado.
   Interrompa em caso de divergência, assinatura inválida ou alerta de proteção.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath $arquivo
Get-AuthenticodeSignature -LiteralPath $arquivo
```

A execução do Setup é manual. A preparação do pacote é transacional. A
substituição do programa instalado e a reversão automática dos binários ainda
não têm essa garantia. Não há proteção contra retenção de uma versão mais
nova por indisponibilidade do catálogo. Não reutilize uma chave comprometida.

## Recuperação sem perda de dados

- Após interrupção de download, reabra a tela. Um pacote concluído aparece
  se ainda corresponder à base instalada e ao canal. Repita a verificação.
  Nunca execute arquivos parciais encontrados no diretório de dados.
- Se a instalação falhar, mantenha a base fechada. Guarde o diretório atual
  completo e o backup em local separado. Execute o Setup conhecido e
  autenticado da versão compatível para reparar os arquivos do programa.
- Para testar a cópia anterior, use um diretório vazio distinto. Com o
  Studio fechado, passe ao executável compatível o diretório backup-update-*
  que contém central.sqlite3. Exemplo com PowerShell e variáveis contendo
  os caminhos completos do executável, da cópia e do destino novo.

```powershell
& $executavel --migrate-from $copia --data-dir $destinoNovo
```

Confira conversas, anexos, extensões, galeria, referências externas e modelos.
Recupere também os arquivos soltos a partir da cópia da pasta completa.
Mantenha a origem e a base mais nova intactas. Não mescle perfis, não abra
um esquema novo em uma versão incompatível e não reverta automaticamente
projetos ou dados do usuário. Consulte [Migração](MIGRACAO_DE_DADOS.md).

## Operação de assinatura reservada à equipe autorizada

- Após autorização, incorporar em PUBLIC_KEY de backend/release_check.py
  os 32 bytes da chave pública Ed25519 conferida por canal independente.
  A chave privada nunca deve entrar no repositório, pacote ou logs.
- scripts/sign_windows.ps1 aceita File, SignTool, Thumbprint e TimestampUrl.
  Em estação de assinatura autorizada, use o SignTool assinado da Microsoft
  e certificado confiável com chave no repositório pessoal. Assine os
  executáveis antes do empacotamento, faça o Inno usar um SignTool configurado
  para SignedUninstaller e assine o Setup final. O script isolado não altera o
  workflow nem habilita SignedUninstaller automaticamente. O thumbprint
  seleciona o certificado. O arquivo e o carimbo usam SHA-256.
- Recalcule os inventários e hashes dos arquivos finais e repita a validação
  dos pacotes assinados. Execute scripts/sign_update.py com os argumentos
  Setup final, caminho da chave PEM Ed25519 criptografada fora do projeto e
  canal stable ou experimental. A senha é lida sem eco. O script verifica
  a chave pública, grava studio.json e sua assinatura Base64 em studio.sig
  ao lado do Setup, sem sobrescrever ou publicar arquivos.
- Distribuir os três arquivos juntos somente após aprovação. A assinatura
  Ed25519 do manifesto não substitui Authenticode e não garante reputação.
  Esta PR não publica releases.

## Evidências desta etapa

A suíte tests/test_release_check.py inclui seleção de canal, preferência
persistida, agenda diária, bloqueio sem chave, assinatura, versão, corrupção,
interrupção, redirecionamento recusado, revalidação em disco e cópia SQLite.
A chave efêmera e os bytes sintéticos existem apenas nos testes isolados do
protocolo. As consultas reais aos dois canais não encontraram Setup mais
recente que 0.8.0. Falta validar assinatura de produção, substituição de
binários e recuperação entre duas versões autorizadas no Windows limpo.
