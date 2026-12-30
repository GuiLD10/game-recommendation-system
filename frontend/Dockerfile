FROM node:22-slim AS build
WORKDIR /code
COPY package*.json ./
RUN npm ci
COPY . .
# O redirecionamento de /api é gravado durante o build.
ARG API_URL=http://api:8000
ENV API_URL=$API_URL
RUN npm run build

FROM node:22-slim
WORKDIR /code
# As páginas leem a API_URL durante a execução: precisa ser a mesma do build.
ARG API_URL=http://api:8000
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000 API_URL=$API_URL
# Se um dia existir a pasta public/, copie-a aqui também.
COPY --from=build --chown=node:node /code/.next/standalone ./
COPY --from=build --chown=node:node /code/.next/static ./.next/static
USER node
CMD ["node", "server.js"]
