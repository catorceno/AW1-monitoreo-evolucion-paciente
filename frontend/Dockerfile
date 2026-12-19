# Etapa 1: construir los archivos estáticos con Vite
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
ARG VITE_DJANGO_URL
ARG VITE_FLASK_URL
ENV VITE_DJANGO_URL=$VITE_DJANGO_URL \
    VITE_FLASK_URL=$VITE_FLASK_URL
RUN npm run build

# Etapa 2: servir dist/ con Nginx (solo archivos estáticos)
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
