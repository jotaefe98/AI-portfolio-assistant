# Build stage: install locked dependencies and produce the static build.
FROM node:26-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Runtime stage: static files served by nginx as a non-root user.
FROM nginxinc/nginx-unprivileged:1.31-alpine
ENV NGINX_ENVSUBST_FILTER=^(API_BASE_URL|DEV_LOGIN)$
# Local development turns this on in compose; every other environment keeps it off.
ENV DEV_LOGIN=false
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
