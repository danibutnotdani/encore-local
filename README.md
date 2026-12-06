# Ayuda de PSI

Asistente de soporte técnico para una plataforma web institucional: PSI, la Plataforma de Servicios Institucionales. Resuelve una lista cerrada de dudas de uso: cuenta pendiente, inicio de sesión, aulas y auditorios, estacionamiento, vehículos, cómputo, mantenimiento, pantallas, licencias de Consejo, estado y cancelación de solicitudes, avisos y código de acceso. Cada respuesta sale de las preguntas frecuentes, las rutas o el código de la plataforma (ver `data/DATASET.md`).

Clasifica la intención de cada mensaje con un modelo entrenado aquí mismo (TF-IDF + regresión logística), sin LLM, sin API externa y sin modelos preentrenados. Mantiene el contexto para entender respuestas cortas como «aula», «sí» o «¿y cómo la cancelo?». Lo que pide datos propios o una acción en la cuenta no lo contesta: lo marca como no atendido.

## Estructura

```
data/        train.csv (450), test.csv (90), DATASET.md
src/         preprocesamiento.py   normalización, stopwords, stemming y el Pipeline TF-IDF
             entrenar.py           GridSearchCV de los dos modelos, elección y umbral (solo con train)
             evaluar.py            métricas finales con test, matrices y conversaciones de ejemplo
             dialogo.py            gestor de diálogo: estado, slots, pregunta pendiente, fallback
             respuestas.json       plantillas de respuesta (3 o más variantes por caso)
             pruebas_conversacionales.py   guiones de prueba funcional
app/         streamlit_app.py, consola.py, servidor.py (HTTP)
models/      se genera al entrenar
notebooks/   chatbot_soporte.ipynb (todo el proceso, ejecutado)
docs/        reporte/reporte.pdf, conversaciones.md, resultados.json, figuras/
tests/       pytest del pipeline, los datos, el diálogo y el servidor
```

## Instalación

Requiere Python 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate          # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

No hace falta descargar nada de NLTK: el stemmer Snowball viene en el paquete y la lista de stopwords está en el código.

## Ejecución

```bash
python -m src.entrenar      # entrena los dos modelos, elige uno y ajusta el umbral (~30 s)
python -m src.evaluar       # evalúa con test una vez; escribe docs/resultados.json, figuras y conversaciones
pytest                      # pruebas automáticas

streamlit run app/streamlit_app.py   # interfaz web en http://localhost:8501
python -m app.consola                # modo consola (/reiniciar, /salir)
python -m app.servidor               # servicio HTTP en el puerto 8000
jupyter notebook notebooks/chatbot_soporte.ipynb
```

Para volver a ejecutar el cuaderno completo sin abrirlo:

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/chatbot_soporte.ipynb
```

## Servicio HTTP

```bash
curl -X POST localhost:8000/mensaje -H 'content-type: application/json' \
     -d '{"conversacionId": "demo", "mensaje": "quiero apartar un lugar"}'
# {"intencion": "reservar_espacio", "confianza": 0.80, "respuesta": "¿Es auditorio o aula?", "atendido": true}
```

`atendido` es `false` cuando el bot no entendió (confianza bajo el umbral) o cuando el mensaje no es una duda de uso de PSI (saludo, despedida, reinicio, fuera de dominio, o un dato propio o una acción). El estado de cada conversación vive en memoria y expira a los 30 minutos sin mensajes. `GET /salud` responde `{"ok": true}`.

Con Docker (el modelo se entrena al construir la imagen):

```bash
docker build -t chatbot-soporte .
docker run -p 8000:8000 chatbot-soporte
```

Variables: `PUERTO` (8000) y `ESCUCHAR` (dirección de escucha, `0.0.0.0`). Los enlaces de las respuestas son rutas relativas de PSI. Como el estado vive en memoria, el servicio debe correr en una sola instancia.

## Resultados

Conjunto de prueba (90 frases, 18 intenciones), sin umbral:

| Modelo | Accuracy | Precision macro | Recall macro | F1 macro | F1 macro (validación cruzada) |
|---|---|---|---|---|---|
| MultinomialNB (α = 0.05) | 0.944 | 0.952 | 0.944 | 0.942 | 0.642 ± 0.034 |
| LogisticRegression (C = 5) | 0.889 | 0.906 | 0.889 | 0.885 | **0.695 ± 0.033** |

Se eligió la regresión logística por su F1 macro en validación cruzada; la elección no usó el conjunto de prueba. En prueba ganó Naive Bayes, y se reporta tal cual: con 5 frases por intención, cada frase vale 1.1 puntos de exactitud. El umbral de «no sé» (0.21) se ajustó con validación cruzada: es el más alto cuyo F1 queda a menos de una desviación estándar del mejor. Con el umbral, el modelo elegido da F1 macro 0.875 en prueba. Detalle en `docs/reporte/reporte.pdf` y en el cuaderno.

## Ejemplos de conversación

Ver `docs/conversaciones.md` (paráfrasis, faltas de ortografía, contexto de varios turnos, diagnóstico de inicio de sesión, saludo con contenido, acciones cedidas, fuera de dominio y reinicio). Un fragmento:

```
Usuario: quiero apartar un lugar
Bot:     Para darte el enlace correcto: ¿auditorio o aula?
Usuario: aula
Bot:     Para Reservación de Aulas, entra a crear la solicitud (/igef/tecnica/computo/aulas/reservar)…
Usuario: ¿y cómo la cancelo?
Bot:     En Reservación de Aulas: Puedes cancelar tu reservación desde «Mis reservaciones» mientras esté pendiente o aprobada…
```
