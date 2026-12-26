$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$stage = 'work/desktop-stage/CentralIAStudio'
$setup = 'work/desktop-output/CentralIAStudio-Setup-0.9.2-x64.exe'
Expand-Archive -LiteralPath Central-IA-Studio-Windows-x64.zip -DestinationPath work/desktop-stage
$metadata = Get-Content "$stage/_internal/build-info.json" -Raw | ConvertFrom-Json
if ($metadata.version -ne '0.9.2' -or $metadata.commit -ne (git rev-parse HEAD)) { throw 'Versão ou commit incorreto' }
$starter = New-Item -ItemType Directory -Path "$stage/starter"
$name = 'Qwen3.5-0.8B-Q4_K_M.gguf'
$revision = '6ab461498e2023f6e3c1baea90a8f0fe38ab64d0'
$source = "https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/$revision/$name"
$destination = Join-Path $starter.FullName $name
curl.exe --fail --location --proto '=https' --retry 3 --silent --show-error --output "$destination.part" $source
if ($LASTEXITCODE -or (Get-Item -LiteralPath "$destination.part").Length -ne 532517120 -or (Get-FileHash "$destination.part" -Algorithm SHA256).Hash -ne 'bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517') {
    throw 'Falha ao obter ou verificar o modelo inicial Qwen'
}
Move-Item "$destination.part" $destination
Copy-Item desktop/Qwen-LICENSE.txt $starter.FullName
Copy-Item desktop/SD-LICENSE.txt $starter.FullName
"Qwen Team - Qwen3.5 0.8B - GGUF Q4_K_M by Unsloth - Apache-2.0 - $source" | Set-Content "$stage/starter/NOTICE.txt"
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
