# syntax=docker/dockerfile:1

# ---- Build stage: compile the Vite bundle ----
FROM node:20-alpine AS build
WORKDIR /app

# Vite inlines env vars at build time, so the API base URL must be known here.
# Override with --build-arg VITE_API_BASE_URL=... (see docker-compose.yml).
ARG VITE_API_BASE_URL=http://localhost:8000
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

# ---- Serve stage: static files behind nginx ----
FROM nginx:alpine AS serve
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

# Probe over IPv4 explicitly: in the container `localhost` resolves to IPv6
# (::1) first, but nginx listens on IPv4, so `localhost` would be refused.
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1/ >/dev/null 2>&1 || exit 1

CMD ["nginx", "-g", "daemon off;"]
