# Call the Gemini Interactions API directly from Windows PowerShell.
# Needs: setx GEMINI_API_KEY "your_key"   (then open a NEW terminal)
$ErrorActionPreference = "Stop"

if (-not $env:GEMINI_API_KEY) {
    Write-Host "GEMINI_API_KEY is not set. See README.md, step 2."
    exit 1
}

$headers = @{
    "x-goog-api-key" = $env:GEMINI_API_KEY
    "Api-Revision"   = "2026-05-20"
}
$body = @{ model = "gemini-3.8-flash"; input = "Explain AI in one line" } | ConvertTo-Json

try {
    $response = Invoke-RestMethod -Method Post `
        -Uri "https://generativelanguage.googleapis.com/v1beta/interactions" `
        -Headers $headers -ContentType "application/json; charset=utf-8" -Body $body
}
catch {
    Write-Host "Request failed: $($_.Exception.Message)"
    if ($_.ErrorDetails.Message) { Write-Host $_.ErrorDetails.Message }
    exit 1
}

# The answer text lives in steps -> model_output -> content -> text
$texts = $response.steps |
    Where-Object { $_.type -eq "model_output" } |
    ForEach-Object { $_.content } |
    Where-Object { $_.type -eq "text" } |
    ForEach-Object { $_.text }
Write-Host ($texts -join "")
