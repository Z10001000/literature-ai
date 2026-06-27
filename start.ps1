# LiteratureTracker 启动脚本 (PowerShell)
Write-Host "`n" -NoNewline
Write-Host "LiteratureTracker 启动中..." -ForegroundColor Cyan
Write-Host "  -> 安装后端依赖..." -ForegroundColor Gray
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $scriptDir "backend"
Set-Location -Path $backendDir
pip install -q -r requirements.txt 2>$null
Write-Host "  -> 启动后端服务 (端口 8000)..." -ForegroundColor Gray
$backend = Start-Process -NoNewWindow -PassThru -FilePath "uvicorn" -ArgumentList "app.main:app --host 0.0.0.0 --port 8000 --reload"
Start-Sleep -Seconds 3
Write-Host ""
Write-Host "启动完成！" -ForegroundColor Green
Write-Host "  前端: http://localhost:8000" -ForegroundColor Cyan
Write-Host "  API文档: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "按 Ctrl+C 停止服务" -ForegroundColor Yellow
try { while ($true) { Start-Sleep -Seconds 1 } }
finally { if (-not $backend.HasExited) { $backend.Kill() } }
