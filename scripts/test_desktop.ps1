$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true') { throw 'Teste exclusivo para runner descartável' }
$setup = 'work/desktop-output/CentralIAStudio-Setup-0.8.0-x64.exe'
$install = Join-Path $env:RUNNER_TEMP 'Central Desktop Test'
$data = Join-Path $env:RUNNER_TEMP 'Central Desktop Data'
if ((Test-Path $install) -or (Test-Path $data)) { throw 'O teste exige diretórios novos' }
$env:CENTRAL_DATA_DIR = $data
function Invoke-DesktopTestProcess($File, $Arguments) {
    $process = Start-Process -FilePath $File -ArgumentList $Arguments -PassThru
    if (!$process.WaitForExit(240000)) { throw "Tempo esgotado em $File" }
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
    $log = Join-Path $PWD "work/install-$attempt.log"
    Invoke-DesktopTestProcess $setup "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=`"$install`" /LOG=`"$log`""
    python scripts/desktop_evidence.py "$install" $attempt
    if ($LASTEXITCODE) { throw 'Falha no teste da janela instalada' }
    if (Get-Process CentralIAStudio -ErrorAction SilentlyContinue) { throw 'Serviço órfão' }
    if ($attempt -eq 1) {
        Set-Content "$data/preserve.txt" 'preservar'
        $env:CENTRAL_DATA_DIR = Join-Path $env:RUNNER_TEMP 'Chat novo'
        try {
            python scripts/test_desktop_chat.py --exe "$install/CentralIAStudio.exe" --out work/desktop-output/inference.json
            if ($LASTEXITCODE) { throw 'Chat falhou' }
        } finally {
            $env:CENTRAL_DATA_DIR = $data
        }
    }
}
Invoke-DesktopTestProcess "$install/unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
Start-Sleep -Seconds 4
if ((Test-Path "$install/CentralDesktop.exe") -or (Get-Content "$data/preserve.txt") -ne 'preservar') { throw 'Falha na desinstalação ou perda de dados' }
$hash = (Get-FileHash $setup -Algorithm SHA256).Hash.ToLower()
"$hash  $(Split-Path $setup -Leaf)" | Set-Content work/desktop-output/SHA256SUMS.txt -Encoding ascii
@{commit=(git rev-parse HEAD); version='0.8.0'; sha256=$hash; installed=$true; reinstalled=$true; uninstalled=$true} |
    ConvertTo-Json | Set-Content work/desktop-output/desktop-report.json
python scripts/desktop_evidence.py finalize
if ($LASTEXITCODE) { throw 'Falha ao verificar os relatórios' }
} finally {
    foreach ($rule in $rules) { Remove-NetFirewallRule -Name $rule.Name -ErrorAction Stop }
}
