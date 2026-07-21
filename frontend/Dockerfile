# 前端 Dockerfile — 多阶段构建
# Stage 1: node — 安装依赖 + Vite build
# Stage 2: nginx — serve 静态文件 + API 反向代理

FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
# 复制构建产物
COPY --from=build /app/dist /usr/share/nginx/html
# 复制 Nginx 配置
COPY docker/nginx/nginx.prod.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
