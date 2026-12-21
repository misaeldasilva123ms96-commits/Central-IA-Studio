$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true') { throw 'Teste exclusivo para runner descartável' }
$setup = 'work/desktop-output/CentralIAStudio-Setup-0.8.3-x64.exe'
$install = Join-Path $env:RUNNER_TEMP 'Central Desktop Instalação'
$data = Join-Path $env:RUNNER_TEMP 'Central Desktop Dados locais'
if ((Test-Path $install) -or (Test-Path $data)) { throw 'O teste exige diretórios novos' }
$env:CENTRAL_DATA_DIR = $data
function Invoke-DesktopTestProcess($File, $Arguments) {
    $process = Start-Process -FilePath $File -ArgumentList $Arguments -PassThru
    if (!$process.WaitForExit(420000)) { throw "Tempo esgotado em $File" }
    if ($process.ExitCode -ne 0) {
        Get-Content "$env:TEMP/central-desktop-smoke.log" -ErrorAction SilentlyContinue
        throw "Falha em $File com código $($process.ExitCode)"
    }
}
$rules = @()
try {
foreach ($program in @((Resolve-Path $setup).Path, "$install\CentralDesktop.exe", "$install\CentralIAStudio.exe", "$install\_internal\engine\central-engine-nocuda.exe")) {
    $rules += New-NetFirewallRule -DisplayName "Central Desktop CI $([guid]::NewGuid())" -Direction Outbound -Action Block -Program $program -RemoteAddress Internet -ErrorAction Stop
}
foreach ($attempt in 1,2) {
    if ($attempt -eq 2) {
        # Simulate a missing file only in this disposable CI installation.
        Move-Item "$install/starter/NOTICE.txt" (Join-Path $env:RUNNER_TEMP "notice-before-repair.txt")
    }
    $log = Join-Path $PWD "work/install-$attempt.log"
    Invoke-DesktopTestProcess $setup "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=`"$install`" /LOG=`"$log`""
    if (!(Test-Path "$install/starter/NOTICE.txt")) { throw 'Reparo não repôs o aviso de licença' }
    if ($attempt -eq 1) {
        $env:CENTRAL_DATA_DIR = Join-Path $env:RUNNER_TEMP 'Chat novo'
        try {
            python scripts/test_desktop_chat.py --exe "$install/CentralIAStudio.exe" --out work/desktop-output/inference.json
            if ($LASTEXITCODE) { throw 'Chat falhou' }
        } finally {
            $env:CENTRAL_DATA_DIR = $data
        }
        python scripts/check_setup_library.py "$install/CentralIAStudio.exe"
        if ($LASTEXITCODE) { throw 'A biblioteca do instalador falhou' }
    }
    python scripts/desktop_evidence.py "$install" $attempt
    if ($LASTEXITCODE) { throw 'Falha no teste da janela instalada' }
    if (Get-Process CentralIAStudio -ErrorAction SilentlyContinue) { throw 'Serviço órfão' }
    if ($attempt -eq 1) {
        Set-Content "$data/preserve.txt" 'preservar'
    }
}
Invoke-DesktopTestProcess "$install/unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
Start-Sleep -Seconds 4
if ((Test-Path "$install/CentralDesktop.exe") -or (Get-Content "$data/preserve.txt") -ne 'preservar') { throw 'Falha na desinstalação ou perda de dados' }
$hash = (Get-FileHash $setup -Algorithm SHA256).Hash.ToLower()
"$hash  $(Split-Path $setup -Leaf)" | Set-Content work/desktop-output/SHA256SUMS.txt -Encoding ascii
@{commit=(git rev-parse HEAD); version='0.8.3'; sha256=$hash; installed=$true; reinstalled=$true; uninstalled=$true} |
    ConvertTo-Json | Set-Content work/desktop-output/desktop-report.json
Copy-Item scripts/Homologar-Studio.ps1 work/desktop-output/
Copy-Item docs/DESKTOP_0_8.md work/desktop-output/
Copy-Item docs/MATRIZ_13.md work/desktop-output/
Copy-Item docs/DIAGNOSTICO_DELL.md,docs/ATUALIZACOES_0_8.md,docs/QUALIDADE_QWEN_PT.md,docs/QUALIDADE_MULTIMIDIA.md work/desktop-output/
Copy-Item docs/qwen-*-pt.json work/desktop-output/
python scripts/desktop_evidence.py finalize
if ($LASTEXITCODE) { throw 'Falha ao verificar os relatórios' }
} finally {
    foreach ($rule in $rules) { Remove-NetFirewallRule -Name $rule.Name -ErrorAction Stop }
}
