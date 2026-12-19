$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$stage = 'work/desktop-stage/CentralIAStudio'
$setup = 'work/desktop-output/CentralIAStudio-Setup-0.8.0-x64.exe'
Expand-Archive -LiteralPath Central-IA-Studio-Windows-x64.zip -DestinationPath work/desktop-stage
$metadata = Get-Content "$stage/_internal/build-info.json" -Raw | ConvertFrom-Json
if ($metadata.version -ne '0.8.0' -or $metadata.commit -ne (git rev-parse HEAD)) { throw 'Versão ou commit incorreto' }
dotnet publish desktop/CentralDesktop.csproj -c Release -o work/desktop-ui
if ($LASTEXITCODE) { throw 'Compilação da janela falhou' }
Copy-Item work/desktop-ui/* $stage -Recurse -Force
$runtime = 'work/WebView2-x64.exe'
Invoke-WebRequest 'https://go.microsoft.com/fwlink/p/?LinkId=2124701' -OutFile $runtime
$signature = Get-AuthenticodeSignature $runtime
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation,' -or (Get-Item $runtime).Length -lt 50MB) {
    throw 'Instalador offline Microsoft WebView2 inválido'
}
$compiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (!(Test-Path $compiler)) {
    choco install innosetup --yes --no-progress
    if ($LASTEXITCODE) { throw 'Instalação do compilador falhou' }
}
& $compiler desktop/setup.iss
if ($LASTEXITCODE -or !(Test-Path $setup)) { throw 'Falha ao criar o instalador' }
