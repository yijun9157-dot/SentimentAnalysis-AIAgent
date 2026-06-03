#!/bin/bash
# 智舆通 一键启动脚本
# 用法: bash start.sh

echo "======================================="
echo "  智舆通 — 一键启动"
echo "======================================="

# 1. Docker 后端
echo ""
echo "[1/3] 启动 Docker 服务..."
cd "$(dirname "$0")"
docker compose up -d postgres redis etcd minio milvus backend 2>&1 | tail -3
echo "  等待服务就绪..."
sleep 8

# 2. 前端
echo ""
echo "[2/3] 启动前端..."
cd frontend
npm install --silent 2>&1 | tail -1
npx vite --host 0.0.0.0 --port 5173 &
FRONTEND_PID=$!
cd ..
sleep 3

# 3. 验证
echo ""
echo "[3/3] 验证..."
curl -s http://localhost:8000/api/v1/health | head -1
echo ""
echo "  后端: http://localhost:8000"
echo "  前端: http://localhost:5173"

echo ""
echo "======================================="
echo "  ✅ 启动完成"
echo "  按 Ctrl+C 停止前端（Docker 继续运行）"
echo "======================================="

wait $FRONTEND_PID
