#Frontend image: static pages served by nginx. Build context is the repository root
FROM nginx:alpine

COPY frontEnd /usr/share/nginx/html

EXPOSE 80
