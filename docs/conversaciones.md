# Conversaciones de ejemplo

Generadas con `python -m src.evaluar` (semilla fija). Entre corchetes: intención, confianza y si lo atendió Encore local sin el agente completo.

## Paráfrasis de una misma intención

**Usuario:** ¿dónde pido el sticker para el coche?  
**Encore** [estacionamiento, 0.97, atendido=True]: Necesita los datos de su vehículo para la [solicitud](/igef/tecnica/computo/estacionamiento/solicitar); una placa, un sticker vigente. Si la pluma no le deja entrar o salir, puede que su sticker haya quedado marcado como dentro: el servicio puede corregirlo, acérquese a él.

**Usuario:** /reiniciar  
**Encore** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tiene de PSI?

**Usuario:** necesito el engomado para meter mi carro al instituto  
**Encore** [estacionamiento, 0.44, atendido=True]: Necesita los datos de su vehículo para la [solicitud](/igef/tecnica/computo/estacionamiento/solicitar); una placa, un sticker vigente. Si la pluma no le deja entrar o salir, puede que su sticker haya quedado marcado como dentro: el servicio puede corregirlo, acérquese a él.

## Frases nuevas con faltas de ortografía

**Usuario:** kiero publicar un bideo en las pantayas  
**Encore** [pantallas, 0.99, atendido=True]: Suba imágenes o video MP4 (hasta 100 MB por archivo) a la carpeta de su [solicitud](/igef/tecnica/computo/pantallas/solicitar). Al terminar el periodo, el servicio la retira de las pantallas.

**Usuario:** /reiniciar  
**Encore** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tiene de PSI?

**Usuario:** se descompuso la yave del baño  
**Encore** [mantenimiento, 0.82, atendido=True]: Repórtelo en [Crear Solicitud de Mantenimiento](/igef/tecnica/infraestructura/mantenimiento/solicitud). Su solicitud recibe un folio; el servicio la autoriza, asigna a quien hará el trabajo y la finaliza con una nota. Le avisamos en cada paso.

## Contexto de varios turnos (apartar un lugar y cancelarlo)

**Usuario:** quiero apartar un lugar  
**Encore** [reservar_espacio, 0.98, atendido=True]: Para darle el enlace correcto: ¿auditorio o aula?

**Usuario:** aula  
**Encore** [reservar_espacio, 1.00, atendido=True]: Para Reservación de Aulas, entre a [crear la solicitud](/igef/tecnica/computo/aulas/reservar). Antes revise el [calendario](/igef/tecnica/computo/aulas/calendario), que muestra lo reservado y los horarios libres. Su solicitud queda pendiente hasta que el servicio la aprueba; le avisamos cuando cambia de estado. Al aprobarse su reservación, su credencial de acceso queda habilitada para esa aula en el horario reservado.

**Usuario:** ¿y cómo la cancelo?  
**Encore** [cancelar_solicitud, 1.00, atendido=True]: En Reservación de Aulas: Puede cancelar su reservación desde «Mis reservaciones» mientras esté pendiente o aprobada. Hágalo desde [Mis Reservaciones de Aulas](/igef/tecnica/computo/aulas/reservaciones).

**Usuario:** ¿y dónde veo si ya me la aprobaron?  
**Encore** [estado_solicitud, 1.00, atendido=True]: Entre a [Mis Reservaciones de Aulas](/igef/tecnica/computo/aulas/reservaciones). Cada cambio de estado también le llega como aviso.

## Diagnóstico de inicio de sesión (cuenta pendiente)

**Usuario:** no me deja entrar  
**Encore** [iniciar_sesion, 0.75, atendido=True]: Revisemos por qué no puede entrar.  
  
¿Ve un aviso de cuenta pendiente o el formulario «Completa tu perfil»?

