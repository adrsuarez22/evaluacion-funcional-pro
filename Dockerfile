# Imagen de la app para Azure Container Apps (la arma y publica .github/workflows/publicar_azure.yml en cada push a main).
# Las claves no van en la imagen: Container Apps las pasa como variables de entorno (las lee secreto() en app.py).
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=America/Argentina/Buenos_Aires
# Hora argentina: «hoy» en las fechas (si no, después de las 21 h quedaba el día siguiente, el servidor está en UTC)
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY despliegue/icono_iphone.py /tmp/icono_iphone.py
RUN python /tmp/icono_iphone.py && rm /tmp/icono_iphone.py
COPY . .
EXPOSE 80
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.port", "80", "--server.address", "0.0.0.0", \
     "--server.headless", "true", "--server.enableStaticServing", "true", "--browser.gatherUsageStats", "false", "--client.toolbarMode", "minimal"]
