# Conversaciones de ejemplo

Generadas con `python -m src.evaluar` (semilla fija). Entre corchetes: intención, confianza y si lo atendió la ayuda de PSI.

## Paráfrasis de una misma intención

**Usuario:** ¿dónde pido el sticker para el coche?  
**Bot** [estacionamiento, 0.84, atendido=True]: Necesitas los datos de tu vehículo para la [solicitud](/igef/tecnica/computo/estacionamiento/solicitar); una placa, un sticker vigente. Si la pluma no te deja entrar o salir, puede que tu sticker haya quedado marcado como dentro: el servicio puede corregirlo, acércate a él.

**Usuario:** /reiniciar  
**Bot** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tienes de PSI?

**Usuario:** necesito el engomado para meter mi carro al instituto  
**Bot** [vehiculo, 0.34, atendido=True]: Pide el vehículo entre 3 y 30 días antes de salir, por hasta 15 días, en [la solicitud](/igef/tecnica/vehiculos/apartado/solicitar). El servicio registra la entrega antes de tu salida y, al regreso, el kilometraje final y el estado del vehículo.

## Frases nuevas con faltas de ortografía

**Usuario:** kiero publicar un bideo en las pantayas  
**Bot** [pantallas, 0.96, atendido=True]: Sube imágenes o video MP4 (hasta 100 MB por archivo) a la carpeta de tu [solicitud](/igef/tecnica/computo/pantallas/solicitar). Al terminar el periodo, el servicio la retira de las pantallas.

**Usuario:** /reiniciar  
**Bot** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tienes de PSI?

**Usuario:** se descompuso la yave del baño  
**Bot** [mantenimiento, 0.30, atendido=True]: No estoy seguro: ¿tu duda es sobre reportar mantenimiento o sobre pedir soporte de cómputo?

## Contexto de varios turnos (apartar un lugar y cancelarlo)

**Usuario:** quiero apartar un lugar  
**Bot** [reservar_espacio, 0.80, atendido=True]: Para darte el enlace correcto: ¿auditorio o aula?

**Usuario:** aula  
**Bot** [reservar_espacio, 1.00, atendido=True]: Para Reservación de Aulas, entra a [crear la solicitud](/igef/tecnica/computo/aulas/reservar). Antes revisa el [calendario](/igef/tecnica/computo/aulas/calendario), que muestra lo reservado y los horarios libres. Tu solicitud queda pendiente hasta que el servicio la aprueba; te avisamos cuando cambia de estado. Al aprobarse tu reservación, tu credencial de acceso queda habilitada para esa aula en el horario reservado.

**Usuario:** ¿y cómo la cancelo?  
**Bot** [cancelar_solicitud, 0.97, atendido=True]: En Reservación de Aulas: Puedes cancelar tu reservación desde «Mis reservaciones» mientras esté pendiente o aprobada. Hazlo desde [Mis Reservaciones de Aulas](/igef/tecnica/computo/aulas/reservaciones).

**Usuario:** ¿y dónde veo si ya me la aprobaron?  
**Bot** [estado_solicitud, 0.88, atendido=True]: Entra a [Mis Reservaciones de Aulas](/igef/tecnica/computo/aulas/reservaciones). Cada cambio de estado también te llega como aviso.

## Diagnóstico de inicio de sesión (cuenta pendiente)

**Usuario:** no me deja entrar  
**Bot** [iniciar_sesion, 0.78, atendido=True]: Revisemos por qué no entras.  
  
¿Ves un aviso de cuenta pendiente o el formulario «Completa tu perfil»?

**Usuario:** sí  
**Bot** [cuenta_pendiente, 1.00, atendido=True]: Tu cuenta queda **pendiente** hasta que completas tu perfil en la ventana «¡Bienvenido! Completa tu perfil»: nombre, sobrenombre, género, teléfonos, sede, área y subárea. Al guardarlo, tu cuenta pasa a activa. Mientras esté pendiente no puedes usar el resto de la plataforma.

## Diagnóstico de inicio de sesión (tres pasos)

**Usuario:** no puedo iniciar sesión  
**Bot** [iniciar_sesion, 0.94, atendido=True]: Revisemos por qué no entras.  
  
¿Te aparece la ventana «Completa tu perfil» o que tu cuenta está pendiente?

