# Encore local como servicio HTTP (app/servidor.py), imagen psi-encore-local. El modelo se entrena
# al construir la imagen, con los mismos datos y semilla, así la imagen no depende de archivos binarios.
FROM python:3.12-slim

WORKDIR /app
COPY requirements-servidor.txt .
RUN pip install --no-cache-dir -r requirements-servidor.txt

COPY data data
COPY src src
COPY app/__init__.py app/servidor.py app/
RUN python -m src.entrenar

# Sin privilegios: el servicio solo lee el modelo.
RUN useradd --no-create-home encore
USER encore

ENV PUERTO=8000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/salud')"
CMD ["python", "-m", "app.servidor"]
