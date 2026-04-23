# Build stage
FROM node:20-alpine AS build-stage

WORKDIR /app

COPY package*.json ./

RUN npm install

COPY . .

RUN npm run build

# Production stage
FROM nginx:stable-alpine AS production-stage

RUN apk update \
    && modules="$(apk info -q | grep '^nginx-module-' || true)" \
    && if [ -n "$modules" ]; then apk del --no-network $modules; fi \
    && apk upgrade --no-cache

COPY --from=build-stage /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
