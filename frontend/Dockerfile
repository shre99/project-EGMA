FROM nginx:1.27-alpine

ENV BACKEND_URL=http://egma-backend:8000

COPY application /usr/share/nginx/html
COPY frontend/config.container.js /usr/share/nginx/html/js/config.js
COPY frontend/nginx.conf.template /etc/nginx/templates/default.conf.template

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
