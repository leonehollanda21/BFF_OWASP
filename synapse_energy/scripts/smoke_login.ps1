$ErrorActionPreference = 'Stop'

$body = @{
  email = 'string@gmail.com'
  senha = 'string'
} | ConvertTo-Json

$resp = Invoke-RestMethod -Method Post `
  -Uri 'http://127.0.0.1:8000/api/usuarios/login' `
  -ContentType 'application/json' `
  -Body $body

$resp | ConvertTo-Json -Depth 10

