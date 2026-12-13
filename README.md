# Encore: el asistente de PSI con un clasificador de intenciones

Encore es el asistente de PSI, la Plataforma de Servicios Institucionales. Este proyecto es su parte local: un asistente de soporte técnico (opción B de la tarea) que resuelve una lista cerrada de dudas de uso de la plataforma sin modelo de lenguaje: cuenta pendiente, inicio de sesión, aulas y auditorios, estacionamiento, vehículos, cómputo, mantenimiento, pantallas, licencias de Consejo, estado y cancelación de solicitudes, avisos y código de acceso. Cada respuesta sale de las preguntas frecuentes, las rutas o el código de la plataforma (ver `data/DATASET.md`).

Antes, Encore era solo un agente en AWS Lambda que llamaba a Claude Haiku 4.5 en Amazon Bedrock en cada mensaje: unos 6,600 tokens de entrada y 3.6 s por mensaje, aun para preguntas de respuesta fija. Este clasificador es la capa que le faltaba: resuelve lo rutinario en menos de un milisegundo y solo cede al agente lo que lo necesita (detalle en el reporte).

Clasifica la intención de cada mensaje con un modelo entrenado aquí mismo (TF-IDF + regresión logística), sin LLM, sin API externa y sin modelos preentrenados. Mantiene el contexto para entender respuestas cortas como «aula», «sí» o «¿y cómo la cancelo?».

También reconoce ocho acciones que la plataforma hace por su cuenta (reservar un aula o un auditorio; levantar una solicitud de cómputo, de mantenimiento o de sticker; abrir una página; ver las propias solicitudes; marcar los avisos). Para cada una dice qué herramienta de PSI la hace y pide los datos que faltan, uno por turno. Una acción solo se toma con confianza ≥ el umbral de acción; por debajo, o si el mensaje pide varias cosas, se cede al agente completo de Encore. Lo demás que pide datos propios o una acción en la cuenta no lo contesta: lo marca como no atendido.

## Estructura

```
data/        train.csv (1,196), test.csv (130), uso*.csv (once bancos de uso), DATASET.md
src/         preprocesamiento.py   normalización, stopwords, stemming y el Pipeline TF-IDF
             entrenar.py           GridSearchCV de los dos modelos, elección y umbrales (solo con train)
             evaluar.py            métricas finales con test, matrices y conversaciones de ejemplo
             dialogo.py            la clase Encore: estado, slots, pregunta pendiente, acciones, fallback
             respuestas.json       plantillas de respuesta (3 o más variantes por caso)
             pruebas_conversacionales.py   guiones de prueba funcional
app/         streamlit_app.py, consola.py, servidor.py (HTTP)
models/      los dos modelos ya entrenados y config.json (umbrales); src.entrenar los vuelve a generar idénticos
notebooks/   encore_local.ipynb (todo el proceso, ejecutado)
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
python -m src.entrenar      # entrena los dos modelos, elige uno y ajusta los dos umbrales (~1 min)
python -m src.evaluar       # evalúa con test una vez; escribe docs/resultados.json, figuras y conversaciones
pytest                      # pruebas automáticas

streamlit run app/streamlit_app.py   # interfaz web en http://localhost:8501
python -m app.consola                # modo consola (/reiniciar, /salir)
python -m app.servidor               # servicio HTTP en el puerto 8000
jupyter notebook notebooks/encore_local.ipynb
```

Para volver a ejecutar el cuaderno completo sin abrirlo:

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/encore_local.ipynb
```

## Servicio HTTP

```bash
curl -X POST localhost:8000/mensaje -H 'content-type: application/json' \
     -d '{"conversacionId": "demo", "mensaje": "quiero apartar un lugar"}'
