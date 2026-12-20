#requires -Version 5.1
# Executar como usuario comum com o Studio fechado. Nao altera o perfil pessoal.
[CmdletBinding()]
param(
    [string]$Instalacao = "$env:LOCALAPPDATA\Programs\Central IA Studio",
    [string]$Destino = (Get-Location).Path,
    [switch]$SomenteHardware
)
$ErrorActionPreference = 'Stop'
$runId = [guid]::NewGuid().ToString('N')
$base = Join-Path $Destino "Homologacao-$runId"
New-Item -ItemType Directory -Path $base -ErrorAction Stop | Out-Null
$report = [ordered]@{ versao = 1; hardware = [ordered]@{}; testes = [ordered]@{}; metricas = [ordered]@{} }
$checks = $report.testes
$metrics = $report.metricas
$hardware = $report.hardware
function Invoke-Check([string]$Name, [scriptblock]$Action) {
    try {
        & $Action
        $checks[$Name] = 'aprovado'
    } catch {
        # Never serialize exception text, environment, paths or raw API responses.
        $checks[$Name] = 'falhou'
    }
}
function Start-Isolated([string]$File, [string]$Arguments, [string]$Data) {
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = Join-Path $Instalacao $File
    $info.WorkingDirectory = $Instalacao
    $info.Arguments = $Arguments
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.EnvironmentVariables['CENTRAL_DATA_DIR'] = $Data
    $info.EnvironmentVariables['TEMP'] = $sandbox
    $info.EnvironmentVariables['TMP'] = $sandbox
    $info.EnvironmentVariables['PYTHONIOENCODING'] = 'utf-8'
    $info.RedirectStandardError = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $child = [Diagnostics.Process]::Start($info)
    $null = $child.StandardError.BaseStream.CopyToAsync([IO.Stream]::Null)
    return $child
}
function Get-ChatSample($Service, $Engine) {
    $Service.Refresh()
    $Engine.Refresh()
    return [ordered]@{
        rss_mib = [math]::Round(($Service.WorkingSet64 + $Engine.WorkingSet64) / 1MB, 1)
        privado_mib = [math]::Round(($Service.PrivateMemorySize64 + $Engine.PrivateMemorySize64) / 1MB, 1)
        cpu_segundos = [math]::Round(($Service.TotalProcessorTime + $Engine.TotalProcessorTime).TotalSeconds, 3)
    }
}
Invoke-Check 'sistema' {
    $osInfo = Get-CimInstance Win32_OperatingSystem
    $processor = Get-CimInstance Win32_Processor | Select-Object -First 1
    $hardware.windows_build = [int]$osInfo.BuildNumber
    $hardware.windows_11_cliente = ($osInfo.ProductType -eq 1 -and [int]$osInfo.BuildNumber -ge 22000)
    $hardware.sistema_64_bits = [Environment]::Is64BitOperatingSystem
    $hardware.i5_7200u = [bool]($processor.Name -match 'i5-7200U')
    $hardware.nucleos = [int]$processor.NumberOfCores
    $hardware.threads = [int]$processor.NumberOfLogicalProcessors
    $hardware.ram_visivel_mib = [int]($osInfo.TotalVisibleMemorySize / 1024)
    $hardware.ram_livre_mib = [int]($osInfo.FreePhysicalMemory / 1024)
    $hardware.hd_620_detectada = (@(Get-CimInstance Win32_VideoController | Where-Object { $_.Name -match 'Intel.*HD Graphics 620' }).Count -gt 0)
}
Invoke-Check 'armazenamento' {
    $hardware.discos = @(Get-PhysicalDisk | ForEach-Object {
        $medium = [string]$_.MediaType
        if ($medium -notin @('HDD', 'SSD', 'SCM')) { $medium = 'indeterminado' }
        [ordered]@{ tipo = $medium; capacidade_gib = [int]($_.Size / 1GB) }
    })
    $hardware.volumes_locais = @(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object {
        [ordered]@{ capacidade_gib = [int]($_.Size / 1GB); livre_gib = [int]($_.FreeSpace / 1GB) }
    })
}
$checks.integridade_qwen = 'ignorado'
$checks.janela = 'ignorado'
$checks.chat = 'ignorado'
$checks.encerramento = 'ignorado'
$checks.calculo = 'ignorado'
if (-not $SomenteHardware) {
    $sandbox = Join-Path ([IO.Path]::GetTempPath()) "Central-Diagnostico-$runId"
    New-Item -ItemType Directory -Path $sandbox | Out-Null
    Invoke-Check 'integridade_qwen' {
        $weights = Join-Path $Instalacao 'starter\qwen2.5-0.5b-instruct-q4_k_m.gguf'
        if ((Get-FileHash -LiteralPath $weights -Algorithm SHA256).Hash -ne '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db') {
            throw 'GGUF'
        }
    }
    if ($checks.integridade_qwen -eq 'aprovado') {
        Invoke-Check 'janela' {
            $watch = [Diagnostics.Stopwatch]::StartNew()
            $window = Start-Isolated 'CentralDesktop.exe' '--verify-install' (Join-Path $sandbox 'janela')
            if (-not $window.WaitForExit(300000)) {
                $null = $window.CloseMainWindow()
                throw 'janela'
            }
            if ($window.ExitCode -ne 0) { throw 'interface' }
            $metrics.verificacao_janela_motor_ms = $watch.ElapsedMilliseconds
        }
        Invoke-Check 'chat' {
            Add-Type -AssemblyName System.Net.Http
            $handler = New-Object System.Net.Http.HttpClientHandler
            $handler.UseProxy = $false
            $handler.AllowAutoRedirect = $false
            $client = New-Object System.Net.Http.HttpClient($handler)
            $client.Timeout = [TimeSpan]::FromSeconds(120)
            $watch = [Diagnostics.Stopwatch]::StartNew()
            $service = Start-Isolated 'CentralIAStudio.exe' '--desktop --no-browser' (Join-Path $sandbox 'chat')
            $engine = $null
            try {
                $line = $service.StandardOutput.ReadLineAsync()
                if (-not $line.Wait(150000) -or $line.Result -notmatch '^([0-9]{1,5}) ([0-9a-f]{64})$') { throw 'inicializacao' }
                $client.BaseAddress = [uri]("http://127.0.0.1:" + $Matches[1] + '/api/')
                $handler.CookieContainer.Add($client.BaseAddress, [Net.Cookie]::new('central_desktop', $Matches[2], '/'))
                $boot = $client.GetStringAsync('bootstrap').Result | ConvertFrom-Json
                if ($boot.runtime.pid -ne $service.Id) { throw 'servico' }
                if ($boot.commit -match '^[a-f0-9]{40}$') { $report.commit = [string]$boot.commit }
                $client.DefaultRequestHeaders.Add('x-central-token', [string]$boot.token)
                do {
                    $status = $client.GetStringAsync('engine').Result | ConvertFrom-Json
                    if ($status.connected) { break }
                    Start-Sleep -Milliseconds 300
                } while ($watch.Elapsed.TotalSeconds -lt 240)
                if (-not ($status.owned -and $status.connected -and $status.kind -eq 'central')) { throw 'motor' }
                $engine = Get-Process -Id $status.pid
                $metrics.chat_pronto_ms = $watch.ElapsedMilliseconds
                Start-Sleep -Seconds 60
                $metrics.servico_motor_60s = Get-ChatSample $service $engine
                $body = [Net.Http.StringContent]::new('{}', [Text.Encoding]::UTF8, 'application/json')
                $response = $client.PostAsync('conversations', $body).Result
                $null = $response.EnsureSuccessStatusCode()
                $conversation = $response.Content.ReadAsStringAsync().Result | ConvertFrom-Json
                $request = @{ conversation = $conversation.id; content = 'Quanto vale 17 + 26? Responda apenas com o numero.'
                    auto_skills = $false; profile = @{ temperature = 0; max_output = 40 } } | ConvertTo-Json
                $body = [Net.Http.StringContent]::new($request, [Text.Encoding]::UTF8, 'application/json')
                $task = $client.PostAsync('generate', $body)
                $peak = 0
                do {
                    $sample = Get-ChatSample $service $engine
                    $peak = [math]::Max([double]$peak, [double]$sample.rss_mib)
                } while (-not $task.Wait(100))
                $metrics.pico_amostrado_servico_motor_mib = $peak
                $null = $task.Result.EnsureSuccessStatusCode()
                $eventName = ''
                $answer = ''
                $stats = $null
                foreach ($row in ($task.Result.Content.ReadAsStringAsync().Result -split "`n")) {
                    if ($row.StartsWith('event: ')) { $eventName = $row.Substring(7).Trim() }
                    if ($row.StartsWith('data: ')) {
                        $item = $row.Substring(6) | ConvertFrom-Json
                        if ($eventName -eq 'delta') { $answer += $item.content }
                        if ($eventName -eq 'done') { $stats = $item }
                    }
                }
                if ($stats.error -or $stats.generated_tokens -lt 1 -or -not $answer.Trim()) { throw 'inferencia' }
                $metrics.tokens_por_segundo = [math]::Round([double]$stats.tokens_per_second, 2)
                $metrics.primeiro_trecho_s = [math]::Round([double]$stats.ttft, 3)
                $checks.calculo = if ($answer.Trim() -match '^43\.?$') { 'aprovado' } else { 'falhou' }
            } finally {
                $client.Dispose()
                $watch.Restart()
                $service.StandardInput.Close()
                $checks.encerramento = 'falhou'
                if ($service.WaitForExit(45000) -and $service.ExitCode -eq 0 -and $engine -and $engine.HasExited) {
                    $metrics.encerramento_ms = $watch.ElapsedMilliseconds
                    $checks.encerramento = 'aprovado'
                }
            }
        }
    }
}
$report | ConvertTo-Json -Depth 7 | Set-Content -LiteralPath (Join-Path $base 'diagnostico.json') -Encoding UTF8
$lines = @('# Diagnostico local do Central IA Studio', '', '## Testes', '')
foreach ($name in $checks.Keys) { $lines += "- $name = $($checks[$name])" }
$lines += @('', '## Medidas', '', 'O chat mede o servico e o motor CPU. A janela tem teste separado. GPU detectada nao comprova inferencia.', '', '```json')
$lines += ($report | ConvertTo-Json -Depth 7)
$lines += '```'
$lines | Set-Content -LiteralPath (Join-Path $base 'diagnostico.md') -Encoding UTF8
Write-Output "Relatorios em $base"
if ($checks.Values -contains 'falhou') { exit 1 }
