# Subtitle Workstation - 一键启停 (Windows PowerShell)
# 用法: ./dev.ps1          (启动)
#       ./dev.ps1 -Stop    (停止)
#       ./dev.ps1 -Restart (重启)

param([switch]$Stop, [switch]$Restart)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ComposeFile = Join-Path $Root "docker-compose.dev.yml"
$PidFile = Join-Path $Root ".dev-pids.txt"

if ($Stop -or $Restart) {
    Write-Host ">>> 停止所有进程..." -ForegroundColor Cyan
    if (Test-Path $PidFile) {
        Get-Content $PidFile | ForEach-Object {
            $id = $_.Trim()
            if ($id) { taskkill /PID $id /T /F 2>$null; Write-Host "  已终止 PID $id" -ForegroundColor DarkGray }
        }
        Remove-Item $PidFile
    }
    docker-compose -f $ComposeFile down 2>$null
    Write-Host "已停止" -ForegroundColor Green
    if ($Restart) { Start-Sleep 2 }
}

if (-not $Stop) {
    Write-Host ">>> 启动 PostgreSQL" -ForegroundColor Cyan
    docker-compose -f $ComposeFile up -d db
    Write-Host "等待数据库就绪..." -ForegroundColor DarkGray
    do {
        $healthy = docker-compose -f $ComposeFile exec -T db pg_isready -U postgres 2>$null
        if ($LASTEXITCODE -ne 0) { Start-Sleep 1 }
    } while ($LASTEXITCODE -ne 0)
    Write-Host "PostgreSQL 就绪" -ForegroundColor Green

    $Pids = @()

    Write-Host ">>> 启动后端 (热重载)" -ForegroundColor Cyan
    $BackendDir = Join-Path $Root "backend"
    $be = Start-Process -FilePath "cmd.exe" -ArgumentList "/c uv run uvicorn app.main:app --host 0.0.0.0 --port 8100 --reload" -WorkingDirectory $BackendDir -PassThru -NoNewWindow
    $Pids += $be.Id

    Write-Host ">>> 启动前端 (热重载)" -ForegroundColor Cyan
    $FrontendDir = Join-Path $Root "frontend"
    $fe = Start-Process -FilePath "cmd.exe" -ArgumentList "/c yarn dev" -WorkingDirectory $FrontendDir -PassThru -NoNewWindow
    $Pids += $fe.Id

    $Pids | Out-File $PidFile

    Write-Host ""
    Write-Host "后端  http://localhost:8100" -ForegroundColor Green
    Write-Host "前端  http://localhost:5273" -ForegroundColor Green
    Write-Host "按 Ctrl+C 停止所有服务" -ForegroundColor Red
    Write-Host ""

    try {
        while ($true) { Start-Sleep 1 }
    } finally {
        Write-Host ">>> 正在清理..." -ForegroundColor Cyan
        $Pids | ForEach-Object { taskkill /PID $_ /T /F 2>$null }
        docker-compose -f $ComposeFile down 2>$null
        Remove-Item $PidFile -ErrorAction SilentlyContinue
        Write-Host "已停止" -ForegroundColor Green
    }
}
