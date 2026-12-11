FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install --legacy-peer-deps --no-audit --no-fund \
 && npm install ajv@8 --legacy-peer-deps --no-audit --no-fund \
 && npm cache clean --force \
 && rm -rf /tmp/* /root/.npm
COPY . .
EXPOSE 3000
CMD ["npm", "start"]

