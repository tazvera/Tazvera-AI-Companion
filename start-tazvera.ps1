# Tazvera: start the model and the app, then open the browser.
Set-Location $PSScriptRoot
$model = "gemma3:1b"
function Say($text) {
  Add-Type -AssemblyName System.Windows.Forms
  [void][System.Windows.Forms.MessageBox]::Show($text, "Tazvera AI")
}
function Tags {
  try { Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 3 } catch { $null }
}

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
  Say "Ollama नहीं मिला। ollama.com/download से Ollama लगाइए, फिर दोबारा चालू कीजिए।"; exit
}
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  Say "Python नहीं मिला। इस संदेश की फ़ोटो भेजिए।"; exit
}
if (-not (Tags)) {
  Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden
  Start-Sleep -Seconds 6
}
$tags = Tags
if (-not $tags) { Say "Ollama चालू नहीं हुआ। कंप्यूटर Restart करके फिर कोशिश कीजिए।"; exit }
if (@($tags.models.name) -notcontains $model) {
  Write-Host "Model download ho raha hai. Internet chalu rakhiye..."
  ollama pull $model
  if ($LASTEXITCODE -ne 0) { Say "मॉडल डाउनलोड नहीं हुआ। इंटरनेट जाँचकर दोबारा चालू कीजिए।"; exit }
}

$env:AI_PROVIDER = "local"
$env:AI_MODEL = $model

# Open the browser once the app answers, without blocking the app itself.
Start-Job {
  for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 2
    try {
      Invoke-WebRequest "http://127.0.0.1:8000/ui" -UseBasicParsing -TimeoutSec 3 | Out-Null
      Start-Process "http://127.0.0.1:8000/ui"; return
    } catch { }
  }
} | Out-Null

Write-Host "Tazvera chalu ho raha hai. Yeh khidki band mat kijiye."
python -m uvicorn main:app --port 8000
if ($LASTEXITCODE -ne 0) { Say "ऐप चालू नहीं हुआ। काली खिड़की की फ़ोटो भेजिए।" }