**Usuario:** sí  
**Encore** [cuenta_pendiente, 1.00, atendido=True]: Su cuenta queda **pendiente** hasta que completa su perfil en la ventana «¡Bienvenido! Completa tu perfil»: nombre, sobrenombre, género, teléfonos, sede, área y subárea. Al guardarlo, su cuenta pasa a activa. Mientras esté pendiente no puede usar el resto de la plataforma.

## Diagnóstico de inicio de sesión (tres pasos)

**Usuario:** no puedo iniciar sesión  
**Encore** [iniciar_sesion, 1.00, atendido=True]: Revisemos por qué no puede entrar.  
  
¿Le aparece la ventana «Completa tu perfil» o que su cuenta está pendiente?

**Usuario:** no  
**Encore** [iniciar_sesion, 1.00, atendido=True]: ¿La cuenta con la que entra es su correo institucional?

**Usuario:** sí  
**Encore** [iniciar_sesion, 1.00, atendido=True]: ¿Aparece «Tu cuenta ya no tiene acceso» al intentar entrar?

**Usuario:** no  
**Encore** [iniciar_sesion, 1.00, atendido=True]: Con lo que sé no encuentro la causa. Pida ayuda a la administración de la plataforma.

## Saludo con contenido

**Usuario:** hola, quiero apartar un aula  
**Encore** [reservar_espacio, 0.92, atendido=True]: Para Reservación de Aulas, entre a [crear la solicitud](/igef/tecnica/computo/aulas/reservar). Antes revise el [calendario](/igef/tecnica/computo/aulas/calendario), que muestra lo reservado y los horarios libres. Su solicitud queda pendiente hasta que el servicio la aprueba; le avisamos cuando cambia de estado. Al aprobarse su reservación, su credencial de acceso queda habilitada para esa aula en el horario reservado.

**Usuario:** gracias  
**Encore** [despedida, 1.00, atendido=False]: ¡Con gusto! Aquí estoy si surge otra duda.

## Falta el servicio: Encore lo pregunta y lo recuerda

**Usuario:** ¿dónde veo cómo va mi solicitud?  
**Encore** [estado_solicitud, 1.00, atendido=True]: Dígame el servicio (aula, auditorio, estacionamiento, vehículo, cómputo, mantenimiento, pantallas o licencias) y le digo dónde.

**Usuario:** pantallas  
**Encore** [estado_solicitud, 1.00, atendido=True]: Revísela en [Mis Solicitudes de Publicación en Pantalla](/igef/tecnica/computo/pantallas/solicitudes); ahí ve si está pendiente, aprobada o denegada. Además le avisamos por correo y en la plataforma cuando cambia.

**Usuario:** ¿y si la quiero cancelar?  
**Encore** [cancelar_solicitud, 1.00, atendido=True]: Puede cancelar su publicación mientras esté pendiente; al terminar su periodo, el servicio la retira de las pantallas. Está en [Mis Solicitudes de Publicación en Pantalla](/igef/tecnica/computo/pantallas/solicitudes).

## Dato propio o acción sin herramienta (se cede al agente completo)

**Usuario:** ¿cuántos días de licencia me quedan?  
**Encore** [accion_o_dato_propio, 0.96, atendido=False]: Para eso hay que entrar a su cuenta: desde el panel de Encore en PSI puedo consultarlo o hacerlo con usted.

**Usuario:** cancela mi reservación del viernes  
**Encore** [accion_o_dato_propio, 0.96, atendido=False]: Eso necesita ver sus datos o hacer el trámite por usted, y aquí solo explico cómo funciona PSI. Pídamelo desde el panel de Encore en la plataforma y lo hacemos juntos.

## Acción con formulario: los datos se piden uno por turno

**Usuario:** levanta un reporte de cómputo porque mi impresora no imprime  
**Encore** [accion_solicitar_computo, 0.99, atendido=False]: Con gusto preparo su solicitud de servicio de cómputo (proponer_solicitud, formulario «computo»).  
  
Ya tengo: descripción, mi impresora no imprime.  
  
¿Qué tipo de servicio necesita: equipo, programas, impresión…?

