# Conversaciones de ejemplo

Generadas con `python -m src.evaluar` (semilla fija). Entre corchetes: intención, confianza y si lo atendió la ayuda de PSI.

## Paráfrasis de una misma intención

**Usuario:** ¿dónde pido el sticker para el coche?  
**Bot** [estacionamiento, 0.92, atendido=True]: Necesitas los datos de tu vehículo para la [solicitud](/igef/tecnica/computo/estacionamiento/solicitar); una placa, un sticker vigente. Si la pluma no te deja entrar o salir, puede que tu sticker haya quedado marcado como dentro: el servicio puede corregirlo, acércate a él.

**Usuario:** /reiniciar  
**Bot** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tienes de PSI?

**Usuario:** necesito el engomado para meter mi carro al instituto  
**Bot** [accion_solicitar_estacionamiento, 0.80, atendido=False]: Va, armo tu solicitud de sticker de estacionamiento con proponer_solicitud, formulario «estacionamiento».  
  
¿Qué marca es tu vehículo?

## Frases nuevas con faltas de ortografía

**Usuario:** kiero publicar un bideo en las pantayas  
**Bot** [pantallas, 1.00, atendido=True]: Sube imágenes o video MP4 (hasta 100 MB por archivo) a la carpeta de tu [solicitud](/igef/tecnica/computo/pantallas/solicitar). Al terminar el periodo, el servicio la retira de las pantallas.

**Usuario:** /reiniciar  
**Bot** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tienes de PSI?

**Usuario:** se descompuso la yave del baño  
**Bot** [soporte_computo, 0.53, atendido=True]: Pide apoyo en [Crear Solicitud de Servicio de Cómputo](/igef/tecnica/computo/servicio/solicitud). El servicio asigna a una o más personas técnicas y te avisa; al terminar, la finalizan con una nota de lo que se hizo.

## Contexto de varios turnos (apartar un lugar y cancelarlo)

**Usuario:** quiero apartar un lugar  
**Bot** [reservar_espacio, 0.98, atendido=True]: Para darte el enlace correcto: ¿auditorio o aula?

**Usuario:** aula  
**Bot** [reservar_espacio, 1.00, atendido=True]: Para Reservación de Aulas, entra a [crear la solicitud](/igef/tecnica/computo/aulas/reservar). Antes revisa el [calendario](/igef/tecnica/computo/aulas/calendario), que muestra lo reservado y los horarios libres. Tu solicitud queda pendiente hasta que el servicio la aprueba; te avisamos cuando cambia de estado. Al aprobarse tu reservación, tu credencial de acceso queda habilitada para esa aula en el horario reservado.

**Usuario:** ¿y cómo la cancelo?  
**Bot** [cancelar_solicitud, 1.00, atendido=True]: En Reservación de Aulas: Puedes cancelar tu reservación desde «Mis reservaciones» mientras esté pendiente o aprobada. Hazlo desde [Mis Reservaciones de Aulas](/igef/tecnica/computo/aulas/reservaciones).

**Usuario:** ¿y dónde veo si ya me la aprobaron?  
**Bot** [estado_solicitud, 0.99, atendido=True]: Entra a [Mis Reservaciones de Aulas](/igef/tecnica/computo/aulas/reservaciones). Cada cambio de estado también te llega como aviso.

## Diagnóstico de inicio de sesión (cuenta pendiente)

**Usuario:** no me deja entrar  
**Bot** [iniciar_sesion, 0.95, atendido=True]: Revisemos por qué no entras.  
  
¿Ves un aviso de cuenta pendiente o el formulario «Completa tu perfil»?

**Usuario:** sí  
**Bot** [cuenta_pendiente, 1.00, atendido=True]: Tu cuenta queda **pendiente** hasta que completas tu perfil en la ventana «¡Bienvenido! Completa tu perfil»: nombre, sobrenombre, género, teléfonos, sede, área y subárea. Al guardarlo, tu cuenta pasa a activa. Mientras esté pendiente no puedes usar el resto de la plataforma.

## Diagnóstico de inicio de sesión (tres pasos)

**Usuario:** no puedo iniciar sesión  
**Bot** [iniciar_sesion, 1.00, atendido=True]: Revisemos por qué no entras.  
  
¿Te aparece la ventana «Completa tu perfil» o que tu cuenta está pendiente?

**Usuario:** no  
**Bot** [iniciar_sesion, 1.00, atendido=True]: ¿La cuenta con la que entras es tu correo institucional?

**Usuario:** sí  
**Bot** [iniciar_sesion, 1.00, atendido=True]: ¿Aparece «Tu cuenta ya no tiene acceso» al intentar entrar?

**Usuario:** no  
**Bot** [iniciar_sesion, 1.00, atendido=True]: Con lo que sé no encuentro la causa. Pide ayuda a la administración de la plataforma.

## Saludo con contenido

**Usuario:** hola, quiero apartar un aula  
**Bot** [reservar_espacio, 0.82, atendido=True]: Para Reservación de Aulas, entra a [crear la solicitud](/igef/tecnica/computo/aulas/reservar). Antes revisa el [calendario](/igef/tecnica/computo/aulas/calendario), que muestra lo reservado y los horarios libres. Tu solicitud queda pendiente hasta que el servicio la aprueba; te avisamos cuando cambia de estado. Al aprobarse tu reservación, tu credencial de acceso queda habilitada para esa aula en el horario reservado.

