FROM node:22-alpine AS build
WORKDIR /src
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY --from=build /src/dist frontend/dist
RUN mkdir /data && chown 10001 /data
USER 10001
ENV TRACKER_DB=/data/tracker.db
EXPOSE 8000
CMD ["uvicorn","app:create_app","--factory","--host","0.0.0.0","--port","8000"]
