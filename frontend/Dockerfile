FROM node:22-alpine AS build
WORKDIR /app
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
ENV BACKEND_URL=http://api:8000
RUN npm run build
FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production
ENV BACKEND_URL=http://api:8000
COPY --from=build /app ./
EXPOSE 3000
CMD ["npm","start"]