**Usuario:** gracias  
**Bot** [despedida, 1.00, atendido=False]: ¡Con gusto! Aquí estoy si surge otra duda.

## Falta el servicio: el bot lo pregunta y lo recuerda

**Usuario:** ¿dónde veo cómo va mi solicitud?  
**Bot** [estado_solicitud, 1.00, atendido=True]: Dime el servicio (aula, auditorio, estacionamiento, vehículo, cómputo, mantenimiento, pantallas o licencias) y te digo dónde.

**Usuario:** pantallas  
**Bot** [estado_solicitud, 1.00, atendido=True]: Revísala en [Mis Solicitudes de Publicación en Pantalla](/igef/tecnica/computo/pantallas/solicitudes); ahí ves si está pendiente, aprobada o denegada. Además te avisamos por correo y en la plataforma cuando cambia.

**Usuario:** ¿y si la quiero cancelar?  
**Bot** [cancelar_solicitud, 0.99, atendido=True]: Puedes cancelar tu publicación mientras esté pendiente; al terminar su periodo, el servicio la retira de las pantallas. Está en [Mis Solicitudes de Publicación en Pantalla](/igef/tecnica/computo/pantallas/solicitudes).

## Dato propio o acción sin herramienta (se cede a Encore)

**Usuario:** ¿cuántos días de licencia me quedan?  
**Bot** [accion_o_dato_propio, 0.96, atendido=False]: Para eso hay que entrar a tu cuenta: Encore puede consultarlo o hacerlo contigo.

**Usuario:** cancela mi reservación del viernes  
**Bot** [accion_o_dato_propio, 0.77, atendido=False]: Eso necesita ver tus datos o hacer el trámite por ti, y yo solo explico cómo funciona PSI. Encore, el asistente de PSI, sí puede hacerlo.

## Acción con formulario: los datos se piden uno por turno

**Usuario:** levanta un reporte de cómputo porque mi impresora no imprime  
**Bot** [accion_solicitar_computo, 0.99, atendido=False]: Con gusto preparo tu solicitud de servicio de cómputo (proponer_solicitud, formulario «computo»).  
  
¿Qué tipo de servicio necesitas: equipo, programas, impresión…?

**Usuario:** impresión  
**Bot** [accion_solicitar_computo, 1.00, atendido=False]: Describe el problema en una o dos frases.

**Usuario:** La impresora del cubículo 12 no imprime  
**Bot** [accion_solicitar_computo, 1.00, atendido=False]: Listo para proponer tu solicitud de servicio de cómputo:  
- Tipo de servicio: impresión  
- Descripción: La impresora del cubículo 12 no imprime  
Revisa los datos y confírmalos en la tarjeta.

## Acción que se abandona y acción que se cambia por otra

**Usuario:** apártame el aula 3 para el lunes  
**Bot** [accion_reservar_aula, 0.98, atendido=False]: Te ayudo con tu reservación de aula; la propongo con proponer_solicitud, formulario «aulas».  
  
¿Qué aula quieres?

**Usuario:** olvídalo  
**Bot** [accion_reservar_aula, 1.00, atendido=False]: Entendido: olvido tu reservación de aula.

**Usuario:** apártame el aula 3 para el lunes  
**Bot** [accion_reservar_aula, 0.98, atendido=False]: Con gusto preparo tu reservación de aula (proponer_solicitud, formulario «aulas»).  
  
¿Qué aula quieres?

**Usuario:** abre la página de mis avisos  
**Bot** [accion_abrir_pagina, 1.00, atendido=False]: Lo hace abrir_pagina directamente: busca la página en el menú y te lleva a ella.

## Acciones sin datos

**Usuario:** muéstrame mis solicitudes  
**Bot** [accion_ver_solicitudes, 1.00, atendido=False]: Lo hace ver_solicitudes directamente; no hace falta otro dato.

**Usuario:** marca todas mis notificaciones como leídas  
**Bot** [accion_marcar_avisos, 1.00, atendido=False]: Para esto basta proponer_marcar_avisos; solo falta que lo confirmes.

## Varias acciones en un mensaje (se cede a Encore)

**Usuario:** aparta el auditorio el viernes y marca mis avisos como leídos  
**Bot** [accion_marcar_avisos, 0.51, atendido=False, varias=True]: Me pides varias cosas a la vez; eso lo atiende Encore completo.

## Fuera de dominio

**Usuario:** ¿a qué hora abre la cafetería?  
**Bot** [fuera_de_dominio, 0.96, atendido=False]: Eso no es de mi tema: solo resuelvo dudas sobre el uso de PSI.

**Usuario:** ¿quién ganó el partido?  
**Bot** [fuera_de_dominio, 0.97, atendido=False]: Eso no es de mi tema: solo resuelvo dudas sobre el uso de PSI.

## Reinicio por intención

**Usuario:** quiero apartar un lugar  
**Bot** [reservar_espacio, 0.98, atendido=True]: Para darte el enlace correcto: ¿auditorio o aula?

**Usuario:** olvida lo anterior, empecemos de nuevo  
**Bot** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tienes de PSI?

**Usuario:** aula  
**Bot** [reservar_espacio, 0.62, atendido=True]: Se pide en [Reservación de Aulas](/igef/tecnica/computo/aulas/reservar). Mira primero el [calendario](/igef/tecnica/computo/aulas/calendario) para elegir un horario libre. Queda pendiente hasta que el servicio la aprueba. Al aprobarse tu reservación, tu credencial de acceso queda habilitada para esa aula en el horario reservado.
