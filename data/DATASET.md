# Dataset de intenciones de soporte de red

## Archivos

| Archivo | Frases | Por intención | Uso |
|---|---|---|---|
| `train.csv` | 325 | 25 | Entrenamiento, búsqueda de hiperparámetros y ajuste del umbral (validación cruzada) |
| `test.csv` | 65 | 5 | Evaluación final, una sola vez |

Formato: CSV en UTF-8 con dos columnas, `texto` (la frase tal como la escribiría una persona) e `intencion` (la etiqueta).

## Intenciones

| Intención | Propósito | Respuesta o acción del bot |
|---|---|---|
| `saludo` | Inicia la conversación | Saluda y ofrece ayuda con la red |
| `despedida` | Termina la conversación | Se despide y borra el contexto |
| `sin_internet` | No hay internet, sin decir el medio | Pregunta si es wifi o cable y, si es wifi, si ve la red; según las respuestas sigue la ruta de wifi o de cable |
| `wifi_no_conecta` | Ve la red inalámbrica pero no conecta | Pasos (olvidar red, reconectar) y pide el mensaje de error; el mensaje se vuelve a clasificar |
| `wifi_no_aparece` | No detecta la red inalámbrica | Pasos (adaptador, modo avión, zona) y pregunta si se resolvió |
| `internet_lento` | Hay conexión pero lenta o inestable | Pregunta si ya reinició; luego da pasos y pregunta si se resolvió |
| `ip_conflicto_dhcp` | Sin IP, IP duplicada o 169.254.x.x | Pregunta si ya reinició; luego pasos para renovar la IP |
| `dns_falla` | Hay conexión pero no se resuelven nombres | Pasos de DNS (automático, limpiar caché) |
| `ethernet_no_funciona` | Falla la conexión por cable | Pasos de cable, puerto y nodo |
| `contrasena_wifi` | Credenciales o acceso a la red | Explica que nunca se dan contraseñas por chat y cómo pedir acceso |
| `impresora_red` | No imprime o no encuentra la impresora de red | Pasos de impresora y cola de impresión |
| `reiniciar` | Quiere empezar de cero | Borra el contexto |
| `fuera_de_dominio` | Pregunta que no es de redes | Admite que no es su tema |

Si un paso no resuelve el problema, el bot sugiere abrir una solicitud de soporte con el área de cómputo.

## Procedencia y construcción

- **Redacción**: las frases se redactaron con apoyo de un modelo generativo y después se revisaron y corrigieron una por una a mano: se quitaron repeticiones, se ajustó el español de México (incluido el coloquial: «no jala», «la compu») y se agregaron faltas de ortografía y frases sin acentos, como las escribe la gente en un chat.
- **Variedad**: cada intención mezcla frases cortas («el wifi no sale»), largas, preguntas, mensajes de error copiados (`dns_probe_finished_nxdomain`, `169.254`) y registros formales e informales.
- **Fronteras deliberadas**: se incluyeron ejemplos cerca de los límites entre intenciones para que el modelo aprenda a separarlas. Por ejemplo, «se me olvidó la contraseña del correo» y «mi computadora no prende» son `fuera_de_dominio` (no son de red), y «ya reinicié el módem y sigo sin internet» es `sin_internet` (no es la intención de reiniciar la conversación).
- **Conjunto de prueba**: se escribió aparte, después del de entrenamiento y sin copiar de él, con paráfrasis y vocabulario nuevo («cubículo», «fuera de línea», «la velocidad está por los suelos»).
- **Sin duplicados ni fugas**: `tests/test_datos.py` comprueba que, después de normalizar, no hay frases repetidas dentro de cada archivo ni frases de prueba que estén en entrenamiento.
- **Balance**: 25 frases por intención en entrenamiento y 5 en prueba, así ninguna intención domina y las métricas macro son comparables.

## Etiquetado

Una sola etiqueta por frase, la del problema principal. Criterios para los casos dudosos:

- Si la frase dice el medio y el síntoma («el wifi no conecta»), gana la intención específica, no `sin_internet`.
- `sin_internet` se reserva para cuando no se sabe si es wifi o cable: el diálogo pregunta ese dato.
- Un mensaje de error con «IP» o «DHCP» es `ip_conflicto_dhcp`; uno con «DNS» o «no se resuelve el nombre» es `dns_falla`.
- Lo que es de cómputo pero no de red (hardware, programas, correo) es `fuera_de_dominio`.

## Privacidad

No hay datos personales reales, nombres reales de redes inalámbricas, contraseñas ni direcciones internas del instituto. «La red del instituto» se usa de forma genérica y las IP que aparecen (`169.254.x.x`, `0.0.0.0`) son valores estándar, no direcciones de la institución.
