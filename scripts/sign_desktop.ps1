# Only on a disposable, protected Windows signing runner with token attached.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$stage = 'work/desktop-stage/CentralIAStudio'
$meta = Get-Content "$stage/_internal/build-info.json" -Raw | ConvertFrom-Json
if ($meta.commit -ne (git rev-parse HEAD) -or "v$($meta.version)" -ne $env:GITHUB_REF_NAME) { throw 'Versão divergente' }
if ($env:UPDATE_CHANNEL -notin @('experimental','stable')) { throw 'Canal inválido' }
$output = New-Item -ItemType Directory work/desktop-output -ErrorAction Stop
foreach ($name in 'central.ico','WebView2-x64.exe') { Copy-Item "work/desktop-stage/$name" work/ }
$runtime = Get-AuthenticodeSignature work/WebView2-x64.exe
if ($runtime.Status -ne 'Valid' -or $runtime.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation,') { throw 'WebView2 inválido' }
$files = @('CentralDesktop.exe','CentralIAStudio.exe','StudioUpdate.exe')
foreach ($name in $files) {
    ./scripts/sign_windows.ps1 -File "$stage/$name" -SignTool $env:STUDIO_SIGNTOOL -Thumbprint $env:STUDIO_THUMBPRINT -TimestampUrl $env:STUDIO_TIMESTAMP
}
# Inno signs both the generated uninstaller and Setup with this command.
$sign = '/Sstudio=$q' + $env:STUDIO_SIGNTOOL + '$q sign /sha1 ' + $env:STUDIO_THUMBPRINT + ' /fd SHA256 /tr $q' + $env:STUDIO_TIMESTAMP + '$q /td SHA256 $f'
& $env:STUDIO_ISCC '/DStudioSigning' $sign desktop/setup.iss
if ($LASTEXITCODE) { throw 'Falha no Inno Setup' }
$setup = Join-Path $output.FullName "CentralIAStudio-Setup-$($meta.version)-x64.exe"
$sig = Get-AuthenticodeSignature -LiteralPath $setup
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Thumbprint -ne $env:STUDIO_THUMBPRINT -or !$sig.TimeStamperCertificate) { throw 'Assinatura final inválida' }
python scripts/pack_update.py $stage $output.FullName $env:UPDATE_CHANNEL
if ($LASTEXITCODE) { throw 'Falha nos pacotes' }
$credential = Import-Clixml -LiteralPath $env:STUDIO_CREDENTIAL_PATH
if ($credential -isnot [PSCredential]) { throw 'Credencial protegida indisponível' }
$credential.GetNetworkCredential().Password | python scripts/sign_update.py $setup $env:STUDIO_KEY_PATH $env:UPDATE_CHANNEL --passphrase-stdin
if ($LASTEXITCODE) { throw 'Falha no manifesto' }
Get-ChildItem $output.FullName -File | ForEach-Object { "$((Get-FileHash $_.FullName).Hash.ToLower())  $($_.Name)" } | Set-Content work/sums.txt -Encoding ascii
Copy-Item work/sums.txt "$output/SHA256SUMS.txt"
