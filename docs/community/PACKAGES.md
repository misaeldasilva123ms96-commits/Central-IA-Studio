# Canais Windows em avaliação

## WinGet

Preparar manifesto de versão, metadados e instalador x64 Inno por usuário. Usar URL HTTPS imutável por versão, hash do EXE, licença, editor e nome exibido em Aplicativos instalados. Verificar a correspondência da versão e o identificador de desinstalação. Testar instalação normal e silenciosa com /VERYSILENT /SUPPRESSMSGBOXES /NORESTART, atualização e remoção em Windows isolado, confirmando dados e ausência de reinicialização inesperada.

Rodar `winget validate --manifest <pasta>` e `winget install --manifest <pasta>` em ambiente de teste configurado para manifestos locais. Conferir aceitação da pré-release, detecções e critérios automáticos antes de propor PR. A aprovação não está garantida. [Validação Microsoft](https://learn.microsoft.com/en-us/windows/package-manager/package/winget-validation) e [primeira contribuição](https://github.com/microsoft/winget-pkgs/blob/master/doc/FirstContribution.md).

## Scoop

Avaliar o ZIP ONEDIR portátil separadamente do Setup. Exigir inicialização sem instalação global, sem elevação e sem apagar dados na troca de diretório. Testar extração, atalhos, dependências WebView2, GGUF externo, hash x64, checkver e autoupdate por tag. Verificar conflito com o atualizador integrado antes de definir quem controla cada instalação. Evitar apontar um manifesto portátil ao instalador completo.

Revisar [regras de contribuição](https://github.com/ScoopInstaller/.github/blob/main/.github/CONTRIBUTING.md) e [Extras](https://github.com/ScoopInstaller/Extras) quanto a aceitação, popularidade, duplicatas e canal estável. Um bucket próprio pode servir a testes posteriores se aprovado. Nenhum canal submetido ou homologado.
