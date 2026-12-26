FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 --create-home choosable
COPY . .
RUN mkdir -p /data && chown -R choosable /data
USER choosable
ENV CHOOSABLE_DB=/data/choosable.db
EXPOSE 8000
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
