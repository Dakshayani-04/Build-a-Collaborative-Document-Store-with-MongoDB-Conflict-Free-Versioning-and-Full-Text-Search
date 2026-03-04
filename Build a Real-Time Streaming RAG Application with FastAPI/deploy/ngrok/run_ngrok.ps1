<#
Run this script to start ngrok tunnels for frontend (3000) and backend (8000).
Requires `ngrok` installed and added to PATH. Optionally set `NGROK_AUTHTOKEN` in env or run `ngrok authtoken <token>` once.
#>

param(
    [int]$FrontendPort = 3000,
    [int]$BackendPort = 8000
)

Write-Host "Starting ngrok tunnels for frontend:$FrontendPort and backend:$BackendPort"

# Start ngrok processes
Start-Process -NoNewWindow -FilePath ngrok -ArgumentList "http $FrontendPort --log=stdout" -PassThru | Out-Null
Start-Process -NoNewWindow -FilePath ngrok -ArgumentList "http $BackendPort --log=stdout" -PassThru | Out-Null

Write-Host "Waiting 2s for ngrok to initialize..."
Start-Sleep -Seconds 2

try {
    $tunnels = Invoke-RestMethod -Uri http://127.0.0.1:4040/api/tunnels -UseBasicParsing
    foreach ($t in $tunnels.tunnels) {
        Write-Host "$($t.name): $($t.public_url)"
    }
} catch {
    Write-Host "Could not read ngrok API at http://127.0.0.1:4040 — ensure ngrok is running and accessible."
}

Write-Host "If the commands above didn't start ngrok, run: ngrok http 3000 and ngrok http 8000 manually."
