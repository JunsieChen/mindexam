FROM node:22-alpine AS build

ARG NPM_REGISTRY=https://registry.npmmirror.com
ARG VITE_STUDENT_BASE=http://localhost:8081
ENV VITE_STUDENT_BASE=$VITE_STUDENT_BASE

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --registry="$NPM_REGISTRY"
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
