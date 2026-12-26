<#
.SYNOPSIS
  Start the Local_AI dual-expert Web workbench on the GPU host WSL2 (127.0.0.1:8788)
  in the FOREGROUND of the SSH tunnel session so WSL2 NEVER idle-sleeps while open!
  Press Ctrl+C or close this window to cleanly stop the workbench and free RAM.
#>
param(
  [string]$GpuHost = ""
)
$ErrorActionPreference = "Stop"

# Resolve SSH alias from -GpuHost, env LOCAL_AI_GPU_ALIAS, or repo-root .env.local
if (-not $GpuHost -and $env:LOCAL_AI_GPU_ALIAS) { $GpuHost = $env:LOCAL_AI_GPU_ALIAS }
$envFile = Join-Path (Split-Path $PSScriptRoot -Parent) ".env.local"
if (-not $GpuHost -and (Test-Path $envFile)) {
  Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*LOCAL_AI_GPU_ALIAS\s*=\s*(.+?)\s*$') { $GpuHost = $matches[1].Trim('"').Trim("'") }
  }
}
if (-not $GpuHost) { $GpuHost = "gpu-host" }

Write-Host "=========================================================="
Write-Host " Local_AI 双专家工作台 (保持本窗口打开，关闭即停止服务)"
Write-Host " 浏览器地址: http://127.0.0.1:8788"
Write-Host "=========================================================="

$remote = @'
set -euo pipefail
sudo systemctl start ollama
# Stop any stale background instance cleanly
for pid in $(ps -ef | awk '/workbench_server\.py/ && !/awk/ {print $2}'); do
  kill "$pid" 2>/dev/null || true
done
sleep 1
exec "$HOME/local_ai/.venv/bin/python" "$HOME/local_ai/app/workbench_server.py" --host 127.0.0.1 --port 8788
'@
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($remote.Replace("`r", "")))

# Open browser after a short delay while WSL2 loads BGE (~6-10s)
Start-Job -ScriptBlock { Start-Sleep -Seconds 8; Start-Process "http://127.0.0.1:8788" } | Out-Null

# Foreground SSH session holds BOTH the 8788 tunnel AND the WSL2 process alive!
ssh -L 127.0.0.1:8788:127.0.0.1:8788 -o BatchMode=yes -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 $GpuHost "wsl -d Ubuntu -- bash -c 'echo $b64 | base64 -d | bash'"
