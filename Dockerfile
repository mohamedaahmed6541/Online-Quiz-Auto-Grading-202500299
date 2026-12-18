FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src

ENV FLASK_HOST=0.0.0.0
ENV FLASK_PORT=5000
ENV APP_CONFIG=production

EXPOSE 5000

CMD ["python", "src/app.py"]