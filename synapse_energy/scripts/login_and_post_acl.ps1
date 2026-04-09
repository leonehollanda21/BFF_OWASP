param(
  [string]$BaseUrl = 'http://127.0.0.1:8000',
  [string]$Email = 'string@gmail.com',
  [string]$Senha = 'string',
  [string]$RequestIdPrefix = 'debug-acl-flow',
  [switch]$ShowToken
)

$ErrorActionPreference = 'Stop'

# 1) Login
$loginBody = @{ email = $Email; senha = $Senha } | ConvertTo-Json -Compress
$loginReqId = "$RequestIdPrefix-login"
Write-Host "[1/2] POST $BaseUrl/api/usuarios/login (request_id=$loginReqId)"

$loginResp = Invoke-RestMethod -Method Post -Uri "$BaseUrl/api/usuarios/login" -ContentType 'application/json' -Headers @{ 'X-Request-ID' = $loginReqId } -Body $loginBody

$token = $loginResp.access_token
if (-not $token) { throw 'Login não retornou access_token' }

Write-Host "Token len: $($token.Length)"
if ($ShowToken) {
  Write-Host "Token: $token"
}

# 2) Criar Contrato ACL
$aclBodyObj = [ordered]@{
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
$aclBodyJson = $aclBodyObj | ConvertTo-Json -Compress

$aclReqId = "$RequestIdPrefix-acl"
Write-Host "[2/2] POST $BaseUrl/api/contratos-acl/ (request_id=$aclReqId)"

try {
  $resp = Invoke-WebRequest -UseBasicParsing -Method Post `
    -Uri "$BaseUrl/api/contratos-acl/" `
    -Headers @{
      Accept = 'application/json'
      Authorization = "Bearer $token"
      'Content-Type' = 'application/json'
      'X-Request-ID' = $aclReqId
    } `
    -Body $aclBodyJson

  Write-Host "Status: $($resp.StatusCode)"
  Write-Host "X-Request-ID (echo): $($resp.Headers['X-Request-ID'])"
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
