# Subtitle Workstation - 项目初始化脚本
# 执行: ./init.ps1

$ErrorActionPreference = "Stop"

Write-Host "===== 初始化后端 (uv) =====" -ForegroundColor Cyan
Push-Location backend
try {
    uv lock
    Write-Host "后端依赖安装完成" -ForegroundColor Green
} finally {
    Pop-Location
}

Write-Host "===== 初始化前端 (yarn) =====" -ForegroundColor Cyan
Push-Location frontend
try {
    yarn install
    Write-Host "前端依赖安装完成" -ForegroundColor Green
} finally {
    Pop-Location
}

Write-Host "===== 初始化完成 =====" -ForegroundColor Cyan
Write-Host "运行 docker-compose up --build 启动项目" -ForegroundColor Yellow
