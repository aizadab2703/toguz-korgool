# Hugging Face Spaces (Docker): FastAPI AI server + web app on port 7860
FROM node:20-slim AS web
WORKDIR /src/app
COPY app/package*.json ./
RUN npm install
COPY app/ ./
RUN npx expo export --platform web --output-dir /web

FROM python:3.11-slim
WORKDIR /srv
COPY api/requirements.txt api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt
COPY engine/ engine/
COPY api/ api/
COPY --from=web /web /srv/web
ENV WEB_DIR=/srv/web
EXPOSE 7860
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "7860"]
