#!/usr/bin/env bash
# Subtitle Workstation - 项目初始化脚本
# 执行: chmod +x init.sh && ./init.sh

set -e

echo -e "\033[36m===== 初始化后端 (uv) =====\033[0m"
cd backend
uv lock
echo -e "\033[32m后端依赖安装完成\033[0m"
cd ..

echo -e "\033[36m===== 初始化前端 (yarn) =====\033[0m"
cd frontend
yarn install
echo -e "\033[32m前端依赖安装完成\033[0m"
cd ..

echo -e "\033[36m===== 初始化完成 =====\033[0m"
echo -e "\033[33m运行 docker-compose up --build 启动项目\033[0m"
