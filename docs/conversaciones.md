# Conversaciones de ejemplo

Generadas con `python -m src.evaluar` (semilla fija). Entre corchetes: intención, confianza y si lo atendió el soporte.

## Paráfrasis de una misma intención

**Usuario:** mi celular ve la red pero no logra conectarse  
**Bot** [wifi_no_conecta, 0.62, atendido=True]: Si ves la red pero no conecta, prueba esto:  
1. Olvida la red en tu equipo y vuelve a conectarte.  
2. Apaga y enciende el wifi del dispositivo.  
3. Revisa que la fecha y hora del equipo sean correctas.  
  
Si sale un mensaje de error, cópialo aquí; si no sale nada, responde «no».

**Usuario:** /reiniciar  
**Bot** [reiniciar, 1.00, atendido=False]: Borrón y cuenta nueva. ¿En qué te ayudo?

**Usuario:** mi lap no agarra el wifi aunque sí lo veo  
**Bot** [wifi_no_aparece, 0.39, atendido=True]: Si la red no aparece:  
1. Revisa que el wifi del equipo esté encendido y sin modo avión.  
2. Reinicia el equipo.  
3. Muévete a otra zona: puede ser cobertura del salón.  
  
¿Se resolvió?

## Frases nuevas con faltas de ortografía

**Usuario:** la impresora no inprime  
**Bot** [impresora_red, 1.00, atendido=True]: Revisemos la impresión:  
1. Confirma que estás conectado a la red del instituto (no a la de invitados).  
2. Borra la cola de impresión.  
3. Reinicia el servicio de impresión o tu equipo.  
  
¿Se resolvió?

**Usuario:** /reiniciar  
**Bot** [reiniciar, 1.00, atendido=False]: Listo, empecemos de nuevo. ¿Qué problema tienes con la red?

**Usuario:** el dns no resuelbe nada  
**Bot** [dns_falla, 0.97, atendido=True]: Es un problema de DNS: hay conexión, pero no se traducen los nombres.  
1. Deja el DNS en automático (sin servidores fijos).  
2. Limpia la caché: en Windows, `ipconfig /flushdns`.  
3. Reinicia el navegador.  
  
¿Con eso quedó?

## Contexto de varios turnos (sin internet por wifi)

**Usuario:** no tengo internet  
**Bot** [sin_internet, 0.99, atendido=True]: Vamos a revisarlo.  
  
¿Tu equipo usa wifi o cable de red?

**Usuario:** wifi  
**Bot** [sin_internet, 1.00, atendido=True]: ¿Tu equipo sí muestra la red en la lista de redes disponibles?

**Usuario:** sí  
**Bot** [wifi_no_conecta, 1.00, atendido=True]: Si ves la red pero no conecta, prueba esto:  
1. Olvida la red en tu equipo y vuelve a conectarte.  
2. Apaga y enciende el wifi del dispositivo.  
3. Revisa que la fecha y hora del equipo sean correctas.  
  
¿Te aparece algún mensaje de error al conectar? Escríbelo tal cual (o dime «no»).

**Usuario:** dice que la contraseña es incorrecta  
**Bot** [contrasena_wifi, 0.95, atendido=True]: El texto «dice que la contraseña es incorrecta» indica un problema de contraseña o acceso a la red.  
  
Por seguridad no doy contraseñas por chat. La red institucional usa tu cuenta personal; si la olvidaste o expiró, restablécela con el área de cómputo: abre una solicitud de soporte con el área de cómputo.  
  
¿Se resolvió?

**Usuario:** ya lo hice  
**Bot** [contrasena_wifi, 1.00, atendido=True]: Va. ¿Y ya funciona?

**Usuario:** no, sigue igual  
**Bot** [contrasena_wifi, 1.00, atendido=True]: Entonces conviene que lo revise el personal de cómputo: abre una solicitud de soporte con el área de cómputo. Menciona lo que ya probaste.

## Contexto con «ya lo hice» (internet lento)

**Usuario:** el internet está lentísimo  
**Bot** [internet_lento, 0.88, atendido=True]: Ok, conexión lenta. Empecemos por lo más simple.  
  
¿Ya probaste reiniciar el equipo?

**Usuario:** ya lo hice  
**Bot** [internet_lento, 1.00, atendido=True]: Siguientes pasos:  
1. Cierra programas que descarguen o sincronicen (nubes, actualizaciones).  
2. Si estás por wifi, acércate al punto de acceso o prueba por cable.  
3. Mide la velocidad en otra página para comparar.  
  
¿Se resolvió?

**Usuario:** no  
**Bot** [internet_lento, 1.00, atendido=True]: Hasta aquí llego yo. Para que lo atiendan en persona, abre una solicitud de soporte con el área de cómputo.

## Pregunta ambigua (dos intenciones cercanas)

**Usuario:** no tengo red  
**Bot** [sin_internet, 0.40, atendido=True]: Puede ser dos cosas: que no tienes internet, o que falla la conexión por cable. ¿Cuál se parece más?

**Usuario:** por cable  
**Bot** [ethernet_no_funciona, 1.00, atendido=True]: Revisemos la conexión por cable:  
1. Desconecta y conecta el cable en ambos extremos.  
2. Mira si se encienden las luces del puerto.  
3. Prueba con otro cable o con otro nodo de la pared.  
  
¿Con eso quedó?

## Pregunta ambigua (confianza baja, pero menciona el medio)

**Usuario:** el wifi no funciona  
**Bot** [sin_internet, 0.26, atendido=True]: Ok, sin internet. Necesito un dato para orientarte.  
  
¿Ves la red del instituto en la lista de redes inalámbricas?

**Usuario:** no  
**Bot** [wifi_no_aparece, 1.00, atendido=True]: Cuando no se ve la red:  
1. Comprueba si otros dispositivos sí la ven (si nadie la ve, es el punto de acceso).  
2. Activa el adaptador inalámbrico en la configuración.  
3. Reinicia el equipo.  
  
¿Con eso quedó?

## Fuera de dominio

**Usuario:** ¿a qué hora abre la cafetería?  
**Bot** [fuera_de_dominio, 0.93, atendido=False]: Eso no es de mi tema: solo atiendo problemas de red y conectividad.

**Usuario:** ¿me prestas un proyector?  
**Bot** [fuera_de_dominio, 0.57, atendido=False]: Esa pregunta está fuera de lo que sé. Puedo ayudarte con problemas de conexión.

## Reinicio por intención

**Usuario:** no tengo internet  
**Bot** [sin_internet, 0.99, atendido=True]: Entiendo, te quedaste sin internet. Lo vemos juntos.  
  
Para orientarte: ¿es por wifi o por cable?

**Usuario:** olvida lo anterior, empecemos de nuevo  
**Bot** [reiniciar, 0.99, atendido=False]: Borrón y cuenta nueva. ¿En qué te ayudo?

**Usuario:** sí  
**Bot** [fallback, 0.14, atendido=False]: No entendí bien. ¿Me lo describes de otra forma? Por ejemplo: «no me conecta el wifi» o «el internet está lento».
