FROM node:22-alpine AS admin-build

ARG NPM_REGISTRY=https://registry.npmjs.org

WORKDIR /src/admin
COPY frontend-admin/package.json frontend-admin/package-lock.json ./
RUN npm ci --registry="$NPM_REGISTRY"
COPY frontend-admin/ ./
RUN npm run build

FROM node:22-alpine AS student-build

ARG NPM_REGISTRY=https://registry.npmjs.org
ENV VITE_BASE_PATH=/student/

WORKDIR /src/student
COPY frontend-candidate/package.json frontend-candidate/package-lock.json ./
RUN npm ci --registry="$NPM_REGISTRY"
COPY frontend-candidate/ ./
RUN npm run build

FROM python:3.12-slim

ARG PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple

ENV TZ=Asia/Shanghai \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx gettext-base ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -i "$PIP_INDEX_URL" -r requirements.txt

COPY backend/ ./
COPY deploy/render/start.sh ./render-start.sh
COPY deploy/render/nginx.conf.template ./nginx.conf.template
RUN chmod +x ./render-start.sh ./entrypoint.sh && mkdir -p /app/html /data/uploads/questions

COPY --from=admin-build /src/admin/dist/ /app/html/
COPY --from=student-build /src/student/dist/ /app/html/student/

EXPOSE 8000

CMD ["./render-start.sh"]
