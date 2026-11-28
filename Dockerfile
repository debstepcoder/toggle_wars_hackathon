FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py cases.json ./
COPY templates templates
COPY static static
CMD ["flask","--app","app:create_app","run","--host=0.0.0.0","--port=8080"]
