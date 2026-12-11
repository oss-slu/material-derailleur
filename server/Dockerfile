FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
COPY prisma ./prisma/
RUN npm install --no-audit --no-fund \
 && npx prisma generate \
 && npm cache clean --force \
 && rm -rf /tmp/* /root/.npm
COPY . .
EXPOSE 5050
CMD ["npm", "run", "dev:docker"]
