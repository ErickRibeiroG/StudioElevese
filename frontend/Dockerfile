# Só para desenvolvimento (docker compose). Em produção o site é estático,
# servido pelo Cloudflare Pages, e não usa container.
FROM node:24-slim

WORKDIR /app

# As dependências são instaladas na imagem (versões Linux dos pacotes).
# O código-fonte chega pelo volume montado no docker-compose.yml.
COPY package.json package-lock.json ./
RUN npm ci

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