# {"intencion": "reservar_espacio", "confianza": 0.98, "respuesta": "¿Quiere un auditorio o un aula?", "atendido": true, "varias": false}
```

`atendido` es `false` cuando no entendió (confianza bajo el umbral) o cuando el mensaje no es una duda de uso de PSI (saludo, despedida, reinicio, fuera de dominio, un dato propio o una acción). Una intención `accion_*` dice qué herramienta de PSI tomar; llega solo con confianza ≥ el umbral de acción (por debajo llega como `accion_o_dato_propio`). `varias` es `true` si el mensaje pide más de una cosa. El servicio no guarda los datos de una acción entre mensajes: los lleva quien llama. El estado de cada conversación vive en memoria y expira a los 30 minutos sin mensajes. `GET /salud` responde `{"ok": true}`.

Con Docker (el modelo se entrena al construir la imagen):

```bash
docker build -t psi-encore-local .
docker run -p 8000:8000 psi-encore-local
```

Variables: `PUERTO` (8000) y `ESCUCHAR` (dirección de escucha, `0.0.0.0`). Los enlaces de las respuestas son rutas relativas de PSI. Como el estado vive en memoria, el servicio debe correr en una sola instancia.

## Despliegue en el stack de PSI

En Docker Swarm corre como el servicio `encore-local` del stack `psi`, es decir `psi_encore-local`. PSI lo usa si tiene `ENCORE_LOCAL_URL` con la URL completa de `POST /mensaje`; sin ella, todo lo atiende el agente completo de Encore.

1. Construir la imagen en cada máquina donde pueda correr (o subirla al registro del stack):

   ```bash
   docker build -t psi-encore-local:<versión> .
   ```

2. Agregar el servicio al `compose.yaml` del stack, con una sola réplica (el estado vive en memoria) y en la misma red del anfitrión que la web, escuchando solo en la IP interna:

   ```yaml
   encore-local:
       image: psi-encore-local:<versión>
       networks: [anfitrion]
       environment:
           PUERTO: "8000"
           ESCUCHAR: "<IP interna de la máquina>"
       deploy:
           replicas: 1
           placement: { constraints: [node.labels.psi.worker == true] }
   ```

3. En el `.env.local` de PSI: `ENCORE_LOCAL_URL=http://<IP interna de esa máquina>:8000/mensaje`, y desplegar el stack como siempre (`docker stack deploy -c compose.yaml … psi`).

4. Revisar: `docker service ps psi_encore-local` y `curl http://<IP interna>:8000/salud`.

## Resultados

Conjunto de prueba (130 frases, 26 intenciones), sin umbral:

| Modelo | Accuracy | Precision macro | Recall macro | F1 macro | F1 macro (validación cruzada) |
|---|---|---|---|---|---|
| MultinomialNB (α = 0.1) | 0.900 | 0.906 | 0.900 | 0.895 | 0.705 ± 0.035 |
| LogisticRegression (C = 100) | **0.908** | **0.912** | **0.908** | **0.903** | **0.736 ± 0.031** |

Se eligió la regresión logística por su F1 macro en validación cruzada; la elección no usó el conjunto de prueba, que solo la confirma. El umbral de «no sé» (0.48) se ajustó con validación cruzada: es el más alto cuyo F1 queda a menos de una desviación estándar del mejor. Con el umbral, el modelo elegido da F1 macro 0.896 en prueba.

El umbral de acción (0.50) es el más bajo, sin bajar del general, cuya **precisión de ruta** fuera de partición llega a 0.90: de los mensajes que tomarían una acción, cuántos eran esa acción o su duda del mismo tema. En validación cruzada da precisión 0.915 y cobertura 0.663 (parte de las acciones reales que toman su herramienta); en prueba, 0.974 y 0.900.

**Prueba de uso.** Once bancos de frases nuevas (`data/uso*.csv`, 997 frases) se pasan por el diálogo completo con `python -m src.probar_uso data/uso11.csv`. Los bancos 1 a 10 guiaron las rondas de entrenamiento; el 11 solo mide: 87.0 % correctas, 6.5 % cedidas al agente completo y 6.5 % equivocadas. Detalle en `docs/reporte/reporte.pdf` y en el cuaderno.

## Ejemplos de conversación

Ver `docs/conversaciones.md` (paráfrasis, faltas de ortografía, contexto de varios turnos, diagnóstico de inicio de sesión, saludo con contenido, acciones con sus datos turno a turno, acciones cedidas, varias acciones, fuera de dominio y reinicio). Un fragmento:

```
Usuario: quiero apartar un lugar
Encore:  Para darle el enlace correcto: ¿auditorio o aula?
Usuario: aula
Encore:  Para Reservación de Aulas, entre a crear la solicitud (/igef/tecnica/computo/aulas/reservar)…
Usuario: ¿y cómo la cancelo?
Encore:  En Reservación de Aulas: Puede cancelar su reservación desde «Mis reservaciones» mientras esté pendiente o aprobada…
```
