#!/usr/bin/env bash
# Subtitle Workstation - 一键启停 (Linux/Mac)
# ./dev.sh start | stop | restart

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
COMPOSE_FILE="$SCRIPT_DIR/docker-compose.dev.yml"

RED='\033[0;31m'; GREEN='\033[0;32m'; CYAN='\033[0;36m'; NC='\033[0m'

start_all() {
    echo -e "${CYAN}>>> 启动 PostgreSQL${NC}"
    docker-compose -f "$COMPOSE_FILE" up -d db
    until docker-compose -f "$COMPOSE_FILE" exec db pg_isready -U postgres &>/dev/null; do
        sleep 1
    done
    echo -e "${GREEN}PostgreSQL 就绪${NC}"

    echo -e "${CYAN}>>> 启动后端 (热重载)${NC}"
    cd "$SCRIPT_DIR/backend"
    uv run uvicorn app.main:app --host 0.0.0.0 --port 8100 --reload &
    BACKEND_PID=$!
    cd "$SCRIPT_DIR"

    echo -e "${CYAN}>>> 启动前端 (热重载)${NC}"
    cd "$SCRIPT_DIR/frontend"
    yarn dev &
    FRONTEND_PID=$!
    cd "$SCRIPT_DIR"

    echo ""
    echo -e "${GREEN}后端  http://localhost:8100${NC}"
    echo -e "${GREEN}前端  http://localhost:5273${NC}"
    echo -e "${RED}Ctrl+C 停止所有进程${NC}"

    trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo '已停止'; exit" INT TERM
    wait
}

stop_all() {
    echo -e "${CYAN}>>> 停止所有...${NC}"
    pkill -f "uvicorn app.main:app" 2>/dev/null || true
    pkill -f "vite" 2>/dev/null || true
    docker-compose -f "$COMPOSE_FILE" down
    echo -e "${GREEN}已停止${NC}"
}

case "${1:-start}" in
    start)  start_all ;;
    stop)   stop_all ;;
    restart) stop_all; start_all ;;
    *)      echo "用法: $0 start|stop|restart"; exit 1 ;;
esac
