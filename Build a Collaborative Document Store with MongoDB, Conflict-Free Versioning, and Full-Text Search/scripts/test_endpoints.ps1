try {
  Write-Output "== SEED =="
  docker compose exec -T api npm run seed
} catch {
  Write-Output "seed exec failed: $_"
}

Write-Output "== CREATE =="
$createBody = @{
  title = 'SeedTest'
  content = 'Hello world'
  tags = @('seed','test')
  authorName = 'Tester'
  authorEmail = 'tester@example.com'
} | ConvertTo-Json -Depth 5
try {
  $created = Invoke-RestMethod -Method Post -Uri 'http://localhost:3000/api/documents' -Body $createBody -ContentType 'application/json' -TimeoutSec 15
  $created | ConvertTo-Json -Depth 5
} catch {
  Write-Output "create-error: $_"
}

if ($created) { $slug = $created.slug; $version = $created.version } else { $slug = 'seedtest'; $version = 1 }

Write-Output "== GET =="
try {
  $got = Invoke-RestMethod -Uri "http://localhost:3000/api/documents/$slug" -TimeoutSec 10
  $got | ConvertTo-Json -Depth 5
} catch {
  Write-Output "get-error: $_"
}

Write-Output "== PUT CORRECT =="
$updateBody = @{
  title = 'SeedTest'
  content = 'Hello updated'
  version = $version
  tags = @('seed','test')
} | ConvertTo-Json -Depth 5
try {
  $updated = Invoke-RestMethod -Method Put -Uri "http://localhost:3000/api/documents/$slug" -Body $updateBody -ContentType 'application/json' -TimeoutSec 10
  $updated | ConvertTo-Json -Depth 5
} catch {
  Write-Output "put-correct-error: $_"
}

Write-Output "== PUT STALE =="
$staleBody = @{
  title = 'SeedTest'
  content = 'Stale update'
  version = $version
  tags = @('seed','test')
} | ConvertTo-Json -Depth 5
try {
  $stale = Invoke-RestMethod -Method Put -Uri "http://localhost:3000/api/documents/$slug" -Body $staleBody -ContentType 'application/json' -TimeoutSec 10
  $stale | ConvertTo-Json -Depth 5
} catch {
  Write-Output 'put-stale: conflict (expected)'
  if ($_.Exception.Response) {
    try {
      $sr = $_.Exception.Response.GetResponseStream()
      $srReader = New-Object System.IO.StreamReader($sr)
      $srReader.ReadToEnd()
    } catch {
      Write-Output 'unable-to-read-error-body'
    }
  }
}

Write-Output "== SEARCH =="
try {
  $search = Invoke-RestMethod -Uri 'http://localhost:3000/api/search?q=Hello' -TimeoutSec 10
  $search | ConvertTo-Json -Depth 5
} catch {
  Write-Output "search-error: $_"
}

Write-Output "== ANALYTICS =="
try {
  $analytics = Invoke-RestMethod -Uri 'http://localhost:3000/api/analytics/most-edited' -TimeoutSec 10
  $analytics | ConvertTo-Json -Depth 5
} catch {
  Write-Output "analytics-error: $_"
}
