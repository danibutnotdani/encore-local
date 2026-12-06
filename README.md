# Chatbot de soporte de red

Asistente conversacional para usuarios de un instituto universitario, acotado a problemas de red y conectividad (wifi, cable, internet lento, IP/DHCP, DNS, impresoras de red). Clasifica la intención de cada mensaje con un modelo entrenado aquí mismo (TF-IDF + regresión logística), sin LLM, sin API externa y sin modelos preentrenados, y mantiene el contexto de la conversación para entender respuestas cortas como «sí», «wifi» o «ya lo hice».

## Estructura

```
data/        train.csv (325), test.csv (65), DATASET.md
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
     -d '{"conversacionId": "demo", "mensaje": "no tengo internet"}'
# {"intencion": "sin_internet", "confianza": 0.9948, "respuesta": "…¿es por wifi o por cable?", "atendido": true}
```

`atendido` es `false` cuando el bot no entendió (confianza bajo el umbral) o cuando el mensaje no es de soporte de red (saludo, despedida, reinicio, fuera de dominio). El estado de cada conversación vive en memoria y expira a los 30 minutos sin mensajes. `GET /salud` responde `{"ok": true}`.

Con Docker (el modelo se entrena al construir la imagen):

```bash
docker build -t chatbot-soporte .
docker run -p 8000:8000 chatbot-soporte
```

Variables: `PUERTO` (8000), `ESCUCHAR` (dirección de escucha, `0.0.0.0`) y la opcional `ENLACE_SOLICITUD` (una URL), que convierte la sugerencia «abre una solicitud de soporte» en un enlace. Como el estado vive en memoria, el servicio debe correr en una sola instancia.

## Resultados

Conjunto de prueba (65 frases, 13 intenciones), sin umbral:

| Modelo | Accuracy | Precision macro | Recall macro | F1 macro | F1 macro (validación cruzada) |
|---|---|---|---|---|---|
| MultinomialNB (α = 0.1) | 0.954 | 0.959 | 0.954 | 0.951 | 0.755 ± 0.050 |
| LogisticRegression (C = 30) | 0.954 | 0.962 | 0.954 | **0.955** | **0.796 ± 0.045** |

Se eligió la regresión logística por su F1 macro en validación cruzada (la elección no usó el conjunto de prueba) y porque sus probabilidades sirven mejor para el umbral de «no sé» (0.29, ajustado también con validación cruzada). Detalle en `docs/reporte/reporte.pdf` y en el cuaderno.

## Ejemplos de conversación

Ver `docs/conversaciones.md` (paráfrasis, faltas de ortografía, contexto de varios turnos, ambigüedad, fuera de dominio y reinicio). Un fragmento:

```
Usuario: no tengo internet
Bot:     Entiendo, te quedaste sin internet. Lo vemos juntos. ¿Te conectas por wifi o por cable?
Usuario: wifi
Bot:     ¿Ves la red del instituto en la lista de redes inalámbricas?
Usuario: sí
Bot:     Si ves la red pero no conecta, prueba esto: 1. Olvida la red… ¿Te aparece algún mensaje de error?
Usuario: dice que la contraseña es incorrecta
Bot:     Por el mensaje «dice que la contraseña es incorrecta», parece un problema de contraseña…
```
