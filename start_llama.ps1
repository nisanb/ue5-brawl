[CmdletBinding()]
param(
    [string]$Model = "deepreinforce-ai/Ornith-1.0-35B-GGUF:Q4_K_M",
    [string]$Alias = "ornith-35b",
    [string]$Template = "C:\Models\Ornith\chat_template.jinja",
    [int]$Port = 8080,
    [int]$ContextSize = 65536
)

$ErrorActionPreference = "Stop"

$server = Get-Command "llama-server.exe" -ErrorAction SilentlyContinue

if (-not $server) {
    $server = Get-Command "llama-server" -ErrorAction SilentlyContinue
}

if (-not $server) {
    throw "llama-server was not found in PATH. Install a llama.cpp build or add its folder to PATH."
}

if (-not (Test-Path -LiteralPath $Template -PathType Leaf)) {
    throw "Chat template not found: $Template`nCreate or download the patched Ornith chat_template.jinja first."
}

$existing = Get-NetTCPConnection `
    -LocalPort $Port `
    -State Listen `
    -ErrorAction SilentlyContinue

if ($existing) {
    throw "Port $Port is already in use by PID $($existing.OwningProcess). Stop that process or choose another port."
}

Write-Host "Starting llama-server..." -ForegroundColor Cyan
Write-Host "Model:    $Model"
Write-Host "Alias:    $Alias"
Write-Host "Endpoint: http://127.0.0.1:$Port"
Write-Host "Context:  $ContextSize"
Write-Host "Template: $Template"
Write-Host ""

$arguments = @(
    "-hf", $Model,
    "--alias", $Alias,
    "--host", "127.0.0.1",
    "--port", "$Port",
    "--ctx-size", "$ContextSize",
    "--parallel", "1",
    "--n-gpu-layers", "999",
    "--flash-attn", "on",
    "--jinja",
    "--chat-template-file", $Template,
    "--temp", "0.6",
    "--top-p", "0.95",
    "--top-k", "20",
    "--device", "Vulkan0"
)

& $server.Source @arguments

if ($LASTEXITCODE -ne 0) {
    throw "llama-server exited with code $LASTEXITCODE."
}