# Stage: Frontend
FROM node:18-alpine AS frontend

WORKDIR /app

COPY package.json package-lock.json ./

# Delete the Windows-generated lockfile so npm resolves Linux binaries fresh
RUN rm -f package-lock.json && npm install

COPY . .

RUN npm run build

EXPOSE 3000
CMD ["npm", "start"]
