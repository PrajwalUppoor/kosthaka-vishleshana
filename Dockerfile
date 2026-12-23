FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# The full image has the compiler that pyswisseph needs
FROM python:3.14 AS packages
COPY server/requirements.txt .
RUN pip install --no-cache-dir --prefix=/packages -r requirements.txt

FROM python:3.14-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY --from=packages /packages /usr/local
WORKDIR /app/server
COPY server/jyotish ./jyotish
COPY --from=web /web/dist /app/web/dist
CMD ["python", "-m", "jyotish"]
