$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$stage = 'work/desktop-stage/CentralIAStudio'
$setup = 'work/desktop-output/CentralIAStudio-Setup-0.9.0-x64.exe'
Expand-Archive -LiteralPath Central-IA-Studio-Windows-x64.zip -DestinationPath work/desktop-stage
$metadata = Get-Content "$stage/_internal/build-info.json" -Raw | ConvertFrom-Json
if ($metadata.version -ne '0.9.0' -or $metadata.commit -ne (git rev-parse HEAD)) { throw 'Versão ou commit incorreto' }
$starter = New-Item -ItemType Directory -Path "$stage/starter"
$name = 'qwen2.5-0.5b-instruct-q4_k_m.gguf'
$revision = '9217f5db79a29953eb74d5343926648285ec7e67'
$source = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/$revision/$name"
$destination = Join-Path $starter.FullName $name
curl.exe --fail --location --proto '=https' --retry 3 --silent --show-error --output "$destination.part" $source
if ($LASTEXITCODE -or (Get-FileHash "$destination.part" -Algorithm SHA256).Hash -ne '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db') {
    throw 'Falha ao obter ou verificar o modelo inicial Qwen'
}
Move-Item "$destination.part" $destination
Copy-Item desktop/Qwen-LICENSE.txt $starter.FullName
Copy-Item desktop/SD-LICENSE.txt $starter.FullName
"Qwen Team - Qwen2.5 0.5B Instruct Q4_K_M - Apache-2.0 - $source" | Set-Content "$stage/starter/NOTICE.txt"
python -c "from PIL import Image; Image.open('frontend/public/central-mark.png').save('work/central.ico',format='ICO',sizes=[(n,n) for n in (16,24,32,48,64,128,256)])"
if ($LASTEXITCODE) { throw 'Conversão do ícone do Studio falhou' }
dotnet publish desktop/CentralDesktop.csproj -c Release -o work/desktop-ui
if ($LASTEXITCODE) { throw 'Compilação da janela falhou' }
Copy-Item work/desktop-ui/* $stage -Recurse -Force
foreach ($notice in 'WebView2-LICENSE.txt','WebView2-NOTICE.txt') {
    if (!(Test-Path "$stage/licencas/$notice" -PathType Leaf)) { throw "Aviso ausente $notice" }
}
python -m PyInstaller --paths . --onefile --windowed --noupx --version-file ([IO.Path]::GetFullPath('work/freeze-resources/updater-version.txt')) --name StudioUpdate --distpath $stage --specpath work/update-spec --workpath work/update-build scripts/studio_updater.py
if ($LASTEXITCODE -or !(Test-Path "$stage/StudioUpdate.exe")) { throw 'Falha ao compilar o atualizador' }
foreach ($name in 'CentralDesktop.exe','CentralIAStudio.exe','StudioUpdate.exe') {
    $pe = (Get-Item -LiteralPath "$stage/$name").VersionInfo
    if ($pe.ProductName -cne 'Central IA Studio' -or $pe.ProductVersion -cne $metadata.version) {
        throw "Metadados de produto divergentes em $name"
    }
}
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