**Usuario:** impresión  
**Encore** [accion_solicitar_computo, 1.00, atendido=False]: Listo para proponer su solicitud de servicio de cómputo:  
- Tipo de servicio: impresión  
- Descripción: mi impresora no imprime  
Revise los datos y confírmelos en la tarjeta.

**Usuario:** La impresora del cubículo 12 no imprime  
**Encore** [soporte_computo, 0.95, atendido=True]: Se reporta en [la solicitud de cómputo](/igef/tecnica/computo/servicio/solicitud). Le avisamos cuando se asigna a una persona técnica y cuando se finaliza.

## Acción que se abandona y acción que se cambia por otra

**Usuario:** apártame el aula 3 para el lunes  
**Encore** [accion_reservar_aula, 0.98, atendido=False]: Le ayudo con su reservación de aula; la propongo con proponer_solicitud, formulario «aulas».  
  
Ya tengo: aula, Aula 3; periodo, el lunes.  
  
¿Qué tipo de evento es: clase, curso, seminario…?

**Usuario:** olvídalo  
**Encore** [accion_reservar_aula, 1.00, atendido=False]: De acuerdo, dejo su reservación de aula sin hacer.

**Usuario:** apártame el aula 3 para el lunes  
**Encore** [accion_reservar_aula, 0.98, atendido=False]: Le ayudo con su reservación de aula; la propongo con proponer_solicitud, formulario «aulas».  
  
Ya tengo: aula, Aula 3; periodo, el lunes.  
  
¿Qué tipo de evento es: clase, curso, seminario…?

**Usuario:** abre la página de mis avisos  
**Encore** [accion_abrir_pagina, 1.00, atendido=False]: Lo hace abrir_pagina directamente: busca la página en el menú y le lleva a ella.

## Acciones sin datos

**Usuario:** muéstrame mis solicitudes  
**Encore** [accion_ver_solicitudes, 1.00, atendido=False]: Para esto basta ver_solicitudes: muestra sus solicitudes con su estado.

**Usuario:** marca todas mis notificaciones como leídas  
**Encore** [accion_marcar_avisos, 1.00, atendido=False]: Esto lo resuelve proponer_marcar_avisos: le pide confirmar y marca sus avisos como leídos.

## Varias acciones en un mensaje (se cede al agente completo)

**Usuario:** aparta el auditorio el viernes y marca mis avisos como leídos  
**Encore** [accion_marcar_avisos, 0.72, atendido=False, varias=True]: Me pide varias cosas a la vez; eso lo atiende el agente completo de Encore.

**Usuario:** /reiniciar  
**Encore** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tiene de PSI?

**Usuario:** aparta el aula, ábreme avisos  
**Encore** [accion_reservar_aula, 0.53, atendido=False, varias=True]: Para hacer varias cosas en un solo mensaje hace falta el agente completo de Encore.

## Fuera de dominio

**Usuario:** ¿a qué hora abre la cafetería?  
**Encore** [fuera_de_dominio, 0.96, atendido=False]: Eso no es de mi tema: solo resuelvo dudas sobre el uso de PSI.

**Usuario:** ¿quién ganó el partido?  
**Encore** [fuera_de_dominio, 0.98, atendido=False]: Lo siento, solo sé cómo funcionan los servicios de PSI.

## Reinicio por intención

**Usuario:** quiero apartar un lugar  
**Encore** [reservar_espacio, 0.98, atendido=True]: ¿Es auditorio o aula?

**Usuario:** olvida lo anterior, empecemos de nuevo  
**Encore** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué duda tiene de PSI?

**Usuario:** aula  
**Encore** [reservar_espacio, 0.95, atendido=True]: Revise el [calendario](/igef/tecnica/computo/aulas/calendario) y luego llene la [solicitud](/igef/tecnica/computo/aulas/reservar). El servicio la aprueba y le avisamos por correo y en la plataforma. Al aprobarse su reservación, su credencial de acceso queda habilitada para esa aula en el horario reservado.
