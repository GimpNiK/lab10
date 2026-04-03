param(
  [string]$Msg = "test",
  [string]$Duration = "10s",
  [int]$Threads = 4,
  [int]$Connections = 100,
  [int]$Requests = 20000,
  [int]$Concurrency = 200
)

$ErrorActionPreference = "Stop"

$fastapiUrl = "http://localhost:8000/api/echo?msg=$Msg"
$ginUrl = "http://localhost:8081/api/echo?msg=$Msg"

$resultsDir = Join-Path $PSScriptRoot "results"
New-Item -ItemType Directory -Force -Path $resultsDir | Out-Null

$ts = Get-Date -Format "yyyyMMdd-HHmmss"
$fastOut = Join-Path $resultsDir "fastapi-$ts.txt"
$ginOut = Join-Path $resultsDir "gin-$ts.txt"

$wrk = Get-Command wrk -ErrorAction SilentlyContinue
$ab = Get-Command ab -ErrorAction SilentlyContinue

if ($null -ne $wrk) {
  Write-Host "Using wrk..."
  & $wrk.Source -t$Threads -c$Connections -d$Duration $fastapiUrl *> $fastOut
  & $wrk.Source -t$Threads -c$Connections -d$Duration $ginUrl *> $ginOut
} elseif ($null -ne $ab) {
  Write-Host "Using ab..."
  & $ab.Source -n$Requests -c$Concurrency $fastapiUrl *> $fastOut
  & $ab.Source -n$Requests -c$Concurrency $ginUrl *> $ginOut
} else {
  throw "wrk или ab не найдены в PATH. Установите wrk/ApacheBench или добавьте в PATH."
}

Write-Host "Done."
Write-Host "FastAPI result: $fastOut"
Write-Host "Gin result:      $ginOut"

