#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

ADMIN_PORT="${ADMIN_PORT:-8080}"
CANDIDATE_PORT="${CANDIDATE_PORT:-8081}"

compose() {
  if docker compose version >/dev/null 2>&1; then
    docker compose "$@"
  else
    docker-compose "$@"
  fi
}

env_value() {
  local value
  value=$(grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- || true)
  echo "${value:-$2}"
}

detect_ip() {
  local ip=""
  if command -v ip >/dev/null 2>&1; then
    ip=$(ip route get 1.1.1.1 2>/dev/null | awk '{for(i=1;i<=NF;i++) if($i=="src"){print $(i+1); exit}}' || true)
  fi
  if [ -z "$ip" ] && command -v ipconfig >/dev/null 2>&1; then
    ip=$(ipconfig getifaddr en0 2>/dev/null || true)
  fi
  if [ -z "$ip" ]; then
    ip="localhost"
  fi
  echo "$ip"
}

ensure_env() {
  if [ -f .env ]; then
    return
  fi
  local ip db_password
  ip=$(detect_ip)
  db_password=$(od -An -N9 -tx1 /dev/urandom | tr -d ' \n')
  cat > .env <<EOF
# 由 deploy.sh 自动生成，可按需修改后重新执行 ./deploy.sh up
MYSQL_ROOT_PASSWORD=${db_password}
MYSQL_DATABASE=mindexam
MYSQL_PORT=3306
ADMIN_PORT=${ADMIN_PORT}
CANDIDATE_PORT=${CANDIDATE_PORT}
STUDENT_BASE=http://${ip}:${CANDIDATE_PORT}
CORS_ORIGINS=*
SESSION_DAYS=7
SEED_ON_START=1
EOF
  echo "已生成 .env（数据库密码为随机值，请妥善保管）"
}

require_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    echo "未检测到 docker，请先安装 Docker（https://docs.docker.com/engine/install/）"
    exit 1
  fi
  if ! docker info >/dev/null 2>&1; then
    echo "Docker 未运行或当前用户无权限，请启动 Docker 后将用户加入 docker 组"
    exit 1
  fi
}

wait_ready() {
  printf '等待服务就绪'
  for _ in $(seq 1 90); do
    if curl -fsS -m 2 "http://127.0.0.1:${ADMIN_PORT}/api/health" >/dev/null 2>&1; then
      echo " 就绪"
      return 0
    fi
    printf '.'
    sleep 2
  done
  echo
  echo "健康检查超时，请执行 ./deploy.sh logs backend 查看日志"
  return 1
}

print_urls() {
  local host
  host=$(env_value STUDENT_BASE "")
  if [ -z "$host" ]; then
    host="http://$(detect_ip):${CANDIDATE_PORT}"
  fi
  host=$(echo "$host" | sed -E 's#^https?://##; s#:[0-9]+$##')
  echo
  echo "平台端（PC）:   http://${host}:${ADMIN_PORT}"
  echo "考生端（H5）:   http://${host}:${CANDIDATE_PORT}"
  echo "初始账号:       admin / 12345678"
  echo "考生演示手机号: 13800138000（验证码由登录页获取并回显）"
  echo
  echo "常用命令: ./deploy.sh logs | ps | down | reset"
}

case "${1:-up}" in
  up)
    require_docker
    ensure_env
    ADMIN_PORT=$(env_value ADMIN_PORT "$ADMIN_PORT")
    CANDIDATE_PORT=$(env_value CANDIDATE_PORT "$CANDIDATE_PORT")
    echo "开始构建并启动全部服务（首次构建需要下载依赖，耗时较长）..."
    compose up -d --build
    wait_ready && print_urls
    ;;
  down)
    require_docker
    compose down
    ;;
  restart)
    require_docker
    shift || true
    compose restart "$@"
    ;;
  logs)
    require_docker
    shift || true
    compose logs -f --tail=200 "$@"
    ;;
  ps)
    require_docker
    compose ps
    ;;
  reset)
    require_docker
    read -r -p "将删除 MySQL / Redis / 上传文件全部数据，输入 yes 确认: " answer
    if [ "$answer" != "yes" ]; then
      echo "已取消"
      exit 1
    fi
    compose down -v
    echo "数据已清空，重新执行 ./deploy.sh 可初始化全新环境"
    ;;
  *)
    echo "用法: ./deploy.sh [up|down|restart|logs|ps|reset]"
    exit 1
    ;;
esac
