# Dataset de intenciones: ayuda de uso de PSI

## Alcance

Asistente de soporte técnico (opción B) para una plataforma web institucional: PSI, la Plataforma de Servicios Institucionales, donde el personal pide aulas, auditorios, vehículos, estacionamiento, soporte de cómputo, mantenimiento, publicaciones en pantallas y licencias de Consejo Interno.

El bot resuelve una **lista cerrada** de dudas de uso, las 13 intenciones de PSI de la tabla. Cada respuesta sale de una fuente verificable de la plataforma: sus preguntas frecuentes, sus rutas de navegación o su código. Lo que no está en esa lista no se contesta:

- lo que no es de PSI va a `fuera_de_dominio`;
- lo que pide **ver datos propios o hacer una acción** («cancela mi reservación del jueves», «¿cuántos días de licencia me quedan?») va a `accion_o_dato_propio`. Esa intención se marca como no atendida, para que la plataforma la pase a su asistente con acceso a la cuenta.

## Archivos

| Archivo | Frases | Por intención | Uso |
|---|---|---|---|
| `train.csv` | 450 | 25 | Entrenamiento, búsqueda de hiperparámetros y ajuste del umbral (validación cruzada) |
| `test.csv` | 90 | 5 | Evaluación final, una sola vez |

Formato: CSV en UTF-8 con dos columnas: `texto` (la frase tal como la escribiría una persona) e `intencion` (la etiqueta).

## Intenciones

### De conversación (no atendidas: `atendido = false`)

| Intención | Propósito | Acción del bot |
|---|---|---|
| `saludo` | Inicia la conversación | Saluda y ofrece ayuda |
| `despedida` | Termina la conversación | Se despide y borra el contexto |
| `reiniciar` | Quiere empezar de cero | Borra el contexto (también con `/reiniciar`) |
| `fuera_de_dominio` | No es una duda de PSI | Admite que no es su tema |
| `accion_o_dato_propio` | Pide sus datos o una acción en su cuenta | Explica que no puede y lo cede |

### De PSI (atendidas)

| Intención | Propósito | Slots que usa | Fuente de la respuesta |
|---|---|---|---|
| `cuenta_pendiente` | Cuenta pendiente; cómo activarla | — | Código del perfil (`completeProfile`), ventana «Completa tu perfil», tutorial «¿Cómo completar su perfil?» |
| `iniciar_sesion` | No puede entrar | `paso` (1 a 3) | Mensajes de error del inicio de sesión: correo institucional obligatorio y «Tu cuenta ya no tiene acceso» |
| `reservar_espacio` | Apartar aula o auditorio | `servicio` (pregunta cuál) | Preguntas frecuentes 1–7 y rutas de navegación |
| `estacionamiento` | Sticker y plumas | — | Preguntas frecuentes 19–22 |
| `vehiculo` | Apartado de vehículo | — | Preguntas frecuentes 23–26 |
| `soporte_computo` | Solicitud a la Unidad de Cómputo | — | Preguntas frecuentes 11–13 |
| `mantenimiento` | Reportar algo descompuesto | — | Preguntas frecuentes 14–15 |
| `pantallas` | Publicar en las pantallas | — | Preguntas frecuentes 16–18 |
| `licencias_consejo` | Licencias y comisiones | — | Preguntas frecuentes 32–43 |
| `estado_solicitud` | Dónde ver cómo va una solicitud | `servicio` (lo pregunta si falta) | Preguntas frecuentes 1, 38 y 40; páginas «Mis …» |
| `cancelar_solicitud` | Cómo y hasta cuándo cancelar | `servicio` (lo pregunta si falta) | La regla de cancelación de cada servicio en sus preguntas frecuentes |
| `notificaciones` | Dónde están los avisos | — | Página de notificaciones (campana y avisos push) |
| `codigo_acceso` | Código de las puertas | — | Página «Mi Código de Acceso» |

El slot `servicio` se llena con cualquier mensaje que lo nombre y se conserva entre turnos. Así, «¿y cómo la cancelo?» después de hablar de aulas responde con la regla y el enlace de aulas.

## Procedencia y construcción

- **Redacción**: las frases se redactaron con apoyo de un modelo generativo y después se revisaron una por una a mano. Se quitaron repeticiones, se ajustó el español de México (también el coloquial: «mi carro», «la camioneta», «apártame») y se agregaron faltas de ortografía y frases sin acentos, como se escriben en un chat.
- **Variedad**: cada intención mezcla preguntas, órdenes, frases cortas («solicitar coche institucional») y largas, y registros formales e informales.
- **Fronteras deliberadas**: el par más difícil es una duda frente a una acción sobre el mismo servicio. «¿Cómo cancelo mi reservación?» es `cancelar_solicitud`; «cancela mi reservación del jueves» es `accion_o_dato_propio`. También se separan «no me deja entrar» (`iniciar_sesion`) de «mi cuenta dice pendiente» (`cuenta_pendiente`), y «¿dónde está mi código?» (`codigo_acceso`) de «dime cuál es mi código» (`accion_o_dato_propio`).
- **Conjunto de prueba**: se escribió aparte, después del de entrenamiento y sin copiar de él, con paráfrasis y vocabulario nuevo.
- **Sin duplicados ni fugas**: `tests/test_datos.py` comprueba que, después de normalizar, ninguna frase se repite dentro de un archivo ni aparece a la vez en prueba y en entrenamiento.
- **Balance**: 25 frases por intención en entrenamiento y 5 en prueba.

## Etiquetado

Una sola etiqueta por frase. Criterios para los casos dudosos:

- Si la frase pide que el bot **haga** algo o **consulte** algo de la persona (mis solicitudes, mis días, mi folio, mi técnico), es `accion_o_dato_propio`, aunque nombre un servicio.
- Si pregunta **cómo** se hace o **dónde** se ve, es la intención del tema: el servicio, el estado o la cancelación.
- Si nombra el servicio y pregunta cómo pedirlo, gana la intención del servicio, no `estado_solicitud`.
- Cualquier cosa de la institución que PSI no gestiona (horarios de la cafetería, trámites escolares, el clima) es `fuera_de_dominio`.

## Privacidad

No hay datos personales reales: ni nombres, ni correos, ni folios, ni números de cuenta. Las fechas y las aulas que aparecen («el aula 3», «el viernes») son genéricas.
