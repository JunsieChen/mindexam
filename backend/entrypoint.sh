#!/bin/sh
set -e

echo "[entrypoint] 等待 MySQL 与 Redis 就绪 ..."
python - <<'PY'
import os
import sys
import time

import pymysql
import redis
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])

for i in range(60):
    try:
        pymysql.connect(
            host=url.host,
            port=url.port or 3306,
            user=url.username,
            password=url.password,
            database=url.database,
            connect_timeout=3,
        ).close()
        print("[entrypoint] MySQL 就绪")
        break
    except Exception as exc:
        print(f"[entrypoint] MySQL 未就绪({i + 1}/60): {exc}")
        time.sleep(3)
else:
    print("[entrypoint] MySQL 连接超时", file=sys.stderr)
    sys.exit(1)

for i in range(20):
    try:
        redis.Redis.from_url(os.environ["REDIS_URL"], socket_connect_timeout=2).ping()
        print("[entrypoint] Redis 就绪")
        break
    except Exception as exc:
        print(f"[entrypoint] Redis 未就绪({i + 1}/20): {exc}")
        time.sleep(2)
else:
    print("[entrypoint] Redis 连接超时", file=sys.stderr)
    sys.exit(1)
PY

if [ "${SEED_ON_START:-1}" = "1" ]; then
    echo "[entrypoint] 初始化/校验种子数据 ..."
    python -m app.seed
fi

echo "[entrypoint] 启动 API 服务 ..."
exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${API_PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-2}" \
    --proxy-headers \
    --forwarded-allow-ips="*"
