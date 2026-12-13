# Dataset de intenciones de Encore local

## Alcance

Asistente de soporte técnico (opción B) para una plataforma web institucional: PSI, la Plataforma de Servicios Institucionales, donde el personal pide aulas, auditorios, vehículos, estacionamiento, soporte de cómputo, mantenimiento, publicaciones en pantallas y licencias de Consejo Interno.

Son 26 intenciones: 5 de conversación, 13 dudas de PSI y 8 acciones. El bot resuelve una **lista cerrada** de dudas de uso, las 13 intenciones de PSI de la tabla. Cada respuesta sale de una fuente verificable de la plataforma: sus preguntas frecuentes, sus rutas de navegación o su código. Lo que no está en esa lista no se contesta:

- lo que no es de PSI va a `fuera_de_dominio`;
- ocho **acciones** que la plataforma puede hacer por su cuenta («apártame el aula 3 el lunes», «levanta un reporte de cómputo», «muéstrame mis solicitudes») tienen su propia intención `accion_*`: el bot no las contesta con texto, elige la herramienta de PSI que las hace y pide sus datos;
- lo demás que pide **ver datos propios o hacer una acción** («cancela mi reservación del jueves», «¿cuántos días de licencia me quedan?») va a `accion_o_dato_propio`. Esa intención se marca como no atendida, para que la plataforma la pase a su asistente con acceso a la cuenta.

## Archivos

| Archivo | Frases | Por intención | Uso |
|---|---|---|---|
| `train.csv` | 1,196 | 30 a 82 | Entrenamiento, búsqueda de hiperparámetros y ajuste de los dos umbrales (validación cruzada) |
| `test.csv` | 130 | 5 | Evaluación final, una sola vez |
| `uso.csv` … `uso11.csv` | 997 | variable | Prueba de uso del diálogo completo (`python -m src.probar_uso`) |

La primera versión tuvo 650 frases (25 por intención). Las demás se agregaron en rondas: primero con lo que falló en producción (preguntas por el estado que nombran el servicio, como «dónde veo mis reservaciones de aulas», que se tomaban como «cómo pedirlo»), después con lo que fallaba en cada banco de uso: vocabulario de cada servicio, estado o cancelación con el servicio nombrado y preguntas por datos propios. Cada frase nueva se redactó distinto de la del banco que la motivó, y cada banco nuevo se escribió desde cero. El banco 11 no guió ninguna ronda: solo mide. El conjunto de prueba no se tocó.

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

### Acciones (no atendidas: las hace la plataforma)

| Intención | Herramienta de PSI | Datos que pide, uno por turno | Duda del mismo tema |
|---|---|---|---|
| `accion_reservar_aula` | `proponer_solicitud`, formulario «aulas» | aula, tipo de evento, evento, descripción, periodo, horario | `reservar_espacio` |
| `accion_reservar_auditorio` | `proponer_solicitud`, formulario «auditorios» | auditorio, tipo de evento, evento, descripción, fecha y horario | `reservar_espacio` |
| `accion_solicitar_computo` | `proponer_solicitud`, formulario «computo» | tipo de servicio, descripción | `soporte_computo` |
| `accion_solicitar_mantenimiento` | `proponer_solicitud`, formulario «mantenimiento» | categoría, tipo de servicio, descripción, disponible desde | `mantenimiento` |
| `accion_solicitar_estacionamiento` | `proponer_solicitud`, formulario «estacionamiento» | marca, modelo, año, placa, color | `estacionamiento` |
| `accion_abrir_pagina` | `abrir_pagina` | — | — |
| `accion_ver_solicitudes` | `ver_solicitudes` | — | `estado_solicitud` |
| `accion_marcar_avisos` | `proponer_marcar_avisos` | — | `notificaciones` |

Los datos son los campos obligatorios de cada formulario de la plataforma. Nada se hace sin que la persona confirme en una tarjeta, así que confundir una acción con su duda del mismo tema abre el mismo formulario que la respuesta habría enlazado.

## Procedencia y construcción

- **Redacción**: las frases se redactaron con apoyo de un modelo generativo y después se revisaron una por una a mano. Se quitaron repeticiones, se ajustó el español de México (también el coloquial: «mi carro», «la camioneta», «apártame») y se agregaron faltas de ortografía y frases sin acentos, como se escriben en un chat.
- **Variedad**: cada intención mezcla preguntas, órdenes, frases cortas («solicitar coche institucional») y largas, y registros formales e informales.
- **Fronteras deliberadas**: el par más difícil es una duda frente a una acción sobre el mismo servicio. «¿Cómo cancelo mi reservación?» es `cancelar_solicitud`; «cancela mi reservación del jueves» es `accion_o_dato_propio`; «¿cómo pido soporte de cómputo?» es `soporte_computo` y «levántame una solicitud de cómputo» es `accion_solicitar_computo`. Una acción sobre algo que ya existe (cambiar, reabrir o cancelar una solicitud) sigue en `accion_o_dato_propio`, porque las ocho acciones solo crean, abren, muestran o marcan. También se separan «no me deja entrar» (`iniciar_sesion`) de «mi cuenta dice pendiente» (`cuenta_pendiente`), y «¿dónde está mi código?» (`codigo_acceso`) de «dime cuál es mi código» (`accion_o_dato_propio`).
- **Conjunto de prueba**: se escribió aparte, después del de entrenamiento y sin copiar de él, con paráfrasis y vocabulario nuevo.
- **Sin duplicados ni fugas**: `tests/test_datos.py` comprueba que, después de normalizar, ninguna frase se repite dentro de un archivo ni aparece a la vez en prueba y en entrenamiento.
- **Balance**: 25 frases por intención en entrenamiento y 5 en prueba.

## Etiquetado

Una sola etiqueta por frase. Criterios para los casos dudosos:

- Si la frase pide una de las ocho acciones (crear una reservación o solicitud de esos cinco servicios, abrir una página, ver la lista de sus solicitudes, marcar sus avisos), es esa `accion_*`.
- Si pide que el bot **haga** otra cosa o **consulte** un dato de la persona (mis días, mi folio, mi técnico, cambiar o cancelar algo que ya pidió), es `accion_o_dato_propio`, aunque nombre un servicio.
- Si pide varias acciones en un mensaje, se etiqueta por la primera; el diálogo las detecta aparte (ver `Encore.contar_acciones`).
- Si pregunta **cómo** se hace o **dónde** se ve, es la intención del tema: el servicio, el estado o la cancelación.
- Si nombra el servicio y pregunta cómo pedirlo, gana la intención del servicio, no `estado_solicitud`.
- Cualquier cosa de la institución que PSI no gestiona (horarios de la cafetería, trámites escolares, el clima) es `fuera_de_dominio`.

## Privacidad

No hay datos personales reales: ni nombres, ni correos, ni folios, ni números de cuenta. Las fechas y las aulas que aparecen («el aula 3», «el viernes») son genéricas.
