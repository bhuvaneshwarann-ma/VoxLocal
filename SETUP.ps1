$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
# Run once while online on a Windows x64 computer with Python 3.14 and Node.js.
Get-Command py,node,npm.cmd -ErrorAction Stop | Out-Null
py -3.14 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Install 64-bit Python 3.14 with Tk support.' }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }
$env:ONNXRUNTIME_NODE_INSTALL_CUDA='skip'
npm.cmd ci --prefix tools/local-asr --no-audit --no-fund
if ($LASTEXITCODE -ne 0) { throw 'Node dependency installation failed.' }
$model=Join-Path $PSScriptRoot 'models/whisper-small.en'
New-Item -ItemType Directory -Force (Join-Path $model 'onnx') | Out-Null
$revision='fa16a75f5d91e83ecb6a2ccb690f14d91ef00ca4'
foreach ($file in @('config.json','generation_config.json','preprocessor_config.json','tokenizer.json','tokenizer_config.json','special_tokens_map.json','onnx/encoder_model_quantized.onnx','onnx/decoder_model_merged_quantized.onnx')) {
    $destination=Join-Path $model $file
    if (Test-Path -LiteralPath $destination) { continue }
    curl.exe -fLsS --retry 2 -o "$destination.partial" "https://huggingface.co/Xenova/whisper-small.en/resolve/$revision/${file}?download=true"
    if ($LASTEXITCODE -ne 0) { throw "Download failed for $file" }
    Move-Item -LiteralPath "$destination.partial" -Destination $destination
}
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    ollama pull qwen2.5:1.5b
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Grammar model download failed. Disable Automatic grammar until available.' }
} else {
    Write-Warning 'Install Ollama separately for automatic grammar and download qwen2.5:1.5b.'
}
Write-Host 'Setup complete. Double-click Start VoxLocal.cmd.'
