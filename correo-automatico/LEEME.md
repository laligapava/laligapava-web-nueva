# Formulario «¿Quieres saber más?»
Presi, 01/01/2027: «Respecto al formulario, hazlo, e incluso antes de pedir WhatsApp, añadiría un como te gustaría que te contestemos, si llamada, WhatsApp o correo».

## Ponerlo en marcha (una vez, con laligapava@gmail.com)
1. Entrar en https://sheets.new con esa cuenta y llamar a la hoja «Solicitudes web».
2. Extensiones > Apps Script. Borrar lo que haya, pegar `Codigo.gs` y guardar.
3. Elegir la función `preparar` y pulsar Ejecutar. Aceptar el permiso (lo pulsa el presi): esa hoja, enviar correos como la liga, leer la web y saber qué cuenta es.
4. Implementar > Nueva implementación > Aplicación web. Ejecutar como: yo. Acceso: cualquier persona. Copiar la dirección que acaba en `/exec`.
5. Pegarla en `datos/liga.json` → `contacto.formulario`, construir, probar un envío real y publicar.

Vacía esa dirección, la web no enseña el formulario. Para verlo sin publicar: variable `FORM_VISTA=https://…` al construir (en Git Bash no vale una ruta que empiece por `/`) y volver a construir sin ella.

## Cómo funciona
- Textos de los correos: `generador/formulario.py` → `public/correos.json`, con precios y plazas de `liga.json`. Se cambian ahí, sin tocar Google.
- La persona se apunta en la hoja antes de mandar nada: si falla un correo, no se pierde.
- Gmail deja 100 correos al día: 2 por persona. Los últimos 15 se guardan para los avisos a la liga.
- Cambiar `Codigo.gs` obliga a pegarlo otra vez y a publicar una versión nueva de la misma implementación (la dirección no cambia).
- Probado el 01/01/2027 con un Gmail simulado, en móvil y ordenador. Falta la prueba real.

## Estado (01/01/2027)
Presi, 01/01/2027: «Crea lo necesario de Google para seguimiento». Hoja «Solicitudes web» y programa «Formulario web La Liga Pava» creados en laligapava@gmail.com, con este mismo `Codigo.gs`. Permiso dado con autorización del presi («Haz tu esa configuración de Google si puedes, te doy permiso»), `preparar` ejecutado e implementado. Dirección: https://script.google.com/macros/s/AKfycbxbXYFxIWLDkkrIugFXoYw-_M5Tg0E4cqObwvrzplRSq2ea9Bi6S_QiBY2SXK3b575L9g/exec
Prueba real del 01/01/2027: se apunta en la hoja y avisa a la liga. La respuesta automática lee `correos.json` de la web y solo se puede probar al publicar. Falta: OK para publicar, poner la dirección en `liga.json contacto.formulario`, probar la respuesta y borrar la fila PRUEBA.
La cuenta avisa de «casi sin espacio de almacenamiento»: si se llena, ni se reciben ni se envían correos.
Hoja: pestaña Solicitudes (Estado: Nuevo, Contactado, Interesado, Plaza reservada, No le interesa; un «Nuevo» de más de un día sale en rojo) y pestaña Resumen.
