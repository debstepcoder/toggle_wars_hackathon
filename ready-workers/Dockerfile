FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY core.py app.py worker.py example.csv ./
COPY templates templates
COPY static static
CMD ["flask","--app","app:create_app","run","--port=8080","--host=0.0.0.0"]
