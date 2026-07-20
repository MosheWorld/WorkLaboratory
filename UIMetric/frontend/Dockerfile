FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY index.html vite.config.js ./
COPY src ./src
ARG VITE_UMAMI_WEBSITE_ID
ARG VITE_POSTHOG_PROJECT_KEY
RUN npm run build

FROM nginx:alpine
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
COPY nginx/umami.conf /etc/nginx/analytics/umami.conf
COPY --from=build /app/dist /usr/share/nginx/html
