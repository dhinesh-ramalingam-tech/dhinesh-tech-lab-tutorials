# Call the Groq API directly from Windows PowerShell.
# Needs: setx GROQ_API_KEY "your_key"   (then open a NEW terminal)
$ErrorActionPreference = "Stop"

if (-not $env:GROQ_API_KEY) {
    Write-Host "GROQ_API_KEY is not set. See README.md, step 2."
    exit 1
}

$headers = @{ "Authorization" = "Bearer $($env:GROQ_API_KEY)" }
$body = @{
    model    = "llama-3.3-70b-versatile"
    messages = @(@{ role = "user"; content = "Explain AI in one line" })
} | ConvertTo-Json -Depth 5

try {
    $response = Invoke-RestMethod -Method Post `
        -Uri "https://api.groq.com/openai/v1/chat/completions" `
        -Headers $headers -ContentType "application/json; charset=utf-8" -Body $body
}
catch {
    Write-Host "Request failed: $($_.Exception.Message)"
    if ($_.ErrorDetails.Message) { Write-Host $_.ErrorDetails.Message }
    exit 1
}

# The answer is in choices[0].message.content (OpenAI-compatible format)
Write-Host $response.choices[0].message.content
