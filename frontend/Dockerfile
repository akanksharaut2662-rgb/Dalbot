<<<<<<< HEAD
FROM node:20
=======
FROM node:20-alpine
>>>>>>> 8-navigation-for-pages-dal-online

WORKDIR /app

# Copy ONLY package.json - no lockfile
COPY package.json ./

RUN npm install

COPY . .

RUN npm run build

EXPOSE 3000
CMD ["npm", "start"]
