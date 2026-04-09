param(
  [Parameter(Mandatory=$true)]
  [string]$Token,

  [string]$BaseUrl = 'http://127.0.0.1:8000',
  [string]$RequestId = 'debug-acl-ps1-001'
)

$ErrorActionPreference = 'Stop'

$bodyObj = [ordered]@{
  unidade_id = 1
  fornecedor_id = 2
  data_inicio = '2026-03-27'
  data_fim = '2026-03-28'
  volume_mensal_mwh = 1
  preco_mwh = 1
  flexibilidade_min = 1
  flexibilidade_max = 1
  fonte_energia = 'string'
  indexador_reajuste = 'string'
  sazonalizacao_q1 = 1
  sazonalizacao_q2 = 0
  sazonalizacao_q3 = 0
  sazonalizacao_q4 = 0
}

$bodyJson = $bodyObj | ConvertTo-Json -Compress

Write-Host "RequestId: $RequestId"
Write-Host "POST $BaseUrl/api/contratos-acl/"
Write-Host "Body: $bodyJson"

try {
  $resp = Invoke-WebRequest -UseBasicParsing -Method Post `
    -Uri "$BaseUrl/api/contratos-acl/" `
    -Headers @{
      Accept = 'application/json'
      Authorization = "Bearer $Token"
      'Content-Type' = 'application/json'
      'X-Request-ID' = $RequestId
    } `
    -Body $bodyJson

  Write-Host "Status: $($resp.StatusCode)"
  Write-Output $resp.Content
}
catch {
  if ($_.Exception.Response -and $_.Exception.Response.GetResponseStream) {
    $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
    $content = $reader.ReadToEnd()
    Write-Host "Status: $([int]$_.Exception.Response.StatusCode)"
    Write-Output $content
  } else {
    throw
  }
}

