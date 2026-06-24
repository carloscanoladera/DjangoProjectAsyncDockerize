FROM python:3.12-slim

# Evita que Python escriba archivos .pyc en el disco del contenedor
ENV PYTHONDONTWRITEBYTECODE=1
# Fuerza la salida directa de logs a la terminal en tiempo real sin búfer
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Instala dependencias binarias necesarias para compilar controladores PostgreSQL
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    gcc \
    libpq-dev \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/static /app/media

EXPOSE 8000

# 🌟 SINCRO: Gunicorn supervisando a 4 workers asíncronos de Uvicorn en DjangoProjectAsync
CMD ["gunicorn", "DjangoProjectAsync.asgi:application", "--bind", "0.0.0.0:8000", "--workers", "4", "-k", "uvicorn.workers.UvicornWorker", "--timeout", "300", "--access-logfile", "-"]
