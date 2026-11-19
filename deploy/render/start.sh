#!/bin/sh
set -e

export PORT="${PORT:-8000}"
export API_PORT=8000

ln -sf /dev/stdout /var/log/nginx/access.log
ln -sf /dev/stderr /var/log/nginx/error.log

envsubst '${PORT}' < /app/nginx.conf.template > /etc/nginx/conf.d/default.conf
nginx -g 'daemon off;' &

exec sh /app/entrypoint.sh
