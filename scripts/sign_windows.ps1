# Manual step on an authorized signing machine. Never export the signing key.
param(
    [Parameter(Mandatory)][string]$File,
    [Parameter(Mandatory)][string]$SignTool,
    [Parameter(Mandatory)][ValidatePattern('^[A-Fa-f0-9]{40}$')][string]$Thumbprint,
    [Parameter(Mandatory)][ValidatePattern('^https://')][string]$TimestampUrl
)
$ErrorActionPreference = 'Stop'
$target = (Resolve-Path -LiteralPath $File).Path
$certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Thumbprint"
$usage = $certificate.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.37' }
$tool = (Resolve-Path -LiteralPath $SignTool).Path
$toolSignature = Get-AuthenticodeSignature -LiteralPath $tool
if ($toolSignature.Status -ne 'Valid' -or $toolSignature.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation,') {
    throw 'Selecione o signtool.exe oficial do Windows SDK.'
}
if (!$certificate.HasPrivateKey -or !$certificate.Verify() -or
    '1.3.6.1.5.5.7.3.3' -notin $usage.EnhancedKeyUsages.Value) {
    throw 'Certificado de assinatura de código inválido.'
}
& $tool sign /sha1 $Thumbprint /fd SHA256 /tr $TimestampUrl /td SHA256 $target
if ($LASTEXITCODE) { throw 'Falha ao assinar o arquivo.' }
$check = Get-AuthenticodeSignature -LiteralPath $target
if ($check.Status -ne 'Valid' -or $check.SignerCertificate.Thumbprint -ne $Thumbprint -or !$check.TimeStamperCertificate) {
    throw 'Assinatura ou carimbo de tempo inválido.'
}