**Usuario:** no  
**Bot** [iniciar_sesion, 1.00, atendido=True]: ¿La cuenta con la que entras es tu correo institucional?

**Usuario:** sí  
**Bot** [iniciar_sesion, 1.00, atendido=True]: ¿Aparece «Tu cuenta ya no tiene acceso» al intentar entrar?

**Usuario:** no  
**Bot** [iniciar_sesion, 1.00, atendido=True]: Con lo que sé no encuentro la causa. Pide ayuda a la administración de la plataforma.

## Saludo con contenido

**Usuario:** hola, quiero apartar un aula  
**Bot** [reservar_espacio, 0.94, atendido=True]: Para Reservación de Aulas, entra a [crear la solicitud](/igef/tecnica/computo/aulas/reservar). Antes revisa el [calendario](/igef/tecnica/computo/aulas/calendario), que muestra lo reservado y los horarios libres. Tu solicitud queda pendiente hasta que el servicio la aprueba; te avisamos cuando cambia de estado. Al aprobarse tu reservación, tu credencial de acceso queda habilitada para esa aula en el horario reservado.

**Usuario:** gracias  
**Bot** [despedida, 0.98, atendido=False]: ¡Con gusto! Aquí estoy si surge otra duda.

## Falta el servicio: el bot lo pregunta y lo recuerda

**Usuario:** ¿dónde veo cómo va mi solicitud?  
**Bot** [estado_solicitud, 0.94, atendido=True]: Dime el servicio (aula, auditorio, estacionamiento, vehículo, cómputo, mantenimiento, pantallas o licencias) y te digo dónde.

**Usuario:** pantallas  
**Bot** [estado_solicitud, 1.00, atendido=True]: Revísala en [Mis Solicitudes de Publicación en Pantalla](/igef/tecnica/computo/pantallas/solicitudes); ahí ves si está pendiente, aprobada o denegada. Además te avisamos por correo y en la plataforma cuando cambia.

**Usuario:** ¿y si la quiero cancelar?  
**Bot** [cancelar_solicitud, 0.89, atendido=True]: Puedes cancelar tu publicación mientras esté pendiente; al terminar su periodo, el servicio la retira de las pantallas. Está en [Mis Solicitudes de Publicación en Pantalla](/igef/tecnica/computo/pantallas/solicitudes).

## Dato propio o acción (se cede a Encore)

**Usuario:** ¿cuántos días de licencia me quedan?  
**Bot** [accion_o_dato_propio, 0.56, atendido=False]: Para eso hay que entrar a tu cuenta: Encore puede consultarlo o hacerlo contigo.

**Usuario:** cancela mi reservación del viernes  
**Bot** [accion_o_dato_propio, 0.47, atendido=False]: Eso necesita ver tus datos o hacer el trámite por ti, y yo solo explico cómo funciona PSI. Encore, el asistente de PSI, sí puede hacerlo.

## Fuera de dominio

**Usuario:** ¿a qué hora abre la cafetería?  
**Bot** [fuera_de_dominio, 0.76, atendido=False]: Eso no es de mi tema: solo resuelvo dudas sobre el uso de PSI.

**Usuario:** ¿quién ganó el partido?  
**Bot** [fuera_de_dominio, 0.71, atendido=False]: Esa pregunta está fuera de lo que sé. Puedo explicarte cómo usar PSI.

## Reinicio por intención

**Usuario:** quiero apartar un lugar  
**Bot** [reservar_espacio, 0.80, atendido=True]: Para darte el enlace correcto: ¿auditorio o aula?

**Usuario:** olvida lo anterior, empecemos de nuevo  
**Bot** [reiniciar, 0.95, atendido=False]: Borrón y cuenta nueva. ¿En qué te ayudo?

**Usuario:** aula  
**Bot** [reservar_espacio, 0.93, atendido=True]: Para Reservación de Aulas, entra a [crear la solicitud](/igef/tecnica/computo/aulas/reservar). Antes revisa el [calendario](/igef/tecnica/computo/aulas/calendario), que muestra lo reservado y los horarios libres. Tu solicitud queda pendiente hasta que el servicio la aprueba; te avisamos cuando cambia de estado. Al aprobarse tu reservación, tu credencial de acceso queda habilitada para esa aula en el horario reservado.
